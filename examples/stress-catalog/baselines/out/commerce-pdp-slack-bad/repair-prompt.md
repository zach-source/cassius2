# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/rules/commerce-pdp.yaml`
- Output dir: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/commerce-pdp-slack-bad`
- Replay manifest: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/baselines/out/commerce-pdp-slack-bad/run-manifest.json`
- Design config: `<none>`
- Calibration: `/Users/ztaylor/repos/workspaces/cassius2/examples/stress-catalog/calibration/out/calibration.json`
- Blocking repair targets: 0
- Advisory findings: 2

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run the recorded manifest so the next result is comparable to this one.

## Score Pressure
- `hero_utilization` (1.8): Make the opening hero fill its container with stronger copy and media balance.
  Current triggers: `advisory:heading-block-underfilled`
  Focus selectors: `body > main > section:nth-of-type(1) > div > div`
  Metric targets: Raise heading fill from 0.56 to at least 0.45 and reclaim the 189px unused band.
  Suggested moves: Either narrow the title band or widen the heading line with a longer, less broken title. ; Broaden the opening copy or add a short support line when the heading leaves a large unused region. ; Keep hero copy and media balanced rather than leaving one side hollow.
- `visual_balance` (1.8): Use width and height more intentionally instead of leaving hollow bands.
  Current triggers: `advisory:heading-block-underfilled`
  Focus selectors: `body > main > section:nth-of-type(1) > div > div`
  Metric targets: Raise heading fill from 0.56 to at least 0.45 and reclaim the 189px unused band.
  Suggested moves: Either narrow the title band or widen the heading line with a longer, less broken title. ; Narrow oversized title bands or make the heading line do more horizontal work inside them. ; Prefer one intentional hero band over multiple shallow rows competing for height.
- `spacing_rhythm` (1.76): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:spacing-scale-fragmented`
  Focus selectors: `#pdp-root`
  Metric targets: Replace off-grid spacing values [14, 18, 22, 30, 34] with a cleaner 4px-derived scale.
  Suggested moves: Swap 6/10/14px values for 8/12/16px equivalents in the first view. ; Snap first-view gaps and paddings to a single 4px-derived scale. ; Normalize eyebrow-to-heading stacks before changing component sizes.

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `heading-block-underfilled` on `#pdp-title` across widths [1280]: This heading wraps into a narrower measure than its own container requires, leaving usable horizontal space inside the heading block. Trust `None` (precision None, recall None, samples None).
  Unused space in `body > main > section:nth-of-type(1) > div > div`: (x=279.73, y=52, w=189.27, h=467.25)
- `spacing-scale-fragmented` on `#pdp-root` across widths [1280]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven. Trust `None` (precision None, recall None, samples None).
