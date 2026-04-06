from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


CATALOG_ROOT = Path(__file__).resolve().parents[1]
SCORING_ROOT = CATALOG_ROOT / "scoring"
BASELINE_ROOT = CATALOG_ROOT / "baselines"
REPO_ROOT = CATALOG_ROOT.parents[1]


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text())


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_governance() -> dict[str, Any]:
    data = load_yaml(SCORING_ROOT / "governance.yaml")
    if not isinstance(data, dict):
        raise ValueError("scoring governance must be a mapping")
    return data


def validate_file_hashes(governance: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for item in governance.get("protected_files", []):
        path = REPO_ROOT / str(item["path"])
        expected = str(item["sha256"])
        actual = sha256_file(path)
        if actual != expected:
            errors.append(
                f"protected scoring file changed without governance update: {item['path']} "
                f"(expected {expected}, got {actual})"
            )
    return errors


def validate_suite(governance: dict[str, Any], suite: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    required_ids = set(governance.get("required_suite_example_ids", []))
    actual_ids = {str(entry["id"]) for entry in suite}
    missing = sorted(required_ids - actual_ids)
    extra = sorted(actual_ids - required_ids)
    if missing:
        errors.append(f"required scored examples removed from suite: {', '.join(missing)}")
    if extra:
        errors.append(f"unexpected scored examples added to suite without governance update: {', '.join(extra)}")
    return errors


def validate_baseline_manifest(governance: dict[str, Any], manifest: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    required_ids = set(governance.get("required_baseline_case_ids", []))
    actual_by_id = {str(entry["id"]): entry for entry in manifest}
    missing = sorted(required_ids - set(actual_by_id))
    extra = sorted(set(actual_by_id) - required_ids)
    if missing:
        errors.append(f"required baseline cases removed from manifest: {', '.join(missing)}")
    if extra:
        errors.append(f"unexpected baseline cases added without governance update: {', '.join(extra)}")
    for case_id in sorted(required_ids & set(actual_by_id)):
        if not bool(actual_by_id[case_id].get("expect_score_drop", False)):
            errors.append(f"baseline case no longer requires a score drop: {case_id}")
    return errors


def validate_topology(governance: dict[str, Any], topology: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    invariants = governance.get("topology_invariants", {})

    expected_bands = invariants.get("exact_bands", {})
    if topology.get("bands") != expected_bands:
        errors.append("score bands changed; update governance explicitly if this is intentional")

    coverage = topology.get("coverage", {})
    coverage_rules = invariants.get("coverage", {})
    if float(coverage.get("baseline_weight", 0.0)) < float(coverage_rules.get("min_baseline_weight", 0.0)):
        errors.append("baseline coverage weight was reduced")
    if float(coverage.get("ui_weight", 1.0)) > float(coverage_rules.get("max_ui_weight", 1.0)):
        errors.append("UI quality weight was increased")
    if float(coverage.get("delta_target", 0.0)) < float(coverage_rules.get("min_delta_target", 0.0)):
        errors.append("baseline delta target was lowered")

    for advisory_kind, expected_dims in (invariants.get("min_advisory_penalties", {}) or {}).items():
        actual_dims = (topology.get("advisory_penalties", {}) or {}).get(advisory_kind, {})
        for dimension, minimum in expected_dims.items():
            if float(actual_dims.get(dimension, 0.0)) < float(minimum):
                errors.append(f"advisory penalty lowered for {advisory_kind}.{dimension}")

    for dimension, minimum in (invariants.get("min_blocking_penalties", {}) or {}).items():
        actual = float((topology.get("blocking_penalties", {}) or {}).get(dimension, 0.0))
        if actual < float(minimum):
            errors.append(f"blocking penalty lowered for {dimension}")

    return errors


def validate_scoreboard(governance: dict[str, Any], scoreboard: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    summary = scoreboard.get("summary", {})
    if int(summary.get("coverage_gap_count", 0)) != 0:
        errors.append("baseline scoreboard still has coverage gaps")

    case_map = {str(case["id"]): case for case in scoreboard.get("cases", [])}
    required_ids = set(governance.get("required_baseline_case_ids", []))
    missing = sorted(required_ids - set(case_map))
    if missing:
        errors.append(f"required baseline cases missing from scoreboard: {', '.join(missing)}")

    for case_id, minimum in (governance.get("minimum_baseline_score_deltas", {}) or {}).items():
        case = case_map.get(case_id)
        if not case:
            continue
        if bool(case.get("coverage_gap", False)):
            errors.append(f"baseline case still marked as a coverage gap: {case_id}")
        if float(case.get("score_delta", 0.0)) < float(minimum):
            errors.append(
                f"baseline score delta regressed for {case_id}: "
                f"{float(case.get('score_delta', 0.0)):.2f} < {float(minimum):.2f}"
            )
    return errors


def validate_scorecard(governance: dict[str, Any], scorecard: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    coverage_score = float(scorecard.get("summary", {}).get("coverage_score", 0.0))
    if coverage_score < float(governance.get("minimum_scoreboard_coverage_score", 0.0)):
        errors.append(
            f"coverage score regressed below governance floor: {coverage_score:.2f} < "
            f"{float(governance.get('minimum_scoreboard_coverage_score', 0.0)):.2f}"
        )
    required_ids = set(governance.get("required_suite_example_ids", []))
    actual_ids = {str(item["id"]) for item in scorecard.get("examples", [])}
    missing = sorted(required_ids - actual_ids)
    if missing:
        errors.append(f"scored examples missing from scorecard output: {', '.join(missing)}")
    return errors


def validate_changelog(governance: dict[str, Any]) -> list[str]:
    changelog = (SCORING_ROOT / "CHANGELOG.md").read_text()
    revision = int(governance.get("revision", 0))
    heading = f"## Revision {revision}"
    if heading not in changelog:
        return [f"scoring changelog is missing {heading}"]
    return []


def collect_governance_errors() -> list[str]:
    governance = load_governance()
    topology = load_yaml(SCORING_ROOT / "saaspo-topology.yaml")
    suite = load_yaml(SCORING_ROOT / "suite.yaml")
    manifest = load_yaml(BASELINE_ROOT / "manifest.yaml")
    scoreboard = json.loads((BASELINE_ROOT / "out" / "scoreboard.json").read_text())
    scorecard = json.loads((SCORING_ROOT / "out" / "scorecard.json").read_text())

    errors: list[str] = []
    errors.extend(validate_file_hashes(governance))
    errors.extend(validate_suite(governance, suite))
    errors.extend(validate_baseline_manifest(governance, manifest))
    errors.extend(validate_topology(governance, topology))
    errors.extend(validate_scoreboard(governance, scoreboard))
    errors.extend(validate_scorecard(governance, scorecard))
    errors.extend(validate_changelog(governance))
    return errors


def main() -> int:
    errors = collect_governance_errors()
    if errors:
        print("scoring governance failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("scoring governance passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
