from __future__ import annotations

from dataclasses import replace
from typing import Any

from ..browser.scenario import active_element, query_elements
from ..ir.model import PageSnapshot
from .core import PropertyChecker, PropertyFailure, RuleResult
from .rules import CssQuery, LIVE_EXPECTATION_KINDS, Rule, WithinQuery, query_to_dict

_LIVE_STYLE_KEYS = (
    "display",
    "position",
    "z-index",
    "width",
    "height",
    "min-width",
    "min-height",
    "overflow-x",
    "overflow-y",
    "visibility",
    "opacity",
    "transform",
    "white-space",
    "object-fit",
    "object-position",
    "box-shadow",
    "border-top-left-radius",
    "border-top-right-radius",
    "border-bottom-right-radius",
    "border-bottom-left-radius",
    "aspect-ratio",
    "pointer-events",
)


async def evaluate_live_rule(page: Any, snapshot: PageSnapshot, rule: Rule) -> RuleResult:
    if rule.evaluation_mode != "live":
        raise ValueError(f"rule `{rule.rule_id}` is not a live rule")

    checker = PropertyChecker(snapshot)
    failures: list[PropertyFailure] = []
    component_query = query_to_dict(rule.component) if rule.component is not None else None
    root_query = query_to_dict(rule.root_query) if rule.root_query is not None else None
    components = checker.select(rule.component) if rule.component is not None else []
    live_components = await query_elements(page, rule.component) if rule.component is not None else []
    matched: list[Any] = []
    live_matches: list[Any] = []

    if rule.component is not None and not live_components and not rule.optional:
        failures.append(
            PropertyFailure(
                code="component-query-empty",
                message="rule component query did not match any component roots",
                rule_id=rule.rule_id,
                scenario_id=rule.scenario,
                expectation_kind=next((item.kind for item in rule.expectations), None),
                query=query_to_dict(rule.query),
                viewport_width=snapshot.metadata.viewport_width,
                critique="The live rule component query did not match any component roots after the scenario steps completed.",
                debug_scope=("selection-state",),
                observed_facts={"count": 0},
                expected_facts={"count": "at least 1"},
            )
        )
        return RuleResult(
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
            component_query=component_query,
            root_query=root_query,
            matched_component_node_ids=(),
            matched_component_selectors=(),
            matched_node_ids=(),
            matched_selectors=(),
            failures=tuple(failures),
        )

    if rule.component is None:
        matched = checker.select(rule.query)
        live_matches = await query_elements(page, rule.query)

    if rule.component is None and not live_matches and not rule.optional:
        failures.append(
            PropertyFailure(
                code="query-empty",
                message="rule query did not match any nodes",
                rule_id=rule.rule_id,
                scenario_id=rule.scenario,
                expectation_kind=next((item.kind for item in rule.expectations), None),
                query=query_to_dict(rule.query),
                viewport_width=snapshot.metadata.viewport_width,
                critique="The live rule query did not match any nodes after the scenario steps completed.",
                debug_scope=("selection-state",),
                observed_facts={"count": 0},
                expected_facts={"count": "at least 1"},
            )
        )
        return RuleResult(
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
            component_query=component_query,
            root_query=root_query,
            matched_component_node_ids=tuple(node.id for node in components),
            matched_component_selectors=tuple(match.css_path for match in live_components if match.css_path),
            matched_node_ids=(),
            matched_selectors=(),
            failures=tuple(failures),
        )

    if rule.component is not None:
        selector_to_component = {
            selector: node
            for node in components
            if (selector := checker.primary_selector(node)) is not None
        }
        for live_component in live_components:
            if not live_component.css_path:
                continue
            snapshot_component = selector_to_component.get(live_component.css_path)
            scoped_query = WithinQuery(scope=CssQuery(live_component.css_path), query=rule.query)
            scoped_live_matches = await query_elements(page, scoped_query)
            scoped_matched = (
                checker.select_in_scope(snapshot_component, rule.query)
                if snapshot_component is not None
                else []
            )
            matched.extend(node for node in scoped_matched if node not in matched)
            live_matches.extend(match for match in scoped_live_matches if match not in live_matches)
            if not scoped_live_matches and not rule.optional:
                witness_nodes = ()
                details: dict[str, Any] = {}
                if snapshot_component is not None:
                    witness_nodes = (checker.witness_node(snapshot_component),)
                    details = {
                        "component_node_id": snapshot_component.id,
                        "component_selector": live_component.css_path,
                    }
                failures.append(
                    PropertyFailure(
                        code="query-empty",
                        message="rule query did not match any nodes inside the component scope",
                        rule_id=rule.rule_id,
                        scenario_id=rule.scenario,
                        expectation_kind=next((item.kind for item in rule.expectations), None),
                        query=query_to_dict(rule.query),
                        node_ids=(snapshot_component.id,) if snapshot_component is not None else (),
                        witness_nodes=witness_nodes,
                        viewport_width=snapshot.metadata.viewport_width,
                        critique="The live rule query did not match any nodes inside the matched component instance after the scenario steps completed.",
                        debug_scope=("selection-state",),
                        observed_facts={"count": 0},
                        expected_facts={"count": "at least 1"},
                        details=details,
                    )
                )
                continue
            for expectation in rule.expectations:
                scoped_failures = await _evaluate_live_expectation(
                    page,
                    checker,
                    rule,
                    expectation,
                    scoped_matched,
                    scoped_live_matches,
                )
                if snapshot_component is not None:
                    scoped_failures = [
                        replace(
                            failure,
                            details={
                                **failure.details,
                                "component_node_id": snapshot_component.id,
                                "component_selector": live_component.css_path,
                            },
                        )
                        for failure in scoped_failures
                    ]
                failures.extend(scoped_failures)
    else:
        for expectation in rule.expectations:
            failures.extend(await _evaluate_live_expectation(page, checker, rule, expectation, matched, live_matches))

    return RuleResult(
        rule_id=rule.rule_id,
        ok=not failures,
        scenario_id=rule.scenario,
        evaluation_mode=rule.evaluation_mode,
        description=rule.description,
        origin=rule.origin,
        component_id=rule.component_id,
        contract_path=rule.contract_path,
        host_id=rule.host_id,
        query=query_to_dict(rule.query),
        component_query=component_query,
        root_query=root_query,
        matched_component_node_ids=tuple(node.id for node in components),
        matched_component_selectors=tuple(match.css_path for match in live_components if match.css_path),
        matched_node_ids=tuple(node.id for node in matched),
        matched_selectors=tuple(match.css_path for match in live_matches if match.css_path),
        failures=tuple(failures),
    )


async def _evaluate_live_expectation(
    page: Any,
    checker: PropertyChecker,
    rule: Rule,
    expectation: Any,
    matched: list[Any],
    live_matches: list[Any],
) -> list[PropertyFailure]:
    if expectation.kind not in LIVE_EXPECTATION_KINDS:
        raise ValueError(f"unsupported live expectation `{expectation.kind}`")
    if expectation.kind == "focus-sequence":
        return await _check_focus_sequence(page, checker, rule, matched)
    if expectation.kind == "reachable":
        return await _check_reachable(page, checker, rule, matched, live_matches)
    if expectation.kind == "image-loaded":
        return await _check_image_loaded(page, checker, rule, matched, live_matches)
    if expectation.kind == "image-scale-at-most":
        return await _check_image_scale_at_most(page, checker, rule, matched, live_matches, expectation.threshold)
    raise ValueError(f"unsupported live expectation `{expectation.kind}`")


async def _check_focus_sequence(
    page: Any,
    checker: PropertyChecker,
    rule: Rule,
    matched: list[Any],
) -> list[PropertyFailure]:
    selector_to_node: dict[str, Any] = {}
    missing_selectors = []
    for node in matched:
        selector = checker.primary_selector(node)
        if selector is None:
            missing_selectors.append(node)
            continue
        selector_to_node[selector] = node

    if missing_selectors:
        return [
            PropertyFailure(
                code="missing-selector",
                message="matched node could not be mapped back to a stable live selector",
                rule_id=rule.rule_id,
                scenario_id=rule.scenario,
                expectation_kind="focus-sequence",
                query=query_to_dict(rule.query),
                node_ids=tuple(node.id for node in missing_selectors),
                witness_nodes=tuple(checker.witness_node(node) for node in missing_selectors),
                viewport_width=checker.snapshot.metadata.viewport_width,
                critique="The live focus check could not derive a stable selector for one or more matched nodes.",
            )
        ]

    expected_ids = [node.id for node in matched]
    expected_selectors = list(selector_to_node.keys())
    await page.evaluate(
        """() => {
          const active = document.activeElement;
          if (active && typeof active.blur === "function") {
            active.blur();
          }
        }"""
    )

    actual_ids: list[str] = []
    actual_selectors: list[str] = []
    max_tabs = max(24, len(expected_ids) * 8 + 8)
    for _ in range(max_tabs):
        await page.keyboard.press("Tab")
        active = await active_element(page)
        if active is None or not active.css_path:
            continue
        node = selector_to_node.get(active.css_path)
        if node is None:
            continue
        if actual_ids and actual_ids[-1] == node.id:
            continue
        actual_ids.append(node.id)
        actual_selectors.append(active.css_path)
        if len(actual_ids) == len(expected_ids):
            break

    if actual_ids == expected_ids:
        return []

    return [
        PropertyFailure(
            code="focus-sequence",
            message="matched nodes do not appear in the expected browser tab sequence",
            rule_id=rule.rule_id,
            scenario_id=rule.scenario,
            expectation_kind="focus-sequence",
            query=query_to_dict(rule.query),
            node_ids=tuple(expected_ids),
            debug_scope=("focus",),
            observed_facts={"actual": actual_ids, "actual_selectors": actual_selectors},
            expected_facts={"expected": expected_ids, "expected_selectors": expected_selectors},
            witness_nodes=tuple(checker.witness_node(node) for node in matched),
            viewport_width=checker.snapshot.metadata.viewport_width,
            details={
                "expected": ",".join(expected_ids),
                "actual": ",".join(actual_ids),
                "expected_selectors": expected_selectors,
                "actual_selectors": actual_selectors,
                "tab_presses": max_tabs,
            },
            critique="Browser Tab traversal reached the matched elements in a different order or failed to reach some of them.",
        )
    ]


async def _check_reachable(
    page: Any,
    checker: PropertyChecker,
    rule: Rule,
    matched: list[Any],
    live_matches: list[Any],
) -> list[PropertyFailure]:
    selector_to_node = {}
    for node in matched:
        selector = checker.primary_selector(node)
        if selector is not None:
            selector_to_node[selector] = node

    viewport = page.viewport_size or {
        "width": checker.snapshot.metadata.viewport_width,
        "height": checker.snapshot.metadata.viewport_height,
    }
    failures: list[PropertyFailure] = []

    for match in live_matches:
        selector = match.css_path
        locator = page.locator(f"css={selector}").first
        await locator.evaluate(
            """(node) => {
              node.scrollIntoView({block: "center", inline: "center", behavior: "instant"});
            }"""
        )
        await page.wait_for_timeout(40)

        bounding_box = await locator.bounding_box()
        is_visible = await locator.is_visible()
        is_disabled = await locator.evaluate(
            """(node) => {
              const ariaDisabled = node.getAttribute("aria-disabled");
              return Boolean(node.disabled) || ariaDisabled === "true";
            }"""
        )
        intersects_viewport = False
        if bounding_box is not None:
            intersects_viewport = (
                bounding_box["width"] > 0
                and bounding_box["height"] > 0
                and bounding_box["x"] + bounding_box["width"] > 0
                and bounding_box["y"] + bounding_box["height"] > 0
                and bounding_box["x"] < viewport["width"]
                and bounding_box["y"] < viewport["height"]
            )
        if is_visible and not is_disabled and intersects_viewport:
            continue

        snapshot_node = selector_to_node.get(selector)
        witness_nodes = ()
        if snapshot_node is not None:
            base_witness = checker.witness_node(snapshot_node)
            style_excerpt = base_witness.style_excerpt or await _live_style_excerpt(locator)
            witness_nodes = (replace(base_witness, style_excerpt=style_excerpt),)
        node_ids = (snapshot_node.id,) if snapshot_node is not None else ()
        failures.append(
            PropertyFailure(
                code="not-reachable",
                message="matched node could not be made visibly actionable after browser scroll-into-view",
                rule_id=rule.rule_id,
                scenario_id=rule.scenario,
                expectation_kind="reachable",
                query=query_to_dict(rule.query),
                node_ids=node_ids,
                debug_scope=("scroll-reachability",),
                observed_facts={
                    "selector": selector,
                    "visible": is_visible,
                    "disabled": bool(is_disabled),
                    "intersects_viewport": intersects_viewport,
                    "bounding_box": bounding_box,
                },
                expected_facts={"reachable": True},
                witness_nodes=witness_nodes,
                viewport_width=checker.snapshot.metadata.viewport_width,
                details={
                    "selector": selector,
                    "bounding_box": bounding_box,
                    "viewport": viewport,
                },
                critique="The scenario matched the element, but a browser scroll-into-view attempt still did not make it visibly actionable.",
            )
        )
    return failures


async def _check_image_loaded(
    page: Any,
    checker: PropertyChecker,
    rule: Rule,
    matched: list[Any],
    live_matches: list[Any],
) -> list[PropertyFailure]:
    selector_to_node = {
        selector: node
        for node in matched
        if (selector := checker.primary_selector(node)) is not None
    }
    failures: list[PropertyFailure] = []
    for match in live_matches:
        selector = match.css_path
        locator = page.locator(f"css={selector}").first
        details = await _inspect_live_image(locator)
        if details["kind"] != "img":
            snapshot_node = selector_to_node.get(selector)
            witness_nodes = _image_witness_nodes(checker, snapshot_node, details)
            failures.append(
                PropertyFailure(
                    code="unsupported-image-kind",
                    message="matched node is not an HTML image element",
                    rule_id=rule.rule_id,
                    scenario_id=rule.scenario,
                    expectation_kind="image-loaded",
                    query=query_to_dict(rule.query),
                    node_ids=(snapshot_node.id,) if snapshot_node is not None else (),
                    debug_scope=("image",),
                    observed_facts={"selector": selector, "kind": details["kind"]},
                    expected_facts={"kind": "img"},
                    witness_nodes=witness_nodes,
                    viewport_width=checker.snapshot.metadata.viewport_width,
                    critique="The matched node is not an HTML image element, so image load state cannot be validated.",
                )
            )
            continue
        if details["loaded"]:
            continue
        snapshot_node = selector_to_node.get(selector)
        failures.append(
            PropertyFailure(
                code="image-not-loaded",
                message="image has not finished loading or has no intrinsic dimensions",
                rule_id=rule.rule_id,
                scenario_id=rule.scenario,
                expectation_kind="image-loaded",
                query=query_to_dict(rule.query),
                node_ids=(snapshot_node.id,) if snapshot_node is not None else (),
                debug_scope=("image",),
                observed_facts={
                    "selector": selector,
                    "complete": details["complete"],
                    "current_src": details["current_src"],
                    "natural_width": details["natural_width"],
                    "natural_height": details["natural_height"],
                },
                expected_facts={"loaded": True},
                witness_nodes=_image_witness_nodes(checker, snapshot_node, details),
                viewport_width=checker.snapshot.metadata.viewport_width,
                details={"selector": selector, **details},
                critique="The matched image has not finished loading or exposes no intrinsic dimensions yet.",
            )
        )
    return failures


async def _check_image_scale_at_most(
    page: Any,
    checker: PropertyChecker,
    rule: Rule,
    matched: list[Any],
    live_matches: list[Any],
    threshold: float | None,
) -> list[PropertyFailure]:
    assert threshold is not None
    selector_to_node = {
        selector: node
        for node in matched
        if (selector := checker.primary_selector(node)) is not None
    }
    failures: list[PropertyFailure] = []
    for match in live_matches:
        selector = match.css_path
        locator = page.locator(f"css={selector}").first
        details = await _inspect_live_image(locator)
        snapshot_node = selector_to_node.get(selector)
        if details["kind"] != "img":
            failures.append(
                PropertyFailure(
                    code="unsupported-image-kind",
                    message="matched node is not an HTML image element",
                    rule_id=rule.rule_id,
                    scenario_id=rule.scenario,
                    expectation_kind="image-scale-at-most",
                    query=query_to_dict(rule.query),
                    node_ids=(snapshot_node.id,) if snapshot_node is not None else (),
                    debug_scope=("image",),
                    observed_facts={"selector": selector, "kind": details["kind"]},
                    expected_facts={"kind": "img"},
                    witness_nodes=_image_witness_nodes(checker, snapshot_node, details),
                    viewport_width=checker.snapshot.metadata.viewport_width,
                    details={"selector": selector, **details},
                    critique="The matched node is not an HTML image element, so rendered image scale cannot be measured.",
                )
            )
            continue
        if not details["loaded"]:
            failures.append(
                PropertyFailure(
                    code="image-not-loaded",
                    message="image has not finished loading or has no intrinsic dimensions",
                    rule_id=rule.rule_id,
                    scenario_id=rule.scenario,
                    expectation_kind="image-scale-at-most",
                    query=query_to_dict(rule.query),
                    node_ids=(snapshot_node.id,) if snapshot_node is not None else (),
                    debug_scope=("image",),
                    observed_facts={
                        "selector": selector,
                        "complete": details["complete"],
                        "current_src": details["current_src"],
                        "natural_width": details["natural_width"],
                        "natural_height": details["natural_height"],
                    },
                    expected_facts={"loaded": True},
                    witness_nodes=_image_witness_nodes(checker, snapshot_node, details),
                    viewport_width=checker.snapshot.metadata.viewport_width,
                    details={"selector": selector, **details},
                    critique="The matched image has not finished loading or exposes no intrinsic dimensions yet.",
                )
            )
            continue
        scale_x = details["scale_x"]
        scale_y = details["scale_y"]
        if max(scale_x, scale_y) <= threshold:
            continue
        failures.append(
            PropertyFailure(
                code="image-upscaled-too-much",
                message="image is rendered above the configured intrinsic scale threshold",
                rule_id=rule.rule_id,
                scenario_id=rule.scenario,
                expectation_kind="image-scale-at-most",
                query=query_to_dict(rule.query),
                node_ids=(snapshot_node.id,) if snapshot_node is not None else (),
                debug_scope=("image", "layout"),
                observed_facts={
                    "selector": selector,
                    "natural_width": details["natural_width"],
                    "natural_height": details["natural_height"],
                    "rendered_width": details["rendered_width"],
                    "rendered_height": details["rendered_height"],
                    "scale_x": scale_x,
                    "scale_y": scale_y,
                    "object_fit": details["style_excerpt"].get("object-fit"),
                },
                expected_facts={"max_scale": threshold},
                witness_nodes=_image_witness_nodes(checker, snapshot_node, details),
                viewport_width=checker.snapshot.metadata.viewport_width,
                details={"selector": selector, **details},
                critique="The image is being upscaled beyond the configured intrinsic-size threshold.",
            )
        )
    return failures


def _image_witness_nodes(checker: PropertyChecker, snapshot_node: Any, details: dict[str, Any]) -> tuple[Any, ...]:
    if snapshot_node is None:
        return ()
    base = checker.witness_node(snapshot_node)
    style_excerpt = dict(base.style_excerpt)
    style_excerpt.update(details.get("style_excerpt") or {})
    return (replace(base, style_excerpt=style_excerpt),)


async def _inspect_live_image(locator: Any) -> dict[str, Any]:
    return await locator.evaluate(
        """(node, keys) => {
          const style = getComputedStyle(node);
          const styleExcerpt = {};
          for (const key of keys) {
            const value = style.getPropertyValue(key);
            if (value) {
              styleExcerpt[key] = value;
            }
          }
          const rect = node.getBoundingClientRect();
          const tag = node.tagName.toLowerCase();
          if (!(node instanceof HTMLImageElement)) {
            return {
              kind: tag,
              loaded: false,
              complete: null,
              current_src: null,
              natural_width: null,
              natural_height: null,
              rendered_width: rect.width,
              rendered_height: rect.height,
              scale_x: null,
              scale_y: null,
              style_excerpt: styleExcerpt,
            };
          }
          const naturalWidth = Number(node.naturalWidth || 0);
          const naturalHeight = Number(node.naturalHeight || 0);
          const loaded = Boolean(node.complete) && naturalWidth > 0 && naturalHeight > 0;
          return {
            kind: "img",
            loaded,
            complete: Boolean(node.complete),
            current_src: node.currentSrc || node.src || null,
            natural_width: naturalWidth,
            natural_height: naturalHeight,
            rendered_width: rect.width,
            rendered_height: rect.height,
            scale_x: naturalWidth > 0 ? rect.width / naturalWidth : null,
            scale_y: naturalHeight > 0 ? rect.height / naturalHeight : null,
            style_excerpt: styleExcerpt,
          };
        }""",
        list(_LIVE_STYLE_KEYS),
    )


async def _live_style_excerpt(locator: Any) -> dict[str, str]:
    return await locator.evaluate(
        """(node, keys) => {
          const style = getComputedStyle(node);
          const result = {};
          for (const key of keys) {
            const value = style.getPropertyValue(key);
            if (value) {
              result[key] = value;
            }
          }
          return result;
        }""",
        list(_LIVE_STYLE_KEYS),
    )
