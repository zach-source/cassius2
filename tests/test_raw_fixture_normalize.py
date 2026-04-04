from __future__ import annotations

from cassius2.ir.normalize import normalize_capture
from cassius2.props import (
    AllQuery,
    AnyQuery,
    CssQuery,
    NotQuery,
    PropertyChecker,
    RoleQuery,
    TextQuery,
    WithinQuery,
    load_ruleset,
    parse_ruleset,
)

from browser_fixture_utils import fixture_rule_path
from raw_fixture_catalog import RAW_FIXTURE_SPECS
from raw_fixture_utils import load_raw_fixture, raw_fixture_path


def test_raw_fixture_files_exist() -> None:
    missing = [spec.name for spec in RAW_FIXTURE_SPECS if not raw_fixture_path(spec.name).exists()]
    assert not missing, f"missing raw fixture files: {missing}"


def test_static_single_document_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("static-single-document"))
    checker = PropertyChecker(snapshot)

    assert snapshot.metadata.title == "Static Single Document"
    assert [node.id for node in checker.select(CssQuery("#primary-cta"))]
    assert [node.id for node in checker.select(RoleQuery(role="button", name="Get Started"))]


def test_wrapped_text_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("wrapped-text"))
    multi_box_nodes = [
        node
        for node in snapshot.all_nodes
        if node.layout is not None and len(node.layout.text_boxes) >= 2
    ]

    assert multi_box_nodes
    assert any(
        (node.layout.layout_text or "").strip().startswith("Cassius fixture text wraps")
        for node in multi_box_nodes
        if node.layout is not None
    )


def test_overflow_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("overflow"))
    result = PropertyChecker(snapshot).evaluate_ruleset(load_ruleset(fixture_rule_path("overflow-cta.yaml")))

    assert not result.ok
    assert {failure.code for failure in result.rule_results[0].failures} & {
        "partially-visible",
        "horizontal-overflow",
    }


def test_iframe_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("iframe-parent"))
    checker = PropertyChecker(snapshot)

    assert len(snapshot.document_roots) >= 2
    assert len({node.ref.document_index for node in snapshot.all_nodes}) >= 2
    assert [node.id for node in checker.select(CssQuery("#child-cta"))]


def test_stacking_context_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("stacking-context"))
    checker = PropertyChecker(snapshot)
    stacking_nodes = [
        node
        for node in snapshot.all_nodes
        if node.layout is not None and node.layout.is_stacking_context
    ]
    assert stacking_nodes

    result = checker.evaluate_ruleset(
        parse_ruleset(
            {
                "version": 1,
                "rules": [
                    {
                        "id": "boxes-overlap",
                        "query": {"css": "#back"},
                        "expect": [{"kind": "no-overlap", "against": {"css": "#front"}}],
                    }
                ],
            }
        )
    )
    assert not result.ok
    assert result.rule_results[0].failures[0].code == "visible-overlap"

    occlusion = checker.evaluate_ruleset(
        parse_ruleset(
            {
                "version": 1,
                "rules": [
                    {
                        "id": "front-not-occluded",
                        "query": {"css": "#front"},
                        "expect": [{"kind": "not-occluded"}],
                    },
                    {
                        "id": "back-under-front",
                        "query": {"css": "#back"},
                        "expect": [{"kind": "paint-order", "against": {"css": "#front"}}],
                    },
                ],
            }
        )
    )
    assert not occlusion.ok
    assert next(rule for rule in occlusion.rule_results if rule.rule_id == "front-not-occluded").ok
    assert next(
        rule for rule in occlusion.rule_results if rule.rule_id == "back-under-front"
    ).failures[0].code == "paint-order"


def test_shadow_dom_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("shadow-dom"))
    checker = PropertyChecker(snapshot)

    assert [node.id for node in checker.select(CssQuery("#shadow-cta"))]
    assert any(node.shadow_root_type is not None for node in snapshot.all_nodes)


def test_hidden_states_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("hidden-states"))
    checker = PropertyChecker(snapshot)

    visible = checker.select(CssQuery("#visible-cta"))[0]
    display_none = checker.select(CssQuery("#display-none"))[0]
    visibility_hidden = checker.select(CssQuery("#visibility-hidden"))[0]
    opacity_zero = checker.select(CssQuery("#opacity-zero"))[0]

    assert checker.visible_rect(visible) is not None
    assert checker.visible_rect(display_none) is None
    assert checker.visible_rect(visibility_hidden) is None
    assert checker.visible_rect(opacity_zero) is None


def test_form_controls_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("form-controls"))
    checker = PropertyChecker(snapshot)

    assert checker.select(CssQuery("#search"))[0].input_value == "cassius"
    assert checker.select(CssQuery("#remember"))[0].input_checked is True
    assert checker.select(CssQuery("option[value=pro]"))[0].option_selected is True


def test_nested_overflow_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("nested-overflow"))
    result = PropertyChecker(snapshot).evaluate_ruleset(load_ruleset(fixture_rule_path("overflow-cta.yaml")))

    assert not result.ok
    assert {failure.code for failure in result.rule_results[0].failures} & {
        "partially-visible",
        "horizontal-overflow",
    }


def test_query_semantics_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("query-semantics"))
    checker = PropertyChecker(snapshot)

    launch_id = checker.select(CssQuery("#launch"))[0].id
    cancel_id = checker.select(CssQuery("#cancel"))[0].id
    outside_id = checker.select(CssQuery("#outside"))[0].id

    assert [node.id for node in checker.select(TextQuery("Launch Sequence", match="exact"))]
    assert [node.id for node in checker.select(AllQuery((CssQuery(".cta"), CssQuery("[data-kind=primary]"))))] == [
        launch_id
    ]
    assert {node.id for node in checker.select(AnyQuery((CssQuery("#launch"), CssQuery("#outside"))))} == {
        launch_id,
        outside_id,
    }
    assert {node.id for node in checker.select(WithinQuery(scope=CssQuery("#scope"), query=CssQuery(".cta")))} == {
        launch_id,
        cancel_id,
    }
    assert outside_id not in {node.id for node in checker.select(NotQuery(CssQuery("#outside")))}


def test_tab_order_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("tab-order"))
    checker = PropertyChecker(snapshot)
    result = checker.evaluate_ruleset(
        parse_ruleset(
            {
                "version": 1,
                "rules": [
                    {
                        "id": "good-tab-order",
                        "query": {
                            "within": {
                                "scope": {"css": "#good-scope"},
                                "query": {"any": [{"css": "button"}, {"css": "a[href]"}]},
                            }
                        },
                        "expect": [{"kind": "tab-order"}],
                    },
                    {
                        "id": "bad-tab-order",
                        "query": {
                            "within": {
                                "scope": {"css": "#bad-scope"},
                                "query": {"css": "button"},
                            }
                        },
                        "expect": [{"kind": "tab-order"}],
                    },
                ],
            }
        )
    )

    assert next(rule for rule in result.rule_results if rule.rule_id == "good-tab-order").ok
    bad_rule = next(rule for rule in result.rule_results if rule.rule_id == "bad-tab-order")
    assert not bad_rule.ok
    assert bad_rule.failures[0].code == "tab-order"


def test_pseudo_elements_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("pseudo-elements"))
    pseudo_nodes = [
        node for node in snapshot.all_nodes if node.pseudo_type is not None or node.pseudo_identifier is not None
    ]

    assert pseudo_nodes
    assert any((node.pseudo_type or "").lower() in {"before", "after"} for node in pseudo_nodes)


def test_transform_heavy_raw_fixture() -> None:
    snapshot = normalize_capture(load_raw_fixture("transform-heavy"))
    checker = PropertyChecker(snapshot)
    cta = checker.select(CssQuery("#cta"))[0]

    assert cta.bounds is not None
    assert cta.bounds.x > 80
    assert cta.bounds.y > 30
    result = checker.evaluate_ruleset(
        parse_ruleset(
            {
                "version": 1,
                "rules": [
                    {
                        "id": "transformed-cta-visible",
                        "query": {"css": "#cta"},
                        "expect": [{"kind": "visible"}, {"kind": "no-overflow-x"}],
                    }
                ],
            }
        )
    )
    assert result.ok
