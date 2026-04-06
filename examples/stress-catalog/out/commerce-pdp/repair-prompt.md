# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `examples/stress-catalog/rules/commerce-pdp.yaml`
- Output dir: `examples/stress-catalog/out/commerce-pdp`
- Blocking repair targets: 0
- Advisory findings: 5

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run `cassius2 check` and confirm the blocking targets disappear.

## Score Pressure
- `spacing_rhythm` (5.28): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:spacing-scale-fragmented`
- `visual_balance` (1.95): Use width and height more intentionally instead of leaving hollow bands.
  Current triggers: `advisory:chrome-overweight`
- `working_surface` (1.95): Bring the primary working surface into the first viewport sooner.
  Current triggers: `advisory:chrome-overweight`
- `reading_comfort` (1.79): Reduce overly long lines and keep reading measure more controlled.
  Current triggers: `advisory:reading-measure-too-wide`

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `chrome-overweight` on `#buy-box` across widths [390]: The page chrome above the likely working surface consumes a large share of the first viewport.
- `reading-measure-too-wide` on `#document` across widths [390]: A long first-view copy block uses a wide reading measure that can reduce scanability.
- `spacing-scale-fragmented` on `#pdp-root > section:nth-of-type(2) > section > div > div:nth-of-type(1)` across widths [390, 690]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven.
- `spacing-scale-fragmented` on `#pdp-root` across widths [990]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven.
- `spacing-scale-fragmented` on `#pdp-root > section:nth-of-type(1) > div > aside` across widths [1290]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven.
