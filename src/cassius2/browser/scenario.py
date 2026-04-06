from __future__ import annotations

import asyncio
from dataclasses import dataclass, replace
from typing import Any

from ..props.rules import Query, Scenario, ScenarioStep, query_to_dict

_LIVE_QUERY_EVAL_JS = r"""
(payload) => {
  const normalize = (value) => String(value ?? "").replace(/\s+/g, " ").trim().toLowerCase();
  const allElements = [];

  const walk = (root) => {
    for (const child of Array.from(root.children || [])) {
      allElements.push(child);
      walk(child);
      if (child.shadowRoot) {
        walk(child.shadowRoot);
      }
    }
  };
  walk(document);

  const unique = (items) => {
    const seen = new Set();
    const ordered = [];
    for (const item of items) {
      if (!seen.has(item)) {
        seen.add(item);
        ordered.push(item);
      }
    }
    return ordered;
  };

  const rootChildren = (node) => {
    if (!node) {
      return [];
    }
    return Array.from(node.children || []);
  };

  const inferRole = (node) => {
    const explicit = normalize(node.getAttribute("role"));
    if (explicit) {
      return explicit;
    }
    const tag = node.tagName.toLowerCase();
    if (tag === "button") {
      return "button";
    }
    if (tag === "a" && node.hasAttribute("href")) {
      return "link";
    }
    if (tag === "select") {
      return "combobox";
    }
    if (tag === "textarea") {
      return "textbox";
    }
    if (tag === "summary") {
      return "button";
    }
    if (tag === "input") {
      const type = normalize(node.getAttribute("type")) || "text";
      if (["button", "submit", "reset"].includes(type)) {
        return "button";
      }
      if (type === "checkbox") {
        return "checkbox";
      }
      if (type === "radio") {
        return "radio";
      }
      return "textbox";
    }
    return "";
  };

  const inferName = (node) => {
    const ariaLabel = node.getAttribute("aria-label");
    if (ariaLabel) {
      return ariaLabel.trim();
    }
    const labelledBy = node.getAttribute("aria-labelledby");
    if (labelledBy) {
      const text = labelledBy
        .split(/\s+/)
        .map((id) => document.getElementById(id))
        .filter(Boolean)
        .map((item) => item.textContent || "")
        .join(" ")
        .trim();
      if (text) {
        return text;
      }
    }
    if ("value" in node && typeof node.value === "string" && node.value.trim()) {
      return node.value.trim();
    }
    return (node.innerText || node.textContent || "").trim();
  };

  const nodeText = (node) => {
    const parts = [
      node.innerText || "",
      node.textContent || "",
      typeof node.value === "string" ? node.value : "",
      node.getAttribute("aria-label") || "",
    ];
    return parts.join(" ").replace(/\s+/g, " ").trim();
  };

  const isVisible = (node) => {
    const style = getComputedStyle(node);
    if (style.display === "none" || style.visibility === "hidden" || style.visibility === "collapse") {
      return false;
    }
    const opacity = Number.parseFloat(style.opacity || "1");
    if (!Number.isNaN(opacity) && opacity <= 0) {
      return false;
    }
    const rect = node.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  };

  const escapeCss = (value) => {
    if (globalThis.CSS && typeof globalThis.CSS.escape === "function") {
      return globalThis.CSS.escape(value);
    }
    return String(value).replace(/([^a-zA-Z0-9_-])/g, "\\$1");
  };

  const escapeAttr = (value) => String(value).replace(/\\/g, "\\\\").replace(/"/g, '\\"');

  const cssPath = (node) => {
    const segments = [];
    let current = node;
    while (current && current.nodeType === Node.ELEMENT_NODE) {
      if (current.id) {
        const idMatches = allElements.filter((item) => item.id === current.id);
        if (idMatches.length === 1) {
          segments.unshift(`#${escapeCss(current.id)}`);
          break;
        }
      }
      const testId = current.getAttribute("data-testid");
      if (testId) {
        const matches = allElements.filter((item) => item.getAttribute("data-testid") === testId);
        if (matches.length === 1) {
          segments.unshift(`[data-testid="${escapeAttr(testId)}"]`);
          break;
        }
      }

      let segment = current.localName.toLowerCase();
      let siblingRoot = current.parentElement;
      let next = current.parentElement;
      if (!siblingRoot) {
        const root = current.getRootNode();
        if (root instanceof ShadowRoot) {
          siblingRoot = root;
          next = root.host;
        }
      }
      if (siblingRoot) {
        const sameTag = rootChildren(siblingRoot).filter((item) => item.localName === current.localName);
        if (sameTag.length > 1) {
          segment += `:nth-of-type(${sameTag.indexOf(current) + 1})`;
        }
      }
      segments.unshift(segment);
      current = next;
    }
    return segments.join(" > ");
  };

  const parentForAncestors = (node, pierceShadow) => {
    if (node.parentElement) {
      return node.parentElement;
    }
    const root = node.getRootNode();
    if (pierceShadow && root instanceof ShadowRoot) {
      return root.host;
    }
    return null;
  };

  const ancestors = (node, pierceShadow) => {
    const result = [];
    let current = parentForAncestors(node, pierceShadow);
    while (current) {
      result.push(current);
      current = parentForAncestors(current, pierceShadow);
    }
    return result;
  };

  const evaluateQuery = (query) => {
    if (query.css) {
      const selector = String(query.css);
      return allElements.filter((node) => {
        try {
          return node.matches(selector);
        } catch (error) {
          return false;
        }
      });
    }
    if (query.role) {
      const targetRole = normalize(query.role);
      const targetName = normalize(query.name || "");
      const nameMatch = query.name_match || "exact";
      return allElements.filter((node) => {
        if (inferRole(node) !== targetRole) {
          return false;
        }
        if (!targetName) {
          return true;
        }
        const actualName = normalize(inferName(node));
        return nameMatch === "contains" ? actualName.includes(targetName) : actualName === targetName;
      });
    }
    if (query.text) {
      const targetText = normalize(query.text);
      const match = query.match || "contains";
      return allElements.filter((node) => {
        const actual = normalize(nodeText(node));
        return match === "contains" ? actual.includes(targetText) : actual === targetText;
      });
    }
    if (query.within) {
      const scopeMatches = new Set(evaluateQuery(query.within.scope));
      return evaluateQuery(query.within.query).filter((node) =>
        ancestors(node, false).some((ancestor) => scopeMatches.has(ancestor))
      );
    }
    if (query.all) {
      const evaluated = query.all.map((item) => new Set(evaluateQuery(item)));
      return allElements.filter((node) => evaluated.every((items) => items.has(node)));
    }
    if (query.any) {
      return unique(query.any.flatMap((item) => evaluateQuery(item)));
    }
    if (query.not) {
      const denied = new Set(evaluateQuery(query.not));
      return allElements.filter((node) => !denied.has(node));
    }
    return [];
  };

  const serialize = (node) => ({
    css_path: cssPath(node),
    tag_name: node.localName.toLowerCase(),
    id_attr: node.id || null,
    data_testid: node.getAttribute("data-testid"),
    role: inferRole(node) || null,
    name: inferName(node) || null,
    text: nodeText(node) || null,
    visible: isVisible(node),
  });

  const deepestActiveElement = (root) => {
    let active = root.activeElement;
    while (active && active.shadowRoot && active.shadowRoot.activeElement) {
      active = active.shadowRoot.activeElement;
    }
    return active instanceof Element ? active : null;
  };

  if (payload.mode === "active-element") {
    const active = deepestActiveElement(document);
    return active ? serialize(active) : null;
  }

  return evaluateQuery(payload.query).map(serialize);
}
"""


@dataclass(slots=True, frozen=True)
class LiveQueryMatch:
    css_path: str
    tag_name: str
    id_attr: str | None = None
    data_testid: str | None = None
    role: str | None = None
    name: str | None = None
    text: str | None = None
    visible: bool = False


@dataclass(slots=True, frozen=True)
class ScenarioStepTrace:
    step_index: int
    kind: str
    query: dict[str, Any] | None = None
    state: str | None = None
    key: str | None = None
    value: str | None = None
    clear: bool | None = None
    text_preview: str | None = None
    target_selector: str | None = None
    matched_count_before: int = 0
    visible_count_before: int = 0
    matched_selectors_before: tuple[str, ...] = ()
    matched_count_after: int = 0
    visible_count_after: int = 0
    matched_selectors_after: tuple[str, ...] = ()
    status: str = "ok"
    error: str | None = None


@dataclass(slots=True, frozen=True)
class ScenarioExecutionTrace:
    scenario_id: str
    description: str | None = None
    completed: bool = True
    failed_step_index: int | None = None
    failed_step_kind: str | None = None
    failure_message: str | None = None
    steps: tuple[ScenarioStepTrace, ...] = ()


class ScenarioExecutionError(RuntimeError):
    def __init__(self, message: str, *, trace: ScenarioExecutionTrace) -> None:
        super().__init__(message)
        self.trace = trace


async def run_scenario(
    page: Any,
    scenario: Scenario,
    *,
    capture_trace: bool = False,
) -> ScenarioExecutionTrace | None:
    if not capture_trace:
        for index, step in enumerate(scenario.steps):
            try:
                await _run_step(page, step)
            except Exception as exc:
                raise RuntimeError(
                    f"scenario `{scenario.scenario_id}` step {index + 1} (`{step.kind}`) failed: {exc}"
                ) from exc
        return None

    step_traces: list[ScenarioStepTrace] = []
    for index, step in enumerate(scenario.steps, start=1):
        trace = await _run_step_with_trace(page, index, step)
        step_traces.append(trace)
        if trace.status == "failed":
            scenario_trace = ScenarioExecutionTrace(
                scenario_id=scenario.scenario_id,
                description=scenario.description,
                completed=False,
                failed_step_index=trace.step_index,
                failed_step_kind=trace.kind,
                failure_message=trace.error,
                steps=tuple(step_traces),
            )
            raise ScenarioExecutionError(
                f"scenario `{scenario.scenario_id}` step {trace.step_index} (`{trace.kind}`) failed: {trace.error}",
                trace=scenario_trace,
            )

    return ScenarioExecutionTrace(
        scenario_id=scenario.scenario_id,
        description=scenario.description,
        completed=True,
        steps=tuple(step_traces),
    )


async def _run_step_with_trace(page: Any, step_index: int, step: ScenarioStep) -> ScenarioStepTrace:
    matches_before = await _step_matches(page, step.query)
    target = matches_before[0] if matches_before else None
    trace = ScenarioStepTrace(
        step_index=step_index,
        kind=step.kind,
        query=query_to_dict(step.query) if step.query is not None else None,
        state=step.state,
        key=step.key,
        value=step.value,
        clear=step.clear if step.kind == "type" else None,
        text_preview=_text_preview(step.text),
        target_selector=target.css_path if target is not None else None,
        matched_count_before=len(matches_before),
        visible_count_before=sum(1 for match in matches_before if match.visible),
        matched_selectors_before=_selectors(matches_before),
    )
    try:
        await _run_step(page, step, target=target)
    except Exception as exc:
        return replace(trace, status="failed", error=str(exc))

    matches_after = await _step_matches(page, step.query)
    return replace(
        trace,
        matched_count_after=len(matches_after),
        visible_count_after=sum(1 for match in matches_after if match.visible),
        matched_selectors_after=_selectors(matches_after),
    )


async def query_elements(page: Any, query: Query) -> list[LiveQueryMatch]:
    raw_matches = await page.evaluate(
        _LIVE_QUERY_EVAL_JS,
        {
            "mode": "query",
            "query": query_to_dict(query),
        },
    )
    return [LiveQueryMatch(**item) for item in raw_matches]


async def active_element(page: Any) -> LiveQueryMatch | None:
    payload = await page.evaluate(_LIVE_QUERY_EVAL_JS, {"mode": "active-element"})
    if payload is None:
        return None
    return LiveQueryMatch(**payload)


async def wait_for_query(
    page: Any,
    query: Query,
    *,
    state: str,
    timeout_ms: int = 3_000,
    poll_interval_ms: int = 50,
) -> None:
    deadline = asyncio.get_running_loop().time() + (timeout_ms / 1000.0)
    while True:
        matches = await query_elements(page, query)
        if state == "visible":
            if any(match.visible for match in matches):
                return
        elif state == "hidden":
            if not matches or all(not match.visible for match in matches):
                return
        else:  # pragma: no cover - guarded by parser
            raise ValueError(f"unsupported wait state `{state}`")
        if asyncio.get_running_loop().time() >= deadline:
            raise TimeoutError(f"timed out waiting for query to become {state}")
        await page.wait_for_timeout(poll_interval_ms)


async def _run_step(
    page: Any,
    step: ScenarioStep,
    *,
    target: LiveQueryMatch | None = None,
) -> None:
    if step.kind == "wait-for":
        if step.query is not None and step.state is not None:
            await wait_for_query(
                page,
                step.query,
                state=step.state,
                timeout_ms=step.timeout_ms or 3_000,
            )
            return
        await page.wait_for_timeout(step.timeout_ms or 0)
        return

    if step.kind == "press" and step.query is None:
        await page.keyboard.press(step.key or "")
        return

    target = target or await _first_match(page, step)
    locator = page.locator(f"css={target.css_path}").first

    if step.kind == "click":
        await locator.click()
        return
    if step.kind == "type":
        if step.clear:
            await locator.fill(step.text or "")
        else:
            await locator.type(step.text or "")
        return
    if step.kind == "select":
        await locator.select_option(value=step.value or "")
        return
    if step.kind == "press":
        await locator.focus()
        await page.keyboard.press(step.key or "")
        return
    if step.kind == "scroll-into-view":
        await locator.evaluate(
            """(node) => {
              node.scrollIntoView({block: "center", inline: "nearest", behavior: "instant"});
            }"""
        )
        return
    raise ValueError(f"unsupported scenario step `{step.kind}`")


async def _first_match(page: Any, step: ScenarioStep) -> LiveQueryMatch:
    if step.query is None:
        raise ValueError(f"scenario step `{step.kind}` requires a query")
    matches = await query_elements(page, step.query)
    if not matches:
        raise RuntimeError("query did not match any live elements")
    return matches[0]


async def _step_matches(page: Any, query: Query | None) -> list[LiveQueryMatch]:
    if query is None:
        return []
    return await query_elements(page, query)


def _selectors(matches: list[LiveQueryMatch]) -> tuple[str, ...]:
    selectors: list[str] = []
    for match in matches:
        if match.css_path not in selectors:
            selectors.append(match.css_path)
        if len(selectors) >= 5:
            break
    return tuple(selectors)


def _text_preview(text: str | None) -> str | None:
    if text is None:
        return None
    preview = " ".join(text.split())
    return preview[:80] if preview else None
