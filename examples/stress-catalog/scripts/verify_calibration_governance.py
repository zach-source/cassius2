from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


CATALOG_ROOT = Path(__file__).resolve().parents[1]
CALIBRATION_ROOT = CATALOG_ROOT / "calibration"
REPO_ROOT = CATALOG_ROOT.parents[1]


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text())


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_governance() -> dict[str, Any]:
    payload = load_yaml(CALIBRATION_ROOT / "governance.yaml")
    if not isinstance(payload, dict):
        raise ValueError("calibration governance must be a mapping")
    return payload


def validate_file_hashes(governance: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for item in governance.get("protected_files", []):
        path = REPO_ROOT / str(item["path"])
        expected = str(item["sha256"])
        actual = sha256_file(path)
        if actual != expected:
            errors.append(
                f"protected calibration file changed without governance update: {item['path']} "
                f"(expected {expected}, got {actual})"
            )
    return errors


def validate_manifest(governance: dict[str, Any], manifest: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    required_ids = set(governance.get("required_case_ids", []))
    actual_ids = {str(item["id"]) for item in manifest}
    missing = sorted(required_ids - actual_ids)
    extra = sorted(actual_ids - required_ids)
    if missing:
        errors.append(f"required calibration cases removed from manifest: {', '.join(missing)}")
    if extra:
        errors.append(f"unexpected calibration cases added without governance update: {', '.join(extra)}")
    return errors


def validate_calibration_output(thresholds: dict[str, Any], calibration: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    surfaces = calibration.get("surfaces", {})
    for surface_name, floor in (thresholds.get("surface_floors", {}) or {}).items():
        actual = surfaces.get(surface_name, {})
        precision = float(actual.get("precision", 0.0))
        recall = float(actual.get("recall", 0.0))
        min_precision = float(floor.get("min_precision", 0.0))
        min_recall = float(floor.get("min_recall", 0.0))
        if precision < min_precision:
            errors.append(f"{surface_name} precision regressed below floor: {precision:.3f} < {min_precision:.3f}")
        if recall < min_recall:
            errors.append(f"{surface_name} recall regressed below floor: {recall:.3f} < {min_recall:.3f}")

    signal_rows = {str(item.get("signal_key")): item for item in calibration.get("signals", []) if isinstance(item, dict)}
    for signal_key, budget in (thresholds.get("signal_false_positive_budgets", {}) or {}).items():
        row = signal_rows.get(signal_key)
        if row is None:
            errors.append(f"required calibration signal missing from output: {signal_key}")
            continue
        if int(row.get("fp", 0)) > int(budget):
            errors.append(f"{signal_key} exceeded false-positive budget: {int(row.get('fp', 0))} > {int(budget)}")
    governance_payload = calibration.get("governance", {})
    if not governance_payload.get("ok", False):
        errors.extend(str(item) for item in governance_payload.get("errors", []))
    return errors


def validate_changelog(governance: dict[str, Any]) -> list[str]:
    changelog = (CALIBRATION_ROOT / "CHANGELOG.md").read_text()
    revision = int(governance.get("revision", 0))
    heading = f"## Revision {revision}"
    if heading not in changelog:
        return [f"calibration changelog is missing {heading}"]
    return []


def collect_governance_errors() -> list[str]:
    governance = load_governance()
    manifest = load_yaml(CALIBRATION_ROOT / "manifest.yaml")
    thresholds = load_yaml(CALIBRATION_ROOT / "thresholds.yaml")
    calibration = json.loads((CALIBRATION_ROOT / "out" / "calibration.json").read_text())

    errors: list[str] = []
    if not isinstance(manifest, list):
        errors.append("calibration manifest must be a list")
        return errors
    errors.extend(validate_file_hashes(governance))
    errors.extend(validate_manifest(governance, manifest))
    if not isinstance(thresholds, dict):
        errors.append("calibration thresholds must be a mapping")
    else:
        errors.extend(validate_calibration_output(thresholds, calibration))
    errors.extend(validate_changelog(governance))
    return errors


def main() -> int:
    errors = collect_governance_errors()
    if errors:
        print("calibration governance failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("calibration governance passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
