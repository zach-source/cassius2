# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/utility-kanban.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/utility-kanban-density-bad`
- Blocking repair targets: 0
- Advisory findings: 3

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run `cassius2 check` and confirm the blocking targets disappear.

## Advisories
- `heading-stack-gap-too-tight` on `#utility-title` across widths [1290]: The eyebrow label and heading are stacked with too little vertical separation, so the title cluster reads as cramped.
- `heading-stack-gap-too-tight` on `main > section:nth-of-type(2) > div:nth-of-type(1) > div:nth-of-type(1) > h2` across widths [1290]: The eyebrow label and heading are stacked with too little vertical separation, so the title cluster reads as cramped.
- `spacing-scale-fragmented` on `#utility-root` across widths [1290]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven.
