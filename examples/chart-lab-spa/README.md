# Chart Lab SPA

A chart-heavy TypeScript SPA that exercises the current `cassius2` media surface:

- `chart-readable` on three DOM/SVG chart roots
- `text-wraps` on narrative copy
- `image-loaded` and `image-scale-at-most` on real `<img>` nodes
- scenario-driven `attr-equals` and `text-contains` assertions after a region switch

## Commands

```bash
npm install
npm run dev
npm run typecheck
npm run check:ui
```

`npm run check:ui` builds the app, serves the production bundle locally, and runs `cassius2 check` from `390px` through `1440px`. Verification artifacts are written to `out/cassius2/`.
