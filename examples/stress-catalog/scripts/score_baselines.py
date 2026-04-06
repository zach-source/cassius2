from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
from typing import Any

import yaml


CATALOG_ROOT = Path(__file__).resolve().parents[1]
BASELINE_ROOT = CATALOG_ROOT / "baselines"
REPO_ROOT = CATALOG_ROOT.parents[1]
DEFAULT_CASSIUS2_BIN = REPO_ROOT / ".venv" / "bin" / "cassius2"


@dataclass(frozen=True)
class VariantConfig:
    css_append: str = ""
    replacements: tuple[tuple[str, str], ...] = ()


def load_manifest() -> list[dict[str, Any]]:
    data = yaml.safe_load((BASELINE_ROOT / "manifest.yaml").read_text()) or []
    if not isinstance(data, list):
        raise ValueError("baseline manifest must be a list")
    return data


def parse_variant_config(payload: dict[str, Any] | None) -> VariantConfig:
    payload = payload or {}
    css_append = str(payload.get("css_append", ""))
    replacements: list[tuple[str, str]] = []
    for item in payload.get("replacements", []):
        if not isinstance(item, dict) or "old" not in item or "new" not in item:
            raise ValueError(f"invalid replacement entry: {item!r}")
        replacements.append((str(item["old"]), str(item["new"])))
    return VariantConfig(css_append=css_append, replacements=tuple(replacements))


def apply_variant(source: str, config: VariantConfig) -> str:
    content = source
    for old, new in config.replacements:
        if old not in content:
            raise ValueError(f"replacement target not found: {old[:80]!r}")
        content = content.replace(old, new, 1)
    if config.css_append.strip():
        marker = "</style>"
        if marker not in content:
            raise ValueError("page is missing </style> for css injection")
        injection = f"\n{config.css_append.rstrip()}\n"
        content = content.replace(marker, injection + marker, 1)
    return content


def write_variant_page(entry: dict[str, Any], *, label: str, out_root: Path) -> Path:
    source_path = (CATALOG_ROOT / entry["source_page"]).resolve()
    source = source_path.read_text()
    config = parse_variant_config(entry.get(label))
    variant_html = apply_variant(source, config)
    page_path = out_root / "generated" / f"{entry['id']}-{label}.html"
    page_path.parent.mkdir(parents=True, exist_ok=True)
    page_path.write_text(variant_html)
    return page_path


def build_command(entry: dict[str, Any], *, label: str, page_path: Path, cassius2_bin: Path, out_root: Path) -> list[str]:
    rules = (CATALOG_ROOT / entry["rules"]).resolve()
    out_dir = out_root / f"{entry['id']}-{label}"
    config = entry.get("check", {})
    command = [
        str(cassius2_bin),
        "check",
        page_path.resolve().as_uri(),
        "--rules",
        str(rules),
        "--out-dir",
        str(out_dir),
        "--wait-until",
        "load",
    ]
    if "width" in config:
        command.extend(["--width", str(config["width"])])
    else:
        command.extend(
            [
                "--from-width",
                str(config["from_width"]),
                "--to-width",
                str(config["to_width"]),
                "--step",
                str(config["step"]),
            ]
        )
    if "height" in config:
        command.extend(["--height", str(config["height"])])
    return command


def advisory_penalty(advisory: dict[str, Any]) -> float:
    kind = advisory.get("kind", "")
    metrics = advisory.get("observed_metrics", {}) or {}
    base_weights = {
        "chrome-overweight": 8.0,
        "working-surface-below-fold": 10.0,
        "hero-band-underfilled": 9.0,
        "headline-measure-too-narrow": 8.0,
        "heading-block-underfilled": 7.0,
        "heading-stack-gap-too-tight": 7.0,
        "reading-measure-too-wide": 4.0,
        "spacing-scale-fragmented": 3.0,
        "spacing-token-drift": 3.0,
        "typography-ramp-fragmented": 3.0,
        "typography-ramp-drift": 3.0,
        "radius-shadow-token-drift": 4.0,
        "hit-target-below-system-minimum": 8.0,
        "heading-scale-too-flat": 4.0,
        "control-cluster-overcrowded": 5.0,
        "chart-label-gap-too-tight": 10.0,
        "chart-annotation-on-mark": 10.0,
        "hero-split-balance": 10.0,
        "media-cropped-in-opening-band": 10.0,
        "panel-underfilled-vertical": 8.0,
    }
    penalty = base_weights.get(kind, 3.0)
    if kind == "chrome-overweight":
        penalty += max(0.0, (float(metrics.get("surface_top_ratio", 0.45)) - 0.45) * 24.0)
    elif kind == "working-surface-below-fold":
        top_ratio = float(metrics.get("surface_top_ratio", 0.85))
        penalty += max(0.0, (top_ratio - 0.85) * 28.0)
    elif kind == "hero-band-underfilled":
        unused = float(metrics.get("unused_right_ratio", 0.18))
        content = float(metrics.get("content_width_ratio", 0.66))
        penalty += max(0.0, (unused - 0.18) * 18.0)
        penalty += max(0.0, (0.66 - content) * 18.0)
    elif kind == "headline-measure-too-narrow":
        penalty += max(0.0, (0.58 - float(metrics.get("max_line_width_ratio", 0.58))) * 28.0)
    elif kind == "heading-block-underfilled":
        penalty += max(0.0, (0.64 - float(metrics.get("max_line_width_ratio", 0.64))) * 24.0)
    elif kind == "heading-stack-gap-too-tight":
        penalty += max(0.0, (4.0 - float(metrics.get("gap_px", 4.0))) * 1.5)
    elif kind == "reading-measure-too-wide":
        penalty += max(0.0, (float(metrics.get("line_width_ratio", 0.65)) - 0.65) * 24.0)
    elif kind == "spacing-token-drift":
        penalty += max(0.0, (len(metrics.get("off_grid_values") or []) - 2) * 1.4)
    elif kind == "typography-ramp-drift":
        penalty += max(0.0, (float(metrics.get("micro_step_count", 2.0)) - 2.0) * 2.0)
    elif kind == "radius-shadow-token-drift":
        penalty += max(0.0, (len(metrics.get("off_token_radius_values") or []) + len(metrics.get("off_token_shadow_values") or []) - 1) * 2.0)
    elif kind == "hit-target-below-system-minimum":
        penalty += max(
            0.0,
            ((float(metrics.get("min_width", 44.0)) - float(metrics.get("actual_width", 44.0))) + (float(metrics.get("min_height", 44.0)) - float(metrics.get("actual_height", 44.0)))) * 0.75,
        )
    elif kind == "chart-label-gap-too-tight":
        penalty += max(0.0, (3.0 - float(metrics.get("gap_px", 3.0))) * 2.0)
    elif kind == "chart-annotation-on-mark":
        penalty += max(0.0, (4.0 - float(metrics.get("clearance_px", 4.0))) * 2.0)
    elif kind == "hero-split-balance":
        penalty += max(0.0, (0.38 - float(metrics.get("copy_width_ratio", 0.38))) * 40.0)
    elif kind == "media-cropped-in-opening-band":
        penalty += max(0.0, (0.95 - float(metrics.get("visible_area_ratio", 0.95))) * 40.0)
    return penalty


def score_report_payload(report: dict[str, Any]) -> dict[str, Any]:
    rules = report.get("rules", [])
    failed_rules = [rule for rule in rules if not rule.get("ok", False)]
    repair_targets = report.get("repair_targets", [])
    advisories = report.get("advisories", [])
    advisory_counts = Counter(advisory.get("kind", "unknown") for advisory in advisories)
    penalty = 0.0
    penalty += len(failed_rules) * 35.0
    penalty += len(repair_targets) * 10.0
    penalty += sum(advisory_penalty(advisory) for advisory in advisories)
    score = max(0.0, 100.0 - penalty)
    return {
        "score": round(score, 2),
        "failed_rule_count": len(failed_rules),
        "repair_target_count": len(repair_targets),
        "advisory_count": len(advisories),
        "advisory_counts": dict(sorted(advisory_counts.items())),
    }


def summarize_report(report_path: Path) -> dict[str, Any]:
    report = json.loads(report_path.read_text())
    summary = score_report_payload(report)
    summary["ok"] = bool(report.get("ok", False))
    summary["report_path"] = str(report_path.resolve())
    return summary


def render_markdown(scoreboard: dict[str, Any]) -> str:
    lines = [
        "# Stress Baseline Scoreboard",
        "",
        f"- Cases: {scoreboard['summary']['case_count']}",
        f"- Coverage gaps: {scoreboard['summary']['coverage_gap_count']}",
        "",
        "| Case | Corrected | Bad | Delta | Coverage Gap | Notes |",
        "| --- | ---: | ---: | ---: | --- | --- |",
    ]
    for case in scoreboard["cases"]:
        lines.append(
            f"| {case['title']} | {case['corrected']['score']:.2f} | {case['bad']['score']:.2f} | "
            f"{case['score_delta']:.2f} | {'yes' if case['coverage_gap'] else 'no'} | {case['note']} |"
        )
    lines.append("")
    lines.append("## Details")
    lines.append("")
    for case in scoreboard["cases"]:
        lines.append(f"### {case['title']}")
        lines.append("")
        lines.append(f"- Id: `{case['id']}`")
        lines.append(f"- Corrected score: `{case['corrected']['score']:.2f}`")
        lines.append(f"- Bad score: `{case['bad']['score']:.2f}`")
        lines.append(f"- Delta: `{case['score_delta']:.2f}`")
        lines.append(f"- Coverage gap: `{'yes' if case['coverage_gap'] else 'no'}`")
        lines.append(f"- Expected signals: `{', '.join(case['expected_signals']) or 'none yet'}`")
        lines.append(f"- Corrected report: `{case['corrected']['report_path']}`")
        lines.append(f"- Bad report: `{case['bad']['report_path']}`")
        lines.append(
            f"- Corrected advisories: `{', '.join(f'{k} ({v})' for k, v in case['corrected']['advisory_counts'].items()) or 'none'}`"
        )
        lines.append(
            f"- Bad advisories: `{', '.join(f'{k} ({v})' for k, v in case['bad']['advisory_counts'].items()) or 'none'}`"
        )
        lines.append("")
    return "\n".join(lines) + "\n"


def run_case(entry: dict[str, Any], *, cassius2_bin: Path, out_root: Path) -> dict[str, Any]:
    case_summary: dict[str, Any] = {
        "id": entry["id"],
        "title": entry["title"],
        "note": entry.get("note", ""),
        "expected_signals": entry.get("expected_signals", []),
    }
    for label in ("corrected", "bad"):
        page_path = write_variant_page(entry, label=label, out_root=out_root)
        command = build_command(entry, label=label, page_path=page_path, cassius2_bin=cassius2_bin, out_root=out_root)
        result = subprocess.run(command, check=False)
        if result.returncode != 0:
            raise RuntimeError(f"{entry['id']} {label} failed with exit code {result.returncode}")
        report_path = out_root / f"{entry['id']}-{label}" / "report.json"
        case_summary[label] = summarize_report(report_path)
        case_summary[label]["page_path"] = str(page_path.resolve())
    case_summary["score_delta"] = round(case_summary["corrected"]["score"] - case_summary["bad"]["score"], 2)
    expect_drop = bool(entry.get("expect_score_drop", False))
    case_summary["coverage_gap"] = expect_drop and case_summary["score_delta"] <= 2.0
    return case_summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run bad-vs-corrected baseline scoring for the stress catalog.")
    parser.add_argument("--case", action="append", default=[], help="Baseline case id to run. Repeat to run multiple.")
    parser.add_argument(
        "--cassius2-bin",
        default=os.environ.get("CASSIUS2_BIN", str(DEFAULT_CASSIUS2_BIN)),
        help="Path to the cassius2 executable.",
    )
    parser.add_argument(
        "--out-root",
        default=str(BASELINE_ROOT / "out"),
        help="Directory for generated variants, reports, and scoreboards.",
    )
    args = parser.parse_args(argv)

    manifest = load_manifest()
    selected = set(args.case or [])
    entries = [entry for entry in manifest if not selected or entry["id"] in selected]
    missing = selected - {entry["id"] for entry in manifest}
    if missing:
        parser.error(f"unknown cases: {', '.join(sorted(missing))}")

    out_root = Path(args.out_root)
    out_root.mkdir(parents=True, exist_ok=True)
    cassius2_bin = Path(args.cassius2_bin)

    cases = [run_case(entry, cassius2_bin=cassius2_bin, out_root=out_root) for entry in entries]
    scoreboard = {
        "summary": {
            "case_count": len(cases),
            "coverage_gap_count": sum(1 for case in cases if case["coverage_gap"]),
        },
        "cases": cases,
    }
    (out_root / "scoreboard.json").write_text(json.dumps(scoreboard, indent=2, sort_keys=True) + "\n")
    (out_root / "scoreboard.md").write_text(render_markdown(scoreboard))

    print(f"wrote baseline scoreboard to {out_root / 'scoreboard.json'}")
    for case in cases:
        print(
            f"{case['id']}: corrected={case['corrected']['score']:.2f} "
            f"bad={case['bad']['score']:.2f} delta={case['score_delta']:.2f} "
            f"coverage_gap={'yes' if case['coverage_gap'] else 'no'}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
