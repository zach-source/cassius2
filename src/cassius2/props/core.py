from __future__ import annotations

from dataclasses import dataclass, field, replace
from itertools import combinations, product
import re
from typing import Any, Iterable

from ..ir.model import LayoutNode, PageSnapshot, Rect
from .rules import (
    AllQuery,
    AnyQuery,
    CssQuery,
    Expectation,
    NotQuery,
    Query,
    RoleQuery,
    Rule,
    Ruleset,
    TextQuery,
    WithinQuery,
    query_to_dict,
)

_IDENT_RE = re.compile(r"[a-zA-Z_][a-zA-Z0-9_-]*")
_ATTR_RE = re.compile(
    r"^\[\s*([a-zA-Z_:][-a-zA-Z0-9_:]*)\s*(?:=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\]]+)))?\s*\]$"
)
_CLIPPING_OVERFLOW = {"auto", "clip", "hidden", "scroll"}
_DEBUG_STYLE_KEYS = (
    "display",
    "position",
    "z-index",
    "width",
    "height",
    "min-width",
    "min-height",
    "max-width",
    "max-height",
    "box-sizing",
    "margin-top",
    "margin-right",
    "margin-bottom",
    "margin-left",
    "padding-top",
    "padding-right",
    "padding-bottom",
    "padding-left",
    "overflow-x",
    "overflow-y",
    "flex-direction",
    "flex-wrap",
    "justify-content",
    "align-items",
    "align-self",
    "flex-grow",
    "flex-shrink",
    "flex-basis",
    "grid-template-columns",
    "grid-template-rows",
    "grid-auto-flow",
    "grid-column-start",
    "grid-column-end",
    "grid-row-start",
    "grid-row-end",
    "top",
    "right",
    "bottom",
    "left",
    "transform",
    "white-space",
    "overflow-wrap",
    "word-break",
    "text-overflow",
    "-webkit-line-clamp",
    "font-family",
    "font-size",
    "line-height",
    "letter-spacing",
    "box-shadow",
    "border-top-left-radius",
    "border-top-right-radius",
    "border-bottom-right-radius",
    "border-bottom-left-radius",
    "aspect-ratio",
    "object-fit",
    "object-position",
    "pointer-events",
    "visibility",
    "opacity",
)


@dataclass(slots=True, frozen=True)
class PropertyFailure:
    code: str
    message: str
    rule_id: str
    scenario_id: str = "initial"
    expectation_kind: str | None = None
    query: dict[str, Any] | None = None
    node_ids: tuple[str, ...] = ()
    critique: str | None = None
    debug_scope: tuple[str, ...] = ()
    observed_facts: dict[str, Any] = field(default_factory=dict)
    expected_facts: dict[str, Any] = field(default_factory=dict)
    witness_nodes: tuple["WitnessNode", ...] = ()
    viewport_width: int | None = None
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True, frozen=True)
class WitnessNode:
    node_id: str
    selector: str | None = None
    selectors: tuple[str, ...] = ()
    role: str | None = None
    name: str | None = None
    text: str | None = None
    bounds: Rect | None = None
    visible_rect: Rect | None = None
    style_excerpt: dict[str, str] = field(default_factory=dict)
    dom_excerpt: dict[str, Any] = field(default_factory=dict)
    clipping_ancestor: dict[str, Any] | None = None


@dataclass(slots=True, frozen=True)
class RuleResult:
    rule_id: str
    ok: bool
    scenario_id: str = "initial"
    evaluation_mode: str = "snapshot"
    description: str | None = None
    origin: str = "page"
    component_id: str | None = None
    contract_path: str | None = None
    host_id: str | None = None
    query: dict[str, Any] | None = None
    component_query: dict[str, Any] | None = None
    root_query: dict[str, Any] | None = None
    matched_component_node_ids: tuple[str, ...] = ()
    matched_component_selectors: tuple[str, ...] = ()
    matched_node_ids: tuple[str, ...] = ()
    matched_selectors: tuple[str, ...] = ()
    failures: tuple[PropertyFailure, ...] = ()


@dataclass(slots=True, frozen=True)
class CheckResult:
    ok: bool
    url: str
    title: str
    viewport_width: int
    viewport_height: int
    rule_results: tuple[RuleResult, ...] = ()


@dataclass(slots=True, frozen=True)
class _CompoundSelector:
    tag: str | None = None
    node_id: str | None = None
    classes: tuple[str, ...] = ()
    attrs: tuple[tuple[str, str | None], ...] = ()


class PropertyChecker:
    """Evaluate runtime layout rules against a normalized page snapshot."""

    def __init__(self, snapshot: PageSnapshot) -> None:
        self.snapshot = snapshot
        self._parents: dict[str, LayoutNode | None] = {}
        self._node_by_id: dict[str, LayoutNode] = {}
        self._query_cache: dict[Query, tuple[LayoutNode, ...]] = {}
        for root in snapshot.document_roots:
            self._index_tree(root, parent=None)

    def _index_tree(self, node: LayoutNode, *, parent: LayoutNode | None) -> None:
        self._parents[node.id] = parent
        self._node_by_id[node.id] = node
        for child in node.children:
            self._index_tree(child, parent=node)

    def nodes_with_bounds(self) -> list[LayoutNode]:
        return [node for node in self.snapshot.all_nodes if node.bounds is not None]

    def select(self, query: Query) -> list[LayoutNode]:
        cached = self._query_cache.get(query)
        if cached is not None:
            return list(cached)

        matched_ids = self._evaluate_query_to_ids(query)
        ordered = tuple(node for node in self.snapshot.all_nodes if node.id in matched_ids)
        self._query_cache[query] = ordered
        return list(ordered)

    def select_in_scope(self, scope: LayoutNode, query: Query) -> list[LayoutNode]:
        return [node for node in self.select(query) if self._node_within_scope(node, scope)]

    def evaluate_ruleset(self, ruleset: Ruleset) -> CheckResult:
        unsupported = [rule.rule_id for rule in ruleset.rules if rule.evaluation_mode != "snapshot"]
        if unsupported:
            raise ValueError(
                "PropertyChecker only supports snapshot rules; "
                f"live rules present: {', '.join(unsupported)}"
            )
        rule_results = tuple(self.evaluate_rule(rule) for rule in ruleset.rules)
        return CheckResult(
            ok=all(result.ok for result in rule_results),
            url=self.snapshot.metadata.url,
            title=self.snapshot.metadata.title,
            viewport_width=self.snapshot.metadata.viewport_width,
            viewport_height=self.snapshot.metadata.viewport_height,
            rule_results=rule_results,
        )

    def evaluate_rule(self, rule: Rule) -> RuleResult:
        if rule.evaluation_mode != "snapshot":
            raise ValueError(
                f"PropertyChecker only supports snapshot rules, got `{rule.rule_id}` with mode `{rule.evaluation_mode}`"
            )
        failures: list[PropertyFailure] = []
        components = self.select(rule.component) if rule.component is not None else []
        component_query = query_to_dict(rule.component) if rule.component is not None else None
        root_query = query_to_dict(rule.root_query) if rule.root_query is not None else None
        matched: list[LayoutNode] = []

        if rule.component is not None:
            if not components and not rule.optional:
                failures.append(
                    self._failure(
                        code="component-query-empty",
                        message="rule component query did not match any component roots",
                        rule=rule,
                        critique="The rule component query did not match any component roots in the captured page state.",
                        observed_facts={"count": 0},
                        expected_facts={"count": "at least 1"},
                        debug_scope=("selection-state",),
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
            for component_root in components:
                scoped_matches = self.select_in_scope(component_root, rule.query)
                matched.extend(node for node in scoped_matches if node not in matched)
                if not scoped_matches and not rule.optional:
                    failures.append(
                        self._failure(
                            code="query-empty",
                            message="rule query did not match any nodes inside the component scope",
                            rule=rule,
                            nodes=(component_root,),
                            critique="The rule query did not match any nodes inside the matched component instance.",
                            observed_facts={"count": 0},
                            expected_facts={"count": "at least 1"},
                            debug_scope=("selection-state",),
                            component_root=component_root,
                        )
                    )
                    continue
                for expectation in rule.expectations:
                    failures.extend(self._evaluate_expectation(rule, scoped_matches, expectation, component_root=component_root))
        else:
            matched = self.select(rule.query)
            if not matched and not rule.optional:
                failures.append(
                    self._failure(
                        code="query-empty",
                        message="rule query did not match any nodes",
                        rule=rule,
                        critique="The rule query did not match any nodes in the captured page state.",
                        observed_facts={"count": 0},
                        expected_facts={"count": "at least 1"},
                        debug_scope=("selection-state",),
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
                    matched_component_selectors=tuple(
                        selector for selector in (self.primary_selector(node) for node in components) if selector is not None
                    ),
                    matched_node_ids=(),
                    matched_selectors=(),
                    failures=tuple(failures),
                )

            for expectation in rule.expectations:
                failures.extend(self._evaluate_expectation(rule, matched, expectation))

        if rule.component is None and not matched and not rule.optional:
            failures.append(
                self._failure(
                    code="query-empty",
                    message="rule query did not match any nodes",
                    rule=rule,
                    critique="The rule query did not match any nodes in the captured page state.",
                    observed_facts={"count": 0},
                    expected_facts={"count": "at least 1"},
                    debug_scope=("selection-state",),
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
                matched_component_selectors=tuple(
                    selector for selector in (self.primary_selector(node) for node in components) if selector is not None
                ),
                matched_node_ids=(),
                matched_selectors=(),
                failures=tuple(failures),
            )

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
            matched_component_selectors=tuple(
                selector for selector in (self.primary_selector(node) for node in components) if selector is not None
            ),
            matched_node_ids=tuple(node.id for node in matched),
            matched_selectors=tuple(
                selector for selector in (self.primary_selector(node) for node in matched) if selector is not None
            ),
            failures=tuple(failures),
        )

    def _evaluate_expectation(
        self,
        rule: Rule,
        matched: list[LayoutNode],
        expectation: Expectation,
        *,
        component_root: LayoutNode | None = None,
    ) -> list[PropertyFailure]:
        failures: list[PropertyFailure]
        if expectation.kind in {"visible", "in-viewport", "fully-in-viewport"}:
            failures = self._check_visible(
                rule,
                matched,
                expectation_kind=expectation.kind,
                full=expectation.full or expectation.kind == "fully-in-viewport",
            )
        elif expectation.kind == "no-overflow-x":
            failures = self._check_no_overflow_x(rule, matched, expectation_kind=expectation.kind)
        elif expectation.kind == "no-overlap":
            if expectation.against is not None:
                against = (
                    self.select_in_scope(component_root, expectation.against)
                    if component_root is not None
                    else self.select(expectation.against)
                )
            else:
                against = None
            failures = self._check_no_overlap(rule, matched, against=against, expectation_kind=expectation.kind)
        elif expectation.kind == "min-size":
            assert expectation.width is not None
            assert expectation.height is not None
            failures = self._check_min_size(
                rule,
                matched,
                expectation_kind=expectation.kind,
                min_width=expectation.width,
                min_height=expectation.height,
            )
        elif expectation.kind in {"not-occluded", "paint-order"}:
            if expectation.against is not None:
                against = (
                    self.select_in_scope(component_root, expectation.against)
                    if component_root is not None
                    else self.select(expectation.against)
                )
            else:
                against = None
            failures = self._check_not_occluded(
                rule,
                matched,
                against=against,
                expectation_kind=expectation.kind,
            )
        elif expectation.kind == "tab-order":
            failures = self._check_tab_order(rule, matched, expectation_kind=expectation.kind)
        elif expectation.kind == "count":
            failures = self._check_count(rule, matched, expectation=expectation, expectation_kind=expectation.kind)
        elif expectation.kind == "attr-equals":
            failures = self._check_attr_equals(rule, matched, expectation=expectation, expectation_kind=expectation.kind)
        elif expectation.kind == "text-contains":
            failures = self._check_text_contains(rule, matched, expectation=expectation, expectation_kind=expectation.kind)
        elif expectation.kind == "value-equals":
            failures = self._check_value_equals(rule, matched, expectation=expectation, expectation_kind=expectation.kind)
        elif expectation.kind == "app-state-equals":
            failures = self._check_app_state_equals(rule, matched, expectation=expectation, expectation_kind=expectation.kind)
        elif expectation.kind == "text-wraps":
            failures = self._check_text_wraps(rule, matched, expectation_kind=expectation.kind)
        elif expectation.kind == "chart-readable":
            failures = self._check_chart_readable(
                rule,
                matched,
                expectation_kind=expectation.kind,
                min_width=expectation.width,
                min_height=expectation.height,
            )
        else:
            raise ValueError(f"unsupported expectation kind `{expectation.kind}`")
        if component_root is None:
            return failures
        return [
            replace(
                failure,
                details={
                    **failure.details,
                    "component_node_id": component_root.id,
                    "component_selector": self.primary_selector(component_root),
                },
            )
            for failure in failures
        ]

    def _check_visible(
        self,
        rule: Rule,
        nodes: Iterable[LayoutNode],
        *,
        expectation_kind: str,
        full: bool,
    ) -> list[PropertyFailure]:
        failures: list[PropertyFailure] = []
        for node in nodes:
            visible_rect = self.visible_rect(node)
            if visible_rect is None:
                failures.append(
                    self._failure(
                        code="not-visible",
                        message="node is not visibly painted inside the viewport",
                        rule=rule,
                        expectation_kind=expectation_kind,
                        nodes=(node,),
                        critique="The element is not painted inside the current viewport after clipping.",
                        observed_facts={"visible_rect": None},
                        expected_facts={"visible": True, "fully_visible": full},
                        debug_scope=("layout", "clipping"),
                    )
                )
                continue
            bounds = node.bounds
            if full and bounds is not None and not visible_rect.contains(bounds):
                failures.append(
                    self._failure(
                        code="partially-visible",
                        message="node is only partially visible after clipping",
                        rule=rule,
                        expectation_kind=expectation_kind,
                        nodes=(node,),
                        details={
                            "bounds": _rect_to_string(bounds),
                            "visible_rect": _rect_to_string(visible_rect),
                        },
                        critique="The element is clipped, so only part of it is visible in the current viewport.",
                        observed_facts={
                            "bounds": _rect_to_json(bounds),
                            "visible_rect": _rect_to_json(visible_rect),
                        },
                        expected_facts={"fully_visible": True},
                        debug_scope=("layout", "clipping"),
                    )
                )
        return failures

    def _check_no_overflow_x(
        self,
        rule: Rule,
        nodes: Iterable[LayoutNode],
        *,
        expectation_kind: str,
    ) -> list[PropertyFailure]:
        failures: list[PropertyFailure] = []
        for node in nodes:
            bounds = node.bounds
            if bounds is None:
                failures.append(
                    self._failure(
                        code="missing-bounds",
                        message="node has no layout box to evaluate overflow",
                        rule=rule,
                        expectation_kind=expectation_kind,
                        nodes=(node,),
                    )
                )
                continue
            min_x, max_x = self.allowed_horizontal_interval(node)
            if bounds.x < min_x or bounds.right > max_x:
                failures.append(
                    self._failure(
                        code="horizontal-overflow",
                        message="node exceeds the viewport or clipping ancestor horizontally",
                        rule=rule,
                        expectation_kind=expectation_kind,
                        nodes=(node,),
                        details={
                            "bounds": _rect_to_string(bounds),
                            "allowed_left": _float_to_string(min_x),
                            "allowed_right": _float_to_string(max_x),
                        },
                        critique="The element extends past the allowed horizontal clipping range.",
                        observed_facts={"bounds": _rect_to_json(bounds)},
                        expected_facts={"allowed_left": min_x, "allowed_right": max_x},
                        debug_scope=("overflow", "layout"),
                    )
                )
        return failures

    def _check_no_overlap(
        self,
        rule: Rule,
        nodes: list[LayoutNode],
        *,
        against: list[LayoutNode] | None,
        expectation_kind: str,
    ) -> list[PropertyFailure]:
        failures: list[PropertyFailure] = []
        if against is None:
            pairs = combinations(nodes, 2)
        else:
            pairs = (
                (left, right)
                for left, right in product(nodes, against)
                if left.id != right.id
            )
        seen: set[tuple[str, str]] = set()
        for left, right in pairs:
            pair_key = tuple(sorted((left.id, right.id)))
            if pair_key in seen:
                continue
            seen.add(pair_key)
            left_rect = self.visible_rect(left)
            right_rect = self.visible_rect(right)
            if left_rect is None or right_rect is None:
                continue
            overlap = left_rect.intersection(right_rect)
            if overlap is None:
                continue
            failures.append(
                self._failure(
                    code="visible-overlap",
                    message="nodes overlap in their visible painted regions",
                    rule=rule,
                    expectation_kind=expectation_kind,
                    nodes=(left, right),
                    details={
                        "left_rect": _rect_to_string(left_rect),
                        "right_rect": _rect_to_string(right_rect),
                        "overlap_rect": _rect_to_string(overlap),
                    },
                    critique="The matched elements occupy overlapping visible regions.",
                    observed_facts={
                        "left_rect": _rect_to_json(left_rect),
                        "right_rect": _rect_to_json(right_rect),
                        "overlap_rect": _rect_to_json(overlap),
                    },
                    expected_facts={"overlap": False},
                    debug_scope=("layout",),
                )
            )
        return failures

    def _check_min_size(
        self,
        rule: Rule,
        nodes: Iterable[LayoutNode],
        *,
        expectation_kind: str,
        min_width: float,
        min_height: float,
    ) -> list[PropertyFailure]:
        failures: list[PropertyFailure] = []
        for node in nodes:
            rect = self.visible_rect(node) or node.bounds
            if rect is None:
                failures.append(
                    self._failure(
                        code="missing-bounds",
                        message="node has no visible or layout bounds to evaluate size",
                        rule=rule,
                        expectation_kind=expectation_kind,
                        nodes=(node,),
                    )
                )
                continue
            if rect.width < min_width or rect.height < min_height:
                failures.append(
                    self._failure(
                        code="min-size",
                        message="node is smaller than the required minimum size",
                        rule=rule,
                        expectation_kind=expectation_kind,
                        nodes=(node,),
                        details={
                            "bounds": _rect_to_string(rect),
                            "min_width": _float_to_string(min_width),
                            "min_height": _float_to_string(min_height),
                        },
                        critique="The element is smaller than the configured minimum hit target.",
                        observed_facts={"bounds": _rect_to_json(rect)},
                        expected_facts={"min_width": min_width, "min_height": min_height},
                        debug_scope=("layout",),
                    )
                )
        return failures

    def _check_count(
        self,
        rule: Rule,
        nodes: list[LayoutNode],
        *,
        expectation: Expectation,
        expectation_kind: str,
    ) -> list[PropertyFailure]:
        observed_count = len(nodes)
        expected: dict[str, Any] = {}
        ok = True
        if expectation.equals is not None:
            expected["equals"] = expectation.equals
            ok = observed_count == expectation.equals
        if expectation.at_least is not None:
            expected["at_least"] = expectation.at_least
            ok = ok and observed_count >= expectation.at_least
        if expectation.at_most is not None:
            expected["at_most"] = expectation.at_most
            ok = ok and observed_count <= expectation.at_most
        if ok:
            return []
        return [
            self._failure(
                code="count-mismatch",
                message="matched node count does not satisfy the expected range",
                rule=rule,
                expectation_kind=expectation_kind,
                nodes=tuple(nodes[: min(3, len(nodes))]),
                critique="The number of matched elements does not satisfy the expected count constraint.",
                observed_facts={"count": observed_count},
                expected_facts=expected,
                debug_scope=("filtering-state",),
            )
        ]

    def _check_attr_equals(
        self,
        rule: Rule,
        nodes: Iterable[LayoutNode],
        *,
        expectation: Expectation,
        expectation_kind: str,
    ) -> list[PropertyFailure]:
        assert expectation.name is not None
        assert expectation.value is not None
        failures: list[PropertyFailure] = []
        for node in nodes:
            observed_value = node.attributes.get(expectation.name)
            if observed_value == expectation.value:
                continue
            failures.append(
                self._failure(
                    code="attr-mismatch",
                    message="node attribute does not match the expected value",
                    rule=rule,
                    expectation_kind=expectation_kind,
                    nodes=(node,),
                    critique="The matched element attribute does not match the expected scenario state.",
                    observed_facts={"attribute": expectation.name, "value": observed_value},
                    expected_facts={"attribute": expectation.name, "value": expectation.value},
                    debug_scope=self._attribute_debug_scope(expectation.name),
                )
            )
        return failures

    def _check_text_contains(
        self,
        rule: Rule,
        nodes: Iterable[LayoutNode],
        *,
        expectation: Expectation,
        expectation_kind: str,
    ) -> list[PropertyFailure]:
        assert expectation.value is not None
        failures: list[PropertyFailure] = []
        target = _normalize_text(expectation.value)
        for node in nodes:
            observed_text = _normalize_text(_node_text(node))
            if target in observed_text:
                continue
            failures.append(
                self._failure(
                    code="text-mismatch",
                    message="node text does not contain the expected value",
                    rule=rule,
                    expectation_kind=expectation_kind,
                    nodes=(node,),
                    critique="The matched element text does not contain the expected state marker.",
                    observed_facts={"text": _node_text(node)},
                    expected_facts={"contains": expectation.value},
                    debug_scope=("filtering-state",),
                )
            )
        return failures

    def _check_value_equals(
        self,
        rule: Rule,
        nodes: Iterable[LayoutNode],
        *,
        expectation: Expectation,
        expectation_kind: str,
    ) -> list[PropertyFailure]:
        assert expectation.value is not None
        failures: list[PropertyFailure] = []
        for node in nodes:
            observed_value = self._node_value(node)
            if observed_value == expectation.value:
                continue
            failures.append(
                self._failure(
                    code="value-mismatch",
                    message="node value does not match the expected value",
                    rule=rule,
                    expectation_kind=expectation_kind,
                    nodes=(node,),
                    critique="The matched control value does not match the expected state.",
                    observed_facts={"value": observed_value},
                    expected_facts={"value": expectation.value},
                    debug_scope=("filtering-state",),
                )
            )
        return failures

    def _check_text_wraps(
        self,
        rule: Rule,
        nodes: Iterable[LayoutNode],
        *,
        expectation_kind: str,
    ) -> list[PropertyFailure]:
        failures: list[PropertyFailure] = []
        for node in nodes:
            text_boxes = self._text_boxes_for_wrap(node)
            if not text_boxes:
                text = self._text_content(node)
                if text:
                    failures.append(
                        self._failure(
                            code="text-boxes-missing",
                            message="node exposes text content but no layout text boxes were captured",
                            rule=rule,
                            expectation_kind=expectation_kind,
                            nodes=(node,),
                            critique="The text node has content, but the snapshot does not expose text box geometry for wrap validation.",
                            observed_facts={"text": text},
                            expected_facts={"text_boxes": "present"},
                            debug_scope=("text-wrap", "layout"),
                        )
                    )
                continue

            min_x, max_x = self.allowed_horizontal_interval(node)
            line_count = self._line_count(text_boxes)

            for text_box in text_boxes:
                if text_box.x < min_x - 0.5 or text_box.right > max_x + 0.5:
                    failures.append(
                        self._failure(
                            code="text-horizontal-overflow",
                            message="text extends past the available horizontal interval",
                            rule=rule,
                            expectation_kind=expectation_kind,
                            nodes=(node,),
                            details={
                                "text_box": _rect_to_string(text_box),
                                "allowed_left": _float_to_string(min_x),
                                "allowed_right": _float_to_string(max_x),
                                "line_count": str(line_count),
                            },
                            critique="Rendered text extends outside the available horizontal space instead of wrapping inside it.",
                            observed_facts={
                                "text_box": _rect_to_json(text_box),
                                "line_count": line_count,
                                "white_space": node.styles.get("white-space"),
                            },
                            expected_facts={"fits_horizontal_interval": True},
                            debug_scope=("text-wrap", "overflow"),
                        )
                    )
                    break
                visible_text_box = self._visible_text_box(node, text_box)
                if visible_text_box is None or not visible_text_box.contains(text_box):
                    failures.append(
                        self._failure(
                            code="text-clipped",
                            message="text is clipped inside the current visible region",
                            rule=rule,
                            expectation_kind=expectation_kind,
                            nodes=(node,),
                            details={
                                "text_box": _rect_to_string(text_box),
                                "visible_rect": _rect_to_string(visible_text_box) if visible_text_box is not None else None,
                                "line_count": str(line_count),
                            },
                            critique="Rendered text is clipped by the current visible region after layout and clipping are applied.",
                            observed_facts={
                                "text_box": _rect_to_json(text_box),
                                "visible_rect": _rect_to_json(visible_text_box),
                                "line_count": line_count,
                            },
                            expected_facts={"text_fully_visible": True},
                            debug_scope=("text-wrap", "clipping"),
                        )
                    )
                    break
        return failures

    def _check_chart_readable(
        self,
        rule: Rule,
        nodes: Iterable[LayoutNode],
        *,
        expectation_kind: str,
        min_width: float | None,
        min_height: float | None,
    ) -> list[PropertyFailure]:
        failures: list[PropertyFailure] = []
        for node in nodes:
            chart_rect = self.visible_rect(node) or node.bounds
            if chart_rect is None:
                failures.append(
                    self._failure(
                        code="chart-not-visible",
                        message="chart root is not visibly painted",
                        rule=rule,
                        expectation_kind=expectation_kind,
                        nodes=(node,),
                        critique="The chart root is not visibly painted in the current viewport.",
                        observed_facts={"visible_rect": None},
                        expected_facts={"visible": True},
                        debug_scope=("chart", "layout"),
                    )
                )
                continue

            if (min_width is not None and chart_rect.width < min_width) or (
                min_height is not None and chart_rect.height < min_height
            ):
                failures.append(
                    self._failure(
                        code="chart-too-small",
                        message="chart root is smaller than the configured readable size",
                        rule=rule,
                        expectation_kind=expectation_kind,
                        nodes=(node,),
                        details={
                            "bounds": _rect_to_string(chart_rect),
                            "min_width": _float_to_string(min_width),
                            "min_height": _float_to_string(min_height),
                        },
                        critique="The chart root is too small to satisfy the configured readable area.",
                        observed_facts={"bounds": _rect_to_json(chart_rect)},
                        expected_facts={"min_width": min_width, "min_height": min_height},
                        debug_scope=("chart", "layout"),
                    )
                )
                continue

            label_nodes = self._chart_label_nodes(node)
            if not label_nodes and not self._chart_has_textual_name(node):
                failures.append(
                    self._failure(
                        code="chart-no-labels",
                        message="chart has no visible labels or accessible name",
                        rule=rule,
                        expectation_kind=expectation_kind,
                        nodes=(node,),
                        critique="The chart exposes no descendant labels and no accessible name for basic readability.",
                        observed_facts={"label_count": 0},
                        expected_facts={"label_count": "at least 1 or accessible name present"},
                        debug_scope=("chart", "layout"),
                    )
                )
                continue

            label_rects: list[tuple[LayoutNode, Rect]] = []
            clipped_label = False
            for label in label_nodes:
                label_rect = self._visible_content_rect(label)
                label_text = self._text_content(label)
                if label_rect is None or not chart_rect.contains(label_rect):
                    failures.append(
                        self._failure(
                            code="chart-label-clipped",
                            message="chart label is clipped or falls outside the chart root",
                            rule=rule,
                            expectation_kind=expectation_kind,
                            nodes=(node, label),
                            critique="A chart label is clipped or positioned outside the chart root.",
                            observed_facts={
                                "chart_rect": _rect_to_json(chart_rect),
                                "label_rect": _rect_to_json(label_rect),
                                "label_text": label_text,
                            },
                            expected_facts={"label_inside_chart": True},
                            debug_scope=("chart", "clipping"),
                        )
                    )
                    clipped_label = True
                    break
                label_rects.append((label, label_rect))
            if clipped_label:
                continue

            overlap_found = False
            for index, (left, left_rect) in enumerate(label_rects):
                for right, right_rect in label_rects[index + 1 :]:
                    overlap = left_rect.intersection(right_rect)
                    if overlap is None or overlap.area <= 4:
                        continue
                    failures.append(
                        self._failure(
                            code="chart-label-overlap",
                            message="chart labels overlap inside the chart root",
                            rule=rule,
                            expectation_kind=expectation_kind,
                            nodes=(node, left, right),
                            details={
                                "left_rect": _rect_to_string(left_rect),
                                "right_rect": _rect_to_string(right_rect),
                                "overlap_rect": _rect_to_string(overlap),
                            },
                            critique="Chart labels overlap, which reduces readability of the plotted values or axes.",
                            observed_facts={
                                "left_rect": _rect_to_json(left_rect),
                                "right_rect": _rect_to_json(right_rect),
                                "overlap_rect": _rect_to_json(overlap),
                            },
                            expected_facts={"label_overlap": False},
                            debug_scope=("chart", "layout"),
                        )
                    )
                    overlap_found = True
                    break
                if overlap_found:
                    break
        return failures

    def _check_not_occluded(
        self,
        rule: Rule,
        nodes: Iterable[LayoutNode],
        *,
        against: list[LayoutNode] | None,
        expectation_kind: str,
    ) -> list[PropertyFailure]:
        failures: list[PropertyFailure] = []
        for node in nodes:
            target_rect = self.visible_rect(node)
            if target_rect is None:
                failures.append(
                    self._failure(
                        code="not-visible",
                        message="node has no visible painted region to evaluate occlusion",
                        rule=rule,
                        expectation_kind=expectation_kind,
                        nodes=(node,),
                        critique="The element is not visibly painted, so occlusion cannot be evaluated.",
                        observed_facts={"visible_rect": None},
                        expected_facts={"visible_rect": "present"},
                        debug_scope=("layout", "clipping"),
                    )
                )
                continue
            occluders = self.occluding_nodes(node, against=against)
            if not occluders:
                continue
            occluder, overlap = occluders[0]
            failures.append(
                self._failure(
                    code="occluded" if expectation_kind == "not-occluded" else "paint-order",
                    message=(
                        "node is covered by a higher-paint element"
                        if expectation_kind == "not-occluded"
                        else "node does not paint above an overlapping competing element"
                    ),
                    rule=rule,
                    expectation_kind=expectation_kind,
                    nodes=(node, occluder),
                    details={
                        "target_rect": _rect_to_string(target_rect),
                        "occluder_rect": _rect_to_string(self.visible_rect(occluder) or overlap),
                        "overlap_rect": _rect_to_string(overlap),
                        "target_paint_order": str(self._paint_order(node)),
                        "occluder_paint_order": str(self._paint_order(occluder)),
                        "occluder_count": str(len(occluders)),
                    },
                    critique=(
                        "A higher-paint element covers the target."
                        if expectation_kind == "not-occluded"
                        else "A competing element paints above the target in the overlapping region."
                    ),
                    observed_facts={
                        "target_rect": _rect_to_json(target_rect),
                        "occluder_rect": _rect_to_json(self.visible_rect(occluder) or overlap),
                        "overlap_rect": _rect_to_json(overlap),
                        "target_paint_order": self._paint_order(node),
                        "occluder_paint_order": self._paint_order(occluder),
                    },
                    expected_facts={"occluded": False if expectation_kind == "not-occluded" else "target-paints-on-top"},
                    debug_scope=("layout", "clipping"),
                )
            )
        return failures

    def _check_tab_order(
        self,
        rule: Rule,
        nodes: list[LayoutNode],
        *,
        expectation_kind: str,
    ) -> list[PropertyFailure]:
        failures: list[PropertyFailure] = []
        non_focusable = [node for node in nodes if not self._is_tab_focusable(node)]
        for node in non_focusable:
            failures.append(
                self._failure(
                    code="not-focusable",
                    message="node is not keyboard-focusable and cannot participate in tab order",
                    rule=rule,
                    expectation_kind=expectation_kind,
                    nodes=(node,),
                    critique="The element cannot be reached by keyboard tab traversal.",
                    observed_facts={"focusable": False},
                    expected_facts={"focusable": True},
                    debug_scope=("focus",),
                )
            )
        if failures:
            return failures

        expected = [node.id for node in nodes]
        matched_ids = set(expected)
        actual = [node.id for node in self.tab_sequence() if node.id in matched_ids]
        if actual != expected:
            failures.append(
                self._failure(
                    code="tab-order",
                    message="matched nodes do not appear in the expected keyboard tab order",
                    rule=rule,
                    expectation_kind=expectation_kind,
                    nodes=tuple(self._node_by_id[node_id] for node_id in expected),
                    details={
                        "expected": ",".join(expected),
                        "actual": ",".join(actual),
                    },
                    critique="The matched nodes do not follow the expected tab order inside the captured snapshot.",
                    observed_facts={"actual": actual},
                    expected_facts={"expected": expected},
                    debug_scope=("focus",),
                )
            )
        return failures

    def _check_app_state_equals(
        self,
        rule: Rule,
        nodes: Iterable[LayoutNode],
        *,
        expectation: Expectation,
        expectation_kind: str,
    ) -> list[PropertyFailure]:
        assert expectation.path is not None
        instrumentation = self.snapshot.instrumentation
        if instrumentation is None or not instrumentation.state_available:
            return [
                self._failure(
                    code="app-state-unavailable",
                    message="window.__cassius.getState() was not available during capture",
                    rule=rule,
                    expectation_kind=expectation_kind,
                    nodes=tuple(nodes),
                    critique="The rule depends on bridge state, but the page did not expose `window.__cassius.getState()` during capture.",
                    observed_facts={
                        "state_available": False,
                        "instrumentation_errors": list(instrumentation.errors) if instrumentation is not None else [],
                    },
                    expected_facts={"state_available": True, "path": expectation.path},
                    debug_scope=("selection-state",),
                )
            ]
        found, actual = _lookup_state_path(instrumentation.state, expectation.path)
        if not found:
            return [
                self._failure(
                    code="app-state-path-missing",
                    message="window.__cassius state does not include the requested path",
                    rule=rule,
                    expectation_kind=expectation_kind,
                    nodes=tuple(nodes),
                    critique="The bridge state is present, but the requested path is missing from the serialized state payload.",
                    observed_facts={"path": expectation.path, "state_available": True},
                    expected_facts={"path": expectation.path, "value": expectation.value},
                    debug_scope=("selection-state",),
                )
            ]
        if actual != expectation.value:
            return [
                self._failure(
                    code="app-state-mismatch",
                    message="window.__cassius state does not match the expected value",
                    rule=rule,
                    expectation_kind=expectation_kind,
                    nodes=tuple(nodes),
                    critique="The bridge state disagrees with the expected application state after the scenario completed.",
                    observed_facts={"path": expectation.path, "value": actual},
                    expected_facts={"path": expectation.path, "value": expectation.value},
                    debug_scope=("selection-state",),
                )
            ]
        return []

    def stable_selectors(self, node: LayoutNode) -> tuple[str, ...]:
        selectors: list[str] = []
        cassius_selector = self._cassius_selector(node)
        if cassius_selector:
            selectors.append(cassius_selector)
        node_id = node.attributes.get("id")
        if node_id:
            selectors.append(f"#{_css_escape(node_id)}")
        test_id = node.attributes.get("data-testid")
        if test_id:
            selectors.append(f'[data-testid="{_css_attr_escape(test_id)}"]')
        if node.ax is not None and node.ax.role and node.ax.name:
            role_query = RoleQuery(role=node.ax.role, name=node.ax.name)
            if len(self.select(role_query)) == 1:
                selectors.append(f'role={node.ax.role}[name="{_string_escape(node.ax.name)}"]')
        css_path = self.css_path(node)
        if css_path and css_path not in selectors:
            selectors.append(css_path)
        return tuple(selectors)

    def primary_selector(self, node: LayoutNode) -> str | None:
        cassius_selector = self._cassius_selector(node)
        if cassius_selector:
            return cassius_selector
        node_id = node.attributes.get("id")
        if node_id:
            return f"#{_css_escape(node_id)}"
        test_id = node.attributes.get("data-testid")
        if test_id:
            return f'[data-testid="{_css_attr_escape(test_id)}"]'
        return self.css_path(node)

    def css_path(self, node: LayoutNode) -> str | None:
        segments: list[str] = []
        current: LayoutNode | None = node
        while current is not None:
            cassius_selector = self._cassius_selector(current)
            if cassius_selector:
                segments.insert(0, cassius_selector)
                break
            node_id = current.attributes.get("id")
            if node_id:
                segments.insert(0, f"#{_css_escape(node_id)}")
                break
            test_id = current.attributes.get("data-testid")
            if test_id:
                segments.insert(0, f'[data-testid="{_css_attr_escape(test_id)}"]')
                break

            raw_parent = self._parents.get(current.id)
            parent = self._parent_for_css_path(current)
            segment = current.node_name.lower()
            if raw_parent is not None:
                siblings = [child for child in raw_parent.children if child.shadow_root_type is None]
                same_tag = [sibling for sibling in siblings if sibling.node_name.lower() == segment]
                if len(same_tag) > 1:
                    segment = f"{segment}:nth-of-type({same_tag.index(current) + 1})"
            segments.insert(0, segment)
            current = parent
        if not segments:
            return None
        return " > ".join(segments)

    def _cassius_selector(self, node: LayoutNode) -> str | None:
        for attr_name in ("data-cassius-component", "data-cassius-slot", "data-cassius-surface"):
            value = node.attributes.get(attr_name)
            if value:
                return f'[{attr_name}="{_css_attr_escape(value)}"]'
        return None

    def _failure(
        self,
        *,
        code: str,
        message: str,
        rule: Rule,
        expectation_kind: str | None = None,
        nodes: tuple[LayoutNode, ...] = (),
        details: dict[str, Any] | None = None,
        critique: str | None = None,
        observed_facts: dict[str, Any] | None = None,
        expected_facts: dict[str, Any] | None = None,
        debug_scope: tuple[str, ...] | None = None,
        component_root: LayoutNode | None = None,
    ) -> PropertyFailure:
        payload_details = dict(details or {})
        if component_root is not None:
            payload_details.setdefault("component_node_id", component_root.id)
            payload_details.setdefault("component_selector", self.primary_selector(component_root))
        return PropertyFailure(
            code=code,
            message=message,
            rule_id=rule.rule_id,
            scenario_id=rule.scenario,
            expectation_kind=expectation_kind,
            query=query_to_dict(rule.query),
            node_ids=tuple(node.id for node in nodes),
            critique=critique,
            debug_scope=debug_scope or self._debug_scope_for_failure(expectation_kind, code, nodes),
            observed_facts=observed_facts or {},
            expected_facts=expected_facts or {},
            witness_nodes=tuple(self.witness_node(node) for node in nodes),
            viewport_width=self.snapshot.metadata.viewport_width,
            details=payload_details,
        )

    def witness_node(self, node: LayoutNode) -> WitnessNode:
        return WitnessNode(
            node_id=node.id,
            selector=self.primary_selector(node),
            selectors=self.stable_selectors(node),
            role=node.ax.role if node.ax is not None else None,
            name=node.ax.name if node.ax is not None else None,
            text=_node_text(node) or None,
            bounds=node.bounds,
            visible_rect=self.visible_rect(node),
            style_excerpt=self.debug_style_excerpt(node),
            dom_excerpt=self.dom_excerpt(node),
            clipping_ancestor=self.clipping_ancestor_summary(node),
        )

    def debug_style_excerpt(self, node: LayoutNode) -> dict[str, str]:
        return {
            key: node.styles[key]
            for key in _DEBUG_STYLE_KEYS
            if key in node.styles and node.styles[key]
        }

    def dom_excerpt(self, node: LayoutNode) -> dict[str, Any]:
        ancestors = [self._node_outline(ancestor) for ancestor in self.ancestors(node, pierce_shadow=False)[:4]]
        return {
            "node": self._node_outline(node),
            "ancestors": ancestors,
        }

    def clipping_ancestor_summary(self, node: LayoutNode) -> dict[str, Any] | None:
        for ancestor in self.ancestors(node, pierce_shadow=False):
            if not self._clips_x(ancestor) and not self._clips_y(ancestor):
                continue
            return {
                "node_id": ancestor.id,
                "selector": self.primary_selector(ancestor),
                "bounds": _rect_to_json(ancestor.bounds),
                "overflow_x": self._style(ancestor, "overflow-x"),
                "overflow_y": self._style(ancestor, "overflow-y"),
                "style_excerpt": self.debug_style_excerpt(ancestor),
                "dom_excerpt": self._node_outline(ancestor),
            }
        return None

    def visible_rect(self, node: LayoutNode) -> Rect | None:
        bounds = node.bounds
        if bounds is None or bounds.is_empty or not self._is_rendered(node):
            return None

        rect = bounds.intersection(self.snapshot.viewport_rect)
        if rect is None:
            return None

        for ancestor in self.ancestors(node, pierce_shadow=False):
            rect = self._apply_ancestor_clipping(rect, ancestor)
            if rect is None:
                return None
        return rect

    def allowed_horizontal_interval(self, node: LayoutNode) -> tuple[float, float]:
        left = self.snapshot.viewport_rect.x
        right = self.snapshot.viewport_rect.right
        for ancestor in self.ancestors(node, pierce_shadow=False):
            layout = ancestor.layout
            if layout is None:
                continue
            clip_rect = self._clip_rect(ancestor)
            if self._clips_x(ancestor):
                left = max(left, clip_rect.x)
                right = min(right, clip_rect.right)
        return (left, right)

    def occluding_nodes(
        self,
        node: LayoutNode,
        *,
        against: list[LayoutNode] | None = None,
    ) -> list[tuple[LayoutNode, Rect]]:
        target_rect = self.visible_rect(node)
        if target_rect is None:
            return []
        candidates = against if against is not None else self.nodes_with_bounds()
        occluders: list[tuple[LayoutNode, Rect]] = []
        for other in candidates:
            if other.id == node.id:
                continue
            if other.ref.document_index != node.ref.document_index:
                continue
            if self._nodes_are_related(node, other):
                continue
            other_rect = self.visible_rect(other)
            if other_rect is None:
                continue
            overlap = target_rect.intersection(other_rect)
            if overlap is None:
                continue
            if self._paint_order(other) <= self._paint_order(node):
                continue
            occluders.append((other, overlap))
        return sorted(
            occluders,
            key=lambda item: (item[1].area, self._paint_order(item[0])),
            reverse=True,
        )

    def tab_sequence(self) -> list[LayoutNode]:
        ranked: list[tuple[tuple[int, int, int], LayoutNode]] = []
        for doc_order, node in enumerate(self.snapshot.all_nodes):
            if not self._is_tab_focusable(node):
                continue
            tabindex = self._tabindex(node)
            if tabindex is not None and tabindex > 0:
                key = (0, tabindex, doc_order)
            else:
                key = (1, 0, doc_order)
            ranked.append((key, node))
        ranked.sort(key=lambda item: item[0])
        return [node for _, node in ranked]

    def ancestors(self, node: LayoutNode, *, pierce_shadow: bool) -> list[LayoutNode]:
        ancestors: list[LayoutNode] = []
        current = self._parents.get(node.id)
        while current is not None:
            ancestors.append(current)
            if current.shadow_root_type is not None and not pierce_shadow:
                break
            current = self._parents.get(current.id)
        return ancestors

    def _apply_ancestor_clipping(self, rect: Rect, ancestor: LayoutNode) -> Rect | None:
        layout = ancestor.layout
        if layout is None:
            return rect
        clip_rect = self._clip_rect(ancestor)
        left = rect.x
        right = rect.right
        top = rect.y
        bottom = rect.bottom
        if self._clips_x(ancestor):
            left = max(left, clip_rect.x)
            right = min(right, clip_rect.right)
        if self._clips_y(ancestor):
            top = max(top, clip_rect.y)
            bottom = min(bottom, clip_rect.bottom)
        if right <= left or bottom <= top:
            return None
        return Rect(left, top, right - left, bottom - top)

    def _clip_rect(self, node: LayoutNode) -> Rect:
        assert node.layout is not None
        bounds = node.layout.bounds
        clip_rect = node.layout.client_rect or bounds
        if clip_rect.x < bounds.x - 0.5 or clip_rect.y < bounds.y - 0.5:
            if clip_rect.right <= bounds.width + 2 and clip_rect.bottom <= bounds.height + 2:
                return Rect(bounds.x + clip_rect.x, bounds.y + clip_rect.y, clip_rect.width, clip_rect.height)
        return clip_rect

    def _visible_text_box(self, node: LayoutNode, text_box: Rect) -> Rect | None:
        rect = text_box.intersection(self.snapshot.viewport_rect)
        if rect is None:
            return None
        clip_nodes = []
        if self._clips_x(node) or self._clips_y(node):
            clip_nodes.append(node)
        clip_nodes.extend(self.ancestors(node, pierce_shadow=False))
        for clip_node in clip_nodes:
            rect = self._apply_ancestor_clipping(rect, clip_node)
            if rect is None:
                return None
        return rect

    def _is_rendered(self, node: LayoutNode) -> bool:
        display = self._style(node, "display")
        if display == "none":
            return False
        visibility = self._style(node, "visibility")
        if visibility in {"collapse", "hidden"}:
            return False
        opacity_raw = self._style(node, "opacity")
        if opacity_raw:
            try:
                if float(opacity_raw) <= 0:
                    return False
            except ValueError:
                pass
        return True

    def _clips_x(self, node: LayoutNode) -> bool:
        return self._style(node, "overflow-x") in _CLIPPING_OVERFLOW

    def _clips_y(self, node: LayoutNode) -> bool:
        return self._style(node, "overflow-y") in _CLIPPING_OVERFLOW

    def _style(self, node: LayoutNode, name: str) -> str:
        return node.styles.get(name, "").strip().lower()

    def _paint_order(self, node: LayoutNode) -> int:
        if node.layout is None or node.layout.paint_order is None:
            return -1
        return int(node.layout.paint_order)

    def _nodes_are_related(self, left: LayoutNode, right: LayoutNode) -> bool:
        return self._is_ancestor(left, right) or self._is_ancestor(right, left)

    def _is_ancestor(self, ancestor: LayoutNode, node: LayoutNode) -> bool:
        current = self._parents.get(node.id)
        while current is not None:
            if current.id == ancestor.id:
                return True
            current = self._parents.get(current.id)
        return False

    def _is_tab_focusable(self, node: LayoutNode) -> bool:
        if self.visible_rect(node) is None:
            return False
        if "disabled" in node.attributes:
            return False
        tabindex = self._tabindex(node)
        if tabindex is not None:
            return tabindex >= 0

        node_name = node.node_name.lower()
        if node_name == "a":
            return "href" in node.attributes
        if node_name in {"button", "select", "textarea", "summary"}:
            return True
        if node_name == "input":
            return node.attributes.get("type", "").lower() != "hidden"
        if node.attributes.get("contenteditable", "").lower() in {"", "true", "plaintext-only"}:
            return True
        return False

    def _tabindex(self, node: LayoutNode) -> int | None:
        raw = node.attributes.get("tabindex")
        if raw is None:
            return None
        try:
            return int(raw)
        except ValueError:
            return None

    def _node_outline(self, node: LayoutNode) -> dict[str, Any]:
        raw_parent = self._parents.get(node.id)
        siblings = raw_parent.children if raw_parent is not None else [node]
        stable_attrs = {
            key: value
            for key, value in node.attributes.items()
            if key == "id"
            or key == "class"
            or key.startswith("data-")
            or key.startswith("aria-")
            or key in {"role", "name", "value", "type"}
        }
        sibling_index = next((index for index, sibling in enumerate(siblings, start=1) if sibling.id == node.id), 1)
        return {
            "tag": node.node_name.lower(),
            "node_id": node.id,
            "selector": self.primary_selector(node),
            "attributes": stable_attrs,
            "role": node.ax.role if node.ax is not None else None,
            "name": node.ax.name if node.ax is not None else None,
            "sibling_index": sibling_index,
            "sibling_count": len(siblings),
            "style_excerpt": self.debug_style_excerpt(node),
            "bounds": _rect_to_json(node.bounds),
        }

    def _node_value(self, node: LayoutNode) -> str | None:
        if node.input_value is not None:
            return node.input_value
        if "value" in node.attributes:
            return node.attributes["value"]
        if node.text_value is not None:
            return node.text_value
        if node.node_value:
            return node.node_value
        return None

    def _node_text_boxes(self, node: LayoutNode) -> list[Rect]:
        if node.layout is None:
            return []
        return [text_box.bounds for text_box in node.layout.text_boxes if not text_box.bounds.is_empty]

    def _text_boxes_for_wrap(self, node: LayoutNode) -> list[Rect]:
        boxes = self._node_text_boxes(node)
        if boxes:
            return boxes
        descendant_boxes: list[Rect] = []
        for item in self._chart_descendants(node):
            descendant_boxes.extend(self._node_text_boxes(item))
        return descendant_boxes

    def _text_content(self, node: LayoutNode) -> str:
        parts: list[str] = []
        own_text = _node_text(node)
        if own_text:
            parts.append(own_text)
        for item in self._chart_descendants(node):
            item_text = _node_text(item)
            if item_text:
                parts.append(item_text)
        return " ".join(parts).strip()

    def _union_rect(self, rects: list[Rect]) -> Rect | None:
        if not rects:
            return None
        left = min(rect.x for rect in rects)
        top = min(rect.y for rect in rects)
        right = max(rect.right for rect in rects)
        bottom = max(rect.bottom for rect in rects)
        return Rect(left, top, right - left, bottom - top)

    def _visible_content_rect(self, node: LayoutNode) -> Rect | None:
        rects: list[Rect] = []
        visible_rect = self.visible_rect(node)
        if visible_rect is not None:
            rects.append(visible_rect)
        for text_box in self._text_boxes_for_wrap(node):
            visible_text_box = self._visible_text_box(node, text_box)
            if visible_text_box is not None:
                rects.append(visible_text_box)
        return self._union_rect(rects)

    def _line_count(self, text_boxes: list[Rect]) -> int:
        if not text_boxes:
            return 0
        rows: list[float] = []
        for text_box in sorted(text_boxes, key=lambda item: (item.y, item.x)):
            if not rows or abs(rows[-1] - text_box.y) > 1.0:
                rows.append(text_box.y)
        return len(rows)

    def _chart_descendants(self, node: LayoutNode) -> list[LayoutNode]:
        return [item for item in node.walk() if item.id != node.id]

    def _chart_label_nodes(self, node: LayoutNode) -> list[LayoutNode]:
        labels: list[LayoutNode] = []
        for item in self._chart_descendants(node):
            name = item.node_name.lower()
            text = self._text_content(item).strip()
            if not text:
                continue
            if name in {"text", "tspan"} or "data-cassius-label" in item.attributes:
                labels.append(item)
        return labels

    def _chart_has_textual_name(self, node: LayoutNode) -> bool:
        if node.ax is not None and node.ax.name:
            return True
        if node.attributes.get("aria-label"):
            return True
        labelled_by = node.attributes.get("aria-labelledby")
        if not labelled_by:
            return False
        ids = {item.strip() for item in labelled_by.split() if item.strip()}
        return any(descendant.attributes.get("id") in ids for descendant in self._chart_descendants(node))

    def _attribute_debug_scope(self, name: str) -> tuple[str, ...]:
        lowered = name.lower()
        scopes: list[str] = []
        if "selected" in lowered or "active" in lowered:
            scopes.append("selection-state")
        if any(token in lowered for token in ("filter", "query", "owner", "blocked", "count")):
            scopes.append("filtering-state")
        return tuple(scopes or ["selection-state"])

    def _debug_scope_for_failure(
        self,
        expectation_kind: str | None,
        code: str,
        nodes: tuple[LayoutNode, ...],
    ) -> tuple[str, ...]:
        if expectation_kind in {"visible", "in-viewport", "fully-in-viewport", "not-occluded", "paint-order"}:
            return ("layout", "clipping")
        if expectation_kind in {"no-overflow-x", "no-overlap", "min-size"}:
            return ("layout", "overflow" if expectation_kind == "no-overflow-x" else "clipping")
        if expectation_kind in {"tab-order", "focus-sequence"} or code in {"focus-sequence", "tab-order"}:
            return ("focus",)
        if expectation_kind == "text-wraps":
            return ("text-wrap", "layout")
        if expectation_kind == "chart-readable":
            return ("chart", "layout")
        if expectation_kind in {"count", "text-contains", "value-equals"}:
            return ("filtering-state",)
        if expectation_kind == "attr-equals":
            return ("selection-state",)
        return ("layout",)

    def _evaluate_query_to_ids(self, query: Query) -> set[str]:
        if isinstance(query, CssQuery):
            parsed = _parse_selector(query.selector)
            return {
                node.id
                for node in self.snapshot.all_nodes
                if self._matches_selector(node, parsed, pierce_shadow=query.pierce_shadow)
            }
        if isinstance(query, RoleQuery):
            return {
                node.id
                for node in self.snapshot.all_nodes
                if _matches_role_query(node, query)
            }
        if isinstance(query, TextQuery):
            return {
                node.id
                for node in self.snapshot.all_nodes
                if _matches_text_query(node, query)
            }
        if isinstance(query, WithinQuery):
            scope_ids = self._evaluate_query_to_ids(query.scope)
            target_ids = self._evaluate_query_to_ids(query.query)
            matched: set[str] = set()
            for node_id in target_ids:
                node = self._node_by_id[node_id]
                if node.id in scope_ids or any(ancestor.id in scope_ids for ancestor in self.ancestors(node, pierce_shadow=False)):
                    matched.add(node_id)
            return matched
        if isinstance(query, AllQuery):
            matched: set[str] | None = None
            for item in query.queries:
                item_ids = self._evaluate_query_to_ids(item)
                matched = item_ids if matched is None else matched & item_ids
            return matched or set()
        if isinstance(query, AnyQuery):
            matched: set[str] = set()
            for item in query.queries:
                matched |= self._evaluate_query_to_ids(item)
            return matched
        if isinstance(query, NotQuery):
            denied = self._evaluate_query_to_ids(query.query)
            return {node.id for node in self.snapshot.all_nodes if node.id not in denied}
        raise ValueError(f"unsupported query type: {type(query)!r}")

    def _node_within_scope(self, node: LayoutNode, scope: LayoutNode) -> bool:
        if node.id == scope.id:
            return True
        return any(ancestor.id == scope.id for ancestor in self.ancestors(node, pierce_shadow=False))

    def _matches_selector(
        self,
        node: LayoutNode,
        parsed: list[tuple[str | None, _CompoundSelector]],
        *,
        pierce_shadow: bool,
    ) -> bool:
        _, selector = parsed[-1]
        if not _matches_compound(node, selector):
            return False

        current = node
        for index in range(len(parsed) - 1, 0, -1):
            combinator, _ = parsed[index]
            selector = parsed[index - 1][1]
            if combinator == ">":
                parent = self._parent(current, pierce_shadow=pierce_shadow)
                if parent is None or not _matches_compound(parent, selector):
                    return False
                current = parent
                continue
            parent = self._parent(current, pierce_shadow=pierce_shadow)
            found: LayoutNode | None = None
            while parent is not None:
                if _matches_compound(parent, selector):
                    found = parent
                    break
                parent = self._parent(parent, pierce_shadow=pierce_shadow)
            if found is None:
                return False
            current = found
        return True

    def _parent(self, node: LayoutNode, *, pierce_shadow: bool) -> LayoutNode | None:
        parent = self._parents.get(node.id)
        if parent is None:
            return None
        if parent.shadow_root_type is not None and not pierce_shadow:
            return None
        return parent

    def _parent_for_css_path(self, node: LayoutNode) -> LayoutNode | None:
        parent = self._parents.get(node.id)
        if parent is None:
            return None
        if parent.shadow_root_type is not None:
            return self._parents.get(parent.id)
        return parent


def overlaps(a: Rect, b: Rect) -> bool:
    return a.intersects(b)


def _parse_selector(selector: str) -> list[tuple[str | None, _CompoundSelector]]:
    tokens: list[tuple[str | None, str]] = []
    buffer: list[str] = []
    pending_combinator: str | None = None
    in_attr = False

    def flush() -> None:
        nonlocal buffer, pending_combinator
        token = "".join(buffer).strip()
        if token:
            tokens.append((pending_combinator, token))
            pending_combinator = None
        buffer = []

    for char in selector.strip():
        if char == "[":
            in_attr = True
            buffer.append(char)
            continue
        if char == "]":
            in_attr = False
            buffer.append(char)
            continue
        if not in_attr and char == ">":
            flush()
            pending_combinator = ">"
            continue
        if not in_attr and char.isspace():
            flush()
            if pending_combinator is None:
                pending_combinator = " "
            continue
        buffer.append(char)
    flush()

    if not tokens:
        raise ValueError("selector must not be empty")

    parsed: list[tuple[str | None, _CompoundSelector]] = []
    for index, (combinator, token) in enumerate(tokens):
        compound = _parse_compound_selector(token)
        parsed.append((None if index == 0 else combinator or " ", compound))
    return parsed


def _parse_compound_selector(token: str) -> _CompoundSelector:
    tag: str | None = None
    node_id: str | None = None
    classes: list[str] = []
    attrs: list[tuple[str, str | None]] = []

    cursor = 0
    if token and token[0] not in "#.[":
        match = _IDENT_RE.match(token, cursor)
        if match is None and token[0] != "*":
            raise ValueError(f"unsupported selector token `{token}`")
        if match is not None:
            tag = match.group(0).lower()
            cursor = match.end()
        else:
            cursor = 1

    while cursor < len(token):
        marker = token[cursor]
        cursor += 1
        if marker == "#":
            match = _IDENT_RE.match(token, cursor)
            if match is None:
                raise ValueError(f"invalid id selector in `{token}`")
            node_id = match.group(0)
            cursor = match.end()
            continue
        if marker == ".":
            match = _IDENT_RE.match(token, cursor)
            if match is None:
                raise ValueError(f"invalid class selector in `{token}`")
            classes.append(match.group(0))
            cursor = match.end()
            continue
        if marker == "[":
            end = token.find("]", cursor)
            if end < 0:
                raise ValueError(f"unterminated attribute selector in `{token}`")
            raw_attr = token[cursor - 1 : end + 1]
            attr_match = _ATTR_RE.match(raw_attr)
            if attr_match is None:
                raise ValueError(f"unsupported attribute selector `{raw_attr}`")
            attrs.append(
                (
                    attr_match.group(1),
                    attr_match.group(2) or attr_match.group(3) or attr_match.group(4),
                )
            )
            cursor = end + 1
            continue
        raise ValueError(f"unsupported selector marker `{marker}` in `{token}`")

    return _CompoundSelector(
        tag=tag,
        node_id=node_id,
        classes=tuple(classes),
        attrs=tuple(attrs),
    )


def _matches_compound(node: LayoutNode, selector: _CompoundSelector) -> bool:
    if selector.tag is not None and node.node_name.lower() != selector.tag:
        return False
    if selector.node_id is not None and node.attributes.get("id") != selector.node_id:
        return False
    if selector.classes:
        class_names = set(node.attributes.get("class", "").split())
        if any(name not in class_names for name in selector.classes):
            return False
    for name, expected in selector.attrs:
        actual = node.attributes.get(name)
        if actual is None:
            return False
        if expected is not None and actual != expected:
            return False
    return True


def _matches_role_query(node: LayoutNode, query: RoleQuery) -> bool:
    if node.ax is None or node.ax.role is None:
        return False
    if _normalize_text(node.ax.role) != _normalize_text(query.role):
        return False
    if query.name is None:
        return True
    name = _normalize_text(node.ax.name)
    target = _normalize_text(query.name)
    if query.name_match == "contains":
        return target in name
    return name == target


def _matches_text_query(node: LayoutNode, query: TextQuery) -> bool:
    text = _normalize_text(_node_text(node))
    target = _normalize_text(query.text)
    if query.match == "contains":
        return target in text
    return text == target


def _node_text(node: LayoutNode) -> str:
    parts = [
        node.layout.layout_text if node.layout is not None else None,
        node.text_value,
        node.input_value,
        node.node_value,
        node.attributes.get("aria-label"),
        node.ax.name if node.ax is not None else None,
    ]
    return " ".join(part for part in parts if part)


def _lookup_state_path(payload: Any, path: str) -> tuple[bool, Any]:
    current = payload
    for segment in path.split("."):
        if isinstance(current, dict):
            if segment not in current:
                return False, None
            current = current[segment]
            continue
        if isinstance(current, list) and segment.isdigit():
            index = int(segment)
            if index < 0 or index >= len(current):
                return False, None
            current = current[index]
            continue
        return False, None
    return True, current


def _normalize_text(value: str | None) -> str:
    if value is None:
        return ""
    return " ".join(value.split()).casefold()


def _rect_to_string(rect: Rect) -> str:
    return (
        f"x={_float_to_string(rect.x)},y={_float_to_string(rect.y)},"
        f"w={_float_to_string(rect.width)},h={_float_to_string(rect.height)}"
    )


def _rect_to_json(rect: Rect | None) -> dict[str, float] | None:
    if rect is None:
        return None
    return {
        "x": rect.x,
        "y": rect.y,
        "width": rect.width,
        "height": rect.height,
    }


def _float_to_string(value: float) -> str:
    return f"{value:.2f}"


def _css_escape(value: str) -> str:
    return re.sub(r"([^a-zA-Z0-9_-])", lambda match: f"\\{match.group(1)}", value)


def _css_attr_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _string_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')
