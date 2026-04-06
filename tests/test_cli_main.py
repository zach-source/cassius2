from __future__ import annotations

import json
from pathlib import Path

import pytest

from browser_fixture_utils import fixture_page_url
from cassius2.cli.main import _looks_like_snapshot_path
from cassius2.cli.main import _merge_advisories
from cassius2.cli.main import main


def test_snapshot_path_detection_prefers_json_files() -> None:
    assert _looks_like_snapshot_path("/tmp/example.snapshot.json")
    assert _looks_like_snapshot_path("relative/path/report.json")
    assert not _looks_like_snapshot_path("https://example.com")
    assert not _looks_like_snapshot_path("file:///tmp/example.html")


def test_merge_advisories_prefers_live_unused_space_geometry() -> None:
    merged = _merge_advisories(
        [
            {
                "kind": "hero-band-underfilled",
                "surface_selector": "#hero",
                "observed_metrics": {"content_width_ratio": 0.58},
                "source": "snapshot",
            }
        ],
        [
            {
                "kind": "hero-band-underfilled",
                "surface_selector": "#hero",
                "observed_metrics": {"content_width_ratio": 0.58, "unused_regions": [{"x": 420.0, "y": 48.0, "width": 280.0, "height": 120.0}]},
                "source": "live",
            }
        ],
    )

    assert len(merged) == 1
    assert merged[0]["source"] == "live"
    assert merged[0]["observed_metrics"]["unused_regions"][0]["width"] == 280.0


def test_check_cli_writes_report_version_4_and_repair_bundle(tmp_path) -> None:
    rules_path = tmp_path / "rules.yaml"
    rules_path.write_text(
        """version: 3
scenarios:
  - id: open-dialog
    steps:
      - kind: click
        query:
          css: "#open-dialog"
      - kind: wait-for
        query:
          css: "#confirm-action"
        state: visible
        timeout_ms: 1000
rules:
  - id: confirm-visible
    description: Confirm action should be reachable after the dialog opens.
    scenario: open-dialog
    query:
      css: "#confirm-action"
    expect:
      - kind: reachable
"""
    )
    out_dir = tmp_path / "report"
    try:
        exit_code = main(
            [
                "check",
                fixture_page_url("modal-dialog.html"),
                "--rules",
                str(rules_path),
                "--scenario",
                "open-dialog",
                "--width",
                "520",
                "--height",
                "420",
                "--wait-until",
                "load",
                "--out-dir",
                str(out_dir),
            ]
        )
    except RuntimeError as exc:  # pragma: no cover - depends on browser install
        pytest.skip(f"Chromium integration tests unavailable: {exc}")

    assert exit_code == 0

    report = json.loads((out_dir / "report.json").read_text())
    bundle = json.loads((out_dir / "repair-bundle.json").read_text())
    prompt = (out_dir / "repair-prompt.md").read_text()
    assert report["report_version"] == 4
    assert report["viewport_runs"][0]["scenario_runs"][0]["scenario_id"] == "open-dialog"
    assert report["viewport_runs"][0]["scenario_runs"][0]["scenario_traces"]["live"]["completed"] is True
    assert report["viewport_runs"][0]["scenario_runs"][0]["instrumentation"]["state_available"] is False
    assert report["rules"][0]["scenario_id"] == "open-dialog"
    assert "advisories" in report
    assert bundle["bundle_version"] == 2
    assert bundle["target_count"] == 0
    assert "cassius2 Repair Prompt" in prompt


def test_check_cli_writes_repair_targets_with_artifacts_for_failures(tmp_path) -> None:
    rules_path = tmp_path / "rules.yaml"
    rules_path.write_text(
        """version: 3
rules:
  - id: hidden-confirm-unreachable
    description: Hidden confirm action should produce a reachable failure without opening the dialog.
    query:
      css: "#confirm-action"
    expect:
      - kind: reachable
"""
    )
    out_dir = tmp_path / "report"
    try:
        exit_code = main(
            [
                "check",
                fixture_page_url("modal-dialog.html"),
                "--rules",
                str(rules_path),
                "--width",
                "520",
                "--height",
                "420",
                "--wait-until",
                "load",
                "--out-dir",
                str(out_dir),
            ]
        )
    except RuntimeError as exc:  # pragma: no cover - depends on browser install
        pytest.skip(f"Chromium integration tests unavailable: {exc}")

    assert exit_code == 1

    report = json.loads((out_dir / "report.json").read_text())
    bundle = json.loads((out_dir / "repair-bundle.json").read_text())
    assert report["repair_targets"]
    target = report["repair_targets"][0]
    assert target["failure_code"] == "not-reachable"
    assert target["priority"] == 1
    assert target["diagnostics"]["root_cause_kind"] == "reachability-hidden-or-disabled"
    assert target["diagnostics"]["suspect_nodes"][0]["selector"] == "#confirm-action"
    assert target["artifact_paths"]
    assert Path(target["artifact_paths"][0]).exists()
    assert target["witness_nodes"][0]["dom_excerpt"]["node"]["tag"] == "button"
    assert "display" in target["witness_nodes"][0]["style_excerpt"]
    assert bundle["target_count"] == 1


def test_check_cli_records_scenario_trace_for_failed_steps(tmp_path) -> None:
    (tmp_path / "pyproject.toml").write_text("[project]\nname='tmp'\n")
    app_file = tmp_path / "src" / "app.ts"
    app_file.parent.mkdir()
    app_file.write_text(
        'document.querySelector("#open-dialog");\n'
        'document.querySelector("#confirm-action");\n'
    )
    rules_path = tmp_path / "rules.yaml"
    rules_path.write_text(
        """version: 3
scenarios:
  - id: wait-without-open
    steps:
      - kind: wait-for
        query:
          css: "#confirm-action"
        state: visible
        timeout_ms: 120
rules:
  - id: confirm-after-open
    description: Confirm action should become reachable after the scenario completes.
    scenario: wait-without-open
    query:
      css: "#confirm-action"
    expect:
      - kind: reachable
"""
    )
    out_dir = tmp_path / "report"
    try:
        exit_code = main(
            [
                "check",
                fixture_page_url("modal-dialog.html"),
                "--rules",
                str(rules_path),
                "--scenario",
                "wait-without-open",
                "--width",
                "520",
                "--height",
                "420",
                "--wait-until",
                "load",
                "--out-dir",
                str(out_dir),
            ]
        )
    except RuntimeError as exc:  # pragma: no cover - depends on browser install
        pytest.skip(f"Chromium integration tests unavailable: {exc}")

    assert exit_code == 1

    report = json.loads((out_dir / "report.json").read_text())
    bundle = json.loads((out_dir / "repair-bundle.json").read_text())
    prompt = (out_dir / "repair-prompt.md").read_text()

    scenario_run = report["viewport_runs"][0]["scenario_runs"][0]
    assert scenario_run["scenario_error"]
    assert scenario_run["scenario_traces"]["live"]["completed"] is False
    assert scenario_run["first_failed_step"]["kind"] == "wait-for"
    assert scenario_run["first_failed_step"]["target_selector"] == "#confirm-action"

    target = bundle["repair_targets"][0]
    assert target["failure_code"] == "scenario-step-failed"
    assert target["first_failed_step"]["matched_selectors_before"] == ["#confirm-action"]
    assert target["scenario_trace"]["failed_step_kind"] == "wait-for"
    assert target["scenario_timeline"][0]["summary"].startswith("step 1: wait-for on #confirm-action")
    assert target["scenario_file_candidates"][0] == str(app_file)
    assert "#confirm-action" in target["diagnostics"]["repo_blame_candidates"]
    assert "Scenario files:" in prompt
    assert "Scenario divergence: step 1 (`wait-for`)" in prompt
