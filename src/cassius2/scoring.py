from __future__ import annotations

import json
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - depends on local environment
    yaml = None


def load_governed_scoring(repo_root: Path) -> tuple[dict[str, Any], list[dict[str, Any]]] | tuple[None, None]:
    if yaml is None:
        return None, None
    topology_path = repo_root / "examples" / "stress-catalog" / "scoring" / "saaspo-topology.yaml"
    suite_path = repo_root / "examples" / "stress-catalog" / "scoring" / "suite.yaml"
    if not topology_path.exists() or not suite_path.exists():
        return None, None
    topology = yaml.safe_load(topology_path.read_text())
    suite = yaml.safe_load(suite_path.read_text())
    if not isinstance(topology, dict) or not isinstance(suite, list):
        return None, None
    return topology, suite


def score_report_for_suite_entry(
    report: dict[str, Any],
    *,
    topology: dict[str, Any],
    suite_entry: dict[str, Any],
) -> dict[str, Any]:
    return _score_example(report, str(suite_entry["profile"]), topology)


def match_governed_suite_entry(
    report_path: Path,
    *,
    repo_root: Path,
    suite: list[dict[str, Any]],
) -> dict[str, Any] | None:
    resolved = report_path.resolve()
    for entry in suite:
        candidate = (repo_root / str(entry["report"])).resolve()
        if candidate == resolved:
            return entry
    return None


def grade_for(score: float, bands: dict[str, float]) -> str:
    ordered = sorted(((label, float(value)) for label, value in bands.items()), key=lambda item: item[1], reverse=True)
    for label, threshold in ordered:
        if score >= threshold:
            return label
    return ordered[-1][0]


def _score_example(report: dict[str, Any], profile_name: str, topology: dict[str, Any]) -> dict[str, Any]:
    profile = topology["profiles"][profile_name]
    dimensions = {name: 100.0 for name in topology["dimensions"]}
    advisory_breakdown: dict[str, int] = {}
    blocking_targets = report.get("repair_targets", [])

    for advisory in report.get("advisories", []):
        kind = str(advisory.get("kind", "unknown"))
        advisory_breakdown[kind] = advisory_breakdown.get(kind, 0) + 1
        scalar = _advisory_scalar(advisory)
        confidence = float(advisory.get("confidence", 0.8))
        penalties = (topology.get("advisory_penalties", {}) or {}).get(kind, {}) or {}
        for dimension, penalty in penalties.items():
            dimensions[dimension] = max(
                0.0,
                dimensions[dimension] - float(penalty) * scalar * (0.75 + 0.25 * confidence),
            )

    blocking_penalties = topology.get("blocking_penalties", {})
    for target in blocking_targets:
        for dimension in _infer_blocking_dimensions(target, topology):
            dimensions[dimension] = max(
                0.0,
                dimensions[dimension] - float(blocking_penalties.get(dimension, blocking_penalties.get("generic", 28))),
            )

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


def _advisory_scalar(advisory: dict[str, Any]) -> float:
    kind = str(advisory.get("kind", ""))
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


def _infer_blocking_dimensions(target: dict[str, Any], topology: dict[str, Any]) -> list[str]:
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


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())
