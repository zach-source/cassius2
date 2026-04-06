from __future__ import annotations

import pytest

from browser_fixture_utils import fixture_page_url
from cassius2.browser.emulation import ViewportConfig
from cassius2.debug.live_visual import detect_live_visual_advisories


@pytest.mark.asyncio
async def test_live_visual_advisories_flag_underfilled_hero(browser) -> None:
    viewport = ViewportConfig(width=990, height=900)
    page = await browser.open_page(fixture_page_url("hero-underfill-live.html"), viewport=viewport, wait_until="load")
    try:
        await page.wait_for_timeout(100)
        advisories = await detect_live_visual_advisories(page)
    finally:
        await page.context.close()

    advisory_kinds = {item["kind"] for item in advisories}
    assert "hero-band-underfilled" in advisory_kinds
    assert "headline-measure-too-narrow" in advisory_kinds
    underfill = next(item for item in advisories if item["kind"] == "hero-band-underfilled")
    narrow = next(item for item in advisories if item["kind"] == "headline-measure-too-narrow")
    assert underfill["observed_metrics"]["unused_regions"]
    assert underfill["container_selector"] == underfill["surface_selector"]
    assert narrow["observed_metrics"]["unused_regions"]
    assert "container_bounds" in narrow["observed_metrics"]


@pytest.mark.asyncio
async def test_live_visual_advisories_skip_balanced_hero(browser) -> None:
    viewport = ViewportConfig(width=990, height=900)
    page = await browser.open_page(fixture_page_url("hero-balanced-live.html"), viewport=viewport, wait_until="load")
    try:
        await page.wait_for_timeout(100)
        advisories = await detect_live_visual_advisories(page)
    finally:
        await page.context.close()

    advisory_kinds = {item["kind"] for item in advisories}
    assert "hero-band-underfilled" not in advisory_kinds
    assert "headline-measure-too-narrow" not in advisory_kinds
    assert "heading-block-underfilled" not in advisory_kinds


@pytest.mark.asyncio
async def test_live_visual_advisories_flag_chart_spacing(browser) -> None:
    viewport = ViewportConfig(width=1180, height=900)
    page = await browser.open_page(fixture_page_url("chart-spacing-live.html"), viewport=viewport, wait_until="load")
    try:
      await page.wait_for_timeout(100)
      advisories = await detect_live_visual_advisories(page)
    finally:
      await page.context.close()

    advisory_kinds = {item["kind"] for item in advisories}
    assert "chart-label-gap-too-tight" in advisory_kinds
    assert "chart-annotation-on-mark" in advisory_kinds


@pytest.mark.asyncio
async def test_live_visual_advisories_skip_balanced_chart_spacing(browser) -> None:
    viewport = ViewportConfig(width=1180, height=900)
    page = await browser.open_page(fixture_page_url("chart-spacing-balanced-live.html"), viewport=viewport, wait_until="load")
    try:
      await page.wait_for_timeout(100)
      advisories = await detect_live_visual_advisories(page)
    finally:
      await page.context.close()

    advisory_kinds = {item["kind"] for item in advisories}
    assert "chart-label-gap-too-tight" not in advisory_kinds
    assert "chart-annotation-on-mark" not in advisory_kinds


@pytest.mark.asyncio
async def test_live_visual_advisories_flag_tight_heading_stack(browser) -> None:
    viewport = ViewportConfig(width=990, height=900)
    page = await browser.open_page(fixture_page_url("eyebrow-gap-tight-live.html"), viewport=viewport, wait_until="load")
    try:
      await page.wait_for_timeout(100)
      advisories = await detect_live_visual_advisories(page)
    finally:
      await page.context.close()

    advisory_kinds = {item["kind"] for item in advisories}
    assert "heading-stack-gap-too-tight" in advisory_kinds


@pytest.mark.asyncio
async def test_live_visual_advisories_skip_balanced_heading_stack(browser) -> None:
    viewport = ViewportConfig(width=990, height=900)
    page = await browser.open_page(fixture_page_url("eyebrow-gap-balanced-live.html"), viewport=viewport, wait_until="load")
    try:
      await page.wait_for_timeout(100)
      advisories = await detect_live_visual_advisories(page)
    finally:
      await page.context.close()

    advisory_kinds = {item["kind"] for item in advisories}
    assert "heading-stack-gap-too-tight" not in advisory_kinds


@pytest.mark.asyncio
async def test_live_visual_advisories_flag_editorial_split_and_cropping(browser) -> None:
    viewport = ViewportConfig(width=1180, height=900)
    page = await browser.open_page(fixture_page_url("editorial-split-live.html"), viewport=viewport, wait_until="load")
    try:
      await page.wait_for_timeout(100)
      advisories = await detect_live_visual_advisories(page)
    finally:
      await page.context.close()

    advisory_kinds = {item["kind"] for item in advisories}
    assert "hero-split-balance" in advisory_kinds
    assert "media-cropped-in-opening-band" in advisory_kinds


@pytest.mark.asyncio
async def test_live_visual_advisories_skip_balanced_editorial_split(browser) -> None:
    viewport = ViewportConfig(width=1180, height=900)
    page = await browser.open_page(fixture_page_url("editorial-balanced-live.html"), viewport=viewport, wait_until="load")
    try:
      await page.wait_for_timeout(100)
      advisories = await detect_live_visual_advisories(page)
    finally:
      await page.context.close()

    advisory_kinds = {item["kind"] for item in advisories}
    assert "hero-split-balance" not in advisory_kinds
    assert "media-cropped-in-opening-band" not in advisory_kinds
