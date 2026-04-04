from __future__ import annotations

import json

from cassius2.ir import (
    SNAPSHOT_SCHEMA,
    SNAPSHOT_VERSION,
    inspect_snapshot,
    load_snapshot,
    snapshot_from_dict,
    snapshot_to_dict,
    write_snapshot,
)
from snapshot_fixtures import sample_snapshot


def test_snapshot_codec_round_trips(tmp_path) -> None:
    snapshot = sample_snapshot()

    payload = snapshot_to_dict(snapshot)
    restored = snapshot_from_dict(payload)

    assert payload["schema"] == SNAPSHOT_SCHEMA
    assert payload["version"] == SNAPSHOT_VERSION
    assert restored.metadata == snapshot.metadata
    assert [node.id for node in restored.all_nodes] == [node.id for node in snapshot.all_nodes]
    assert restored.root is not None
    assert restored.root.children[0].children[0].attributes["id"] == "cta"

    path = write_snapshot(snapshot, tmp_path / "snapshot.json")
    loaded = load_snapshot(path)
    assert [node.node_name for node in loaded.document_roots] == ["html"]
    assert loaded.nodes_by_backend_id[102].ax is not None
    assert loaded.nodes_by_backend_id[102].ax.name == "Get Started"


def test_inspect_snapshot_summary_is_stable() -> None:
    summary = inspect_snapshot(sample_snapshot())

    assert summary == {
        "schema": SNAPSHOT_SCHEMA,
        "version": SNAPSHOT_VERSION,
        "url": "https://example.test",
        "title": "Example",
        "document_count": 1,
        "node_count": 5,
        "laid_out_node_count": 5,
        "ax_node_count": 2,
        "clickable_node_count": 0,
        "viewport": {
            "width": 200,
            "height": 120,
            "device_scale_factor": 1.0,
        },
    }


def test_snapshot_file_is_json(tmp_path) -> None:
    path = write_snapshot(sample_snapshot(), tmp_path / "snapshot.json")
    payload = json.loads(path.read_text())

    assert payload["schema"] == SNAPSHOT_SCHEMA
    assert payload["document_roots"][0]["children"][0]["children"][1]["attributes"]["id"] == "secondary"
