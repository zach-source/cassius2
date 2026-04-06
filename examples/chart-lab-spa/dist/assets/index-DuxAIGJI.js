(function(){const r=document.createElement("link").relList;if(r&&r.supports&&r.supports("modulepreload"))return;for(const t of document.querySelectorAll('link[rel="modulepreload"]'))o(t);new MutationObserver(t=>{for(const a of t)if(a.type==="childList")for(const n of a.addedNodes)n.tagName==="LINK"&&n.rel==="modulepreload"&&o(n)}).observe(document,{childList:!0,subtree:!0});function s(t){const a={};return t.integrity&&(a.integrity=t.integrity),t.referrerPolicy&&(a.referrerPolicy=t.referrerPolicy),t.crossOrigin==="use-credentials"?a.credentials="include":t.crossOrigin==="anonymous"?a.credentials="omit":a.credentials="same-origin",a}function o(t){if(t.ep)return;t.ep=!0;const a=s(t);fetch(t.href,a)}})();const W=T(`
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
`),A=T(`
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
`),P={na:{label:"North America",status:"North America · 3 watchpoints · staffing steady",summaryTitle:"Inventory recovery is pacing ahead of the demand dip.",summaryCopy:"Regional demand softened slightly, but replenishment recovered faster than forecast. The dashboard needs to keep the trend, channel mix, and queue pressure visible without clipping labels or compressing the analysis narrative.",summaryTag:"Ahead of plan",trendHeadline:"Renewal confidence climbed 12 points over five weeks.",mixHeadline:"Direct channels reopened faster than partner-led motions.",heatHeadline:"Backlog is cooling across launch operations and support queues.",trendPoints:[{label:"W1",value:62},{label:"W2",value:66},{label:"W3",value:71},{label:"W4",value:77},{label:"W5",value:84}],mixBars:[{label:"Field",direct:36,partners:24,field:20},{label:"Partner",direct:32,partners:28,field:18},{label:"Retail",direct:28,partners:22,field:16},{label:"Digital",direct:42,partners:18,field:14}],cohortColumns:["Mon","Tue","Wed","Thu"],cohortRows:[{label:"Launch ops",values:[1,1,0,0]},{label:"Finance",values:[2,1,1,0]},{label:"Support",values:[1,2,1,0]}],focusNotes:["Demand stabilized","Coverage recovered","Escalations down"],heroCaption:"Signal board used to brief the revenue pod before the Monday cutover.",reportCaption:"The supporting brief image stays below intrinsic scale while the two-column layout collapses."},emea:{label:"EMEA",status:"EMEA · 4 watchpoints · dock latency concentrated in two hubs",summaryTitle:"Fulfillment slack is concentrated in dock handoff windows.",summaryCopy:"The EMEA board shifts from growth pacing to dock handoff latency. This is a good scenario test because the summary title, analysis copy, and chart annotations all update without changing the rule selectors or breaking the chart geometry.",summaryTag:"Needs intervention",trendHeadline:"Confidence dipped mid-cycle, then recovered after staffing relief.",mixHeadline:"Partner motions are carrying more of the recovery load this week.",heatHeadline:"Backlog is clustered around fulfillment and customer support handoffs.",trendPoints:[{label:"W1",value:58},{label:"W2",value:54},{label:"W3",value:60},{label:"W4",value:67},{label:"W5",value:73}],mixBars:[{label:"Field",direct:24,partners:34,field:18},{label:"Partner",direct:26,partners:38,field:20},{label:"Retail",direct:22,partners:28,field:14},{label:"Digital",direct:30,partners:32,field:16}],cohortColumns:["Mon","Tue","Wed","Thu"],cohortRows:[{label:"Launch ops",values:[2,2,1,1]},{label:"Finance",values:[1,1,1,0]},{label:"Support",values:[3,2,2,1]}],focusNotes:["Dock handoff delay","Partner surge","Support queue rising"],heroCaption:"Regional operators flagged the same dock handoff clusters visible in the EMEA heatmap.",reportCaption:"Even after the region switch, the supporting image stays loaded and the surrounding copy still wraps cleanly."},apac:{label:"APAC",status:"APAC · 2 watchpoints · enablement pacing the launch kits",summaryTitle:"Launch kits are waiting on partner enablement completion.",summaryCopy:"The APAC view emphasizes kit readiness and partner enablement. The charts keep the same structure while values and narrative details move, which makes the example useful for testing selector stability and chart readability across dynamic content.",summaryTag:"Watch closely",trendHeadline:"Confidence is stable while enablement closes the last gap.",mixHeadline:"Digital and field channels are converging on the same launch pace.",heatHeadline:"Backlog is mostly isolated to onboarding and training follow-ups.",trendPoints:[{label:"W1",value:64},{label:"W2",value:66},{label:"W3",value:68},{label:"W4",value:70},{label:"W5",value:72}],mixBars:[{label:"Field",direct:30,partners:20,field:24},{label:"Partner",direct:28,partners:24,field:26},{label:"Retail",direct:24,partners:18,field:20},{label:"Digital",direct:34,partners:16,field:22}],cohortColumns:["Mon","Tue","Wed","Thu"],cohortRows:[{label:"Launch ops",values:[1,1,1,0]},{label:"Finance",values:[0,1,0,0]},{label:"Support",values:[1,1,1,1]}],focusNotes:["Enablement lag","Kit readiness","Training queue stable"],heroCaption:"The APAC control room is calmer, but the same charts still need to read cleanly on mobile.",reportCaption:"The dashboard keeps real image nodes in view so cassius2 can validate loading and intrinsic scaling."}},d={direct:"#6ec4bb",partners:"#d57a4d",field:"#f1d0a6"},u={region:"na"},$=document.querySelector("#app");if(!$)throw new Error("Missing app root.");const k=$;C();function C(){const e=P[u.region];k.innerHTML=`
    <div
      id="signal-atlas-shell"
      class="shell"
      data-region="${u.region}"
      data-region-label="${e.label}"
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
            ${w("na","North America")}
            ${w("emea","EMEA")}
            ${w("apac","APAC")}
          </div>
          <button id="export-brief" class="export-button" type="button">Export brief</button>
        </div>
      </header>

      <p id="atlas-status" class="atlas-status">${e.status}</p>

      <main class="workspace">
        <section id="chart-grid" class="chart-grid" aria-label="Chart workspace">
          <article class="summary-card">
            <div class="summary-head">
              <span class="summary-tag">${e.summaryTag}</span>
              <span class="summary-region">${e.label}</span>
            </div>
            <h2 id="summary-title">${e.summaryTitle}</h2>
            <p id="analysis-copy">${e.summaryCopy}</p>
            <ul class="focus-strip" aria-label="Current focus notes">
              ${e.focusNotes.map(r=>`<li class="focus-pill">${r}</li>`).join("")}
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
              <h2>${e.trendHeadline}</h2>
            </div>
            ${B(e)}
          </article>

          <article
            id="mix-card"
            class="chart-card"
            data-cassius-chart
            aria-label="Channel mix chart module"
          >
            <div class="card-copy">
              <p class="card-kicker">Channel mix</p>
              <h2>${e.mixHeadline}</h2>
            </div>
            ${H(e)}
          </article>

          <article
            id="cohort-card"
            class="chart-card"
            data-cassius-chart
            aria-label="Backlog heat chart module"
          >
            <div class="card-copy">
              <p class="card-kicker">Queue heat</p>
              <h2>${e.heatHeadline}</h2>
            </div>
            ${R(e)}
          </article>
        </section>

        <aside class="support-rail" aria-label="Supporting media">
          <figure class="media-card">
            <div class="image-frame image-frame-large">
              <img
                id="hero-illustration"
                src="${W}"
                alt="Illustrated launch board with a projected signal path"
                loading="eager"
              />
            </div>
            <figcaption>${e.heroCaption}</figcaption>
          </figure>

          <figure class="media-card">
            <div class="image-frame image-frame-small">
              <img
                id="report-image"
                src="${A}"
                alt="Briefing document with a small trend chart and callouts"
                loading="eager"
              />
            </div>
            <figcaption>${e.reportCaption}</figcaption>
          </figure>
        </aside>
      </main>
    </div>
  `,M()}function M(){const e=k.querySelectorAll("[data-region-target]");for(const r of e)r.addEventListener("click",()=>{const s=r.dataset.regionTarget;!s||s===u.region||(u.region=s,C())})}function w(e,r){const s=u.region===e;return`
    <button
      id="region-${e}"
      class="segment-button${s?" is-active":""}"
      type="button"
      aria-pressed="${s}"
      data-region-target="${e}"
    >
      ${r}
    </button>
  `}function B(e){const h=e.trendPoints.map(i=>i.value),p=Math.min(...h)-4,g=Math.max(...h)+4,l=274/Math.max(e.trendPoints.length-1,1),f=e.trendPoints.map((i,c)=>{const v=42+c*l,b=170-(i.value-p)/(g-p||1)*138;return{x:v,y:b,label:i.label,value:i.value}}),m=f.map((i,c)=>`${c===0?"M":"L"} ${i.x.toFixed(2)} ${i.y.toFixed(2)}`).join(" ");return`
    <div id="trend-chart" class="chart-surface trend-chart" data-cassius-chart aria-label="Retention slope chart">
      <svg viewBox="0 0 360 220" aria-hidden="true">
        <defs>
          <linearGradient id="trendFill" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#7bc0b8" stop-opacity="0.36" />
            <stop offset="100%" stop-color="#7bc0b8" stop-opacity="0.02" />
          </linearGradient>
        </defs>
        <rect x="22" y="18" width="316" height="166" rx="22" fill="#183743" opacity="0.06"></rect>
        <g stroke="#47606b" stroke-width="1" opacity="0.34">
          <line x1="42" y1="170" x2="316" y2="170"></line>
          <line x1="42" y1="54" x2="316" y2="54"></line>
          <line x1="42" y1="100" x2="316" y2="100"></line>
        </g>
        <path d="${`${m} L 316 170 L 42 170 Z`}" fill="url(#trendFill)"></path>
        <path d="${m}" fill="none" stroke="#d57a4d" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"></path>
        ${f.map(i=>`<circle cx="${i.x.toFixed(2)}" cy="${i.y.toFixed(2)}" r="7" fill="#fff6ec" stroke="#d57a4d" stroke-width="4"></circle>`).join("")}
      </svg>
      <div class="chart-legend">
        <span class="legend-chip">
          <span class="legend-swatch" style="background:#d57a4d"></span>
          <span>Confidence</span>
        </span>
      </div>
    </div>
  `}function H(e){return`
    <div id="mix-chart" class="chart-surface mix-chart" data-cassius-chart aria-label="Channel mix chart">
      <svg viewBox="0 0 360 220" aria-hidden="true">
        <rect x="22" y="18" width="316" height="170" rx="24" fill="#183743" opacity="0.05"></rect>
        <g stroke="#5f6c70" stroke-width="1" opacity="0.28">
          <line x1="42" y1="170" x2="322" y2="170"></line>
          <line x1="42" y1="54" x2="322" y2="54"></line>
          <line x1="42" y1="106" x2="322" y2="106"></line>
        </g>
        ${e.mixBars.map((l,f)=>{const m=l.direct+l.partners+l.field,y=58+f*70,i=[{key:"field",value:l.field,color:d.field},{key:"partners",value:l.partners,color:d.partners},{key:"direct",value:l.direct,color:d.direct}];let c=170;const v=i.map(b=>{const x=b.value/100*134;return c-=x,`<rect x="${y}" y="${c.toFixed(2)}" width="42" height="${x.toFixed(2)}" rx="14" fill="${b.color}"></rect>`});return{x:y,total:m,label:l.label,rects:v.join("")}}).map(l=>l.rects).join("")}
      </svg>
      <div class="chart-legend chart-legend-wide">
        <span class="legend-chip"><span class="legend-swatch" style="background:${d.direct}"></span><span>Direct</span></span>
        <span class="legend-chip"><span class="legend-swatch" style="background:${d.partners}"></span><span>Partners</span></span>
        <span class="legend-chip"><span class="legend-swatch" style="background:${d.field}"></span><span>Field</span></span>
      </div>
    </div>
  `}function R(e){const r=[94,148,202,256],s=[74,118,162],o=["#f3f2ee","#ecf5f3","#c8ebe5","rgba(213, 122, 77, 0.26)"];return`
    <div id="cohort-chart" class="chart-surface cohort-chart" data-cassius-chart aria-label="Backlog heat map">
      <svg viewBox="0 0 320 220" aria-hidden="true">
        <rect x="18" y="18" width="284" height="184" rx="22" fill="#183743" opacity="0.05"></rect>
        ${e.cohortRows.map((t,a)=>t.values.map((n,h)=>{const p=r[h],g=s[a];return`<rect x="${p}" y="${g}" width="34" height="30" rx="10" fill="${o[n]}"></rect>`}).join("")).join("")}
      </svg>
      <div class="chart-legend chart-legend-wide">
        <span class="legend-chip"><span class="legend-swatch" style="background:#ecf5f3"></span><span>Low</span></span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#c8ebe5"></span><span>Medium</span></span>
        <span class="legend-chip"><span class="legend-swatch" style="background:#d57a4d"></span><span>High</span></span>
      </div>
    </div>
  `}function T(e){return`data:image/svg+xml;charset=utf-8,${encodeURIComponent(e)}`}
