from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


MODULE_PATH = Path(__file__).resolve().parents[1] / "examples" / "stress-catalog" / "scripts" / "score_ui_suite.py"
SPEC = importlib.util.spec_from_file_location("score_ui_suite", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def test_advisory_scalar_grows_for_underfill() -> None:
    low = MODULE.advisory_scalar(
        {
            "kind": "hero-band-underfilled",
            "observed_metrics": {"unused_right_ratio": 0.20, "content_width_ratio": 0.60},
        }
    )
    high = MODULE.advisory_scalar(
        {
            "kind": "hero-band-underfilled",
            "observed_metrics": {"unused_right_ratio": 0.46, "content_width_ratio": 0.24},
        }
    )
    assert high > low


def test_score_example_penalizes_profile_dimensions() -> None:
    topology = MODULE.load_yaml(Path("examples/stress-catalog/scoring/saaspo-topology.yaml"))
    report = {
        "ok": True,
        "repair_targets": [],
        "advisories": [
            {"kind": "hero-band-underfilled", "confidence": 0.8, "observed_metrics": {"unused_right_ratio": 0.42, "content_width_ratio": 0.31}},
            {"kind": "headline-measure-too-narrow", "confidence": 0.8, "observed_metrics": {"max_line_width_ratio": 0.34}},
        ],
    }
    scored = MODULE.score_example(report, "landing", topology)
    assert scored["score"] < 100
    assert scored["dimension_scores"]["hero_utilization"] < scored["dimension_scores"]["interaction_readiness"]


def test_score_coverage_flags_gaps() -> None:
    topology = MODULE.load_yaml(Path("examples/stress-catalog/scoring/saaspo-topology.yaml"))
    baseline = {
        "summary": {"case_count": 4, "coverage_gap_count": 2},
        "cases": [
            {"score_delta": 0.0, "coverage_gap": True},
            {"score_delta": 0.0, "coverage_gap": True},
            {"score_delta": 3.0, "coverage_gap": False},
            {"score_delta": 5.0, "coverage_gap": False},
        ],
    }
    scored = MODULE.score_coverage(baseline, topology)
    assert scored["coverage_gap_count"] == 2
    assert scored["coverage_score"] < 100
