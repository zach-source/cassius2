from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio

from cassius2.browser.chromium import ChromiumHarness
from cassius2.browser.emulation import ViewportConfig
from cassius2.browser.snapshot import CaptureArtifacts, capture_page
from cassius2.ir.normalize import normalize_capture
from cassius2.ir.model import PageSnapshot
from cassius2.props import PropertyChecker, Ruleset

FIXTURE_ROOT = Path(__file__).parent / "fixtures"
PAGES_ROOT = FIXTURE_ROOT / "pages"
RULES_ROOT = FIXTURE_ROOT / "rules"


@dataclass(slots=True, frozen=True)
class CapturedFixture:
    name: str
    url: str
    artifacts: CaptureArtifacts
    snapshot: PageSnapshot


def fixture_page_path(name: str) -> Path:
    return (PAGES_ROOT / name).resolve()


def fixture_page_url(name: str) -> str:
    return fixture_page_path(name).as_uri()


def fixture_rule_path(name: str) -> Path:
    return (RULES_ROOT / name).resolve()


@pytest_asyncio.fixture
async def browser() -> ChromiumHarness:
    harness = ChromiumHarness()
    try:
        await harness.start()
    except Exception as exc:  # pragma: no cover - depends on browser install
        pytest.skip(f"Chromium integration tests unavailable: {exc}")
    try:
        yield harness
    finally:
        await harness.close()


async def capture_fixture(
    browser: ChromiumHarness,
    name: str,
    *,
    width: int = 1280,
    height: int = 900,
    delay_ms: int = 100,
    include_screenshot: bool = False,
) -> CapturedFixture:
    url = fixture_page_url(name)
    return await capture_url(
        browser,
        url,
        name=name,
        width=width,
        height=height,
        delay_ms=delay_ms,
        include_screenshot=include_screenshot,
    )


async def capture_url(
    browser: ChromiumHarness,
    url: str,
    *,
    name: str | None = None,
    width: int = 1280,
    height: int = 900,
    delay_ms: int = 100,
    include_screenshot: bool = False,
) -> CapturedFixture:
    viewport = ViewportConfig(width=width, height=height)
    page = await browser.open_page(url, viewport=viewport, wait_until="load")
    try:
        session = await browser.new_cdp_session(page)
        artifacts = await capture_page(
            page,
            session,
            viewport=viewport,
            include_screenshot=include_screenshot,
            pre_capture_delay_ms=delay_ms,
        )
        snapshot = normalize_capture(artifacts)
        return CapturedFixture(name=name or url, url=url, artifacts=artifacts, snapshot=snapshot)
    finally:
        await page.context.close()


async def sweep_fixture(
    browser: ChromiumHarness,
    name: str,
    ruleset: Ruleset,
    widths: list[int],
    *,
    height: int = 320,
    delay_ms: int = 100,
) -> list[dict[str, Any]]:
    reports: list[dict[str, Any]] = []
    for width in widths:
        captured = await capture_fixture(
            browser,
            name,
            width=width,
            height=height,
            delay_ms=delay_ms,
        )
        result = PropertyChecker(captured.snapshot).evaluate_ruleset(ruleset)
        reports.append(
            {
                "viewport": captured.artifacts.viewport.as_metadata(),
                "ok": result.ok,
                "scenario_runs": [
                    {
                        "scenario_id": "initial",
                        "description": None,
                        "ok": result.ok,
                        "url": captured.snapshot.metadata.url,
                        "title": captured.snapshot.metadata.title,
                        "snapshot_screenshot": None,
                        "live_screenshot": None,
                        "rule_results": [asdict(rule) for rule in result.rule_results],
                    }
                ],
            }
        )
    return reports
