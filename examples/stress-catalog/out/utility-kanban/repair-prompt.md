# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/utility-kanban.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/out/utility-kanban`
- Replay manifest: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/out/utility-kanban/run-manifest.json`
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
- `spacing_rhythm` (3.62): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:heading-stack-gap-too-tight`, `advisory:spacing-scale-fragmented`
  Focus selectors: `html > body > main > section:nth-of-type(1) > div:nth-of-type(1)`, `#utility-root`
  Metric targets: Normalize eyebrow-to-heading gap toward 6-12px; current observed gap is 0.00px. ; Replace off-grid spacing values [14, 18, 22] with a cleaner 4px-derived scale.
  Suggested moves: Tighten the eyebrow/title stack instead of increasing overall header height. ; Swap 6/10/14px values for 8/12/16px equivalents in the first view. ; Snap first-view gaps and paddings to a single 4px-derived scale.
- `visual_balance` (1.95): Use width and height more intentionally instead of leaving hollow bands.
  Current triggers: `advisory:chrome-overweight`
  Focus selectors: `[data-cassius-surface="working"]`
  Metric targets: Reduce opening chrome by about 208px at widths [390, 690] so the working surface starts above the first 45% of the viewport.
  Suggested moves: Merge top controls into denser rows before shrinking any interactive targets. ; Narrow oversized title bands or make the heading line do more horizontal work inside them. ; Prefer one intentional hero band over multiple shallow rows competing for height.
- `working_surface` (1.95): Bring the primary working surface into the first viewport sooner.
  Current triggers: `advisory:chrome-overweight`
  Focus selectors: `[data-cassius-surface="working"]`
  Metric targets: Reduce opening chrome by about 208px at widths [390, 690] so the working surface starts above the first 45% of the viewport.
  Suggested moves: Merge top controls into denser rows before shrinking any interactive targets. ; Remove or merge opening rows before the main surface instead of shrinking hit targets. ; Compress filters, status chips, and secondary chrome until the first working block arrives earlier.
- `reading_comfort` (1.79): Reduce overly long lines and keep reading measure more controlled.
  Current triggers: `advisory:reading-measure-too-wide`
  Focus selectors: `#document`
  Metric targets: Bring the longest first-view line ratio from 0.80 down to 0.75 or less at width 390px.
  Suggested moves: Shorten opening ledes or constrain their max width instead of shrinking the whole layout. ; Shorten or split long first-view copy instead of reducing the whole layout scale. ; Constrain opening copy blocks so their longest lines stay closer to a readable measure.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `chrome-overweight` on `[data-cassius-surface="working"]` across widths [390, 690]: The page chrome above the likely working surface consumes a large share of the first viewport. Trust `None` (precision None, recall None, samples None).
- `heading-stack-gap-too-tight` on `#utility-title` across widths [390, 690, 990, 1290]: The eyebrow label and heading are stacked with too little vertical separation, so the title cluster reads as cramped. Trust `medium` (precision 1.0, recall 1.0, samples 2).
- `reading-measure-too-wide` on `#document` across widths [390, 690]: A long first-view copy block uses a wide reading measure that can reduce scanability. Trust `None` (precision None, recall None, samples None).
- `spacing-scale-fragmented` on `#utility-root` across widths [690, 990, 1290]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven. Trust `None` (precision None, recall None, samples None).
