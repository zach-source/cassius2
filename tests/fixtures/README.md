Deterministic local fixture pages for capture, normalization, and property tests.

Pages:
- `static-single-document.html`: baseline single-document page with semantic controls
- `wrapped-text.html`: narrow text container that should produce multiple text boxes
- `overflow.html`: CTA intentionally pushed beyond a clipping ancestor
- `iframe-parent.html` + `iframe-child.html`: same-directory iframe fixture for multi-document capture
- `stacking-context.html`: overlapping positioned boxes with explicit stacking contexts
- `shadow-dom.html`: runtime-created open shadow root containing a CTA button
- `responsive-breakpoint.html`: responsive page with a single fail band for width sweeps
- `responsive-bands.html`: responsive page with two fail bands for interval-compression tests
- `hidden-states.html`: visibility fixtures for `display:none`, `visibility:hidden`, and `opacity:0`
- `form-controls.html`: input value, checked state, and selected option normalization
- `nested-overflow.html`: nested clipping ancestors for horizontal overflow checks
- `query-semantics.html`: deterministic page for `text`, `within`, `any`, `all`, and `not` query behavior
- `tab-order.html`: good and bad focus-order groups for keyboard navigation checks
- `pseudo-elements.html`: generated `::before` and `::after` content for pseudo-node normalization
- `transform-heavy.html`: transformed CTA to verify browser-observed post-transform bounds
- `modal-dialog.html`: dialog revealed through a click-driven scenario
- `async-filter.html`: debounced filter UI for `type` + `wait-for` scenario steps
- `horizontal-strip.html`: horizontally scrollable strip for `scroll-into-view` scenarios
- `media-layout.html`: mixed fixture for text wrapping, image scaling, and chart readability checks

Runtime-generated integration fixtures:
- cross-origin iframe coverage is created on the fly in `tests/test_fixture_capture.py` using local HTTP servers on different ports

Stored raw payloads:
- `raw/*.capture.json`: captured `DOMSnapshot` and AX payloads for offline normalization tests

Regenerate raw payload fixtures from the repo root:

```bash
.venv/bin/python tests/generate_raw_fixtures.py
```
