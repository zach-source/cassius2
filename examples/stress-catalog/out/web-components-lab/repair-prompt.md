# cassius2 Repair Prompt

Use the attached repair bundle to update the UI implementation while preserving passing checks.

- Ruleset: `examples/stress-catalog/rules/web-components-lab.yaml`
- Output dir: `examples/stress-catalog/out/web-components-lab`
- Blocking repair targets: 0
- Advisory findings: 1

Workflow:
1. Start with the highest-priority blocking target and open the artifact screenshot.
2. Inspect the reported root cause and suspect selectors before changing code.
3. Search the repo for the blame candidates to find the rendering and layout code.
4. Fix the UI so the intent holds at the failing widths and scenarios without regressing passing checks.
5. Re-run `cassius2 check` and confirm the blocking targets disappear.

## Score Pressure
- `spacing_rhythm` (1.76): Collapse off-grid spacing and tighten heading/control stacks.
  Current triggers: `advisory:spacing-scale-fragmented`

## Green But Still Weak
- This run has no blocking failures. Improve the page by reducing the advisory pressure above instead of changing the scoring method.
- Start with the first score dimension listed, then re-run the same checks and confirm the advisory set shrinks.

## Advisories
- `spacing-scale-fragmented` on `#document > html:nth-of-type(2) > body > main` across widths [1080]: The first view uses several spacing values that drift off a consistent spacing scale, which can make the layout feel uneven.
