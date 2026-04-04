from __future__ import annotations

import pytest

from browser_fixture_utils import fixture_rule_path, sweep_fixture
from cassius2.cli.main import _build_summary
from cassius2.props import load_ruleset


@pytest.mark.asyncio
async def test_responsive_breakpoint_fixture_has_single_failure_interval(browser) -> None:
    ruleset = load_ruleset(fixture_rule_path("responsive-cta.yaml"))
    widths = [360, 400, 440, 480, 520, 560]

    viewport_reports = await sweep_fixture(
        browser,
        "responsive-breakpoint.html",
        ruleset,
        widths,
    )
    summary = _build_summary(
        ruleset_path=str(fixture_rule_path("responsive-cta.yaml")),
        viewport_reports=viewport_reports,
    )

    assert not summary["ok"]
    rule = summary["rules"][0]
    assert rule["rule_id"] == "cta-visible-and-contained"
    assert rule["failing_widths"] == [360, 400, 440]
    assert rule["first_failure_width"] == 360
    assert rule["failing_intervals"] == [{"from": 360, "to": 440}]


@pytest.mark.asyncio
async def test_responsive_bands_fixture_compresses_multiple_failure_intervals(browser) -> None:
    ruleset = load_ruleset(fixture_rule_path("responsive-cta.yaml"))
    widths = [360, 400, 440, 560, 640, 680, 720, 760, 800]

    viewport_reports = await sweep_fixture(
        browser,
        "responsive-bands.html",
        ruleset,
        widths,
    )
    summary = _build_summary(
        ruleset_path=str(fixture_rule_path("responsive-cta.yaml")),
        viewport_reports=viewport_reports,
    )

    assert not summary["ok"]
    rule = summary["rules"][0]
    assert rule["failing_widths"] == [360, 400, 640, 680, 720, 760]
    assert rule["first_failure_width"] == 360
    assert rule["failing_intervals"] == [
        {"from": 360, "to": 400},
        {"from": 640, "to": 760},
    ]
