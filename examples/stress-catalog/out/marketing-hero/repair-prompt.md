# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/marketing-hero.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/out/marketing-hero`
- Blocking repair targets: 0
- Advisory findings: 4

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run `cassius2 check` and confirm the blocking targets disappear.

## Advisories
- `reading-measure-too-wide` on `#document` across widths [390, 690]: A long first-view copy block uses a wide reading measure that can reduce scanability.
- `spacing-scale-fragmented` on `#hero-root` across widths [390, 690, 990]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven.
- `heading-block-underfilled` on `#hero-title` across widths [990, 1290]: This heading wraps into a narrower measure than its own container requires, leaving usable horizontal space inside the heading block.
  Unused space in `html > body > main > section:nth-of-type(1) > section:nth-of-type(1)`: (x=342.98, y=67, w=205.34, h=208.05)
- `spacing-scale-fragmented` on `#hero-cta` across widths [1290]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven.
