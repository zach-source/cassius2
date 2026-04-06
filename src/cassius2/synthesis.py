from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any

from .design import DesignConfig
from .ir.model import LayoutNode, PageSnapshot
from .props import (
    ComponentContract,
    CssQuery,
    Expectation,
    PropertyChecker,
    Rule,
    Ruleset,
    Scenario,
    ScenarioStep,
)


@dataclass(slots=True, frozen=True)
class SynthesisResult:
    ruleset: Ruleset
    contracts: tuple[ComponentContract, ...]
    report: dict[str, Any]


def synthesize_from_snapshot(
    snapshot: PageSnapshot,
    *,
    source: str,
    design_config: DesignConfig | None = None,
) -> SynthesisResult:
    checker = PropertyChecker(snapshot)
    rules: list[Rule] = []
    scenarios = [Scenario(scenario_id="initial", steps=())]
    contracts: list[ComponentContract] = []
    scenario_candidates: list[dict[str, Any]] = []

    working_surface = _select_working_surface(snapshot, checker)
    if working_surface is not None:
        selector = checker.primary_selector(working_surface)
        if selector is not None:
            rules.append(
                Rule(
                    rule_id="working-surface-visible",
                    description="The likely working surface should intersect the first viewport.",
                    query=CssQuery(selector),
                    expectations=(Expectation(kind="in-viewport"),),
                )
            )

    primary_cta = _select_primary_cta(snapshot, checker)
    if primary_cta is not None:
        selector = checker.primary_selector(primary_cta)
        if selector is not None:
            rules.append(
                Rule(
                    rule_id="primary-cta-ready",
                    description="The primary call to action should be fully visible and adequately sized.",
                    query=CssQuery(selector),
                    expectations=(
                        Expectation(kind="fully-in-viewport"),
                        Expectation(
                            kind="min-size",
                            width=(design_config.min_hit_width if design_config is not None else 44.0),
                            height=(design_config.min_hit_height if design_config is not None else 44.0),
                        ),
                    ),
                )
            )

    control_group = _select_focus_group(snapshot, checker)
    if control_group is not None:
        group_selector = checker.primary_selector(control_group)
        if group_selector is not None:
            rules.append(
                Rule(
                    rule_id="top-controls-focus",
                    description="The top control cluster should follow browser focus order.",
                    query=CssQuery("button, input, select, textarea, a[href]"),
                    component=CssQuery(group_selector),
                    expectations=(Expectation(kind="focus-sequence"),),
                    evaluation_mode="live",
                )
            )

    for image_rule in _synthesize_media_rules(snapshot, checker):
        rules.append(image_rule)
    for chart_rule in _synthesize_chart_rules(snapshot, checker):
        rules.append(chart_rule)
    for text_rule in _synthesize_text_rules(snapshot, checker):
        rules.append(text_rule)

    tab_candidate = _select_tab_scenario(snapshot, checker)
    if tab_candidate is not None:
        scenarios.append(tab_candidate["scenario"])
        scenario_candidates.append(tab_candidate["report"])
        rules.extend(tab_candidate["rules"])

    dialog_candidate = _select_dialog_scenario(snapshot, checker)
    if dialog_candidate is not None:
        scenarios.append(dialog_candidate["scenario"])
        scenario_candidates.append(dialog_candidate["report"])
        rules.extend(dialog_candidate["rules"])

    filter_candidates = _select_filter_candidates(snapshot, checker)
    scenario_candidates.extend(filter_candidates)

    repeated_components = _select_repeated_components(snapshot, checker)
    for candidate in repeated_components:
        contracts.append(_build_component_contract(candidate, checker))

    report = {
        "source": source,
        "design_config_path": design_config.path if design_config is not None else None,
        "working_surface_selector": checker.primary_selector(working_surface) if working_surface is not None else None,
        "primary_cta_selector": checker.primary_selector(primary_cta) if primary_cta is not None else None,
        "focus_group_selector": checker.primary_selector(control_group) if control_group is not None else None,
        "scenario_candidates": scenario_candidates,
        "repeated_component_candidates": [
            {
                "component_id": candidate["component_id"],
                "root_selector": candidate["root_selector"],
                "match_count": candidate["match_count"],
                "title_selector": candidate["title_selector"],
            }
            for candidate in repeated_components
        ],
    }

    return SynthesisResult(
        ruleset=Ruleset(version=3, rules=tuple(rules), scenarios=tuple(scenarios)),
        contracts=tuple(contracts),
        report=report,
    )


def _select_working_surface(snapshot: PageSnapshot, checker: PropertyChecker) -> LayoutNode | None:
    viewport_area = snapshot.metadata.viewport_width * snapshot.metadata.viewport_height
    candidates: list[tuple[int, float, float, LayoutNode]] = []
    for node in snapshot.all_nodes:
        bounds = node.bounds
        if bounds is None or bounds.is_empty:
            continue
        if checker.visible_rect(node) is None:
            continue
        if bounds.width < snapshot.metadata.viewport_width * 0.5:
            continue
        if bounds.area < viewport_area * 0.18:
            continue
        child_count = sum(1 for child in node.children if child.bounds is not None and not child.bounds.is_empty)
        if child_count < 4 and checker._style(node, "display") not in {"grid", "inline-grid"}:
            continue
        candidates.append((child_count, bounds.y, -bounds.area, node))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (-item[0], item[1], item[2]))
    return candidates[0][3]


def _select_primary_cta(snapshot: PageSnapshot, checker: PropertyChecker) -> LayoutNode | None:
    candidates: list[tuple[int, float, LayoutNode]] = []
    for node in snapshot.all_nodes:
        bounds = node.bounds
        if bounds is None or bounds.is_empty:
            continue
        if checker.visible_rect(node) is None:
            continue
        if bounds.y - snapshot.viewport_rect.y > snapshot.metadata.viewport_height * 0.55:
            continue
        tag = node.node_name.lower()
        if tag not in {"button", "a", "input"} and not node.is_clickable:
            continue
        selector = checker.primary_selector(node) or ""
        text = checker._text_content(node).strip().lower()
        score = 0
        if any(token in selector.lower() for token in ("cta", "primary", "buy", "start", "launch", "create", "add", "new", "open")):
            score += 3
        if any(token in text for token in ("buy", "start", "launch", "create", "add", "open", "continue", "export")):
            score += 2
        if tag == "button":
            score += 1
        candidates.append((score, bounds.y, node))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (-item[0], item[1]))
    return candidates[0][2]


def _select_focus_group(snapshot: PageSnapshot, checker: PropertyChecker) -> LayoutNode | None:
    candidates: list[tuple[int, float, LayoutNode]] = []
    for node in snapshot.all_nodes:
        bounds = node.bounds
        if bounds is None or bounds.is_empty:
            continue
        if checker.visible_rect(node) is None:
            continue
        if bounds.y - snapshot.viewport_rect.y > snapshot.metadata.viewport_height * 0.45:
            continue
        controls = [
            child
            for child in node.walk()
            if child is not node and _is_interactive(child, checker, snapshot)
        ]
        if len(controls) < 2 or len(controls) > 8:
            continue
        candidates.append((len(controls), bounds.y, node))
    if not candidates:
        return None
    candidates.sort(key=lambda item: (-item[0], item[1]))
    return candidates[0][2]


def _synthesize_media_rules(snapshot: PageSnapshot, checker: PropertyChecker) -> list[Rule]:
    rules: list[Rule] = []
    for node in snapshot.all_nodes:
        if node.node_name.lower() != "img":
            continue
        selector = checker.primary_selector(node)
        if selector is None:
            continue
        visible = checker.visible_rect(node)
        if visible is None:
            continue
        rules.append(
            Rule(
                rule_id=f"{_slug(selector)}-image-loaded",
                description="Visible image content should finish loading.",
                query=CssQuery(selector),
                expectations=(Expectation(kind="image-loaded"),),
                evaluation_mode="live",
            )
        )
        rules.append(
            Rule(
                rule_id=f"{_slug(selector)}-image-scale",
                description="Visible image content should avoid excessive upscaling.",
                query=CssQuery(selector),
                expectations=(Expectation(kind="image-scale-at-most", threshold=1.6),),
                evaluation_mode="live",
            )
        )
        break
    return rules


def _synthesize_chart_rules(snapshot: PageSnapshot, checker: PropertyChecker) -> list[Rule]:
    rules: list[Rule] = []
    for node in snapshot.all_nodes:
        bounds = node.bounds
        if bounds is None or bounds.is_empty:
            continue
        selector = checker.primary_selector(node)
        if selector is None:
            continue
        if not (
            node.attributes.get("data-cassius-chart")
            or node.attributes.get("data-cassius-chart-root")
            or node.node_name.lower() == "svg"
        ):
            continue
        if checker.visible_rect(node) is None:
            continue
        rules.append(
            Rule(
                rule_id=f"{_slug(selector)}-chart-readable",
                description="The visible chart root should remain readable.",
                query=CssQuery(selector),
                expectations=(Expectation(kind="chart-readable", width=max(180.0, bounds.width * 0.75), height=max(120.0, bounds.height * 0.75)),),
            )
        )
        break
    return rules


def _synthesize_text_rules(snapshot: PageSnapshot, checker: PropertyChecker) -> list[Rule]:
    rules: list[Rule] = []
    for node in snapshot.all_nodes:
        text = checker._text_content(node).strip()
        if len(text) < 80:
            continue
        selector = checker.primary_selector(node)
        if selector is None or checker.visible_rect(node) is None:
            continue
        if node.node_name.lower() not in {"p", "div", "section", "article"}:
            continue
        rules.append(
            Rule(
                rule_id=f"{_slug(selector)}-copy-wraps",
                description="Long visible copy blocks should wrap cleanly within their containers.",
                query=CssQuery(selector),
                expectations=(Expectation(kind="text-wraps"),),
            )
        )
        break
    return rules


def _select_tab_scenario(snapshot: PageSnapshot, checker: PropertyChecker) -> dict[str, Any] | None:
    tabs = [
        node for node in snapshot.all_nodes if (node.attributes.get("role") or "").lower() == "tab" and checker.visible_rect(node) is not None
    ]
    if len(tabs) < 2:
        return None
    tabs.sort(key=lambda node: node.bounds.y if node.bounds is not None else 0)
    target = tabs[1]
    selector = checker.primary_selector(target)
    panel_id = target.attributes.get("aria-controls")
    if selector is None or not panel_id:
        return None
    scenario_id = f"switch-{_slug(panel_id)}"
    panel_selector = f"#{panel_id}"
    return {
        "scenario": Scenario(
            scenario_id=scenario_id,
            description="Switch an obvious tab and wait for its panel to appear.",
            steps=(
                ScenarioStep(kind="click", query=CssQuery(selector)),
                ScenarioStep(kind="wait-for", query=CssQuery(panel_selector), state="visible", timeout_ms=800),
            ),
        ),
        "rules": [
            Rule(
                rule_id=f"{scenario_id}-panel-visible",
                description="The controlled tab panel should become visible after the tab switch.",
                scenario=scenario_id,
                query=CssQuery(panel_selector),
                expectations=(Expectation(kind="visible"),),
            )
        ],
        "report": {
            "kind": "tab-switch",
            "scenario_id": scenario_id,
            "trigger_selector": selector,
            "target_selector": panel_selector,
        },
    }


def _select_dialog_scenario(snapshot: PageSnapshot, checker: PropertyChecker) -> dict[str, Any] | None:
    triggers = [
        node
        for node in snapshot.all_nodes
        if checker.visible_rect(node) is not None and node.attributes.get("aria-controls")
    ]
    for trigger in triggers:
        selector = checker.primary_selector(trigger)
        target_id = trigger.attributes.get("aria-controls")
        if selector is None or not target_id:
            continue
        dialog = next((node for node in snapshot.all_nodes if node.attributes.get("id") == target_id), None)
        if dialog is None:
            continue
        role = (dialog.attributes.get("role") or "").lower()
        if role not in {"dialog", "tabpanel"} and dialog.node_name.lower() not in {"dialog", "aside"}:
            continue
        dialog_selector = f"#{target_id}"
        scenario_id = f"open-{_slug(target_id)}"
        reachable_selector = dialog_selector
        primary_control = next(
            (
                checker.primary_selector(node)
                for node in dialog.walk()
                if node is not dialog and _is_interactive(node, checker, snapshot) and checker.primary_selector(node) is not None
            ),
            None,
        )
        if primary_control is not None:
            reachable_selector = primary_control
        return {
            "scenario": Scenario(
                scenario_id=scenario_id,
                description="Open an obvious dialog-like controlled surface.",
                steps=(
                    ScenarioStep(kind="click", query=CssQuery(selector)),
                    ScenarioStep(kind="wait-for", query=CssQuery(dialog_selector), state="visible", timeout_ms=900),
                ),
            ),
            "rules": [
                Rule(
                    rule_id=f"{scenario_id}-reachable",
                    description="A control inside the opened surface should become reachable.",
                    scenario=scenario_id,
                    query=CssQuery(reachable_selector),
                    expectations=(Expectation(kind="reachable"),),
                    evaluation_mode="live",
                )
            ],
            "report": {
                "kind": "dialog-open",
                "scenario_id": scenario_id,
                "trigger_selector": selector,
                "target_selector": dialog_selector,
                "reachable_selector": reachable_selector,
            },
        }
    return None


def _select_filter_candidates(snapshot: PageSnapshot, checker: PropertyChecker) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for node in snapshot.all_nodes:
        if checker.visible_rect(node) is None or node.bounds is None:
            continue
        if node.bounds.y - snapshot.viewport_rect.y > snapshot.metadata.viewport_height * 0.45:
            continue
        tag = node.node_name.lower()
        if tag == "input" and (node.attributes.get("type") or "").lower() in {"search", "text"}:
            selector = checker.primary_selector(node)
            if selector is not None:
                candidates.append({"kind": "search-field", "selector": selector})
        if tag == "select":
            selector = checker.primary_selector(node)
            if selector is not None:
                candidates.append({"kind": "select-filter", "selector": selector})
    return candidates[:6]


def _select_repeated_components(snapshot: PageSnapshot, checker: PropertyChecker) -> list[dict[str, Any]]:
    groups: dict[tuple[str | None, str, str], list[LayoutNode]] = {}
    for node in snapshot.all_nodes:
        bounds = node.bounds
        if bounds is None or bounds.is_empty or checker.visible_rect(node) is None:
            continue
        classes = sorted(_class_names(node))
        if not classes:
            continue
        parent = checker._parents.get(node.id)
        parent_selector = checker.primary_selector(parent) if parent is not None else None
        for class_name in classes:
            groups.setdefault((parent_selector, class_name, node.node_name.lower()), []).append(node)

    candidates: list[dict[str, Any]] = []
    seen_components: set[str] = set()
    for (parent_selector, class_name, _node_name), nodes in sorted(groups.items()):
        if len(nodes) < 3:
            continue
        title_selector = _shared_title_selector(nodes, checker)
        if title_selector is None:
            continue
        component_id = _slug(class_name)
        if component_id in seen_components:
            continue
        seen_components.add(component_id)
        candidates.append(
            {
                "component_id": component_id,
                "root_selector": f".{class_name}",
                "match_count": len(nodes),
                "parent_selector": parent_selector,
                "title_selector": title_selector,
                "nodes": nodes,
            }
        )
    return candidates[:4]


def _build_component_contract(candidate: dict[str, Any], checker: PropertyChecker) -> ComponentContract:
    root_selector = candidate["root_selector"]
    title_selector = candidate["title_selector"]
    rules = [
        Rule(
            rule_id=f"{candidate['component_id']}-title-visible",
            description="Each repeated component instance should expose a visible title.",
            query=CssQuery(title_selector),
            expectations=(Expectation(kind="visible"),),
        )
    ]
    return ComponentContract(
        version=3,
        component_id=candidate["component_id"],
        root=CssQuery(root_selector),
        rules=tuple(rules),
        scenarios=(Scenario(scenario_id="initial", steps=()),),
        hosts=(),
        description=f"Generated contract seed for `{candidate['component_id']}`.",
    )


def _shared_title_selector(nodes: list[LayoutNode], checker: PropertyChecker) -> str | None:
    sample = nodes[0]
    title_nodes = [
        child
        for child in sample.walk()
        if child is not sample and child.node_name.lower() in {"h1", "h2", "h3", "h4", "strong"} and checker.primary_selector(child) is not None
    ]
    if not title_nodes:
        title_nodes = [
            child
            for child in sample.walk()
            if child is not sample and len(checker._text_content(child).strip()) >= 8 and checker.primary_selector(child) is not None
        ]
    if not title_nodes:
        return None
    selector = checker.primary_selector(title_nodes[0])
    if selector is None:
        return None
    for node in nodes[1:]:
        scoped = checker.select_in_scope(node, CssQuery(selector))
        if not scoped:
            return None
    return selector


def _class_names(node: LayoutNode) -> list[str]:
    class_attr = node.attributes.get("class", "")
    return [part for part in re.split(r"\s+", class_attr.strip()) if part]


def _is_interactive(node: LayoutNode, checker: PropertyChecker, snapshot: PageSnapshot) -> bool:
    if checker.visible_rect(node) is None or node.bounds is None or node.bounds.is_empty:
        return False
    if node.bounds.y - snapshot.viewport_rect.y > snapshot.metadata.viewport_height * 0.7:
        return False
    tag = node.node_name.lower()
    if tag in {"button", "input", "select", "textarea", "summary"}:
        return True
    if tag == "a" and "href" in node.attributes:
        return True
    role = (node.attributes.get("role") or (node.ax.role if node.ax is not None and node.ax.role is not None else "")).lower()
    return role in {"button", "link", "textbox", "combobox", "tab", "switch", "checkbox", "radio"}


def _slug(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return cleaned or "generated"
