from __future__ import annotations

import importlib.util
from pathlib import Path


def test_calibration_governance_passes() -> None:
    script_path = Path(__file__).resolve().parents[1] / "examples" / "stress-catalog" / "scripts" / "verify_calibration_governance.py"
    spec = importlib.util.spec_from_file_location("verify_calibration_governance", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert module.collect_governance_errors() == []
