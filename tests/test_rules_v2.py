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


def test_v3_rulesets_require_descriptions_and_parse_new_expectations() -> None:
    ruleset = parse_ruleset(
        {
            "version": 3,
            "scenarios": [
                {
                    "id": "select-card",
                    "steps": [{"kind": "click", "query": {"css": "#card-1"}}],
                }
            ],
            "rules": [
                {
                    "id": "selected-state",
                    "description": "Selecting a card should update board state.",
                    "scenario": "select-card",
                    "query": {"css": "#board-shell"},
                    "expect": [
                        {"kind": "attr-equals", "name": "data-selected-task", "value": "card-1"},
                        {"kind": "text-contains", "value": "Selected"},
                    ],
                },
                {
                    "id": "filtered-count",
                    "description": "Only one filtered result should remain.",
                    "query": {"css": ".result"},
                    "expect": [{"kind": "count", "equals": 1}],
                },
                {
                    "id": "card-reachable",
                    "description": "The selected card should be reachable after the scenario.",
                    "scenario": "select-card",
                    "query": {"css": "#card-1"},
                    "expect": [{"kind": "reachable"}],
                },
            ],
        }
    )

    assert [rule.evaluation_mode for rule in ruleset.rules] == ["snapshot", "snapshot", "live"]


def test_v3_missing_description_fails() -> None:
    with pytest.raises(ValueError, match="description"):
        parse_ruleset(
            {
                "version": 3,
                "rules": [
                    {
                        "id": "missing-description",
                        "query": {"css": "#cta"},
                        "expect": [{"kind": "visible"}],
                    }
                ],
            }
        )


def test_invalid_count_expectations_fail() -> None:
    with pytest.raises(ValueError, match="cannot combine `equals`"):
        parse_ruleset(
            {
                "version": 3,
                "rules": [
                    {
                        "id": "bad-count",
                        "description": "Count should be exact.",
                        "query": {"css": ".item"},
                        "expect": [{"kind": "count", "equals": 2, "at_least": 1}],
                    }
                ],
            }
        )


def test_reachable_cannot_mix_with_snapshot_expectations() -> None:
    with pytest.raises(ValueError, match="mixes live and snapshot expectations"):
        parse_ruleset(
            {
                "version": 3,
                "rules": [
                    {
                        "id": "bad-mix-v3",
                        "description": "Mixed rule should fail.",
                        "query": {"css": "#cta"},
                        "expect": [{"kind": "reachable"}, {"kind": "visible"}],
                    }
                ],
            }
        )


def test_media_expectations_parse_with_snapshot_and_live_modes() -> None:
    ruleset = parse_ruleset(
        {
            "version": 3,
            "rules": [
                {
                    "id": "wrapped-copy",
                    "description": "Wrapped copy should stay inside its card.",
                    "query": {"css": "#wrapped-copy"},
                    "expect": [{"kind": "text-wraps"}],
                },
                {
                    "id": "sales-chart",
                    "description": "The sales chart should remain readable.",
                    "query": {"css": "#sales-chart"},
                    "expect": [{"kind": "chart-readable", "width": 260, "height": 160}],
                },
                {
                    "id": "hero-image-loaded",
                    "description": "The hero image should finish loading.",
                    "query": {"css": "#hero-image"},
                    "expect": [{"kind": "image-loaded"}],
                },
                {
                    "id": "hero-image-scale",
                    "description": "The hero image should not be upscaled too far.",
                    "query": {"css": "#hero-image"},
                    "expect": [{"kind": "image-scale-at-most", "threshold": 1.2}],
                },
            ],
        }
    )

    assert [rule.evaluation_mode for rule in ruleset.rules] == ["snapshot", "snapshot", "live", "live"]


def test_app_state_equals_parses_as_snapshot_expectation() -> None:
    ruleset = parse_ruleset(
        {
            "version": 3,
            "rules": [
                {
                    "id": "selected-state",
                    "description": "Bridge state should expose the selected item.",
                    "query": {"css": "#board-shell"},
                    "expect": [{"kind": "app-state-equals", "path": "selected.id", "value": "card-2"}],
                }
            ],
        }
    )

    expectation = ruleset.rules[0].expectations[0]
    assert ruleset.rules[0].evaluation_mode == "snapshot"
    assert expectation.kind == "app-state-equals"
    assert expectation.path == "selected.id"
    assert expectation.value == "card-2"


def test_app_state_equals_requires_path_and_value() -> None:
    with pytest.raises(ValueError, match="requires non-empty string `path`"):
        parse_ruleset(
            {
                "version": 3,
                "rules": [
                    {
                        "id": "bad-state",
                        "description": "Missing path should fail.",
                        "query": {"css": "#board-shell"},
                        "expect": [{"kind": "app-state-equals", "value": "card-2"}],
                    }
                ],
            }
        )

    with pytest.raises(ValueError, match="requires `value`"):
        parse_ruleset(
            {
                "version": 3,
                "rules": [
                    {
                        "id": "bad-state",
                        "description": "Missing value should fail.",
                        "query": {"css": "#board-shell"},
                        "expect": [{"kind": "app-state-equals", "path": "selected.id"}],
                    }
                ],
            }
        )


def test_v3_component_scoped_rules_parse() -> None:
    ruleset = parse_ruleset(
        {
            "version": 3,
            "rules": [
                {
                    "id": "card-title",
                    "description": "Every card instance should expose a title.",
                    "component": {"css": ".card"},
                    "query": {"css": ".card-title"},
                    "expect": [{"kind": "visible"}],
                }
            ],
        }
    )

    assert ruleset.rules[0].component is not None


def test_image_scale_requires_threshold() -> None:
    with pytest.raises(ValueError, match="requires numeric `threshold`"):
        parse_ruleset(
            {
                "version": 3,
                "rules": [
                    {
                        "id": "bad-image-scale",
                        "description": "Image scale rule should define a threshold.",
                        "query": {"css": "#hero-image"},
                        "expect": [{"kind": "image-scale-at-most"}],
                    }
                ],
            }
        )
