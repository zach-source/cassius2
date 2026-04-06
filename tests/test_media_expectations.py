from __future__ import annotations

import pytest

from browser_fixture_utils import capture_fixture, fixture_page_url
from cassius2.browser.emulation import ViewportConfig
from cassius2.browser.snapshot import capture_page
from cassius2.ir.normalize import normalize_capture
from cassius2.props import PropertyChecker, parse_ruleset
from cassius2.props.live import evaluate_live_rule


@pytest.mark.asyncio
async def test_snapshot_media_expectations_cover_text_wrap_and_chart_readability(browser) -> None:
    captured = await capture_fixture(browser, "media-layout.html", width=860, height=980, delay_ms=120)
    checker = PropertyChecker(captured.snapshot)
    ruleset = parse_ruleset(
        {
            "version": 3,
            "rules": [
                {
                    "id": "wrapped-copy-wraps",
                    "description": "Wrapped copy should stay inside its frame.",
                    "query": {"css": "#wrapped-copy"},
                    "expect": [{"kind": "text-wraps"}],
                },
                {
                    "id": "nowrap-copy-wraps",
                    "description": "No-wrap copy should fail wrap validation.",
                    "query": {"css": "#nowrap-copy"},
                    "expect": [{"kind": "text-wraps"}],
                },
                {
                    "id": "sales-chart-readable",
                    "description": "The sales chart should remain readable.",
                    "query": {"css": "#sales-chart"},
                    "expect": [{"kind": "chart-readable", "width": 260, "height": 160}],
                },
                {
                    "id": "crowded-chart-readable",
                    "description": "The crowded chart should fail readability validation.",
                    "query": {"css": "#crowded-chart"},
                    "expect": [{"kind": "chart-readable", "width": 160, "height": 100}],
                },
            ],
        }
    )

    wrapped = checker.evaluate_rule(ruleset.rules[0])
    nowrap = checker.evaluate_rule(ruleset.rules[1])
    sales = checker.evaluate_rule(ruleset.rules[2])
    crowded = checker.evaluate_rule(ruleset.rules[3])

    assert wrapped.ok
    assert not nowrap.ok
    assert {failure.code for failure in nowrap.failures} <= {"text-horizontal-overflow", "text-clipped"}
    assert sales.ok
    assert not crowded.ok
    assert crowded.failures[0].code in {"chart-too-small", "chart-label-overlap", "chart-label-clipped"}


@pytest.mark.asyncio
async def test_live_media_expectations_cover_image_load_and_scale(browser) -> None:
    ruleset = parse_ruleset(
        {
            "version": 3,
            "rules": [
                {
                    "id": "hero-image-loaded",
                    "description": "Hero image should finish loading.",
                    "query": {"css": "#hero-image"},
                    "expect": [{"kind": "image-loaded"}],
                },
                {
                    "id": "hero-image-scale",
                    "description": "Hero image should stay below its intrinsic scale.",
                    "query": {"css": "#hero-image"},
                    "expect": [{"kind": "image-scale-at-most", "threshold": 1.2}],
                },
                {
                    "id": "poster-image-scale",
                    "description": "Poster image should fail when stretched too far.",
                    "query": {"css": "#poster-image"},
                    "expect": [{"kind": "image-scale-at-most", "threshold": 2.0}],
                },
            ],
        }
    )

    viewport = ViewportConfig(width=860, height=980)
    page = await browser.open_page(fixture_page_url("media-layout.html"), viewport=viewport, wait_until="load")
    try:
        await page.wait_for_timeout(120)
        session = await browser.new_cdp_session(page)
        artifacts = await capture_page(page, session, viewport=viewport, include_screenshot=False, pre_capture_delay_ms=0)
        snapshot = normalize_capture(artifacts)
        hero_loaded = await evaluate_live_rule(page, snapshot, ruleset.rules[0])
        hero_scale = await evaluate_live_rule(page, snapshot, ruleset.rules[1])
        poster_scale = await evaluate_live_rule(page, snapshot, ruleset.rules[2])
    finally:
        await page.context.close()

    assert hero_loaded.ok
    assert hero_scale.ok
    assert not poster_scale.ok
    assert poster_scale.failures[0].code == "image-upscaled-too-much"
