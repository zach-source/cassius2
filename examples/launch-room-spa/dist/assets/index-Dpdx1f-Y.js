(function(){const s=document.createElement("link").relList;if(s&&s.supports&&s.supports("modulepreload"))return;for(const r of document.querySelectorAll('link[rel="modulepreload"]'))l(r);new MutationObserver(r=>{for(const a of r)if(a.type==="childList")for(const o of a.addedNodes)o.tagName==="LINK"&&o.rel==="modulepreload"&&l(o)}).observe(document,{childList:!0,subtree:!0});function t(r){const a={};return r.integrity&&(a.integrity=r.integrity),r.referrerPolicy&&(a.referrerPolicy=r.referrerPolicy),r.crossOrigin==="use-credentials"?a.credentials="include":r.crossOrigin==="anonymous"?a.credentials="omit":a.credentials="same-origin",a}function l(r){if(r.ep)return;r.ep=!0;const a=t(r);fetch(r.href,a)}})();const d=[{id:"prep",label:"Prep",cue:"Shape the narrative and dependencies."},{id:"review",label:"Review",cue:"Pressure test the plan with partners."},{id:"dry-run",label:"Dry Run",cue:"Walk the workflow before launch."},{id:"approvals",label:"Approvals",cue:"Lock owners, dates, and rollback path."},{id:"go-live",label:"Go Live",cue:"Run the launch window with clear calls."},{id:"follow-through",label:"Follow Through",cue:"Measure signal and close gaps."}],h=[{id:"narrative",title:"Narrative Orbit and launch framing",accent:"sun",objective:"Keep message, launch story, and customer framing aligned."},{id:"pipeline",title:"Pipeline integrity and approvals chain",accent:"sea",objective:"Hold the delivery chain together from data handoff through approvals."},{id:"support",title:"Support readiness and escalation flow",accent:"moss",objective:"Make the launch legible for support, sales, and success teams."}],u=[{id:"narrative-prep-framing",title:"Problem framing packet",trackId:"narrative",phaseId:"prep",owner:"Ari",risk:"Watch",critical:!1,window:"Apr 8",summary:"Align the release story around user tension, not feature inventory.",checklist:["Rewrite launch headline set","Lock primary customer proof point"]},{id:"narrative-review-tour",title:"Executive walkthrough",trackId:"narrative",phaseId:"review",owner:"Mina",risk:"Clear",critical:!1,window:"Apr 10",summary:"Pressure test the release story with leadership before dry run edits.",checklist:["Capture objections","Confirm top-three claims"]},{id:"narrative-go-live-brief",title:"Live room cue cards",trackId:"narrative",phaseId:"go-live",owner:"Jules",risk:"Watch",critical:!1,window:"Apr 16",summary:"Prepare concise talking points for the launch room and partner standups.",checklist:["Condense message ladder","Prepare fallback phrasing"]},{id:"pipeline-prep-map",title:"Dependency map",trackId:"pipeline",phaseId:"prep",owner:"Jules",risk:"Clear",critical:!1,window:"Apr 7",summary:"Map dependencies across analytics, billing, docs, and release coordination.",checklist:["Mark blocking systems","Assign sign-off owners"]},{id:"pipeline-dry-run-cutover",title:"Cutover rehearsal",trackId:"pipeline",phaseId:"dry-run",owner:"Ari",risk:"Watch",critical:!1,window:"Apr 12",summary:"Exercise the deployment cutover with the real notification cadence.",checklist:["Timebox each step","Confirm rollback handoff"]},{id:"pipeline-approvals-contracts",title:"Compliance sign-off lock",trackId:"pipeline",phaseId:"approvals",owner:"Noah",risk:"Critical",critical:!0,window:"Apr 14",summary:"Secure the final compliance approval before the billing change can ship.",checklist:["Resolve contract rider note","Attach signed approval packet"]},{id:"pipeline-follow-through-audit",title:"Post-launch audit trail",trackId:"pipeline",phaseId:"follow-through",owner:"Mina",risk:"Clear",critical:!1,window:"Apr 19",summary:"Capture the launch trail so the team can replay decisions and approvals later.",checklist:["Export room log","Archive approval notes"]},{id:"support-prep-guides",title:"Support macro pack",trackId:"support",phaseId:"prep",owner:"Mina",risk:"Watch",critical:!1,window:"Apr 9",summary:"Draft support macros and escalation guide before the release window opens.",checklist:["Write top five macros","Link escalation owner map"]},{id:"support-review-training",title:"Success team review",trackId:"support",phaseId:"review",owner:"Jules",risk:"Clear",critical:!1,window:"Apr 11",summary:"Review the talk track with success leads so customer handoffs stay crisp.",checklist:["Collect top objections","Revise response matrix"]},{id:"support-go-live-rehearsal",title:"Support lead rehearsal",trackId:"support",phaseId:"go-live",owner:"Noah",risk:"Critical",critical:!0,window:"Apr 16",summary:"Run the live-room support lead rehearsal with escalation timing and inbox load.",checklist:["Confirm live inbox monitor","Practice two escalation paths"]}],f=["Ari","Mina","Jules","Noah"],i={query:"",owner:"all",criticalOnly:!1,selectedMilestoneId:"narrative-prep-framing"},m=(()=>{const e=document.querySelector("#app");if(!e)throw new Error("Launch Room mount node '#app' was not found.");return e})();function w(){const e=i.query.trim().toLowerCase();return u.filter(s=>i.owner!=="all"&&s.owner!==i.owner||i.criticalOnly&&!s.critical?!1:e?[s.title,s.summary,s.owner,s.phaseId,s.trackId,s.risk].join(" ").toLowerCase().includes(e):!0)}function v(e){const s=e.find(t=>t.id===i.selectedMilestoneId)??e[0]??u[0];return i.selectedMilestoneId=s.id,s}function c(e={}){const s=w(),t=v(s),l=s.filter(a=>a.critical).length,r=new Set(s.map(a=>a.trackId)).size;if(m.innerHTML=`
    <div
      class="launch-room-shell"
      id="launch-room-shell"
      data-query="${p(i.query)}"
      data-owner-filter="${i.owner}"
      data-critical-only="${String(i.criticalOnly)}"
      data-selected-item="${t.id}"
      data-selected-phase="${t.phaseId}"
      data-selected-owner="${t.owner}"
    >
      <header class="hero-panel">
        <p class="eyebrow">Launch Room</p>
        <div class="hero-grid">
          <section class="hero-copy">
            <h1>Run the launch window like a live control room, not a loose checklist.</h1>
            <p class="lede">
              Track message, approvals, and support readiness in one surface. The board keeps the
              critical checkpoint selected and mirrors the state so cassius2 can verify the real flow.
            </p>
          </section>
          <aside class="hero-side">
            <p class="room-status hero-status">
              ${s.length} checkpoints · ${r} tracks · ${t.title}.
            </p>
            <section class="hero-highlight" aria-label="Selected checkpoint summary">
              <p class="hero-highlight-label">Selected checkpoint</p>
              <strong>${t.title}</strong>
              <p class="hero-highlight-meta">${n(t.phaseId)} phase · ${t.owner} · ${t.window}</p>
            </section>
            <section class="signal-ribbon" aria-label="Launch metrics">
              <article class="signal-chip">
                <span class="signal-label">Visible</span>
                <strong class="signal-value">${s.length}</strong>
              </article>
              <article class="signal-chip">
                <span class="signal-label">Critical</span>
                <strong class="signal-value">${l}</strong>
              </article>
              <article class="signal-chip">
                <span class="signal-label">Selected owner</span>
                <strong class="signal-value">${t.owner}</strong>
              </article>
              <article class="signal-chip">
                <span class="signal-label">Phase</span>
                <strong class="signal-value">${n(t.phaseId)}</strong>
              </article>
              <article class="signal-chip">
                <span class="signal-label">Window</span>
                <strong class="signal-value">${t.window}</strong>
              </article>
            </section>
          </aside>
        </div>
      </header>
      <section class="workspace">
        <section class="board-panel">
          <div class="board-toolbar">
            <div class="toolbar-copy">
              <p class="eyebrow">Control bar</p>
              <h2>Launch checkpoints</h2>
              <p class="room-status" id="room-status">
                ${s.length} checkpoints · ${r} tracks · ${t.title}.
              </p>
            </div>
            <div class="toolbar-actions" id="toolbar-actions">
              <button class="ghost-button" id="sync-briefs" type="button">Sync Briefs</button>
              <button class="primary-button" id="new-launch-note" type="button">Open Launch Note</button>
            </div>
          </div>
          <div class="filter-strip">
            <label class="field">
              <span class="field-label">Search checkpoints</span>
              <input
                id="search-milestones"
                type="search"
                placeholder="Search by milestone, owner, or risk"
                value="${p(i.query)}"
              />
            </label>
            <label class="field">
              <span class="field-label">Owner</span>
              <select id="owner-filter">
                ${b()}
              </select>
            </label>
            <button
              class="ghost-button ${i.criticalOnly?"is-active":""}"
              id="toggle-critical"
              type="button"
              aria-pressed="${String(i.criticalOnly)}"
            >
              ${i.criticalOnly?"Critical only on":"Show critical only"}
            </button>
          </div>
          <div class="phase-legend" aria-hidden="true">
            <div class="phase-spacer"></div>
            <div class="phase-labels">
              ${d.map(a=>`<div class="phase-chip"><span>${a.label}</span><small>${a.cue}</small></div>`).join("")}
            </div>
          </div>
          <div class="timeline-scroll" id="timeline-scroll">
            <div class="timeline-grid">
              ${h.map(a=>g(a,s,t.id)).join("")}
            </div>
          </div>
        </section>
        <aside class="detail-rail" id="detail-panel">
          <p class="eyebrow">Selected checkpoint</p>
          <h2 id="detail-title">${t.title}</h2>
          <p class="detail-summary">${t.summary}</p>
          <div class="detail-meta">
            <span class="status-pill">Owner ${t.owner}</span>
            <span class="status-pill">Phase ${n(t.phaseId)}</span>
            <span class="status-pill ${t.critical?"is-critical":""}">${t.risk}</span>
            <span class="status-pill">Window ${t.window}</span>
          </div>
          <div class="detail-callout">
            <p class="detail-callout-label">Why it matters</p>
            <p>
              ${t.critical?"This checkpoint blocks the launch room from closing the window cleanly.":"This checkpoint keeps a supporting thread synchronized with the launch room."}
            </p>
          </div>
          <ul class="checklist">
            ${t.checklist.map(a=>`<li>${a}</li>`).join("")}
          </ul>
        </aside>
      </section>
    </div>
  `,k(),e.focusSelector){const a=document.querySelector(e.focusSelector);a?.focus(),a instanceof HTMLInputElement&&typeof e.selectionStart=="number"&&typeof e.selectionEnd=="number"&&a.setSelectionRange(e.selectionStart,e.selectionEnd)}e.revealSelected&&document.querySelector(`#milestone-${i.selectedMilestoneId}`)?.scrollIntoView({block:"nearest",inline:"center",behavior:"auto"})}function g(e,s,t){return`
    <section class="track-row" id="track-${e.id}">
      <div class="track-meta">
        <p class="eyebrow">Track</p>
        <h3 id="track-${e.id}-title">${e.title}</h3>
        <p class="track-objective">${e.objective}</p>
      </div>
      <div class="track-strip">
        ${d.map(l=>{const r=s.filter(a=>a.trackId===e.id&&a.phaseId===l.id);return`
              <div class="phase-column">
                <div class="mobile-phase-label">${l.label}</div>
                ${r.length>0?r.map(a=>y(a,t,e.accent)).join(""):'<div class="empty-slot">No checkpoint</div>'}
              </div>
            `}).join("")}
      </div>
    </section>
  `}function y(e,s,t){return`
    <button
      class="milestone-card ${s===e.id?"is-selected":""}"
      id="milestone-${e.id}"
      data-milestone-id="${e.id}"
      data-owner="${e.owner}"
      data-phase="${e.phaseId}"
      data-track="${e.trackId}"
      data-critical="${String(e.critical)}"
      data-accent="${t}"
      type="button"
    >
      <span class="card-topline">
        <span class="phase-pill">${n(e.phaseId)}</span>
        <span class="owner-pill">${e.owner}</span>
      </span>
      <strong class="card-title">${e.title}</strong>
      <span class="card-summary">${e.summary}</span>
      <span class="card-meta">
        <span>${e.window}</span>
        <span class="risk-pill ${e.critical?"is-critical":""}">${e.risk}</span>
      </span>
    </button>
  `}function b(){return[`<option value="all"${i.owner==="all"?" selected":""}>All owners</option>`].concat(f.map(e=>`<option value="${e}"${i.owner===e?" selected":""}>${e}</option>`)).join("")}function k(){const e=document.querySelector("#search-milestones"),s=document.querySelector("#owner-filter"),t=document.querySelector("#toggle-critical");e&&e.addEventListener("input",()=>{i.query=e.value,c({focusSelector:"#search-milestones",selectionStart:e.selectionStart,selectionEnd:e.selectionEnd})}),s&&s.addEventListener("change",()=>{const a=s.value;i.owner=a==="all"?"all":a,c({focusSelector:"#owner-filter"})}),t&&t.addEventListener("click",()=>{i.criticalOnly=!i.criticalOnly,c({focusSelector:"#toggle-critical"})}),document.querySelectorAll(".milestone-card").forEach(a=>{a.addEventListener("click",()=>{i.selectedMilestoneId=a.dataset.milestoneId??i.selectedMilestoneId,c({focusSelector:`#${a.id}`,revealSelected:!0})})}),document.querySelector("#sync-briefs")?.addEventListener("click",()=>{i.query="",i.owner="all",i.criticalOnly=!1,c({focusSelector:"#sync-briefs"})}),document.querySelector("#new-launch-note")?.addEventListener("click",()=>{document.querySelector("#detail-panel")?.scrollIntoView({block:"start",inline:"nearest",behavior:"auto"})})}function n(e){return d.find(s=>s.id===e)?.label??e}function p(e){return e.replaceAll("&","&amp;").replaceAll('"',"&quot;").replaceAll("<","&lt;").replaceAll(">","&gt;")}c();
