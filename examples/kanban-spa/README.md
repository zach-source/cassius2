# Signal Board Example

This is a TypeScript single-page kanban board example for `cassius2`.

It includes:

- three swimlanes
- five workflow columns
- search and owner filters
- blocker focus mode
- density toggle
- selectable task detail rail
- `cassius2` UI verification rules
- scenario-based `cassius2` rules for interaction and scroll state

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

`check:ui` serves the built app locally and runs `cassius2 check` across a width sweep using `rules/kanban-board.yaml`.
The rules assert that the primary toolbar actions, lead lane, filters, and board status remain visible and usable from `390px` through `1440px`, verify the real browser tab sequence for the toolbar and filter controls, and exercise scenario steps for blocker filtering, search-driven selection changes, and scrolling to a later-column card before selecting it. The scenario assertions verify the resulting board state through stable DOM state mirrors on `#board-shell`, which makes the report useful to agents and CI even when the interaction scrolls the viewport.
