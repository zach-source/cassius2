# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/commerce-pdp.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/commerce-pdp-slack-bad`
- Blocking repair targets: 0
- Advisory findings: 4

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run `cassius2 check` and confirm the blocking targets disappear.

## Advisories
- `heading-stack-gap-too-tight` on `body > main > section:nth-of-type(2) > aside > h2` across widths [1280]: The eyebrow label sits too far from its heading, which weakens the title stack rhythm.
- `headline-measure-too-narrow` on `#pdp-title` across widths [1280]: The primary heading wraps into a narrow column even though the opening band has unused width, which makes the headline feel cramped.
  Unused space in `html > body > main > section:nth-of-type(1)`: (x=324.64, y=58, w=941.36, h=367.94)
- `hero-band-underfilled` on `html > body > main > section:nth-of-type(1)` across widths [1280]: The first band leaves a large unused region to the right of its visible content, so the opening layout underuses available width.
  Unused space in `html > body > main > section:nth-of-type(1)`: (x=571.2, y=20, w=694.8, h=477.59)
  Container vs content bounds: (x=14, y=20, w=1252, h=477.59) vs (x=39, y=43, w=532.2, h=430.59)
- `spacing-scale-fragmented` on `#pdp-root` across widths [1280]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven.
