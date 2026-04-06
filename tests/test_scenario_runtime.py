from __future__ import annotations

import pytest

from browser_fixture_utils import fixture_page_url
from cassius2.browser.emulation import ViewportConfig
from cassius2.browser.scenario import ScenarioExecutionError, run_scenario
from cassius2.browser.snapshot import capture_page
from cassius2.ir.normalize import normalize_capture
from cassius2.props import CssQuery, PropertyChecker, parse_ruleset
from cassius2.props.live import evaluate_live_rule


async def _snapshot_after_scenario(
    browser,
    page_name: str,
    *,
    scenario,
    width: int = 640,
    height: int = 480,
    delay_ms: int = 120,
):
    viewport = ViewportConfig(width=width, height=height)
    page = await browser.open_page(fixture_page_url(page_name), viewport=viewport, wait_until="load")
    try:
        if delay_ms > 0:
            await page.wait_for_timeout(delay_ms)
        await run_scenario(page, scenario)
        if delay_ms > 0:
            await page.wait_for_timeout(delay_ms)
        session = await browser.new_cdp_session(page)
        artifacts = await capture_page(
            page,
            session,
            viewport=viewport,
            include_screenshot=False,
            pre_capture_delay_ms=0,
        )
        return normalize_capture(artifacts)
    finally:
        await page.context.close()


@pytest.mark.asyncio
async def test_modal_dialog_scenario_reveals_hidden_cta(browser) -> None:
    ruleset = parse_ruleset(
        {
            "version": 2,
            "scenarios": [
                {
                    "id": "open-dialog",
                    "steps": [
                        {"kind": "click", "query": {"css": "#open-dialog"}},
                        {
                            "kind": "wait-for",
                            "query": {"css": "#confirm-action"},
                            "state": "visible",
                            "timeout_ms": 1_000,
                        },
                    ],
                }
            ],
            "rules": [
                {
                    "id": "confirm-visible",
                    "scenario": "open-dialog",
                    "query": {"css": "#confirm-action"},
                    "expect": [{"kind": "fully-in-viewport"}],
                }
            ],
        }
    )

    scenario = next(item for item in ruleset.scenarios if item.scenario_id == "open-dialog")
    snapshot = await _snapshot_after_scenario(browser, "modal-dialog.html", scenario=scenario, width=520, height=420)
    result = PropertyChecker(snapshot).evaluate_rule(ruleset.rules[0])

    assert result.ok


@pytest.mark.asyncio
async def test_async_filter_scenario_waits_for_visible_and_hidden_states(browser) -> None:
    ruleset = parse_ruleset(
        {
            "version": 2,
            "scenarios": [
                {
                    "id": "filter-urgent",
                    "steps": [
                        {"kind": "type", "query": {"css": "#filter-query"}, "text": "urgent"},
                        {
                            "kind": "wait-for",
                            "query": {"css": "#result-urgent"},
                            "state": "visible",
                            "timeout_ms": 1_500,
                        },
                        {
                            "kind": "wait-for",
                            "query": {"css": "#result-snooze"},
                            "state": "hidden",
                            "timeout_ms": 1_500,
                        },
                    ],
                }
            ],
            "rules": [
                {
                    "id": "urgent-result-visible",
                    "scenario": "filter-urgent",
                    "query": {"css": "#result-urgent"},
                    "expect": [{"kind": "fully-in-viewport"}],
                }
            ],
        }
    )

    scenario = next(item for item in ruleset.scenarios if item.scenario_id == "filter-urgent")
    snapshot = await _snapshot_after_scenario(browser, "async-filter.html", scenario=scenario, width=540, height=420)
    checker = PropertyChecker(snapshot)

    assert checker.evaluate_rule(ruleset.rules[0]).ok
    assert checker.visible_rect(checker.select(CssQuery("#result-snooze"))[0]) is None


@pytest.mark.asyncio
async def test_scroll_into_view_scenario_makes_offscreen_card_reachable(browser) -> None:
    baseline = await _snapshot_after_scenario(
        browser,
        "horizontal-strip.html",
        scenario=parse_ruleset({"version": 2, "rules": [{"id": "noop", "query": {"css": "body"}, "expect": [{"kind": "visible"}]}]}).scenarios[0],
        width=420,
        height=360,
        delay_ms=60,
    )
    baseline_checker = PropertyChecker(baseline)
    assert baseline_checker.visible_rect(baseline_checker.select(CssQuery("#card-4"))[0]) is None

    ruleset = parse_ruleset(
        {
            "version": 3,
            "scenarios": [
                {
                    "id": "reveal-end-card",
                    "steps": [
                        {"kind": "scroll-into-view", "query": {"css": "#card-4"}},
                    ],
                }
            ],
            "rules": [
                {
                    "id": "end-card-visible",
                    "description": "The end card should be reachable after the reveal scenario.",
                    "scenario": "reveal-end-card",
                    "query": {"css": "#card-4"},
                    "expect": [{"kind": "reachable"}],
                }
            ],
        }
    )

    scenario = next(item for item in ruleset.scenarios if item.scenario_id == "reveal-end-card")
    viewport = ViewportConfig(width=420, height=360)
    page = await browser.open_page(fixture_page_url("horizontal-strip.html"), viewport=viewport, wait_until="load")
    try:
        await page.wait_for_timeout(60)
        await run_scenario(page, scenario)
        session = await browser.new_cdp_session(page)
        artifacts = await capture_page(page, session, viewport=viewport, include_screenshot=False, pre_capture_delay_ms=0)
        snapshot = normalize_capture(artifacts)
        result = await evaluate_live_rule(page, snapshot, ruleset.rules[0])
    finally:
        await page.context.close()

    assert result.ok


@pytest.mark.asyncio
async def test_modal_click_scenario_makes_dialog_action_reachable(browser) -> None:
    ruleset = parse_ruleset(
        {
            "version": 3,
            "scenarios": [
                {
                    "id": "open-dialog",
                    "steps": [
                        {"kind": "click", "query": {"css": "#open-dialog"}},
                        {
                            "kind": "wait-for",
                            "query": {"css": "#confirm-action"},
                            "state": "visible",
                            "timeout_ms": 1_000,
                        },
                    ],
                }
            ],
            "rules": [
                {
                    "id": "confirm-reachable",
                    "description": "The dialog confirmation CTA should be reachable after opening the dialog.",
                    "scenario": "open-dialog",
                    "query": {"css": "#confirm-action"},
                    "expect": [{"kind": "reachable"}],
                }
            ],
        }
    )

    scenario = next(item for item in ruleset.scenarios if item.scenario_id == "open-dialog")
    viewport = ViewportConfig(width=520, height=420)
    page = await browser.open_page(fixture_page_url("modal-dialog.html"), viewport=viewport, wait_until="load")
    try:
        await page.wait_for_timeout(100)
        await run_scenario(page, scenario)
        session = await browser.new_cdp_session(page)
        artifacts = await capture_page(page, session, viewport=viewport, include_screenshot=False, pre_capture_delay_ms=0)
        snapshot = normalize_capture(artifacts)
        result = await evaluate_live_rule(page, snapshot, ruleset.rules[0])
    finally:
        await page.context.close()

    assert result.ok


@pytest.mark.asyncio
async def test_focus_sequence_uses_real_browser_tabbing(browser) -> None:
    ruleset = parse_ruleset(
        {
            "version": 2,
            "rules": [
                {
                    "id": "good-focus-sequence",
                    "query": {
                        "within": {
                            "scope": {"css": "#good-scope"},
                            "query": {"any": [{"css": "button"}, {"css": "a[href]"}]},
                        }
                    },
                    "expect": [{"kind": "focus-sequence"}],
                },
                {
                    "id": "bad-focus-sequence",
                    "query": {
                        "within": {
                            "scope": {"css": "#bad-scope"},
                            "query": {"css": "button"},
                        }
                    },
                    "expect": [{"kind": "focus-sequence"}],
                },
            ],
        }
    )

    viewport = ViewportConfig(width=720, height=480)
    page = await browser.open_page(fixture_page_url("tab-order.html"), viewport=viewport, wait_until="load")
    try:
        await page.wait_for_timeout(100)
        session = await browser.new_cdp_session(page)
        artifacts = await capture_page(page, session, viewport=viewport, include_screenshot=False, pre_capture_delay_ms=0)
        snapshot = normalize_capture(artifacts)

        good = await evaluate_live_rule(page, snapshot, ruleset.rules[0])
        bad = await evaluate_live_rule(page, snapshot, ruleset.rules[1])
    finally:
        await page.context.close()

    assert good.ok
    assert not bad.ok
    assert bad.failures[0].code == "focus-sequence"


@pytest.mark.asyncio
async def test_run_scenario_capture_trace_records_divergent_step(browser) -> None:
    ruleset = parse_ruleset(
        {
            "version": 3,
            "scenarios": [
                {
                    "id": "wait-without-open",
                    "steps": [
                        {
                            "kind": "wait-for",
                            "query": {"css": "#confirm-action"},
                            "state": "visible",
                            "timeout_ms": 120,
                        }
                    ],
                }
            ],
            "rules": [
                {
                    "id": "noop",
                    "description": "placeholder",
                    "query": {"css": "body"},
                    "expect": [{"kind": "visible"}],
                }
            ],
        }
    )

    scenario = next(item for item in ruleset.scenarios if item.scenario_id == "wait-without-open")
    viewport = ViewportConfig(width=520, height=420)
    page = await browser.open_page(fixture_page_url("modal-dialog.html"), viewport=viewport, wait_until="load")
    try:
        await page.wait_for_timeout(80)
        with pytest.raises(ScenarioExecutionError) as exc_info:
            await run_scenario(page, scenario, capture_trace=True)
    finally:
        await page.context.close()

    trace = exc_info.value.trace
    assert not trace.completed
    assert trace.failed_step_index == 1
    assert trace.failed_step_kind == "wait-for"
    assert trace.steps[0].matched_count_before == 1
    assert trace.steps[0].target_selector == "#confirm-action"
    assert trace.steps[0].status == "failed"
