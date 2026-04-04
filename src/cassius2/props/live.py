from __future__ import annotations

from typing import Any

from ..browser.scenario import active_element
from ..ir.model import PageSnapshot
from .core import PropertyChecker, PropertyFailure, RuleResult
from .rules import LIVE_EXPECTATION_KINDS, Rule, query_to_dict


async def evaluate_live_rule(page: Any, snapshot: PageSnapshot, rule: Rule) -> RuleResult:
    if rule.evaluation_mode != "live":
        raise ValueError(f"rule `{rule.rule_id}` is not a live rule")

    checker = PropertyChecker(snapshot)
    matched = checker.select(rule.query)
    failures: list[PropertyFailure] = []

    if not matched and not rule.optional:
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
            )
        )
        return RuleResult(
            rule_id=rule.rule_id,
            ok=False,
            scenario_id=rule.scenario,
            evaluation_mode=rule.evaluation_mode,
            query=query_to_dict(rule.query),
            matched_node_ids=(),
            failures=tuple(failures),
        )

    for expectation in rule.expectations:
        if expectation.kind not in LIVE_EXPECTATION_KINDS:
            raise ValueError(f"unsupported live expectation `{expectation.kind}`")
        failures.extend(await _check_focus_sequence(page, checker, rule, matched))

    return RuleResult(
        rule_id=rule.rule_id,
        ok=not failures,
        scenario_id=rule.scenario,
        evaluation_mode=rule.evaluation_mode,
        query=query_to_dict(rule.query),
        matched_node_ids=tuple(node.id for node in matched),
        failures=tuple(failures),
    )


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
