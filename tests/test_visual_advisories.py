from __future__ import annotations

import pytest

from browser_fixture_utils import capture_fixture
from cassius2.debug.diagnostics import detect_visual_advisories


@pytest.mark.asyncio
async def test_overweight_hero_fixture_triggers_chrome_advisory(browser) -> None:
    captured = await capture_fixture(browser, "visual-overweight-hero.html", width=480, height=420)

    advisories = detect_visual_advisories(captured.snapshot)

    assert "chrome-overweight" in {item["kind"] for item in advisories}


@pytest.mark.asyncio
async def test_below_fold_fixture_triggers_surface_advisory(browser) -> None:
    captured = await capture_fixture(browser, "visual-below-fold.html", width=480, height=420)

    advisories = detect_visual_advisories(captured.snapshot)

    assert "working-surface-below-fold" in {item["kind"] for item in advisories}


@pytest.mark.asyncio
async def test_balanced_surface_fixture_clears_visual_advisories(browser) -> None:
    captured = await capture_fixture(browser, "visual-balanced-surface.html", width=480, height=420)

    advisories = detect_visual_advisories(captured.snapshot)

    assert advisories == []
