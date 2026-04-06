# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa/rules/launch-room.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa/out/cassius2`
- Replay manifest: `/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa/out/cassius2/run-manifest.json`
- Design config: `/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa/cassius.design.yaml`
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
- `hero_utilization` (3.6): Make the opening hero fill its container with stronger copy and media balance.
  Current triggers: `advisory:heading-block-underfilled`
  Focus selectors: `section > div:nth-of-type(4) > div > section:nth-of-type(1) > div:nth-of-type(1)`, `#timeline-scroll`
  Metric targets: Raise heading fill from 0.62 to at least 0.45 and reclaim the 91px unused band. ; Raise heading fill from 0.30 to at least 0.45 and reclaim the 559px unused band.
  Suggested moves: Either narrow the title band or widen the heading line with a longer, less broken title. ; Broaden the opening copy or add a short support line when the heading leaves a large unused region. ; Keep hero copy and media balanced rather than leaving one side hollow.
- `visual_balance` (3.6): Use width and height more intentionally instead of leaving hollow bands.
  Current triggers: `advisory:heading-block-underfilled`
  Focus selectors: `section > div:nth-of-type(4) > div > section:nth-of-type(1) > div:nth-of-type(1)`, `#timeline-scroll`
  Metric targets: Raise heading fill from 0.62 to at least 0.45 and reclaim the 91px unused band. ; Raise heading fill from 0.30 to at least 0.45 and reclaim the 559px unused band.
  Suggested moves: Either narrow the title band or widen the heading line with a longer, less broken title. ; Narrow oversized title bands or make the heading line do more horizontal work inside them. ; Prefer one intentional hero band over multiple shallow rows competing for height.
- `reading_comfort` (1.79): Reduce overly long lines and keep reading measure more controlled.
  Current triggers: `advisory:reading-measure-too-wide`
  Focus selectors: `#document`
  Metric targets: Bring the longest first-view line ratio from 0.88 down to 0.75 or less at width 390px.
  Suggested moves: Shorten opening ledes or constrain their max width instead of shrinking the whole layout. ; Shorten or split long first-view copy instead of reducing the whole layout scale. ; Constrain opening copy blocks so their longest lines stay closer to a readable measure.
- `spacing_rhythm` (1.76): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:spacing-token-drift`
  Focus selectors: `[data-cassius-slot="toolbar-copy"] > p:nth-of-type(1)`
  Suggested moves: Snap first-view gaps and paddings to a single 4px-derived scale. ; Normalize eyebrow-to-heading stacks before changing component sizes.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `reading-measure-too-wide` on `#document` across widths [390, 540, 690, 840]: A long first-view copy block uses a wide reading measure that can reduce scanability. Trust `None` (precision None, recall None, samples None).
- `spacing-token-drift` on `[data-cassius-slot="toolbar-copy"] > p:nth-of-type(1)` across widths [540, 690, 990, 1440]: The first view uses several spacing values that drift off the configured spacing scale. Trust `None` (precision None, recall None, samples None).
- `heading-block-underfilled` on `#track-narrative-title` across widths [840, 990, 1290, 1440]: This heading wraps into a narrower measure than its own container requires, leaving usable horizontal space inside the heading block. Trust `None` (precision None, recall None, samples None).
  Unused space in `section > div:nth-of-type(4) > div > section:nth-of-type(1) > div:nth-of-type(1)`: (x=225.88, y=255.52, w=91.13, h=49.38)
- `heading-block-underfilled` on `#track-pipeline-title` across widths [1290, 1440]: This heading wraps into a narrower measure than its own container requires, leaving usable horizontal space inside the heading block. Trust `None` (precision None, recall None, samples None).
  Unused space in `#timeline-scroll`: (x=295.64, y=476.33, w=558.95, h=60.27)
