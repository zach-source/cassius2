# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/chart-dashboard.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/chart-dashboard-spacing-corrected`
- Blocking repair targets: 0
- Advisory findings: 1

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run `cassius2 check` and confirm the blocking targets disappear.

## Advisories
- `reading-measure-too-wide` on `#document` across widths [1180]: A long first-view copy block uses a wide reading measure that can reduce scanability.
