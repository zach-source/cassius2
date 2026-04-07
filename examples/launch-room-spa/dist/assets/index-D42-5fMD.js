(function(){const t=document.createElement("link").relList;if(t&&t.supports&&t.supports("modulepreload"))return;for(const r of document.querySelectorAll('link[rel="modulepreload"]'))l(r);new MutationObserver(r=>{for(const a of r)if(a.type==="childList")for(const o of a.addedNodes)o.tagName==="LINK"&&o.rel==="modulepreload"&&l(o)}).observe(document,{childList:!0,subtree:!0});function s(r){const a={};return r.integrity&&(a.integrity=r.integrity),r.referrerPolicy&&(a.referrerPolicy=r.referrerPolicy),r.crossOrigin==="use-credentials"?a.credentials="include":r.crossOrigin==="anonymous"?a.credentials="omit":a.credentials="same-origin",a}function l(r){if(r.ep)return;r.ep=!0;const a=s(r);fetch(r.href,a)}})();const d=[{id:"prep",label:"Prep",cue:"Shape the narrative and dependencies."},{id:"review",label:"Review",cue:"Pressure test the plan with partners."},{id:"dry-run",label:"Dry Run",cue:"Walk the workflow before launch."},{id:"approvals",label:"Approvals",cue:"Lock owners, dates, and rollback path."},{id:"go-live",label:"Go Live",cue:"Run the launch window with clear calls."},{id:"follow-through",label:"Follow Through",cue:"Measure signal and close gaps."}],f=[{id:"narrative",title:"Narrative orbit and launch framing",accent:"sun",objective:"Keep message, launch story, and customer framing aligned."},{id:"pipeline",title:"Pipeline integrity and approvals",accent:"sea",objective:"Hold the delivery chain together from data handoff through approvals."},{id:"support",title:"Support readiness and escalation flow",accent:"moss",objective:"Make the launch legible for support, sales, and success teams."}],p=[{id:"narrative-prep-framing",title:"Problem framing packet",trackId:"narrative",phaseId:"prep",owner:"Ari",risk:"Watch",critical:!1,window:"Apr 8",summary:"Align the release story around user tension, not feature inventory.",checklist:["Rewrite launch headline set","Lock primary customer proof point"]},{id:"narrative-review-tour",title:"Executive walkthrough",trackId:"narrative",phaseId:"review",owner:"Mina",risk:"Clear",critical:!1,window:"Apr 10",summary:"Pressure test the release story with leadership before dry run edits.",checklist:["Capture objections","Confirm top-three claims"]},{id:"narrative-go-live-brief",title:"Live room cue cards",trackId:"narrative",phaseId:"go-live",owner:"Jules",risk:"Watch",critical:!1,window:"Apr 16",summary:"Prepare concise talking points for the launch room and partner standups.",checklist:["Condense message ladder","Prepare fallback phrasing"]},{id:"pipeline-prep-map",title:"Dependency map",trackId:"pipeline",phaseId:"prep",owner:"Jules",risk:"Clear",critical:!1,window:"Apr 7",summary:"Map dependencies across analytics, billing, docs, and release coordination.",checklist:["Mark blocking systems","Assign sign-off owners"]},{id:"pipeline-dry-run-cutover",title:"Cutover rehearsal",trackId:"pipeline",phaseId:"dry-run",owner:"Ari",risk:"Watch",critical:!1,window:"Apr 12",summary:"Exercise the deployment cutover with the real notification cadence.",checklist:["Timebox each step","Confirm rollback handoff"]},{id:"pipeline-approvals-contracts",title:"Compliance sign-off lock",trackId:"pipeline",phaseId:"approvals",owner:"Noah",risk:"Critical",critical:!0,window:"Apr 14",summary:"Secure the final compliance approval before the billing change can ship.",checklist:["Resolve contract rider note","Attach signed approval packet"]},{id:"pipeline-follow-through-audit",title:"Post-launch audit trail",trackId:"pipeline",phaseId:"follow-through",owner:"Mina",risk:"Clear",critical:!1,window:"Apr 19",summary:"Capture the launch trail so the team can replay decisions and approvals later.",checklist:["Export room log","Archive approval notes"]},{id:"support-prep-guides",title:"Support macro pack",trackId:"support",phaseId:"prep",owner:"Mina",risk:"Watch",critical:!1,window:"Apr 9",summary:"Draft support macros and escalation guide before the release window opens.",checklist:["Write top five macros","Link escalation owner map"]},{id:"support-review-training",title:"Success team review",trackId:"support",phaseId:"review",owner:"Jules",risk:"Clear",critical:!1,window:"Apr 11",summary:"Review the talk track with success leads so customer handoffs stay crisp.",checklist:["Collect top objections","Revise response matrix"]},{id:"support-go-live-rehearsal",title:"Support lead rehearsal",trackId:"support",phaseId:"go-live",owner:"Noah",risk:"Critical",critical:!0,window:"Apr 16",summary:"Run the live-room support lead rehearsal with escalation timing and inbox load.",checklist:["Confirm live inbox monitor","Practice two escalation paths"]}],w=["Ari","Mina","Jules","Noah"],i={query:"",owner:"all",criticalOnly:!1,selectedMilestoneId:"narrative-prep-framing"},m=(()=>{const e=document.querySelector("#app");if(!e)throw new Error("Launch Room mount node '#app' was not found.");return e})();function h(){const e=i.query.trim().toLowerCase();return p.filter(t=>i.owner!=="all"&&t.owner!==i.owner||i.criticalOnly&&!t.critical?!1:e?[t.title,t.summary,t.owner,t.phaseId,t.trackId,t.risk].join(" ").toLowerCase().includes(e):!0)}function v(e){const t=e.find(s=>s.id===i.selectedMilestoneId)??e[0]??p[0];return i.selectedMilestoneId=t.id,t}function g(e){return e.find(t=>t.id===i.selectedMilestoneId)??e[0]??p[0]}function c(e={}){const t=h(),s=v(t),l=t.filter(a=>a.critical).length,r=new Set(t.map(a=>a.trackId)).size;if(m.innerHTML=`
    <div
      class="launch-room-shell"
      id="launch-room-shell"
      data-query="${u(i.query)}"
      data-owner-filter="${i.owner}"
      data-critical-only="${String(i.criticalOnly)}"
      data-selected-item="${s.id}"
      data-selected-phase="${s.phaseId}"
      data-selected-owner="${s.owner}"
    >
      <header class="hero-panel" data-cassius-slot="hero">
        <p class="eyebrow">Launch Room</p>
        <div class="hero-grid">
          <section class="hero-copy">
            <h1>Run the launch window like a live control room, not a loose checklist.</h1>
            <p class="lede">
              Track message, approvals, and support readiness in one live surface. The board keeps
              the critical checkpoint selected so cassius2 can verify the real flow.
            </p>
          </section>
          <aside class="hero-side">
            <p class="room-status hero-status">
              ${t.length} checkpoints · ${r} tracks · ${s.title}.
            </p>
            <section class="hero-highlight" aria-label="Selected checkpoint summary">
              <p class="hero-highlight-label">Selected checkpoint</p>
              <strong>${s.title}</strong>
              <p class="hero-highlight-meta">${n(s.phaseId)} phase · ${s.owner} · ${s.window}</p>
            </section>
            <section class="signal-ribbon" aria-label="Launch metrics">
              <article class="signal-chip">
                <span class="signal-label">Visible</span>
                <strong class="signal-value">${t.length}</strong>
              </article>
              <article class="signal-chip">
                <span class="signal-label">Critical</span>
                <strong class="signal-value">${l}</strong>
              </article>
              <article class="signal-chip">
                <span class="signal-label">Selected owner</span>
                <strong class="signal-value">${s.owner}</strong>
              </article>
              <article class="signal-chip">
                <span class="signal-label">Phase</span>
                <strong class="signal-value">${n(s.phaseId)}</strong>
              </article>
              <article class="signal-chip">
                <span class="signal-label">Window</span>
                <strong class="signal-value">${s.window}</strong>
              </article>
            </section>
          </aside>
        </div>
      </header>
      <section class="workspace">
        <section class="board-panel" data-cassius-surface="working">
          <div class="board-toolbar">
            <div class="toolbar-copy" data-cassius-slot="toolbar-copy">
              <p class="eyebrow">Control bar</p>
              <h2>Launch checkpoints</h2>
              <p class="room-status" id="room-status" data-cassius-slot="status">
                ${t.length} checkpoints · ${r} tracks · ${s.title}.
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
                value="${u(i.query)}"
              />
            </label>
            <label class="field">
              <span class="field-label">Owner</span>
              <select id="owner-filter">
                ${k()}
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
              ${f.map(a=>y(a,t,s.id)).join("")}
            </div>
          </div>
        </section>
        <aside class="detail-rail" id="detail-panel" data-cassius-surface="detail">
          <p class="eyebrow">Selected checkpoint</p>
          <h2 id="detail-title">${s.title}</h2>
          <p class="detail-summary">${s.summary}</p>
          <div class="detail-meta">
            <span class="status-pill">Owner ${s.owner}</span>
            <span class="status-pill">Phase ${n(s.phaseId)}</span>
            <span class="status-pill ${s.critical?"is-critical":""}">${s.risk}</span>
            <span class="status-pill">Window ${s.window}</span>
          </div>
          <div class="detail-callout">
            <p class="detail-callout-label">Why it matters</p>
            <p>
              ${s.critical?"This checkpoint blocks the launch room from closing the window cleanly.":"This checkpoint keeps a supporting thread synchronized with the launch room."}
            </p>
          </div>
          <ul class="checklist">
            ${s.checklist.map(a=>`<li>${a}</li>`).join("")}
          </ul>
        </aside>
      </section>
    </div>
  `,$(),e.focusSelector){const a=document.querySelector(e.focusSelector);a?.focus(),a instanceof HTMLInputElement&&typeof e.selectionStart=="number"&&typeof e.selectionEnd=="number"&&a.setSelectionRange(e.selectionStart,e.selectionEnd)}e.revealSelected&&document.querySelector(`#milestone-${i.selectedMilestoneId}`)?.scrollIntoView({block:"nearest",inline:"center",behavior:"auto"})}function y(e,t,s){return`
    <section class="track-row" id="track-${e.id}">
      <div class="track-meta">
        <div class="track-heading">
          <p class="eyebrow">Track</p>
          <h3 id="track-${e.id}-title">${e.title}</h3>
        </div>
        <p class="track-objective">${e.objective}</p>
      </div>
      <div class="track-strip">
        ${d.map(l=>{const r=t.filter(a=>a.trackId===e.id&&a.phaseId===l.id);return`
              <div class="phase-column">
                <div class="mobile-phase-label">${l.label}</div>
                ${r.length>0?r.map(a=>b(a,s,e.accent)).join(""):'<div class="empty-slot">No checkpoint</div>'}
              </div>
            `}).join("")}
      </div>
    </section>
  `}function b(e,t,s){return`
    <button
      class="milestone-card ${t===e.id?"is-selected":""}"
      id="milestone-${e.id}"
      data-cassius-component="milestone-card"
      data-milestone-id="${e.id}"
      data-owner="${e.owner}"
      data-phase="${e.phaseId}"
      data-track="${e.trackId}"
      data-critical="${String(e.critical)}"
      data-accent="${s}"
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
  `}function k(){return[`<option value="all"${i.owner==="all"?" selected":""}>All owners</option>`].concat(w.map(e=>`<option value="${e}"${i.owner===e?" selected":""}>${e}</option>`)).join("")}function $(){const e=document.querySelector("#search-milestones"),t=document.querySelector("#owner-filter"),s=document.querySelector("#toggle-critical");e&&e.addEventListener("input",()=>{i.query=e.value,c({focusSelector:"#search-milestones",selectionStart:e.selectionStart,selectionEnd:e.selectionEnd})}),t&&t.addEventListener("change",()=>{const a=t.value;i.owner=a==="all"?"all":a,c({focusSelector:"#owner-filter"})}),s&&s.addEventListener("click",()=>{i.criticalOnly=!i.criticalOnly,c({focusSelector:"#toggle-critical"})}),document.querySelectorAll(".milestone-card").forEach(a=>{a.addEventListener("click",()=>{i.selectedMilestoneId=a.dataset.milestoneId??i.selectedMilestoneId,c({focusSelector:`#${a.id}`,revealSelected:!0})})}),document.querySelector("#sync-briefs")?.addEventListener("click",()=>{i.query="",i.owner="all",i.criticalOnly=!1,c({focusSelector:"#sync-briefs"})}),document.querySelector("#new-launch-note")?.addEventListener("click",()=>{document.querySelector("#detail-panel")?.scrollIntoView({block:"start",inline:"nearest",behavior:"auto"})})}function I(){const e=h(),t=g(e);return{filters:{query:i.query,owner:i.owner,criticalOnly:i.criticalOnly},selected:{id:t.id,owner:t.owner,phaseId:t.phaseId,trackId:t.trackId,critical:t.critical},counts:{visible:e.length,critical:e.filter(s=>s.critical).length,tracks:new Set(e.map(s=>s.trackId)).size}}}function n(e){return d.find(t=>t.id===e)?.label??e}function u(e){return e.replaceAll("&","&amp;").replaceAll('"',"&quot;").replaceAll("<","&lt;").replaceAll(">","&gt;")}window.__cassius={version:1,getState:()=>I(),getHints:()=>({workingSurface:'[data-cassius-surface="working"]',hero:'[data-cassius-slot="hero"]',primaryAction:"#new-launch-note"})};c();
