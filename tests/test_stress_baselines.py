from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


MODULE_PATH = Path(__file__).resolve().parents[1] / "examples" / "stress-catalog" / "scripts" / "score_baselines.py"
SPEC = importlib.util.spec_from_file_location("score_baselines", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def test_apply_variant_appends_css_and_replaces_markup() -> None:
    source = "<style>body { color: black; }</style><main><h1>Old</h1></main>"
    config = MODULE.VariantConfig(
        css_append="h1 { max-width: 18ch; }",
        replacements=(("<h1>Old</h1>", "<h1>New</h1>"),),
    )
    result = MODULE.apply_variant(source, config)
    assert "<h1>New</h1>" in result
    assert "h1 { max-width: 18ch; }" in result
    assert result.index("h1 { max-width: 18ch; }") < result.index("</style>")


def test_score_report_payload_penalizes_underfill_and_failures() -> None:
    clean = {
        "rules": [{"ok": True}, {"ok": True}],
        "repair_targets": [],
        "advisories": [],
        "ok": True,
    }
    noisy = {
        "rules": [{"ok": True}, {"ok": False}],
        "repair_targets": [{}],
        "advisories": [
            {
                "kind": "hero-band-underfilled",
                "observed_metrics": {"unused_right_ratio": 0.42, "content_width_ratio": 0.31},
            },
            {
                "kind": "heading-block-underfilled",
                "observed_metrics": {"max_line_width_ratio": 0.34},
            },
        ],
        "ok": False,
    }
    clean_score = MODULE.score_report_payload(clean)["score"]
    noisy_score = MODULE.score_report_payload(noisy)["score"]
    assert clean_score == 100.0
    assert noisy_score < clean_score


def test_manifest_loads_expected_cases() -> None:
    manifest = MODULE.load_manifest()
    ids = {entry["id"] for entry in manifest}
    assert "chart-dashboard-spacing" in ids
    assert "commerce-pdp-slack" in ids
