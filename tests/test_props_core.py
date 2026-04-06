from __future__ import annotations

from cassius2.debug.report import write_json_report
from cassius2.ir.model import (
    AccessibilityNode,
    InstrumentationPayload,
    LayoutBox,
    LayoutNode,
    NodeRef,
    PageMetadata,
    PageSnapshot,
    Rect,
)
from cassius2.props import (
    CssQuery,
    PropertyChecker,
    RoleQuery,
    WithinQuery,
    parse_ruleset,
)
from snapshot_fixtures import sample_snapshot


def test_query_engine_supports_css_semantic_and_within(tmp_path) -> None:
    snapshot = sample_snapshot()
    checker = PropertyChecker(snapshot)

    assert [node.id for node in checker.select(CssQuery("#cta"))] == ["d0:n2"]
    assert [node.id for node in checker.select(CssQuery("div > button"))] == ["d0:n2", "d0:n3"]
    assert [node.id for node in checker.select(RoleQuery(role="button", name="Get Started"))] == ["d0:n2"]
    assert [node.id for node in checker.select(RoleQuery(role="button", name="learn", name_match="contains"))] == [
        "d0:n3"
    ]
    assert [node.id for node in checker.select(WithinQuery(scope=CssQuery("#hero"), query=RoleQuery(role="button")))] == [
        "d0:n2",
        "d0:n3",
    ]

    report_path = write_json_report({"matched": [node.id for node in checker.select(CssQuery(".badge"))]}, tmp_path / "query.json")
    assert report_path.read_text().strip() == '{\n  "matched": [\n    "d0:n4"\n  ]\n}'


def test_visibility_and_overflow_checks_use_clipping_ancestors() -> None:
    snapshot = sample_snapshot()
    checker = PropertyChecker(snapshot)
    ruleset = parse_ruleset(
        {
            "version": 1,
            "rules": [
                {
                    "id": "cta-visible",
                    "query": {"css": "#cta"},
                    "expect": [{"kind": "visible"}, {"kind": "visible", "full": True}],
                },
                {
                    "id": "cta-no-overflow",
                    "query": {"css": "#cta"},
                    "expect": [{"kind": "no-overflow-x"}],
                },
            ],
        }
    )

    result = checker.evaluate_ruleset(ruleset)
    assert not result.ok

    visible_rule = next(rule for rule in result.rule_results if rule.rule_id == "cta-visible")
    overflow_rule = next(rule for rule in result.rule_results if rule.rule_id == "cta-no-overflow")

    assert len(visible_rule.failures) == 1
    assert visible_rule.failures[0].code == "partially-visible"
    assert len(overflow_rule.failures) == 1
    assert overflow_rule.failures[0].code == "horizontal-overflow"


def test_no_overlap_and_min_size_rules() -> None:
    snapshot = sample_snapshot()
    checker = PropertyChecker(snapshot)
    ruleset = parse_ruleset(
        {
            "version": 1,
            "rules": [
                {
                    "id": "cta-vs-badge",
                    "query": {"css": "#cta"},
                    "expect": [{"kind": "no-overlap", "against": {"css": ".badge"}}],
                },
                {
                    "id": "buttons-hit-target",
                    "query": {"role": "button"},
                    "expect": [{"kind": "min-size", "width": 44, "height": 44}],
                },
            ],
        }
    )

    result = checker.evaluate_ruleset(ruleset)
    overlap_rule = next(rule for rule in result.rule_results if rule.rule_id == "cta-vs-badge")
    min_size_rule = next(rule for rule in result.rule_results if rule.rule_id == "buttons-hit-target")

    assert overlap_rule.failures[0].code == "visible-overlap"
    assert {failure.code for failure in min_size_rule.failures} == {"min-size"}
    assert len(min_size_rule.failures) == 2


def test_visible_rect_uses_document_scroll_offsets() -> None:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="div",
        node_value="",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 300, 600)),
    )
    selected = LayoutNode(
        ref=NodeRef(document_index=0, node_index=1, backend_node_id=2, frame_id="main"),
        node_type=1,
        node_name="button",
        node_value="",
        attributes={"id": "selected"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(20, 150, 120, 48), layout_text="Selected card"),
        ax=AccessibilityNode(role="button", name="Selected card"),
    )
    root.children.append(selected)
    snapshot = PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/scrolled",
            title="Scrolled",
            viewport_width=200,
            viewport_height=100,
            device_scale_factor=1.0,
            scroll_y=100,
        ),
        document_roots=[root],
        all_nodes=[root, selected],
        nodes_by_backend_id={1: root, 2: selected},
    )

    checker = PropertyChecker(snapshot)

    assert checker.visible_rect(selected) == Rect(20, 150, 120, 48)


def test_v3_state_expectations_cover_attributes_text_values_and_count() -> None:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="div",
        node_value="",
        attributes={"id": "board-shell", "data-selected-task": "task-2"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 320, 240)),
    )
    card = LayoutNode(
        ref=NodeRef(document_index=0, node_index=1, backend_node_id=2, frame_id="main"),
        node_type=1,
        node_name="button",
        node_value="",
        attributes={"class": "kanban-card", "id": "task-2"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(20, 20, 180, 64), layout_text="Selected card for launch"),
        ax=AccessibilityNode(role="button", name="Selected card for launch"),
    )
    search = LayoutNode(
        ref=NodeRef(document_index=0, node_index=2, backend_node_id=3, frame_id="main"),
        node_type=1,
        node_name="input",
        node_value="",
        attributes={"id": "search-work", "type": "search"},
        input_value="palette",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(20, 110, 180, 44)),
        ax=AccessibilityNode(role="textbox", name="Search work"),
    )
    root.children.extend([card, search])
    snapshot = PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/state",
            title="State",
            viewport_width=320,
            viewport_height=240,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root, card, search],
        nodes_by_backend_id={1: root, 2: card, 3: search},
    )

    checker = PropertyChecker(snapshot)
    ruleset = parse_ruleset(
        {
            "version": 3,
            "rules": [
                {
                    "id": "selected-task",
                    "description": "Selected task should be mirrored on the board shell.",
                    "query": {"css": "#board-shell"},
                    "expect": [{"kind": "attr-equals", "name": "data-selected-task", "value": "task-2"}],
                },
                {
                    "id": "selected-card-text",
                    "description": "Selected card text should include its state marker.",
                    "query": {"css": "#task-2"},
                    "expect": [{"kind": "text-contains", "value": "launch"}],
                },
                {
                    "id": "search-value",
                    "description": "Search input should preserve the typed value.",
                    "query": {"css": "#search-work"},
                    "expect": [{"kind": "value-equals", "value": "palette"}],
                },
                {
                    "id": "visible-card-count",
                    "description": "Only one visible card should remain.",
                    "query": {"css": ".kanban-card"},
                    "expect": [{"kind": "count", "equals": 1}],
                },
            ],
        }
    )

    result = checker.evaluate_ruleset(ruleset)

    assert result.ok


def test_app_state_equals_uses_bridge_state_and_dot_paths() -> None:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="div",
        node_value="",
        attributes={"id": "board-shell", "data-cassius-surface": "working"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 320, 240)),
    )
    snapshot = PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/app-state",
            title="App State",
            viewport_width=320,
            viewport_height=240,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root],
        nodes_by_backend_id={1: root},
        instrumentation=InstrumentationPayload(
            version=1,
            state={"selected": {"id": "card-2"}, "visible": [{"id": "card-1"}, {"id": "card-2"}]},
            state_available=True,
            hints={"workingSurface": '[data-cassius-surface="working"]'},
            hints_available=True,
        ),
    )

    checker = PropertyChecker(snapshot)
    ruleset = parse_ruleset(
        {
            "version": 3,
            "rules": [
                {
                    "id": "selected-id",
                    "description": "Bridge state should expose the selected item.",
                    "query": {"css": "#board-shell"},
                    "expect": [{"kind": "app-state-equals", "path": "selected.id", "value": "card-2"}],
                },
                {
                    "id": "visible-second-item",
                    "description": "Bridge state should expose nested list data.",
                    "query": {"css": "#board-shell"},
                    "expect": [{"kind": "app-state-equals", "path": "visible.1.id", "value": "card-2"}],
                },
            ],
        }
    )

    result = checker.evaluate_ruleset(ruleset)
    assert result.ok
    assert checker.primary_selector(root) == '[data-cassius-surface="working"]'


def test_app_state_equals_reports_missing_bridge_and_path_mismatch() -> None:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="div",
        node_value="",
        attributes={"id": "board-shell"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 320, 240)),
    )
    missing_state_snapshot = PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/app-state-missing",
            title="Missing App State",
            viewport_width=320,
            viewport_height=240,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root],
        nodes_by_backend_id={1: root},
        instrumentation=InstrumentationPayload(version=1, errors=("getState: boom",)),
    )
    missing_path_snapshot = PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/app-state-path",
            title="Missing App State Path",
            viewport_width=320,
            viewport_height=240,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root],
        nodes_by_backend_id={1: root},
        instrumentation=InstrumentationPayload(version=1, state={"selected": {}}, state_available=True),
    )

    ruleset = parse_ruleset(
        {
            "version": 3,
            "rules": [
                {
                    "id": "selected-id",
                    "description": "Bridge state should expose the selected item.",
                    "query": {"css": "#board-shell"},
                    "expect": [{"kind": "app-state-equals", "path": "selected.id", "value": "card-2"}],
                }
            ],
        }
    )

    unavailable = PropertyChecker(missing_state_snapshot).evaluate_ruleset(ruleset)
    missing = PropertyChecker(missing_path_snapshot).evaluate_ruleset(ruleset)

    assert unavailable.rule_results[0].failures[0].code == "app-state-unavailable"
    assert "boom" in unavailable.rule_results[0].failures[0].observed_facts["instrumentation_errors"][0]
    assert missing.rule_results[0].failures[0].code == "app-state-path-missing"


def test_component_scoped_rules_evaluate_each_component_instance() -> None:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="div",
        node_value="",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 360, 260)),
    )
    card_a = LayoutNode(
        ref=NodeRef(document_index=0, node_index=1, backend_node_id=2, frame_id="main"),
        node_type=1,
        node_name="article",
        node_value="",
        attributes={"class": "card", "id": "card-a"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(12, 12, 156, 120)),
        ax=AccessibilityNode(role="article", name="Card A"),
    )
    card_b = LayoutNode(
        ref=NodeRef(document_index=0, node_index=2, backend_node_id=3, frame_id="main"),
        node_type=1,
        node_name="article",
        node_value="",
        attributes={"class": "card", "id": "card-b"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(188, 12, 156, 120)),
        ax=AccessibilityNode(role="article", name="Card B"),
    )
    title = LayoutNode(
        ref=NodeRef(document_index=0, node_index=3, backend_node_id=4, frame_id="main"),
        node_type=1,
        node_name="h2",
        node_value="",
        attributes={"class": "card-title", "id": "card-a-title"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(24, 28, 100, 24), layout_text="Alpha title"),
        ax=AccessibilityNode(role="heading", name="Alpha title"),
    )
    card_a.children.append(title)
    root.children.extend([card_a, card_b])
    snapshot = PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/components",
            title="Components",
            viewport_width=360,
            viewport_height=260,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root, card_a, card_b, title],
        nodes_by_backend_id={1: root, 2: card_a, 3: card_b, 4: title},
    )

    checker = PropertyChecker(snapshot)
    ruleset = parse_ruleset(
        {
            "version": 3,
            "rules": [
                {
                    "id": "card-title-visible",
                    "description": "Every card should expose a visible title.",
                    "component": {"css": ".card"},
                    "query": {"css": ".card-title"},
                    "expect": [{"kind": "visible"}],
                }
            ],
        }
    )

    result = checker.evaluate_rule(ruleset.rules[0])

    assert not result.ok
    assert result.matched_component_selectors == ("#card-a", "#card-b")
    assert result.failures[0].code == "query-empty"
    assert result.failures[0].details["component_selector"] == "#card-b"
