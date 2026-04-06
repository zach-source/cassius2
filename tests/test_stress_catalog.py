from __future__ import annotations

import json
from pathlib import Path

import yaml

from cassius2.props import parse_ruleset


REPO_ROOT = Path(__file__).resolve().parents[1]
CATALOG_ROOT = REPO_ROOT / "examples" / "stress-catalog"


def test_stress_catalog_manifest_is_complete_and_unique() -> None:
    manifest = json.loads((CATALOG_ROOT / "manifest.json").read_text())

    assert len(manifest) == 10
    assert len({entry["id"] for entry in manifest}) == 10
    assert len({entry["backend_flavor"] for entry in manifest}) == 10


def test_stress_catalog_pages_and_rules_exist_and_parse() -> None:
    manifest = json.loads((CATALOG_ROOT / "manifest.json").read_text())

    for entry in manifest:
        page = CATALOG_ROOT / entry["page"]
        rules = CATALOG_ROOT / entry["rules"]
        assert page.exists(), entry["id"]
        assert rules.exists(), entry["id"]

        parsed = yaml.safe_load(rules.read_text())
        ruleset = parse_ruleset(parsed)
        assert ruleset.rules, entry["id"]
        assert all(rule.description for rule in ruleset.rules), entry["id"]
