# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/rules/no-bridge.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/no-bridge-fallback`
- Replay manifest: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/no-bridge-fallback/run-manifest.json`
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
- `hero_utilization` (3.6): Make the opening hero fill its container with stronger copy and media balance.
  Current triggers: `advisory:headline-measure-too-narrow`, `advisory:hero-band-underfilled`
  Focus selectors: `html > body > main > section:nth-of-type(1)`
  Metric targets: Raise heading line fill from 0.42 to at least 0.55 in the opening band. ; Reclaim the 395px unused hero region on the opening band.
  Suggested moves: Let the headline occupy more of its container before adding more decorative chrome. ; Use the opening band for either stronger copy or denser supporting content rather than leaving it hollow. ; Broaden the opening copy or add a short support line when the heading leaves a large unused region.
- `visual_balance` (1.81): Use width and height more intentionally instead of leaving hollow bands.
  Current triggers: `advisory:hero-band-underfilled`
  Focus selectors: `html > body > main > section:nth-of-type(1)`
  Metric targets: Reclaim the 395px unused hero region on the opening band.
  Suggested moves: Use the opening band for either stronger copy or denser supporting content rather than leaving it hollow. ; Narrow oversized title bands or make the heading line do more horizontal work inside them. ; Prefer one intentional hero band over multiple shallow rows competing for height.
- `reading_comfort` (1.79): Reduce overly long lines and keep reading measure more controlled.
  Current triggers: `advisory:headline-measure-too-narrow`
  Focus selectors: `html > body > main > section:nth-of-type(1)`
  Metric targets: Raise heading line fill from 0.42 to at least 0.55 in the opening band.
  Suggested moves: Let the headline occupy more of its container before adding more decorative chrome. ; Shorten or split long first-view copy instead of reducing the whole layout scale. ; Constrain opening copy blocks so their longest lines stay closer to a readable measure.
- `spacing_rhythm` (1.76): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:spacing-scale-fragmented`
  Focus selectors: `#document > html:nth-of-type(2) > body > main`
  Metric targets: Replace off-grid spacing values [14, 18, 22] with a cleaner 4px-derived scale.
  Suggested moves: Swap 6/10/14px values for 8/12/16px equivalents in the first view. ; Snap first-view gaps and paddings to a single 4px-derived scale. ; Normalize eyebrow-to-heading stacks before changing component sizes.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `headline-measure-too-narrow` on `html > body > main > section:nth-of-type(1) > h1` across widths [960]: The primary heading wraps into a narrow column even though the opening band has unused width, which makes the headline feel cramped. Trust `None` (precision None, recall None, samples None).
  Unused space in `html > body > main > section:nth-of-type(1)`: (x=436.78, y=66.27, w=509.22, h=165.88)
- `hero-band-underfilled` on `html > body > main > section:nth-of-type(1)` across widths [960]: The first band leaves a large unused region to the right of its visible content, so the opening layout underuses available width. Trust `None` (precision None, recall None, samples None).
  Unused space in `html > body > main > section:nth-of-type(1)`: (x=551.27, y=24, w=394.73, h=281.77)
  Container vs content bounds: (x=14, y=24, w=932, h=281.77) vs (x=37, y=47, w=514.27, h=234.77)
- `spacing-scale-fragmented` on `#document > html:nth-of-type(2) > body > main` across widths [960]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven. Trust `None` (precision None, recall None, samples None).
