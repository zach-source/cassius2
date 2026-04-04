# cassius2 detailed build spec

## 1. Product goal

Build a modern, Python-first, Chromium-based successor to Cassius that can:

1. capture browser-computed layout from real Chromium pages
2. normalize the capture into a stable intermediate representation (IR)
3. check layout, accessibility, and responsiveness properties quickly
4. optionally prove restricted responsive/layout properties with SMT
5. generate counterexamples and debugging artifacts developers can act on

The system should preserve the research spirit of Cassius while moving the browser side from a Firefox/Selenium capture pipeline plus a Racket/Z3 reasoning core into a Python-centered architecture with raw Chrome DevTools Protocol (CDP) access.

## 2. Why this rewrite exists

The original Cassius repository is a formalization of CSS intended to support reasoning tools over web page appearance. Its repository still reflects an older stack: Python for capture, Firefox + Geckodriver + Selenium + TypeScript on the browser side, and Racket + Z3 for reasoning. The capture step converts a page into Cassius's input format, and the reasoning side operates over that captured representation.

That design was the right research vehicle, but a practical modern successor should:

- use Chromium because it is the dominant engine for web application development and CI automation
- use Playwright + raw CDP so the browser can act as the layout oracle
- keep proof ambitions narrow and deliberate rather than trying to formalize all of Blink
- integrate accessibility information directly from the browser
- support width sweeps and counterexample reports out of the box

## 3. Design principles

### 3.1 Browser-first observation, proof-second

The system should first be excellent at observing actual layout state from Chromium. Proof support comes later and only for carefully defined fragments.

### 3.2 One canonical IR

All downstream engines should consume the same normalized IR:

- runtime property checker
- symbolic/Z3 lowering
- debug report renderer
- future synthesis or repair tools

### 3.3 Restricted proofs, broad checks

Runtime checks should work over modern pages immediately.

Proof mode should support a narrower subset, initially:

- bounds and containment
- overlap/non-overlap
- monotone width properties
- visibility at breakpoints
- simple stacking and clipping conditions

### 3.4 Component boundaries matter

The page should eventually be verifiable compositionally. We want contracts on components, not only whole-page monoliths.

### 3.5 Counterexamples are first-class

Any failure must come with:

- the failing selector/node(s)
- relevant geometry/style facts
- the viewport width or interval
- screenshot/overlay metadata
- a compact explanation suitable for CI logs

## 4. Non-goals for v0

The first release should **not** attempt:

- a full formalization of Blink or all modern CSS
- proof of arbitrary flexbox/grid behavior across the open web
- pixel-perfect browser-equivalence proofs
- multi-browser conformance checking
- code repair or CSS synthesis

Those can follow later.

## 5. Primary use cases

### 5.1 Layout regression guardrails

Examples:

- text nodes should not overlap
- selected tab should always remain on-screen
- no horizontal scroll between 320 and 1440 px
- CTA button must remain visible at mobile widths

### 5.2 Accessibility-aware layout checks

Examples:

- interactive controls remain visible
- hit target boxes exceed minimum size
- semantic role/name survives responsive state changes
- tab order matches intended reading order

### 5.3 Component-level contracts

Examples:

- header guarantees nav item visibility above 768 px
- sidebar guarantees no x-overflow if allocated at least 280 px
- hero card guarantees image never obscures title text

### 5.4 Research and formal methods experimentation

Examples:

- encode bounded responsive properties into SMT
- experiment with alternative layout abstractions
- compare browser-observed behavior with symbolic models

## 6. Architecture overview

```text
Playwright + Chromium
        |
        v
   raw CDP capture
        |
        v
  CaptureArtifacts (raw)
        |
        v
  normalized PageSnapshot IR
        |
        +----------------------+----------------------+------------------+
        |                      |                      |
        v                      v                      v
  runtime properties      debug/reporting       symbolic lowering
        |                      |                      |
        v                      v                      v
  pass/fail + witnesses   screenshots/JSON      Z3 obligations
```

## 7. Core subsystems

### 7.1 browser subsystem

Responsibilities:

- lifecycle management for Playwright/Chromium
- fresh isolated browser contexts
- viewport and media emulation
- CDP session creation
- navigation and stabilization policy

Key requirements:

- async API
- predictable context creation
- explicit emulation configuration
- no hidden global state

### 7.2 capture subsystem

Responsibilities:

- enable relevant CDP domains
- invoke `DOMSnapshot.captureSnapshot`
- optionally capture accessibility tree, box model, quads, screenshot, HTML
- return raw artifacts without premature interpretation

Key requirements:

- deterministic default style whitelist
- no IR-specific assumptions inside capture logic
- support future capture enrichments without breaking callers

### 7.3 IR subsystem

Responsibilities:

- define stable Python dataclasses
- model DOM nodes, geometry, text boxes, style maps, AX nodes, metadata
- provide geometry primitives for downstream checks

Key requirements:

- immutable enough to reason about safely
- explicit optionality for absent data
- easy to serialize later

### 7.4 normalization subsystem

Responsibilities:

- translate CDP snapshot tables into rich node objects
- decode string tables and rare data encodings
- attach layout/style/text/accessibility information to nodes
- preserve document boundaries and prepare for iframe stitching

Key requirements:

- best-effort parsing even when some optional fields are absent
- graceful handling of protocol evolution
- obvious TODO boundaries for frames/shadow DOM refinements

### 7.5 property subsystem

Responsibilities:

- express browser-observed assertions
- support node selection helpers
- produce concrete witnesses and explanations

Initial properties:

- overlap / non-overlap
- containment
- on-screen
- clipped / hidden
- horizontal scroll
- minimum size
- paint-order precedence

### 7.6 solver subsystem

Responsibilities:

- lower selected properties to Z3
- represent symbolic widths and bounded intervals
- support component contracts and eventually rely/guarantee composition

Initial proof fragment:

- axis-aligned rectangles
- width-dependent rules
- monotone breakpoint transitions
- bounded visibility/containment assertions

### 7.7 debug subsystem

Responsibilities:

- structured failure explanations
- JSON/HTML reports
- screenshot references
- future overlay/highlight integration

### 7.8 CLI subsystem

Responsibilities:

- user-facing commands
- batch execution in CI
- failure output and exit codes

Planned commands:

- `cassius2 capture URL`
- `cassius2 inspect URL`
- `cassius2 check RULESET URL`
- `cassius2 sweep URL --from 320 --to 1440 --step 16`
- `cassius2 prove SPEC URL`

## 8. Data model contract

### 8.1 CaptureArtifacts

Raw return object from the capture layer.

Contains:

- URL
- title
- viewport config used
- HTML snapshot
- raw DOMSnapshot payload
- raw AX tree payload
- optional screenshot bytes

### 8.2 PageSnapshot

Normalized IR root.

Contains:

- page metadata
- top-level document roots
- flat list of all nodes
- backend-node lookup map
- future indexes for selector lookup and interval reasoning

### 8.3 LayoutNode

Represents a DOM node with optional layout.

Contains:

- identity (`NodeRef`)
- DOM facts (node type, name, value, attributes)
- optional layout box
- style map
- optional AX info
- clickability flag
- child nodes

### 8.4 LayoutBox and TextBox

LayoutBox captures block-level box information:

- absolute bounds
- optional client/offset/scroll rects
- paint order
- stacking context bit
- rendered text payload
- post-layout text boxes

TextBox captures rendered inline text fragments with character offsets.

## 9. Directory skeleton

```text
cassius2/
  pyproject.toml
  README.md
  SPEC.md
  src/
    cassius2/
      __init__.py
      browser/
        __init__.py
        chromium.py         # implemented
        emulation.py        # implemented
        snapshot.py         # implemented
      ir/
        __init__.py
        model.py            # implemented
        normalize.py        # implemented
      props/
        __init__.py
        core.py             # skeleton
      solver/
        __init__.py
        z3lower.py          # skeleton
      debug/
        __init__.py
        report.py           # skeleton
      cli/
        __init__.py
        main.py             # skeleton
  tests/
```

## 10. First five modules to build now

### Module 1: `browser/chromium.py`

Purpose:

- launch and close Playwright/Chromium
- create contexts from `ViewportConfig`
- open pages and CDP sessions

Must provide:

- `ChromiumHarness`
- helpful import errors if Playwright is missing
- async context-manager behavior

### Module 2: `browser/emulation.py`

Purpose:

- define viewport/media configuration
- generate Playwright context options
- provide width-sweep helpers

Must provide:

- `ViewportConfig`
- `SweepSpec`
- width iteration helpers

### Module 3: `browser/snapshot.py`

Purpose:

- talk to CDP
- enable domains
- capture DOM snapshot + AX tree + optional screenshot

Must provide:

- `CaptureArtifacts`
- `DEFAULT_COMPUTED_STYLES`
- `capture_page(...)`

### Module 4: `ir/model.py`

Purpose:

- define geometry and node IR

Must provide:

- `Rect`, `TextBox`, `LayoutBox`
- `NodeRef`, `AccessibilityNode`, `LayoutNode`
- `PageMetadata`, `PageSnapshot`

### Module 5: `ir/normalize.py`

Purpose:

- decode `CaptureArtifacts.raw_snapshot`
- attach styles/layout/text/accessibility to nodes
- produce `PageSnapshot`

Must provide:

- rare-data helpers
- string-table decoding
- best-effort normalization for the root document and additional documents

## 11. Milestones

### Milestone A: observable capture

Deliverables:

- modules 1-5
- ability to capture and normalize a real page
- simple inspection script prints title, root URL, node count

### Milestone B: runtime property checks

Deliverables:

- `props/core.py`
- first checks: overlap, containment, on-screen, x-scroll
- JSON failure reports

### Milestone C: responsive sweeps

Deliverables:

- width sweep engine
- failure minimization by viewport width
- report says where property starts failing

### Milestone D: bounded symbolic proofs

Deliverables:

- `solver/z3lower.py`
- symbolic width variable
- restricted proof fragment
- initial `prove no-overlap` support for simple components

### Milestone E: debug overlays and CI

Deliverables:

- screenshot+HTML reports
- overlay metadata for failing nodes
- CLI polish and exit codes

## 12. Testing strategy

### Unit tests

- geometry operations
- rare-data decoding
- attribute decoding
- node-tree reconstruction
- style decoding from string table

### Fixture tests

Use stored CDP payloads from small pages:

- static single document page
- wrapped text example
- overflow example
- iframe example
- stacking context example

### Integration tests

Run Chromium against deterministic local pages:

- capture
- normalize
- assert node count/layout facts

## 13. Risks and mitigations

### Risk: CDP payload churn

Mitigation:

- keep capture layer thin
- version-pin Playwright/Chromium in CI
- isolate normalization behind stable dataclasses

### Risk: Browser semantics are too rich for proof mode

Mitigation:

- make runtime checks useful independently
- prove only restricted abstractions
- use component contracts rather than whole-page proofs

### Risk: iframes and shadow DOM complicate normalization

Mitigation:

- keep multi-document support explicit in IR
- treat stitching as incremental work, not hidden magic

### Risk: accessibility capture adds overhead

Mitigation:

- make AX capture optional
- keep capture API flags explicit

## 14. Acceptance criteria for this scaffold

The initial scaffold is complete when:

1. the package installs
2. Chromium can be launched through `ChromiumHarness`
3. `capture_page` returns DOMSnapshot + AX data
4. `normalize_capture` returns a `PageSnapshot`
5. a tiny demo script can print title, URL, node count, and number of nodes with layout boxes

## 15. Immediate next steps after this scaffold

1. implement `props/core.py`
2. add a tiny inspection CLI
3. add JSON serialization for `PageSnapshot`
4. add stored fixture payloads for normalization tests
5. wire in first CI-friendly failure report
