import "./styles.css";

type RegionId = "na" | "emea" | "apac";

type TrendPoint = {
  label: string;
  value: number;
};

type MixBar = {
  label: string;
  direct: number;
  partners: number;
  field: number;
};

type CohortRow = {
  label: string;
  values: number[];
};

type RegionData = {
  label: string;
  status: string;
  summaryTitle: string;
  summaryCopy: string;
  summaryTag: string;
  trendHeadline: string;
  mixHeadline: string;
  heatHeadline: string;
  trendPoints: TrendPoint[];
  mixBars: MixBar[];
  cohortColumns: string[];
  cohortRows: CohortRow[];
  focusNotes: string[];
  heroCaption: string;
  reportCaption: string;
};

const heroIllustration = svgDataUri(`
  <svg xmlns="http://www.w3.org/2000/svg" width="960" height="640" viewBox="0 0 960 640">
    <defs>
      <linearGradient id="heroGlow" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="#f1d0a6" />
        <stop offset="100%" stop-color="#7bc0b8" />
      </linearGradient>
    </defs>
    <rect width="960" height="640" fill="#112126" />
    <circle cx="184" cy="164" r="116" fill="url(#heroGlow)" opacity="0.85" />
    <circle cx="772" cy="116" r="84" fill="#2d5061" opacity="0.7" />
    <rect x="164" y="180" width="612" height="316" rx="34" fill="#f4eadb" />
    <rect x="206" y="228" width="272" height="188" rx="24" fill="#17303b" />
    <path d="M 238 370 C 284 300, 340 326, 386 268 S 452 222, 520 236" fill="none" stroke="#f1d0a6" stroke-width="18" stroke-linecap="round" />
    <rect x="526" y="236" width="188" height="22" rx="11" fill="#c16945" />
    <rect x="526" y="278" width="146" height="22" rx="11" fill="#d9c3a0" />
    <rect x="526" y="320" width="116" height="22" rx="11" fill="#7bc0b8" />
    <rect x="526" y="362" width="168" height="22" rx="11" fill="#214857" />
    <rect x="238" y="446" width="476" height="20" rx="10" fill="#e8dcc9" />
  </svg>
`);

const reportIllustration = svgDataUri(`
  <svg xmlns="http://www.w3.org/2000/svg" width="880" height="560" viewBox="0 0 880 560">
    <rect width="880" height="560" fill="#f1ebe0" />
    <rect x="112" y="92" width="656" height="376" rx="30" fill="#fffdf8" stroke="#d9c8b1" stroke-width="10" />
    <rect x="164" y="156" width="196" height="192" rx="24" fill="#183743" />
    <path d="M 196 316 L 244 248 L 288 286 L 332 198" fill="none" stroke="#7bc0b8" stroke-width="18" stroke-linecap="round" stroke-linejoin="round" />
    <circle cx="332" cy="198" r="16" fill="#c16945" />
    <rect x="404" y="168" width="238" height="24" rx="12" fill="#2a5668" />
    <rect x="404" y="218" width="168" height="20" rx="10" fill="#c16945" />
    <rect x="404" y="258" width="202" height="20" rx="10" fill="#d7b98e" />
    <rect x="404" y="316" width="208" height="88" rx="24" fill="#ecf5f3" />
    <rect x="436" y="344" width="82" height="28" rx="14" fill="#7bc0b8" />
    <rect x="532" y="344" width="48" height="28" rx="14" fill="#c16945" />
  </svg>
`);

const REGION_DATA: Record<RegionId, RegionData> = {
  na: {
    label: "North America",
    status: "North America · 3 watchpoints · staffing steady",
    summaryTitle: "Inventory recovery is pacing ahead of the demand dip.",
    summaryCopy:
      "Regional demand softened slightly, but replenishment recovered faster than forecast. The dashboard needs to keep the trend, channel mix, and queue pressure visible without clipping labels or compressing the analysis narrative.",
    summaryTag: "Ahead of plan",
    trendHeadline: "Renewal confidence climbed 12 points over five weeks.",
    mixHeadline: "Direct channels reopened faster than partner-led motions.",
    heatHeadline: "Backlog is cooling across launch operations and support queues.",
    trendPoints: [
      { label: "W1", value: 62 },
      { label: "W2", value: 66 },
      { label: "W3", value: 71 },
      { label: "W4", value: 77 },
      { label: "W5", value: 84 }
    ],
    mixBars: [
      { label: "Field", direct: 36, partners: 24, field: 20 },
      { label: "Partner", direct: 32, partners: 28, field: 18 },
      { label: "Retail", direct: 28, partners: 22, field: 16 },
      { label: "Digital", direct: 42, partners: 18, field: 14 }
    ],
    cohortColumns: ["Mon", "Tue", "Wed", "Thu"],
    cohortRows: [
      { label: "Launch ops", values: [1, 1, 0, 0] },
      { label: "Finance", values: [2, 1, 1, 0] },
      { label: "Support", values: [1, 2, 1, 0] }
    ],
    focusNotes: ["Demand stabilized", "Coverage recovered", "Escalations down"],
    heroCaption: "Signal board used to brief the revenue pod before the Monday cutover.",
    reportCaption: "The supporting brief image stays below intrinsic scale while the two-column layout collapses.",
  },
  emea: {
    label: "EMEA",
    status: "EMEA · 4 watchpoints · dock latency concentrated in two hubs",
    summaryTitle: "Fulfillment slack is concentrated in dock handoff windows.",
    summaryCopy:
      "The EMEA board shifts from growth pacing to dock handoff latency. This is a good scenario test because the summary title, analysis copy, and chart annotations all update without changing the rule selectors or breaking the chart geometry.",
    summaryTag: "Needs intervention",
    trendHeadline: "Confidence dipped mid-cycle, then recovered after staffing relief.",
    mixHeadline: "Partner motions are carrying more of the recovery load this week.",
    heatHeadline: "Backlog is clustered around fulfillment and customer support handoffs.",
    trendPoints: [
      { label: "W1", value: 58 },
      { label: "W2", value: 54 },
      { label: "W3", value: 60 },
      { label: "W4", value: 67 },
      { label: "W5", value: 73 }
    ],
    mixBars: [
      { label: "Field", direct: 24, partners: 34, field: 18 },
      { label: "Partner", direct: 26, partners: 38, field: 20 },
      { label: "Retail", direct: 22, partners: 28, field: 14 },
      { label: "Digital", direct: 30, partners: 32, field: 16 }
    ],
    cohortColumns: ["Mon", "Tue", "Wed", "Thu"],
    cohortRows: [
      { label: "Launch ops", values: [2, 2, 1, 1] },
      { label: "Finance", values: [1, 1, 1, 0] },
      { label: "Support", values: [3, 2, 2, 1] }
    ],
    focusNotes: ["Dock handoff delay", "Partner surge", "Support queue rising"],
    heroCaption: "Regional operators flagged the same dock handoff clusters visible in the EMEA heatmap.",
    reportCaption: "Even after the region switch, the supporting image stays loaded and the surrounding copy still wraps cleanly.",
  },
  apac: {
    label: "APAC",
    status: "APAC · 2 watchpoints · enablement pacing the launch kits",
    summaryTitle: "Launch kits are waiting on partner enablement completion.",
    summaryCopy:
      "The APAC view emphasizes kit readiness and partner enablement. The charts keep the same structure while values and narrative details move, which makes the example useful for testing selector stability and chart readability across dynamic content.",
    summaryTag: "Watch closely",
    trendHeadline: "Confidence is stable while enablement closes the last gap.",
    mixHeadline: "Digital and field channels are converging on the same launch pace.",
    heatHeadline: "Backlog is mostly isolated to onboarding and training follow-ups.",
    trendPoints: [
      { label: "W1", value: 64 },
      { label: "W2", value: 66 },
      { label: "W3", value: 68 },
      { label: "W4", value: 70 },
      { label: "W5", value: 72 }
    ],
    mixBars: [
      { label: "Field", direct: 30, partners: 20, field: 24 },
      { label: "Partner", direct: 28, partners: 24, field: 26 },
      { label: "Retail", direct: 24, partners: 18, field: 20 },
      { label: "Digital", direct: 34, partners: 16, field: 22 }
    ],
    cohortColumns: ["Mon", "Tue", "Wed", "Thu"],
    cohortRows: [
      { label: "Launch ops", values: [1, 1, 1, 0] },
      { label: "Finance", values: [0, 1, 0, 0] },
      { label: "Support", values: [1, 1, 1, 1] }
    ],
    focusNotes: ["Enablement lag", "Kit readiness", "Training queue stable"],
    heroCaption: "The APAC control room is calmer, but the same charts still need to read cleanly on mobile.",
    reportCaption: "The dashboard keeps real image nodes in view so cassius2 can validate loading and intrinsic scaling.",
  }
};

const MIX_COLORS = {
  direct: "#6ec4bb",
  partners: "#d57a4d",
  field: "#f1d0a6"
} as const;

const state = {
  region: "na" as RegionId
};

const appRoot = document.querySelector<HTMLDivElement>("#app");
if (!appRoot) {
  throw new Error("Missing app root.");
}
const app: HTMLDivElement = appRoot;

render();

function render() {
  const region = REGION_DATA[state.region];
  app.innerHTML = `
    <div
      id="signal-atlas-shell"
      class="shell"
      data-region="${state.region}"
      data-region-label="${region.label}"
    >
      <header class="masthead">
        <div class="brand-block">
          <p class="eyebrow">Signal Atlas</p>
          <h1 class="brand-title">Readable charts for responsive launch reviews.</h1>
          <p class="brand-copy">
            This example keeps SVG, DOM charts, wrapped analysis copy, and real image nodes under cassius2 verification.
          </p>
        </div>
        <div class="toolbar">
          <div id="region-tabs" class="segmented-control" role="toolbar" aria-label="Region controls">
            ${renderRegionButton("na", "North America")}
            ${renderRegionButton("emea", "EMEA")}
            ${renderRegionButton("apac", "APAC")}
          </div>
          <button id="export-brief" class="export-button" type="button">Export brief</button>
        </div>
      </header>

      <p id="atlas-status" class="atlas-status">${region.status}</p>

      <main class="workspace">
        <section id="chart-grid" class="chart-grid" aria-label="Chart workspace">
          <article class="summary-card">
            <div class="summary-head">
              <span class="summary-tag">${region.summaryTag}</span>
              <span class="summary-region">${region.label}</span>
            </div>
            <h2 id="summary-title">${region.summaryTitle}</h2>
            <p id="analysis-copy">${region.summaryCopy}</p>
            <ul class="focus-strip" aria-label="Current focus notes">
              ${region.focusNotes.map((note) => `<li class="focus-pill">${note}</li>`).join("")}
            </ul>
          </article>

          <article
            id="trend-card"
            class="chart-card"
            data-cassius-chart
            aria-label="Retention slope chart module"
          >
            <div class="card-copy">
              <p class="card-kicker">Retention slope</p>
              <h2>${region.trendHeadline}</h2>
            </div>
            ${renderTrendChart(region)}
          </article>

          <article
            id="mix-card"
            class="chart-card"
            data-cassius-chart
            aria-label="Channel mix chart module"
          >
            <div class="card-copy">
              <p class="card-kicker">Channel mix</p>
              <h2>${region.mixHeadline}</h2>
            </div>
            ${renderMixChart(region)}
          </article>

          <article
            id="cohort-card"
            class="chart-card"
            data-cassius-chart
            aria-label="Backlog heat chart module"
          >
            <div class="card-copy">
              <p class="card-kicker">Queue heat</p>
              <h2>${region.heatHeadline}</h2>
            </div>
            ${renderCohortChart(region)}
          </article>
        </section>

        <aside class="support-rail" aria-label="Supporting media">
          <figure class="media-card">
            <div class="image-frame image-frame-large">
              <img
                id="hero-illustration"
                src="${heroIllustration}"
                alt="Illustrated launch board with a projected signal path"
                loading="eager"
              />
            </div>
            <figcaption>${region.heroCaption}</figcaption>
          </figure>

          <figure class="media-card">
            <div class="image-frame image-frame-small">
              <img
                id="report-image"
                src="${reportIllustration}"
                alt="Briefing document with a small trend chart and callouts"
                loading="eager"
              />
            </div>
            <figcaption>${region.reportCaption}</figcaption>
          </figure>
        </aside>
      </main>
    </div>
  `;

  bindEvents();
}

function bindEvents() {
  const buttons = app.querySelectorAll<HTMLButtonElement>("[data-region-target]");
  for (const button of buttons) {
    button.addEventListener("click", () => {
      const target = button.dataset.regionTarget as RegionId | undefined;
      if (!target || target === state.region) {
        return;
      }
      state.region = target;
      render();
    });
  }
}

function renderRegionButton(regionId: RegionId, label: string) {
  const isActive = state.region === regionId;
  return `
    <button
      id="region-${regionId}"
      class="segment-button${isActive ? " is-active" : ""}"
      type="button"
      aria-pressed="${isActive}"
      data-region-target="${regionId}"
    >
      ${label}
    </button>
  `;
}

function renderTrendChart(region: RegionData) {
  const viewWidth = 360;
  const viewHeight = 220;
  const left = 42;
  const top = 32;
  const right = 316;
  const bottom = 170;
  const values = region.trendPoints.map((point) => point.value);
  const min = Math.min(...values) - 4;
  const max = Math.max(...values) + 4;
  const stepX = (right - left) / Math.max(region.trendPoints.length - 1, 1);
  const points = region.trendPoints.map((point, index) => {
    const x = left + index * stepX;
    const y = bottom - ((point.value - min) / (max - min || 1)) * (bottom - top);
    return { x, y, label: point.label, value: point.value };
  });
  const linePath = points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x.toFixed(2)} ${point.y.toFixed(2)}`).join(" ");
  const areaPath = `${linePath} L ${right} ${bottom} L ${left} ${bottom} Z`;

  return `
    <div id="trend-chart" class="chart-surface trend-chart" data-cassius-chart aria-label="Retention slope chart">
      <svg viewBox="0 0 ${viewWidth} ${viewHeight}" aria-hidden="true">
        <defs>
          <linearGradient id="trendFill" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#7bc0b8" stop-opacity="0.36" />
            <stop offset="100%" stop-color="#7bc0b8" stop-opacity="0.02" />
          </linearGradient>
        </defs>
        <rect x="22" y="18" width="316" height="166" rx="22" fill="#183743" opacity="0.06"></rect>
        <g stroke="#47606b" stroke-width="1" opacity="0.34">
          <line x1="${left}" y1="${bottom}" x2="${right}" y2="${bottom}"></line>
          <line x1="${left}" y1="${top + 22}" x2="${right}" y2="${top + 22}"></line>
          <line x1="${left}" y1="${top + 68}" x2="${right}" y2="${top + 68}"></line>
        </g>
        <path d="${areaPath}" fill="url(#trendFill)"></path>
        <path d="${linePath}" fill="none" stroke="#d57a4d" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"></path>
        ${points
          .map(
            (point) =>
              `<circle cx="${point.x.toFixed(2)}" cy="${point.y.toFixed(2)}" r="7" fill="#fff6ec" stroke="#d57a4d" stroke-width="4"></circle>`
          )
          .join("")}
      </svg>
      <div class="chart-legend">
        <span class="legend-chip">
          <span class="legend-swatch" style="background:#d57a4d"></span>
          <span>Confidence</span>
        </span>
      </div>
    </div>
  `;
}

function renderMixChart(region: RegionData) {
  const viewWidth = 360;
  const viewHeight = 220;
  const chartTop = 36;
  const chartBottom = 170;
  const barWidth = 42;
  const gap = 28;
  const startX = 58;
  const scaleHeight = chartBottom - chartTop;
  const bars = region.mixBars.map((bar, index) => {
    const total = bar.direct + bar.partners + bar.field;
    const x = startX + index * (barWidth + gap);
    const segments = [
      { key: "field", value: bar.field, color: MIX_COLORS.field },
      { key: "partners", value: bar.partners, color: MIX_COLORS.partners },
      { key: "direct", value: bar.direct, color: MIX_COLORS.direct }
    ] as const;
    let cursor = chartBottom;
    const rects = segments.map((segment) => {
      const height = (segment.value / 100) * scaleHeight;
      cursor -= height;
      return `<rect x="${x}" y="${cursor.toFixed(2)}" width="${barWidth}" height="${height.toFixed(2)}" rx="14" fill="${segment.color}"></rect>`;
    });
    return {
      x,
      total,
      label: bar.label,
      rects: rects.join("")
    };
  });

  return `
    <div id="mix-chart" class="chart-surface mix-chart" data-cassius-chart aria-label="Channel mix chart">
      <svg viewBox="0 0 ${viewWidth} ${viewHeight}" aria-hidden="true">
        <rect x="22" y="18" width="316" height="170" rx="24" fill="#183743" opacity="0.05"></rect>
        <g stroke="#5f6c70" stroke-width="1" opacity="0.28">
          <line x1="42" y1="${chartBottom}" x2="322" y2="${chartBottom}"></line>
          <line x1="42" y1="${chartTop + 18}" x2="322" y2="${chartTop + 18}"></line>
          <line x1="42" y1="${chartTop + 70}" x2="322" y2="${chartTop + 70}"></line>
        </g>
        ${bars.map((bar) => bar.rects).join("")}
      </svg>
      <div class="chart-legend chart-legend-wide">
        <span class="legend-chip"><span class="legend-swatch" style="background:${MIX_COLORS.direct}"></span><span>Direct</span></span>
        <span class="legend-chip"><span class="legend-swatch" style="background:${MIX_COLORS.partners}"></span><span>Partners</span></span>
        <span class="legend-chip"><span class="legend-swatch" style="background:${MIX_COLORS.field}"></span><span>Field</span></span>
      </div>
    </div>
  `;
}

function renderCohortChart(region: RegionData) {
  const columns = [94, 148, 202, 256];
  const rows = [74, 118, 162];
  const cellColors = ["#f3f2ee", "#ecf5f3", "#c8ebe5", "rgba(213, 122, 77, 0.26)"];
  return `
    <div id="cohort-chart" class="chart-surface cohort-chart" data-cassius-chart aria-label="Backlog heat map">
      <svg viewBox="0 0 320 220" aria-hidden="true">
        <rect x="18" y="18" width="284" height="184" rx="22" fill="#183743" opacity="0.05"></rect>
        ${region.cohortRows
          .map((row, rowIndex) =>
            row.values
              .map((value, columnIndex) => {
                const x = columns[columnIndex];
                const y = rows[rowIndex];
                return `<rect x="${x}" y="${y}" width="34" height="30" rx="10" fill="${cellColors[value]}"></rect>`;
              })
              .join("")
          )
          .join("")}
      </svg>
      <div class="chart-legend chart-legend-wide">
        <span class="legend-chip"><span class="legend-swatch" style="background:#ecf5f3"></span><span>Low</span></span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#c8ebe5"></span><span>Medium</span></span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#d57a4d"></span><span>High</span></span>
      </div>
    </div>
  `;
}

function svgDataUri(svg: string) {
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
}
