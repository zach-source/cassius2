from __future__ import annotations

from dataclasses import dataclass, field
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


@dataclass(slots=True, frozen=True)
class RuleResult:
    rule_id: str
    ok: bool
    scenario_id: str = "initial"
    evaluation_mode: str = "snapshot"
    query: dict[str, Any] | None = None
    matched_node_ids: tuple[str, ...] = ()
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
        matched = self.select(rule.query)
        failures: list[PropertyFailure] = []

        if not matched and not rule.optional:
            failures.append(
                self._failure(
                    code="query-empty",
                    message="rule query did not match any nodes",
                    rule=rule,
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
            failures.extend(self._evaluate_expectation(rule, matched, expectation))

        return RuleResult(
            rule_id=rule.rule_id,
            ok=not failures,
            scenario_id=rule.scenario,
            evaluation_mode=rule.evaluation_mode,
            query=query_to_dict(rule.query),
            matched_node_ids=tuple(node.id for node in matched),
            failures=tuple(failures),
        )

    def _evaluate_expectation(
        self,
        rule: Rule,
        matched: list[LayoutNode],
        expectation: Expectation,
    ) -> list[PropertyFailure]:
        if expectation.kind in {"visible", "in-viewport", "fully-in-viewport"}:
            return self._check_visible(
                rule,
                matched,
                expectation_kind=expectation.kind,
                full=expectation.full or expectation.kind == "fully-in-viewport",
            )
        if expectation.kind == "no-overflow-x":
            return self._check_no_overflow_x(rule, matched, expectation_kind=expectation.kind)
        if expectation.kind == "no-overlap":
            against = self.select(expectation.against) if expectation.against is not None else None
            return self._check_no_overlap(rule, matched, against=against, expectation_kind=expectation.kind)
        if expectation.kind == "min-size":
            assert expectation.width is not None
            assert expectation.height is not None
            return self._check_min_size(
                rule,
                matched,
                expectation_kind=expectation.kind,
                min_width=expectation.width,
                min_height=expectation.height,
            )
        if expectation.kind in {"not-occluded", "paint-order"}:
            against = self.select(expectation.against) if expectation.against is not None else None
            return self._check_not_occluded(
                rule,
                matched,
                against=against,
                expectation_kind=expectation.kind,
            )
        if expectation.kind == "tab-order":
            return self._check_tab_order(rule, matched, expectation_kind=expectation.kind)
        raise ValueError(f"unsupported expectation kind `{expectation.kind}`")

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
                    )
                )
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
                )
            )
        return failures

    def stable_selectors(self, node: LayoutNode) -> tuple[str, ...]:
        selectors: list[str] = []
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
    ) -> PropertyFailure:
        return PropertyFailure(
            code=code,
            message=message,
            rule_id=rule.rule_id,
            scenario_id=rule.scenario,
            expectation_kind=expectation_kind,
            query=query_to_dict(rule.query),
            node_ids=tuple(node.id for node in nodes),
            critique=critique,
            witness_nodes=tuple(self.witness_node(node) for node in nodes),
            viewport_width=self.snapshot.metadata.viewport_width,
            details=details or {},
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
        )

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
            clip_rect = layout.client_rect or layout.bounds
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
        clip_rect = layout.client_rect or layout.bounds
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
                if any(ancestor.id in scope_ids for ancestor in self.ancestors(node, pierce_shadow=False)):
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


def _normalize_text(value: str | None) -> str:
    if value is None:
        return ""
    return " ".join(value.split()).casefold()


def _rect_to_string(rect: Rect) -> str:
    return (
        f"x={_float_to_string(rect.x)},y={_float_to_string(rect.y)},"
        f"w={_float_to_string(rect.width)},h={_float_to_string(rect.height)}"
    )


def _float_to_string(value: float) -> str:
    return f"{value:.2f}"


def _css_escape(value: str) -> str:
    return re.sub(r"([^a-zA-Z0-9_-])", lambda match: f"\\{match.group(1)}", value)


def _css_attr_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _string_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')
