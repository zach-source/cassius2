# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/rules/state-bridge.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/state-bridge-bad`
- Replay manifest: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/state-bridge-bad/run-manifest.json`
- Design config: `<none>`
- Calibration: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/calibration.json`
- Blocking repair targets: 1
- Advisory findings: 6

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run the recorded manifest so the next result is comparable to this one.

## Score Pressure
- `hero_utilization` (7.16): Make the opening hero fill its container with stronger copy and media balance.
  Current triggers: `advisory:headline-measure-too-narrow`, `advisory:hero-band-underfilled`
  Focus selectors: `[data-cassius-slot="hero"]`, `html > body > main > section:nth-of-type(1)`
  Metric targets: Raise heading line fill from 0.38 to at least 0.55 in the opening band. ; Reclaim the 371px unused hero region on the opening band. ; Reclaim the 425px unused hero region on the opening band.
  Suggested moves: Let the headline occupy more of its container before adding more decorative chrome. ; Use the opening band for either stronger copy or denser supporting content rather than leaving it hollow. ; Broaden the opening copy or add a short support line when the heading leaves a large unused region.
- `spacing_rhythm` (3.62): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:heading-stack-gap-too-tight`, `advisory:spacing-scale-fragmented`
  Focus selectors: `#state-board`, `#document > html:nth-of-type(2) > body > main`
  Metric targets: Normalize eyebrow-to-heading gap toward 6-12px; current observed gap is 14.00px. ; Replace off-grid spacing values [14, 18, 22] with a cleaner 4px-derived scale.
  Suggested moves: Tighten the eyebrow/title stack instead of increasing overall header height. ; Swap 6/10/14px values for 8/12/16px equivalents in the first view. ; Snap first-view gaps and paddings to a single 4px-derived scale.
- `visual_balance` (3.6): Use width and height more intentionally instead of leaving hollow bands.
  Current triggers: `advisory:hero-band-underfilled`
  Focus selectors: `[data-cassius-slot="hero"]`, `html > body > main > section:nth-of-type(1)`
  Metric targets: Reclaim the 371px unused hero region on the opening band. ; Reclaim the 425px unused hero region on the opening band.
  Suggested moves: Use the opening band for either stronger copy or denser supporting content rather than leaving it hollow. ; Narrow oversized title bands or make the heading line do more horizontal work inside them. ; Prefer one intentional hero band over multiple shallow rows competing for height.
- `reading_comfort` (3.56): Reduce overly long lines and keep reading measure more controlled.
  Current triggers: `advisory:headline-measure-too-narrow`
  Focus selectors: `[data-cassius-slot="hero"]`, `html > body > main > section:nth-of-type(1)`
  Metric targets: Raise heading line fill from 0.38 to at least 0.55 in the opening band.
  Suggested moves: Let the headline occupy more of its container before adding more decorative chrome. ; Shorten or split long first-view copy instead of reducing the whole layout scale. ; Constrain opening copy blocks so their longest lines stay closer to a readable measure.

## Priority 1: bridge-selected-state
- Scenario: `initial`
- Intent: The explicit bridge state should expose the selected work item.
- Root cause: `grid-track-squeeze` (confidence 0.8)
- Trust: `medium` (precision 1.0, recall 1.0, samples 2)
- Failure: `app-state-mismatch` / `app-state-equals`
- Reproduce at width: `960`
- Suspect selector: `#document > html:nth-of-type(2) > body > main`
- Component selector: `<none>`
- Contract origin: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/rules/state-bridge.yaml`
- Component id: `<none>`
- Host id: `<none>`
- Artifact: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/state-bridge-bad/artifacts/viewport-960-initial-bridge-selected-state-snapshot.png`
- Blame candidates: `#document > html:nth-of-type(2) > body > main`, `[data-cassius-surface="working"]`, `#state-board`, `.board`
- Likely files: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/pages/state-bridge-board.html`, `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/pages/utility-kanban.html`, `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/pages/no-bridge-board.html`, `/Users/ztaylor/repos/workspaces/cassius2/tests/fixtures/pages/visual-balanced-surface.html`, `/Users/ztaylor/repos/workspaces/cassius2/tests/fixtures/pages/visual-below-fold.html`
- Scenario files: `<none>`
- Replay: `cassius2 check --replay-manifest /Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/state-bridge-bad/run-manifest.json`
- Signal key: `blocking:app-state-equals:app-state-mismatch`
- Critique: The bridge state disagrees with the expected application state after the scenario completed.
- Score dimensions under pressure: `interaction_readiness`
- Success conditions:
  - The explicit bridge state should expose the selected work item.
  - Re-run widths 960 and confirm this target disappears.
  - `app-state-equals` should pass for `bridge-selected-state`.

## Advisories
- `heading-stack-gap-too-tight` on `#selected-title` across widths [960]: The eyebrow label sits too far from its heading, which weakens the title stack rhythm. Trust `medium` (precision 1.0, recall 1.0, samples 2).
- `headline-measure-too-narrow` on `[data-cassius-slot="hero"] > h1` across widths [960]: The primary heading wraps into a narrow column even though the opening band has unused width, which makes the headline feel cramped. Trust `None` (precision None, recall None, samples None).
  Unused space in `[data-cassius-slot="hero"]`: (x=396.953125, y=66.265625, w=549.046875, h=165.875)
- `headline-measure-too-narrow` on `html > body > main > section:nth-of-type(1) > h1` across widths [960]: The primary heading wraps into a narrow column even though the opening band has unused width, which makes the headline feel cramped. Trust `None` (precision None, recall None, samples None).
  Unused space in `html > body > main > section:nth-of-type(1)`: (x=396.95, y=66.27, w=549.05, h=165.88)
- `hero-band-underfilled` on `[data-cassius-slot="hero"]` across widths [960]: The first band leaves a large unused region to the right of its visible content, so the opening layout underuses available width. Trust `None` (precision None, recall None, samples None).
  Unused space in `[data-cassius-slot="hero"]`: (x=575.234375, y=47.0, w=370.765625, h=235.765625)
  Container vs content bounds: (x=14.0, y=24.0, w=932.0, h=281.765625) vs (x=37.0, y=47.0, w=538.234375, h=235.765625)
- `hero-band-underfilled` on `html > body > main > section:nth-of-type(1)` across widths [960]: The first band leaves a large unused region to the right of its visible content, so the opening layout underuses available width. Trust `None` (precision None, recall None, samples None).
  Unused space in `html > body > main > section:nth-of-type(1)`: (x=521.11, y=24, w=424.89, h=281.77)
  Container vs content bounds: (x=14, y=24, w=932, h=281.77) vs (x=37, y=47, w=484.11, h=234.77)
- `spacing-scale-fragmented` on `#document > html:nth-of-type(2) > body > main` across widths [960]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven. Trust `None` (precision None, recall None, samples None).
