from __future__ import annotations

import argparse
import asyncio
from dataclasses import asdict
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ..browser.chromium import ChromiumHarness
from ..browser.emulation import SweepSpec, ViewportConfig
from ..browser.scenario import run_scenario
from ..browser.snapshot import capture_page
from ..debug.report import write_json_report, write_png
from ..ir import inspect_snapshot, load_snapshot, normalize_capture, write_snapshot
from ..props import PropertyChecker, PropertyFailure, Rule, RuleResult, Ruleset, load_ruleset, query_to_dict
from ..props.live import evaluate_live_rule


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cassius2")
    subparsers = parser.add_subparsers(dest="command")

    capture = subparsers.add_parser(
        "capture",
        help="capture a page and write a normalized snapshot JSON file",
    )
    capture.add_argument("url", help="page URL to capture")
    _add_capture_arguments(capture)
    capture.add_argument("--out", required=True, help="path for the normalized snapshot JSON")
    capture.add_argument("--screenshot-out", help="path for the captured screenshot PNG")
    capture.set_defaults(handler=_handle_capture)

    inspect = subparsers.add_parser(
        "inspect",
        help="inspect a saved snapshot JSON or capture a live URL and summarize it",
    )
    inspect.add_argument("source", help="snapshot JSON path or live page URL")
    _add_capture_arguments(inspect)
    inspect.add_argument(
        "--json",
        dest="json_output",
        help="optional path to write the inspection summary as JSON",
    )
    inspect.set_defaults(handler=_handle_inspect)

    check = subparsers.add_parser("check", help="capture a page and evaluate layout rules")
    check.add_argument("url", help="page URL to capture")
    _add_capture_arguments(check)
    check.add_argument("--from-width", dest="from_width", type=int, help="sweep start width")
    check.add_argument("--to-width", dest="to_width", type=int, help="sweep end width")
    check.add_argument("--step", type=int, default=16, help="width sweep step")
    check.add_argument("--rules", required=True, help="path to a YAML ruleset")
    check.add_argument("--scenario", help="run only a single named scenario for debugging")
    check.add_argument(
        "--report",
        help="path for the JSON summary report; defaults to REPORT_DIR/report.json when report-dir is set",
    )
    check.add_argument(
        "--report-dir",
        help="directory for JSON reports and screenshots",
    )
    check.add_argument(
        "--screenshot",
        action="store_true",
        help="save screenshots for all evaluated widths instead of failures only",
    )
    check.set_defaults(handler=_handle_check)

    return parser


def _add_capture_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--width", type=int, default=1280, help="single-run viewport width")
    parser.add_argument("--height", type=int, default=900, help="viewport height")
    parser.add_argument(
        "--wait-until",
        default="networkidle",
        choices=("commit", "domcontentloaded", "load", "networkidle"),
        help="page.goto wait condition",
    )
    parser.add_argument(
        "--delay-ms",
        type=int,
        default=250,
        help="extra stabilization delay after navigation before capture",
    )
    parser.add_argument("--headed", action="store_true", help="run Chromium with a visible window")
    parser.add_argument(
        "--full-page-screenshot",
        action="store_true",
        help="capture full-page screenshots instead of viewport-only screenshots",
    )


async def _handle_capture(args: argparse.Namespace) -> int:
    snapshot, screenshot_png = await _capture_snapshot(args)
    destination = write_snapshot(snapshot, args.out)
    print(f"wrote snapshot to {destination}")
    if args.screenshot_out and screenshot_png is not None:
        screenshot_path = write_png(screenshot_png, args.screenshot_out)
        print(f"wrote screenshot to {screenshot_path}")
    return 0


async def _handle_inspect(args: argparse.Namespace) -> int:
    snapshot = await _load_or_capture_snapshot(args)
    summary = inspect_snapshot(snapshot)
    if args.json_output:
        write_json_report(summary, args.json_output)
        print(f"wrote summary to {args.json_output}")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


async def _handle_check(args: argparse.Namespace) -> int:
    ruleset = load_ruleset(args.rules)
    selected_scenarios = _select_scenarios(ruleset, args.scenario)
    report_dir = Path(args.report_dir) if args.report_dir else None
    report_path = _resolve_report_path(args.report, report_dir)
    artifact_dir = _resolve_artifact_dir(report_dir, report_path, save_screenshots=args.screenshot)
    if artifact_dir is not None:
        artifact_dir.mkdir(parents=True, exist_ok=True)

    viewport_configs = _build_viewports(args)
    include_screenshot = args.screenshot or artifact_dir is not None
    viewport_reports: list[dict[str, Any]] = []

    async with ChromiumHarness(headless=not args.headed) as browser:
        for viewport in viewport_configs:
            scenario_runs: list[dict[str, Any]] = []
            for scenario in selected_scenarios:
                scenario_rules = [rule for rule in ruleset.rules if rule.scenario == scenario.scenario_id]
                if not scenario_rules:
                    continue
                scenario_run = await _run_check_scenario(
                    browser,
                    args=args,
                    viewport=viewport,
                    scenario=scenario,
                    rules=scenario_rules,
                    artifact_dir=artifact_dir,
                    include_screenshot=include_screenshot,
                )
                scenario_runs.append(scenario_run)
            viewport_reports.append(
                {
                    "viewport": viewport.as_metadata(),
                    "ok": all(run["ok"] for run in scenario_runs),
                    "scenario_runs": scenario_runs,
                }
            )

    summary = _build_summary(ruleset_path=args.rules, viewport_reports=viewport_reports)
    if report_path is not None:
        write_json_report(summary, report_path)
        print(f"wrote report to {report_path}")

    _print_summary(summary)
    return 0 if summary["ok"] else 1


def _build_viewports(args: argparse.Namespace) -> list[ViewportConfig]:
    if args.from_width is None and args.to_width is None:
        return [ViewportConfig(width=args.width, height=args.height)]
    if args.from_width is None or args.to_width is None:
        raise SystemExit("both --from-width and --to-width are required for a sweep")
    sweep = SweepSpec(start=args.from_width, stop=args.to_width, step=args.step, height=args.height)
    return list(sweep.iter_viewports())


async def _run_check_scenario(
    browser: ChromiumHarness,
    *,
    args: argparse.Namespace,
    viewport: ViewportConfig,
    scenario: Any,
    rules: list[Rule],
    artifact_dir: Path | None,
    include_screenshot: bool,
) -> dict[str, Any]:
    snapshot_rules = [rule for rule in rules if rule.evaluation_mode == "snapshot"]
    live_rules = [rule for rule in rules if rule.evaluation_mode == "live"]

    title = ""
    url = args.url
    screenshot_paths: dict[str, str | None] = {"snapshot": None, "live": None}
    result_by_rule: dict[str, RuleResult] = {}

    if snapshot_rules:
        try:
            snapshot, screenshot_png = await _capture_scenario_snapshot(
                browser,
                url=args.url,
                viewport=viewport,
                scenario=scenario,
                wait_until=args.wait_until,
                delay_ms=args.delay_ms,
                include_screenshot=include_screenshot,
                full_page_screenshot=args.full_page_screenshot,
            )
            checker = PropertyChecker(snapshot)
            for rule in snapshot_rules:
                result_by_rule[rule.rule_id] = checker.evaluate_rule(rule)
            title = snapshot.metadata.title
            url = snapshot.metadata.url
            screenshot_path = _maybe_write_screenshot(
                screenshot_png,
                artifact_dir=artifact_dir,
                viewport_width=viewport.width,
                scenario_id=scenario.scenario_id,
                run_label="snapshot",
                save_even_on_success=args.screenshot,
                result_ok=all(result.ok for result in result_by_rule.values() if result.rule_id in {rule.rule_id for rule in snapshot_rules}),
            )
            screenshot_paths["snapshot"] = str(screenshot_path) if screenshot_path is not None else None
        except Exception as exc:
            for result in _scenario_error_results(snapshot_rules, viewport.width, f"{exc}"):
                result_by_rule[result.rule_id] = result

    if live_rules:
        try:
            snapshot, screenshot_png, live_results = await _run_live_scenario(
                browser,
                url=args.url,
                viewport=viewport,
                scenario=scenario,
                rules=live_rules,
                wait_until=args.wait_until,
                delay_ms=args.delay_ms,
                include_screenshot=include_screenshot,
                full_page_screenshot=args.full_page_screenshot,
            )
            for result in live_results:
                result_by_rule[result.rule_id] = result
            if not title:
                title = snapshot.metadata.title
                url = snapshot.metadata.url
            screenshot_path = _maybe_write_screenshot(
                screenshot_png,
                artifact_dir=artifact_dir,
                viewport_width=viewport.width,
                scenario_id=scenario.scenario_id,
                run_label="live",
                save_even_on_success=args.screenshot,
                result_ok=all(result.ok for result in live_results),
            )
            screenshot_paths["live"] = str(screenshot_path) if screenshot_path is not None else None
        except Exception as exc:
            for result in _scenario_error_results(live_rules, viewport.width, f"{exc}"):
                result_by_rule[result.rule_id] = result

    ordered_results = [result_by_rule[rule.rule_id] for rule in rules]
    run_ok = all(result.ok for result in ordered_results)
    for result in ordered_results:
        for failure in result.failures:
            if failure.expectation_kind == "focus-sequence" and screenshot_paths["live"] is not None:
                failure.details.setdefault("screenshot_path", screenshot_paths["live"])
            elif screenshot_paths["snapshot"] is not None:
                failure.details.setdefault("screenshot_path", screenshot_paths["snapshot"])

    return {
        "scenario_id": scenario.scenario_id,
        "description": scenario.description,
        "ok": run_ok,
        "url": url,
        "title": title,
        "snapshot_screenshot": screenshot_paths["snapshot"],
        "live_screenshot": screenshot_paths["live"],
        "rule_results": [asdict(result) for result in ordered_results],
    }


async def _run_live_scenario(
    browser: ChromiumHarness,
    *,
    url: str,
    viewport: ViewportConfig,
    scenario: Any,
    rules: list[Rule],
    wait_until: str,
    delay_ms: int,
    include_screenshot: bool,
    full_page_screenshot: bool,
) -> tuple[Any, bytes | None, list[RuleResult]]:
    page = await _open_scenario_page(
        browser,
        url=url,
        viewport=viewport,
        scenario=scenario,
        wait_until=wait_until,
        delay_ms=delay_ms,
    )
    try:
        snapshot, screenshot_png = await _capture_snapshot_from_page(
            browser,
            page=page,
            viewport=viewport,
            include_screenshot=include_screenshot,
            full_page_screenshot=full_page_screenshot,
        )
        results = [await evaluate_live_rule(page, snapshot, rule) for rule in rules]
        return snapshot, screenshot_png, results
    finally:
        await page.context.close()


async def _capture_scenario_snapshot(
    browser: ChromiumHarness,
    *,
    url: str,
    viewport: ViewportConfig,
    scenario: Any,
    wait_until: str,
    delay_ms: int,
    include_screenshot: bool,
    full_page_screenshot: bool,
) -> tuple[Any, bytes | None]:
    page = await _open_scenario_page(
        browser,
        url=url,
        viewport=viewport,
        scenario=scenario,
        wait_until=wait_until,
        delay_ms=delay_ms,
    )
    try:
        return await _capture_snapshot_from_page(
            browser,
            page=page,
            viewport=viewport,
            include_screenshot=include_screenshot,
            full_page_screenshot=full_page_screenshot,
        )
    finally:
        await page.context.close()


async def _open_scenario_page(
    browser: ChromiumHarness,
    *,
    url: str,
    viewport: ViewportConfig,
    scenario: Any,
    wait_until: str,
    delay_ms: int,
) -> Any:
    page = await browser.open_page(url, viewport=viewport, wait_until=wait_until)
    if delay_ms > 0:
        await page.wait_for_timeout(delay_ms)
    await run_scenario(page, scenario)
    if delay_ms > 0:
        await page.wait_for_timeout(delay_ms)
    return page


async def _capture_snapshot_from_page(
    browser: ChromiumHarness,
    *,
    page: Any,
    viewport: ViewportConfig,
    include_screenshot: bool,
    full_page_screenshot: bool,
) -> tuple[Any, bytes | None]:
    session = await browser.new_cdp_session(page)
    artifacts = await capture_page(
        page,
        session,
        viewport=viewport,
        include_screenshot=include_screenshot,
        full_page_screenshot=full_page_screenshot,
        pre_capture_delay_ms=0,
    )
    return normalize_capture(artifacts), artifacts.screenshot_png


def _scenario_error_results(rules: list[Rule], viewport_width: int, message: str) -> list[RuleResult]:
    results: list[RuleResult] = []
    for rule in rules:
        expectation_kind = rule.expectations[0].kind if rule.expectations else None
        failure = PropertyFailure(
            code="scenario-step-failed",
            message=message,
            rule_id=rule.rule_id,
            scenario_id=rule.scenario,
            expectation_kind=expectation_kind,
            query=query_to_dict(rule.query),
            viewport_width=viewport_width,
            critique="The scenario could not be executed to completion before the rule was evaluated.",
        )
        results.append(
            RuleResult(
                rule_id=rule.rule_id,
                ok=False,
                scenario_id=rule.scenario,
                evaluation_mode=rule.evaluation_mode,
                query=query_to_dict(rule.query),
                matched_node_ids=(),
                failures=(failure,),
            )
        )
    return results


def _maybe_write_screenshot(
    data: bytes | None,
    *,
    artifact_dir: Path | None,
    viewport_width: int,
    scenario_id: str,
    run_label: str,
    save_even_on_success: bool,
    result_ok: bool,
) -> Path | None:
    if data is None or artifact_dir is None:
        return None
    if result_ok and not save_even_on_success:
        return None
    safe_scenario = scenario_id.replace("/", "-")
    destination = artifact_dir / f"viewport-{viewport_width}-{safe_scenario}-{run_label}.png"
    return write_png(data, destination)


def _build_summary(*, ruleset_path: str, viewport_reports: list[dict[str, Any]]) -> dict[str, Any]:
    ok = all(report["ok"] for report in viewport_reports)
    summaries: dict[tuple[str, str], dict[str, Any]] = {}

    for report in viewport_reports:
        width = int(report["viewport"]["width"])
        for scenario_run in report["scenario_runs"]:
            scenario_id = scenario_run["scenario_id"]
            for rule in scenario_run["rule_results"]:
                key = (scenario_id, rule["rule_id"])
                summary = summaries.setdefault(
                    key,
                    {
                        "scenario_id": scenario_id,
                        "rule_id": rule["rule_id"],
                        "evaluation_mode": rule.get("evaluation_mode", "snapshot"),
                        "ok": True,
                        "failure_count": 0,
                        "failing_widths": [],
                        "failing_intervals": [],
                        "first_failure_width": None,
                    },
                )
                if rule["ok"]:
                    continue
                summary["ok"] = False
                summary["failure_count"] += len(rule["failures"])
                summary["failing_widths"].append(width)

    for summary in summaries.values():
        widths = summary["failing_widths"]
        summary["failing_intervals"] = _compress_widths(widths)
        summary["first_failure_width"] = widths[0] if widths else None

    return {
        "report_version": 2,
        "ok": ok,
        "ruleset_path": str(Path(ruleset_path)),
        "viewport_runs": viewport_reports,
        "rules": list(summaries.values()),
    }


def _compress_widths(widths: list[int]) -> list[dict[str, int]]:
    if not widths:
        return []
    sorted_widths = sorted(widths)
    ranges: list[dict[str, int]] = []
    start = sorted_widths[0]
    previous = start
    step = None
    for current in sorted_widths[1:]:
        current_step = current - previous
        if step is None:
            step = current_step
        if current_step != step:
            ranges.append({"from": start, "to": previous})
            start = current
            step = None
        previous = current
    ranges.append({"from": start, "to": previous})
    return ranges


def _resolve_report_path(report: str | None, report_dir: Path | None) -> Path | None:
    if report is not None:
        return Path(report)
    if report_dir is not None:
        return report_dir / "report.json"
    return None


def _resolve_artifact_dir(
    report_dir: Path | None,
    report_path: Path | None,
    *,
    save_screenshots: bool,
) -> Path | None:
    if report_dir is not None:
        return report_dir
    if save_screenshots and report_path is not None:
        return report_path.parent
    if save_screenshots:
        return Path.cwd() / "cassius2-artifacts"
    return None


def _select_scenarios(ruleset: Ruleset, selected: str | None) -> list[Any]:
    scenarios = list(ruleset.scenarios)
    if selected is None:
        return scenarios
    matches = [scenario for scenario in scenarios if scenario.scenario_id == selected]
    if not matches:
        raise SystemExit(f"unknown scenario `{selected}`")
    if not any(rule.scenario == selected for rule in ruleset.rules):
        raise SystemExit(f"no rules reference scenario `{selected}`")
    return matches


async def _load_or_capture_snapshot(args: argparse.Namespace):
    source = Path(args.source)
    if _looks_like_snapshot_path(args.source):
        if not source.exists() or not source.is_file():
            raise SystemExit(f"snapshot file not found: {source}")
        return load_snapshot(source)
    snapshot, _ = await _capture_snapshot(args, url=args.source)
    return snapshot


async def _capture_snapshot(
    args: argparse.Namespace,
    *,
    url: str | None = None,
):
    viewport = ViewportConfig(width=args.width, height=args.height)
    async with ChromiumHarness(headless=not args.headed) as browser:
        return await _capture_snapshot_with_browser(
            browser,
            url=url or args.url,
            viewport=viewport,
            wait_until=args.wait_until,
            delay_ms=args.delay_ms,
            include_screenshot=bool(getattr(args, "screenshot_out", None)),
            full_page_screenshot=args.full_page_screenshot,
        )


async def _capture_snapshot_with_browser(
    browser: ChromiumHarness,
    *,
    url: str,
    viewport: ViewportConfig,
    wait_until: str,
    delay_ms: int,
    include_screenshot: bool,
    full_page_screenshot: bool,
):
    page = await browser.open_page(url, viewport=viewport, wait_until=wait_until)
    try:
        session = await browser.new_cdp_session(page)
        artifacts = await capture_page(
            page,
            session,
            viewport=viewport,
            include_screenshot=include_screenshot,
            full_page_screenshot=full_page_screenshot,
            pre_capture_delay_ms=delay_ms,
        )
        return normalize_capture(artifacts), artifacts.screenshot_png
    finally:
        await page.context.close()


def _print_summary(summary: dict[str, Any]) -> None:
    for rule in summary["rules"]:
        prefix = f"{rule['scenario_id']} / {rule['rule_id']}"
        if rule["ok"]:
            print(f"PASS {prefix}")
            continue
        if rule["first_failure_width"] is not None:
            print(
                f"FAIL {prefix} first failed at width {rule['first_failure_width']} "
                f"({rule['failure_count']} failures)"
            )
        else:
            print(f"FAIL {prefix} ({rule['failure_count']} failures)")


def _looks_like_snapshot_path(source: str) -> bool:
    path = Path(source)
    if path.exists() and path.is_file():
        return True
    if path.suffix == ".json":
        return True
    return urlparse(source).scheme == ""


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "handler"):
        parser.print_help()
        return 2
    return asyncio.run(args.handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
