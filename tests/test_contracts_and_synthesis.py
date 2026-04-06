from __future__ import annotations

import json
from pathlib import Path

import pytest

from browser_fixture_utils import fixture_page_path, fixture_page_url
from cassius2.cli.main import main
from cassius2.design import load_design_config
from cassius2.ir import write_snapshot
from cassius2.ir.model import AccessibilityNode, LayoutBox, LayoutNode, NodeRef, PageMetadata, PageSnapshot, Rect
from cassius2.props import contract_to_payload, load_ruleset, ruleset_to_payload
from cassius2.synthesis import synthesize_from_snapshot


def test_load_ruleset_expands_imported_component_contracts(tmp_path: Path) -> None:
    contract_path = tmp_path / "summary-card.cassius-component.yaml"
    contract_path.write_text(
        """version: 3
component_id: summary-card
root:
  css: ".summary-card"
rules:
  - id: title-visible
    description: Summary cards should expose a visible label.
    query:
      css: ".summary-label"
    expect:
      - kind: visible
"""
    )
    rules_path = tmp_path / "page.rules.yaml"
    rules_path.write_text(
        """version: 3
imports:
  - path: ./summary-card.cassius-component.yaml
rules:
  - id: shell-visible
    description: Shell should be visible.
    query:
      css: "#shell"
    expect:
      - kind: visible
"""
    )

    ruleset = load_ruleset(rules_path)

    assert len(ruleset.rules) == 2
    imported = next(rule for rule in ruleset.rules if rule.rule_id == "title-visible")
    assert imported.origin == "contract"
    assert imported.component_id == "summary-card"
    assert imported.contract_path == str(contract_path.resolve())
    assert imported.component is not None
    assert imported.root_query is not None
    assert ruleset.source_path == str(rules_path.resolve())


def test_design_config_supports_component_overrides(tmp_path: Path) -> None:
    config_path = tmp_path / "cassius.design.yaml"
    config_path.write_text(
        """spacing_scale: [4, 8, 12, 16, 24, 32]
typography_ramp: [12, 14, 16, 20, 28, 40]
reading_measure_max_ratio: 0.62
min_hit_width: 44
min_hit_height: 44
radius_tokens: [0, 8, 16, 999]
component_overrides:
  hero:
    reading_measure_max_ratio: 0.52
    spacing_scale: [8, 16, 24, 32, 48]
"""
    )

    config = load_design_config(config_path)
    hero = config.for_component("hero")

    assert config.reading_measure_max_ratio == 0.62
    assert hero.reading_measure_max_ratio == 0.52
    assert hero.spacing_scale == (8.0, 16.0, 24.0, 32.0, 48.0)
    assert hero.typography_ramp == config.typography_ramp


def test_synthesize_cli_writes_generated_rules_and_contract_seed(tmp_path: Path) -> None:
    snapshot_path = tmp_path / "repeated.snapshot.json"
    write_snapshot(_repeated_component_snapshot(), snapshot_path)

    out_rules = tmp_path / "generated.rules.yaml"
    contracts_out = tmp_path / "contracts"
    report_out = tmp_path / "synthesis.json"

    exit_code = main(
        [
            "synthesize",
            str(snapshot_path),
            "--out",
            str(out_rules),
            "--contracts-out",
            str(contracts_out),
            "--report-out",
            str(report_out),
        ]
    )

    assert exit_code == 0
    assert out_rules.exists()
    generated_contracts = sorted(contracts_out.glob("*.cassius-component.yaml"))
    assert generated_contracts
    report = json.loads(report_out.read_text())
    assert report["generated_contract_count"] >= 1
    rules_payload = out_rules.read_text()
    assert "working-surface-visible" in rules_payload
    assert "component_id:" in generated_contracts[0].read_text()


def test_checked_in_synthesis_fixtures_match_current_generator() -> None:
    result = synthesize_from_snapshot(_repeated_component_snapshot(), source="tests-fixture")
    fixture_root = Path(__file__).parent / "fixtures" / "generated"
    expected_rules = (fixture_root / "repeated-board.rules.yaml").read_text()
    expected_contract = (fixture_root / "summary-card.cassius-component.yaml").read_text()

    import yaml

    actual_rules = yaml.safe_dump(ruleset_to_payload(result.ruleset), sort_keys=False)
    actual_contract = yaml.safe_dump(contract_to_payload(result.contracts[0]), sort_keys=False)

    assert yaml.safe_load(actual_rules) == yaml.safe_load(expected_rules)
    assert yaml.safe_load(actual_contract) == yaml.safe_load(expected_contract)


def test_compare_cli_writes_delta_files(tmp_path: Path) -> None:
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
        json.dumps(
            {
                "report_version": 4,
                "ok": True,
                "repair_targets": [],
                "advisories": [],
            }
        )
    )
    out_dir = tmp_path / "delta"

    exit_code = main(["compare", "--before", str(before_dir), "--after", str(after_dir), "--out", str(out_dir)])

    assert exit_code == 0
    delta = json.loads((out_dir / "delta.json").read_text())
    markdown = (out_dir / "delta.md").read_text()
    assert delta["summary"]["resolved_target_count"] == 1
    assert delta["summary"]["resolved_advisory_count"] == 1
    assert "Resolved Blocking Targets" in markdown


def test_check_cli_can_run_component_contract_hosts_without_positional_url(tmp_path: Path) -> None:
    fixture_path = fixture_page_path("modal-dialog.html")
    contract_path = tmp_path / "dialog.cassius-component.yaml"
    contract_path.write_text(
        f"""version: 3
component_id: dialog-primary
root:
  css: "body"
hosts:
  - id: modal-host
    path: "{fixture_path}"
rules:
  - id: dialog-trigger-visible
    description: The dialog trigger should remain visible.
    query:
      css: "#open-dialog"
    expect:
      - kind: visible
"""
    )

    out_dir = tmp_path / "contract-check"
    try:
        exit_code = main(
            [
                "check",
                "--rules",
                str(contract_path),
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
    assert report["viewport_runs"][0]["host_id"] == "modal-host"
    assert report["viewport_runs"][0]["source_kind"] == "contract"
    assert report["rules"][0]["host_id"] == "modal-host"


def test_check_cli_replay_manifest_reruns_same_inputs(tmp_path: Path) -> None:
    rules_path = tmp_path / "rules.yaml"
    rules_path.write_text(
        """version: 3
rules:
  - id: shell-visible
    description: The dialog shell should stay visible.
    query:
      css: "#open-dialog"
    expect:
      - kind: visible
"""
    )
    first_out = tmp_path / "first"
    second_out = tmp_path / "second"
    try:
        first_exit = main(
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
                str(first_out),
            ]
        )
        second_exit = main(
            [
                "check",
                "--replay-manifest",
                str(first_out / "run-manifest.json"),
                "--out-dir",
                str(second_out),
            ]
        )
    except RuntimeError as exc:  # pragma: no cover - depends on browser install
        pytest.skip(f"Chromium integration tests unavailable: {exc}")

    assert first_exit == 0
    assert second_exit == 0
    first_report = json.loads((first_out / "report.json").read_text())
    second_report = json.loads((second_out / "report.json").read_text())
    second_manifest = json.loads((second_out / "run-manifest.json").read_text())
    assert first_report["rules"] == second_report["rules"]
    assert second_manifest["replayed_from"] == str((first_out / "run-manifest.json").resolve())


def _repeated_component_snapshot() -> PageSnapshot:
    root = _node(0, "html", bounds=Rect(0, 0, 960, 720), attrs={"id": "shell"}, styles={"display": "block"})
    board = _node(
        1,
        "main",
        bounds=Rect(40, 80, 880, 520),
        attrs={"id": "board"},
        styles={"display": "grid", "grid-template-columns": "repeat(3, 1fr)"},
    )
    cta = _node(
        2,
        "button",
        bounds=Rect(40, 24, 160, 44),
        attrs={"id": "primary-cta", "class": "primary"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        ax=AccessibilityNode(role="button", name="Create board"),
        layout_text="Create board",
    )
    cards = [_card_node(3, 40, "card-one", "First card"), _card_node(5, 336, "card-two", "Second card"), _card_node(7, 632, "card-three", "Third card")]
    root.children.extend([cta, board])
    for card in cards:
        board.children.append(card)
    all_nodes = [root, cta, board]
    for card in cards:
        all_nodes.extend(card.walk())
    nodes_by_backend_id = {node.ref.backend_node_id: node for node in all_nodes if node.ref.backend_node_id is not None}
    return PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/repeated",
            title="Repeated Board",
            viewport_width=960,
            viewport_height=720,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=all_nodes,
        nodes_by_backend_id=nodes_by_backend_id,
    )


def _card_node(start_index: int, x: int, node_id: str, title: str) -> LayoutNode:
    card = _node(
        start_index,
        "article",
        bounds=Rect(x, 120, 248, 180),
        attrs={"id": node_id, "class": "summary-card"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
    )
    title_node = _node(
        start_index + 1,
        "h3",
        bounds=Rect(x + 20, 144, 180, 28),
        attrs={"class": "summary-title", "data-testid": "summary-title"},
        styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": "24px"},
        layout_text=title,
    )
    body_node = _node(
        start_index + 2,
        "p",
        bounds=Rect(x + 20, 184, 180, 48),
        attrs={"class": "summary-copy"},
        styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": "16px"},
        layout_text=f"{title} summary copy that spans multiple words for synthesis.",
    )
    card.children.extend([title_node, body_node])
    return card


def _node(
    index: int,
    node_name: str,
    *,
    bounds: Rect,
    attrs: dict[str, str] | None = None,
    styles: dict[str, str] | None = None,
    ax: AccessibilityNode | None = None,
    layout_text: str | None = None,
) -> LayoutNode:
    return LayoutNode(
        ref=NodeRef(document_index=0, node_index=index, backend_node_id=1000 + index, frame_id="main"),
        node_type=1,
        node_name=node_name,
        node_value="",
        attributes=attrs or {},
        styles=styles or {},
        layout=LayoutBox(bounds=bounds, layout_text=layout_text),
        ax=ax,
    )
