# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/web-components-lab.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/web-components-hero-fill-bad`
- Blocking repair targets: 0
- Advisory findings: 3

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run `cassius2 check` and confirm the blocking targets disappear.

## Advisories
- `headline-measure-too-narrow` on `#wc-title` across widths [1080]: The primary heading wraps into a narrow column even though the opening band has unused width, which makes the headline feel cramped.
  Unused space in `html > body > main > section:nth-of-type(1)`: (x=291.41, y=60, w=774.59, h=224.88)
- `hero-band-underfilled` on `html > body > main > section:nth-of-type(1)` across widths [1080]: The first band leaves a large unused region to the right of its visible content, so the opening layout underuses available width.
  Unused space in `html > body > main > section:nth-of-type(1)`: (x=291.41, y=20, w=774.59, h=279.34)
  Container vs content bounds: (x=14, y=20, w=1052, h=279.34) vs (x=39, y=43, w=252.41, h=241.88)
- `spacing-scale-fragmented` on `#document > html:nth-of-type(2) > body > main` across widths [1080]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven.
