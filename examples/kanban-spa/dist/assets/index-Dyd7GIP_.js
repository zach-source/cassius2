(function(){const t=document.createElement("link").relList;if(t&&t.supports&&t.supports("modulepreload"))return;for(const r of document.querySelectorAll('link[rel="modulepreload"]'))o(r);new MutationObserver(r=>{for(const n of r)if(n.type==="childList")for(const c of n.addedNodes)c.tagName==="LINK"&&c.rel==="modulepreload"&&o(c)}).observe(document,{childList:!0,subtree:!0});function a(r){const n={};return r.integrity&&(n.integrity=r.integrity),r.referrerPolicy&&(n.referrerPolicy=r.referrerPolicy),r.crossOrigin==="use-credentials"?n.credentials="include":r.crossOrigin==="anonymous"?n.credentials="omit":n.credentials="same-origin",n}function o(r){if(r.ep)return;r.ep=!0;const n=a(r);fetch(r.href,n)}})();const p=[{id:"intake",label:"Intake",tone:"salt"},{id:"shape",label:"Shaping",tone:"sea"},{id:"build",label:"Building",tone:"ember"},{id:"validate",label:"Validating",tone:"mint"},{id:"ship",label:"Shipped",tone:"ink"}],b=[{id:"design",title:"Design Systems",accent:"copper",objective:"Push the system toward clearer hierarchy and faster assembly."},{id:"growth",title:"Growth Loop",accent:"verdant",objective:"Ship tighter experiments without losing message clarity."},{id:"reliability",title:"Reliability",accent:"indigo",objective:"Cut operational drag and make launch quality legible."}],f=[{id:"ds-intake-1",title:"Narrative board density study",owner:"Ari",priority:"P1",laneId:"design",columnId:"intake",due:"May 12",confidence:"Tracking",score:63,summary:"Compare expanded and compact card rhythms for heavy program reviews.",notes:["Audit five team rituals","Map minimum readable card anatomy"]},{id:"ds-shape-1",title:"Tokenized spotlight palette",owner:"Mina",priority:"P0",laneId:"design",columnId:"shape",due:"May 09",confidence:"Locked",score:78,summary:"Define a warmer signal palette so risk and opportunity feel distinct.",notes:["Tie cards to semantic tokens","Document safe contrast pairs"]},{id:"ds-build-1",title:"Context rail for selected work item",owner:"Jules",priority:"P1",laneId:"design",columnId:"build",due:"May 10",confidence:"Tracking",score:71,summary:"Build a persistent detail rail with owners, risks, and launch notes.",notes:["Keep rail visible on desktop","Collapse into sheet on mobile"]},{id:"ds-validate-1",title:"Hierarchy smoke review",owner:"Noah",priority:"P2",laneId:"design",columnId:"validate",due:"May 14",confidence:"Watch",score:54,summary:"Review board scanability with PMs who read the page cold.",notes:["Observe first-click path","Measure lane comprehension time"]},{id:"growth-intake-1",title:"Lifecycle email scoreboard",owner:"Mina",priority:"P1",laneId:"growth",columnId:"intake",due:"May 16",confidence:"Tracking",score:51,summary:"Bring open rates, conversion, and confidence notes into one planning surface.",notes:["Reduce deck prep time","Expose weak experiments sooner"]},{id:"growth-shape-1",title:"Pricing test narrative",owner:"Ari",priority:"P0",laneId:"growth",columnId:"shape",due:"May 08",confidence:"Locked",score:84,summary:"Reframe experiment docs around customer tension rather than channel output.",notes:["Draft hero message arcs","Create fallback copy stack"]},{id:"growth-build-1",title:"Referral moment handoff",owner:"Noah",priority:"P0",laneId:"growth",columnId:"build",due:"May 11",confidence:"Tracking",score:81,blocked:!0,summary:"Wire referral prompts into the post-success state without breaking flow.",notes:["Need analytics event map","Blocked on CRM webhook contract"]},{id:"growth-ship-1",title:"Activation digest v2",owner:"Jules",priority:"P1",laneId:"growth",columnId:"ship",due:"Live",confidence:"Locked",score:91,summary:"Daily digest now surfaces top friction moments and rescue recommendations.",notes:["Adoption up 14%","Support loop time down by 22%"]},{id:"rel-shape-1",title:"Incident command board",owner:"Noah",priority:"P0",laneId:"reliability",columnId:"shape",due:"May 07",confidence:"Locked",score:87,summary:"Turn incident response into a visible command board instead of chat archaeology.",notes:["Identify escalation points","Show owner and next checkpoint"]},{id:"rel-build-1",title:"Release readiness dossier",owner:"Jules",priority:"P1",laneId:"reliability",columnId:"build",due:"May 13",confidence:"Tracking",score:73,summary:"Bundle risks, mitigations, and launch blockers into a single release dossier.",notes:["Pull test run health","Keep rollback steps one click away"]},{id:"rel-validate-1",title:"Keyboard-only rehearsal",owner:"Ari",priority:"P1",laneId:"reliability",columnId:"validate",due:"May 12",confidence:"Tracking",score:66,summary:"Practice the full launch workflow with keyboard-only navigation and alert noise.",notes:["Verify tab flow","Confirm action buttons stay visible"]},{id:"rel-ship-1",title:"Launch rollback drill",owner:"Mina",priority:"P2",laneId:"reliability",columnId:"ship",due:"Complete",confidence:"Locked",score:88,summary:"Documented rollback drill with explicit timing windows and decision owners.",notes:["Recovery time under 6m","Decision tree linked in board"]}],v=["Ari","Mina","Jules","Noah"],l={query:"",owner:"all",blockersOnly:!1,compact:!1,selectedTaskId:"ds-intake-1"},w=(()=>{const e=document.querySelector("#app");if(!e)throw new Error("Kanban SPA mount node '#app' was not found.");return e})();function g(){return f.filter(e=>{if(l.owner!=="all"&&e.owner!==l.owner||l.blockersOnly&&!e.blocked)return!1;if(l.query.trim().length>0){const t=l.query.trim().toLowerCase();if(!`${e.title} ${e.summary} ${e.owner} ${e.priority}`.toLowerCase().includes(t))return!1}return!0})}function k(e){const t=f.find(a=>a.id===e);if(!t)throw new Error(`Unknown task ${e}`);return t}function $(e){e.some(t=>t.id===l.selectedTaskId)||(l.selectedTaskId=e[0]?.id??f[0].id)}function y(e,t){return t.filter(a=>a.columnId===e).length}function I(e,t,a){return a.filter(o=>o.laneId===e&&o.columnId===t)}function S(e){return{visible:e.length,blockers:e.filter(t=>t.blocked).length,highImpact:e.filter(t=>t.score>=80).length,shipping:y("ship",e)}}function L(e){return e.split("").slice(0,2).join("").toUpperCase()}function d(e={}){const t=g();$(t);const a=k(l.selectedTaskId),o=S(t),r=y("build",t),n=l.query.trim(),c=`${o.visible} cards visible, ${r} in build, ${o.blockers} blocked. Scope: ${l.owner==="all"?"all owners":l.owner}, ${l.blockersOnly?"blockers only":"all work"}, ${n?`search "${n}"`:"no search filter"}. Selected: ${a.title}.`;w.innerHTML=`
    <div class="app-shell" id="app-shell" data-density="${l.compact?"compact":"comfortable"}">
      <header class="masthead">
        <div class="masthead-copy">
          <p class="eyebrow">Signal Board</p>
          <h1 class="headline">Program board for a multi-lane product team.</h1>
          <p class="lede">
            A TypeScript SPA example verified with cassius2 so layout, visibility, and keyboard order stay intact while the board gets denser.
          </p>
        </div>
        <div class="summary-grid" aria-label="Board summary">
          <article class="summary-card">
            <span class="summary-label">Visible work</span>
            <strong class="summary-value">${o.visible}</strong>
            <span class="summary-meta">Across ${b.length} swimlanes</span>
          </article>
          <article class="summary-card">
            <span class="summary-label">Blocked</span>
            <strong class="summary-value">${o.blockers}</strong>
            <span class="summary-meta">Immediate unblock candidates</span>
          </article>
          <article class="summary-card">
            <span class="summary-label">High impact</span>
            <strong class="summary-value">${o.highImpact}</strong>
            <span class="summary-meta">Score 80 and above</span>
          </article>
          <article class="summary-card">
            <span class="summary-label">Shipping</span>
            <strong class="summary-value">${o.shipping}</strong>
            <span class="summary-meta">Already moving live</span>
          </article>
        </div>
      </header>

      <main class="workspace">
        <section
          class="board-frame"
          id="board-shell"
          aria-labelledby="board-title"
          data-visible-count="${o.visible}"
          data-build-count="${r}"
          data-blocked-count="${o.blockers}"
          data-owner-filter="${l.owner}"
          data-query="${m(n)}"
          data-blockers-only="${l.blockersOnly?"true":"false"}"
          data-selected-task="${a.id}"
          data-selected-owner="${a.owner}"
          data-selected-lane="${a.laneId}"
          data-selected-column="${a.columnId}"
          data-selected-blocked="${a.blocked?"true":"false"}"
        >
          <div class="board-toolbar">
            <div>
              <p class="eyebrow" id="board-title">Board Controls</p>
              <h2 class="section-title">Multi-row, multi-column kanban board</h2>
            </div>
            <div class="toolbar-actions" id="toolbar-actions">
              <button class="ghost-button" id="toggle-density" type="button">
                ${l.compact?"Comfortable density":"Compact density"}
              </button>
              <button class="ghost-button ${l.blockersOnly?"is-active":""}" id="toggle-blockers" type="button">
                ${l.blockersOnly?"Showing blockers":"Focus blockers"}
              </button>
              <button class="primary-button" id="new-work-item" type="button">
                New work item
              </button>
            </div>
          </div>

          <div class="filter-strip" id="controls-strip">
            <label class="field">
              <span class="field-label">Search work</span>
              <input id="search-work" type="search" placeholder="Search title, owner, or priority" value="${m(l.query)}" />
            </label>
            <label class="field">
              <span class="field-label">Owner</span>
              <select id="owner-filter">
                <option value="all"${l.owner==="all"?" selected":""}>All owners</option>
                ${v.map(s=>`<option value="${s}"${l.owner===s?" selected":""}>${s}</option>`).join("")}
              </select>
            </label>
            <div
              class="status-pill"
              id="board-status"
              aria-live="polite"
              data-visible-count="${o.visible}"
              data-build-count="${r}"
              data-blocked-count="${o.blockers}"
              data-owner-filter="${l.owner}"
              data-query="${m(n)}"
              data-blockers-only="${l.blockersOnly?"true":"false"}"
              data-selected-task="${a.id}"
              data-selected-owner="${a.owner}"
              data-selected-lane="${a.laneId}"
              data-selected-column="${a.columnId}"
              data-selected-blocked="${a.blocked?"true":"false"}"
            >
              ${m(c)}
            </div>
          </div>

          <div class="column-bar" aria-label="Workflow columns">
            ${p.map(s=>`
                  <div class="column-chip" data-tone="${s.tone}">
                    <span class="column-name">${s.label}</span>
                    <strong>${y(s.id,t)}</strong>
                  </div>
                `).join("")}
          </div>

          <div class="lanes">
            ${b.map(s=>`
                  <section class="lane" id="lane-${s.id}" data-accent="${s.accent}">
                    <header class="lane-header">
                      <div>
                        <h3 class="lane-title"${s.id==="design"?' id="lane-design-title"':""}>${s.title}</h3>
                        <p class="lane-objective">${s.objective}</p>
                      </div>
                      <strong class="lane-count">${t.filter(u=>u.laneId===s.id).length} active</strong>
                    </header>
                    <div class="lane-grid">
                      ${p.map(u=>{const h=I(s.id,u.id,t);return`
                            <div class="column-stack">
                              <p class="mobile-column-title">${u.label}</p>
                              <div class="card-stack" aria-label="${s.title} ${u.label}">
                                ${h.length>0?h.map(i=>`
                                            <button
                                              id="task-card-${i.id}"
                                              data-selected="${i.id===l.selectedTaskId?"true":"false"}"
                                              class="kanban-card ${i.id===l.selectedTaskId?"is-selected":""} ${i.blocked?"is-blocked":""}"
                                              data-task-id="${i.id}"
                                              data-owner="${i.owner}"
                                              data-lane="${i.laneId}"
                                              data-column="${i.columnId}"
                                              data-blocked="${i.blocked?"true":"false"}"
                                              aria-controls="detail-panel"
                                              type="button"
                                            >
                                              <div class="card-topline">
                                                <span class="priority">${i.priority}</span>
                                                <span class="owner-badge" aria-label="${i.owner}">${L(i.owner)}</span>
                                              </div>
                                              <strong class="card-title"${i.id===l.selectedTaskId?' id="selected-task-title"':""}>${i.title}</strong>
                                              <p class="card-summary">${i.summary}</p>
                                              <div class="card-meta">
                                                <span>${i.owner}</span>
                                                <span>${i.due}</span>
                                              </div>
                                              <div class="card-score">
                                                <span>${i.confidence}</span>
                                                <strong>${i.score}</strong>
                                              </div>
                                            </button>
                                          `).join(""):'<div class="empty-state">No work parked here.</div>'}
                              </div>
                            </div>
                          `}).join("")}
                    </div>
                  </section>
                `).join("")}
          </div>
        </section>

        <aside
          class="detail-rail"
          id="detail-panel"
          data-selected-task="${a.id}"
          data-selected-owner="${a.owner}"
          data-selected-lane="${a.laneId}"
          data-selected-column="${a.columnId}"
          data-selected-blocked="${a.blocked?"true":"false"}"
          aria-labelledby="detail-title"
        >
          <div class="detail-header">
            <p class="eyebrow">Selected work item</p>
            <h2 id="detail-title">${a.title}</h2>
            <p class="detail-summary">${a.summary}</p>
          </div>

          <dl class="detail-grid">
            <div>
              <dt>Owner</dt>
              <dd>${a.owner}</dd>
            </div>
            <div>
              <dt>Lane</dt>
              <dd>${T(a.laneId)}</dd>
            </div>
            <div>
              <dt>Column</dt>
              <dd>${M(a.columnId)}</dd>
            </div>
            <div>
              <dt>Confidence</dt>
              <dd>${a.confidence}</dd>
            </div>
          </dl>

          <div class="detail-callout ${a.blocked?"is-critical":""}">
            <strong>${a.blocked?"Blocked flow":"Momentum check"}</strong>
            <p>
              ${a.blocked?"This item needs an external dependency resolved before it can move.":"This item has enough clarity to keep moving without a handoff stall."}
            </p>
          </div>

          <section class="detail-notes">
            <h3>Next moves</h3>
            <ul>
              ${a.notes.map(s=>`<li>${s}</li>`).join("")}
            </ul>
          </section>
        </aside>
      </main>
    </div>
  `,P(),e.revealSelected&&q(),e.focusSelector&&A(e)}function T(e){return b.find(t=>t.id===e)?.title??e}function M(e){return p.find(t=>t.id===e)?.label??e}function P(){const e=document.querySelector("#search-work"),t=document.querySelector("#owner-filter"),a=document.querySelector("#toggle-density"),o=document.querySelector("#toggle-blockers"),r=document.querySelector("#new-work-item");e?.addEventListener("input",n=>{const c=n.currentTarget;l.query=c.value,d({focusSelector:"#search-work",revealSelected:!0,selectionStart:c.selectionStart,selectionEnd:c.selectionEnd})}),t?.addEventListener("change",n=>{const c=n.currentTarget.value;l.owner=c==="all"?"all":c,d({focusSelector:"#owner-filter",revealSelected:!0})}),a?.addEventListener("click",()=>{l.compact=!l.compact,d({focusSelector:"#toggle-density"})}),o?.addEventListener("click",()=>{l.blockersOnly=!l.blockersOnly,d({focusSelector:"#toggle-blockers",revealSelected:!0})}),r?.addEventListener("click",()=>{l.selectedTaskId="ds-intake-1",l.blockersOnly=!1,d({focusSelector:"#new-work-item",revealSelected:!0})}),document.querySelectorAll(".kanban-card").forEach(n=>{n.addEventListener("click",()=>{const c=n.dataset.taskId;c&&(l.selectedTaskId=c,d({focusSelector:`#task-card-${c}`,revealSelected:!0}))})})}function q(){const e=document.querySelector('.kanban-card[data-selected="true"]');if(!e)return;e.closest(".lane")?.scrollIntoView({block:"center",inline:"nearest",behavior:"instant"}),e.scrollIntoView({block:"nearest",inline:"center",behavior:"instant"})}function A(e){if(!e.focusSelector)return;const t=document.querySelector(e.focusSelector);t&&(t.focus({preventScroll:!0}),t instanceof HTMLInputElement&&e.selectionStart!==void 0&&e.selectionEnd!==void 0&&e.selectionStart!==null&&e.selectionEnd!==null&&t.setSelectionRange(e.selectionStart,e.selectionEnd))}function m(e){return e.replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#39;")}d();
