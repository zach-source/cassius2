# Stress Catalog

This catalog adds ten deterministic example pages that push `cassius2` against a wider mix of layout shapes than the current showcase SPAs.

The pages are static HTML files with inline CSS and small scripts where needed. That is intentional: `cassius2` verifies the rendered DOM, geometry, and interaction state, so these examples model backend flavors without requiring ten different app toolchains in the repo.

Each entry pairs:

- a page under `pages/`
- a ruleset under `rules/`
- a backend flavor label in `manifest.json`
- a suggested check configuration for the catalog runner

## Included Backend Flavors

- static marketing site
- admin console
- analytics dashboard
- overlay-heavy app shell
- utility-class board
- web components design system
- editorial SSR-style story page
- HTMX-style partial-swap workspace
- LiveView-style queue board
- commerce product detail page

## Run One Example

```bash
.venv/bin/cassius2 check \
  "file:///ABSOLUTE/PATH/TO/examples/stress-catalog/pages/marketing-hero.html" \
  --rules examples/stress-catalog/rules/marketing-hero.yaml \
  --from-width 390 \
  --to-width 1290 \
  --step 300 \
  --height 900 \
  --out-dir /tmp/cassius2-marketing-hero
```

## Run The Catalog

```bash
.venv/bin/python examples/stress-catalog/scripts/check_catalog.py
```

To run a subset:

```bash
.venv/bin/python examples/stress-catalog/scripts/check_catalog.py \
  --entry marketing-hero \
  --entry modal-stack
```

Outputs are written under `examples/stress-catalog/out/<entry-id>/`.

## Run The Bad-vs-Corrected Baselines

The catalog also includes a paired baseline harness under `baselines/`. Each case materializes a `corrected` and an intentionally `bad` variant from one of the source pages, runs `cassius2` on both, and scores the resulting reports.

```bash
.venv/bin/python examples/stress-catalog/scripts/score_baselines.py
```

Artifacts are written under `examples/stress-catalog/baselines/out/`:

- `scoreboard.json`
- `scoreboard.md`
- generated pages under `generated/`
- per-variant reports under `<case>-corrected/` and `<case>-bad/`

The current baseline is useful in two ways:

- it shows where the verifier already responds to worse layouts
- it exposes coverage gaps when the bad variant scores the same as the corrected one

## Run The Saaspo-Inspired Scorecard

The repo also has a continuous UI scorecard topology under `scoring/`. It grades the current example suite using a SaaS-oriented weighting model derived from common `saaspo.com` archetypes such as landing, product, pricing, dashboard, editorial, and commerce surfaces.

Run it after the examples and baselines have been refreshed:

```bash
.venv/bin/python examples/stress-catalog/scripts/score_ui_suite.py
```

The scoring method is governance-locked. Before merging any scoring change, run:

```bash
.venv/bin/python examples/stress-catalog/scripts/verify_scoring_governance.py
```

If a scoring script, topology file, suite manifest, or baseline manifest changes, the governance file and scoring changelog under `examples/stress-catalog/scoring/` must be updated explicitly.

Outputs are written under `examples/stress-catalog/scoring/out/`:

- `scorecard.json`
- `scorecard.md`

The scorecard combines:

- current UI quality across the showcase SPAs and stress catalog
- baseline coverage from the bad-vs-corrected harness
- a composite score that tells you whether `cassius2` is both shaping stronger UIs and catching the intended regressions

## Run The Calibration Harness

The catalog also carries a trust-first calibration corpus under `calibration/`. Unlike the scorecard, calibration is not about whether an example looks better overall. It is about whether a specific signal fires when it should and stays quiet when it should not.

Run:

```bash
.venv/bin/python -m cassius2.cli.main calibrate \
  --manifest examples/stress-catalog/calibration/manifest.yaml \
  --out examples/stress-catalog/calibration/out
```

Outputs are written under `examples/stress-catalog/calibration/out/`:

- `calibration.json`
- `calibration.md`
- `case-results.json`

Signal keys use a unified format:

- advisories: `advisory:<kind>`
- blocking failures: `blocking:<expectation_kind>:<failure_code>`

Before merging calibration changes, run the separate governance check:

```bash
.venv/bin/python examples/stress-catalog/scripts/verify_calibration_governance.py
```

The calibration corpus also includes first-party instrumentation examples:

- a bridge-backed page using `window.__cassius.getState()` and `getHints()`
- a fallback page with no bridge, so heuristic behavior is still covered
