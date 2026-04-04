# cassius2

A Chromium-first rewrite plan and starter implementation for Cassius-style web layout verification.

This scaffold includes:

- a detailed build spec in `SPEC.md`
- a Python package skeleton in `src/cassius2`
- the first 5 implemented modules:
  - `browser/chromium.py`
  - `browser/emulation.py`
  - `browser/snapshot.py`
  - `ir/model.py`
  - `ir/normalize.py`
- placeholder modules for the next phases (`props`, `solver`, `debug`, `cli`)

The current implementation now includes:

- IR-native runtime rule evaluation
- a versioned public snapshot JSON format
- a canonical YAML ruleset format
- scenario-enabled YAML rulesets (`version: 2`)
- CSS-subset, role/name, text, and `within` queries
- runtime checks for visibility, viewport reachability, horizontal overflow, visible overlap, minimum size, occlusion/paint order, and tab order
- live browser `focus-sequence` checks driven by real Tab traversal
- `cassius2 capture`, `inspect`, and `check` commands
- report-version `2` JSON reports with per-scenario witnesses and screenshot artifact writing

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
playwright install chromium
```

## Intended usage shape

```python
import asyncio

from cassius2.browser.chromium import ChromiumHarness
from cassius2.browser.emulation import ViewportConfig
from cassius2.browser.snapshot import capture_page
from cassius2.ir.normalize import normalize_capture
from cassius2.props import PropertyChecker, parse_ruleset


async def main() -> None:
    viewport = ViewportConfig(width=1280, height=900)
    async with ChromiumHarness() as browser:
        page = await browser.open_page("https://example.com", viewport=viewport)
        session = await browser.new_cdp_session(page)
        artifacts = await capture_page(page, session, viewport=viewport, include_screenshot=False)
        snapshot = normalize_capture(artifacts)
        ruleset = parse_ruleset(
            {
                "version": 1,
                "rules": [
                    {
                        "id": "cta-visible",
                        "query": {"role": "button", "name": "Get Started"},
                        "expect": [{"kind": "visible", "full": True}, {"kind": "no-overflow-x"}],
                    }
                ],
            }
        )
        result = PropertyChecker(snapshot).evaluate_ruleset(ruleset)
        print(snapshot.metadata.title, result.ok)


asyncio.run(main())
```

## Status

This is still early, but it now has the first usable runtime-verifier path. The current code focuses on:

- launching Chromium through Playwright
- configuring emulation/viewports
- capturing DOMSnapshot + accessibility data through CDP
- normalizing that capture into a Python IR
- evaluating normalized snapshots against portable layout rules
- emitting JSON reports and screenshots for CI

The next implementation phases are described in `SPEC.md`.

## Ruleset Example

```yaml
version: 2
scenarios:
  - id: open-dialog
    steps:
      - kind: click
        query:
          css: "#open-dialog"
      - kind: wait-for
        query:
          css: "#confirm-action"
        state: visible
        timeout_ms: 1000
rules:
  - id: cta-visible
    description: Primary CTA should stay visible and inside the viewport
    scenario: open-dialog
    query:
      any:
        - css: "#cta"
        - role: button
          name: Get Started
    expect:
      - kind: fully-in-viewport
      - kind: no-overflow-x
  - id: toolbar-focus
    query:
      within:
        scope:
          css: "#toolbar"
        query:
          css: "button"
    expect:
      - kind: focus-sequence
```

## CLI Example

```bash
cassius2 capture https://example.com --out out/example.snapshot.json
cassius2 inspect out/example.snapshot.json
cassius2 check https://example.com --rules rules/homepage.yaml --report-dir out/checks
cassius2 check https://example.com --rules rules/homepage.yaml --scenario open-dialog --report-dir out/checks
cassius2 check https://example.com --rules rules/homepage.yaml --from-width 320 --to-width 1440 --step 32 --report-dir out/sweep
```

Use `visible` for current painted/clipped visibility, `in-viewport` / `fully-in-viewport` for explicit first-view guarantees, and scenarios when a rule depends on interaction or scrolling.
