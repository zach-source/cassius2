# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/editorial-story.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/editorial-hero-balance-clean`
- Replay manifest: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/cases/editorial-hero-balance-clean/run-manifest.json`
- Design config: `<none>`
- Calibration: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/calibration.json`
- Blocking repair targets: 0
- Advisory findings: 1

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run the recorded manifest so the next result is comparable to this one.

## Score Pressure
- `spacing_rhythm` (1.76): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:spacing-scale-fragmented`
  Focus selectors: `#document > html:nth-of-type(2) > body > main`
  Metric targets: Replace off-grid spacing values [14, 18, 22] with a cleaner 4px-derived scale.
  Suggested moves: Swap 6/10/14px values for 8/12/16px equivalents in the first view. ; Snap first-view gaps and paddings to a single 4px-derived scale. ; Normalize eyebrow-to-heading stacks before changing component sizes.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `spacing-scale-fragmented` on `#document > html:nth-of-type(2) > body > main` across widths [1180]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven. Trust `None` (precision None, recall None, samples None).
