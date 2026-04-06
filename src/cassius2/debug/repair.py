from __future__ import annotations

import hashlib
from pathlib import Path
import re
from typing import Any

from ..calibration import (
    load_calibration_reference,
    signal_key_for_advisory,
    signal_key_for_target,
    trust_metadata_for_signal,
)
from .diagnostics import build_failure_diagnostics

_IGNORE_DIRS = {".git", ".venv", "__pycache__", "node_modules", "dist", "out", "build"}
_SEARCHABLE_SUFFIXES = {".css", ".html", ".js", ".jsx", ".json", ".md", ".py", ".scss", ".ts", ".tsx", ".yaml", ".yml"}
_TOKEN_RE = re.compile(r"[#.][A-Za-z0-9_-]+")
_SCENARIO_LOGIC_SUFFIXES = {".html", ".js", ".jsx", ".ts", ".tsx"}
_ADVISORY_SCORE_DIMENSIONS: dict[str, tuple[str, ...]] = {
    "chrome-overweight": ("working_surface", "visual_balance"),
    "working-surface-below-fold": ("working_surface",),
    "hero-band-underfilled": ("hero_utilization", "visual_balance"),
    "headline-measure-too-narrow": ("hero_utilization", "reading_comfort"),
    "heading-block-underfilled": ("hero_utilization", "visual_balance"),
    "heading-stack-gap-too-tight": ("spacing_rhythm",),
    "reading-measure-too-wide": ("reading_comfort",),
    "spacing-scale-fragmented": ("spacing_rhythm",),
    "spacing-token-drift": ("spacing_rhythm",),
    "typography-ramp-fragmented": ("spacing_rhythm", "visual_balance"),
    "typography-ramp-drift": ("spacing_rhythm", "visual_balance"),
    "radius-shadow-token-drift": ("visual_balance",),
    "hit-target-below-system-minimum": ("interaction_readiness",),
    "heading-scale-too-flat": ("visual_balance", "spacing_rhythm"),
    "control-cluster-overcrowded": ("working_surface", "spacing_rhythm"),
    "chart-label-gap-too-tight": ("data_legibility",),
    "chart-annotation-on-mark": ("data_legibility",),
    "hero-split-balance": ("hero_utilization", "visual_balance"),
    "media-cropped-in-opening-band": ("media_legibility",),
    "panel-underfilled-vertical": ("commerce_density", "visual_balance"),
}
_FAILURE_SCOPE_DIMENSIONS: dict[str, tuple[str, ...]] = {
    "layout": ("working_surface", "visual_balance"),
    "overflow": ("working_surface", "visual_balance"),
    "clipping": ("working_surface", "media_legibility"),
    "focus": ("interaction_readiness",),
    "selection-state": ("interaction_readiness",),
    "filtering-state": ("interaction_readiness",),
    "scroll-reachability": ("interaction_readiness", "working_surface"),
    "chart": ("data_legibility",),
    "image": ("media_legibility",),
    "text-wrap": ("reading_comfort",),
}
_DIMENSION_LABELS: dict[str, str] = {
    "working_surface": "Bring the primary working surface into the first viewport sooner.",
    "visual_balance": "Use width and height more intentionally instead of leaving hollow bands.",
    "hero_utilization": "Make the opening hero fill its container with stronger copy and media balance.",
    "reading_comfort": "Reduce overly long lines and keep reading measure more controlled.",
    "spacing_rhythm": "Collapse off-grid spacing and tighten heading/control stacks.",
    "interaction_readiness": "Preserve focus order, reachability, and scenario state clarity.",
    "media_legibility": "Keep imagery fully visible, scaled well, and clearly placed.",
    "data_legibility": "Keep chart labels and annotations clear of data marks.",
    "commerce_density": "Reduce hollow buy-box or panel space and keep conversion UI dense.",
}
_DIMENSION_PLAYBOOKS: dict[str, tuple[str, ...]] = {
    "working_surface": (
        "Remove or merge opening rows before the main surface instead of shrinking hit targets.",
        "Compress filters, status chips, and secondary chrome until the first working block arrives earlier.",
    ),
    "visual_balance": (
        "Narrow oversized title bands or make the heading line do more horizontal work inside them.",
        "Prefer one intentional hero band over multiple shallow rows competing for height.",
    ),
    "hero_utilization": (
        "Broaden the opening copy or add a short support line when the heading leaves a large unused region.",
        "Keep hero copy and media balanced rather than leaving one side hollow.",
    ),
    "reading_comfort": (
        "Shorten or split long first-view copy instead of reducing the whole layout scale.",
        "Constrain opening copy blocks so their longest lines stay closer to a readable measure.",
    ),
    "spacing_rhythm": (
        "Snap first-view gaps and paddings to a single 4px-derived scale.",
        "Normalize eyebrow-to-heading stacks before changing component sizes.",
    ),
    "interaction_readiness": (
        "Preserve reachability and focus order while tightening layout.",
        "Favor denser but still fully tappable control clusters.",
    ),
    "media_legibility": (
        "Keep first-view media fully visible before tuning surrounding copy.",
        "Fix cropping and scaling through container geometry instead of stretching the asset.",
    ),
    "data_legibility": (
        "Move chart text off bars and lines before changing chart density.",
        "Keep annotation and label clearance explicit around marks.",
    ),
    "commerce_density": (
        "Collapse hollow buy-box gaps before shrinking the primary conversion controls.",
        "Keep value summary and purchase actions visually dense and contiguous.",
    ),
}


def build_v4_report(
    *,
    ruleset_path: str,
    out_dir: str | Path,
    viewport_reports: list[dict[str, Any]],
    design_config: dict[str, Any] | None = None,
    run_manifest_path: str | None = None,
    score_entry: dict[str, Any] | None = None,
) -> dict[str, Any]:
    repo_root = _find_repo_root(Path(ruleset_path))
    repo_files = _searchable_repo_files(repo_root)
    calibration = load_calibration_reference(repo_root)
    ok = all(report["ok"] for report in viewport_reports)
    rule_rollups: dict[tuple[str, str, str], dict[str, Any]] = {}
    repair_targets: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}
    advisories: dict[tuple[str, str], dict[str, Any]] = {}

    for report in viewport_reports:
        width = int(report["viewport"]["width"])
        report_host_id = report.get("host_id")
        report_component_id = report.get("component_id")
        report_contract_path = report.get("contract_path")
        report_source_path = report.get("source_path")
        report_source_kind = report.get("source_kind")
        report_url = report.get("url")
        for scenario_run in report["scenario_runs"]:
            scenario_id = scenario_run["scenario_id"]
            for advisory in scenario_run.get("advisories", []):
                advisory_key = (advisory["kind"], advisory.get("surface_selector") or "<surface>")
                advisory_signal_key = signal_key_for_advisory(advisory)
                item = advisories.setdefault(
                    advisory_key,
                    {
                        **{key: value for key, value in advisory.items() if key != "artifact_path"},
                        "signal_key": advisory_signal_key,
                        "artifact_paths": [],
                        "representative_artifact_path": None,
                        "viewport_widths": [],
                        "viewport_intervals": [],
                    },
                )
                trust = trust_metadata_for_signal(advisory_signal_key, calibration)
                if trust is not None:
                    item.update(trust)
                if width not in item["viewport_widths"]:
                    item["viewport_widths"].append(width)
                artifact_path = advisory.get("artifact_path")
                if isinstance(artifact_path, str) and artifact_path not in item["artifact_paths"]:
                    item["artifact_paths"].append(artifact_path)
                if item["representative_artifact_path"] is None and isinstance(artifact_path, str):
                    item["representative_artifact_path"] = artifact_path

            for rule in scenario_run["rule_results"]:
                scenario_trace = _scenario_trace_for_rule(scenario_run, rule)
                first_failed_step = _first_failed_step(scenario_trace)
                rule_key = (str(report_host_id or rule.get("host_id") or ""), scenario_id, rule["rule_id"])
                rollup = rule_rollups.setdefault(
                    rule_key,
                    {
                        "host_id": report_host_id or rule.get("host_id"),
                        "component_id": rule.get("component_id") or report_component_id,
                        "contract_path": rule.get("contract_path") or report_contract_path,
                        "source_path": report_source_path,
                        "source_kind": report_source_kind,
                        "url": report_url,
                        "scenario_id": scenario_id,
                        "rule_id": rule["rule_id"],
                        "intent": rule.get("description"),
                        "evaluation_mode": rule.get("evaluation_mode", "snapshot"),
                        "origin": rule.get("origin", "page"),
                        "ok": True,
                        "failure_count": 0,
                        "failing_widths": [],
                        "failing_intervals": [],
                        "first_failure_width": None,
                    },
                )
                if rule["ok"]:
                    continue
                rollup["ok"] = False
                rollup["failure_count"] += len(rule["failures"])
                if width not in rollup["failing_widths"]:
                    rollup["failing_widths"].append(width)

                for failure in rule["failures"]:
                    diagnostics = build_failure_diagnostics(rule, failure)
                    repo_file_candidates = _repo_file_candidates(repo_files, diagnostics["repo_blame_candidates"])
                    diagnostics = {**diagnostics, "repo_file_candidates": repo_file_candidates}
                    primary_selector = _primary_selector(failure, rule)
                    scenario_timeline = _summarize_scenario_trace(scenario_trace)
                    scenario_search_terms = _scenario_search_terms(scenario_trace, first_failed_step)
                    scenario_file_candidates = _scenario_file_candidates(repo_files, scenario_search_terms)
                    target_key = (
                        str(report_host_id or rule.get("host_id") or ""),
                        scenario_id,
                        rule["rule_id"],
                        failure["code"],
                        primary_selector or "<query>",
                    )
                    target = repair_targets.setdefault(
                        target_key,
                        {
                            "target_id": _target_id(target_key),
                            "scenario_id": scenario_id,
                            "rule_id": rule["rule_id"],
                            "evaluation_mode": rule.get("evaluation_mode", "snapshot"),
                            "origin": rule.get("origin", "page"),
                            "host_id": report_host_id or rule.get("host_id"),
                            "component_id": rule.get("component_id") or report_component_id,
                            "contract_path": rule.get("contract_path") or report_contract_path,
                            "source_path": report_source_path,
                            "source_kind": report_source_kind,
                            "url": report_url,
                            "intent": rule.get("description"),
                            "query": rule.get("query"),
                            "root_query": rule.get("root_query"),
                            "scenario_trace": scenario_trace,
                            "scenario_timeline": scenario_timeline,
                            "first_failed_step": first_failed_step,
                            "scenario_error": scenario_run.get("scenario_error"),
                            "scenario_search_terms": scenario_search_terms,
                            "scenario_file_candidates": scenario_file_candidates,
                            "expectation_kind": failure.get("expectation_kind"),
                            "failure_code": failure["code"],
                            "signal_key": f"blocking:{str(failure.get('expectation_kind') or 'unknown')}:{failure['code']}",
                            "primary_selector": primary_selector,
                            "matched_selectors": rule.get("matched_selectors", []),
                            "component_query": rule.get("component_query"),
                            "matched_component_selectors": rule.get("matched_component_selectors", []),
                            "component_selector": _component_selector(failure),
                            "repo_search_terms": diagnostics["repo_blame_candidates"],
                            "repo_blame_candidates": diagnostics["repo_blame_candidates"],
                            "repo_file_candidates": repo_file_candidates,
                            "debug_scope": failure.get("debug_scope", []),
                            "critique": failure.get("critique"),
                            "observed_facts": failure.get("observed_facts", {}),
                            "expected_facts": failure.get("expected_facts", {}),
                            "witness_nodes": failure.get("witness_nodes", []),
                            "nearest_clipping_ancestor": _nearest_clipping_ancestor(failure),
                            "artifact_paths": [],
                            "representative_artifact_path": None,
                            "failing_widths": [],
                            "failing_intervals": [],
                            "first_representative_width": None,
                            "diagnostics": diagnostics,
                            "score_dimensions": [],
                            "success_conditions": [],
                            "replay_command": None,
                            "priority": 0,
                        },
                    )
                    if width not in target["failing_widths"]:
                        target["failing_widths"].append(width)
                    artifact_path = _artifact_path(failure)
                    if artifact_path is not None and artifact_path not in target["artifact_paths"]:
                        target["artifact_paths"].append(artifact_path)
                    if target["representative_artifact_path"] is None and artifact_path is not None:
                        target["representative_artifact_path"] = artifact_path
                    if target["critique"] is None and failure.get("critique") is not None:
                        target["critique"] = failure["critique"]
                    trust = trust_metadata_for_signal(signal_key_for_target(target), calibration)
                    if trust is not None:
                        target.update(trust)

    for rollup in rule_rollups.values():
        rollup["failing_intervals"] = _compress_widths(rollup["failing_widths"])
        rollup["first_failure_width"] = rollup["failing_widths"][0] if rollup["failing_widths"] else None

    ordered_advisories = list(advisories.values())
    for advisory in ordered_advisories:
        advisory["viewport_intervals"] = _compress_widths(advisory["viewport_widths"])
    ordered_advisories.sort(
        key=lambda advisory: (
            advisory["viewport_widths"][0] if advisory["viewport_widths"] else 0,
            advisory["kind"],
            advisory.get("surface_selector") or "",
        )
    )

    ordered_targets = list(repair_targets.values())
    for target in ordered_targets:
        target["failing_intervals"] = _compress_widths(target["failing_widths"])
        target["first_representative_width"] = (
            target["failing_widths"][0] if target["failing_widths"] else None
        )
        target["score_dimensions"] = _score_dimensions_for_target(target)
        target["success_conditions"] = _success_conditions_for_target(target)
        target["replay_command"] = _replay_command_for_target(run_manifest_path, target)

    ordered_targets.sort(
        key=lambda target: (
            target["first_representative_width"] or 0,
            -(target["diagnostics"]["confidence"]),
            target["scenario_id"],
            target["rule_id"],
            target["failure_code"],
            target["primary_selector"] or "",
        )
    )
    for index, target in enumerate(ordered_targets, start=1):
        target["priority"] = index

    return {
        "report_version": 4,
        "ok": ok,
        "ruleset_path": str(Path(ruleset_path)),
        "out_dir": str(Path(out_dir)),
        "run_manifest_path": run_manifest_path,
        "design_config": design_config,
        "design_config_path": design_config.get("path") if isinstance(design_config, dict) else None,
        "calibration_path": str((repo_root / "examples" / "stress-catalog" / "calibration" / "out" / "calibration.json").resolve())
        if calibration is not None
        else None,
        "score_entry": score_entry,
        "viewport_runs": viewport_reports,
        "rules": list(rule_rollups.values()),
        "repair_targets": ordered_targets,
        "advisories": ordered_advisories,
    }


def build_v3_report(
    *,
    ruleset_path: str,
    out_dir: str | Path,
    viewport_reports: list[dict[str, Any]],
) -> dict[str, Any]:
    return build_v4_report(ruleset_path=ruleset_path, out_dir=out_dir, viewport_reports=viewport_reports)


def build_repair_bundle(report: dict[str, Any]) -> dict[str, Any]:
    targets = report["repair_targets"]
    advisories = report.get("advisories", [])
    score_pressure = _score_pressure(targets, advisories)
    return {
        "bundle_version": 2,
        "ok": report["ok"],
        "ruleset_path": report["ruleset_path"],
        "out_dir": report["out_dir"],
        "run_manifest_path": report.get("run_manifest_path"),
        "design_config_path": report.get("design_config_path"),
        "calibration_path": report.get("calibration_path"),
        "score_entry": report.get("score_entry"),
        "target_count": len(targets),
        "advisory_count": len(advisories),
        "scenario_ids": sorted({target["scenario_id"] for target in targets}),
        "score_pressure": score_pressure,
        "repair_targets": targets,
        "advisories": advisories,
    }


def build_repair_prompt(bundle: dict[str, Any]) -> str:
    lines = [
        "# cassius2 Repair Prompt",
        "",
        "Use the attached repair bundle to update the UI implementation while preserving passing checks.",
        "",
        f"- Ruleset: `{bundle['ruleset_path']}`",
        f"- Output dir: `{bundle['out_dir']}`",
        f"- Replay manifest: `{bundle.get('run_manifest_path') or '<none>'}`",
        f"- Design config: `{bundle.get('design_config_path') or '<none>'}`",
        f"- Calibration: `{bundle.get('calibration_path') or '<none>'}`",
        f"- Blocking repair targets: {bundle['target_count']}",
        f"- Advisory findings: {bundle.get('advisory_count', 0)}",
        "",
        "Workflow:",
        "1. Start with the highest-priority blocking target and open the artifact screenshot.",
        "2. Inspect the reported root cause and suspect selectors before changing code.",
        "3. Search the repo for the blame candidates to find the rendering and layout code.",
        "4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.",
        "5. Re-run the recorded manifest so the next result is comparable to this one.",
        "",
    ]

    score_pressure = bundle.get("score_pressure") or {}
    top_dimensions = score_pressure.get("top_dimensions") or []
    if top_dimensions:
        lines.append("## Score Pressure")
        for item in top_dimensions:
            lines.append(
                f"- `{item['dimension']}` ({item['weight']}): {_DIMENSION_LABELS.get(item['dimension'], 'Improve this score dimension.')}"
            )
            trigger_text = ", ".join(f"`{trigger}`" for trigger in item.get("triggers", [])[:4])
            if trigger_text:
                lines.append(f"  Current triggers: {trigger_text}")
            focus_text = ", ".join(f"`{selector}`" for selector in item.get("focus_selectors", [])[:3])
            if focus_text:
                lines.append(f"  Focus selectors: {focus_text}")
            metric_text = " ; ".join(item.get("metric_targets", [])[:3])
            if metric_text:
                lines.append(f"  Metric targets: {metric_text}")
            move_text = " ; ".join(item.get("repair_moves", [])[:3])
            if move_text:
                lines.append(f"  Suggested moves: {move_text}")
        lines.append("")

    if bundle["target_count"] == 0 and bundle.get("advisory_count", 0) > 0:
        lines.extend(
            [
                "## Green But Still Weak",
                "- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.",
                "- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.",
                "",
            ]
        )

    for target in bundle["repair_targets"]:
        diagnostics = target["diagnostics"]
        lead_selector = None
        if diagnostics["suspect_nodes"]:
            lead_selector = diagnostics["suspect_nodes"][0].get("selector")
        lines.extend(
            [
                f"## Priority {target['priority']}: {target['rule_id']}",
                f"- Scenario: `{target['scenario_id']}`",
                f"- Intent: {target['intent']}",
                f"- Root cause: `{diagnostics['root_cause_kind']}` (confidence {diagnostics['confidence']})",
                f"- Trust: `{target.get('trust_level') or 'uncalibrated'}`"
                + (
                    f" (precision {target.get('calibration_precision')}, recall {target.get('calibration_recall')}, samples {target.get('calibration_sample_count')})"
                    if target.get("signal_key")
                    else ""
                ),
                f"- Failure: `{target['failure_code']}` / `{target.get('expectation_kind')}`",
                f"- Reproduce at width: `{target['first_representative_width']}`",
                f"- Suspect selector: `{lead_selector or target.get('primary_selector') or '<none>'}`",
                f"- Component selector: `{target.get('component_selector') or '<none>'}`",
                f"- Contract origin: `{target.get('contract_path') or target.get('source_path') or '<page ruleset>'}`",
                f"- Component id: `{target.get('component_id') or '<none>'}`",
                f"- Host id: `{target.get('host_id') or '<none>'}`",
                f"- Artifact: `{target.get('representative_artifact_path') or '<none>'}`",
                f"- Blame candidates: {', '.join(f'`{item}`' for item in diagnostics['repo_blame_candidates']) or '`<none>`'}",
                f"- Likely files: {', '.join(f'`{item}`' for item in target.get('repo_file_candidates', [])) or '`<none>`'}",
                f"- Scenario files: {', '.join(f'`{item}`' for item in target.get('scenario_file_candidates', [])) or '`<none>`'}",
                f"- Replay: `{target.get('replay_command') or '<none>'}`",
                f"- Signal key: `{target.get('signal_key') or '<none>'}`",
                f"- Critique: {target.get('critique') or 'No critique recorded.'}",
            ]
        )
        if target.get("score_dimensions"):
            lines.append(
                f"- Score dimensions under pressure: {', '.join(f'`{item}`' for item in target['score_dimensions'])}"
            )
        if target.get("success_conditions"):
            lines.append("- Success conditions:")
            for item in target["success_conditions"]:
                lines.append(f"  - {item}")
        failed_step = target.get("first_failed_step")
        if isinstance(failed_step, dict):
            matched_before = failed_step.get("matched_selectors_before") or []
            lines.append(
                f"- Scenario divergence: step {failed_step.get('step_index')} "
                f"(`{failed_step.get('kind')}`) targeting `{failed_step.get('target_selector') or '<none>'}`"
            )
            if matched_before:
                lines.append(
                    "- Step matched before failure: "
                    + ", ".join(f"`{item}`" for item in matched_before)
                )
            if failed_step.get("error"):
                lines.append(f"- Step error: {failed_step['error']}")
        timeline = target.get("scenario_timeline") or []
        if timeline:
            lines.append("- Step timeline:")
            for item in timeline:
                lines.append(f"  - {item['summary']}")
        lines.append("")

    if bundle.get("advisories"):
        lines.append("## Advisories")
        for advisory in bundle["advisories"]:
            metrics = advisory.get("observed_metrics") or {}
            lines.extend(
                [
                    f"- `{advisory['kind']}` on `{advisory.get('surface_selector') or '<surface>'}` "
                    f"across widths {advisory['viewport_widths']}: {advisory['critique']}"
                    + (
                        f" Trust `{advisory.get('trust_level')}` "
                        f"(precision {advisory.get('calibration_precision')}, recall {advisory.get('calibration_recall')}, samples {advisory.get('calibration_sample_count')})."
                        if advisory.get("signal_key")
                        else ""
                    ),
                ]
            )
            unused_regions = metrics.get("unused_regions") or []
            container_selector = advisory.get("container_selector") or metrics.get("container_selector")
            if unused_regions:
                region_text = ", ".join(_format_rect(region) for region in unused_regions[:2])
                lines.append(
                    f"  Unused space in `{container_selector or advisory.get('surface_selector') or '<surface>'}`: {region_text}"
                )
            if metrics.get("band_bounds") and metrics.get("content_bounds"):
                lines.append(
                    "  Container vs content bounds: "
                    f"{_format_rect(metrics['band_bounds'])} vs {_format_rect(metrics['content_bounds'])}"
                )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _target_id(parts: tuple[str, str, str, str]) -> str:
    digest = hashlib.sha1("::".join(parts).encode("utf-8")).hexdigest()[:10]
    return f"target-{digest}"


def _format_rect(rect: dict[str, Any]) -> str:
    x = rect.get("x")
    y = rect.get("y")
    width = rect.get("width")
    height = rect.get("height")
    return f"(x={x}, y={y}, w={width}, h={height})"


def _primary_selector(failure: dict[str, Any], rule: dict[str, Any]) -> str | None:
    details = failure.get("details") or {}
    component_selector = details.get("component_selector")
    if isinstance(component_selector, str) and component_selector:
        return component_selector
    witness_nodes = failure.get("witness_nodes") or []
    if witness_nodes:
        selector = witness_nodes[0].get("selector")
        if selector:
            return selector
    matched_selectors = rule.get("matched_selectors") or []
    if matched_selectors:
        return matched_selectors[0]
    query = rule.get("query") or {}
    return query.get("css")


def _nearest_clipping_ancestor(failure: dict[str, Any]) -> dict[str, Any] | None:
    witness_nodes = failure.get("witness_nodes") or []
    if not witness_nodes:
        return None
    return witness_nodes[0].get("clipping_ancestor")


def _artifact_path(failure: dict[str, Any]) -> str | None:
    details = failure.get("details") or {}
    artifact_path = details.get("artifact_path")
    if isinstance(artifact_path, str):
        return artifact_path
    screenshot_path = details.get("screenshot_path")
    return screenshot_path if isinstance(screenshot_path, str) else None


def _component_selector(failure: dict[str, Any]) -> str | None:
    details = failure.get("details") or {}
    selector = details.get("component_selector")
    return selector if isinstance(selector, str) and selector else None


def _scenario_trace_for_rule(scenario_run: dict[str, Any], rule: dict[str, Any]) -> dict[str, Any] | None:
    scenario_traces = scenario_run.get("scenario_traces")
    if isinstance(scenario_traces, dict):
        evaluation_mode = rule.get("evaluation_mode", "snapshot")
        trace = scenario_traces.get(evaluation_mode)
        if isinstance(trace, dict):
            return trace
    trace = scenario_run.get("scenario_trace")
    return trace if isinstance(trace, dict) else None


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


def _summarize_scenario_trace(scenario_trace: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not isinstance(scenario_trace, dict):
        return []
    timeline: list[dict[str, Any]] = []
    for step in scenario_trace.get("steps", []):
        if not isinstance(step, dict):
            continue
        timeline.append(
            {
                "step_index": step.get("step_index"),
                "kind": step.get("kind"),
                "status": step.get("status"),
                "target_selector": step.get("target_selector"),
                "query": step.get("query"),
                "matched_selectors_before": step.get("matched_selectors_before") or [],
                "matched_selectors_after": step.get("matched_selectors_after") or [],
                "summary": _summarize_step(step),
            }
        )
    return timeline


def _summarize_step(step: dict[str, Any]) -> str:
    index = step.get("step_index")
    kind = step.get("kind") or "step"
    query = step.get("query") or {}
    target_selector = step.get("target_selector") or "<none>"
    matched_count_before = step.get("matched_count_before", 0)
    status = step.get("status") or "ok"
    base = f"step {index}: {kind} on {target_selector} (matched {matched_count_before})"
    if isinstance(query.get("css"), str) and query["css"]:
        base += f" via `{query['css']}`"
    if kind == "wait-for" and step.get("state"):
        base += f" waiting for {step['state']}"
    if kind == "type" and step.get("text_preview"):
        base += f" typing `{step['text_preview']}`"
    if kind == "select" and step.get("value"):
        base += f" selecting `{step['value']}`"
    if kind == "press" and step.get("key"):
        base += f" pressing `{step['key']}`"
    if status == "failed" and step.get("error"):
        return f"{base}; failed: {step['error']}"
    return f"{base}; {status}"


def _scenario_search_terms(
    scenario_trace: dict[str, Any] | None,
    first_failed_step: dict[str, Any] | None,
) -> list[str]:
    if not isinstance(scenario_trace, dict):
        return []
    terms: list[str] = []
    failed_index = first_failed_step.get("step_index") if isinstance(first_failed_step, dict) else None
    relevant_steps: list[dict[str, Any]] = []
    for step in scenario_trace.get("steps", []):
        if not isinstance(step, dict):
            continue
        step_index = step.get("step_index")
        if isinstance(failed_index, int) and isinstance(step_index, int):
            if step_index > failed_index or step_index < max(1, failed_index - 1):
                continue
        relevant_steps.append(step)
    if not relevant_steps:
        relevant_steps = [step for step in scenario_trace.get("steps", []) if isinstance(step, dict)]

    for step in relevant_steps:
        target_selector = step.get("target_selector")
        if isinstance(target_selector, str) and target_selector and target_selector not in terms:
            terms.append(target_selector)
        query = step.get("query") or {}
        css = query.get("css")
        if isinstance(css, str) and css and css not in terms:
            terms.append(css)
        for selector in step.get("matched_selectors_before") or []:
            if selector and selector not in terms:
                terms.append(selector)
        value = step.get("value")
        if isinstance(value, str) and value.strip() and value not in terms:
            terms.append(value.strip())
        text_preview = step.get("text_preview")
        if isinstance(text_preview, str) and text_preview.strip() and text_preview not in terms:
            terms.append(text_preview.strip())
    return terms[:8]


def _find_repo_root(ruleset_path: Path) -> Path:
    resolved = ruleset_path.resolve()
    start = resolved if resolved.is_dir() else resolved.parent
    for ancestor in [start, *start.parents]:
        if (ancestor / ".git").exists() or (ancestor / "pyproject.toml").exists():
            return ancestor
    return start


def _searchable_repo_files(repo_root: Path) -> list[tuple[Path, str]]:
    files: list[tuple[Path, str]] = []
    for path in repo_root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in _IGNORE_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in _SEARCHABLE_SUFFIXES:
            continue
        try:
            if path.stat().st_size > 256_000:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        files.append((path, text.lower()))
    return files


def _repo_file_candidates(repo_files: list[tuple[Path, str]], search_terms: list[str]) -> list[str]:
    if not search_terms:
        return []
    weighted_patterns = _weighted_patterns(search_terms)
    scored: list[tuple[int, str]] = []
    for path, contents in repo_files:
        score = 0
        for pattern, weight in weighted_patterns:
            if pattern in contents:
                score += weight
        if score <= 0:
            continue
        scored.append((score, str(path)))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [path for _, path in scored[:5]]


def _scenario_file_candidates(repo_files: list[tuple[Path, str]], search_terms: list[str]) -> list[str]:
    if not search_terms:
        return []
    weighted_patterns = _weighted_patterns(search_terms)
    scored: list[tuple[int, str]] = []
    for path, contents in repo_files:
        score = 0
        for pattern, weight in weighted_patterns:
            if pattern in contents:
                score += weight
        if score <= 0:
            continue
        if path.suffix.lower() in _SCENARIO_LOGIC_SUFFIXES:
            score += 4
        scored.append((score, str(path)))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [path for _, path in scored[:5]]


def _weighted_patterns(search_terms: list[str]) -> list[tuple[str, int]]:
    patterns: list[tuple[str, int]] = []
    seen: set[str] = set()
    for term in search_terms:
        if not isinstance(term, str):
            continue
        cleaned = term.strip()
        if not cleaned:
            continue
        for pattern, weight in _expand_patterns(cleaned):
            if pattern in seen:
                continue
            seen.add(pattern)
            patterns.append((pattern, weight))
    return patterns


def _score_pressure(targets: list[dict[str, Any]], advisories: list[dict[str, Any]]) -> dict[str, Any]:
    weights: dict[str, float] = {}
    triggers: dict[str, list[str]] = {}
    focus_selectors: dict[str, list[str]] = {}
    metric_targets: dict[str, list[str]] = {}
    repair_moves: dict[str, list[str]] = {}

    def bump(dimension: str, amount: float, trigger: str) -> None:
        weights[dimension] = weights.get(dimension, 0.0) + amount
        trigger_list = triggers.setdefault(dimension, [])
        if trigger not in trigger_list:
            trigger_list.append(trigger)

    def add_context(dimension: str, *, selector: str | None = None, target: str | None = None, move: str | None = None) -> None:
        if selector:
            selector_list = focus_selectors.setdefault(dimension, [])
            if selector not in selector_list:
                selector_list.append(selector)
        if target:
            target_list = metric_targets.setdefault(dimension, [])
            if target not in target_list:
                target_list.append(target)
        if move:
            move_list = repair_moves.setdefault(dimension, [])
            if move not in move_list:
                move_list.append(move)

    for target in targets:
        for scope in target.get("debug_scope", []) or []:
            for dimension in _FAILURE_SCOPE_DIMENSIONS.get(scope, ()):
                bump(dimension, 3.0, f"blocking:{scope}")
                add_context(
                    dimension,
                    selector=target.get("component_selector") or target.get("primary_selector"),
                    move=_DIMENSION_PLAYBOOKS.get(dimension, ("",))[0] or None,
                )

    for advisory in advisories:
        kind = str(advisory.get("kind", "unknown"))
        confidence = float(advisory.get("confidence", 0.8))
        for dimension in _ADVISORY_SCORE_DIMENSIONS.get(kind, ()):
            bump(dimension, 1.0 + confidence, f"advisory:{kind}")
            add_context(
                dimension,
                selector=_advisory_focus_selector(advisory),
                target=_advisory_metric_target(advisory),
                move=_advisory_repair_move(advisory),
            )

    ordered = [
        {
            "dimension": dimension,
            "weight": round(weight, 2),
            "triggers": triggers.get(dimension, []),
            "focus_selectors": focus_selectors.get(dimension, []),
            "metric_targets": metric_targets.get(dimension, []),
            "repair_moves": _merge_moves(repair_moves.get(dimension, []), _DIMENSION_PLAYBOOKS.get(dimension, ())),
        }
        for dimension, weight in sorted(weights.items(), key=lambda item: (-item[1], item[0]))
    ]
    return {"top_dimensions": ordered[:4]}


def _merge_moves(dynamic_moves: list[str], fallback_moves: tuple[str, ...]) -> list[str]:
    merged: list[str] = []
    for move in [*dynamic_moves, *fallback_moves]:
        if not move or move in merged:
            continue
        merged.append(move)
    return merged


def _score_dimensions_for_target(target: dict[str, Any]) -> list[str]:
    ordered: list[str] = []
    for scope in target.get("debug_scope", []) or []:
        for dimension in _FAILURE_SCOPE_DIMENSIONS.get(scope, ()):
            if dimension not in ordered:
                ordered.append(dimension)
    diagnostics = target.get("diagnostics") or {}
    for scope in diagnostics.get("repair_scope_tags", []) or []:
        for dimension in _FAILURE_SCOPE_DIMENSIONS.get(scope, ()):
            if dimension not in ordered:
                ordered.append(dimension)
    if not ordered:
        ordered.append("working_surface")
    return ordered


def _success_conditions_for_target(target: dict[str, Any]) -> list[str]:
    conditions: list[str] = []
    if target.get("intent"):
        conditions.append(str(target["intent"]))
    if target.get("failing_intervals"):
        intervals = ", ".join(
            f"{item['from']}-{item['to']}" if item["from"] != item["to"] else str(item["from"])
            for item in target["failing_intervals"]
        )
        conditions.append(f"Re-run widths {intervals} and confirm this target disappears.")
    if target.get("expectation_kind"):
        conditions.append(f"`{target['expectation_kind']}` should pass for `{target['rule_id']}`.")
    return conditions[:3]


def _replay_command_for_target(run_manifest_path: str | None, target: dict[str, Any]) -> str | None:
    if not isinstance(run_manifest_path, str) or not run_manifest_path:
        return None
    command = f"cassius2 check --replay-manifest {run_manifest_path}"
    scenario_id = target.get("scenario_id")
    if isinstance(scenario_id, str) and scenario_id and scenario_id != "initial":
        command += f" --scenario {scenario_id}"
    return command


def _advisory_focus_selector(advisory: dict[str, Any]) -> str | None:
    selector = advisory.get("container_selector") or advisory.get("surface_selector")
    return selector if isinstance(selector, str) and selector else None


def _advisory_metric_target(advisory: dict[str, Any]) -> str | None:
    kind = str(advisory.get("kind", "unknown"))
    metrics = advisory.get("observed_metrics") or {}
    if kind == "chrome-overweight":
        chrome_height = metrics.get("chrome_height")
        threshold = metrics.get("threshold")
        widths = advisory.get("viewport_widths") or []
        if isinstance(chrome_height, (int, float)) and isinstance(threshold, (int, float)):
            over_by = max(0.0, chrome_height - threshold)
            return (
                f"Reduce opening chrome by about {over_by:.0f}px at widths {widths} so the working surface starts above the first 45% of the viewport."
            )
    if kind == "working-surface-below-fold":
        surface_top = metrics.get("surface_top")
        threshold = metrics.get("threshold")
        if isinstance(surface_top, (int, float)) and isinstance(threshold, (int, float)):
            over_by = max(0.0, surface_top - threshold)
            return f"Pull the first working surface upward by about {over_by:.0f}px so it enters the opening viewport."
    if kind == "reading-measure-too-wide":
        ratio = metrics.get("line_width_ratio")
        width = metrics.get("viewport_width")
        if isinstance(ratio, (int, float)):
            return f"Bring the longest first-view line ratio from {ratio:.2f} down to 0.75 or less at width {width}px."
    if kind == "heading-block-underfilled":
        ratio = metrics.get("max_line_width_ratio")
        unused_regions = metrics.get("unused_regions") or []
        if isinstance(ratio, (int, float)):
            if unused_regions and isinstance(unused_regions[0].get("width"), (int, float)):
                unused = unused_regions[0]["width"]
                return f"Raise heading fill from {ratio:.2f} to at least 0.45 and reclaim the {unused:.0f}px unused band."
            return f"Raise heading fill from {ratio:.2f} to at least 0.45 inside its current container."
    if kind == "heading-stack-gap-too-tight":
        gap = metrics.get("gap_px")
        if isinstance(gap, (int, float)):
            return f"Normalize eyebrow-to-heading gap toward 6-12px; current observed gap is {gap:.2f}px."
    if kind == "spacing-scale-fragmented":
        off_grid = metrics.get("off_grid_values") or []
        if off_grid:
            return f"Replace off-grid spacing values {off_grid} with a cleaner 4px-derived scale."
    if kind == "typography-ramp-fragmented":
        sizes = metrics.get("unique_font_sizes") or []
        if sizes:
            return f"Collapse the opening type ramp from {sizes} into fewer, cleaner steps."
    if kind == "hero-band-underfilled":
        unused_regions = metrics.get("unused_regions") or []
        if unused_regions and isinstance(unused_regions[0].get("width"), (int, float)):
            return f"Reclaim the {unused_regions[0]['width']:.0f}px unused hero region on the opening band."
    if kind == "headline-measure-too-narrow":
        ratio = metrics.get("max_line_width_ratio")
        if isinstance(ratio, (int, float)):
            return f"Raise heading line fill from {ratio:.2f} to at least 0.55 in the opening band."
    if kind == "panel-underfilled-vertical":
        fill_ratio = metrics.get("content_fill_ratio")
        largest_gap = metrics.get("largest_gap_px")
        if isinstance(fill_ratio, (int, float)) and isinstance(largest_gap, (int, float)):
            return f"Raise panel fill from {fill_ratio:.2f} to at least 0.72 and keep vertical slack below 32px."
    return None


def _advisory_repair_move(advisory: dict[str, Any]) -> str | None:
    kind = str(advisory.get("kind", "unknown"))
    if kind == "chrome-overweight":
        return "Merge top controls into denser rows before shrinking any interactive targets."
    if kind == "working-surface-below-fold":
        return "Move the first working block upward before polishing secondary hero content."
    if kind == "reading-measure-too-wide":
        return "Shorten opening ledes or constrain their max width instead of shrinking the whole layout."
    if kind == "heading-block-underfilled":
        return "Either narrow the title band or widen the heading line with a longer, less broken title."
    if kind == "heading-stack-gap-too-tight":
        return "Tighten the eyebrow/title stack instead of increasing overall header height."
    if kind == "spacing-scale-fragmented":
        return "Swap 6/10/14px values for 8/12/16px equivalents in the first view."
    if kind == "typography-ramp-fragmented":
        return "Collapse 13px and 14px micro-steps into one body-support size and keep larger jumps for titles."
    if kind == "hero-band-underfilled":
        return "Use the opening band for either stronger copy or denser supporting content rather than leaving it hollow."
    if kind == "headline-measure-too-narrow":
        return "Let the headline occupy more of its container before adding more decorative chrome."
    if kind == "panel-underfilled-vertical":
        return "Reduce vertical slack in the panel before shrinking primary conversion controls."
    return None


def _expand_patterns(term: str) -> list[tuple[str, int]]:
    lowered = term.lower()
    patterns: list[tuple[str, int]] = [(lowered, 8)]
    tokens = _TOKEN_RE.findall(term)
    for token in tokens:
        lowered_token = token.lower()
        if lowered_token.startswith("#") and len(lowered_token) > 1:
            bare = lowered_token[1:]
            patterns.extend(
                [
                    (lowered_token, 7),
                    (f'id="{bare}"', 6),
                    (f"id='{bare}'", 6),
                    (bare, 2),
                ]
            )
        elif lowered_token.startswith(".") and len(lowered_token) > 1:
            bare = lowered_token[1:]
            patterns.extend(
                [
                    (lowered_token, 6),
                    (f'class="{bare}"', 5),
                    (f"class='{bare}'", 5),
                    (bare, 2),
                ]
            )
    if len(tokens) == 0 and len(lowered) <= 64:
        patterns.append((lowered, 2 if " " in lowered else 4))
    return patterns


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
