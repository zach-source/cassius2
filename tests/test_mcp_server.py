from __future__ import annotations

import json
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from browser_fixture_utils import fixture_page_url
from cassius2.ir import write_snapshot
from cassius2.mcp.server import RunIndex, build_mcp_server
from snapshot_fixtures import sample_snapshot


def _parse_tool_payload(result: object) -> dict:
    if isinstance(result, tuple):
        assert len(result) == 2
        structured = result[1]
        assert isinstance(structured, dict)
        return structured
    assert isinstance(result, list)
    assert len(result) == 1
    payload = getattr(result[0], "text", None)
    assert isinstance(payload, str)
    return json.loads(payload)


def _read_resource_payload(items: list[object]) -> str:
    assert len(items) == 1
    payload = getattr(items[0], "content", None)
    assert isinstance(payload, str)
    return payload


@pytest.mark.asyncio
async def test_mcp_server_registers_tools_and_resources() -> None:
    server = build_mcp_server(project_root=Path.cwd())

    tool_names = {tool.name for tool in await server.mcp.list_tools()}
    resource_uris = {str(resource.uri) for resource in await server.mcp.list_resources()}
    resource_templates = {
        template.uriTemplate for template in await server.mcp.list_resource_templates()
    }

    assert tool_names == {
        "capture",
        "inspect",
        "check",
        "synthesize",
        "compare",
        "calibrate",
    }
    assert "cassius2://latest/check/report.json" in resource_uris
    assert "cassius2://project/scoring/scorecard.json" in resource_uris
    assert "cassius2://runs/{run_id}/check/report.json" in resource_templates
    assert "cassius2://runs/{run_id}/compare/delta.md" in resource_templates

    app = server.build_http_app()
    with TestClient(app) as client:
        response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["ok"] is True


@pytest.mark.asyncio
async def test_mcp_check_tool_exposes_latest_and_run_resources(tmp_path: Path) -> None:
    server = build_mcp_server(project_root=Path.cwd())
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

    try:
        result = _parse_tool_payload(
            await server.mcp.call_tool(
                "check",
                {
                    "url": fixture_page_url("modal-dialog.html"),
                    "rules": str(rules_path),
                    "scenario": "open-dialog",
                    "width": 520,
                    "height": 420,
                    "wait_until": "load",
                    "out_dir": str(tmp_path / "report"),
                },
            )
        )
    except RuntimeError as exc:  # pragma: no cover - depends on browser install
        pytest.skip(f"Chromium integration tests unavailable: {exc}")

    assert result["ok"] is True

    latest_report = json.loads(
        _read_resource_payload(await server.mcp.read_resource("cassius2://latest/check/report.json"))
    )
    latest_bundle = json.loads(
        _read_resource_payload(
            await server.mcp.read_resource("cassius2://latest/check/repair-bundle.json")
        )
    )
    run_report = json.loads(
        _read_resource_payload(
            await server.mcp.read_resource(
                f"cassius2://runs/{result['run_id']}/check/report.json"
            )
        )
    )

    assert latest_report["report_version"] == 4
    assert latest_bundle["bundle_version"] == 2
    assert latest_bundle["target_count"] == 0
    assert run_report["report_version"] == latest_report["report_version"]


@pytest.mark.asyncio
async def test_mcp_capture_inspect_synthesize_compare_and_calibrate_tools(tmp_path: Path) -> None:
    server = build_mcp_server(project_root=Path.cwd())

    try:
        capture = _parse_tool_payload(
            await server.mcp.call_tool(
                "capture",
                {
                    "url": fixture_page_url("modal-dialog.html"),
                    "out": str(tmp_path / "capture.snapshot.json"),
                    "width": 520,
                    "height": 420,
                    "wait_until": "load",
                },
            )
        )
    except RuntimeError as exc:  # pragma: no cover - depends on browser install
        pytest.skip(f"Chromium integration tests unavailable: {exc}")

    assert Path(capture["snapshot_path"]).exists()

    inspect = _parse_tool_payload(
        await server.mcp.call_tool(
            "inspect",
            {
                "source": capture["snapshot_path"],
                "json_out": str(tmp_path / "inspect.json"),
            },
        )
    )
    assert Path(inspect["json_path"]).exists()
    assert inspect["summary"]["node_count"] >= 1

    synthesize = _parse_tool_payload(
        await server.mcp.call_tool(
            "synthesize",
            {
                "source": capture["snapshot_path"],
                "out": str(tmp_path / "generated.rules.yaml"),
                "report_out": str(tmp_path / "synthesis.json"),
            },
        )
    )
    assert Path(synthesize["rules_path"]).exists()
    assert Path(synthesize["report_path"]).exists()

    before_dir = tmp_path / "before"
    after_dir = tmp_path / "after"
    before_dir.mkdir()
    after_dir.mkdir()
    (before_dir / "report.json").write_text(
        json.dumps(
            {
                "report_version": 4,
                "ok": False,
                "repair_targets": [
                    {
                        "scenario_id": "initial",
                        "rule_id": "cta-visible",
                        "failure_code": "query-empty",
                        "primary_selector": "#cta",
                        "priority": 1,
                    }
                ],
                "advisories": [{"kind": "chrome-overweight", "surface_selector": "#shell"}],
            }
        )
    )
    (after_dir / "report.json").write_text(
        json.dumps({"report_version": 4, "ok": True, "repair_targets": [], "advisories": []})
    )

    compare = _parse_tool_payload(
        await server.mcp.call_tool(
            "compare",
            {
                "before": str(before_dir),
                "after": str(after_dir),
                "out": str(tmp_path / "delta"),
            },
        )
    )
    assert compare["summary"]["resolved_target_count"] == 1
    assert Path(compare["delta_path"]).exists()

    state_page = tmp_path / "state-board.html"
    state_page.write_text(
        """<!doctype html>
<html lang="en">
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
    rules_path = tmp_path / "state-rules.yaml"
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
  source_page: {state_page}
  rules: {rules_path}
  check:
    width: 960
    height: 800
  expected_absent:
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

    calibrate = _parse_tool_payload(
        await server.mcp.call_tool(
            "calibrate",
            {
                "manifest": str(manifest_path),
                "out": str(tmp_path / "calibration"),
            },
        )
    )
    assert calibrate["governance"]["ok"] is True
    assert Path(calibrate["calibration_path"]).exists()
    latest_calibration = json.loads(
        _read_resource_payload(
            await server.mcp.read_resource("cassius2://latest/calibrate/calibration.json")
        )
    )
    assert latest_calibration["summary"]["case_count"] == 2


@pytest.mark.asyncio
async def test_mcp_latest_resource_errors_when_no_run_exists() -> None:
    server = build_mcp_server(project_root=Path.cwd())

    with pytest.raises(Exception):
        await server.mcp.read_resource("cassius2://latest/check/report.json")


def test_run_index_is_session_aware(tmp_path: Path) -> None:
    index = RunIndex(project_root=tmp_path)
    report_a = tmp_path / "a.json"
    report_b = tmp_path / "b.json"
    report_a.write_text("{}")
    report_b.write_text("{}")

    first = index.register(
        tool_kind="check",
        source="a",
        session_id="session-a",
        artifacts={"report.json": str(report_a)},
    )
    second = index.register(
        tool_kind="check",
        source="b",
        session_id="session-b",
        artifacts={"report.json": str(report_b)},
    )

    assert index.latest_run_id(session_id="session-a", tool_kind="check") == first.run_id
    assert index.latest_run_id(session_id="session-b", tool_kind="check") == second.run_id
    assert index.latest_run_id(session_id=None, tool_kind="check") == second.run_id
