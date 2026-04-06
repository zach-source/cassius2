from __future__ import annotations

from collections import Counter, defaultdict
import json
from pathlib import Path
from typing import Any

import yaml


CATALOG_ROOT = Path(__file__).resolve().parents[1]
SCORING_ROOT = CATALOG_ROOT / "scoring"
BASELINE_ROOT = CATALOG_ROOT / "baselines" / "out"
REPO_ROOT = CATALOG_ROOT.parents[1]


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text())


def advisory_scalar(advisory: dict[str, Any]) -> float:
    kind = advisory.get("kind", "")
    metrics = advisory.get("observed_metrics", {}) or {}
    scale = 1.0
    if kind == "chrome-overweight":
        scale += max(0.0, (float(metrics.get("surface_top_ratio", 0.45)) - 0.45) / 0.25)
    elif kind == "working-surface-below-fold":
        scale += max(0.0, (float(metrics.get("surface_top_ratio", 0.85)) - 0.85) / 0.20)
    elif kind == "hero-band-underfilled":
        scale += max(0.0, (float(metrics.get("unused_right_ratio", 0.18)) - 0.18) / 0.18)
        scale += max(0.0, (0.66 - float(metrics.get("content_width_ratio", 0.66))) / 0.20)
    elif kind == "headline-measure-too-narrow":
        scale += max(0.0, (0.58 - float(metrics.get("max_line_width_ratio", 0.58))) / 0.18)
    elif kind == "heading-block-underfilled":
        scale += max(0.0, (0.64 - float(metrics.get("max_line_width_ratio", 0.64))) / 0.20)
    elif kind == "reading-measure-too-wide":
        scale += max(0.0, (float(metrics.get("line_width_ratio", 0.65)) - 0.65) / 0.16)
    elif kind == "spacing-token-drift":
        off_grid_count = len(metrics.get("off_grid_values") or [])
        scale += max(0.0, (off_grid_count - 2) / 4.0)
    elif kind == "typography-ramp-drift":
        micro_steps = float(metrics.get("micro_step_count", 2.0))
        scale += max(0.0, (micro_steps - 2.0) / 3.0)
    elif kind == "radius-shadow-token-drift":
        radius_count = len(metrics.get("off_token_radius_values") or [])
        shadow_count = len(metrics.get("off_token_shadow_values") or [])
        scale += max(0.0, (radius_count + shadow_count - 1) / 3.0)
    elif kind == "hit-target-below-system-minimum":
        min_width = float(metrics.get("min_width", 44.0))
        min_height = float(metrics.get("min_height", 44.0))
        actual_width = float(metrics.get("actual_width", min_width))
        actual_height = float(metrics.get("actual_height", min_height))
        scale += max(0.0, ((min_width - actual_width) + (min_height - actual_height)) / 24.0)
    return max(0.75, min(scale, 2.0))


def infer_blocking_dimensions(target: dict[str, Any], topology: dict[str, Any]) -> list[str]:
    scope_map = topology.get("blocking_scope_map", {})
    dimensions: list[str] = []
    for scope in target.get("debug_scope", []) or []:
        dimensions.extend(scope_map.get(scope, []))
    if dimensions:
        return dimensions

    rule_id = str(target.get("rule_id", "")).lower()
    expectation_kind = str(target.get("expectation_kind", "")).lower()
    hint = f"{rule_id} {expectation_kind}"
    if any(token in hint for token in ("focus", "reachable", "state", "filter", "search", "select", "value", "count", "attr")):
        return ["interaction_readiness"]
    if any(token in hint for token in ("image", "media")):
        return ["media_legibility"]
    if any(token in hint for token in ("chart", "legend")):
        return ["data_legibility"]
    if any(token in hint for token in ("wrap", "text", "copy")):
        return ["reading_comfort"]
    if any(token in hint for token in ("visible", "viewport", "overflow", "surface", "contained")):
        return ["working_surface", "visual_balance"]
    return ["working_surface"]


def grade_for(score: float, bands: dict[str, float]) -> str:
    ordered = sorted(((label, float(value)) for label, value in bands.items()), key=lambda item: item[1], reverse=True)
    for label, threshold in ordered:
        if score >= threshold:
            return label
    return ordered[-1][0]


def score_example(report: dict[str, Any], profile_name: str, topology: dict[str, Any]) -> dict[str, Any]:
    profile = topology["profiles"][profile_name]
    dimensions = {name: 100.0 for name in topology["dimensions"]}
    advisory_breakdown: Counter[str] = Counter()
    blocking_targets = report.get("repair_targets", [])

    for advisory in report.get("advisories", []):
        kind = advisory.get("kind", "unknown")
        advisory_breakdown[kind] += 1
        scalar = advisory_scalar(advisory)
        confidence = float(advisory.get("confidence", 0.8))
        for dimension, penalty in (topology.get("advisory_penalties", {}).get(kind, {}) or {}).items():
            dimensions[dimension] = max(0.0, dimensions[dimension] - float(penalty) * scalar * (0.75 + 0.25 * confidence))

    blocking_penalties = topology.get("blocking_penalties", {})
    for target in blocking_targets:
        for dimension in infer_blocking_dimensions(target, topology):
            dimensions[dimension] = max(0.0, dimensions[dimension] - float(blocking_penalties.get(dimension, blocking_penalties.get("generic", 28))))

    weighted = 0.0
    for dimension, weight in profile["weights"].items():
        weighted += dimensions[dimension] * float(weight)
    score = round(weighted, 2)
    return {
        "score": score,
        "grade": grade_for(score, topology["bands"]),
        "ok": bool(report.get("ok", False)),
        "blocking_target_count": len(blocking_targets),
        "advisory_count": sum(advisory_breakdown.values()),
        "advisory_counts": dict(sorted(advisory_breakdown.items())),
        "dimension_scores": {key: round(value, 2) for key, value in sorted(dimensions.items())},
    }


def score_coverage(baseline_scoreboard: dict[str, Any], topology: dict[str, Any]) -> dict[str, Any]:
    summary = baseline_scoreboard["summary"]
    cases = baseline_scoreboard["cases"]
    total = int(summary["case_count"])
    gaps = int(summary["coverage_gap_count"])
    gap_score = 100.0 * (1.0 - (gaps / total if total else 0.0))
    target_delta = float(topology.get("coverage", {}).get("delta_target", 5.0))
    delta_score = 0.0
    if cases:
        delta_score = 100.0 * sum(min(max(float(case.get("score_delta", 0.0)), 0.0), target_delta) / target_delta for case in cases) / len(cases)
    combined = round(0.65 * gap_score + 0.35 * delta_score, 2)
    return {
        "case_count": total,
        "coverage_gap_count": gaps,
        "gap_score": round(gap_score, 2),
        "delta_score": round(delta_score, 2),
        "coverage_score": combined,
        "grade": grade_for(combined, topology["bands"]),
    }


def render_markdown(scorecard: dict[str, Any]) -> str:
    lines = [
        "# UI Scorecard",
        "",
        f"- Topology: `{scorecard['topology_name']}`",
        f"- UI quality score: `{scorecard['summary']['ui_quality_score']:.2f}` ({scorecard['summary']['ui_quality_grade']})",
        f"- Baseline coverage score: `{scorecard['summary']['coverage_score']:.2f}` ({scorecard['summary']['coverage_grade']})",
        f"- Composite score: `{scorecard['summary']['composite_score']:.2f}` ({scorecard['summary']['composite_grade']})",
        f"- Examples scored: `{scorecard['summary']['example_count']}`",
        "",
        "## Dimension Averages",
        "",
    ]
    for dimension, score in scorecard["summary"]["dimension_averages"].items():
        lines.append(f"- `{dimension}`: `{score:.2f}`")
    lines.extend(
        [
            "",
            "## Example Scores",
            "",
            "| Example | Profile | Score | Grade | Blocking | Advisories |",
            "| --- | --- | ---: | --- | ---: | ---: |",
        ]
    )
    for example in scorecard["examples"]:
        lines.append(
            f"| {example['title']} | {example['profile']} | {example['score']:.2f} | {example['grade']} | "
            f"{example['blocking_target_count']} | {example['advisory_count']} |"
        )
    lines.extend(
        [
            "",
            "## Baseline Coverage Gaps",
            "",
            "| Case | Delta | Coverage Gap |",
            "| --- | ---: | --- |",
        ]
    )
    for case in scorecard["baseline_cases"]:
        lines.append(f"| {case['title']} | {case['score_delta']:.2f} | {'yes' if case['coverage_gap'] else 'no'} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    topology = load_yaml(SCORING_ROOT / "saaspo-topology.yaml")
    suite = load_yaml(SCORING_ROOT / "suite.yaml")
    baseline_scoreboard = json.loads((BASELINE_ROOT / "scoreboard.json").read_text())
    out_root = SCORING_ROOT / "out"
    out_root.mkdir(parents=True, exist_ok=True)

    examples: list[dict[str, Any]] = []
    dimension_values: dict[str, list[float]] = defaultdict(list)
    profile_values: dict[str, list[float]] = defaultdict(list)
    group_values: dict[str, list[float]] = defaultdict(list)

    for entry in suite:
        report_path = (REPO_ROOT / entry["report"]).resolve()
        report = json.loads(report_path.read_text())
        scored = score_example(report, entry["profile"], topology)
        example = {
            "id": entry["id"],
            "title": entry["title"],
            "group": entry["group"],
            "profile": entry["profile"],
            "report_path": str(report_path),
            **scored,
        }
        examples.append(example)
        profile_values[entry["profile"]].append(example["score"])
        group_values[entry["group"]].append(example["score"])
        for dimension, value in example["dimension_scores"].items():
            dimension_values[dimension].append(value)

    ui_quality_score = round(sum(example["score"] for example in examples) / len(examples), 2) if examples else 0.0
    coverage = score_coverage(baseline_scoreboard, topology)
    composite_weight_ui = float(topology.get("coverage", {}).get("ui_weight", 0.75))
    composite_weight_baseline = float(topology.get("coverage", {}).get("baseline_weight", 0.25))
    composite_score = round(ui_quality_score * composite_weight_ui + coverage["coverage_score"] * composite_weight_baseline, 2)

    scorecard = {
        "topology_name": topology["name"],
        "reference": topology["reference"],
        "summary": {
            "example_count": len(examples),
            "ui_quality_score": ui_quality_score,
            "ui_quality_grade": grade_for(ui_quality_score, topology["bands"]),
            "coverage_score": coverage["coverage_score"],
            "coverage_grade": coverage["grade"],
            "composite_score": composite_score,
            "composite_grade": grade_for(composite_score, topology["bands"]),
            "dimension_averages": {
                key: round(sum(values) / len(values), 2) for key, values in sorted(dimension_values.items())
            },
            "profile_averages": {
                key: round(sum(values) / len(values), 2) for key, values in sorted(profile_values.items())
            },
            "group_averages": {
                key: round(sum(values) / len(values), 2) for key, values in sorted(group_values.items())
            },
        },
        "examples": sorted(examples, key=lambda item: item["score"]),
        "coverage": coverage,
        "baseline_cases": baseline_scoreboard["cases"],
    }

    (out_root / "scorecard.json").write_text(json.dumps(scorecard, indent=2, sort_keys=True) + "\n")
    (out_root / "scorecard.md").write_text(render_markdown(scorecard))

    print(f"wrote UI scorecard to {out_root / 'scorecard.json'}")
    print(
        f"ui_quality={scorecard['summary']['ui_quality_score']:.2f} "
        f"coverage={scorecard['summary']['coverage_score']:.2f} "
        f"composite={scorecard['summary']['composite_score']:.2f}"
    )
    for example in scorecard["examples"]:
        print(f"{example['id']}: {example['score']:.2f} ({example['grade']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
