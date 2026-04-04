from __future__ import annotations

from cassius2.debug.report import write_json_report
from cassius2.ir.model import AccessibilityNode, LayoutBox, LayoutNode, NodeRef, PageMetadata, PageSnapshot, Rect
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
