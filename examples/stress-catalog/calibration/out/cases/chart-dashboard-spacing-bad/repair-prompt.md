# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/chart-dashboard.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/chart-dashboard-spacing-bad`
- Replay manifest: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/chart-dashboard-spacing-bad/run-manifest.json`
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
- `data_legibility` (3.8): Keep chart labels and annotations clear of data marks.
  Current triggers: `advisory:chart-annotation-on-mark`, `advisory:chart-label-gap-too-tight`
  Focus selectors: `html > body > main > section:nth-of-type(2) > article:nth-of-type(2)`, `html > body > main > section:nth-of-type(2) > article:nth-of-type(1)`
  Suggested moves: Move chart text off bars and lines before changing chart density. ; Keep annotation and label clearance explicit around marks.
- `reading_comfort` (1.79): Reduce overly long lines and keep reading measure more controlled.
  Current triggers: `advisory:reading-measure-too-wide`
  Focus selectors: `#document`
  Metric targets: Bring the longest first-view line ratio from 0.83 down to 0.75 or less at width 1180px.
  Suggested moves: Shorten opening ledes or constrain their max width instead of shrinking the whole layout. ; Shorten or split long first-view copy instead of reducing the whole layout scale. ; Constrain opening copy blocks so their longest lines stay closer to a readable measure.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `chart-annotation-on-mark` on `main > section:nth-of-type(2) > article:nth-of-type(2) > div > svg` across widths [1180]: A chart annotation sits on or too near the plotted line, which makes the data mark harder to read. Trust `medium` (precision 1.0, recall 1.0, samples 2).
- `chart-label-gap-too-tight` on `main > section:nth-of-type(2) > article:nth-of-type(1) > div > svg` across widths [1180]: A chart label sits too close to its bar, which reduces legibility between the mark and its caption. Trust `medium` (precision 1.0, recall 1.0, samples 2).
- `reading-measure-too-wide` on `#document` across widths [1180]: A long first-view copy block uses a wide reading measure that can reduce scanability. Trust `None` (precision None, recall None, samples None).
