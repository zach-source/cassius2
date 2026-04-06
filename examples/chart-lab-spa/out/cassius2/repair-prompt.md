# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/chart-lab-spa/rules/chart-lab.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/chart-lab-spa/out/cassius2`
- Replay manifest: `/Users/ztaylor/repos/workspaces/cassius2/examples/chart-lab-spa/out/cassius2/run-manifest.json`
- Design config: `<none>`
- Calibration: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/calibration.json`
- Blocking repair targets: 0
- Advisory findings: 4

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run the recorded manifest so the next result is comparable to this one.

## Score Pressure
- `visual_balance` (5.33): Use width and height more intentionally instead of leaving hollow bands.
  Current triggers: `advisory:chrome-overweight`, `advisory:heading-block-underfilled`
  Focus selectors: `#chart-grid`, `body > div > div > header > div:nth-of-type(1)`
  Metric targets: Reduce opening chrome by about 7px at widths [390, 540, 690, 840, 990, 1440] so the working surface starts above the first 45% of the viewport. ; Raise heading fill from 0.58 to at least 0.45 and reclaim the 201px unused band. ; Raise heading fill from 0.39 to at least 0.45 and reclaim the 420px unused band.
  Suggested moves: Merge top controls into denser rows before shrinking any interactive targets. ; Either narrow the title band or widen the heading line with a longer, less broken title. ; Narrow oversized title bands or make the heading line do more horizontal work inside them.
- `hero_utilization` (3.6): Make the opening hero fill its container with stronger copy and media balance.
  Current triggers: `advisory:heading-block-underfilled`
  Focus selectors: `body > div > div > header > div:nth-of-type(1)`, `#chart-grid`
  Metric targets: Raise heading fill from 0.58 to at least 0.45 and reclaim the 201px unused band. ; Raise heading fill from 0.39 to at least 0.45 and reclaim the 420px unused band.
  Suggested moves: Either narrow the title band or widen the heading line with a longer, less broken title. ; Broaden the opening copy or add a short support line when the heading leaves a large unused region. ; Keep hero copy and media balanced rather than leaving one side hollow.
- `reading_comfort` (1.79): Reduce overly long lines and keep reading measure more controlled.
  Current triggers: `advisory:reading-measure-too-wide`
  Focus selectors: `#document`
  Metric targets: Bring the longest first-view line ratio from 0.87 down to 0.75 or less at width 390px.
  Suggested moves: Shorten opening ledes or constrain their max width instead of shrinking the whole layout. ; Shorten or split long first-view copy instead of reducing the whole layout scale. ; Constrain opening copy blocks so their longest lines stay closer to a readable measure.
- `working_surface` (1.73): Bring the primary working surface into the first viewport sooner.
  Current triggers: `advisory:chrome-overweight`
  Focus selectors: `#chart-grid`
  Metric targets: Reduce opening chrome by about 7px at widths [390, 540, 690, 840, 990, 1440] so the working surface starts above the first 45% of the viewport.
  Suggested moves: Merge top controls into denser rows before shrinking any interactive targets. ; Remove or merge opening rows before the main surface instead of shrinking hit targets. ; Compress filters, status chips, and secondary chrome until the first working block arrives earlier.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `chrome-overweight` on `#chart-grid` across widths [390, 540, 690, 840, 990, 1440]: The page chrome above the likely working surface consumes a large share of the first viewport. Trust `None` (precision None, recall None, samples None).
- `reading-measure-too-wide` on `#document` across widths [390, 540, 690]: A long first-view copy block uses a wide reading measure that can reduce scanability. Trust `None` (precision None, recall None, samples None).
- `heading-block-underfilled` on `div > div > header > div:nth-of-type(1) > h1` across widths [690]: This heading wraps into a narrower measure than its own container requires, leaving usable horizontal space inside the heading block. Trust `None` (precision None, recall None, samples None).
  Unused space in `body > div > div > header > div:nth-of-type(1)`: (x=288.3, y=28, w=200.7, h=119.91)
- `heading-block-underfilled` on `main > section > article:nth-of-type(2) > div:nth-of-type(1) > h2` across widths [1140]: This heading wraps into a narrower measure than its own container requires, leaving usable horizontal space inside the heading block. Trust `None` (precision None, recall None, samples None).
  Unused space in `#chart-grid`: (x=316.16, y=617.13, w=420.2, h=103.22)
