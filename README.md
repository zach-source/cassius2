# cassius2

`cassius2` is a Chromium-first UI verifier for browser-rendered interfaces.

It is built for an LLM-heavy workflow:

- generate or edit UI code
- run the UI in a real browser
- verify layout, state, focus flow, media, and scenario behavior
- emit a repair bundle and repair prompt an agent can act on
- score the result so improvement is measurable instead of subjective

The project now includes a working verifier, a repair-oriented reporting pipeline, a score-governed example suite, and a set of showcase and stress-example apps that use the verifier to shape their UI.

## What `cassius2` Does

At a high level, `cassius2`:

1. Opens a page in Chromium through Playwright.
2. Captures DOM, layout, style, text, accessibility, and screenshot artifacts.
3. Normalizes that capture into a stable public snapshot format.
4. Evaluates YAML rules against the rendered page.
5. Emits machine-readable reports, screenshots, repair bundles, and repair prompts.
6. Scores the resulting UI quality across a fixed example suite.

This is not a visual taste model and it is not a CSS linter. It is a browser-grounded runtime verifier plus an agent handoff layer.

## Current Capabilities

The current implementation includes:

- versioned page snapshot capture and inspection
- YAML rulesets with `version: 3`
- co-located component contracts with `*.cassius-component.yaml`
- page-ruleset `imports` for contract expansion
- explicit design-system config via `cassius.design.yaml`
- optional app instrumentation via `window.__cassius`
- structural `data-cassius-*` selectors for components, slots, and surfaces
- scenario steps:
  - `click`
  - `type`
  - `select`
  - `press`
  - `wait-for`
  - `scroll-into-view`
- query forms:
  - `css`
  - `role` / `name`
  - `text`
  - `within`
  - `any`
  - `all`
  - `not`
- optional component-scoped contracts via `component`
- snapshot expectations:
  - `visible`
  - `in-viewport`
  - `fully-in-viewport`
  - `no-overflow-x`
  - `no-overlap`
  - `not-occluded`
  - `paint-order`
  - `min-size`
  - `tab-order`
  - `count`
  - `attr-equals`
  - `app-state-equals`
  - `text-contains`
  - `value-equals`
  - `text-wraps`
  - `chart-readable`
- live expectations:
  - `focus-sequence`
  - `reachable`
  - `image-loaded`
  - `image-scale-at-most`
- report pipeline:
  - `report.json` with `report_version: 4`
  - `repair-bundle.json` with `bundle_version: 2`
  - `repair-prompt.md`
  - `run-manifest.json`
  - screenshot artifacts keyed by scenario and viewport
- root-cause classification and blame localization
- non-blocking first-view advisories
- snapshot-first rule synthesis
- replay/compare tooling for iterative UI repair loops
- calibration harness with governed precision, recall, and false-positive budgets
- a score topology and governance layer for continuous UI grading
- first-party MCP server with stdio and local HTTP/SSE transports

## Design Goal

The main product goal is not “prove the UI is beautiful.” It is:

- catch layout and state failures in a real browser
- make failure causes concrete enough for an LLM to repair them
- keep scoring honest so the examples improve because the UI improved, not because the score got softer

## Repository Layout

Top-level structure:

- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2): Python package
- [`/Users/ztaylor/repos/workspaces/cassius2/tests`](/Users/ztaylor/repos/workspaces/cassius2/tests): unit, browser, fixture, and scoring tests
- [`/Users/ztaylor/repos/workspaces/cassius2/examples/kanban-spa`](/Users/ztaylor/repos/workspaces/cassius2/examples/kanban-spa): showcase TypeScript kanban SPA
- [`/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa`](/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa): showcase launch-control-room SPA
- [`/Users/ztaylor/repos/workspaces/cassius2/examples/chart-lab-spa`](/Users/ztaylor/repos/workspaces/cassius2/examples/chart-lab-spa): showcase charts/media SPA
- [`/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog`](/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog): 10-example stress suite, baselines, score topology, and governance
- [`/Users/ztaylor/repos/workspaces/cassius2/SPEC.md`](/Users/ztaylor/repos/workspaces/cassius2/SPEC.md): original implementation spec and roadmap source

Important verifier modules:

- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/browser/chromium.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/browser/chromium.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/browser/scenario.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/browser/scenario.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/browser/snapshot.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/browser/snapshot.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/ir/model.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/ir/model.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/ir/normalize.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/ir/normalize.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/ir/codec.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/ir/codec.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/props/rules.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/props/rules.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/props/core.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/props/core.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/props/live.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/props/live.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/debug/diagnostics.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/debug/diagnostics.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/debug/live_visual.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/debug/live_visual.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/debug/repair.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/debug/repair.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/cli/main.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/cli/main.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/mcp/server.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/mcp/server.py)

## Installation

Create a local environment and install the package:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
playwright install chromium
```

If you want to run the TypeScript examples:

```bash
cd examples/kanban-spa && npm install
cd examples/launch-room-spa && npm install
cd examples/chart-lab-spa && npm install
```

## Quick Start

Capture a snapshot:

```bash
cassius2 capture https://example.com --out out/example.snapshot.json
```

Inspect a saved snapshot:

```bash
cassius2 inspect out/example.snapshot.json
```

Run a rule file once:

```bash
cassius2 check https://example.com --rules rules/homepage.yaml --out-dir out/check
```

Run a single scenario:

```bash
cassius2 check https://example.com --rules rules/homepage.yaml --scenario open-dialog --out-dir out/check
```

Run a viewport sweep:

```bash
cassius2 check https://example.com \
  --rules rules/homepage.yaml \
  --from-width 320 \
  --to-width 1440 \
  --step 30 \
  --out-dir out/sweep
```

Generate starter rules and contract seeds:

```bash
cassius2 synthesize https://example.com \
  --out out/generated.rules.yaml \
  --contracts-out out/contracts \
  --report-out out/synthesis.json
```

Replay a previous verification run:

```bash
cassius2 check --replay-manifest out/check/run-manifest.json --out-dir out/replayed
```

Compare two runs:

```bash
cassius2 compare --before out/check --after out/replayed --out out/delta
```

Run the calibration harness:

```bash
cassius2 calibrate \
  --manifest examples/stress-catalog/calibration/manifest.yaml \
  --out examples/stress-catalog/calibration/out
```

## MCP Server

`cassius2` also ships a first-party MCP server so agents can use the verifier without shelling out to the CLI.

Start a stdio server:

```bash
cassius2-mcp stdio
```

Start a local HTTP/SSE server:

```bash
cassius2-mcp http --host 127.0.0.1 --port 8765
```

The MCP surface mirrors the CLI command set with tools for:

- `capture`
- `inspect`
- `check`
- `synthesize`
- `compare`
- `calibrate`

It also publishes read-only resources for:

- run-scoped artifacts like `cassius2://runs/{run_id}/check/report.json`
- latest-session aliases like `cassius2://latest/check/report.json`
- current project score/calibration outputs like `cassius2://project/scoring/scorecard.json`

The server reads directly from the real artifact files written by `cassius2`; it does not maintain a second report store.

## Ruleset Shape

`cassius2` uses YAML rulesets with `version: 3`.

Minimal example:

```yaml
version: 3
scenarios:
  - id: open-dialog
    description: Open the dialog and wait for confirmation controls.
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
  - id: toolbar-focus
    description: Toolbar actions should follow browser tab order.
    query:
      within:
        scope:
          css: "#toolbar"
        query:
          css: "button"
    expect:
      - kind: focus-sequence

  - id: confirm-reachable
    description: Confirmation action should become reachable after the dialog opens.
    scenario: open-dialog
    query:
      css: "#confirm-action"
    expect:
      - kind: reachable

  - id: card-title-state
    description: Every card instance should expose a visible title.
    component:
      css: ".card"
    query:
      css: ".card-title"
    expect:
      - kind: visible
```

## Expectations

Use snapshot expectations when the property can be evaluated from a captured page state:

- `visible`
- `in-viewport`
- `fully-in-viewport`
- `no-overflow-x`
- `no-overlap`
- `not-occluded`
- `paint-order`
- `min-size`
- `tab-order`
- `count`
- `attr-equals`
- `app-state-equals`
- `text-contains`
- `value-equals`
- `text-wraps`
- `chart-readable`

Use live expectations when the browser itself needs to confirm the behavior:

- `focus-sequence`
- `reachable`
- `image-loaded`
- `image-scale-at-most`

Do not mix snapshot and live expectations inside the same rule.

`app-state-equals` uses the optional `window.__cassius.getState()` bridge instead of DOM mirroring:

```yaml
- id: selected-task-state
  description: Selecting a task should update application state.
  scenario: reveal-late-column-card
  query:
    css: "[data-cassius-surface='working']"
  expect:
    - kind: app-state-equals
      path: selected.id
      value: ds-validate-1
```

## Component Contracts

Contracts are authored in co-located `*.cassius-component.yaml` files. They define a reusable component root and rules that are evaluated relative to each matched instance.

Example:

```yaml
version: 3
component_id: summary-card
root:
  css: ".summary-card"
hosts:
  - id: local-fixture
    path: ../../tests/fixtures/pages/static-single-document.html
rules:
  - id: title-visible
    description: Summary cards should expose a visible title.
    query:
      css: ".summary-title"
    expect:
      - kind: visible
```

Page rulesets can import contracts:

```yaml
version: 3
imports:
  - path: ./components/summary-card.cassius-component.yaml
rules:
  - id: shell-visible
    description: Shell should remain visible.
    query:
      css: "#shell"
    expect:
      - kind: visible
```

If a contract defines `hosts`, you can run it directly without a positional URL:

```bash
cassius2 check --rules rules/components/summary-card.cassius-component.yaml --out-dir out/contracts
```

## Design-System Mode

If `cassius.design.yaml` is present near the ruleset or repo root, `cassius2 check` auto-discovers it and uses it to turn spacing/type heuristics into config-aware drift findings.

Supported config surface:

```yaml
spacing_scale: [4, 8, 12, 16, 24, 32]
typography_ramp: [12, 14, 16, 20, 28, 40]
reading_measure_max_ratio: 0.65
min_hit_width: 44
min_hit_height: 44
radius_tokens: [0, 8, 16, 999]
shadow_tokens: []
component_overrides:
  hero:
    reading_measure_max_ratio: 0.55
```

Current config-aware advisory families include:

- `spacing-token-drift`
- `typography-ramp-drift`
- `radius-shadow-token-drift`
- `hit-target-below-system-minimum`

## Hybrid Instrumentation

`cassius2` can verify and attribute with less guesswork when the app opts into a small instrumentation surface.

### Structural hooks

These attributes are verifier-only semantics. They do not change styling or behavior on their own:

- `data-cassius-component="<id>"`
- `data-cassius-slot="<id>"`
- `data-cassius-surface="<id>"`
- existing `data-cassius-chart-*` hooks for chart marks and annotations

The verifier prefers these selectors in:

- repair targets
- blame localization
- stable selector generation
- first-view surface attribution

### State and hint bridge

Apps can also expose synchronous JSON state and layout hints:

```ts
window.__cassius = {
  version: 1,
  getState() {
    return {
      selected: { id: "ds-validate-1" },
      filters: { blockersOnly: true },
    };
  },
  getHints() {
    return {
      workingSurface: "[data-cassius-surface='working']",
      hero: "[data-cassius-slot='hero']",
      primaryAction: "#create-board",
      activeDialog: "#confirm-dialog",
    };
  },
};
```

Bridge rules:

- `getState()` is optional unless a ruleset uses `app-state-equals`
- `getHints()` is optional
- both methods must be synchronous and JSON-serializable
- bridge failures are captured as instrumentation diagnostics, not hard crashes

Captured instrumentation is stored in the normalized snapshot under:

- `instrumentation.state`
- `instrumentation.hints`
- `instrumentation.errors`

## Outputs

`cassius2 check --out-dir ...` writes:

- `report.json`
- `repair-bundle.json`
- `repair-prompt.md`
- `run-manifest.json`
- `artifacts/`

### `report.json`

This is the canonical machine-readable run output. It includes:

- per-viewport runs
- per-scenario rule results
- blocking repair targets
- non-blocking advisories
- width intervals
- diagnostics
- witness geometry
- source/blame candidates
- scenario traces
- optional instrumentation summary
- calibration/trust metadata for known signals

### `repair-bundle.json`

This is the preferred agent-facing interface. It aggregates repair targets and advisory pressure into a shape an LLM can use without re-deriving the run context.

When a signal is part of the calibration corpus, both the report and the repair bundle include:

- `signal_key`
- `calibration_precision`
- `calibration_recall`
- `calibration_sample_count`
- `trust_level`

### `repair-prompt.md`

This is a generic prompt scaffold for repair loops. It now includes:

- blocking targets
- scenario divergence details
- likely files and selectors
- `Score Pressure`
- `Green But Still Weak` guidance for green-but-low-scoring runs
- metric targets and suggested moves derived from the active advisories
- replay command snippets and success conditions

## Synthesis

`cassius2 synthesize` is rendered-page-first. It uses the current snapshot and the existing selector logic to emit starter page rules, repeated-component contract seeds, and a synthesis report.

Generated artifacts never overwrite authored rules or contracts in place.

Checked-in synthesis fixtures live in:

- [`/Users/ztaylor/repos/workspaces/cassius2/tests/fixtures/generated/repeated-board.rules.yaml`](/Users/ztaylor/repos/workspaces/cassius2/tests/fixtures/generated/repeated-board.rules.yaml)
- [`/Users/ztaylor/repos/workspaces/cassius2/tests/fixtures/generated/summary-card.cassius-component.yaml`](/Users/ztaylor/repos/workspaces/cassius2/tests/fixtures/generated/summary-card.cassius-component.yaml)

## Replay And Compare

Every `check` run records a `run-manifest.json` with the resolved source, design config, viewport sweep, imported contracts, scenario filter, and score hook metadata.

That enables two stable workflows:

1. replay the exact same verification inputs after a UI change
2. compare two runs and inspect resolved targets, regressions, advisory deltas, unchanged weak areas, and governed score deltas

## Calibration Harness

`cassius2 calibrate` measures how trustworthy the verifier is on a curated corpus of expected-present and expected-absent signals.

Manifest fields:

- `id`, `title`
- `source_page` or `source_snapshot`
- `rules`
- `check`
- optional `variant`
- `expected_present`
- `expected_absent`

Signal key format:

- advisories: `advisory:<kind>`
- blocking failures: `blocking:<expectation_kind>:<failure_code>`

Outputs:

- `calibration.json`
- `calibration.md`
- `case-results.json`

Governed metrics:

- per-signal `tp`, `fp`, `fn`, `precision`, `recall`, `sample_count`
- global advisory precision/recall
- global blocking precision/recall
- false-positive budgets for selected signals

The default first-party corpus lives under [`/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration`](/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration). Before merging calibration changes, run:

```bash
.venv/bin/python examples/stress-catalog/scripts/verify_calibration_governance.py
```

## Diagnostics and Advisories

The verifier includes failure diagnostics and non-blocking visual advisories.

### Root-cause kinds

Current blocking failure classification includes:

- `overflow-ancestor-clipping`
- `intrinsic-width-overflow`
- `flex-nowrap-squeeze`
- `grid-track-squeeze`
- `absolute-position-escape`
- `scroll-container-offscreen`
- `focus-order-dom-mismatch`
- `reachability-hidden-or-disabled`
- `unknown`

### Advisory kinds

Current advisory coverage includes:

- `chrome-overweight`
- `working-surface-below-fold`
- `hero-band-underfilled`
- `headline-measure-too-narrow`
- `heading-block-underfilled`
- `heading-stack-gap-too-tight`
- `heading-scale-too-flat`
- `control-cluster-overcrowded`
- `reading-measure-too-wide`
- `spacing-scale-fragmented`
- `spacing-token-drift`
- `typography-ramp-fragmented`
- `typography-ramp-drift`
- `radius-shadow-token-drift`
- `hit-target-below-system-minimum`
- `chart-label-gap-too-tight`
- `chart-annotation-on-mark`
- `hero-split-balance`
- `media-cropped-in-opening-band`
- `panel-underfilled-vertical`

Many of these advisories include concrete geometry such as:

- bounding boxes
- visible rects
- unused-space rectangles
- line-width ratios
- gap measurements
- viewport intervals

That is intentional. The tool is designed to tell an agent where the wasted or crowded space is, not just that something “feels off.”

## Media and Chart Support

`cassius2` currently supports:

- text wrap verification for constrained copy
- real `<img>` load and scale checks
- DOM/SVG chart readability checks
- live chart spacing advisories for labels and annotations

Current chart/media support is strongest when the chart is DOM- or SVG-based. `canvas` chart semantics are not a focus of the current implementation.

## Showcase Examples

There are three main example SPAs:

- [`/Users/ztaylor/repos/workspaces/cassius2/examples/kanban-spa`](/Users/ztaylor/repos/workspaces/cassius2/examples/kanban-spa)
- [`/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa`](/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa)
- [`/Users/ztaylor/repos/workspaces/cassius2/examples/chart-lab-spa`](/Users/ztaylor/repos/workspaces/cassius2/examples/chart-lab-spa)

Each example:

- is a real TypeScript SPA
- includes a `cassius2` ruleset
- can be built locally
- can be checked with `npm run check:ui`
- writes reports and repair artifacts under its own `out/cassius2/`

## Stress Catalog

The repo also includes a 10-example stress catalog under [`/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog`](/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog).

It covers:

- marketing heroes
- dense admin tables
- chart dashboards
- modal stacks
- utility-class boards
- shadow DOM and web components
- editorial layouts
- partial DOM-swap workspaces
- live queue boards
- commerce PDPs

Run it with:

```bash
.venv/bin/python examples/stress-catalog/scripts/check_catalog.py
```

Each catalog entry writes:

- `report.json`
- `repair-bundle.json`
- `repair-prompt.md`
- artifacts

under `examples/stress-catalog/out/<entry-id>/`.

## Baselines and Score Governance

The repo includes two layers above raw verifier output:

### Baseline harness

Located under [`/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines`](/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines).

This runs paired bad-vs-corrected variants and checks whether the corrected version actually scores higher. It is how the project tracks verifier blind spots and confirms that new signals improve coverage for the right reason.

Run:

```bash
.venv/bin/python examples/stress-catalog/scripts/score_baselines.py
```

### UI suite scorecard

Located under [`/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/scoring`](/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/scoring).

This is a Saaspo-inspired topology that grades the examples across dimensions like:

- `working_surface`
- `visual_balance`
- `hero_utilization`
- `reading_comfort`
- `spacing_rhythm`
- `interaction_readiness`
- `media_legibility`
- `data_legibility`
- `commerce_density`

Run:

```bash
.venv/bin/python examples/stress-catalog/scripts/score_ui_suite.py
```

### Governance

The score method is intentionally guarded so it cannot be quietly softened to make the suite look better.

Run:

```bash
.venv/bin/python examples/stress-catalog/scripts/verify_scoring_governance.py
```

## Typical LLM Workflow

The intended loop looks like this:

1. Generate or edit UI code.
2. Run the app locally.
3. Run `cassius2 check`.
4. Read `repair-bundle.json` and `repair-prompt.md`.
5. Patch the UI instead of touching the score method.
6. Re-run the same checks and confirm:
   - blocking targets disappear
   - advisory pressure drops
   - the suite score improves

In practice, the best downstream input for an LLM is:

- `repair-bundle.json`
- `repair-prompt.md`
- the relevant screenshot artifact
- the ruleset file

not the raw `report.json` alone.

## Development

Useful commands:

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m ruff check src tests examples/stress-catalog/scripts
.venv/bin/python -m cassius2.cli.main calibrate --manifest examples/stress-catalog/calibration/manifest.yaml --out examples/stress-catalog/calibration/out
.venv/bin/python examples/stress-catalog/scripts/check_catalog.py
.venv/bin/python examples/stress-catalog/scripts/score_baselines.py
.venv/bin/python examples/stress-catalog/scripts/score_ui_suite.py
.venv/bin/python examples/stress-catalog/scripts/verify_calibration_governance.py
.venv/bin/python examples/stress-catalog/scripts/verify_scoring_governance.py
```

Example app verification:

```bash
cd examples/kanban-spa && npm run check:ui
cd examples/launch-room-spa && npm run check:ui
cd examples/chart-lab-spa && npm run check:ui
```

## Current Limits

The current system is strong at browser-grounded layout and state verification. It is weaker at:

- aesthetic taste
- brand coherence
- canvas-native chart semantics
- full vision-model critique
- proof-backed layout guarantees

Those are deliberate boundaries for now. The current priority is to make the runtime verifier, repair bundle, and score loop reliable enough that example UIs can improve without moving the goalposts.

## Status

This repo is no longer just a scaffold. It now has:

- a usable runtime verifier
- a growing repair-oriented report surface
- showcase SPAs that are actively improved with `cassius2`
- a stress catalog and score topology
- governance to keep the scoring honest

If you want to understand the present system, start with:

- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/cli/main.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/cli/main.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/debug/repair.py`](/Users/ztaylor/repos/workspaces/cassius2/src/cassius2/debug/repair.py)
- [`/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/scoring/out/scorecard.json`](/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/scoring/out/scorecard.json)
