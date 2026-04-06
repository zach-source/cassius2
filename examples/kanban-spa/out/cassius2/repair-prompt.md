# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/kanban-spa/rules/kanban-board.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/kanban-spa/out/cassius2`
- Blocking repair targets: 0
- Advisory findings: 4

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run `cassius2 check` and confirm the blocking targets disappear.

## Score Pressure
- `visual_balance` (3.53): Use width and height more intentionally instead of leaving hollow bands.
  Current triggers: `advisory:typography-ramp-fragmented`, `advisory:heading-block-underfilled`
  Focus selectors: `#task-card-ds-intake-1 > div:nth-of-type(1) > span:nth-of-type(1)`, `div > div > main > section > div:nth-of-type(1)`
  Metric targets: Collapse the opening type ramp from [12, 14, 15, 16, 24, 29] into fewer, cleaner steps. ; Raise heading fill from 0.55 to at least 0.45 and reclaim the 264px unused band.
  Suggested moves: Collapse 13px and 14px micro-steps into one body-support size and keep larger jumps for titles. ; Either narrow the title band or widen the heading line with a longer, less broken title. ; Narrow oversized title bands or make the heading line do more horizontal work inside them.
- `spacing_rhythm` (3.49): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:spacing-scale-fragmented`, `advisory:typography-ramp-fragmented`
  Focus selectors: `#lane-design > header`, `#task-card-ds-intake-1 > div:nth-of-type(1) > span:nth-of-type(1)`
  Metric targets: Replace off-grid spacing values [6, 7, 10, 14] with a cleaner 4px-derived scale. ; Collapse the opening type ramp from [12, 14, 15, 16, 24, 29] into fewer, cleaner steps.
  Suggested moves: Swap 6/10/14px values for 8/12/16px equivalents in the first view. ; Collapse 13px and 14px micro-steps into one body-support size and keep larger jumps for titles. ; Snap first-view gaps and paddings to a single 4px-derived scale.
- `hero_utilization` (1.8): Make the opening hero fill its container with stronger copy and media balance.
  Current triggers: `advisory:heading-block-underfilled`
  Focus selectors: `div > div > main > section > div:nth-of-type(1)`
  Metric targets: Raise heading fill from 0.55 to at least 0.45 and reclaim the 264px unused band.
  Suggested moves: Either narrow the title band or widen the heading line with a longer, less broken title. ; Broaden the opening copy or add a short support line when the heading leaves a large unused region. ; Keep hero copy and media balanced rather than leaving one side hollow.
- `reading_comfort` (1.79): Reduce overly long lines and keep reading measure more controlled.
  Current triggers: `advisory:reading-measure-too-wide`
  Focus selectors: `#document`
  Metric targets: Bring the longest first-view line ratio from 0.83 down to 0.75 or less at width 390px.
  Suggested moves: Shorten opening ledes or constrain their max width instead of shrinking the whole layout. ; Shorten or split long first-view copy instead of reducing the whole layout scale. ; Constrain opening copy blocks so their longest lines stay closer to a readable measure.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `reading-measure-too-wide` on `#document` across widths [390, 540, 690]: A long first-view copy block uses a wide reading measure that can reduce scanability.
- `spacing-scale-fragmented` on `#lane-design > header` across widths [390, 540, 690, 840, 1140, 1290, 1440]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven.
- `typography-ramp-fragmented` on `#task-card-ds-intake-1 > div:nth-of-type(1) > span:nth-of-type(1)` across widths [840, 1140, 1290]: The first view uses many closely spaced font sizes instead of a cleaner type ramp, which can blur hierarchy.
- `heading-block-underfilled` on `main > section > div:nth-of-type(1) > div:nth-of-type(1) > h2` across widths [990, 1140, 1290, 1440]: This heading wraps into a narrower measure than its own container requires, leaving usable horizontal space inside the heading block.
  Unused space in `div > div > main > section > div:nth-of-type(1)`: (x=356.92, y=452.56, w=264.06, h=67.22)
