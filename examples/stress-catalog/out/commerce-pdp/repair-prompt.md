# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/commerce-pdp.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/out/commerce-pdp`
- Replay manifest: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/out/commerce-pdp/run-manifest.json`
- Design config: `<none>`
- Calibration: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/calibration.json`
- Blocking repair targets: 0
- Advisory findings: 5

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run the recorded manifest so the next result is comparable to this one.

## Score Pressure
- `spacing_rhythm` (5.28): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:spacing-scale-fragmented`
  Focus selectors: `#pdp-root > section:nth-of-type(2) > section > div > div:nth-of-type(1)`, `#pdp-root`, `#pdp-root > section:nth-of-type(1) > div > aside`
  Metric targets: Replace off-grid spacing values [5, 10, 18, 30] with a cleaner 4px-derived scale. ; Replace off-grid spacing values [14, 18, 22, 30] with a cleaner 4px-derived scale. ; Replace off-grid spacing values [14, 15, 18, 22, 30] with a cleaner 4px-derived scale.
  Suggested moves: Swap 6/10/14px values for 8/12/16px equivalents in the first view. ; Snap first-view gaps and paddings to a single 4px-derived scale. ; Normalize eyebrow-to-heading stacks before changing component sizes.
- `visual_balance` (1.95): Use width and height more intentionally instead of leaving hollow bands.
  Current triggers: `advisory:chrome-overweight`
  Focus selectors: `#buy-box`
  Metric targets: Reduce opening chrome by about 205px at widths [390] so the working surface starts above the first 45% of the viewport.
  Suggested moves: Merge top controls into denser rows before shrinking any interactive targets. ; Narrow oversized title bands or make the heading line do more horizontal work inside them. ; Prefer one intentional hero band over multiple shallow rows competing for height.
- `working_surface` (1.95): Bring the primary working surface into the first viewport sooner.
  Current triggers: `advisory:chrome-overweight`
  Focus selectors: `#buy-box`
  Metric targets: Reduce opening chrome by about 205px at widths [390] so the working surface starts above the first 45% of the viewport.
  Suggested moves: Merge top controls into denser rows before shrinking any interactive targets. ; Remove or merge opening rows before the main surface instead of shrinking hit targets. ; Compress filters, status chips, and secondary chrome until the first working block arrives earlier.
- `reading_comfort` (1.79): Reduce overly long lines and keep reading measure more controlled.
  Current triggers: `advisory:reading-measure-too-wide`
  Focus selectors: `#document`
  Metric targets: Bring the longest first-view line ratio from 0.73 down to 0.75 or less at width 390px.
  Suggested moves: Shorten opening ledes or constrain their max width instead of shrinking the whole layout. ; Shorten or split long first-view copy instead of reducing the whole layout scale. ; Constrain opening copy blocks so their longest lines stay closer to a readable measure.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `chrome-overweight` on `#buy-box` across widths [390]: The page chrome above the likely working surface consumes a large share of the first viewport. Trust `None` (precision None, recall None, samples None).
- `reading-measure-too-wide` on `#document` across widths [390]: A long first-view copy block uses a wide reading measure that can reduce scanability. Trust `None` (precision None, recall None, samples None).
- `spacing-scale-fragmented` on `#pdp-root > section:nth-of-type(2) > section > div > div:nth-of-type(1)` across widths [390, 690]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven. Trust `None` (precision None, recall None, samples None).
- `spacing-scale-fragmented` on `#pdp-root` across widths [990]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven. Trust `None` (precision None, recall None, samples None).
- `spacing-scale-fragmented` on `#pdp-root > section:nth-of-type(1) > div > aside` across widths [1290]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven. Trust `None` (precision None, recall None, samples None).
