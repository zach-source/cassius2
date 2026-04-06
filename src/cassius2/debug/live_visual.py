from __future__ import annotations

from typing import Any

_LIVE_VISUAL_ADVISORY_JS = r"""
() => {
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

  const bridgeHints = (() => {
    try {
      const bridge = globalThis.window && globalThis.window.__cassius;
      if (!bridge || typeof bridge.getHints !== "function") {
        return {};
      }
      const hints = bridge.getHints();
      return hints && typeof hints === "object" && !Array.isArray(hints) ? hints : {};
    } catch {
      return {};
    }
  })();

  const hintedSelector = (key) => {
    const selector = bridgeHints[key];
    if (typeof selector !== "string" || selector.trim().length === 0) {
      return null;
    }
    try {
      const match = document.querySelector(selector);
      return match && isVisible(match) ? match : null;
    } catch {
      return null;
    }
  };

  const rectJson = (rect) => ({
    x: Number(rect.x.toFixed(2)),
    y: Number(rect.y.toFixed(2)),
    width: Number(rect.width.toFixed(2)),
    height: Number(rect.height.toFixed(2)),
    right: Number((rect.x + rect.width).toFixed(2)),
    bottom: Number((rect.y + rect.height).toFixed(2)),
  });

  const rectFromSides = (left, top, right, bottom) => {
    if (right <= left || bottom <= top) {
      return null;
    }
    return rectJson({ x: left, y: top, width: right - left, height: bottom - top });
  };

  const rectArea = (rect) => Math.max(0, rect.width) * Math.max(0, rect.height);

  const intersectRects = (left, right) => {
    const x = Math.max(left.left, right.left);
    const y = Math.max(left.top, right.top);
    const r = Math.min(left.right, right.right);
    const b = Math.min(left.bottom, right.bottom);
    if (r <= x || b <= y) {
      return null;
    }
    return { left: x, top: y, right: r, bottom: b, width: r - x, height: b - y };
  };

  const unionRects = (rects) => {
    if (!rects.length) {
      return null;
    }
    const left = Math.min(...rects.map((rect) => rect.left));
    const top = Math.min(...rects.map((rect) => rect.top));
    const right = Math.max(...rects.map((rect) => rect.right));
    const bottom = Math.max(...rects.map((rect) => rect.bottom));
    return { left, top, right, bottom, width: right - left, height: bottom - top };
  };

  const verticalOverlap = (left, right) => Math.max(0, Math.min(left.bottom, right.bottom) - Math.max(left.top, right.top));

  const distancePointToRect = (point, rect) => {
    const dx = Math.max(rect.left - point.x, 0, point.x - rect.right);
    const dy = Math.max(rect.top - point.y, 0, point.y - rect.bottom);
    return Math.hypot(dx, dy);
  };

  const svgPointToScreen = (node, point) => {
    const owner = node.ownerSVGElement || node;
    if (!owner || typeof owner.createSVGPoint !== "function") {
      return null;
    }
    const ctm = node.getScreenCTM();
    if (!ctm) {
      return null;
    }
    const svgPoint = owner.createSVGPoint();
    svgPoint.x = point.x;
    svgPoint.y = point.y;
    return svgPoint.matrixTransform(ctm);
  };

  const minPathDistanceToRect = (path, rect) => {
    try {
      const total = path.getTotalLength();
      const sampleCount = Math.max(24, Math.min(96, Math.round(total / 6)));
      let best = Infinity;
      for (let index = 0; index <= sampleCount; index += 1) {
        const point = path.getPointAtLength((total * index) / sampleCount);
        const screenPoint = svgPointToScreen(path, point);
        if (!screenPoint) {
          continue;
        }
        best = Math.min(best, distancePointToRect(screenPoint, rect));
      }
      return Number.isFinite(best) ? best : null;
    } catch {
      return null;
    }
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

  const cssPath = (node) => {
    if (node.id) {
      return `#${escapeCss(node.id)}`;
    }
    const testId = node.getAttribute("data-testid");
    if (testId) {
      return `[data-testid="${String(testId).replace(/"/g, '\\"')}"]`;
    }
    const segments = [];
    let current = node;
    while (current && current.nodeType === Node.ELEMENT_NODE && segments.length < 5) {
      let segment = current.localName.toLowerCase();
      if (current.parentElement) {
        const siblings = Array.from(current.parentElement.children).filter((item) => item.localName === current.localName);
        if (siblings.length > 1) {
          segment += `:nth-of-type(${siblings.indexOf(current) + 1})`;
        }
      }
      segments.unshift(segment);
      current = current.parentElement;
    }
    return segments.join(" > ");
  };

  const interactive = (node) => {
    const role = (node.getAttribute("role") || "").toLowerCase();
    const tag = node.tagName.toLowerCase();
    if (["button", "input", "select", "textarea", "summary"].includes(tag)) {
      return true;
    }
    if (tag === "a" && node.hasAttribute("href")) {
      return true;
    }
    return ["button", "link", "textbox", "combobox", "tab", "switch", "checkbox", "radio"].includes(role);
  };

  const textLength = (node) => (node.innerText || node.textContent || "").replace(/\s+/g, " ").trim().length;
  const isEyebrowNode = (node) => {
    if (!isVisible(node)) {
      return false;
    }
    const style = getComputedStyle(node);
    const fontSize = Number.parseFloat(style.fontSize || "0") || 0;
    const letterSpacing = Number.parseFloat(style.letterSpacing || "0") || 0;
    return (
      textLength(node) >= 2 &&
      textLength(node) <= 48 &&
      fontSize <= 14 &&
      (node.classList.contains("eyebrow") || style.textTransform === "uppercase" || letterSpacing >= 1.1)
    );
  };
  const hasVisualFrame = (node) => {
    const style = getComputedStyle(node);
    const background = style.backgroundColor || "";
    const borderRadius = Number.parseFloat(style.borderTopLeftRadius || "0") || 0;
    const borderWidth = Number.parseFloat(style.borderTopWidth || "0") || 0;
    const opaqueBackground =
      background !== "transparent" &&
      background !== "rgba(0, 0, 0, 0)" &&
      background !== "rgb(0, 0, 0, 0)";
    return opaqueBackground || borderRadius > 0 || borderWidth > 0;
  };

  const headingDescendants = (node) => Array.from(node.querySelectorAll("h1, h2, h3")).filter(isVisible);
  const contentRectsForNode = (node) => {
    if (textLength(node) >= 3) {
      const range = document.createRange();
      range.selectNodeContents(node);
      const rects = Array.from(range.getClientRects()).filter((rect) => rect.width > 0 && rect.height > 0);
      if (rects.length > 0) {
        return rects;
      }
    }
    return [node.getBoundingClientRect()];
  };
  const elementRectUnion = (nodes) => {
    const rects = nodes.flatMap((node) => contentRectsForNode(node));
    return unionRects(rects);
  };
  const trackCount = (template) => {
    if (!template || template === "none") {
      return 0;
    }
    const normalized = String(template).trim();
    if (!normalized) {
      return 0;
    }
    return normalized.split(/\s+/).filter(Boolean).length;
  };
  const candidateContainerForHeading = (heading) => {
    let current = heading.parentElement;
    let depth = 0;
    while (current && depth < 4) {
      if (isVisible(current)) {
        const rect = current.getBoundingClientRect();
        const style = getComputedStyle(current);
        if (
          rect.width >= window.innerWidth * 0.22 &&
          rect.width <= window.innerWidth * 0.75 &&
          rect.width > heading.getBoundingClientRect().width * 1.2 &&
          style.display !== "inline"
        ) {
          return current;
        }
      }
      current = current.parentElement;
      depth += 1;
    }
    return null;
  };

  const firstBandCandidates = allElements.filter((node) => {
    if (!isVisible(node)) {
      return false;
    }
    const tagName = (node.tagName || "").toLowerCase();
    if (tagName === "html" || tagName === "body") {
      return false;
    }
    const rect = node.getBoundingClientRect();
    if (rect.top < -4 || rect.top > window.innerHeight * 0.22) {
      return false;
    }
    if (rect.width < window.innerWidth * 0.72) {
      return false;
    }
    if (rect.height < 120 || rect.height > window.innerHeight * 0.82) {
      return false;
    }
    if (headingDescendants(node).length === 0) {
      return false;
    }
    if (!hasVisualFrame(node)) {
      return false;
    }
    return true;
  });

  firstBandCandidates.sort((left, right) => {
    const lrect = left.getBoundingClientRect();
    const rrect = right.getBoundingClientRect();
    return lrect.top - rrect.top || rrect.width - lrect.width || rrect.height - lrect.height;
  });

  const band = hintedSelector("hero") || firstBandCandidates[0];
  const advisories = [];
  if (band) {
    const bandRect = band.getBoundingClientRect();
    const bandSelector = cssPath(band);

    const contentNodes = allElements.filter((node) => {
      if (!band.contains(node) || !isVisible(node)) {
        return false;
      }
      if (node === band) {
        return false;
      }
      const rect = node.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) {
        return false;
      }
      if (rect.width >= bandRect.width * 0.84 && rect.height >= bandRect.height * 0.22 && node.children.length > 0) {
        return false;
      }
      return textLength(node) >= 3 || interactive(node);
    });

    const unionRect = (() => {
      if (contentNodes.length < 2) {
        return null;
      }
      return elementRectUnion(contentNodes);
    })();

    let underfilled = false;
    if (unionRect) {
      const contentRatio = unionRect.width / Math.max(bandRect.width, 1);
      const unusedRightRatio = (bandRect.right - unionRect.right) / Math.max(bandRect.width, 1);
      const unusedRightRegion = rectFromSides(unionRect.right, bandRect.top, bandRect.right, bandRect.bottom);
      if (contentRatio < 0.66 && unusedRightRatio > 0.18) {
        underfilled = true;
        advisories.push({
          kind: "hero-band-underfilled",
          severity: "low",
          confidence: 0.81,
          surface_selector: bandSelector,
          container_selector: bandSelector,
          observed_metrics: {
            band_width: Number(bandRect.width.toFixed(2)),
            content_width: Number(unionRect.width.toFixed(2)),
            content_width_ratio: Number(contentRatio.toFixed(3)),
            unused_right_ratio: Number(unusedRightRatio.toFixed(3)),
            content_node_count: contentNodes.length,
            band_bounds: rectJson(bandRect),
            content_bounds: rectFromSides(unionRect.left, unionRect.top, unionRect.right, unionRect.bottom),
            unused_regions: unusedRightRegion ? [unusedRightRegion] : [],
          },
          critique: "The first band leaves a large unused region to the right of its visible content, so the opening layout underuses available width.",
          source: "live",
        });
      }
    }

    if (underfilled) {
      const headings = headingDescendants(band)
        .map((node) => ({ node, rect: node.getBoundingClientRect(), fontSize: Number.parseFloat(getComputedStyle(node).fontSize || "0") || 0 }))
        .sort((left, right) => right.fontSize - left.fontSize || left.rect.top - right.rect.top);
      const heading = headings[0];
      if (heading) {
        const range = document.createRange();
        range.selectNodeContents(heading.node);
        const lineRects = Array.from(range.getClientRects()).filter((rect) => rect.width > 0 && rect.height > 0);
        const lineCount = lineRects.length;
        const maxLineWidth = lineRects.length > 0 ? Math.max(...lineRects.map((rect) => rect.width)) : heading.rect.width;
        const lineUnion = lineRects.length > 0
          ? {
              left: Math.min(...lineRects.map((rect) => rect.left)),
              top: Math.min(...lineRects.map((rect) => rect.top)),
              right: Math.max(...lineRects.map((rect) => rect.right)),
              bottom: Math.max(...lineRects.map((rect) => rect.bottom)),
            }
          : {
              left: heading.rect.left,
              top: heading.rect.top,
              right: heading.rect.right,
              bottom: heading.rect.bottom,
            };
        const headingUnusedRegion = rectFromSides(
          lineUnion.right,
          lineUnion.top,
          bandRect.right,
          lineUnion.bottom
        );
        if (lineCount >= 3 && maxLineWidth < bandRect.width * 0.58) {
          advisories.push({
            kind: "headline-measure-too-narrow",
            severity: "low",
            confidence: 0.79,
            surface_selector: cssPath(heading.node),
            container_selector: bandSelector,
            observed_metrics: {
              max_line_width: Number(maxLineWidth.toFixed(2)),
              line_count: lineCount,
              viewport_width: window.innerWidth,
              max_line_width_ratio: Number((maxLineWidth / Math.max(window.innerWidth, 1)).toFixed(3)),
              band_width: Number(bandRect.width.toFixed(2)),
              container_bounds: rectJson(bandRect),
              heading_bounds: rectJson(heading.rect),
              heading_line_bounds: rectFromSides(lineUnion.left, lineUnion.top, lineUnion.right, lineUnion.bottom),
              unused_regions: headingUnusedRegion ? [headingUnusedRegion] : [],
            },
            critique: "The primary heading wraps into a narrow column even though the opening band has unused width, which makes the headline feel cramped.",
            source: "live",
          });
        }
      }
    }
  }

  const heroCompositionCandidates = allElements.filter((node) => {
    if (!isVisible(node)) {
      return false;
    }
    const tagName = (node.tagName || "").toLowerCase();
    if (tagName === "html" || tagName === "body") {
      return false;
    }
    const rect = node.getBoundingClientRect();
    if (rect.top < -4 || rect.top > window.innerHeight * 0.26) {
      return false;
    }
    if (rect.width < window.innerWidth * 0.6 || rect.height < 180 || rect.height > window.innerHeight * 1.5) {
      return false;
    }
    if (headingDescendants(node).length === 0) {
      return false;
    }
    const style = getComputedStyle(node);
    const isGrid = style.display.includes("grid") && trackCount(style.gridTemplateColumns) >= 2;
    const isFlexRow = style.display.includes("flex") && style.flexDirection.startsWith("row");
    if (!isGrid && !isFlexRow) {
      return false;
    }
    const mediaCount = Array.from(node.querySelectorAll("img, svg, video")).filter((child) => {
      if (!isVisible(child)) {
        return false;
      }
      const childRect = child.getBoundingClientRect();
      return childRect.width >= rect.width * 0.24 && childRect.height >= 120;
    }).length;
    return mediaCount > 0 && (hasVisualFrame(node) || style.borderTopWidth !== "0px");
  });

  heroCompositionCandidates.sort((left, right) => {
    const lrect = left.getBoundingClientRect();
    const rrect = right.getBoundingClientRect();
    const leftArea = lrect.width * lrect.height;
    const rightArea = rrect.width * rrect.height;
    return lrect.top - rrect.top || leftArea - rightArea || lrect.left - rrect.left;
  });

  const heroComposition = heroCompositionCandidates[0];
  if (heroComposition) {
    const heroRect = heroComposition.getBoundingClientRect();
    const mediaElements = Array.from(heroComposition.querySelectorAll("img, svg, video"))
      .filter((node) => isVisible(node))
      .map((node) => ({ node, rect: node.getBoundingClientRect() }))
      .filter(({ rect }) => rect.width >= heroRect.width * 0.24 && rect.height >= 120)
      .sort((left, right) => (right.rect.width * right.rect.height) - (left.rect.width * left.rect.height));
    const primaryMedia = mediaElements[0];
    if (primaryMedia) {
      const mediaContainer = primaryMedia.node.closest("figure, picture, [data-cassius-chart], .media, .hero-media") || primaryMedia.node;
      const copyNodes = allElements.filter((node) => {
        if (!heroComposition.contains(node) || !isVisible(node)) {
          return false;
        }
        if (node === heroComposition || mediaContainer.contains(node)) {
          return false;
        }
        if (node.children.length > 0 && textLength(node) < 3 && headingDescendants(node).length === 0) {
          return false;
        }
        return /^(H[1-6]|P|BLOCKQUOTE|SPAN|DIV)$/.test(node.tagName || "") || textLength(node) >= 8 || headingDescendants(node).length > 0;
      });
      const copyRect = elementRectUnion(copyNodes);
      if (copyRect) {
        const copyWidthRatio = copyRect.width / Math.max(heroRect.width, 1);
        const mediaWidthRatio = primaryMedia.rect.width / Math.max(heroRect.width, 1);
        const gutter = Math.max(0, primaryMedia.rect.left - copyRect.right, copyRect.left - primaryMedia.rect.right);
        const overlap = verticalOverlap(copyRect, primaryMedia.rect);
        if (overlap >= Math.min(copyRect.height, primaryMedia.rect.height) * 0.14 && (copyWidthRatio < 0.38 || copyWidthRatio > 0.62)) {
          const unusedRegion = primaryMedia.rect.left >= copyRect.right
            ? rectFromSides(copyRect.right, Math.max(copyRect.top, primaryMedia.rect.top), primaryMedia.rect.left, Math.min(copyRect.bottom, primaryMedia.rect.bottom))
            : primaryMedia.rect.right <= copyRect.left
              ? rectFromSides(primaryMedia.rect.right, Math.max(copyRect.top, primaryMedia.rect.top), copyRect.left, Math.min(copyRect.bottom, primaryMedia.rect.bottom))
              : null;
          advisories.push({
            kind: "hero-split-balance",
            severity: "medium",
            confidence: 0.85,
            surface_selector: cssPath(heroComposition),
            container_selector: cssPath(heroComposition),
            observed_metrics: {
              copy_width_ratio: Number(copyWidthRatio.toFixed(3)),
              media_width_ratio: Number(mediaWidthRatio.toFixed(3)),
              gutter_px: Number(gutter.toFixed(2)),
              band_bounds: rectJson(heroRect),
              copy_bounds: rectFromSides(copyRect.left, copyRect.top, copyRect.right, copyRect.bottom),
              media_bounds: rectJson(primaryMedia.rect),
              unused_regions: unusedRegion ? [unusedRegion] : [],
            },
            critique: "The opening hero splits copy and media into an imbalanced column ratio, leaving one side too narrow for the available width.",
            source: "live",
          });
        }
      }

      const viewportRect = { left: 0, top: 0, right: window.innerWidth, bottom: window.innerHeight };
      const clippedToViewport = intersectRects(primaryMedia.rect, viewportRect);
      const clippedVisible = clippedToViewport ? intersectRects(clippedToViewport, heroRect) : null;
      const visibleAreaRatio = clippedVisible ? rectArea(clippedVisible) / Math.max(rectArea(primaryMedia.rect), 1) : 0;
      if (visibleAreaRatio < 0.95) {
        advisories.push({
          kind: "media-cropped-in-opening-band",
          severity: "medium",
          confidence: 0.88,
          surface_selector: cssPath(primaryMedia.node),
          container_selector: cssPath(heroComposition),
          observed_metrics: {
            visible_area_ratio: Number(visibleAreaRatio.toFixed(3)),
            media_bounds: rectJson(primaryMedia.rect),
            visible_media_bounds: clippedVisible ? rectFromSides(clippedVisible.left, clippedVisible.top, clippedVisible.right, clippedVisible.bottom) : null,
            viewport_width: window.innerWidth,
            viewport_height: window.innerHeight,
          },
          critique: "The opening-band media is partially cropped by the first viewport, so the hero visual is not fully visible on load.",
          source: "live",
        });
      }
    }
  }

  const headingBlockAdvisories = [];
  const headingStackAdvisories = [];
  const viewportHeadings = allElements
    .filter((node) => /^H[1-3]$/.test(node.tagName || "") && isVisible(node))
    .map((node) => ({ node, rect: node.getBoundingClientRect(), fontSize: Number.parseFloat(getComputedStyle(node).fontSize || "0") || 0 }))
    .filter(({ rect }) => rect.top >= -4 && rect.top <= window.innerHeight * 0.78);

  for (const { node, rect } of viewportHeadings) {
    const range = document.createRange();
    range.selectNodeContents(node);
    const lineRects = Array.from(range.getClientRects()).filter((item) => item.width > 0 && item.height > 0);
    if (lineRects.length < 2) {
      continue;
    }
    const maxLineWidth = Math.max(...lineRects.map((item) => item.width));
    const lineUnion = {
      left: Math.min(...lineRects.map((item) => item.left)),
      top: Math.min(...lineRects.map((item) => item.top)),
      right: Math.max(...lineRects.map((item) => item.right)),
      bottom: Math.max(...lineRects.map((item) => item.bottom)),
    };
    const container = candidateContainerForHeading(node);
    if (!container || !isVisible(container)) {
      continue;
    }
    const containerRect = container.getBoundingClientRect();
    const unusedRightRatio = (containerRect.right - lineUnion.right) / Math.max(containerRect.width, 1);
    if (maxLineWidth >= containerRect.width * 0.64 || unusedRightRatio <= 0.24) {
      continue;
    }
    const unusedRegion = rectFromSides(lineUnion.right, lineUnion.top, containerRect.right, lineUnion.bottom);
    if (!unusedRegion) {
      continue;
    }
    headingBlockAdvisories.push({
      kind: "heading-block-underfilled",
      severity: "low",
      confidence: 0.8,
      surface_selector: cssPath(node),
      container_selector: cssPath(container),
      observed_metrics: {
        max_line_width: Number(maxLineWidth.toFixed(2)),
        line_count: lineRects.length,
        container_width: Number(containerRect.width.toFixed(2)),
        max_line_width_ratio: Number((maxLineWidth / Math.max(containerRect.width, 1)).toFixed(3)),
        container_bounds: rectJson(containerRect),
        heading_bounds: rectJson(rect),
        heading_line_bounds: rectFromSides(lineUnion.left, lineUnion.top, lineUnion.right, lineUnion.bottom),
        unused_regions: [unusedRegion],
      },
      critique: "This heading wraps into a narrower measure than its own container requires, leaving usable horizontal space inside the heading block.",
      source: "live",
    });
  }

  for (const { node, rect } of viewportHeadings) {
    const parent = node.parentElement;
    if (!parent || !isVisible(parent)) {
      continue;
    }
    const siblings = Array.from(parent.children).filter(isVisible);
    const index = siblings.indexOf(node);
    if (index <= 0) {
      continue;
    }
    const eyebrow = siblings[index - 1];
    if (!eyebrow || !isEyebrowNode(eyebrow)) {
      continue;
    }
    const gap = rect.top - eyebrow.getBoundingClientRect().bottom;
    if (gap >= 4 && gap <= 12) {
      continue;
    }
    headingStackAdvisories.push({
      kind: "heading-stack-gap-too-tight",
      severity: gap < 4 ? "low" : "medium",
      confidence: 0.86,
      surface_selector: cssPath(node),
      container_selector: cssPath(parent),
      observed_metrics: {
        gap_px: Number(gap.toFixed(2)),
        eyebrow_bounds: rectJson(eyebrow.getBoundingClientRect()),
        heading_bounds: rectJson(rect),
        container_bounds: rectJson(parent.getBoundingClientRect()),
      },
      critique: gap < 4
        ? "The eyebrow label and heading are stacked with too little vertical separation, so the title cluster reads as cramped."
        : "The eyebrow label sits too far from its heading, which weakens the title stack rhythm.",
      source: "live",
    });
  }

  const chartSpacingAdvisories = [];
  const svgRoots = Array.from(document.querySelectorAll("svg")).filter((node) => {
    if (!isVisible(node)) {
      return false;
    }
    const rect = node.getBoundingClientRect();
    return rect.width >= 180 && rect.height >= 100 && rect.top <= window.innerHeight * 0.95 && rect.bottom >= 0;
  });

  for (const svg of svgRoots) {
    const svgRect = svg.getBoundingClientRect();
    const boxRect = (box) => ({
      x: box.x,
      y: box.y,
      left: box.x,
      top: box.y,
      right: box.x + box.width,
      bottom: box.y + box.height,
      width: box.width,
      height: box.height,
    });
    const explicitBars = Array.from(svg.querySelectorAll('[data-cassius-chart-mark="bar"]'));
    const bars = Array.from(explicitBars.length > 0 ? explicitBars : svg.querySelectorAll("rect")).filter((node) => {
      const box = node.getBBox();
      return box.width >= 20 && box.height >= 32;
    });
    const explicitLabels = Array.from(svg.querySelectorAll("[data-cassius-chart-label]"));
    const labels = Array.from(explicitLabels.length > 0 ? explicitLabels : svg.querySelectorAll("text")).filter((node) => textLength(node) > 0);
    let worstBarGap = null;
    for (const bar of bars) {
      const barBox = bar.getBBox();
      const barRect = boxRect(barBox);
      const label = labels
        .map((candidate) => {
          const box = candidate.getBBox();
          const rect = boxRect(box);
          const baselineY = candidate.y && candidate.y.baseVal && candidate.y.baseVal.numberOfItems
            ? candidate.y.baseVal.getItem(0).value
            : rect.bottom;
          return { node: candidate, rect, baselineY };
        })
        .filter(({ rect, baselineY }) => {
          const centerDelta = Math.abs((rect.left + rect.right) / 2 - (barRect.left + barRect.right) / 2);
          const gap = baselineY - barRect.bottom;
          return centerDelta <= Math.max(barRect.width, 36) && gap >= -2 && gap <= 14;
        })
        .sort((left, right) => (left.baselineY - barRect.bottom) - (right.baselineY - barRect.bottom))[0];
      if (!label) {
        continue;
      }
      const gap = label.baselineY - barRect.bottom;
      if (gap < 3 && (!worstBarGap || gap < worstBarGap.gap)) {
        worstBarGap = { gap, barRect, labelRect: label.rect, labelNode: label.node, barNode: bar };
      }
    }
    if (worstBarGap) {
      chartSpacingAdvisories.push({
        kind: "chart-label-gap-too-tight",
        severity: "medium",
        confidence: 0.9,
        surface_selector: cssPath(svg),
        container_selector: cssPath(svg.closest("[data-cassius-chart]") || svg),
        observed_metrics: {
          gap_px: Number(worstBarGap.gap.toFixed(2)),
          svg_bounds: rectJson(svgRect),
          mark_bounds: rectJson(worstBarGap.barRect),
          label_bounds: rectJson(worstBarGap.labelRect),
        },
        critique: "A chart label sits too close to its bar, which reduces legibility between the mark and its caption.",
        source: "live",
      });
    }

    const explicitLines = Array.from(svg.querySelectorAll('[data-cassius-chart-mark="line"]'));
    const lineMarks = Array.from(explicitLines.length > 0 ? explicitLines : svg.querySelectorAll("path")).filter((node) => {
      const rect = node.getBoundingClientRect();
      const style = getComputedStyle(node);
      return rect.width >= 80 && rect.height >= 18 && style.stroke && style.stroke !== "none";
    });
    const explicitAnnotations = Array.from(svg.querySelectorAll("[data-cassius-chart-annotation]"));
    const annotationCandidates = Array.from(explicitAnnotations.length > 0 ? explicitAnnotations : svg.querySelectorAll("text")).filter((node) => {
      if (textLength(node) < 2) {
        return false;
      }
      const rect = boxRect(node.getBBox());
      return rect.bottom <= svg.viewBox.baseVal.height - 12;
    });
    let worstAnnotation = null;
    for (const annotation of annotationCandidates) {
      const annotationRect = boxRect(annotation.getBBox());
      let bestDistance = Infinity;
      for (const line of lineMarks) {
        const total = line.getTotalLength();
        const sampleCount = Math.max(24, Math.min(96, Math.round(total / 6)));
        let distance = Infinity;
        for (let index = 0; index <= sampleCount; index += 1) {
          const point = line.getPointAtLength((total * index) / sampleCount);
          distance = Math.min(distance, distancePointToRect(point, annotationRect));
        }
        if (distance !== null) {
          bestDistance = Math.min(bestDistance, distance);
        }
      }
      if (Number.isFinite(bestDistance) && bestDistance < 4 && (!worstAnnotation || bestDistance < worstAnnotation.distance)) {
        worstAnnotation = { distance: bestDistance, rect: annotationRect, node: annotation };
      }
    }
    if (worstAnnotation) {
      chartSpacingAdvisories.push({
        kind: "chart-annotation-on-mark",
        severity: "medium",
        confidence: 0.9,
        surface_selector: cssPath(svg),
        container_selector: cssPath(svg.closest("[data-cassius-chart]") || svg),
        observed_metrics: {
          clearance_px: Number(worstAnnotation.distance.toFixed(2)),
          svg_bounds: rectJson(svgRect),
          annotation_bounds: rectJson(worstAnnotation.rect),
        },
        critique: "A chart annotation sits on or too near the plotted line, which makes the data mark harder to read.",
        source: "live",
      });
    }
  }

  advisories.push(...headingBlockAdvisories);
  advisories.push(...headingStackAdvisories);
  advisories.push(...chartSpacingAdvisories);

  return advisories;
}
"""


async def detect_live_visual_advisories(page: Any) -> list[dict[str, Any]]:
    payload = await page.evaluate(_LIVE_VISUAL_ADVISORY_JS)
    if not isinstance(payload, list):
        return []
    return [item for item in payload if isinstance(item, dict)]
