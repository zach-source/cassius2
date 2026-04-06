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
  - screenshot artifacts keyed by scenario and viewport
- root-cause classification and blame localization
- non-blocking first-view advisories
- a score topology and governance layer for continuous UI grading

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

## Outputs

`cassius2 check --out-dir ...` writes:

- `report.json`
- `repair-bundle.json`
- `repair-prompt.md`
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

### `repair-bundle.json`

This is the preferred agent-facing interface. It aggregates repair targets and advisory pressure into a shape an LLM can use without re-deriving the run context.

### `repair-prompt.md`

This is a generic prompt scaffold for repair loops. It now includes:

- blocking targets
- scenario divergence details
- likely files and selectors
- `Score Pressure`
- `Green But Still Weak` guidance for green-but-low-scoring runs
- metric targets and suggested moves derived from the active advisories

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
- `typography-ramp-fragmented`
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
.venv/bin/python examples/stress-catalog/scripts/check_catalog.py
.venv/bin/python examples/stress-catalog/scripts/score_baselines.py
.venv/bin/python examples/stress-catalog/scripts/score_ui_suite.py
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
