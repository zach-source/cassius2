from __future__ import annotations

import argparse
import asyncio
import json

from .. import service

_looks_like_snapshot_path = service._looks_like_snapshot_path
_merge_advisories = service._merge_advisories
_build_summary = service._build_summary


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
    check.add_argument(
        "--rules",
        help="path to a YAML ruleset, component contract, or contract directory",
    )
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

    synthesize = subparsers.add_parser(
        "synthesize",
        help="generate starter rules and component contracts from a page or snapshot",
    )
    synthesize.add_argument("source", help="page URL or snapshot JSON to analyze")
    _add_capture_arguments(synthesize)
    synthesize.add_argument("--out", required=True, help="path for the generated page rules YAML")
    synthesize.add_argument(
        "--contracts-out",
        help="directory for generated component contract YAML seeds",
    )
    synthesize.add_argument("--report-out", help="optional synthesis JSON report path")
    synthesize.add_argument("--design-config", help="optional cassius.design.yaml override")
    synthesize.set_defaults(handler=_handle_synthesize)

    compare = subparsers.add_parser(
        "compare",
        help="compare two cassius2 reports or output directories",
    )
    compare.add_argument("--before", required=True, help="before report.json path or check output directory")
    compare.add_argument("--after", required=True, help="after report.json path or check output directory")
    compare.add_argument("--out", required=True, help="directory for delta.json and delta.md")
    compare.set_defaults(handler=_handle_compare)

    calibrate = subparsers.add_parser(
        "calibrate",
        help="run governed calibration cases and measure signal precision/recall",
    )
    calibrate.add_argument("--manifest", required=True, help="path to a calibration manifest YAML")
    calibrate.add_argument(
        "--out",
        required=True,
        help="directory for calibration.json, calibration.md, and case-results.json",
    )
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
    result = await service.run_capture(
        url=args.url,
        out=args.out,
        screenshot_out=args.screenshot_out,
        width=args.width,
        height=args.height,
        wait_until=args.wait_until,
        delay_ms=args.delay_ms,
        headed=args.headed,
        full_page_screenshot=args.full_page_screenshot,
    )
    print(f"wrote snapshot to {result['snapshot_path']}")
    if result["screenshot_path"] is not None:
        print(f"wrote screenshot to {result['screenshot_path']}")
    return 0


async def _handle_inspect(args: argparse.Namespace) -> int:
    result = await service.run_inspect(
        source=args.source,
        json_out=args.json_output,
        width=args.width,
        height=args.height,
        wait_until=args.wait_until,
        delay_ms=args.delay_ms,
        headed=args.headed,
        full_page_screenshot=args.full_page_screenshot,
    )
    if result["json_path"] is not None:
        print(f"wrote summary to {result['json_path']}")
    print(json.dumps(result["summary"], indent=2, sort_keys=True))
    return 0


async def _handle_check(args: argparse.Namespace) -> int:
    spec = service.resolve_check_spec(
        url=args.url,
        rules=args.rules,
        scenario=args.scenario,
        replay_manifest=args.replay_manifest,
        design_config=args.design_config,
        out_dir=args.out_dir,
        width=args.width,
        height=args.height,
        from_width=args.from_width,
        to_width=args.to_width,
        step=args.step,
        screenshot=args.screenshot,
        wait_until=args.wait_until,
        delay_ms=args.delay_ms,
        headed=args.headed,
        full_page_screenshot=args.full_page_screenshot,
    )
    result = await service.run_check_spec(spec)
    print(f"wrote run manifest to {result['manifest_path']}")
    print(f"wrote report to {result['report_path']}")
    print(f"wrote repair bundle to {result['bundle_path']}")
    print(f"wrote repair prompt to {result['prompt_path']}")
    service.print_summary(result["summary"])
    return 0 if result["summary"]["ok"] else 1


async def _handle_synthesize(args: argparse.Namespace) -> int:
    result = await service.run_synthesize(
        source=args.source,
        out=args.out,
        contracts_out=args.contracts_out,
        report_out=args.report_out,
        design_config=args.design_config,
        width=args.width,
        height=args.height,
        wait_until=args.wait_until,
        delay_ms=args.delay_ms,
        headed=args.headed,
        full_page_screenshot=args.full_page_screenshot,
    )
    print(f"wrote generated rules to {result['rules_path']}")
    if args.contracts_out:
        print(f"wrote {result['contract_count']} generated contracts to {args.contracts_out}")
    if result["report_path"] is not None:
        print(f"wrote synthesis report to {result['report_path']}")
    return 0


async def _handle_compare(args: argparse.Namespace) -> int:
    result = await service.run_compare(before=args.before, after=args.after, out=args.out)
    print(f"wrote delta to {result['delta_path']}")
    print(f"wrote delta markdown to {result['delta_md_path']}")
    return 0


async def _handle_calibrate(args: argparse.Namespace) -> int:
    result = await service.run_calibrate(manifest=args.manifest, out=args.out)
    print(f"wrote calibration report to {result['calibration_path']}")
    print(f"wrote calibration markdown to {result['calibration_md_path']}")
    print(f"wrote case results to {result['case_results_path']}")
    return 0 if result["governance"]["ok"] else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "handler"):
        parser.print_help()
        return 2
    return asyncio.run(args.handler(args))


if __name__ == "__main__":
    raise SystemExit(main())
