from __future__ import annotations

import argparse
import asyncio
from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from urllib.parse import urlparse

from .calibration import (
    build_calibration_summary,
    extract_report_signals,
    load_calibration_manifest,
    render_calibration_markdown,
    resolve_manifest_path,
    summarize_case_signals,
    write_variant_page,
)
from .browser.chromium import ChromiumHarness
from .browser.emulation import SweepSpec, ViewportConfig
from .browser.scenario import ScenarioExecutionError, run_scenario
from .design import DesignConfig, design_config_to_dict, discover_design_config, load_design_config
from .debug.delta import build_delta, load_report_path, render_delta_markdown
from .debug.diagnostics import detect_visual_advisories
from .debug.live_visual import detect_live_visual_advisories
from .debug.repair import build_repair_bundle, build_repair_prompt, build_v4_report
from .browser.snapshot import capture_page
from .debug.report import write_json_report, write_png, write_text_report, write_yaml_report
from .ir import inspect_snapshot, load_snapshot, normalize_capture, write_snapshot
from .props import (
    ComponentContract,
    ContractHost,
    PropertyChecker,
    PropertyFailure,
    Rule,
    RuleResult,
    Ruleset,
    Scenario,
    contract_to_payload,
    expand_contract_rules,
    load_component_contract,
    load_ruleset,
    query_to_dict,
    resolve_contract_host,
    ruleset_to_payload,
)
from .props.live import evaluate_live_rule
from .scoring import load_governed_scoring, match_governed_suite_entry
from .synthesis import synthesize_from_snapshot


@dataclass(slots=True, frozen=True)
class CheckTarget:
    url: str
    ruleset: Ruleset
    source_path: str
    source_kind: str
    host_id: str | None = None
    component_id: str | None = None
    contract_path: str | None = None


async def run_capture(
    *,
    url: str,
    out: str | Path,
    screenshot_out: str | Path | None = None,
    width: int = 1280,
    height: int = 900,
    wait_until: str = "networkidle",
    delay_ms: int = 250,
    headed: bool = False,
    full_page_screenshot: bool = False,
) -> dict[str, Any]:
    args = SimpleNamespace(
        url=url,
        width=width,
        height=height,
        wait_until=wait_until,
        delay_ms=delay_ms,
        headed=headed,
        full_page_screenshot=full_page_screenshot,
        screenshot_out=str(screenshot_out) if screenshot_out is not None else None,
    )
    snapshot, screenshot_png = await _capture_snapshot(args)
    destination = write_snapshot(snapshot, out)
    screenshot_path: str | None = None
    if screenshot_out is not None and screenshot_png is not None:
        screenshot_path = str(write_png(screenshot_png, screenshot_out))
    return {
        "snapshot": snapshot,
        "snapshot_path": str(destination),
        "screenshot_path": screenshot_path,
        "summary": inspect_snapshot(snapshot),
    }


async def run_inspect(
    *,
    source: str,
    json_out: str | Path | None = None,
    width: int = 1280,
    height: int = 900,
    wait_until: str = "networkidle",
    delay_ms: int = 250,
    headed: bool = False,
    full_page_screenshot: bool = False,
) -> dict[str, Any]:
    args = SimpleNamespace(
        source=source,
        width=width,
        height=height,
        wait_until=wait_until,
        delay_ms=delay_ms,
        headed=headed,
        full_page_screenshot=full_page_screenshot,
    )
    snapshot = await _load_or_capture_snapshot(args)
    summary = inspect_snapshot(snapshot)
    json_path: str | None = None
    if json_out is not None:
        json_path = str(write_json_report(summary, json_out))
    return {
        "summary": summary,
        "json_path": json_path,
    }


def resolve_check_spec(
    *,
    url: str | None = None,
    rules: str | None = None,
    scenario: str | None = None,
    replay_manifest: str | None = None,
    design_config: str | None = None,
    out_dir: str | None = None,
    width: int = 1280,
    height: int = 900,
    from_width: int | None = None,
    to_width: int | None = None,
    step: int = 16,
    screenshot: bool = False,
    wait_until: str = "networkidle",
    delay_ms: int = 250,
    headed: bool = False,
    full_page_screenshot: bool = False,
) -> dict[str, Any]:
    args = SimpleNamespace(
        url=url,
        rules=rules,
        scenario=scenario,
        replay_manifest=replay_manifest,
        design_config=design_config,
        out_dir=out_dir,
        width=width,
        height=height,
        from_width=from_width,
        to_width=to_width,
        step=step,
        screenshot=screenshot,
        wait_until=wait_until,
        delay_ms=delay_ms,
        headed=headed,
        full_page_screenshot=full_page_screenshot,
    )
    return _resolve_check_spec(args)


async def run_check(
    *,
    url: str | None = None,
    rules: str | None = None,
    scenario: str | None = None,
    replay_manifest: str | None = None,
    design_config: str | None = None,
    out_dir: str | None = None,
    width: int = 1280,
    height: int = 900,
    from_width: int | None = None,
    to_width: int | None = None,
    step: int = 16,
    screenshot: bool = False,
    wait_until: str = "networkidle",
    delay_ms: int = 250,
    headed: bool = False,
    full_page_screenshot: bool = False,
) -> dict[str, Any]:
    spec = resolve_check_spec(
        url=url,
        rules=rules,
        scenario=scenario,
        replay_manifest=replay_manifest,
        design_config=design_config,
        out_dir=out_dir,
        width=width,
        height=height,
        from_width=from_width,
        to_width=to_width,
        step=step,
        screenshot=screenshot,
        wait_until=wait_until,
        delay_ms=delay_ms,
        headed=headed,
        full_page_screenshot=full_page_screenshot,
    )
    return await _execute_check_spec(spec)


async def run_check_spec(spec: dict[str, Any]) -> dict[str, Any]:
    return await _execute_check_spec(spec)


async def run_synthesize(
    *,
    source: str,
    out: str | Path,
    contracts_out: str | Path | None = None,
    report_out: str | Path | None = None,
    design_config: str | None = None,
    width: int = 1280,
    height: int = 900,
    wait_until: str = "networkidle",
    delay_ms: int = 250,
    headed: bool = False,
    full_page_screenshot: bool = False,
) -> dict[str, Any]:
    resolved_design_config = _resolve_design_config(design_config, start_paths=[], cwd=Path.cwd())
    args = SimpleNamespace(
        source=source,
        width=width,
        height=height,
        wait_until=wait_until,
        delay_ms=delay_ms,
        headed=headed,
        full_page_screenshot=full_page_screenshot,
    )
    snapshot = await _load_or_capture_snapshot(args)
    result = synthesize_from_snapshot(snapshot, source=source, design_config=resolved_design_config)
    rules_path = str(write_yaml_report(ruleset_to_payload(result.ruleset), out))
    written_contracts: list[str] = []
    if contracts_out:
        contracts_dir = Path(contracts_out)
        for contract in result.contracts:
            destination = contracts_dir / f"{contract.component_id}.cassius-component.yaml"
            written_contracts.append(str(write_yaml_report(contract_to_payload(contract), destination)))
    synthesis_report_path: str | None = None
    if report_out:
        synthesis_report_path = str(
            write_json_report(
                {
                    **result.report,
                    "generated_rules_path": str(Path(out)),
                    "generated_contract_count": len(result.contracts),
                },
                report_out,
            )
        )
    return {
        "rules_path": rules_path,
        "contract_paths": written_contracts,
        "contract_count": len(result.contracts),
        "report_path": synthesis_report_path,
        "report": result.report,
    }


async def run_compare(
    *,
    before: str,
    after: str,
    out: str | Path,
) -> dict[str, Any]:
    before_report, before_path = load_report_path(before)
    after_report, after_path = load_report_path(after)
    delta = build_delta(before_report, after_report, before_path=before_path, after_path=after_path)
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    delta_path = out_dir / "delta.json"
    delta_md_path = out_dir / "delta.md"
    write_json_report(delta, delta_path)
    write_text_report(render_delta_markdown(delta), delta_md_path)
    return {
        "delta": delta,
        "delta_path": str(delta_path),
        "delta_md_path": str(delta_md_path),
    }


async def run_calibrate(
    *,
    manifest: str | Path,
    out: str | Path,
) -> dict[str, Any]:
    manifest_path = Path(manifest).resolve()
    out_dir = Path(out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    case_results_dir = out_dir / "cases"
    case_results_dir.mkdir(parents=True, exist_ok=True)

    cases = load_calibration_manifest(manifest_path)
    case_results: list[dict[str, Any]] = []
    for case in cases:
        case_out_dir = case_results_dir / str(case["id"])
        if "source_page" in case:
            variant_page = write_variant_page(case, out_root=out_dir)
            spec = _build_case_check_spec(case, page_path=variant_page, out_dir=case_out_dir)
            result = await _execute_check_spec(spec)
            report = result["summary"]
            report_path = Path(result["report_path"])
        else:
            report, report_path = _run_snapshot_calibration_case(case, out_dir=case_out_dir)
        case_results.append(
            summarize_case_signals(
                case,
                actual_signals=extract_report_signals(report),
                report_path=report_path,
            )
        )

    summary = build_calibration_summary(case_results)
    governance = _evaluate_calibration_governance(manifest_path.parent, summary)
    payload = {
        "calibration_version": 1,
        **summary,
        "cases": case_results,
        "governance": governance,
    }
    calibration_path = out_dir / "calibration.json"
    markdown_path = out_dir / "calibration.md"
    case_results_path = out_dir / "case-results.json"
    write_json_report(payload, calibration_path)
    write_text_report(render_calibration_markdown(payload), markdown_path)
    write_json_report({"cases": case_results}, case_results_path)
    return {
        "payload": payload,
        "calibration_path": str(calibration_path),
        "calibration_md_path": str(markdown_path),
        "case_results_path": str(case_results_path),
        "governance": governance,
    }


def print_summary(summary: dict[str, Any]) -> None:
    _print_summary(summary)


def find_repo_root(path: Path) -> Path | None:
    return _find_repo_root(path)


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
    check.add_argument("url", nargs="?", help="page URL to capture")
    _add_capture_arguments(check)
    check.add_argument("--from-width", dest="from_width", type=int, help="sweep start width")
    check.add_argument("--to-width", dest="to_width", type=int, help="sweep end width")
    check.add_argument("--step", type=int, default=16, help="width sweep step")
    check.add_argument("--rules", help="path to a YAML ruleset, component contract, or contract directory")
    check.add_argument("--scenario", help="run only a single named scenario for debugging")
    check.add_argument("--replay-manifest", help="rerun a previous verification manifest exactly")
    check.add_argument("--design-config", help="optional cassius.design.yaml override")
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

    synthesize = subparsers.add_parser("synthesize", help="generate starter rules and component contracts from a page or snapshot")
    synthesize.add_argument("source", help="page URL or snapshot JSON to analyze")
    _add_capture_arguments(synthesize)
    synthesize.add_argument("--out", required=True, help="path for the generated page rules YAML")
    synthesize.add_argument("--contracts-out", help="directory for generated component contract YAML seeds")
    synthesize.add_argument("--report-out", help="optional synthesis JSON report path")
    synthesize.add_argument("--design-config", help="optional cassius.design.yaml override")
    synthesize.set_defaults(handler=_handle_synthesize)

    compare = subparsers.add_parser("compare", help="compare two cassius2 reports or output directories")
    compare.add_argument("--before", required=True, help="before report.json path or check output directory")
    compare.add_argument("--after", required=True, help="after report.json path or check output directory")
    compare.add_argument("--out", required=True, help="directory for delta.json and delta.md")
    compare.set_defaults(handler=_handle_compare)

    calibrate = subparsers.add_parser("calibrate", help="run governed calibration cases and measure signal precision/recall")
    calibrate.add_argument("--manifest", required=True, help="path to a calibration manifest YAML")
    calibrate.add_argument("--out", required=True, help="directory for calibration.json, calibration.md, and case-results.json")
    calibrate.set_defaults(handler=_handle_calibrate)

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
    spec = _resolve_check_spec(args)
    result = await _execute_check_spec(spec)
    print(f"wrote run manifest to {result['manifest_path']}")
    print(f"wrote report to {result['report_path']}")
    print(f"wrote repair bundle to {result['bundle_path']}")
    print(f"wrote repair prompt to {result['prompt_path']}")
    _print_summary(result["summary"])
    return 0 if result["summary"]["ok"] else 1


async def _handle_calibrate(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    case_results_dir = out_dir / "cases"
    case_results_dir.mkdir(parents=True, exist_ok=True)

    cases = load_calibration_manifest(manifest_path)
    case_results: list[dict[str, Any]] = []
    for case in cases:
        case_out_dir = case_results_dir / str(case["id"])
        if "source_page" in case:
            variant_page = write_variant_page(case, out_root=out_dir)
            spec = _build_case_check_spec(case, page_path=variant_page, out_dir=case_out_dir)
            result = await _execute_check_spec(spec)
            report = result["summary"]
            report_path = Path(result["report_path"])
        else:
            report, report_path = _run_snapshot_calibration_case(case, out_dir=case_out_dir)
        case_results.append(
            summarize_case_signals(
                case,
                actual_signals=extract_report_signals(report),
                report_path=report_path,
            )
        )

    summary = build_calibration_summary(case_results)
    governance = _evaluate_calibration_governance(manifest_path.parent, summary)
    payload = {
        "calibration_version": 1,
        **summary,
        "cases": case_results,
        "governance": governance,
    }
    calibration_path = out_dir / "calibration.json"
    markdown_path = out_dir / "calibration.md"
    case_results_path = out_dir / "case-results.json"
    write_json_report(payload, calibration_path)
    write_text_report(render_calibration_markdown(payload), markdown_path)
    write_json_report({"cases": case_results}, case_results_path)
    print(f"wrote calibration report to {calibration_path}")
    print(f"wrote calibration markdown to {markdown_path}")
    print(f"wrote case results to {case_results_path}")
    return 0 if governance["ok"] else 1


async def _handle_synthesize(args: argparse.Namespace) -> int:
    design_config = _resolve_design_config(args.design_config, start_paths=[], cwd=Path.cwd())
    snapshot = await _load_or_capture_snapshot(args)
    result = synthesize_from_snapshot(snapshot, source=args.source, design_config=design_config)
    write_yaml_report(ruleset_to_payload(result.ruleset), args.out)
    print(f"wrote generated rules to {args.out}")
    if args.contracts_out:
        contracts_dir = Path(args.contracts_out)
        for contract in result.contracts:
            destination = contracts_dir / f"{contract.component_id}.cassius-component.yaml"
            write_yaml_report(contract_to_payload(contract), destination)
        print(f"wrote {len(result.contracts)} generated contracts to {contracts_dir}")
    if args.report_out:
        write_json_report(
            {
                **result.report,
                "generated_rules_path": str(Path(args.out)),
                "generated_contract_count": len(result.contracts),
            },
            args.report_out,
        )
        print(f"wrote synthesis report to {args.report_out}")
    return 0


async def _handle_compare(args: argparse.Namespace) -> int:
    before_report, before_path = load_report_path(args.before)
    after_report, after_path = load_report_path(args.after)
    delta = build_delta(before_report, after_report, before_path=before_path, after_path=after_path)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    delta_path = out_dir / "delta.json"
    delta_md_path = out_dir / "delta.md"
    write_json_report(delta, delta_path)
    write_text_report(render_delta_markdown(delta), delta_md_path)
    print(f"wrote delta to {delta_path}")
    print(f"wrote delta markdown to {delta_md_path}")
    return 0


async def _execute_check_spec(spec: dict[str, Any]) -> dict[str, Any]:
    out_dir = _resolve_out_dir(spec["out_dir"])
    artifact_dir = out_dir / "artifacts"
    artifact_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / "report.json"
    bundle_path = out_dir / "repair-bundle.json"
    prompt_path = out_dir / "repair-prompt.md"
    manifest_path = out_dir / "run-manifest.json"

    viewport_configs = _build_viewports_from_values(
        width=spec["width"],
        height=spec["height"],
        from_width=spec["from_width"],
        to_width=spec["to_width"],
        step=spec["step"],
    )
    include_screenshot = True
    viewport_reports: list[dict[str, Any]] = []
    write_json_report(spec["run_manifest"], manifest_path)

    async with ChromiumHarness(headless=not spec["headed"]) as browser:
        for target in spec["check_targets"]:
            selected_scenarios = _select_scenarios(target.ruleset, spec["scenario"])
            for viewport in viewport_configs:
                scenario_runs: list[dict[str, Any]] = []
                for scenario in selected_scenarios:
                    scenario_rules = [rule for rule in target.ruleset.rules if rule.scenario == scenario.scenario_id]
                    if not scenario_rules:
                        continue
                    scenario_run = await _run_check_scenario(
                        browser,
                        viewport=viewport,
                        scenario=scenario,
                        rules=scenario_rules,
                        artifact_dir=artifact_dir,
                        include_screenshot=include_screenshot,
                        save_even_on_success=spec["screenshot"],
                        url=target.url,
                        wait_until=spec["wait_until"],
                        delay_ms=spec["delay_ms"],
                        full_page_screenshot=spec["full_page_screenshot"],
                        design_config=spec["design_config"],
                    )
                    scenario_runs.append(scenario_run)
                viewport_reports.append(
                    {
                        "viewport": viewport.as_metadata(),
                        "ok": all(run["ok"] for run in scenario_runs),
                        "scenario_runs": scenario_runs,
                        "host_id": target.host_id,
                        "component_id": target.component_id,
                        "contract_path": target.contract_path,
                        "source_path": target.source_path,
                        "source_kind": target.source_kind,
                        "url": target.url,
                    }
                )

    summary = build_v4_report(
        ruleset_path=spec["source_path"],
        out_dir=out_dir,
        viewport_reports=viewport_reports,
        design_config=design_config_to_dict(spec["design_config"]),
        run_manifest_path=str(manifest_path),
        score_entry=spec["score_entry"],
    )
    bundle = build_repair_bundle(summary)
    prompt = build_repair_prompt(bundle)
    write_json_report(summary, report_path)
    write_json_report(bundle, bundle_path)
    write_text_report(prompt, prompt_path)
    return {
        "summary": summary,
        "bundle": bundle,
        "prompt": prompt,
        "out_dir": str(out_dir),
        "report_path": str(report_path),
        "bundle_path": str(bundle_path),
        "prompt_path": str(prompt_path),
        "manifest_path": str(manifest_path),
    }


def _build_viewports(args: argparse.Namespace) -> list[ViewportConfig]:
    return _build_viewports_from_values(
        width=args.width,
        height=args.height,
        from_width=args.from_width,
        to_width=args.to_width,
        step=args.step,
    )


def _build_viewports_from_values(
    *,
    width: int,
    height: int,
    from_width: int | None,
    to_width: int | None,
    step: int,
) -> list[ViewportConfig]:
    if from_width is None and to_width is None:
        return [ViewportConfig(width=width, height=height)]
    if from_width is None or to_width is None:
        raise SystemExit("both --from-width and --to-width are required for a sweep")
    sweep = SweepSpec(start=from_width, stop=to_width, step=step, height=height)
    return list(sweep.iter_viewports())


def _resolve_check_spec(args: argparse.Namespace) -> dict[str, Any]:
    if args.replay_manifest:
        manifest = json.loads(Path(args.replay_manifest).read_text())
        return _check_spec_from_manifest(args, manifest)

    if not args.rules:
        raise SystemExit("`check` requires `--rules` unless `--replay-manifest` is provided")

    source_path = str(Path(args.rules).resolve())
    check_targets = _load_check_targets(Path(args.rules), url=args.url)
    design_config = _resolve_design_config(args.design_config, start_paths=[Path(item.source_path) for item in check_targets], cwd=Path.cwd())
    score_entry = _resolve_score_entry(_resolve_out_dir(args.out_dir))
    run_manifest = _build_run_manifest(
        source_path=source_path,
        check_targets=check_targets,
        design_config=design_config,
        width=args.width,
        height=args.height,
        from_width=args.from_width,
        to_width=args.to_width,
        step=args.step,
        scenario=args.scenario,
        screenshot=args.screenshot,
        wait_until=args.wait_until,
        delay_ms=args.delay_ms,
        full_page_screenshot=args.full_page_screenshot,
        out_dir=_resolve_out_dir(args.out_dir),
        score_entry=score_entry,
    )
    return {
        "source_path": source_path,
        "check_targets": check_targets,
        "design_config": design_config,
        "score_entry": score_entry,
        "run_manifest": run_manifest,
        "out_dir": args.out_dir,
        "width": args.width,
        "height": args.height,
        "from_width": args.from_width,
        "to_width": args.to_width,
        "step": args.step,
        "scenario": args.scenario,
        "screenshot": args.screenshot,
        "wait_until": args.wait_until,
        "delay_ms": args.delay_ms,
        "full_page_screenshot": args.full_page_screenshot,
        "headed": args.headed,
    }


def _check_spec_from_manifest(args: argparse.Namespace, manifest: dict[str, Any]) -> dict[str, Any]:
    out_dir = args.out_dir or manifest.get("out_dir")
    design_config_path = args.design_config or manifest.get("design_config_path")
    design_config = _resolve_design_config(design_config_path, start_paths=[], cwd=Path.cwd())
    check_targets = [
        CheckTarget(
            url=str(item["url"]),
            ruleset=_load_rules_for_manifest_target(item),
            source_path=str(item["source_path"]),
            source_kind=str(item["source_kind"]),
            host_id=item.get("host_id"),
            component_id=item.get("component_id"),
            contract_path=item.get("contract_path"),
        )
        for item in manifest.get("check_targets", [])
    ]
    score_entry = manifest.get("score_entry")
    replay_manifest = {
        **manifest,
        "replayed_from": str(Path(args.replay_manifest).resolve()) if args.replay_manifest else None,
        "out_dir": str(_resolve_out_dir(out_dir)),
    }
    return {
        "source_path": str(manifest["source_path"]),
        "check_targets": check_targets,
        "design_config": design_config,
        "score_entry": score_entry,
        "run_manifest": replay_manifest,
        "out_dir": out_dir,
        "width": int(manifest["viewport"]["width"]),
        "height": int(manifest["viewport"]["height"]),
        "from_width": manifest["viewport"].get("from_width"),
        "to_width": manifest["viewport"].get("to_width"),
        "step": int(manifest["viewport"]["step"]),
        "scenario": manifest.get("scenario"),
        "screenshot": bool(manifest.get("screenshot")),
        "wait_until": str(manifest["navigation"]["wait_until"]),
        "delay_ms": int(manifest["navigation"]["delay_ms"]),
        "full_page_screenshot": bool(manifest["navigation"]["full_page_screenshot"]),
        "headed": bool(args.headed),
    }


def _build_case_check_spec(case: dict[str, Any], *, page_path: Path, out_dir: Path) -> dict[str, Any]:
    rules_path = resolve_manifest_path(case, str(case["rules"]))
    check_targets = _load_check_targets(rules_path, url=page_path.resolve().as_uri())
    design_config_path = case.get("design_config")
    design_config = _resolve_design_config(
        str(resolve_manifest_path(case, design_config_path)) if isinstance(design_config_path, str) else None,
        start_paths=[rules_path],
        cwd=Path.cwd(),
    )
    check = case.get("check", {})
    if not isinstance(check, dict):
        raise ValueError(f"calibration case `{case['id']}` check config must be a mapping")
    width = int(check.get("width", 1280))
    height = int(check.get("height", 900))
    from_width = int(check["from_width"]) if "from_width" in check else None
    to_width = int(check["to_width"]) if "to_width" in check else None
    step = int(check.get("step", 16))
    scenario = check.get("scenario")
    out_dir = _resolve_out_dir(str(out_dir))
    run_manifest = _build_run_manifest(
        source_path=str(rules_path),
        check_targets=check_targets,
        design_config=design_config,
        width=width,
        height=height,
        from_width=from_width,
        to_width=to_width,
        step=step,
        scenario=str(scenario) if isinstance(scenario, str) else None,
        screenshot=False,
        wait_until=str(check.get("wait_until", "load")),
        delay_ms=int(check.get("delay_ms", 250)),
        full_page_screenshot=bool(check.get("full_page_screenshot", False)),
        out_dir=out_dir,
        score_entry=None,
    )
    return {
        "source_path": str(rules_path),
        "check_targets": check_targets,
        "design_config": design_config,
        "score_entry": None,
        "run_manifest": run_manifest,
        "out_dir": str(out_dir),
        "width": width,
        "height": height,
        "from_width": from_width,
        "to_width": to_width,
        "step": step,
        "scenario": str(scenario) if isinstance(scenario, str) else None,
        "screenshot": False,
        "wait_until": str(check.get("wait_until", "load")),
        "delay_ms": int(check.get("delay_ms", 250)),
        "full_page_screenshot": bool(check.get("full_page_screenshot", False)),
        "headed": False,
    }


def _load_check_targets(path: Path, *, url: str | None) -> list[CheckTarget]:
    resolved = path.resolve()
    if resolved.is_dir():
        if url is not None:
            raise SystemExit("contract directories use their own host matrix; do not pass a positional url")
        contract_paths = sorted(resolved.rglob("*.cassius-component.yaml"))
        if not contract_paths:
            raise SystemExit(f"no component contracts found under {resolved}")
        targets: list[CheckTarget] = []
        for contract_path in contract_paths:
            contract = load_component_contract(contract_path)
            targets.extend(_targets_for_contract(contract, cli_url=None))
        return targets
    if not resolved.exists():
        raise SystemExit(f"rules path not found: {resolved}")
    if resolved.name.endswith(".cassius-component.yaml"):
        contract = load_component_contract(resolved)
        return _targets_for_contract(contract, cli_url=url)
    ruleset = load_ruleset(resolved)
    if url is None:
        raise SystemExit("page rulesets require a positional url")
    return [
        CheckTarget(
            url=url,
            ruleset=ruleset,
            source_path=str(resolved),
            source_kind="ruleset",
        )
    ]


def _targets_for_contract(contract: ComponentContract, *, cli_url: str | None) -> list[CheckTarget]:
    hosts = list(contract.hosts)
    if cli_url is not None:
        hosts = [ContractHost(host_id="cli-url", url=cli_url)]
    if not hosts:
        raise SystemExit(f"contract `{contract.component_id}` does not define any hosts and no positional url was provided")
    scenarios, rules = expand_contract_rules(contract)
    ruleset = Ruleset(version=contract.version, rules=rules, scenarios=(Scenario(scenario_id="initial", steps=()),) + tuple(item for item in scenarios if item.scenario_id != "initial"), source_path=contract.source_path)
    targets: list[CheckTarget] = []
    for host in hosts:
        targets.append(
            CheckTarget(
                url=resolve_contract_host(contract, host),
                ruleset=Ruleset(
                    version=ruleset.version,
                    rules=tuple(
                        replace(rule, host_id=host.host_id, contract_path=contract.source_path, component_id=contract.component_id)
                        for rule in ruleset.rules
                    ),
                    scenarios=ruleset.scenarios,
                    source_path=ruleset.source_path,
                ),
                source_path=str(Path(contract.source_path or "").resolve()),
                source_kind="contract",
                host_id=host.host_id,
                component_id=contract.component_id,
                contract_path=contract.source_path,
            )
        )
    return targets


def _load_rules_for_manifest_target(item: dict[str, Any]) -> Ruleset:
    source_kind = str(item["source_kind"])
    source_path = Path(str(item["source_path"]))
    if source_kind == "ruleset":
        return load_ruleset(source_path)
    contract = load_component_contract(source_path)
    scenarios, rules = expand_contract_rules(contract)
    host_id = item.get("host_id")
    return Ruleset(
        version=contract.version,
        rules=tuple(
            replace(rule, host_id=host_id, contract_path=contract.source_path, component_id=contract.component_id)
            for rule in rules
        ),
        scenarios=(Scenario(scenario_id="initial", steps=()),) + tuple(item for item in scenarios if item.scenario_id != "initial"),
        source_path=contract.source_path,
    )


def _resolve_design_config(design_config_arg: str | None, *, start_paths: list[Path], cwd: Path) -> DesignConfig | None:
    if design_config_arg:
        return load_design_config(design_config_arg)
    return discover_design_config(cwd=cwd, start_paths=start_paths)


def _resolve_score_entry(out_dir: Path) -> dict[str, Any] | None:
    repo_root = _find_repo_root(out_dir)
    if repo_root is None:
        return None
    topology, suite = load_governed_scoring(repo_root)
    if topology is None or suite is None:
        return None
    report_path = (out_dir / "report.json").resolve()
    entry = match_governed_suite_entry(report_path, repo_root=repo_root, suite=suite)
    if entry is None:
        return None
    return {
        "id": entry["id"],
        "title": entry["title"],
        "profile": entry["profile"],
        "group": entry["group"],
    }


def _find_repo_root(path: Path) -> Path | None:
    resolved = path.resolve()
    current = resolved if resolved.is_dir() else resolved.parent
    while True:
        if (current / ".git").exists() or (current / "pyproject.toml").exists():
            return current
        if current.parent == current:
            return None
        current = current.parent


def _build_run_manifest(
    *,
    source_path: str,
    check_targets: list[CheckTarget],
    design_config: DesignConfig | None,
    width: int,
    height: int,
    from_width: int | None,
    to_width: int | None,
    step: int,
    scenario: str | None,
    screenshot: bool,
    wait_until: str,
    delay_ms: int,
    full_page_screenshot: bool,
    out_dir: Path,
    score_entry: dict[str, Any] | None,
) -> dict[str, Any]:
    return {
        "manifest_version": 1,
        "source_path": source_path,
        "check_targets": [
            {
                "url": target.url,
                "source_path": target.source_path,
                "source_kind": target.source_kind,
                "host_id": target.host_id,
                "component_id": target.component_id,
                "contract_path": target.contract_path,
            }
            for target in check_targets
        ],
        "design_config_path": design_config.path if design_config is not None else None,
        "design_config": design_config_to_dict(design_config),
        "viewport": {
            "width": width,
            "height": height,
            "from_width": from_width,
            "to_width": to_width,
            "step": step,
        },
        "scenario": scenario,
        "screenshot": screenshot,
        "navigation": {
            "wait_until": wait_until,
            "delay_ms": delay_ms,
            "full_page_screenshot": full_page_screenshot,
        },
        "out_dir": str(out_dir),
        "score_entry": score_entry,
    }


async def _run_check_scenario(
    browser: ChromiumHarness,
    *,
    viewport: ViewportConfig,
    scenario: Any,
    rules: list[Rule],
    artifact_dir: Path,
    include_screenshot: bool,
    save_even_on_success: bool,
    url: str,
    wait_until: str,
    delay_ms: int,
    full_page_screenshot: bool,
    design_config: DesignConfig | None,
) -> dict[str, Any]:
    snapshot_rules = [rule for rule in rules if rule.evaluation_mode == "snapshot"]
    live_rules = [rule for rule in rules if rule.evaluation_mode == "live"]

    title = ""
    page_url = url
    result_by_rule: dict[str, RuleResult] = {}
    artifact_by_rule: dict[str, str] = {}
    snapshot_png: bytes | None = None
    live_png: bytes | None = None
    advisory_snapshot: Any | None = None
    advisories: list[dict[str, Any]] = []
    scenario_traces: dict[str, dict[str, Any] | None] = {"snapshot": None, "live": None}
    scenario_error: str | None = None
    instrumentation_summary: dict[str, Any] | None = None

    if snapshot_rules:
        try:
            snapshot, snapshot_png, scenario_trace = await _capture_scenario_snapshot(
                browser,
                url=page_url,
                viewport=viewport,
                scenario=scenario,
                wait_until=wait_until,
                delay_ms=delay_ms,
                include_screenshot=include_screenshot,
                full_page_screenshot=full_page_screenshot,
            )
            scenario_traces["snapshot"] = _scenario_trace_dict(scenario_trace)
            checker = PropertyChecker(snapshot)
            for rule in snapshot_rules:
                result_by_rule[rule.rule_id] = checker.evaluate_rule(rule)
            title = snapshot.metadata.title
            page_url = snapshot.metadata.url
            advisory_snapshot = snapshot
            instrumentation_summary = _instrumentation_summary(snapshot)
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
                url=page_url,
                viewport=viewport,
                scenario=scenario,
                rules=live_rules,
                wait_until=wait_until,
                delay_ms=delay_ms,
                include_screenshot=include_screenshot,
                full_page_screenshot=full_page_screenshot,
            )
            scenario_traces["live"] = _scenario_trace_dict(scenario_trace)
            for result in live_results:
                result_by_rule[result.rule_id] = result
            if not title:
                title = snapshot.metadata.title
                page_url = snapshot.metadata.url
            if advisory_snapshot is None:
                advisory_snapshot = snapshot
            if instrumentation_summary is None:
                instrumentation_summary = _instrumentation_summary(snapshot)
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
        advisories = detect_visual_advisories(advisory_snapshot, design_config=design_config)
        advisories = _merge_advisories(
            advisories,
            await _capture_live_visual_advisories(
                browser,
                url=page_url,
                viewport=viewport,
                scenario=scenario,
                wait_until=wait_until,
                delay_ms=delay_ms,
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
        "url": page_url,
        "title": title,
        "scenario_traces": scenario_traces,
        "scenario_trace": _preferred_scenario_trace(scenario_traces),
        "first_failed_step": _first_failed_step(_preferred_scenario_trace(scenario_traces)),
        "scenario_error": scenario_error,
        "instrumentation": instrumentation_summary,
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
                origin=rule.origin,
                component_id=rule.component_id,
                contract_path=rule.contract_path,
                host_id=rule.host_id,
                query=query_to_dict(rule.query),
                component_query=query_to_dict(rule.component) if rule.component is not None else None,
                root_query=query_to_dict(rule.root_query) if rule.root_query is not None else None,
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


def _run_snapshot_calibration_case(case: dict[str, Any], *, out_dir: Path) -> tuple[dict[str, Any], Path]:
    snapshot_path = resolve_manifest_path(case, str(case["source_snapshot"]))
    rules_path = resolve_manifest_path(case, str(case["rules"]))
    ruleset = load_ruleset(rules_path)
    if any(rule.evaluation_mode != "snapshot" for rule in ruleset.rules):
        raise ValueError(f"snapshot calibration case `{case['id']}` cannot include live rules")
    snapshot = load_snapshot(snapshot_path)
    checker = PropertyChecker(snapshot)
    scenario_run = {
        "scenario_id": "initial",
        "description": None,
        "ok": True,
        "url": snapshot.metadata.url,
        "title": snapshot.metadata.title,
        "scenario_traces": {"snapshot": None, "live": None},
        "scenario_trace": None,
        "first_failed_step": None,
        "scenario_error": None,
        "instrumentation": _instrumentation_summary(snapshot),
        "advisories": detect_visual_advisories(snapshot),
        "rule_results": [{**asdict(checker.evaluate_rule(rule)), "artifact_path": None} for rule in ruleset.rules],
    }
    scenario_run["ok"] = all(item["ok"] for item in scenario_run["rule_results"])
    viewport_reports = [
        {
            "viewport": {
                "width": snapshot.metadata.viewport_width,
                "height": snapshot.metadata.viewport_height,
                "device_scale_factor": snapshot.metadata.device_scale_factor,
                "is_mobile": False,
                "has_touch": False,
                "color_scheme": None,
                "reduced_motion": None,
                "locale": None,
                "timezone_id": None,
                "user_agent": None,
            },
            "ok": scenario_run["ok"],
            "scenario_runs": [scenario_run],
            "host_id": None,
            "component_id": None,
            "contract_path": None,
            "source_path": str(rules_path),
            "source_kind": "ruleset",
            "url": snapshot.metadata.url,
        }
    ]
    summary = build_v4_report(
        ruleset_path=str(rules_path),
        out_dir=out_dir,
        viewport_reports=viewport_reports,
        design_config=None,
        run_manifest_path=None,
        score_entry=None,
    )
    bundle = build_repair_bundle(summary)
    prompt = build_repair_prompt(bundle)
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / "report.json"
    write_json_report(summary, report_path)
    write_json_report(bundle, out_dir / "repair-bundle.json")
    write_text_report(prompt, out_dir / "repair-prompt.md")
    return summary, report_path


def _evaluate_calibration_governance(base_dir: Path, payload: dict[str, Any]) -> dict[str, Any]:
    candidate_root = base_dir.resolve()
    if (candidate_root / "thresholds.yaml").exists():
        calibration_root = candidate_root
    else:
        repo_root = _find_repo_root(candidate_root) or candidate_root
        calibration_root = repo_root / "examples" / "stress-catalog" / "calibration"
    thresholds_path = calibration_root / "thresholds.yaml"
    if not thresholds_path.exists():
        return {"ok": True, "errors": [], "thresholds_path": None}
    try:
        import yaml
    except ImportError:  # pragma: no cover - depends on local environment
        return {"ok": True, "errors": [], "thresholds_path": str(thresholds_path)}

    thresholds = yaml.safe_load(thresholds_path.read_text()) or {}
    errors: list[str] = []
    surfaces = payload.get("surfaces", {})
    for surface_name, floor in (thresholds.get("surface_floors", {}) or {}).items():
        actual = surfaces.get(surface_name, {})
        min_precision = float(floor.get("min_precision", 0.0))
        min_recall = float(floor.get("min_recall", 0.0))
        if float(actual.get("precision", 0.0)) < min_precision:
            errors.append(
                f"{surface_name} precision regressed below floor: {float(actual.get('precision', 0.0)):.3f} < {min_precision:.3f}"
            )
        if float(actual.get("recall", 0.0)) < min_recall:
            errors.append(
                f"{surface_name} recall regressed below floor: {float(actual.get('recall', 0.0)):.3f} < {min_recall:.3f}"
            )
    signal_rows = {str(item.get("signal_key")): item for item in payload.get("signals", []) if isinstance(item, dict)}
    for signal_key, budget in (thresholds.get("signal_false_positive_budgets", {}) or {}).items():
        actual = signal_rows.get(signal_key)
        if actual is None:
            errors.append(f"required calibration signal missing from results: {signal_key}")
            continue
        if int(actual.get("fp", 0)) > int(budget):
            errors.append(
                f"{signal_key} exceeded false-positive budget: {int(actual.get('fp', 0))} > {int(budget)}"
            )
    return {
        "ok": not errors,
        "errors": errors,
        "thresholds_path": str(thresholds_path),
    }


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


def _instrumentation_summary(snapshot: Any) -> dict[str, Any] | None:
    instrumentation = getattr(snapshot, "instrumentation", None)
    if instrumentation is None:
        return None
    return {
        "version": instrumentation.version,
        "state_available": instrumentation.state_available,
        "hints_available": instrumentation.hints_available,
        "hint_keys": sorted(instrumentation.hints.keys()),
        "error_count": len(instrumentation.errors),
        "errors": list(instrumentation.errors),
    }


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "handler"):
        parser.print_help()
        return 2
    return asyncio.run(args.handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
