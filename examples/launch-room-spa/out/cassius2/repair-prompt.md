# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa/rules/launch-room.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa/out/cassius2`
- Blocking repair targets: 0
- Advisory findings: 5

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run `cassius2 check` and confirm the blocking targets disappear.

## Score Pressure
- `visual_balance` (5.33): Use width and height more intentionally instead of leaving hollow bands.
  Current triggers: `advisory:heading-block-underfilled`, `advisory:typography-ramp-fragmented`
  Focus selectors: `section > div:nth-of-type(4) > div > section:nth-of-type(1) > div:nth-of-type(1)`, `section > div:nth-of-type(4) > div > section:nth-of-type(2) > div:nth-of-type(1)`, `#milestone-narrative-prep-framing > span:nth-of-type(1) > span:nth-of-type(1)`
  Metric targets: Raise heading fill from 0.45 to at least 0.45 and reclaim the 158px unused band. ; Raise heading fill from 0.46 to at least 0.45 and reclaim the 157px unused band. ; Collapse the opening type ramp from [12, 13, 14, 16, 23, 27] into fewer, cleaner steps.
  Suggested moves: Either narrow the title band or widen the heading line with a longer, less broken title. ; Collapse 13px and 14px micro-steps into one body-support size and keep larger jumps for titles. ; Narrow oversized title bands or make the heading line do more horizontal work inside them.
- `hero_utilization` (3.6): Make the opening hero fill its container with stronger copy and media balance.
  Current triggers: `advisory:heading-block-underfilled`
  Focus selectors: `section > div:nth-of-type(4) > div > section:nth-of-type(1) > div:nth-of-type(1)`, `section > div:nth-of-type(4) > div > section:nth-of-type(2) > div:nth-of-type(1)`
  Metric targets: Raise heading fill from 0.45 to at least 0.45 and reclaim the 158px unused band. ; Raise heading fill from 0.46 to at least 0.45 and reclaim the 157px unused band.
  Suggested moves: Either narrow the title band or widen the heading line with a longer, less broken title. ; Broaden the opening copy or add a short support line when the heading leaves a large unused region. ; Keep hero copy and media balanced rather than leaving one side hollow.
- `spacing_rhythm` (3.49): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:spacing-scale-fragmented`, `advisory:typography-ramp-fragmented`
  Focus selectors: `#launch-room-shell > section > section > div:nth-of-type(1) > div:nth-of-type(1) > p:nth-of-type(1)`, `#milestone-narrative-prep-framing > span:nth-of-type(1) > span:nth-of-type(1)`
  Metric targets: Replace off-grid spacing values [2, 6, 10, 11, 14] with a cleaner 4px-derived scale. ; Collapse the opening type ramp from [12, 13, 14, 16, 23, 27] into fewer, cleaner steps.
  Suggested moves: Swap 6/10/14px values for 8/12/16px equivalents in the first view. ; Collapse 13px and 14px micro-steps into one body-support size and keep larger jumps for titles. ; Snap first-view gaps and paddings to a single 4px-derived scale.
- `reading_comfort` (1.79): Reduce overly long lines and keep reading measure more controlled.
  Current triggers: `advisory:reading-measure-too-wide`
  Focus selectors: `#document`
  Metric targets: Bring the longest first-view line ratio from 0.88 down to 0.75 or less at width 390px.
  Suggested moves: Shorten opening ledes or constrain their max width instead of shrinking the whole layout. ; Shorten or split long first-view copy instead of reducing the whole layout scale. ; Constrain opening copy blocks so their longest lines stay closer to a readable measure.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `reading-measure-too-wide` on `#document` across widths [390, 540, 690]: A long first-view copy block uses a wide reading measure that can reduce scanability.
- `spacing-scale-fragmented` on `#launch-room-shell > section > section > div:nth-of-type(1) > div:nth-of-type(1) > p:nth-of-type(1)` across widths [390, 540, 690, 840, 990, 1140, 1290, 1440]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven.
- `heading-block-underfilled` on `#track-narrative-title` across widths [840, 990, 1140, 1290, 1440]: This heading wraps into a narrower measure than its own container requires, leaving usable horizontal space inside the heading block.
  Unused space in `section > div:nth-of-type(4) > div > section:nth-of-type(1) > div:nth-of-type(1)`: (x=189.02, y=247.63, w=157.98, h=69.75)
- `heading-block-underfilled` on `#track-pipeline-title` across widths [840, 990, 1140, 1290, 1440]: This heading wraps into a narrower measure than its own container requires, leaving usable horizontal space inside the heading block.
  Unused space in `section > div:nth-of-type(4) > div > section:nth-of-type(2) > div:nth-of-type(1)`: (x=190.06, y=473.78, w=156.94, h=69.75)
- `typography-ramp-fragmented` on `#milestone-narrative-prep-framing > span:nth-of-type(1) > span:nth-of-type(1)` across widths [1140, 1290, 1440]: The first view uses many closely spaced font sizes instead of a cleaner type ramp, which can blur hierarchy.
