# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/editorial-story.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/editorial-hero-balance-bad`
- Replay manifest: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/editorial-hero-balance-bad/run-manifest.json`
- Design config: `<none>`
- Calibration: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/calibration.json`
- Blocking repair targets: 0
- Advisory findings: 3

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run the recorded manifest so the next result is comparable to this one.

## Score Pressure
- `media_legibility` (1.88): Keep imagery fully visible, scaled well, and clearly placed.
  Current triggers: `advisory:media-cropped-in-opening-band`
  Focus selectors: `html > body > main > section:nth-of-type(1)`
  Suggested moves: Keep first-view media fully visible before tuning surrounding copy. ; Fix cropping and scaling through container geometry instead of stretching the asset.
- `spacing_rhythm` (1.86): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:heading-stack-gap-too-tight`
  Focus selectors: `html > body > main > section:nth-of-type(1)`
  Metric targets: Normalize eyebrow-to-heading gap toward 6-12px; current observed gap is 98.25px.
  Suggested moves: Tighten the eyebrow/title stack instead of increasing overall header height. ; Snap first-view gaps and paddings to a single 4px-derived scale. ; Normalize eyebrow-to-heading stacks before changing component sizes.
- `hero_utilization` (1.85): Make the opening hero fill its container with stronger copy and media balance.
  Current triggers: `advisory:hero-split-balance`
  Focus selectors: `html > body > main > section:nth-of-type(1)`
  Suggested moves: Broaden the opening copy or add a short support line when the heading leaves a large unused region. ; Keep hero copy and media balanced rather than leaving one side hollow.
- `visual_balance` (1.85): Use width and height more intentionally instead of leaving hollow bands.
  Current triggers: `advisory:hero-split-balance`
  Focus selectors: `html > body > main > section:nth-of-type(1)`
  Suggested moves: Narrow oversized title bands or make the heading line do more horizontal work inside them. ; Prefer one intentional hero band over multiple shallow rows competing for height.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `heading-stack-gap-too-tight` on `#story-title` across widths [1180]: The eyebrow label sits too far from its heading, which weakens the title stack rhythm. Trust `medium` (precision 1.0, recall 1.0, samples 2).
- `hero-split-balance` on `html > body > main > section:nth-of-type(1)` across widths [1180]: The opening hero splits copy and media into an imbalanced column ratio, leaving one side too narrow for the available width. Trust `medium` (precision 1.0, recall 1.0, samples 2).
  Unused space in `html > body > main > section:nth-of-type(1)`: (x=342.17, y=547, w=79.42, h=320.69)
- `media-cropped-in-opening-band` on `#story-image` across widths [1180]: The opening-band media is partially cropped by the first viewport, so the hero visual is not fully visible on load. Trust `medium` (precision 1.0, recall 1.0, samples 2).
