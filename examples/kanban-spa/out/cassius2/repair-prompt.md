# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/kanban-spa/rules/kanban-board.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/kanban-spa/out/cassius2`
- Replay manifest: `/Users/ztaylor/repos/workspaces/cassius2/examples/kanban-spa/out/cassius2/run-manifest.json`
- Design config: `/Users/ztaylor/repos/workspaces/cassius2/examples/kanban-spa/cassius.design.yaml`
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
- `hero_utilization` (3.61): Make the opening hero fill its container with stronger copy and media balance.
  Current triggers: `advisory:heading-block-underfilled`, `advisory:hero-band-underfilled`
  Focus selectors: `div > div > main > section > div:nth-of-type(1)`, `#masthead-copy`
  Metric targets: Raise heading fill from 0.49 to at least 0.45 and reclaim the 299px unused band. ; Reclaim the 194px unused hero region on the opening band.
  Suggested moves: Either narrow the title band or widen the heading line with a longer, less broken title. ; Use the opening band for either stronger copy or denser supporting content rather than leaving it hollow. ; Broaden the opening copy or add a short support line when the heading leaves a large unused region.
- `visual_balance` (3.61): Use width and height more intentionally instead of leaving hollow bands.
  Current triggers: `advisory:heading-block-underfilled`, `advisory:hero-band-underfilled`
  Focus selectors: `div > div > main > section > div:nth-of-type(1)`, `#masthead-copy`
  Metric targets: Raise heading fill from 0.49 to at least 0.45 and reclaim the 299px unused band. ; Reclaim the 194px unused hero region on the opening band.
  Suggested moves: Either narrow the title band or widen the heading line with a longer, less broken title. ; Use the opening band for either stronger copy or denser supporting content rather than leaving it hollow. ; Narrow oversized title bands or make the heading line do more horizontal work inside them.
- `spacing_rhythm` (1.86): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:heading-stack-gap-too-tight`
  Focus selectors: `#masthead-copy`
  Metric targets: Normalize eyebrow-to-heading gap toward 6-12px; current observed gap is 21.52px.
  Suggested moves: Tighten the eyebrow/title stack instead of increasing overall header height. ; Snap first-view gaps and paddings to a single 4px-derived scale. ; Normalize eyebrow-to-heading stacks before changing component sizes.
- `reading_comfort` (1.79): Reduce overly long lines and keep reading measure more controlled.
  Current triggers: `advisory:reading-measure-too-wide`
  Focus selectors: `#document`
  Metric targets: Bring the longest first-view line ratio from 0.87 down to 0.75 or less at width 390px.
  Suggested moves: Shorten opening ledes or constrain their max width instead of shrinking the whole layout. ; Shorten or split long first-view copy instead of reducing the whole layout scale. ; Constrain opening copy blocks so their longest lines stay closer to a readable measure.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `reading-measure-too-wide` on `#document` across widths [390, 540, 690]: A long first-view copy block uses a wide reading measure that can reduce scanability. Trust `None` (precision None, recall None, samples None).
- `heading-block-underfilled` on `main > section > div:nth-of-type(1) > div:nth-of-type(1) > h2` across widths [990, 1140, 1290, 1440]: This heading wraps into a narrower measure than its own container requires, leaving usable horizontal space inside the heading block. Trust `None` (precision None, recall None, samples None).
  Unused space in `div > div > main > section > div:nth-of-type(1)`: (x=322.34, y=435.17, w=298.64, h=106.72)
- `heading-stack-gap-too-tight` on `div > div > header > div:nth-of-type(1) > h1` across widths [990, 1140, 1290, 1440]: The eyebrow label sits too far from its heading, which weakens the title stack rhythm. Trust `medium` (precision 1.0, recall 1.0, samples 2).
- `hero-band-underfilled` on `#masthead-copy` across widths [990, 1290, 1440]: The first band leaves a large unused region to the right of its visible content, so the opening layout underuses available width. Trust `None` (precision None, recall None, samples None).
  Unused space in `#masthead-copy`: (x=374.64, y=16, w=194.14, h=335.25)
  Container vs content bounds: (x=16, y=16, w=552.78, h=335.25) vs (x=41, y=52.52, w=333.64, h=273.45)
