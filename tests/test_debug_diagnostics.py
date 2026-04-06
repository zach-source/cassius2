from __future__ import annotations

from dataclasses import asdict

from cassius2.debug.diagnostics import build_failure_diagnostics
from cassius2.debug.repair import build_repair_bundle
from cassius2.debug.repair import build_repair_prompt
from cassius2.debug.repair import build_v4_report
from cassius2.ir.model import AccessibilityNode, LayoutBox, LayoutNode, NodeRef, PageMetadata, PageSnapshot, Rect, TextBox
from cassius2.props import PropertyChecker, parse_ruleset
from snapshot_fixtures import sample_snapshot


def test_overflow_clipping_failure_classifies_with_suspect_selector() -> None:
    checker = PropertyChecker(sample_snapshot())
    ruleset = parse_ruleset(
        {
            "version": 1,
            "rules": [
                {
                    "id": "cta-visible",
                    "query": {"css": "#cta"},
                    "expect": [{"kind": "visible", "full": True}],
                }
            ],
        }
    )
    result = checker.evaluate_rule(ruleset.rules[0])

    diagnostics = build_failure_diagnostics(asdict(result), asdict(result.failures[0]))

    assert diagnostics["root_cause_kind"] == "overflow-ancestor-clipping"
    assert diagnostics["suspect_nodes"][0]["selector"] == "#hero"
    assert diagnostics["repo_blame_candidates"][0] == "#hero"


def test_classifier_handles_stubbed_root_cause_variants() -> None:
    base_rule = {
        "rule_id": "stub-rule",
        "matched_selectors": ["#target"],
        "query": {"css": "#target"},
    }
    witness = {
        "selector": "#target",
        "node_id": "d0:n2",
        "text": "Target",
        "style_excerpt": {"position": "absolute", "min-width": "480px", "white-space": "nowrap"},
        "dom_excerpt": {
            "node": {"attributes": {"id": "target", "class": "target card"}, "tag": "div"},
            "ancestors": [
                {
                    "selector": ".row",
                    "node_id": "d0:n1",
                    "style_excerpt": {"display": "flex", "flex-wrap": "nowrap"},
                    "dom_excerpt": {"attributes": {"class": "row"}},
                }
            ],
        },
        "clipping_ancestor": None,
    }

    flex = build_failure_diagnostics(
        base_rule,
        {
            "code": "horizontal-overflow",
            "viewport_width": 320,
            "witness_nodes": [witness],
            "observed_facts": {},
            "debug_scope": ["layout"],
        },
    )
    assert flex["root_cause_kind"] == "flex-nowrap-squeeze"

    grid = build_failure_diagnostics(
        base_rule,
        {
            "code": "horizontal-overflow",
            "viewport_width": 320,
            "witness_nodes": [
                {
                    **witness,
                    "style_excerpt": {},
                    "dom_excerpt": {
                        **witness["dom_excerpt"],
                        "ancestors": [
                            {
                                "selector": ".grid",
                                "node_id": "d0:n1",
                                "style_excerpt": {"display": "grid", "grid-template-columns": "120px 120px"},
                                "dom_excerpt": {"attributes": {"class": "grid"}},
                            }
                        ],
                    },
                }
            ],
            "observed_facts": {},
            "debug_scope": ["layout"],
        },
    )
    assert grid["root_cause_kind"] == "grid-track-squeeze"

    absolute = build_failure_diagnostics(
        base_rule,
        {
            "code": "visible-overlap",
            "viewport_width": 320,
            "witness_nodes": [witness],
            "observed_facts": {},
            "debug_scope": ["layout"],
        },
    )
    assert absolute["root_cause_kind"] == "absolute-position-escape"

    intrinsic = build_failure_diagnostics(
        {**base_rule, "matched_selectors": []},
        {
            "code": "horizontal-overflow",
            "viewport_width": 320,
            "witness_nodes": [
                {
                    **witness,
                    "style_excerpt": {"min-width": "480px", "white-space": "nowrap"},
                    "dom_excerpt": {"node": {"attributes": {"id": "target"}}, "ancestors": []},
                }
            ],
            "observed_facts": {},
            "debug_scope": ["layout"],
        },
    )
    assert intrinsic["root_cause_kind"] == "intrinsic-width-overflow"

    reach_hidden = build_failure_diagnostics(
        base_rule,
        {
            "code": "not-reachable",
            "viewport_width": 320,
            "witness_nodes": [
                {
                    **witness,
                    "style_excerpt": {"display": "none"},
                    "dom_excerpt": {"node": {"attributes": {"id": "target"}}, "ancestors": []},
                }
            ],
            "observed_facts": {"visible": False, "disabled": False},
            "debug_scope": ["scroll-reachability"],
        },
    )
    assert reach_hidden["root_cause_kind"] == "reachability-hidden-or-disabled"

    reach_offscreen = build_failure_diagnostics(
        base_rule,
        {
            "code": "not-reachable",
            "viewport_width": 320,
            "witness_nodes": [witness],
            "nearest_clipping_ancestor": {
                "selector": "#scroller",
                "node_id": "d0:n9",
                "style_excerpt": {"overflow-x": "auto"},
                "dom_excerpt": {"attributes": {"id": "scroller"}},
            },
            "observed_facts": {"visible": True, "disabled": False, "intersects_viewport": False},
            "debug_scope": ["scroll-reachability"],
        },
    )
    assert reach_offscreen["root_cause_kind"] == "scroll-container-offscreen"

    focus = build_failure_diagnostics(
        base_rule,
        {
            "code": "focus-sequence",
            "viewport_width": 320,
            "witness_nodes": [witness],
            "observed_facts": {"actual": ["a"]},
            "debug_scope": ["focus"],
        },
    )
    assert focus["root_cause_kind"] == "focus-order-dom-mismatch"


def test_build_v4_report_orders_priorities_and_exposes_diagnostics(tmp_path) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    (repo_root / "pyproject.toml").write_text("[project]\nname='tmp'\n")
    ui_file = repo_root / "src" / "app.css"
    ui_file.parent.mkdir()
    ui_file.write_text("#target-a { min-width: 420px; }\n")
    ruleset_path = repo_root / "rules.yaml"
    ruleset_path.write_text("version: 3\nrules: []\n")
    viewport_reports = [
        {
            "viewport": {"width": 360, "height": 320},
            "ok": False,
            "scenario_runs": [
                {
                    "scenario_id": "initial",
                    "description": None,
                    "ok": False,
                    "url": "https://example.test",
                    "title": "Example",
                    "advisories": [],
                    "rule_results": [
                        {
                            "rule_id": "overflow-a",
                            "description": "A",
                            "evaluation_mode": "snapshot",
                            "ok": False,
                            "matched_selectors": ["#target-a"],
                            "query": {"css": "#target-a"},
                            "failures": [
                                {
                                    "code": "horizontal-overflow",
                                    "critique": "A",
                                    "debug_scope": ["layout"],
                                    "observed_facts": {},
                                    "expected_facts": {},
                                    "witness_nodes": [
                                        {
                                            "selector": "#target-a",
                                            "node_id": "d0:n1",
                                            "text": "Target A",
                                            "style_excerpt": {"min-width": "420px", "white-space": "nowrap"},
                                            "dom_excerpt": {"node": {"attributes": {"id": "target-a"}}, "ancestors": []},
                                        }
                                    ],
                                    "details": {"artifact_path": "/tmp/a.png"},
                                }
                            ],
                        },
                        {
                            "rule_id": "focus-b",
                            "description": "B",
                            "evaluation_mode": "live",
                            "ok": False,
                            "matched_selectors": ["#target-b"],
                            "query": {"css": "#target-b"},
                            "failures": [
                                {
                                    "code": "focus-sequence",
                                    "critique": "B",
                                    "debug_scope": ["focus"],
                                    "observed_facts": {},
                                    "expected_facts": {},
                                    "witness_nodes": [
                                        {
                                            "selector": "#target-b",
                                            "node_id": "d0:n2",
                                            "text": "Target B",
                                            "style_excerpt": {},
                                            "dom_excerpt": {"node": {"attributes": {"id": "target-b"}}, "ancestors": []},
                                        }
                                    ],
                                    "details": {"artifact_path": "/tmp/b.png"},
                                }
                            ],
                        },
                    ],
                }
            ],
        }
    ]

    report = build_v4_report(ruleset_path=str(ruleset_path), out_dir="/tmp/out", viewport_reports=viewport_reports)

    assert report["report_version"] == 4
    assert report["repair_targets"][0]["priority"] == 1
    assert report["repair_targets"][0]["diagnostics"]["root_cause_kind"] != "unknown"
    overflow_target = next(target for target in report["repair_targets"] if target["rule_id"] == "overflow-a")
    assert overflow_target["repo_file_candidates"][0] == str(ui_file)


def test_build_v4_report_includes_scenario_timeline_and_scenario_file_candidates(tmp_path) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    (repo_root / "pyproject.toml").write_text("[project]\nname='tmp'\n")
    logic_file = repo_root / "src" / "app.ts"
    logic_file.parent.mkdir()
    logic_file.write_text(
        'document.querySelector("#confirm-action");\n'
        'document.querySelector("#open-dialog");\n'
    )
    ruleset_path = repo_root / "rules.yaml"
    ruleset_path.write_text("version: 3\nrules: []\n")
    viewport_reports = [
        {
            "viewport": {"width": 360, "height": 320},
            "ok": False,
            "scenario_runs": [
                {
                    "scenario_id": "open-dialog",
                    "description": "Open the dialog",
                    "ok": False,
                    "url": "https://example.test",
                    "title": "Example",
                    "scenario_error": "scenario `open-dialog` step 2 (`wait-for`) failed: timed out",
                    "scenario_traces": {
                        "live": {
                            "scenario_id": "open-dialog",
                            "description": "Open the dialog",
                            "completed": False,
                            "failed_step_index": 2,
                            "failed_step_kind": "wait-for",
                            "failure_message": "timed out",
                            "steps": [
                                {
                                    "step_index": 1,
                                    "kind": "click",
                                    "status": "ok",
                                    "query": {"css": "#open-dialog"},
                                    "target_selector": "#open-dialog",
                                    "matched_count_before": 1,
                                    "matched_selectors_before": ["#open-dialog"],
                                    "matched_selectors_after": ["#open-dialog"],
                                },
                                {
                                    "step_index": 2,
                                    "kind": "wait-for",
                                    "status": "failed",
                                    "query": {"css": "#confirm-action"},
                                    "state": "visible",
                                    "target_selector": "#confirm-action",
                                    "matched_count_before": 1,
                                    "matched_selectors_before": ["#confirm-action"],
                                    "error": "timed out waiting for query to become visible",
                                },
                            ],
                        }
                    },
                    "advisories": [],
                    "rule_results": [
                        {
                            "rule_id": "confirm-visible",
                            "description": "Confirm action should be visible.",
                            "evaluation_mode": "live",
                            "ok": False,
                            "matched_selectors": [],
                            "query": {"css": "#confirm-action"},
                            "failures": [
                                {
                                    "code": "scenario-step-failed",
                                    "critique": "The scenario diverged.",
                                    "debug_scope": ["interaction-flow"],
                                    "observed_facts": {
                                        "scenario_completed": False,
                                        "failed_step_index": 2,
                                        "failed_step_kind": "wait-for",
                                    },
                                    "expected_facts": {"scenario_completed": True},
                                    "witness_nodes": [],
                                    "details": {
                                        "first_failed_step": {
                                            "step_index": 2,
                                            "kind": "wait-for",
                                            "query": {"css": "#confirm-action"},
                                            "target_selector": "#confirm-action",
                                            "matched_selectors_before": ["#confirm-action"],
                                            "error": "timed out waiting for query to become visible",
                                        },
                                        "scenario_trace": {
                                            "scenario_id": "open-dialog",
                                            "description": "Open the dialog",
                                            "completed": False,
                                            "failed_step_index": 2,
                                            "failed_step_kind": "wait-for",
                                            "failure_message": "timed out",
                                            "steps": [],
                                        },
                                        "artifact_path": "/tmp/confirm.png",
                                    },
                                }
                            ],
                        }
                    ],
                }
            ],
        }
    ]

    report = build_v4_report(ruleset_path=str(ruleset_path), out_dir="/tmp/out", viewport_reports=viewport_reports)

    target = report["repair_targets"][0]
    assert target["scenario_timeline"][0]["summary"].startswith("step 1: click on #open-dialog")
    assert target["scenario_timeline"][1]["summary"].endswith(
        "failed: timed out waiting for query to become visible"
    )
    assert target["scenario_search_terms"][:2] == ["#open-dialog", "#confirm-action"]
    assert target["scenario_file_candidates"][0] == str(logic_file)


def test_build_v4_report_preserves_unused_space_geometry_for_advisories() -> None:
    report = build_v4_report(
        ruleset_path="/tmp/rules.yaml",
        out_dir="/tmp/out",
        viewport_reports=[
            {
                "viewport": {"width": 990, "height": 900},
                "ok": True,
                "scenario_runs": [
                    {
                        "scenario_id": "initial",
                        "description": None,
                        "ok": True,
                        "url": "https://example.test",
                        "title": "Example",
                        "advisories": [
                            {
                                "kind": "hero-band-underfilled",
                                "severity": "low",
                                "confidence": 0.81,
                                "surface_selector": "#hero-band",
                                "container_selector": "#hero-band",
                                "observed_metrics": {
                                    "band_bounds": {"x": 24.0, "y": 18.0, "width": 900.0, "height": 240.0, "right": 924.0, "bottom": 258.0},
                                    "content_bounds": {"x": 52.0, "y": 58.0, "width": 420.0, "height": 120.0, "right": 472.0, "bottom": 178.0},
                                    "unused_regions": [
                                        {"x": 472.0, "y": 58.0, "width": 452.0, "height": 120.0, "right": 924.0, "bottom": 178.0}
                                    ],
                                },
                                "critique": "The first band leaves a large unused region to the right of its visible content, so the opening layout underuses available width.",
                                "source": "live",
                            }
                        ],
                        "rule_results": [],
                    }
                ],
            }
        ],
    )

    advisory = report["advisories"][0]
    bundle = build_repair_bundle(report)
    prompt = build_repair_prompt(bundle)

    assert advisory["container_selector"] == "#hero-band"
    assert advisory["observed_metrics"]["unused_regions"][0]["width"] == 452.0
    assert bundle["score_pressure"]["top_dimensions"][0]["dimension"] == "hero_utilization"
    assert "## Score Pressure" in prompt
    assert "Green But Still Weak" in prompt
    assert "Focus selectors:" in prompt
    assert "Metric targets:" in prompt
    assert "Suggested moves:" in prompt
    assert "Unused space in `#hero-band`" in prompt
    assert "x=472.0" in prompt


def test_advisory_detection_handles_overweight_below_fold_and_balanced_surfaces() -> None:
    overweight = _advisory_snapshot(surface_top=210, viewport_height=400)
    below_fold = _advisory_snapshot(surface_top=360, viewport_height=400)
    balanced = _advisory_snapshot(surface_top=120, viewport_height=400)

    from cassius2.debug.diagnostics import detect_visual_advisories

    overweight_kinds = {item["kind"] for item in detect_visual_advisories(overweight)}
    below_fold_kinds = {item["kind"] for item in detect_visual_advisories(below_fold)}
    balanced_kinds = {item["kind"] for item in detect_visual_advisories(balanced)}

    assert "chrome-overweight" in overweight_kinds
    assert "working-surface-below-fold" in below_fold_kinds
    assert not balanced_kinds


def test_advisory_detection_flags_wide_first_view_copy() -> None:
    from cassius2.debug.diagnostics import detect_visual_advisories

    advisories = detect_visual_advisories(_wide_copy_snapshot())

    assert "reading-measure-too-wide" in {item["kind"] for item in advisories}


def test_advisory_detection_flags_flat_heading_scale() -> None:
    from cassius2.debug.diagnostics import detect_visual_advisories

    advisories = detect_visual_advisories(_flat_heading_snapshot())

    assert "heading-scale-too-flat" in {item["kind"] for item in advisories}


def test_advisory_detection_flags_overcrowded_control_cluster() -> None:
    from cassius2.debug.diagnostics import detect_visual_advisories

    advisories = detect_visual_advisories(_overcrowded_control_cluster_snapshot())

    assert "control-cluster-overcrowded" in {item["kind"] for item in advisories}


def test_advisory_detection_skips_balanced_heading_and_controls() -> None:
    from cassius2.debug.diagnostics import detect_visual_advisories

    advisories = detect_visual_advisories(_balanced_visual_snapshot())
    advisory_kinds = {item["kind"] for item in advisories}

    assert "heading-scale-too-flat" not in advisory_kinds
    assert "control-cluster-overcrowded" not in advisory_kinds


def test_advisory_detection_flags_fragmented_spacing_scale() -> None:
    from cassius2.debug.diagnostics import detect_visual_advisories

    advisories = detect_visual_advisories(_fragmented_tokens_snapshot())

    assert "spacing-scale-fragmented" in {item["kind"] for item in advisories}


def test_advisory_detection_flags_fragmented_typography_ramp() -> None:
    from cassius2.debug.diagnostics import detect_visual_advisories

    advisories = detect_visual_advisories(_fragmented_tokens_snapshot())

    assert "typography-ramp-fragmented" in {item["kind"] for item in advisories}


def test_advisory_detection_skips_balanced_spacing_and_typography_tokens() -> None:
    from cassius2.debug.diagnostics import detect_visual_advisories

    advisories = detect_visual_advisories(_balanced_token_snapshot())
    advisory_kinds = {item["kind"] for item in advisories}

    assert "spacing-scale-fragmented" not in advisory_kinds
    assert "typography-ramp-fragmented" not in advisory_kinds


def test_advisory_detection_flags_underfilled_hero_band_and_narrow_headline_measure() -> None:
    from cassius2.debug.diagnostics import detect_visual_advisories

    advisories = detect_visual_advisories(_underfilled_hero_snapshot())
    advisory_kinds = {item["kind"] for item in advisories}
    underfill = next(item for item in advisories if item["kind"] == "hero-band-underfilled")
    narrow = next(item for item in advisories if item["kind"] == "headline-measure-too-narrow")

    assert "hero-band-underfilled" in advisory_kinds
    assert "headline-measure-too-narrow" in advisory_kinds
    assert underfill["observed_metrics"]["unused_regions"]
    assert underfill["observed_metrics"]["band_bounds"]["right"] > underfill["observed_metrics"]["content_bounds"]["right"]
    assert narrow["observed_metrics"]["unused_regions"]


def test_advisory_detection_skips_balanced_hero_band() -> None:
    from cassius2.debug.diagnostics import detect_visual_advisories

    advisories = detect_visual_advisories(_balanced_hero_band_snapshot())
    advisory_kinds = {item["kind"] for item in advisories}

    assert "hero-band-underfilled" not in advisory_kinds
    assert "headline-measure-too-narrow" not in advisory_kinds


def _advisory_snapshot(*, surface_top: float, viewport_height: int) -> PageSnapshot:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="div",
        node_value="",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 360, 800)),
    )
    hero = LayoutNode(
        ref=NodeRef(document_index=0, node_index=1, backend_node_id=2, frame_id="main"),
        node_type=1,
        node_name="section",
        node_value="",
        attributes={"id": "hero"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 360, max(surface_top - 20, 80))),
    )
    surface = LayoutNode(
        ref=NodeRef(document_index=0, node_index=2, backend_node_id=3, frame_id="main"),
        node_type=1,
        node_name="section",
        node_value="",
        attributes={"id": "work-surface"},
        styles={"display": "block", "overflow-x": "auto", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, surface_top, 340, 220)),
    )
    for index in range(4):
        surface.children.append(
            LayoutNode(
                ref=NodeRef(document_index=0, node_index=10 + index, backend_node_id=10 + index, frame_id="main"),
                node_type=1,
                node_name="article",
                node_value="",
                styles={"display": "block", "visibility": "visible", "opacity": "1"},
                layout=LayoutBox(bounds=Rect(8 + index * 82, surface_top + 12, 72, 140)),
                ax=AccessibilityNode(role="article", name=f"Card {index + 1}"),
            )
        )
    root.children.extend([hero, surface])
    return PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/advisory",
            title="Advisory",
            viewport_width=360,
            viewport_height=viewport_height,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root, hero, surface, *surface.children],
        nodes_by_backend_id={1: root, 2: hero, 3: surface, **{10 + i: node for i, node in enumerate(surface.children)}},
    )


def _wide_copy_snapshot() -> PageSnapshot:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="div",
        node_value="",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 720, 480)),
    )
    copy = LayoutNode(
        ref=NodeRef(document_index=0, node_index=1, backend_node_id=2, frame_id="main"),
        node_type=1,
        node_name="p",
        node_value="",
        attributes={"id": "wide-copy"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(
            bounds=Rect(24, 48, 650, 112),
            layout_text="This opening paragraph deliberately stretches into a wide reading measure so the advisory can flag scanability before the working surface begins.",
            text_boxes=[
                TextBox(bounds=Rect(24, 48, 610, 22), start=0, length=56),
                TextBox(bounds=Rect(24, 78, 598, 22), start=56, length=50),
                TextBox(bounds=Rect(24, 108, 420, 22), start=106, length=31),
            ],
        ),
        ax=AccessibilityNode(role="paragraph", name="Wide copy"),
    )
    root.children.append(copy)
    return PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/wide-copy",
            title="Wide Copy",
            viewport_width=720,
            viewport_height=420,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root, copy],
        nodes_by_backend_id={1: root, 2: copy},
    )


def _flat_heading_snapshot() -> PageSnapshot:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="main",
        node_value="",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 640, 800)),
    )
    heading = LayoutNode(
        ref=NodeRef(document_index=0, node_index=1, backend_node_id=2, frame_id="main"),
        node_type=1,
        node_name="h1",
        node_value="Launch dashboard",
        attributes={"id": "hero-title"},
        styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": "24px"},
        layout=LayoutBox(bounds=Rect(24, 32, 360, 32)),
        ax=AccessibilityNode(role="heading", name="Launch dashboard"),
    )
    body = LayoutNode(
        ref=NodeRef(document_index=0, node_index=2, backend_node_id=3, frame_id="main"),
        node_type=1,
        node_name="p",
        node_value="",
        attributes={"id": "hero-copy"},
        styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": "20px"},
        layout=LayoutBox(
            bounds=Rect(24, 84, 560, 96),
            layout_text="This explanatory copy deliberately sits too close in size to the main heading so the hierarchy advisory can flag the shallow scale contrast in the opening view.",
            text_boxes=[
                TextBox(bounds=Rect(24, 84, 520, 24), start=0, length=58),
                TextBox(bounds=Rect(24, 114, 498, 24), start=58, length=49),
                TextBox(bounds=Rect(24, 144, 450, 24), start=107, length=37),
            ],
        ),
        ax=AccessibilityNode(role="paragraph", name="Hero copy"),
    )
    root.children.extend([heading, body])
    return PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/flat-heading",
            title="Flat Heading",
            viewport_width=640,
            viewport_height=420,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root, heading, body],
        nodes_by_backend_id={1: root, 2: heading, 3: body},
    )


def _overcrowded_control_cluster_snapshot() -> PageSnapshot:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="main",
        node_value="",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 390, 860)),
    )
    controls = LayoutNode(
        ref=NodeRef(document_index=0, node_index=1, backend_node_id=2, frame_id="main"),
        node_type=1,
        node_name="section",
        node_value="",
        attributes={"id": "toolbar-cluster"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(16, 24, 358, 190)),
    )
    buttons: list[LayoutNode] = []
    labels = ["Sync", "Filter", "Sort", "Layout", "Export", "Review"]
    for index, (left, top) in enumerate(
        [(16, 24), (188, 24), (16, 80), (188, 80), (16, 136), (188, 136)],
        start=3,
    ):
        button = LayoutNode(
            ref=NodeRef(document_index=0, node_index=index, backend_node_id=index, frame_id="main"),
            node_type=1,
            node_name="button",
            node_value=labels[index - 3],
            styles={"display": "block", "visibility": "visible", "opacity": "1"},
            layout=LayoutBox(bounds=Rect(left, top, 150, 40)),
            ax=AccessibilityNode(role="button", name=labels[index - 3]),
        )
        buttons.append(button)
    controls.children.extend(buttons)
    surface = LayoutNode(
        ref=NodeRef(document_index=0, node_index=20, backend_node_id=20, frame_id="main"),
        node_type=1,
        node_name="section",
        node_value="",
        attributes={"id": "work-surface"},
        styles={"display": "block", "overflow-y": "auto", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(16, 246, 358, 300)),
    )
    for index in range(4):
        surface.children.append(
            LayoutNode(
                ref=NodeRef(document_index=0, node_index=30 + index, backend_node_id=30 + index, frame_id="main"),
                node_type=1,
                node_name="article",
                node_value="",
                styles={"display": "block", "visibility": "visible", "opacity": "1"},
                layout=LayoutBox(bounds=Rect(24, 258 + index * 68, 330, 56)),
                ax=AccessibilityNode(role="article", name=f"Card {index + 1}"),
            )
        )
    root.children.extend([controls, surface])
    return PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/overcrowded-controls",
            title="Overcrowded Controls",
            viewport_width=390,
            viewport_height=420,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root, controls, *buttons, surface, *surface.children],
        nodes_by_backend_id={
            1: root,
            2: controls,
            **{item.ref.backend_node_id: item for item in buttons if item.ref.backend_node_id is not None},
            20: surface,
            **{item.ref.backend_node_id: item for item in surface.children if item.ref.backend_node_id is not None},
        },
    )


def _balanced_visual_snapshot() -> PageSnapshot:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="main",
        node_value="",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 768, 900)),
    )
    heading = LayoutNode(
        ref=NodeRef(document_index=0, node_index=1, backend_node_id=2, frame_id="main"),
        node_type=1,
        node_name="h1",
        node_value="Mission Control",
        attributes={"id": "balanced-title"},
        styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": "42px"},
        layout=LayoutBox(bounds=Rect(32, 28, 420, 52)),
        ax=AccessibilityNode(role="heading", name="Mission Control"),
    )
    body = LayoutNode(
        ref=NodeRef(document_index=0, node_index=2, backend_node_id=3, frame_id="main"),
        node_type=1,
        node_name="p",
        node_value="",
        attributes={"id": "balanced-copy"},
        styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": "18px"},
        layout=LayoutBox(
            bounds=Rect(32, 96, 520, 72),
            layout_text="This copy keeps a healthier proportion beneath the heading, so the hierarchy advisory should stay quiet.",
            text_boxes=[
                TextBox(bounds=Rect(32, 96, 420, 22), start=0, length=50),
                TextBox(bounds=Rect(32, 126, 360, 22), start=50, length=36),
            ],
        ),
        ax=AccessibilityNode(role="paragraph", name="Balanced copy"),
    )
    controls = LayoutNode(
        ref=NodeRef(document_index=0, node_index=4, backend_node_id=4, frame_id="main"),
        node_type=1,
        node_name="section",
        node_value="",
        attributes={"id": "balanced-toolbar"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(32, 188, 520, 60)),
    )
    buttons: list[LayoutNode] = []
    for index, (label, left) in enumerate(
        [("Sync", 32), ("Filter", 164), ("Export", 296), ("Review", 428)],
        start=5,
    ):
        button = LayoutNode(
            ref=NodeRef(document_index=0, node_index=index, backend_node_id=index, frame_id="main"),
            node_type=1,
            node_name="button",
            node_value=label,
            styles={"display": "block", "visibility": "visible", "opacity": "1"},
            layout=LayoutBox(bounds=Rect(left, 198, 108, 36)),
            ax=AccessibilityNode(role="button", name=label),
        )
        buttons.append(button)
    controls.children.extend(buttons)
    root.children.extend([heading, body, controls])
    return PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/balanced-visual",
            title="Balanced Visual",
            viewport_width=768,
            viewport_height=480,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root, heading, body, controls, *buttons],
        nodes_by_backend_id={1: root, 2: heading, 3: body, 4: controls, **{item.ref.backend_node_id: item for item in buttons if item.ref.backend_node_id is not None}},
    )


def _fragmented_tokens_snapshot() -> PageSnapshot:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="main",
        node_value="",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 768, 960)),
    )
    nodes: list[LayoutNode] = []
    card_styles = [
        {"padding-top": "13px", "padding-right": "15px", "padding-bottom": "13px", "padding-left": "15px", "margin-bottom": "22px"},
        {"padding-top": "15px", "padding-right": "19px", "padding-bottom": "15px", "padding-left": "19px", "margin-bottom": "21px"},
        {"padding-top": "17px", "padding-right": "23px", "padding-bottom": "17px", "padding-left": "23px", "margin-bottom": "25px"},
    ]
    text_sizes = [15, 17, 19, 21, 23, 25]

    for index in range(3):
        card = LayoutNode(
            ref=NodeRef(document_index=0, node_index=1 + index * 3, backend_node_id=10 + index * 3, frame_id="main"),
            node_type=1,
            node_name="section",
            node_value="",
            attributes={"id": f"frag-card-{index + 1}"},
            styles={"display": "block", "visibility": "visible", "opacity": "1", **card_styles[index]},
            layout=LayoutBox(bounds=Rect(32, 28 + index * 126, 620, 108)),
        )
        heading = LayoutNode(
            ref=NodeRef(document_index=0, node_index=2 + index * 3, backend_node_id=11 + index * 3, frame_id="main"),
            node_type=1,
            node_name="h2",
            node_value=f"Section {index + 1}",
            styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": f"{text_sizes[index * 2]}px"},
            layout=LayoutBox(bounds=Rect(48, 44 + index * 126, 260, 28)),
            ax=AccessibilityNode(role="heading", name=f"Section {index + 1}"),
        )
        body = LayoutNode(
            ref=NodeRef(document_index=0, node_index=3 + index * 3, backend_node_id=12 + index * 3, frame_id="main"),
            node_type=1,
            node_name="p",
            node_value="",
            styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": f"{text_sizes[index * 2 + 1]}px"},
            layout=LayoutBox(
                bounds=Rect(48, 78 + index * 126, 560, 42),
                layout_text="This intentionally inconsistent token set uses small spacing and type shifts that should trigger the design-system advisories.",
                text_boxes=[
                    TextBox(bounds=Rect(48, 78 + index * 126, 520, 20), start=0, length=62),
                    TextBox(bounds=Rect(48, 102 + index * 126, 400, 20), start=62, length=42),
                ],
            ),
            ax=AccessibilityNode(role="paragraph", name=f"Fragmented body {index + 1}"),
        )
        card.children.extend([heading, body])
        nodes.extend([card, heading, body])
    root.children.extend(nodes[0::3])
    return PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/fragmented-tokens",
            title="Fragmented Tokens",
            viewport_width=768,
            viewport_height=480,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root, *nodes],
        nodes_by_backend_id={1: root, **{item.ref.backend_node_id: item for item in nodes if item.ref.backend_node_id is not None}},
    )


def _balanced_token_snapshot() -> PageSnapshot:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="main",
        node_value="",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 768, 960)),
    )
    nodes: list[LayoutNode] = []
    card_styles = [
        {"padding-top": "16px", "padding-right": "24px", "padding-bottom": "16px", "padding-left": "24px", "margin-bottom": "24px"},
        {"padding-top": "16px", "padding-right": "24px", "padding-bottom": "16px", "padding-left": "24px", "margin-bottom": "24px"},
        {"padding-top": "16px", "padding-right": "24px", "padding-bottom": "16px", "padding-left": "24px", "margin-bottom": "24px"},
    ]
    heading_sizes = [32, 32, 32]
    body_sizes = [18, 18, 18]

    for index in range(3):
        card = LayoutNode(
            ref=NodeRef(document_index=0, node_index=1 + index * 3, backend_node_id=20 + index * 3, frame_id="main"),
            node_type=1,
            node_name="section",
            node_value="",
            attributes={"id": f"balanced-card-{index + 1}"},
            styles={"display": "block", "visibility": "visible", "opacity": "1", **card_styles[index]},
            layout=LayoutBox(bounds=Rect(32, 28 + index * 126, 620, 108)),
        )
        heading = LayoutNode(
            ref=NodeRef(document_index=0, node_index=2 + index * 3, backend_node_id=21 + index * 3, frame_id="main"),
            node_type=1,
            node_name="h2",
            node_value=f"Balanced {index + 1}",
            styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": f"{heading_sizes[index]}px"},
            layout=LayoutBox(bounds=Rect(48, 44 + index * 126, 260, 32)),
            ax=AccessibilityNode(role="heading", name=f"Balanced {index + 1}"),
        )
        body = LayoutNode(
            ref=NodeRef(document_index=0, node_index=3 + index * 3, backend_node_id=22 + index * 3, frame_id="main"),
            node_type=1,
            node_name="p",
            node_value="",
            styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": f"{body_sizes[index]}px"},
            layout=LayoutBox(
                bounds=Rect(48, 80 + index * 126, 560, 42),
                layout_text="This balanced token set keeps to a cleaner spacing and typography scale for the first view.",
                text_boxes=[
                    TextBox(bounds=Rect(48, 80 + index * 126, 430, 20), start=0, length=48),
                    TextBox(bounds=Rect(48, 104 + index * 126, 320, 20), start=48, length=31),
                ],
            ),
            ax=AccessibilityNode(role="paragraph", name=f"Balanced body {index + 1}"),
        )
        card.children.extend([heading, body])
        nodes.extend([card, heading, body])
    root.children.extend(nodes[0::3])
    return PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/balanced-tokens",
            title="Balanced Tokens",
            viewport_width=768,
            viewport_height=480,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root, *nodes],
        nodes_by_backend_id={1: root, **{item.ref.backend_node_id: item for item in nodes if item.ref.backend_node_id is not None}},
    )


def _underfilled_hero_snapshot() -> PageSnapshot:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="main",
        node_value="",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 1100, 1000)),
    )
    hero = LayoutNode(
        ref=NodeRef(document_index=0, node_index=1, backend_node_id=2, frame_id="main"),
        node_type=1,
        node_name="section",
        node_value="",
        attributes={"id": "hero-band"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(20, 18, 1060, 250)),
    )
    heading = LayoutNode(
        ref=NodeRef(document_index=0, node_index=2, backend_node_id=3, frame_id="main"),
        node_type=1,
        node_name="h1",
        node_value="",
        attributes={"id": "hero-headline"},
        styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": "58px"},
        layout=LayoutBox(
            bounds=Rect(44, 44, 360, 188),
            layout_text="Run the launch window like a live control room, not a loose checklist.",
            text_boxes=[
                TextBox(bounds=Rect(44, 44, 300, 52), start=0, length=21),
                TextBox(bounds=Rect(44, 100, 280, 52), start=21, length=16),
                TextBox(bounds=Rect(44, 156, 292, 52), start=37, length=16),
                TextBox(bounds=Rect(44, 212, 250, 52), start=53, length=14),
            ],
        ),
        ax=AccessibilityNode(role="heading", name="Launch headline"),
    )
    copy = LayoutNode(
        ref=NodeRef(document_index=0, node_index=3, backend_node_id=4, frame_id="main"),
        node_type=1,
        node_name="p",
        node_value="",
        attributes={"id": "hero-copy"},
        styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": "20px"},
        layout=LayoutBox(
            bounds=Rect(48, 246, 420, 44),
            layout_text="Track approvals and support readiness in one surface while the first band still leaves a large empty region to the right.",
            text_boxes=[
                TextBox(bounds=Rect(48, 246, 392, 20), start=0, length=57),
                TextBox(bounds=Rect(48, 270, 330, 20), start=57, length=39),
            ],
        ),
        ax=AccessibilityNode(role="paragraph", name="Hero copy"),
    )
    hero.children.extend([heading, copy])
    root.children.append(hero)
    return PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/underfilled-hero",
            title="Underfilled Hero",
            viewport_width=1100,
            viewport_height=720,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root, hero, heading, copy],
        nodes_by_backend_id={1: root, 2: hero, 3: heading, 4: copy},
    )


def _balanced_hero_band_snapshot() -> PageSnapshot:
    root = LayoutNode(
        ref=NodeRef(document_index=0, node_index=0, backend_node_id=1, frame_id="main"),
        node_type=1,
        node_name="main",
        node_value="",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(0, 0, 1100, 1000)),
    )
    hero = LayoutNode(
        ref=NodeRef(document_index=0, node_index=1, backend_node_id=2, frame_id="main"),
        node_type=1,
        node_name="section",
        node_value="",
        attributes={"id": "balanced-hero"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(20, 18, 1060, 250)),
    )
    heading = LayoutNode(
        ref=NodeRef(document_index=0, node_index=2, backend_node_id=3, frame_id="main"),
        node_type=1,
        node_name="h1",
        node_value="",
        attributes={"id": "balanced-headline"},
        styles={"display": "block", "visibility": "visible", "opacity": "1", "font-size": "52px"},
        layout=LayoutBox(
            bounds=Rect(44, 44, 460, 124),
            layout_text="Readable charts for responsive launch reviews.",
            text_boxes=[
                TextBox(bounds=Rect(44, 44, 420, 48), start=0, length=24),
                TextBox(bounds=Rect(44, 98, 408, 48), start=24, length=20),
            ],
        ),
        ax=AccessibilityNode(role="heading", name="Balanced headline"),
    )
    controls = LayoutNode(
        ref=NodeRef(document_index=0, node_index=3, backend_node_id=4, frame_id="main"),
        node_type=1,
        node_name="div",
        node_value="",
        attributes={"id": "hero-controls"},
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(650, 82, 320, 68)),
    )
    tabs = LayoutNode(
        ref=NodeRef(document_index=0, node_index=4, backend_node_id=5, frame_id="main"),
        node_type=1,
        node_name="button",
        node_value="North America",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(660, 86, 150, 40)),
        ax=AccessibilityNode(role="button", name="North America"),
    )
    cta = LayoutNode(
        ref=NodeRef(document_index=0, node_index=5, backend_node_id=6, frame_id="main"),
        node_type=1,
        node_name="button",
        node_value="Export brief",
        styles={"display": "block", "visibility": "visible", "opacity": "1"},
        layout=LayoutBox(bounds=Rect(830, 86, 136, 40)),
        ax=AccessibilityNode(role="button", name="Export brief"),
    )
    controls.children.extend([tabs, cta])
    hero.children.extend([heading, controls])
    root.children.append(hero)
    return PageSnapshot(
        metadata=PageMetadata(
            url="https://example.test/balanced-hero",
            title="Balanced Hero",
            viewport_width=1100,
            viewport_height=720,
            device_scale_factor=1.0,
        ),
        document_roots=[root],
        all_nodes=[root, hero, heading, controls, tabs, cta],
        nodes_by_backend_id={1: root, 2: hero, 3: heading, 4: controls, 5: tabs, 6: cta},
    )
