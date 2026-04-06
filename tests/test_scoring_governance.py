from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "examples"
    / "stress-catalog"
    / "scripts"
    / "verify_scoring_governance.py"
)
SPEC = importlib.util.spec_from_file_location("verify_scoring_governance", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def test_scoring_governance_passes_for_current_repo() -> None:
    assert MODULE.collect_governance_errors() == []


def test_validate_topology_flags_softened_penalties() -> None:
    governance = MODULE.load_governance()
    topology = MODULE.load_yaml(Path("examples/stress-catalog/scoring/saaspo-topology.yaml"))
    topology["coverage"]["baseline_weight"] = 0.10
    topology["coverage"]["ui_weight"] = 0.90
    topology["advisory_penalties"]["hero-band-underfilled"]["hero_utilization"] = 6
    errors = MODULE.validate_topology(governance, topology)
    assert any("baseline coverage weight was reduced" in error for error in errors)
    assert any("UI quality weight was increased" in error for error in errors)
    assert any("advisory penalty lowered for hero-band-underfilled.hero_utilization" in error for error in errors)
