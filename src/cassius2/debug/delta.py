from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..scoring import load_governed_scoring, match_governed_suite_entry, score_report_for_suite_entry


def load_report_path(path: str | Path) -> tuple[dict[str, Any], Path]:
    target = Path(path)
    report_path = target / "report.json" if target.is_dir() else target
    return json.loads(report_path.read_text()), report_path.resolve()


def build_delta(before: dict[str, Any], after: dict[str, Any], *, before_path: Path, after_path: Path) -> dict[str, Any]:
    repo_root = _find_repo_root(after_path) or _find_repo_root(before_path)
    before_targets = _target_map(before.get("repair_targets", []))
    after_targets = _target_map(after.get("repair_targets", []))
    before_advisories = _advisory_map(before.get("advisories", []))
    after_advisories = _advisory_map(after.get("advisories", []))

    resolved_targets = [before_targets[key] for key in sorted(before_targets.keys() - after_targets.keys())]
    new_regressions = [after_targets[key] for key in sorted(after_targets.keys() - before_targets.keys())]
    unchanged_targets = [_merge_target_delta(before_targets[key], after_targets[key]) for key in sorted(before_targets.keys() & after_targets.keys())]
    resolved_advisories = [before_advisories[key] for key in sorted(before_advisories.keys() - after_advisories.keys())]
    new_advisories = [after_advisories[key] for key in sorted(after_advisories.keys() - before_advisories.keys())]
    unchanged_advisories = [_merge_advisory_delta(before_advisories[key], after_advisories[key]) for key in sorted(before_advisories.keys() & after_advisories.keys())]

    unchanged_weak_areas = sorted(
        unchanged_targets + unchanged_advisories,
        key=lambda item: (
            item.get("priority", 999),
            item.get("selector") or item.get("surface_selector") or "",
            item.get("rule_id") or item.get("kind") or "",
        ),
    )

    score_delta = None
    if repo_root is not None:
        topology, suite = load_governed_scoring(repo_root)
        if topology is not None and suite is not None:
            before_entry = match_governed_suite_entry(before_path, repo_root=repo_root, suite=suite)
            after_entry = match_governed_suite_entry(after_path, repo_root=repo_root, suite=suite)
            if before_entry is not None and after_entry is not None and before_entry["id"] == after_entry["id"]:
                before_score = score_report_for_suite_entry(before, topology=topology, suite_entry=before_entry)
                after_score = score_report_for_suite_entry(after, topology=topology, suite_entry=after_entry)
                score_delta = {
                    "entry_id": before_entry["id"],
                    "title": before_entry["title"],
                    "before": before_score,
                    "after": after_score,
                    "delta": round(after_score["score"] - before_score["score"], 2),
                }

    return {
        "delta_version": 1,
        "before_report_path": str(before_path),
        "after_report_path": str(after_path),
        "resolved_targets": resolved_targets,
        "new_regressions": new_regressions,
        "resolved_advisories": resolved_advisories,
        "new_advisories": new_advisories,
        "unchanged_weak_areas": unchanged_weak_areas,
        "score_delta": score_delta,
        "summary": {
            "resolved_target_count": len(resolved_targets),
            "new_regression_count": len(new_regressions),
            "resolved_advisory_count": len(resolved_advisories),
            "new_advisory_count": len(new_advisories),
            "unchanged_weak_area_count": len(unchanged_weak_areas),
        },
    }


def render_delta_markdown(delta: dict[str, Any]) -> str:
    lines = [
        "# cassius2 Delta Report",
        "",
        f"- Before: `{delta['before_report_path']}`",
        f"- After: `{delta['after_report_path']}`",
    ]
    if delta.get("score_delta") is not None:
        score_delta = delta["score_delta"]
        lines.extend(
            [
                f"- Governed entry: `{score_delta['entry_id']}`",
                f"- Score delta: `{score_delta['delta']:.2f}` "
                f"(`{score_delta['before']['score']:.2f}` -> `{score_delta['after']['score']:.2f}`)",
            ]
        )
    lines.extend(
        [
            "",
            "## Resolved Blocking Targets",
            "",
        ]
    )
    if delta["resolved_targets"]:
        for target in delta["resolved_targets"]:
            lines.append(
                f"- `{target['scenario_id']} / {target['rule_id']}` at `{target.get('selector') or target.get('primary_selector') or '<query>'}`"
            )
    else:
        lines.append("- None")

    lines.extend(["", "## New Regressions", ""])
    if delta["new_regressions"]:
        for target in delta["new_regressions"]:
            lines.append(
                f"- `{target['scenario_id']} / {target['rule_id']}` at `{target.get('selector') or target.get('primary_selector') or '<query>'}`"
            )
    else:
        lines.append("- None")

    lines.extend(["", "## Advisory Deltas", ""])
    if delta["resolved_advisories"]:
        lines.append("Resolved:")
        for advisory in delta["resolved_advisories"]:
            lines.append(f"- `{advisory['kind']}` on `{advisory.get('surface_selector') or '<surface>'}`")
    if delta["new_advisories"]:
        lines.append("New:")
        for advisory in delta["new_advisories"]:
            lines.append(f"- `{advisory['kind']}` on `{advisory.get('surface_selector') or '<surface>'}`")
    if not delta["resolved_advisories"] and not delta["new_advisories"]:
        lines.append("- None")

    lines.extend(["", "## Unchanged Weak Areas", ""])
    if delta["unchanged_weak_areas"]:
        for item in delta["unchanged_weak_areas"][:12]:
            selector = item.get("selector") or item.get("surface_selector") or item.get("primary_selector") or "<surface>"
            label = item.get("rule_id") or item.get("kind") or "weak-area"
            lines.append(f"- `{label}` still present at `{selector}`")
    else:
        lines.append("- None")
    lines.append("")
    return "\n".join(lines)


def _target_map(targets: list[dict[str, Any]]) -> dict[tuple[str, str, str, str, str], dict[str, Any]]:
    mapping: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}
    for target in targets:
        key = (
            str(target.get("host_id") or ""),
            str(target.get("scenario_id") or ""),
            str(target.get("rule_id") or ""),
            str(target.get("failure_code") or ""),
            str(target.get("primary_selector") or ""),
        )
        mapping[key] = target
    return mapping


def _advisory_map(advisories: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    return {
        (str(advisory.get("kind") or ""), str(advisory.get("surface_selector") or "")): advisory
        for advisory in advisories
    }


def _merge_target_delta(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    return {
        "kind": "blocking-target",
        "scenario_id": after.get("scenario_id"),
        "rule_id": after.get("rule_id"),
        "selector": after.get("primary_selector"),
        "before_priority": before.get("priority"),
        "after_priority": after.get("priority"),
        "repo_file_candidates": after.get("repo_file_candidates") or before.get("repo_file_candidates") or [],
        "score_dimensions": after.get("score_dimensions") or before.get("score_dimensions") or [],
        "critique": after.get("critique") or before.get("critique"),
        "host_id": after.get("host_id") or before.get("host_id"),
        "priority": after.get("priority") or before.get("priority") or 999,
    }


def _merge_advisory_delta(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    return {
        "kind": after.get("kind"),
        "surface_selector": after.get("surface_selector") or before.get("surface_selector"),
        "critique": after.get("critique") or before.get("critique"),
        "priority": 999,
    }


def _find_repo_root(path: Path) -> Path | None:
    current = path.resolve().parent
    while True:
        if (current / ".git").exists() or (current / "pyproject.toml").exists():
            return current
        if current.parent == current:
            return None
        current = current.parent
