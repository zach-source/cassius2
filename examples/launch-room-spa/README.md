# Launch Room Example

This is a TypeScript single-page launch planning app built to exercise the latest `cassius2` v3 workflow.

It includes:

- a multi-track launch board with horizontally scrollable phases
- stable selectors and mirrored app state for agent-friendly verification
- search, owner filtering, and a critical-only drill mode
- a detail rail that follows the selected milestone
- `cassius2` v3 rules using `attr-equals`, `count`, `value-equals`, `text-contains`, `focus-sequence`, and `reachable`
- repair outputs in `report.json`, `repair-bundle.json`, `repair-prompt.md`, and `artifacts/`
- report-version `4` diagnostics and advisory findings

## Run

```bash
npm install
npm run dev
```

## Verify

```bash
npm run typecheck
npm run build
npm run check:ui
```

`check:ui` serves the built app locally and runs `cassius2 check` across `390px..1440px`. The rules verify first-view usability, real browser focus order, explicit state transitions after filter/search scenarios, and browser reachability for a far-right go-live milestone after scroll and selection.
