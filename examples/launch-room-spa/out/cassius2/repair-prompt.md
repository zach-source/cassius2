# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa/rules/launch-room.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa/out/cassius2`
- Replay manifest: `/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa/out/cassius2/run-manifest.json`
- Design config: `/Users/ztaylor/repos/workspaces/cassius2/examples/launch-room-spa/cassius.design.yaml`
- Calibration: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/calibration.json`
- Blocking repair targets: 0
- Advisory findings: 4

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run the recorded manifest so the next result is comparable to this one.

## Score Pressure
- `spacing_rhythm` (5.58): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:heading-stack-gap-too-tight`
  Focus selectors: `div:nth-of-type(4) > div > section:nth-of-type(1) > div:nth-of-type(1) > div`, `div:nth-of-type(4) > div > section:nth-of-type(2) > div:nth-of-type(1) > div`, `div:nth-of-type(4) > div > section:nth-of-type(3) > div:nth-of-type(1) > div`
  Metric targets: Normalize eyebrow-to-heading gap toward 6-12px; current observed gap is -10.00px.
  Suggested moves: Tighten the eyebrow/title stack instead of increasing overall header height. ; Snap first-view gaps and paddings to a single 4px-derived scale. ; Normalize eyebrow-to-heading stacks before changing component sizes.
- `reading_comfort` (1.79): Reduce overly long lines and keep reading measure more controlled.
  Current triggers: `advisory:reading-measure-too-wide`
  Focus selectors: `#document`
  Metric targets: Bring the longest first-view line ratio from 0.88 down to 0.75 or less at width 390px.
  Suggested moves: Shorten opening ledes or constrain their max width instead of shrinking the whole layout. ; Shorten or split long first-view copy instead of reducing the whole layout scale. ; Constrain opening copy blocks so their longest lines stay closer to a readable measure.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `heading-stack-gap-too-tight` on `#track-narrative-title` across widths [390, 540, 690, 840, 990, 1140, 1290, 1440]: The eyebrow label and heading are stacked with too little vertical separation, so the title cluster reads as cramped. Trust `medium` (precision 1.0, recall 1.0, samples 2).
- `reading-measure-too-wide` on `#document` across widths [390, 540, 690, 840]: A long first-view copy block uses a wide reading measure that can reduce scanability. Trust `None` (precision None, recall None, samples None).
- `heading-stack-gap-too-tight` on `#track-pipeline-title` across widths [540, 690, 840, 990, 1140, 1290, 1440]: The eyebrow label and heading are stacked with too little vertical separation, so the title cluster reads as cramped. Trust `medium` (precision 1.0, recall 1.0, samples 2).
- `heading-stack-gap-too-tight` on `#track-support-title` across widths [840, 990, 1140, 1290, 1440]: The eyebrow label and heading are stacked with too little vertical separation, so the title cluster reads as cramped. Trust `medium` (precision 1.0, recall 1.0, samples 2).
