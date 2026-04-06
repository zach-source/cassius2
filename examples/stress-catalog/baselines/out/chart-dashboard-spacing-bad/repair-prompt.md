# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/chart-dashboard.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/chart-dashboard-spacing-bad`
- Blocking repair targets: 0
- Advisory findings: 3

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run `cassius2 check` and confirm the blocking targets disappear.

## Advisories
- `chart-annotation-on-mark` on `main > section:nth-of-type(2) > article:nth-of-type(2) > div > svg` across widths [1180]: A chart annotation sits on or too near the plotted line, which makes the data mark harder to read.
- `chart-label-gap-too-tight` on `main > section:nth-of-type(2) > article:nth-of-type(1) > div > svg` across widths [1180]: A chart label sits too close to its bar, which reduces legibility between the mark and its caption.
- `reading-measure-too-wide` on `#document` across widths [1180]: A long first-view copy block uses a wide reading measure that can reduce scanability.
