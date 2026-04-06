# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/chart-lab-spa/rules/chart-lab.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/chart-lab-spa/out/cassius2`
- Blocking repair targets: 0
- Advisory findings: 3

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run `cassius2 check` and confirm the blocking targets disappear.

## Advisories
- `chrome-overweight` on `#chart-grid` across widths [390, 540, 690, 840, 990]: The page chrome above the likely working surface consumes a large share of the first viewport.
- `reading-measure-too-wide` on `#document` across widths [390, 540, 690, 840]: A long first-view copy block uses a wide reading measure that can reduce scanability.
- `typography-ramp-fragmented` on `#chart-grid > article:nth-of-type(1) > div > span:nth-of-type(1)` across widths [390, 540]: The first view uses many closely spaced font sizes instead of a cleaner type ramp, which can blur hierarchy.
