from __future__ import annotations

import json

import pytest

from browser_fixture_utils import fixture_page_url
from cassius2.cli.main import _looks_like_snapshot_path
from cassius2.cli.main import main


def test_snapshot_path_detection_prefers_json_files() -> None:
    assert _looks_like_snapshot_path("/tmp/example.snapshot.json")
    assert _looks_like_snapshot_path("relative/path/report.json")
    assert not _looks_like_snapshot_path("https://example.com")
    assert not _looks_like_snapshot_path("file:///tmp/example.html")


def test_check_cli_writes_report_version_2_for_scenarios(tmp_path) -> None:
    rules_path = tmp_path / "rules.yaml"
    rules_path.write_text(
        """version: 2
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
    scenario: open-dialog
    query:
      css: "#confirm-action"
    expect:
      - kind: fully-in-viewport
"""
    )
    report_dir = tmp_path / "report"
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
                "--report-dir",
                str(report_dir),
            ]
        )
    except RuntimeError as exc:  # pragma: no cover - depends on browser install
        pytest.skip(f"Chromium integration tests unavailable: {exc}")

    assert exit_code == 0

    report = json.loads((report_dir / "report.json").read_text())
    assert report["report_version"] == 2
    assert report["viewport_runs"][0]["scenario_runs"][0]["scenario_id"] == "open-dialog"
    assert report["rules"][0]["scenario_id"] == "open-dialog"
