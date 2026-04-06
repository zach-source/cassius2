from __future__ import annotations

from typing import Any

from ..design import DesignConfig
from ..ir.model import LayoutNode, PageSnapshot, Rect
from ..props.core import PropertyChecker
from ..props.rules import CssQuery

_LEAF_TAGS = {
    "a",
    "button",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "img",
    "input",
    "label",
    "option",
    "p",
    "select",
    "span",
    "textarea",
}
_SPACING_STYLE_KEYS = (
    "margin-top",
    "margin-right",
    "margin-bottom",
    "margin-left",
    "padding-top",
    "padding-right",
    "padding-bottom",
    "padding-left",
)


def build_failure_diagnostics(rule: dict[str, Any], failure: dict[str, Any]) -> dict[str, Any]:
    witness_nodes = failure.get("witness_nodes") or []
    witness = witness_nodes[0] if witness_nodes else None
    clipping = failure.get("nearest_clipping_ancestor") or (witness or {}).get("clipping_ancestor")
    ancestors = ((witness or {}).get("dom_excerpt") or {}).get("ancestors") or []
    observed = failure.get("observed_facts") or {}
    details = failure.get("details") or {}
    first_failed_step = details.get("first_failed_step") if isinstance(details.get("first_failed_step"), dict) else None
    code = str(failure.get("code", ""))
    expectation_kind = str(failure.get("expectation_kind") or "")

    suspects: list[dict[str, Any]] = []
    root_cause_kind = "unknown"
    confidence = 0.35

    if code == "scenario-step-failed" and first_failed_step is not None:
        confidence = 0.62
        suspects.append(
            _suspect_from_scenario_step(
                first_failed_step,
                reason="The scenario diverged on this step before the rule could be evaluated.",
            )
        )
    elif code in {"focus-sequence", "tab-order"} or expectation_kind in {"focus-sequence", "tab-order"}:
        root_cause_kind = "focus-order-dom-mismatch"
        confidence = 0.94
        for item in witness_nodes[:4]:
            suspects.append(_suspect_from_node(item, relation="focus-target", reason="Matched control participates in the failing focus order."))
    elif code == "not-reachable":
        if observed.get("disabled") is True or observed.get("visible") is False or _witness_hidden(witness):
            root_cause_kind = "reachability-hidden-or-disabled"
            confidence = 0.96 if observed.get("disabled") is True else 0.89
            if witness is not None:
                suspects.append(
                    _suspect_from_node(
                        witness,
                        relation="witness",
                        reason="The matched element remains hidden or disabled after the scenario.",
                    )
                )
        elif observed.get("intersects_viewport") is False:
            root_cause_kind = "scroll-container-offscreen"
            confidence = 0.87
            if clipping is not None:
                suspects.append(
                    _suspect_from_node(
                        clipping,
                        relation="clipping-ancestor",
                        reason="A scrollable or clipping ancestor still leaves the matched element outside the viewport.",
                    )
                )
            if witness is not None:
                suspects.append(
                    _suspect_from_node(
                        witness,
                        relation="witness",
                        reason="The matched element remains outside the actionable viewport after scroll-into-view.",
                    )
                )
    elif code in {"occluded", "paint-order", "visible-overlap"} and _witness_positioned_escape(witness):
        root_cause_kind = "absolute-position-escape"
        confidence = 0.66
        if witness is not None:
            suspects.append(
                _suspect_from_node(
                    witness,
                    relation="witness",
                    reason="Positioned layout increases the chance of overlap or paint-order failures.",
                )
            )
    elif code in {"text-horizontal-overflow", "text-clipped"} and _witness_intrinsic_overflow(witness, failure):
        root_cause_kind = "intrinsic-width-overflow"
        confidence = 0.84
        if witness is not None:
            suspects.append(
                _suspect_from_node(
                    witness,
                    relation="witness",
                    reason="The text node uses intrinsic sizing or nowrap behavior that exceeds its available width.",
                )
            )
    elif clipping is not None and _clipping_explains_failure(witness, clipping, observed):
        root_cause_kind = "overflow-ancestor-clipping"
        confidence = 0.93
        suspects.append(
            _suspect_from_node(
                clipping,
                relation="clipping-ancestor",
                reason="The nearest clipping ancestor trims the witness bounds or visible rect.",
            )
        )
        if witness is not None:
            suspects.append(
                _suspect_from_node(
                    witness,
                    relation="witness",
                    reason="The matched element extends into the clipped region.",
                )
            )
    else:
        flex_parent = _find_ancestor_with_display(ancestors, "flex", require_nowrap=True)
        grid_parent = _find_ancestor_with_display(ancestors, "grid")
        if flex_parent is not None:
            root_cause_kind = "flex-nowrap-squeeze"
            confidence = 0.84
            suspects.append(
                _suspect_from_node(
                    flex_parent,
                    relation="layout-parent",
                    reason="A flex ancestor uses nowrap sizing and can squeeze or clip descendants.",
                )
            )
        elif grid_parent is not None:
            root_cause_kind = "grid-track-squeeze"
            confidence = 0.8
            suspects.append(
                _suspect_from_node(
                    grid_parent,
                    relation="layout-parent",
                    reason="A grid ancestor constrains the witness inside a narrow track.",
                )
            )
        elif _witness_positioned_escape(witness):
            root_cause_kind = "absolute-position-escape"
            confidence = 0.8
            if witness is not None:
                suspects.append(
                    _suspect_from_node(
                        witness,
                        relation="witness",
                        reason="The matched element uses absolute or fixed positioning and can escape the intended flow.",
                    )
                )
        elif _witness_intrinsic_overflow(witness, failure):
            root_cause_kind = "intrinsic-width-overflow"
            confidence = 0.82
            if witness is not None:
                suspects.append(
                    _suspect_from_node(
                        witness,
                        relation="witness",
                        reason="The matched element has intrinsic sizing signals that exceed the available width.",
                    )
                )
    if not suspects and witness is not None:
        suspects.append(
            _suspect_from_node(
                witness,
                relation="witness",
                reason="No stronger suspect was found, so the matched element is the fallback repair target.",
            )
        )

    cause_chain = [
        {
            "rank": index + 1,
            "selector": suspect.get("selector"),
            "relation": suspect.get("relation"),
            "reason": suspect.get("reason"),
        }
        for index, suspect in enumerate(suspects)
    ]
    style_signals = [
        {
            "selector": suspect.get("selector"),
            "relation": suspect.get("relation"),
            "signals": _style_signals(suspect.get("style_excerpt") or {}),
        }
        for suspect in suspects
    ]
    repo_blame_candidates = _repo_blame_candidates(rule, failure, suspects)

    return {
        "root_cause_kind": root_cause_kind,
        "confidence": round(confidence, 2),
        "cause_chain": cause_chain,
        "suspect_nodes": suspects,
        "style_signals": style_signals,
        "repair_scope_tags": _repair_scope_tags(failure, root_cause_kind),
        "repo_blame_candidates": repo_blame_candidates,
    }


def detect_visual_advisories(snapshot: PageSnapshot, design_config: DesignConfig | None = None) -> list[dict[str, Any]]:
    checker = PropertyChecker(snapshot)
    surface = _select_working_surface(snapshot, checker)
    advisories: list[dict[str, Any]] = []
    if surface is not None and surface.bounds is not None:
        viewport = snapshot.viewport_rect
        visible_rect = checker.visible_rect(surface)
        surface_top = surface.bounds.y - viewport.y
        metrics = {
            "surface_top": round(surface_top, 2),
            "surface_height": round(surface.bounds.height, 2),
            "viewport_height": snapshot.metadata.viewport_height,
            "surface_top_ratio": round(surface_top / max(snapshot.metadata.viewport_height, 1), 3),
        }

        if visible_rect is None or surface_top > snapshot.metadata.viewport_height * 0.85:
            severity = "high" if visible_rect is None else "medium"
            confidence = 0.95 if visible_rect is None else 0.87
            advisories.append(
                {
                    "kind": "working-surface-below-fold",
                    "severity": severity,
                    "confidence": round(confidence, 2),
                    "surface_selector": checker.primary_selector(surface),
                    "observed_metrics": {
                        **metrics,
                        "visible_rect": _rect_json(visible_rect),
                        "threshold": round(snapshot.metadata.viewport_height * 0.85, 2),
                    },
                    "critique": "The likely working surface starts below the first viewport or is not visibly painted in the opening view.",
                }
            )

        if surface_top > snapshot.metadata.viewport_height * 0.45:
            excess = surface_top / max(snapshot.metadata.viewport_height, 1)
            confidence = min(0.95, 0.72 + max(excess - 0.45, 0.0))
            advisories.append(
                {
                    "kind": "chrome-overweight",
                    "severity": "medium",
                    "confidence": round(confidence, 2),
                    "surface_selector": checker.primary_selector(surface),
                    "observed_metrics": {
                        **metrics,
                        "threshold": round(snapshot.metadata.viewport_height * 0.45, 2),
                        "chrome_height": round(surface_top, 2),
                    },
                    "critique": "The page chrome above the likely working surface consumes a large share of the first viewport.",
                }
            )

    wide_measure = _select_wide_measure(snapshot, checker, design_config=design_config)
    if wide_measure is not None:
        node, max_width, line_count = wide_measure
        selector = checker.primary_selector(node)
        advisories.append(
            {
                "kind": "reading-measure-too-wide",
                "severity": "low",
                "confidence": 0.79,
                "surface_selector": selector,
                "observed_metrics": {
                    "max_line_width": round(max_width, 2),
                    "viewport_width": snapshot.metadata.viewport_width,
                    "line_count": line_count,
                    "line_width_ratio": round(max_width / max(snapshot.metadata.viewport_width, 1), 3),
                    "threshold_ratio": round(
                        (design_config.reading_measure_max_ratio if design_config is not None else 0.72),
                        3,
                    ),
                },
                "critique": "A long first-view copy block uses a wide reading measure that can reduce scanability.",
            }
        )

    heading_scale = _select_flat_heading_scale(snapshot, checker)
    if heading_scale is not None:
        heading, heading_size, body_size = heading_scale
        advisories.append(
            {
                "kind": "heading-scale-too-flat",
                "severity": "low",
                "confidence": 0.74,
                "surface_selector": checker.primary_selector(heading),
                "observed_metrics": {
                    "heading_font_size": round(heading_size, 2),
                    "body_font_size": round(body_size, 2),
                    "scale_ratio": round(heading_size / max(body_size, 1.0), 3),
                    "viewport_width": snapshot.metadata.viewport_width,
                },
                "critique": "The first-view heading is close in scale to surrounding body copy, which weakens visual hierarchy.",
            }
        )

    control_cluster = _select_overcrowded_control_cluster(snapshot, checker)
    if control_cluster is not None:
        cluster, interactive_count, row_count, cluster_height = control_cluster
        advisories.append(
            {
                "kind": "control-cluster-overcrowded",
                "severity": "medium",
                "confidence": 0.78,
                "surface_selector": checker.primary_selector(cluster),
                "observed_metrics": {
                    "interactive_count": interactive_count,
                    "row_count": row_count,
                    "cluster_height": round(cluster_height, 2),
                    "cluster_height_ratio": round(cluster_height / max(snapshot.metadata.viewport_height, 1), 3),
                    "viewport_height": snapshot.metadata.viewport_height,
                },
                "critique": "A dense first-view control cluster consumes several rows before the working surface, which can slow scanning and push content down.",
            }
        )

    spacing_fragmentation = _select_spacing_scale_fragmentation(snapshot, checker, design_config=design_config)
    if spacing_fragmentation is not None:
        selector, grid_base, distinct_values, off_grid_values, sample_count, kind = spacing_fragmentation
        advisories.append(
            {
                "kind": kind,
                "severity": "low",
                "confidence": 0.76,
                "surface_selector": selector,
                "observed_metrics": {
                    "grid_base": grid_base,
                    "distinct_spacing_values": distinct_values,
                    "off_grid_values": off_grid_values,
                    "sample_count": sample_count,
                },
                "critique": (
                    "The first view uses several spacing values that drift off the configured spacing scale."
                    if design_config is not None
                    else "The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven."
                ),
            }
        )

    typography_fragmentation = _select_typography_ramp_fragmentation(snapshot, checker, design_config=design_config)
    if typography_fragmentation is not None:
        selector, unique_sizes, micro_step_count, sample_count, kind = typography_fragmentation
        advisories.append(
            {
                "kind": kind,
                "severity": "low",
                "confidence": 0.73,
                "surface_selector": selector,
                "observed_metrics": {
                    "unique_font_sizes": unique_sizes,
                    "micro_step_count": micro_step_count,
                    "sample_count": sample_count,
                },
                "critique": (
                    "The first view uses font sizes that drift off the configured type ramp."
                    if design_config is not None
                    else "The first view uses many closely spaced font sizes instead of a cleaner type ramp, which can blur hierarchy."
                ),
            }
        )

    radius_shadow_drift = _select_radius_shadow_drift(snapshot, checker, design_config=design_config)
    if radius_shadow_drift is not None:
        selector, radius_values, shadow_values = radius_shadow_drift
        advisories.append(
            {
                "kind": "radius-shadow-token-drift",
                "severity": "low",
                "confidence": 0.75,
                "surface_selector": selector,
                "observed_metrics": {
                    "off_token_radius_values": radius_values,
                    "off_token_shadow_values": shadow_values,
                },
                "critique": "Visible cards or bands use radius or shadow values that drift off the configured design tokens.",
            }
        )

    hit_target_drift = _select_hit_target_drift(snapshot, checker, design_config=design_config)
    if hit_target_drift is not None:
        selector, min_width, min_height, actual_width, actual_height = hit_target_drift
        advisories.append(
            {
                "kind": "hit-target-below-system-minimum",
                "severity": "medium",
                "confidence": 0.82,
                "surface_selector": selector,
                "observed_metrics": {
                    "min_width": round(min_width, 2),
                    "min_height": round(min_height, 2),
                    "actual_width": round(actual_width, 2),
                    "actual_height": round(actual_height, 2),
                },
                "critique": "A first-view interactive control is smaller than the configured minimum hit target.",
            }
        )

    hero_underfill = _select_underfilled_hero_band(snapshot, checker)
    if hero_underfill is not None:
        band, content_rect, content_node_count = hero_underfill
        band_bounds = band.bounds
        if band_bounds is not None:
            unused_regions = _unused_regions_within(band_bounds, content_rect)
            advisories.append(
                {
                    "kind": "hero-band-underfilled",
                    "severity": "low",
                    "confidence": 0.79,
                    "surface_selector": checker.primary_selector(band),
                    "container_selector": checker.primary_selector(band),
                    "observed_metrics": {
                        "band_width": round(band_bounds.width, 2),
                        "content_width": round(content_rect.width, 2),
                        "content_width_ratio": round(content_rect.width / max(band_bounds.width, 1.0), 3),
                        "unused_right_ratio": round((band_bounds.right - content_rect.right) / max(band_bounds.width, 1.0), 3),
                        "content_node_count": content_node_count,
                        "band_bounds": _rect_json(band_bounds),
                        "content_bounds": _rect_json(content_rect),
                        "unused_regions": unused_regions,
                    },
                    "critique": "The first band leaves a large unused region to the right of its visible content, so the opening layout underuses available width.",
                    "source": "snapshot",
                }
            )

        headline_measure = _headline_measure_for_band(band, snapshot, checker)
        if headline_measure is not None:
            heading, max_line_width, line_count, line_rect = headline_measure
            advisories.append(
                {
                    "kind": "headline-measure-too-narrow",
                    "severity": "low",
                    "confidence": 0.77,
                    "surface_selector": checker.primary_selector(heading),
                    "container_selector": checker.primary_selector(band),
                    "observed_metrics": {
                        "max_line_width": round(max_line_width, 2),
                        "line_count": line_count,
                        "viewport_width": snapshot.metadata.viewport_width,
                        "max_line_width_ratio": round(max_line_width / max(snapshot.metadata.viewport_width, 1), 3),
                        "container_bounds": _rect_json(band.bounds),
                        "heading_bounds": _rect_json(heading.bounds),
                        "heading_line_bounds": _rect_json(line_rect),
                        "unused_regions": _unused_regions_within(band.bounds, line_rect) if band.bounds is not None else [],
                    },
                    "critique": "The primary heading wraps into a narrow column even though the opening band has unused width, which makes the headline feel cramped.",
                    "source": "snapshot",
                }
            )

    return advisories


def _select_working_surface(snapshot: PageSnapshot, checker: PropertyChecker) -> LayoutNode | None:
    hinted = _hinted_node(snapshot, checker, "workingSurface")
    if hinted is not None and hinted.bounds is not None:
        return hinted
    if snapshot.root is None:
        return None
    root_document_index = snapshot.root.ref.document_index
    viewport_area = snapshot.metadata.viewport_width * snapshot.metadata.viewport_height
    candidates: list[tuple[int, float, float, LayoutNode]] = []

    for node in snapshot.all_nodes:
        if node.ref.document_index != root_document_index:
            continue
        bounds = node.bounds
        if bounds is None or bounds.is_empty:
            continue
        if bounds.width < snapshot.metadata.viewport_width * 0.5:
            continue
        if bounds.area < viewport_area * 0.2:
            continue
        if node.node_name.lower() in _LEAF_TAGS:
            continue

        child_count = sum(1 for child in node.children if child.bounds is not None and not child.bounds.is_empty)
        is_scrollable = checker._style(node, "overflow-x") in {"auto", "scroll"} or checker._style(node, "overflow-y") in {
            "auto",
            "scroll",
        }
        display = checker._style(node, "display")
        is_grid = "grid" in display
        if not (is_scrollable or is_grid or child_count >= 4):
            continue
        score = 0
        if is_scrollable:
            score += 3
        if child_count >= 4:
            score += 2
        if is_grid:
            score += 1
        candidates.append((score, bounds.y, -bounds.area, node))

    if not candidates:
        return None
    candidates.sort(key=lambda item: (-item[0], item[1], item[2]))
    return candidates[0][3]


def _clipping_explains_failure(witness: dict[str, Any] | None, clipping: dict[str, Any], observed: dict[str, Any]) -> bool:
    clip_bounds = clipping.get("bounds")
    witness_bounds = (witness or {}).get("bounds")
    if observed.get("visible_rect") is None and clip_bounds is not None:
        return True
    if clip_bounds is None or witness_bounds is None:
        return False
    return (
        witness_bounds["x"] < clip_bounds["x"]
        or witness_bounds["y"] < clip_bounds["y"]
        or witness_bounds["x"] + witness_bounds["width"] > clip_bounds["x"] + clip_bounds["width"]
        or witness_bounds["y"] + witness_bounds["height"] > clip_bounds["y"] + clip_bounds["height"]
    )


def _find_ancestor_with_display(
    ancestors: list[dict[str, Any]],
    display_token: str,
    *,
    require_nowrap: bool = False,
) -> dict[str, Any] | None:
    for ancestor in ancestors:
        styles = ancestor.get("style_excerpt") or {}
        display = str(styles.get("display", "")).lower()
        if display_token not in display:
            continue
        if require_nowrap and str(styles.get("flex-wrap", "")).lower() != "nowrap":
            continue
        return ancestor
    return None


def _witness_hidden(witness: dict[str, Any] | None) -> bool:
    styles = (witness or {}).get("style_excerpt") or {}
    display = str(styles.get("display", "")).lower()
    visibility = str(styles.get("visibility", "")).lower()
    opacity = str(styles.get("opacity", "")).strip()
    pointer_events = str(styles.get("pointer-events", "")).lower()
    return display == "none" or visibility in {"hidden", "collapse"} or opacity == "0" or pointer_events == "none"


def _witness_positioned_escape(witness: dict[str, Any] | None) -> bool:
    position = str(((witness or {}).get("style_excerpt") or {}).get("position", "")).lower()
    return position in {"absolute", "fixed"}


def _witness_intrinsic_overflow(witness: dict[str, Any] | None, failure: dict[str, Any]) -> bool:
    styles = (witness or {}).get("style_excerpt") or {}
    width = _style_px(styles.get("width"))
    min_width = _style_px(styles.get("min-width"))
    viewport_width = failure.get("viewport_width") or 0
    white_space = str(styles.get("white-space", "")).lower()
    return (
        (min_width is not None and min_width > viewport_width)
        or (width is not None and width > viewport_width)
        or white_space == "nowrap"
    )


def _style_px(value: Any) -> float | None:
    if not isinstance(value, str):
        return None
    lowered = value.strip().lower()
    if not lowered.endswith("px"):
        return None
    try:
        return float(lowered[:-2])
    except ValueError:
        return None


def _suspect_from_node(node: dict[str, Any], *, relation: str, reason: str) -> dict[str, Any]:
    return {
        "selector": node.get("selector"),
        "node_id": node.get("node_id"),
        "relation": relation,
        "reason": reason,
        "style_excerpt": node.get("style_excerpt") or {},
        "dom_excerpt": node.get("dom_excerpt") or {},
    }


def _suspect_from_scenario_step(step: dict[str, Any], *, reason: str) -> dict[str, Any]:
    selector = step.get("target_selector")
    if not selector:
        selectors = step.get("matched_selectors_before") or []
        selector = selectors[0] if selectors else None
    return {
        "selector": selector,
        "node_id": None,
        "relation": "scenario-step",
        "reason": reason,
        "style_excerpt": {},
        "dom_excerpt": {},
    }


def _style_signals(styles: dict[str, Any]) -> list[str]:
    signals: list[str] = []
    for key in (
        "display",
        "position",
        "overflow-x",
        "overflow-y",
        "flex-wrap",
        "grid-template-columns",
        "min-width",
        "width",
        "white-space",
        "overflow-wrap",
        "word-break",
        "object-fit",
        "aspect-ratio",
        "visibility",
        "opacity",
        "pointer-events",
    ):
        value = styles.get(key)
        if isinstance(value, str) and value.strip():
            signals.append(f"{key}={value}")
    return signals


def _repo_blame_candidates(
    rule: dict[str, Any],
    failure: dict[str, Any],
    suspects: list[dict[str, Any]],
) -> list[str]:
    terms: list[str] = []
    details = failure.get("details") or {}
    first_failed_step = details.get("first_failed_step") if isinstance(details.get("first_failed_step"), dict) else None
    component_selector = details.get("component_selector")
    if isinstance(component_selector, str) and component_selector and component_selector not in terms:
        terms.append(component_selector)
    if first_failed_step is not None:
        target_selector = first_failed_step.get("target_selector")
        if isinstance(target_selector, str) and target_selector and target_selector not in terms:
            terms.append(target_selector)
        for selector in first_failed_step.get("matched_selectors_before") or []:
            if selector and selector not in terms:
                terms.append(selector)
        query = first_failed_step.get("query") or {}
        query_css = query.get("css")
        if isinstance(query_css, str) and query_css and query_css not in terms:
            terms.append(query_css)
    for suspect in suspects:
        selector = suspect.get("selector")
        if isinstance(selector, str) and selector and selector not in terms:
            terms.append(selector)
        dom = suspect.get("dom_excerpt") or {}
        attributes = dom.get("attributes") or {}
        node_id = attributes.get("id")
        if isinstance(node_id, str) and node_id:
            token = f"#{node_id}"
            if token not in terms:
                terms.append(token)
        class_name = attributes.get("class")
        if isinstance(class_name, str):
            for part in class_name.split():
                token = f".{part}"
                if token not in terms:
                    terms.append(token)
    for selector in rule.get("matched_selectors") or []:
        if selector and selector not in terms:
            terms.append(selector)
    for selector in rule.get("matched_component_selectors") or []:
        if selector and selector not in terms:
            terms.append(selector)
    for witness in failure.get("witness_nodes") or []:
        dom = witness.get("dom_excerpt") or {}
        node = dom.get("node") or {}
        attributes = node.get("attributes") or {}
        node_id = attributes.get("id")
        if isinstance(node_id, str) and node_id:
            token = f"#{node_id}"
            if token not in terms:
                terms.append(token)
        class_name = attributes.get("class")
        if isinstance(class_name, str):
            for part in class_name.split():
                token = f".{part}"
                if token not in terms:
                    terms.append(token)
        text = witness.get("text")
        if isinstance(text, str) and text.strip():
            shortened = text.strip()[:80]
            if shortened not in terms:
                terms.append(shortened)
    return terms[:8]


def _repair_scope_tags(failure: dict[str, Any], root_cause_kind: str) -> list[str]:
    tags = set(failure.get("debug_scope") or [])
    tags.add(root_cause_kind)
    if root_cause_kind.endswith("clipping"):
        tags.add("css-overflow")
    if "focus" in root_cause_kind:
        tags.add("keyboard-flow")
    if "reachability" in root_cause_kind or "offscreen" in root_cause_kind:
        tags.add("scroll")
    return sorted(tags)


def _rect_json(rect: Any) -> dict[str, float] | None:
    if rect is None:
        return None
    return {
        "x": float(rect.x),
        "y": float(rect.y),
        "width": float(rect.width),
        "height": float(rect.height),
        "right": float(rect.right),
        "bottom": float(rect.bottom),
    }


def _select_wide_measure(
    snapshot: PageSnapshot,
    checker: PropertyChecker,
    *,
    design_config: DesignConfig | None = None,
) -> LayoutNode | None | tuple[LayoutNode, float, int]:
    if snapshot.root is None:
        return None
    root_document_index = snapshot.root.ref.document_index
    candidates: list[tuple[float, float, LayoutNode, int]] = []
    for node in snapshot.all_nodes:
        if node.ref.document_index != root_document_index:
            continue
        bounds = node.bounds
        if bounds is None or bounds.is_empty:
            continue
        if bounds.y > snapshot.metadata.viewport_height:
            continue
        text = checker._text_content(node).strip()
        if len(text) < 120:
            continue
        text_boxes = checker._text_boxes_for_wrap(node)
        if len(text_boxes) < 2:
            continue
        max_width = max(box.width for box in text_boxes)
        max_ratio = design_config.reading_measure_max_ratio if design_config is not None else 0.72
        if max_width <= snapshot.metadata.viewport_width * max_ratio:
            continue
        candidates.append((max_width, bounds.y, node, len(text_boxes)))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (-item[0], item[1]))
    max_width, _top, node, line_count = candidates[0]
    return (node, max_width, line_count)


def _select_flat_heading_scale(
    snapshot: PageSnapshot,
    checker: PropertyChecker,
) -> tuple[LayoutNode, float, float] | None:
    if snapshot.root is None:
        return None
    root_document_index = snapshot.root.ref.document_index
    heading_candidates: list[tuple[float, float, LayoutNode]] = []
    body_sizes: list[float] = []

    for node in snapshot.all_nodes:
        if node.ref.document_index != root_document_index:
            continue
        bounds = node.bounds
        if bounds is None or bounds.is_empty:
            continue
        visible_rect = checker.visible_rect(node)
        if visible_rect is None:
            continue
        top = visible_rect.y - snapshot.viewport_rect.y
        if top > snapshot.metadata.viewport_height * 0.6:
            continue
        font_size = _style_px(checker._style(node, "font-size"))
        if font_size is None:
            continue
        text = checker._text_content(node).strip()
        if not text:
            continue
        node_name = node.node_name.lower()
        if node_name in {"h1", "h2", "h3"}:
            heading_candidates.append((font_size, top, node))
            continue
        if len(text) >= 60 and 12 <= font_size <= 24:
            body_sizes.append(font_size)

    if not heading_candidates or not body_sizes:
        return None
    heading_candidates.sort(key=lambda item: (-item[0], item[1]))
    heading_size, _top, heading = heading_candidates[0]
    sorted_body_sizes = sorted(body_sizes)
    body_size = sorted_body_sizes[len(sorted_body_sizes) // 2]
    if heading_size / max(body_size, 1.0) >= 1.35:
        return None
    return heading, heading_size, body_size


def _select_overcrowded_control_cluster(
    snapshot: PageSnapshot,
    checker: PropertyChecker,
) -> tuple[LayoutNode, int, int, float] | None:
    if snapshot.root is None:
        return None
    root_document_index = snapshot.root.ref.document_index
    candidates: list[tuple[int, int, float, float, LayoutNode, float]] = []

    for node in snapshot.all_nodes:
        if node.ref.document_index != root_document_index:
            continue
        bounds = node.bounds
        if bounds is None or bounds.is_empty:
            continue
        visible_rect = checker.visible_rect(node)
        if visible_rect is None:
            continue
        top = visible_rect.y - snapshot.viewport_rect.y
        if top > snapshot.metadata.viewport_height * 0.45:
            continue
        if bounds.height > snapshot.metadata.viewport_height * 0.6:
            continue
        interactive_descendants = [
            descendant
            for descendant in node.walk()
            if descendant is not node and _is_interactive_control(descendant, checker, snapshot)
        ]
        if len(interactive_descendants) < 4:
            continue
        row_count = _row_count(interactive_descendants)
        cluster_height = _cluster_height(interactive_descendants)
        if row_count < 3 and cluster_height <= snapshot.metadata.viewport_height * 0.28:
            continue
        candidates.append((row_count, len(interactive_descendants), -top, -bounds.area, node, cluster_height))

    if not candidates:
        return None
    candidates.sort(reverse=True)
    row_count, interactive_count, _neg_top, _neg_area, node, cluster_height = candidates[0]
    return node, interactive_count, row_count, cluster_height


def _is_interactive_control(node: LayoutNode, checker: PropertyChecker, snapshot: PageSnapshot) -> bool:
    bounds = node.bounds
    if bounds is None or bounds.is_empty:
        return False
    if checker.visible_rect(node) is None:
        return False
    top = bounds.y - snapshot.viewport_rect.y
    if top > snapshot.metadata.viewport_height * 0.55:
        return False
    node_name = node.node_name.lower()
    if node_name in {"button", "input", "select", "textarea", "summary"}:
        return True
    if node_name == "a" and "href" in node.attributes:
        return True
    role = (node.ax.role or "").lower() if node.ax is not None and node.ax.role is not None else ""
    return role in {"button", "link", "textbox", "combobox", "tab", "switch", "checkbox", "radio"}


def _row_count(nodes: list[LayoutNode]) -> int:
    tops = sorted(node.bounds.y for node in nodes if node.bounds is not None)
    if not tops:
        return 0
    rows = 1
    current_top = tops[0]
    for top in tops[1:]:
        if abs(top - current_top) > 18:
            rows += 1
            current_top = top
    return rows


def _cluster_height(nodes: list[LayoutNode]) -> float:
    bounds = [node.bounds for node in nodes if node.bounds is not None]
    if not bounds:
        return 0.0
    top = min(item.y for item in bounds)
    bottom = max(item.bottom for item in bounds)
    return bottom - top


def _select_spacing_scale_fragmentation(
    snapshot: PageSnapshot,
    checker: PropertyChecker,
    *,
    design_config: DesignConfig | None = None,
) -> tuple[str | None, int, list[int], list[int], int, str] | None:
    if snapshot.root is None:
        return None
    root_document_index = snapshot.root.ref.document_index
    values: list[int] = []
    selector_by_value: dict[int, str | None] = {}

    for node in snapshot.all_nodes:
        if node.ref.document_index != root_document_index:
            continue
        if node.bounds is None or node.bounds.is_empty:
            continue
        visible_rect = checker.visible_rect(node)
        if visible_rect is None:
            continue
        top = visible_rect.y - snapshot.viewport_rect.y
        if top > snapshot.metadata.viewport_height * 0.8:
            continue
        for key in _SPACING_STYLE_KEYS:
            px = _style_px(checker._style(node, key))
            if px is None or px <= 0 or px > 96:
                continue
            value = int(round(px))
            values.append(value)
            selector_by_value.setdefault(value, checker.primary_selector(node))

    if len(values) < 14:
        return None
    unique_values = sorted(set(values))
    if len(unique_values) < 5:
        return None

    if design_config is not None:
        configured_values = sorted({int(round(value)) for value in design_config.spacing_scale})
        best_base = configured_values[0] if configured_values else 4
        off_grid_values = [value for value in unique_values if _distance_to_numeric_tokens(value, configured_values) > 1.0]
        off_grid_sample_count = sum(1 for value in values if _distance_to_numeric_tokens(value, configured_values) > 1.0)
        kind = "spacing-token-drift"
    else:
        best_base = min((4, 8), key=lambda base: (len([value for value in unique_values if value % base != 0]), base))
        off_grid_values = [value for value in unique_values if value % best_base != 0]
        off_grid_sample_count = sum(1 for value in values if value % best_base != 0)
        kind = "spacing-scale-fragmented"
    if len(off_grid_values) < 3:
        return None
    if off_grid_sample_count / max(len(values), 1) < 0.28:
        return None
    selector = selector_by_value.get(off_grid_values[0])
    return selector, best_base, unique_values[:10], off_grid_values[:6], len(values), kind


def _select_typography_ramp_fragmentation(
    snapshot: PageSnapshot,
    checker: PropertyChecker,
    *,
    design_config: DesignConfig | None = None,
) -> tuple[str | None, list[int], int, int, str] | None:
    if snapshot.root is None:
        return None
    root_document_index = snapshot.root.ref.document_index
    sizes: list[int] = []
    selector_by_size: dict[int, str | None] = {}

    for node in snapshot.all_nodes:
        if node.ref.document_index != root_document_index:
            continue
        if node.bounds is None or node.bounds.is_empty:
            continue
        visible_rect = checker.visible_rect(node)
        if visible_rect is None:
            continue
        top = visible_rect.y - snapshot.viewport_rect.y
        if top > snapshot.metadata.viewport_height * 0.8:
            continue
        text = checker._text_content(node).strip()
        if len(text) < 8:
            continue
        px = _style_px(checker._style(node, "font-size"))
        if px is None or px < 12 or px > 56:
            continue
        value = int(round(px))
        sizes.append(value)
        selector_by_size.setdefault(value, checker.primary_selector(node))

    if len(sizes) < 6:
        return None
    unique_sizes = sorted(set(sizes))
    if len(unique_sizes) < 5:
        return None
    if design_config is not None:
        configured_sizes = sorted({int(round(value)) for value in design_config.typography_ramp})
        micro_step_count = sum(1 for value in unique_sizes if _distance_to_numeric_tokens(value, configured_sizes) > 1.0)
        kind = "typography-ramp-drift"
        if micro_step_count < 2:
            return None
    else:
        micro_step_count = sum(1 for left, right in zip(unique_sizes, unique_sizes[1:]) if 0 < right - left <= 2)
        kind = "typography-ramp-fragmented"
        if micro_step_count < 3:
            return None
    selector = selector_by_size.get(unique_sizes[0])
    return selector, unique_sizes[:10], micro_step_count, len(sizes), kind


def _select_radius_shadow_drift(
    snapshot: PageSnapshot,
    checker: PropertyChecker,
    *,
    design_config: DesignConfig | None = None,
) -> tuple[str | None, list[float], list[str]] | None:
    if design_config is None or snapshot.root is None:
        return None
    root_document_index = snapshot.root.ref.document_index
    radius_values: dict[float, str | None] = {}
    shadow_values: dict[str, str | None] = {}

    for node in snapshot.all_nodes:
        if node.ref.document_index != root_document_index:
            continue
        if node.bounds is None or node.bounds.is_empty or checker.visible_rect(node) is None:
            continue
        top = (checker.visible_rect(node).y if checker.visible_rect(node) is not None else 0) - snapshot.viewport_rect.y
        if top > snapshot.metadata.viewport_height * 0.8:
            continue
        radius = _style_px(checker._style(node, "border-top-left-radius"))
        if radius is not None and radius > 0 and _distance_to_numeric_tokens(radius, design_config.radius_tokens) > 1.0:
            radius_values.setdefault(round(radius, 2), checker.primary_selector(node))
        shadow = str(checker._style(node, "box-shadow") or "").strip()
        if shadow and shadow != "none" and design_config.shadow_tokens and shadow not in design_config.shadow_tokens:
            shadow_values.setdefault(shadow, checker.primary_selector(node))

    if not radius_values and not shadow_values:
        return None
    selector = next(iter(radius_values.values()), None) or next(iter(shadow_values.values()), None)
    return selector, sorted(radius_values.keys())[:6], list(shadow_values.keys())[:4]


def _select_hit_target_drift(
    snapshot: PageSnapshot,
    checker: PropertyChecker,
    *,
    design_config: DesignConfig | None = None,
) -> tuple[str | None, float, float, float, float] | None:
    if design_config is None or snapshot.root is None:
        return None
    root_document_index = snapshot.root.ref.document_index
    candidates: list[tuple[float, float, str | None]] = []

    for node in snapshot.all_nodes:
        if node.ref.document_index != root_document_index:
            continue
        if not _is_interactive_control(node, checker, snapshot):
            continue
        bounds = node.bounds
        if bounds is None or bounds.is_empty:
            continue
        if bounds.width >= design_config.min_hit_width and bounds.height >= design_config.min_hit_height:
            continue
        candidates.append((bounds.width, bounds.height, checker.primary_selector(node)))

    if not candidates:
        return None
    actual_width, actual_height, selector = min(candidates, key=lambda item: (item[0] * item[1], item[0], item[1]))
    return selector, design_config.min_hit_width, design_config.min_hit_height, actual_width, actual_height


def _distance_to_numeric_tokens(value: float, tokens: tuple[float, ...] | list[int]) -> float:
    if not tokens:
        return value
    return min(abs(float(token) - value) for token in tokens)


def _select_underfilled_hero_band(
    snapshot: PageSnapshot,
    checker: PropertyChecker,
) -> tuple[LayoutNode, Any, int] | None:
    band = _find_hero_band(snapshot, checker)
    if band is None or band.bounds is None:
        return None
    content_rects = []
    for node in band.walk():
        if node is band:
            continue
        rect = checker.visible_rect(node)
        if rect is None or rect.is_empty:
            continue
        if rect.width >= band.bounds.width * 0.92 and rect.height >= band.bounds.height * 0.7:
            continue
        if not _is_contentful_band_node(node, checker):
            continue
        content_rects.append(rect)
    if len(content_rects) < 2:
        return None
    content_rect = _rect_union(content_rects)
    if content_rect is None:
        return None
    content_ratio = content_rect.width / max(band.bounds.width, 1.0)
    unused_right_ratio = (band.bounds.right - content_rect.right) / max(band.bounds.width, 1.0)
    if content_ratio >= 0.64 or unused_right_ratio <= 0.2:
        return None
    return band, content_rect, len(content_rects)


def _headline_measure_for_band(
    band: LayoutNode,
    snapshot: PageSnapshot,
    checker: PropertyChecker,
) -> tuple[LayoutNode, float, int, Rect] | None:
    if band.bounds is None:
        return None
    if snapshot.metadata.viewport_width < 700:
        return None
    heading_candidates: list[tuple[float, float, LayoutNode, int, Rect]] = []
    for node in band.walk():
        if node is band:
            continue
        if node.node_name.lower() not in {"h1", "h2", "h3"}:
            continue
        rect = checker.visible_rect(node)
        if rect is None or rect.is_empty:
            continue
        text_boxes = [box for box in (checker._visible_text_box(node, item) for item in checker._text_boxes_for_wrap(node)) if box is not None]
        if len(text_boxes) < 3:
            continue
        max_width = max(box.width for box in text_boxes)
        line_rect = _rect_union(text_boxes)
        if line_rect is None:
            continue
        font_size = _style_px(checker._style(node, "font-size")) or 0.0
        heading_candidates.append((font_size, max_width, node, len(text_boxes), line_rect))
    if not heading_candidates:
        return None
    heading_candidates.sort(key=lambda item: (-item[0], item[2].bounds.y if item[2].bounds is not None else 0))
    _font_size, max_width, node, line_count, line_rect = heading_candidates[0]
    if max_width >= band.bounds.width * 0.58:
        return None
    return node, max_width, line_count, line_rect


def _find_hero_band(snapshot: PageSnapshot, checker: PropertyChecker) -> LayoutNode | None:
    hinted = _hinted_node(snapshot, checker, "hero")
    if hinted is not None and hinted.bounds is not None:
        return hinted
    if snapshot.root is None:
        return None
    root_document_index = snapshot.root.ref.document_index
    candidates: list[tuple[float, float, float, LayoutNode]] = []
    for node in snapshot.all_nodes:
        if node.ref.document_index != root_document_index:
            continue
        bounds = node.bounds
        if bounds is None or bounds.is_empty:
            continue
        visible_rect = checker.visible_rect(node)
        if visible_rect is None:
            continue
        top = visible_rect.y - snapshot.viewport_rect.y
        if top < -4 or top > snapshot.metadata.viewport_height * 0.18:
            continue
        if bounds.width < snapshot.metadata.viewport_width * 0.78:
            continue
        if bounds.height < 140 or bounds.height > snapshot.metadata.viewport_height * 0.8:
            continue
        child_count = sum(1 for child in node.children if child.bounds is not None and not child.bounds.is_empty)
        if child_count < 2:
            continue
        candidates.append((top, -bounds.width, -bounds.height, node))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    return candidates[0][3]


def _is_contentful_band_node(node: LayoutNode, checker: PropertyChecker) -> bool:
    text = checker._text_content(node).strip()
    if len(text) >= 3:
        return True
    node_name = node.node_name.lower()
    if node_name in {"button", "input", "select", "textarea", "summary"}:
        return True
    if node_name == "a" and "href" in node.attributes:
        return True
    role = (node.ax.role or "").lower() if node.ax is not None and node.ax.role is not None else ""
    return role in {"button", "link", "textbox", "combobox", "tab", "switch", "checkbox", "radio"}


def _rect_union(rects: list[Any]) -> Any | None:
    if not rects:
        return None
    left = min(rect.x for rect in rects)
    top = min(rect.y for rect in rects)
    right = max(rect.right for rect in rects)
    bottom = max(rect.bottom for rect in rects)
    return Rect(left, top, right - left, bottom - top)


def _unused_regions_within(container: Rect | None, content: Rect | None) -> list[dict[str, float]]:
    if container is None or content is None:
        return []
    if content.right >= container.right or content.bottom <= container.y or content.y >= container.bottom:
        return []
    top = max(container.y, content.y)
    bottom = min(container.bottom, content.bottom)
    if bottom <= top:
        top = container.y
        bottom = container.bottom
    unused = Rect(content.right, top, container.right - content.right, bottom - top)
    if unused.is_empty:
        return []
    return [_rect_json(unused)] if _rect_json(unused) is not None else []


def _hinted_node(snapshot: PageSnapshot, checker: PropertyChecker, key: str) -> LayoutNode | None:
    instrumentation = snapshot.instrumentation
    if instrumentation is None or not instrumentation.hints_available:
        return None
    selector = instrumentation.hints.get(key)
    if not isinstance(selector, str) or not selector.strip():
        return None
    try:
        matches = checker.select(CssQuery(selector.strip()))
    except Exception:
        return None
    for node in matches:
        if checker.visible_rect(node) is not None:
            return node
    return matches[0] if matches else None
