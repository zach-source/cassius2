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
from ..browser.scenario import ScenarioExecutionError, run_scenario
from ..debug.diagnostics import detect_visual_advisories
from ..debug.live_visual import detect_live_visual_advisories
from ..debug.repair import build_repair_bundle, build_repair_prompt, build_v4_report
from ..browser.snapshot import capture_page
from ..debug.report import write_json_report, write_png, write_text_report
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
        "--out-dir",
        help="directory for report.json, repair-bundle.json, repair-prompt.md, and artifacts/",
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
    out_dir = _resolve_out_dir(args.out_dir)
    artifact_dir = out_dir / "artifacts"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / "report.json"
    bundle_path = out_dir / "repair-bundle.json"
    prompt_path = out_dir / "repair-prompt.md"

    viewport_configs = _build_viewports(args)
    include_screenshot = True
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
                    save_even_on_success=args.screenshot,
                )
                scenario_runs.append(scenario_run)
            viewport_reports.append(
                {
                    "viewport": viewport.as_metadata(),
                    "ok": all(run["ok"] for run in scenario_runs),
                    "scenario_runs": scenario_runs,
                }
            )

    summary = build_v4_report(ruleset_path=args.rules, out_dir=out_dir, viewport_reports=viewport_reports)
    bundle = build_repair_bundle(summary)
    prompt = build_repair_prompt(bundle)
    write_json_report(summary, report_path)
    write_json_report(bundle, bundle_path)
    write_text_report(prompt, prompt_path)
    print(f"wrote report to {report_path}")
    print(f"wrote repair bundle to {bundle_path}")
    print(f"wrote repair prompt to {prompt_path}")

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
    artifact_dir: Path,
    include_screenshot: bool,
    save_even_on_success: bool,
) -> dict[str, Any]:
    snapshot_rules = [rule for rule in rules if rule.evaluation_mode == "snapshot"]
    live_rules = [rule for rule in rules if rule.evaluation_mode == "live"]

    title = ""
    url = args.url
    result_by_rule: dict[str, RuleResult] = {}
    artifact_by_rule: dict[str, str] = {}
    snapshot_png: bytes | None = None
    live_png: bytes | None = None
    advisory_snapshot: Any | None = None
    advisories: list[dict[str, Any]] = []
    scenario_traces: dict[str, dict[str, Any] | None] = {"snapshot": None, "live": None}
    scenario_error: str | None = None

    if snapshot_rules:
        try:
            snapshot, snapshot_png, scenario_trace = await _capture_scenario_snapshot(
                browser,
                url=args.url,
                viewport=viewport,
                scenario=scenario,
                wait_until=args.wait_until,
                delay_ms=args.delay_ms,
                include_screenshot=include_screenshot,
                full_page_screenshot=args.full_page_screenshot,
            )
            scenario_traces["snapshot"] = _scenario_trace_dict(scenario_trace)
            checker = PropertyChecker(snapshot)
            for rule in snapshot_rules:
                result_by_rule[rule.rule_id] = checker.evaluate_rule(rule)
            title = snapshot.metadata.title
            url = snapshot.metadata.url
            advisory_snapshot = snapshot
        except ScenarioExecutionError as exc:
            scenario_traces["snapshot"] = _scenario_trace_dict(exc.trace)
            scenario_error = str(exc)
            for result in _scenario_error_results(
                snapshot_rules,
                viewport.width,
                f"{exc}",
                scenario_trace=scenario_traces["snapshot"],
            ):
                result_by_rule[result.rule_id] = result
        except Exception as exc:
            scenario_error = str(exc)
            for result in _scenario_error_results(snapshot_rules, viewport.width, f"{exc}"):
                result_by_rule[result.rule_id] = result

    if live_rules:
        try:
            snapshot, live_png, live_results, scenario_trace = await _run_live_scenario(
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
            scenario_traces["live"] = _scenario_trace_dict(scenario_trace)
            for result in live_results:
                result_by_rule[result.rule_id] = result
            if not title:
                title = snapshot.metadata.title
                url = snapshot.metadata.url
            if advisory_snapshot is None:
                advisory_snapshot = snapshot
        except ScenarioExecutionError as exc:
            scenario_traces["live"] = _scenario_trace_dict(exc.trace)
            scenario_error = str(exc)
            for result in _scenario_error_results(
                live_rules,
                viewport.width,
                f"{exc}",
                scenario_trace=scenario_traces["live"],
            ):
                result_by_rule[result.rule_id] = result
        except Exception as exc:
            scenario_error = str(exc)
            for result in _scenario_error_results(live_rules, viewport.width, f"{exc}"):
                result_by_rule[result.rule_id] = result

    ordered_results = [result_by_rule[rule.rule_id] for rule in rules]
    run_ok = all(result.ok for result in ordered_results)
    if scenario.scenario_id == "initial" and advisory_snapshot is not None:
        advisories = detect_visual_advisories(advisory_snapshot)
        advisories = _merge_advisories(
            advisories,
            await _capture_live_visual_advisories(
                browser,
                url=args.url,
                viewport=viewport,
                scenario=scenario,
                wait_until=args.wait_until,
                delay_ms=args.delay_ms,
            ),
        )
        if advisories:
            advisory_artifact = _write_advisory_artifact(
                snapshot_png or live_png,
                artifact_dir=artifact_dir,
                viewport_width=viewport.width,
                scenario_id=scenario.scenario_id,
            )
            artifact_path = str(advisory_artifact) if advisory_artifact is not None else None
            for advisory in advisories:
                if artifact_path is not None:
                    advisory["artifact_path"] = artifact_path
    for result in ordered_results:
        scenario_trace = scenario_traces.get(result.evaluation_mode) or _preferred_scenario_trace(scenario_traces)
        failed_step = _first_failed_step(scenario_trace)
        for failure in result.failures:
            if scenario_trace is not None:
                failure.details.setdefault("scenario_trace", scenario_trace)
            if failed_step is not None:
                failure.details.setdefault("first_failed_step", failed_step)
        artifact_data = live_png if result.evaluation_mode == "live" else snapshot_png
        artifact_path = _maybe_write_rule_artifact(
            artifact_data,
            artifact_dir=artifact_dir,
            viewport_width=viewport.width,
            scenario_id=scenario.scenario_id,
            rule_id=result.rule_id,
            evaluation_mode=result.evaluation_mode,
            save_even_on_success=save_even_on_success,
            result_ok=result.ok,
        )
        if artifact_path is not None:
            artifact_by_rule[result.rule_id] = str(artifact_path)
        for failure in result.failures:
            artifact_path_str = artifact_by_rule.get(result.rule_id)
            if artifact_path_str is not None:
                failure.details.setdefault("artifact_path", artifact_path_str)
                failure.details.setdefault("screenshot_path", artifact_path_str)

    return {
        "scenario_id": scenario.scenario_id,
        "description": scenario.description,
        "ok": run_ok,
        "url": url,
        "title": title,
        "scenario_traces": scenario_traces,
        "scenario_trace": _preferred_scenario_trace(scenario_traces),
        "first_failed_step": _first_failed_step(_preferred_scenario_trace(scenario_traces)),
        "scenario_error": scenario_error,
        "advisories": advisories,
        "rule_results": [
            {
                **asdict(result),
                "artifact_path": artifact_by_rule.get(result.rule_id),
            }
            for result in ordered_results
        ],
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
) -> tuple[Any, bytes | None, list[RuleResult], Any | None]:
    page, scenario_trace = await _open_scenario_page(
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
        return snapshot, screenshot_png, results, scenario_trace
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
) -> tuple[Any, bytes | None, Any | None]:
    page, scenario_trace = await _open_scenario_page(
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
        return snapshot, screenshot_png, scenario_trace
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
) -> tuple[Any, Any | None]:
    page = await browser.open_page(url, viewport=viewport, wait_until=wait_until)
    try:
        if delay_ms > 0:
            await page.wait_for_timeout(delay_ms)
        scenario_trace = await run_scenario(page, scenario, capture_trace=True)
        if delay_ms > 0:
            await page.wait_for_timeout(delay_ms)
        return page, scenario_trace
    except Exception:
        await page.context.close()
        raise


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


def _scenario_error_results(
    rules: list[Rule],
    viewport_width: int,
    message: str,
    *,
    scenario_trace: dict[str, Any] | None = None,
) -> list[RuleResult]:
    results: list[RuleResult] = []
    first_failed_step = _first_failed_step(scenario_trace)
    for rule in rules:
        expectation_kind = rule.expectations[0].kind if rule.expectations else None
        critique = "The scenario could not be executed to completion before the rule was evaluated."
        observed_facts: dict[str, Any] = {"scenario_completed": False}
        details: dict[str, Any] = {}
        if scenario_trace is not None:
            details["scenario_trace"] = scenario_trace
            observed_facts["executed_step_count"] = len(scenario_trace.get("steps", []))
        if first_failed_step is not None:
            details["first_failed_step"] = first_failed_step
            observed_facts["failed_step_index"] = first_failed_step["step_index"]
            observed_facts["failed_step_kind"] = first_failed_step["kind"]
            critique = (
                f"The scenario diverged at step {first_failed_step['step_index']} "
                f"(`{first_failed_step['kind']}`) before the rule was evaluated."
            )
        if message:
            details["scenario_error"] = message
        failure = PropertyFailure(
            code="scenario-step-failed",
            message=message,
            rule_id=rule.rule_id,
            scenario_id=rule.scenario,
            expectation_kind=expectation_kind,
            query=query_to_dict(rule.query),
            viewport_width=viewport_width,
            critique=critique,
            debug_scope=("interaction-flow", "selection-state"),
            observed_facts=observed_facts,
            expected_facts={"scenario_completed": True},
            details=details,
        )
        results.append(
            RuleResult(
                rule_id=rule.rule_id,
                ok=False,
                scenario_id=rule.scenario,
                evaluation_mode=rule.evaluation_mode,
                description=rule.description,
                query=query_to_dict(rule.query),
                matched_node_ids=(),
                matched_selectors=(),
                failures=(failure,),
            )
        )
    return results


def _scenario_trace_dict(trace: Any | None) -> dict[str, Any] | None:
    if trace is None:
        return None
    return asdict(trace)


def _preferred_scenario_trace(scenario_traces: dict[str, dict[str, Any] | None]) -> dict[str, Any] | None:
    return scenario_traces.get("snapshot") or scenario_traces.get("live")


def _first_failed_step(scenario_trace: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(scenario_trace, dict):
        return None
    failed_step_index = scenario_trace.get("failed_step_index")
    if not isinstance(failed_step_index, int):
        return None
    for step in scenario_trace.get("steps", []):
        if step.get("step_index") == failed_step_index:
            return step
    return None


def _maybe_write_rule_artifact(
    data: bytes | None,
    *,
    artifact_dir: Path,
    viewport_width: int,
    scenario_id: str,
    rule_id: str,
    evaluation_mode: str,
    save_even_on_success: bool,
    result_ok: bool,
) -> Path | None:
    if data is None:
        return None
    if result_ok and not save_even_on_success:
        return None
    safe_scenario = scenario_id.replace("/", "-")
    safe_rule = rule_id.replace("/", "-")
    destination = artifact_dir / f"viewport-{viewport_width}-{safe_scenario}-{safe_rule}-{evaluation_mode}.png"
    return write_png(data, destination)


def _resolve_out_dir(out_dir: str | None) -> Path:
    if out_dir is not None:
        return Path(out_dir)
    return Path.cwd() / "cassius2-out"


async def _capture_live_visual_advisories(
    browser: ChromiumHarness,
    *,
    url: str,
    viewport: ViewportConfig,
    scenario: Any,
    wait_until: str,
    delay_ms: int,
) -> list[dict[str, Any]]:
    page, _scenario_trace = await _open_scenario_page(
        browser,
        url=url,
        viewport=viewport,
        scenario=scenario,
        wait_until=wait_until,
        delay_ms=delay_ms,
    )
    try:
        return await detect_live_visual_advisories(page)
    finally:
        await page.context.close()


def _merge_advisories(*groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    merged: dict[tuple[str, str | None], dict[str, Any]] = {}
    for group in groups:
        for advisory in group:
            key = (str(advisory.get("kind")), advisory.get("surface_selector"))
            current = merged.get(key)
            if current is None or _prefer_advisory(advisory, current):
                merged[key] = advisory
    return list(merged.values())


def _prefer_advisory(candidate: dict[str, Any], current: dict[str, Any]) -> bool:
    candidate_source = str(candidate.get("source") or "")
    current_source = str(current.get("source") or "")
    if candidate_source == "live" and current_source != "live":
        return True
    candidate_unused = len((candidate.get("observed_metrics") or {}).get("unused_regions") or [])
    current_unused = len((current.get("observed_metrics") or {}).get("unused_regions") or [])
    if candidate_unused != current_unused:
        return candidate_unused > current_unused
    candidate_metric_count = len(candidate.get("observed_metrics") or {})
    current_metric_count = len(current.get("observed_metrics") or {})
    return candidate_metric_count > current_metric_count


def _build_summary(*, ruleset_path: str, viewport_reports: list[dict[str, Any]]) -> dict[str, Any]:
    return build_v4_report(
        ruleset_path=ruleset_path,
        out_dir=Path.cwd() / "cassius2-out",
        viewport_reports=viewport_reports,
    )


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
    advisory_counts: dict[str, int] = {}
    for advisory in summary.get("advisories", []):
        advisory_counts[advisory["kind"]] = advisory_counts.get(advisory["kind"], 0) + 1
    for kind in sorted(advisory_counts):
        print(f"ADVISORY {kind} ({advisory_counts[kind]} findings)")


def _write_advisory_artifact(
    data: bytes | None,
    *,
    artifact_dir: Path,
    viewport_width: int,
    scenario_id: str,
) -> Path | None:
    if data is None:
        return None
    safe_scenario = scenario_id.replace("/", "-")
    destination = artifact_dir / f"viewport-{viewport_width}-{safe_scenario}-advisory-snapshot.png"
    return write_png(data, destination)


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
