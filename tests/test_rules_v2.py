from __future__ import annotations

import pytest

from cassius2.props import PropertyChecker, parse_ruleset
from snapshot_fixtures import sample_snapshot


def test_v1_ruleset_still_parses_with_implicit_initial_scenario() -> None:
    ruleset = parse_ruleset(
        {
            "version": 1,
            "rules": [
                {
                    "id": "cta-visible",
                    "query": {"css": "#cta"},
                    "expect": [{"kind": "visible"}],
                }
            ],
        }
    )

    assert ruleset.scenarios[0].scenario_id == "initial"
    assert ruleset.rules[0].scenario == "initial"
    assert ruleset.rules[0].evaluation_mode == "snapshot"


def test_v2_rulesets_parse_scenarios_and_live_modes() -> None:
    ruleset = parse_ruleset(
        {
            "version": 2,
            "scenarios": [
                {
                    "id": "open-dialog",
                    "steps": [{"kind": "click", "query": {"css": "#open-dialog"}}],
                }
            ],
            "rules": [
                {
                    "id": "dialog-cta",
                    "scenario": "open-dialog",
                    "query": {"css": "#confirm-action"},
                    "expect": [{"kind": "fully-in-viewport"}],
                },
                {
                    "id": "focus-order",
                    "scenario": "open-dialog",
                    "query": {"css": "#confirm-action"},
                    "expect": [{"kind": "focus-sequence"}],
                },
            ],
        }
    )

    assert [scenario.scenario_id for scenario in ruleset.scenarios] == ["initial", "open-dialog"]
    assert [rule.evaluation_mode for rule in ruleset.rules] == ["snapshot", "live"]


def test_mixed_live_and_snapshot_expectations_are_rejected() -> None:
    with pytest.raises(ValueError, match="mixes live and snapshot expectations"):
        parse_ruleset(
            {
                "version": 2,
                "rules": [
                    {
                        "id": "bad-mix",
                        "query": {"css": "#cta"},
                        "expect": [{"kind": "visible"}, {"kind": "focus-sequence"}],
                    }
                ],
            }
        )


def test_in_viewport_expectations_make_top_of_fold_intent_explicit() -> None:
    checker = PropertyChecker(sample_snapshot())
    ruleset = parse_ruleset(
        {
            "version": 1,
            "rules": [
                {
                    "id": "cta-intersects-viewport",
                    "query": {"css": "#cta"},
                    "expect": [{"kind": "in-viewport"}],
                },
                {
                    "id": "cta-fully-in-viewport",
                    "query": {"css": "#cta"},
                    "expect": [{"kind": "fully-in-viewport"}],
                },
            ],
        }
    )

    result = checker.evaluate_ruleset(ruleset)
    assert not result.ok

    intersects = next(rule for rule in result.rule_results if rule.rule_id == "cta-intersects-viewport")
    fully_visible = next(rule for rule in result.rule_results if rule.rule_id == "cta-fully-in-viewport")

    assert intersects.ok
    assert fully_visible.failures[0].code == "partially-visible"


def test_property_checker_rejects_live_rules() -> None:
    checker = PropertyChecker(sample_snapshot())
    ruleset = parse_ruleset(
        {
            "version": 2,
            "rules": [
                {
                    "id": "focus-only",
                    "query": {"css": "#cta"},
                    "expect": [{"kind": "focus-sequence"}],
                }
            ],
        }
    )

    with pytest.raises(ValueError, match="snapshot rules"):
        checker.evaluate_ruleset(ruleset)
