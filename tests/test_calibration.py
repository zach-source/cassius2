from __future__ import annotations

import json
from pathlib import Path

import pytest

from cassius2.calibration import (
    build_calibration_summary,
    extract_report_signals,
    load_calibration_manifest,
    trust_metadata_for_signal,
)
from cassius2.cli.main import main
from cassius2.ir import write_snapshot
from snapshot_fixtures import sample_snapshot


def test_calibration_manifest_rejects_malformed_signal_keys(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.yaml"
    manifest_path.write_text(
        """
- id: bad
  title: Bad signal
  source_page: ./page.html
  rules: ./rules.yaml
  check:
    width: 960
    height: 800
  expected_present:
    - noisy-signal
"""
    )

    with pytest.raises(ValueError, match="invalid calibration signal key"):
        load_calibration_manifest(manifest_path)


def test_calibration_summary_computes_precision_and_recall() -> None:
    payload = build_calibration_summary(
        [
            {
                "id": "bad-case",
                "title": "Bad case",
                "actual_signals": ["advisory:hero-band-underfilled", "blocking:app-state-equals:app-state-mismatch"],
                "expected_present": ["advisory:hero-band-underfilled", "blocking:app-state-equals:app-state-mismatch"],
                "expected_absent": ["advisory:working-surface-below-fold"],
                "ok": True,
            },
            {
                "id": "clean-case",
                "title": "Clean case",
                "actual_signals": ["advisory:working-surface-below-fold"],
                "expected_present": [],
                "expected_absent": ["advisory:hero-band-underfilled", "advisory:working-surface-below-fold"],
                "ok": False,
            },
        ]
    )

    rows = {item["signal_key"]: item for item in payload["signals"]}
    assert rows["advisory:hero-band-underfilled"]["tp"] == 1
    assert rows["advisory:hero-band-underfilled"]["fp"] == 0
    assert rows["advisory:working-surface-below-fold"]["fp"] == 1
    trust = trust_metadata_for_signal(
        "advisory:hero-band-underfilled",
        {"signals": payload["signals"]},
    )
    assert trust is not None
    assert trust["trust_level"] in {"medium", "watch", "high"}


def test_extract_report_signals_reads_advisories_and_blocking_targets() -> None:
    signals = extract_report_signals(
        {
            "advisories": [{"kind": "hero-band-underfilled"}],
            "repair_targets": [{"expectation_kind": "app-state-equals", "failure_code": "app-state-mismatch"}],
        }
    )

    assert signals == {
        "advisory:hero-band-underfilled",
        "blocking:app-state-equals:app-state-mismatch",
    }


def test_calibrate_cli_writes_outputs_for_page_and_snapshot_cases(tmp_path: Path) -> None:
    page_path = tmp_path / "state-board.html"
    page_path.write_text(
        """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>State Board</title>
    <style>
      body { margin: 0; font-family: sans-serif; background: #faf7f2; }
      #board { margin: 24px; padding: 18px; border: 1px solid rgba(0,0,0,0.08); border-radius: 18px; background: white; }
    </style>
  </head>
  <body>
    <section id="board" data-cassius-surface="working"><h1>Selected card</h1></section>
    <script>
      const appState = { selected: { id: "card-2" } };
      window.__cassius = {
        version: 1,
        getState() { return appState; },
        getHints() { return { workingSurface: '[data-cassius-surface="working"]' }; }
      };
    </script>
  </body>
</html>
"""
    )
    rules_path = tmp_path / "rules.yaml"
    rules_path.write_text(
        """version: 3
rules:
  - id: selected
    description: Bridge state should expose the selected card.
    query:
      css: "#board"
    expect:
      - kind: app-state-equals
        path: selected.id
        value: card-2
"""
    )
    snapshot_path = write_snapshot(sample_snapshot(), tmp_path / "sample.snapshot.json")
    snapshot_rules = tmp_path / "snapshot-rules.yaml"
    snapshot_rules.write_text(
        """version: 3
rules:
  - id: hero-visible
    description: The hero shell should still be visible in the saved snapshot.
    query:
      css: "#hero"
    expect:
      - kind: visible
"""
    )
    manifest_path = tmp_path / "manifest.yaml"
    manifest_path.write_text(
        f"""
- id: state-clean
  title: State clean
  source_page: {page_path}
  rules: {rules_path}
  check:
    width: 960
    height: 800
  expected_absent:
    - blocking:app-state-equals:app-state-mismatch
- id: state-bad
  title: State bad
  source_page: {page_path}
  rules: {rules_path}
  check:
    width: 960
    height: 800
  variant:
    replacements:
      - old: 'selected: {{ id: "card-2" }}'
        new: 'selected: {{ id: "card-9" }}'
  expected_present:
    - blocking:app-state-equals:app-state-mismatch
- id: snapshot-clean
  title: Snapshot clean
  source_snapshot: {snapshot_path}
  rules: {snapshot_rules}
  check:
    width: 640
    height: 480
  expected_absent:
    - blocking:app-state-equals:app-state-unavailable
"""
    )

    try:
        exit_code = main(["calibrate", "--manifest", str(manifest_path), "--out", str(tmp_path / "out")])
    except RuntimeError as exc:  # pragma: no cover - depends on browser install
        pytest.skip(f"Chromium integration tests unavailable: {exc}")

    assert exit_code == 0
    calibration = json.loads((tmp_path / "out" / "calibration.json").read_text())
    case_results = json.loads((tmp_path / "out" / "case-results.json").read_text())
    assert calibration["summary"]["case_count"] == 3
    assert calibration["governance"]["ok"] is True
    assert len(case_results["cases"]) == 3
    state_bad = next(case for case in calibration["cases"] if case["id"] == "state-bad")
    assert "blocking:app-state-equals:app-state-mismatch" in state_bad["actual_signals"]
