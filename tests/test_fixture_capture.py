from __future__ import annotations

import pytest

from browser_fixture_utils import capture_fixture, capture_url, fixture_rule_path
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
from http_fixture_utils import serve_directory


@pytest.mark.asyncio
async def test_static_single_document_fixture(browser) -> None:
    captured = await capture_fixture(browser, "static-single-document.html")

    assert captured.snapshot.metadata.title == "Static Single Document"
    assert len(captured.snapshot.document_roots) == 1

    checker = PropertyChecker(captured.snapshot)
    assert [node.id for node in checker.select(CssQuery("#primary-cta"))]
    assert [node.id for node in checker.select(RoleQuery(role="button", name="Get Started"))]


@pytest.mark.asyncio
async def test_wrapped_text_fixture_has_multi_box_text(browser) -> None:
    captured = await capture_fixture(browser, "wrapped-text.html", width=420, height=500)

    multi_box_nodes = [
        node
        for node in captured.snapshot.all_nodes
        if node.layout is not None and len(node.layout.text_boxes) >= 2
    ]
    assert multi_box_nodes
    assert any(
        (node.layout.layout_text or "").strip().startswith("Cassius fixture text wraps")
        for node in multi_box_nodes
        if node.layout is not None
    )


@pytest.mark.asyncio
async def test_overflow_fixture_fails_rule_fixture(browser) -> None:
    captured = await capture_fixture(browser, "overflow.html", width=360, height=320)
    result = PropertyChecker(captured.snapshot).evaluate_ruleset(
        load_ruleset(fixture_rule_path("overflow-cta.yaml"))
    )

    assert not result.ok
    rule = result.rule_results[0]
    assert rule.rule_id == "cta-visible-and-contained"
    assert {failure.code for failure in rule.failures} & {"partially-visible", "horizontal-overflow"}


@pytest.mark.asyncio
async def test_iframe_fixture_preserves_multiple_documents(browser) -> None:
    captured = await capture_fixture(browser, "iframe-parent.html", width=700, height=500)

    assert len(captured.snapshot.document_roots) >= 2
    assert len({node.ref.document_index for node in captured.snapshot.all_nodes}) >= 2

    checker = PropertyChecker(captured.snapshot)
    assert [node.id for node in checker.select(CssQuery("#child-cta"))]


@pytest.mark.asyncio
async def test_stacking_context_fixture_marks_context_and_overlap(browser) -> None:
    captured = await capture_fixture(browser, "stacking-context.html", width=500, height=400)
    checker = PropertyChecker(captured.snapshot)

    stacking_nodes = [
        node
        for node in captured.snapshot.all_nodes
        if node.layout is not None and node.layout.is_stacking_context
    ]
    assert stacking_nodes

    result = PropertyChecker(captured.snapshot).evaluate_ruleset(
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
    front_rule = next(rule for rule in occlusion.rule_results if rule.rule_id == "front-not-occluded")
    back_rule = next(rule for rule in occlusion.rule_results if rule.rule_id == "back-under-front")
    assert front_rule.ok
    assert back_rule.failures[0].code == "paint-order"


@pytest.mark.asyncio
async def test_shadow_dom_fixture_exposes_shadow_content(browser) -> None:
    captured = await capture_fixture(browser, "shadow-dom.html", delay_ms=150)

    checker = PropertyChecker(captured.snapshot)
    assert [node.id for node in checker.select(CssQuery("#shadow-cta"))]
    assert any(node.shadow_root_type is not None for node in captured.snapshot.all_nodes)


@pytest.mark.asyncio
async def test_hidden_states_fixture_distinguishes_visible_from_non_visible(browser) -> None:
    captured = await capture_fixture(browser, "hidden-states.html", width=600, height=320)
    checker = PropertyChecker(captured.snapshot)

    visible = checker.select(CssQuery("#visible-cta"))[0]
    display_none = checker.select(CssQuery("#display-none"))[0]
    visibility_hidden = checker.select(CssQuery("#visibility-hidden"))[0]
    opacity_zero = checker.select(CssQuery("#opacity-zero"))[0]

    assert checker.visible_rect(visible) is not None
    assert checker.visible_rect(display_none) is None
    assert checker.visible_rect(visibility_hidden) is None
    assert checker.visible_rect(opacity_zero) is None


@pytest.mark.asyncio
async def test_form_controls_fixture_preserves_input_and_selection_state(browser) -> None:
    captured = await capture_fixture(browser, "form-controls.html", width=600, height=360)
    checker = PropertyChecker(captured.snapshot)

    search = checker.select(CssQuery("#search"))[0]
    remember = checker.select(CssQuery("#remember"))[0]
    selected_option = checker.select(CssQuery("option[value=pro]"))[0]

    assert search.input_value == "cassius"
    assert remember.input_checked is True
    assert selected_option.option_selected is True


@pytest.mark.asyncio
async def test_nested_overflow_fixture_fails_against_inner_clip(browser) -> None:
    captured = await capture_fixture(browser, "nested-overflow.html", width=480, height=360)
    result = PropertyChecker(captured.snapshot).evaluate_ruleset(
        load_ruleset(fixture_rule_path("overflow-cta.yaml"))
    )

    assert not result.ok
    assert {failure.code for failure in result.rule_results[0].failures} & {
        "partially-visible",
        "horizontal-overflow",
    }


@pytest.mark.asyncio
async def test_query_semantics_fixture_exercises_boolean_text_and_within_queries(browser) -> None:
    captured = await capture_fixture(browser, "query-semantics.html", width=700, height=420)
    checker = PropertyChecker(captured.snapshot)

    assert [node.id for node in checker.select(TextQuery("Launch Sequence", match="exact"))]
    assert [node.id for node in checker.select(AllQuery((CssQuery(".cta"), CssQuery("[data-kind=primary]"))))] == [
        checker.select(CssQuery("#launch"))[0].id
    ]
    assert {node.id for node in checker.select(AnyQuery((CssQuery("#launch"), CssQuery("#outside"))))} == {
        checker.select(CssQuery("#launch"))[0].id,
        checker.select(CssQuery("#outside"))[0].id,
    }
    assert {node.id for node in checker.select(WithinQuery(scope=CssQuery("#scope"), query=CssQuery(".cta")))} == {
        checker.select(CssQuery("#launch"))[0].id,
        checker.select(CssQuery("#cancel"))[0].id,
    }
    assert checker.select(CssQuery("#outside"))[0].id not in {
        node.id for node in checker.select(NotQuery(CssQuery("#outside")))
    }


@pytest.mark.asyncio
async def test_tab_order_fixture_reports_good_and_bad_sequences(browser) -> None:
    captured = await capture_fixture(browser, "tab-order.html", width=720, height=480)
    checker = PropertyChecker(captured.snapshot)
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

    good_rule = next(rule for rule in result.rule_results if rule.rule_id == "good-tab-order")
    bad_rule = next(rule for rule in result.rule_results if rule.rule_id == "bad-tab-order")

    assert good_rule.ok
    assert not bad_rule.ok
    assert bad_rule.failures[0].code == "tab-order"


@pytest.mark.asyncio
async def test_pseudo_elements_fixture_preserves_pseudo_nodes(browser) -> None:
    captured = await capture_fixture(browser, "pseudo-elements.html", width=640, height=360)

    pseudo_nodes = [
        node
        for node in captured.snapshot.all_nodes
        if node.pseudo_type is not None or node.pseudo_identifier is not None
    ]
    assert pseudo_nodes
    assert any((node.pseudo_type or "").lower() in {"before", "after"} for node in pseudo_nodes)


@pytest.mark.asyncio
async def test_transform_heavy_fixture_uses_post_transform_bounds(browser) -> None:
    captured = await capture_fixture(browser, "transform-heavy.html", width=640, height=420)
    checker = PropertyChecker(captured.snapshot)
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


@pytest.mark.asyncio
async def test_cross_origin_iframe_capture_preserves_child_document(browser, tmp_path) -> None:
    child_dir = tmp_path / "child"
    parent_dir = tmp_path / "parent"
    child_dir.mkdir()
    parent_dir.mkdir()

    (child_dir / "child.html").write_text(
        """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <title>Cross Origin Child</title>
  </head>
  <body>
    <button id="child-cta">Cross Origin CTA</button>
  </body>
</html>
"""
    )

    with serve_directory(child_dir) as child_origin:
        (parent_dir / "index.html").write_text(
            f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <title>Cross Origin Parent</title>
  </head>
  <body>
    <iframe id="cross-frame" src="{child_origin}/child.html" title="Cross Origin Child"></iframe>
  </body>
</html>
"""
        )
        with serve_directory(parent_dir) as parent_origin:
            captured = await capture_url(
                browser,
                f"{parent_origin}/index.html",
                name="cross-origin-iframe",
                width=720,
                height=480,
                delay_ms=200,
            )

    checker = PropertyChecker(captured.snapshot)
    assert len(captured.snapshot.document_roots) >= 2
    assert len({node.ref.document_index for node in captured.snapshot.all_nodes}) >= 2
    assert [node.id for node in checker.select(CssQuery("#child-cta"))]
