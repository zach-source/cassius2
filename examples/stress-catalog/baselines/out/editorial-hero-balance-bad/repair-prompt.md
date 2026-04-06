# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/editorial-story.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/editorial-hero-balance-bad`
- Blocking repair targets: 0
- Advisory findings: 3

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run `cassius2 check` and confirm the blocking targets disappear.

## Advisories
- `heading-stack-gap-too-tight` on `#story-title` across widths [1180]: The eyebrow label sits too far from its heading, which weakens the title stack rhythm.
- `hero-split-balance` on `html > body > main > section:nth-of-type(1)` across widths [1180]: The opening hero splits copy and media into an imbalanced column ratio, leaving one side too narrow for the available width.
  Unused space in `html > body > main > section:nth-of-type(1)`: (x=342.17, y=547, w=79.42, h=320.69)
- `media-cropped-in-opening-band` on `#story-image` across widths [1180]: The opening-band media is partially cropped by the first viewport, so the hero visual is not fully visible on load.
