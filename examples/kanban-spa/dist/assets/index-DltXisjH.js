(function(){const t=document.createElement("link").relList;if(t&&t.supports&&t.supports("modulepreload"))return;for(const s of document.querySelectorAll('link[rel="modulepreload"]'))n(s);new MutationObserver(s=>{for(const i of s)if(i.type==="childList")for(const c of i.addedNodes)c.tagName==="LINK"&&c.rel==="modulepreload"&&n(c)}).observe(document,{childList:!0,subtree:!0});function a(s){const i={};return s.integrity&&(i.integrity=s.integrity),s.referrerPolicy&&(i.referrerPolicy=s.referrerPolicy),s.crossOrigin==="use-credentials"?i.credentials="include":s.crossOrigin==="anonymous"?i.credentials="omit":i.credentials="same-origin",i}function n(s){if(s.ep)return;s.ep=!0;const i=a(s);fetch(s.href,i)}})();const b=[{id:"intake",label:"Intake",tone:"salt"},{id:"shape",label:"Shaping",tone:"sea"},{id:"build",label:"Building",tone:"ember"},{id:"validate",label:"Validating",tone:"mint"},{id:"ship",label:"Shipped",tone:"ink"}],y=[{id:"design",title:"Design Systems",accent:"copper",objective:"Push the system toward clearer hierarchy and faster assembly."},{id:"growth",title:"Growth Loop",accent:"verdant",objective:"Ship tighter experiments without losing message clarity."},{id:"reliability",title:"Reliability",accent:"indigo",objective:"Cut operational drag and make launch quality legible."}],f=[{id:"ds-intake-1",title:"Narrative board density study",owner:"Ari",priority:"P1",laneId:"design",columnId:"intake",due:"May 12",confidence:"Tracking",score:63,summary:"Compare expanded and compact card rhythms for heavy program reviews.",notes:["Audit five team rituals","Map minimum readable card anatomy"]},{id:"ds-shape-1",title:"Tokenized spotlight palette",owner:"Mina",priority:"P0",laneId:"design",columnId:"shape",due:"May 09",confidence:"Locked",score:78,summary:"Define a warmer signal palette so risk and opportunity feel distinct.",notes:["Tie cards to semantic tokens","Document safe contrast pairs"]},{id:"ds-build-1",title:"Context rail for selected work item",owner:"Jules",priority:"P1",laneId:"design",columnId:"build",due:"May 10",confidence:"Tracking",score:71,summary:"Build a persistent detail rail with owners, risks, and launch notes.",notes:["Keep rail visible on desktop","Collapse into sheet on mobile"]},{id:"ds-validate-1",title:"Hierarchy smoke review",owner:"Noah",priority:"P2",laneId:"design",columnId:"validate",due:"May 14",confidence:"Watch",score:54,summary:"Review board scanability with PMs who read the page cold.",notes:["Observe first-click path","Measure lane comprehension time"]},{id:"growth-intake-1",title:"Lifecycle email scoreboard",owner:"Mina",priority:"P1",laneId:"growth",columnId:"intake",due:"May 16",confidence:"Tracking",score:51,summary:"Bring open rates, conversion, and confidence notes into one planning surface.",notes:["Reduce deck prep time","Expose weak experiments sooner"]},{id:"growth-shape-1",title:"Pricing test narrative",owner:"Ari",priority:"P0",laneId:"growth",columnId:"shape",due:"May 08",confidence:"Locked",score:84,summary:"Reframe experiment docs around customer tension rather than channel output.",notes:["Draft hero message arcs","Create fallback copy stack"]},{id:"growth-build-1",title:"Referral moment handoff",owner:"Noah",priority:"P0",laneId:"growth",columnId:"build",due:"May 11",confidence:"Tracking",score:81,blocked:!0,summary:"Wire referral prompts into the post-success state without breaking flow.",notes:["Need analytics event map","Blocked on CRM webhook contract"]},{id:"growth-ship-1",title:"Activation digest v2",owner:"Jules",priority:"P1",laneId:"growth",columnId:"ship",due:"Live",confidence:"Locked",score:91,summary:"Daily digest now surfaces top friction moments and rescue recommendations.",notes:["Adoption up 14%","Support loop time down by 22%"]},{id:"rel-shape-1",title:"Incident command board",owner:"Noah",priority:"P0",laneId:"reliability",columnId:"shape",due:"May 07",confidence:"Locked",score:87,summary:"Turn incident response into a visible command board instead of chat archaeology.",notes:["Identify escalation points","Show owner and next checkpoint"]},{id:"rel-build-1",title:"Release readiness dossier",owner:"Jules",priority:"P1",laneId:"reliability",columnId:"build",due:"May 13",confidence:"Tracking",score:73,summary:"Bundle risks, mitigations, and launch blockers into a single release dossier.",notes:["Pull test run health","Keep rollback steps one click away"]},{id:"rel-validate-1",title:"Keyboard-only rehearsal",owner:"Ari",priority:"P1",laneId:"reliability",columnId:"validate",due:"May 12",confidence:"Tracking",score:66,summary:"Practice the full launch workflow with keyboard-only navigation and alert noise.",notes:["Verify tab flow","Confirm action buttons stay visible"]},{id:"rel-ship-1",title:"Launch rollback drill",owner:"Mina",priority:"P2",laneId:"reliability",columnId:"ship",due:"Complete",confidence:"Locked",score:88,summary:"Documented rollback drill with explicit timing windows and decision owners.",notes:["Recovery time under 6m","Decision tree linked in board"]}],g=["Ari","Mina","Jules","Noah"],l={query:"",owner:"all",blockersOnly:!1,compact:!1,selectedTaskId:"ds-intake-1"},k=(()=>{const e=document.querySelector("#app");if(!e)throw new Error("Kanban SPA mount node '#app' was not found.");return e})();function v(){return f.filter(e=>{if(l.owner!=="all"&&e.owner!==l.owner||l.blockersOnly&&!e.blocked)return!1;if(l.query.trim().length>0){const t=l.query.trim().toLowerCase();if(!`${e.title} ${e.summary} ${e.owner} ${e.priority}`.toLowerCase().includes(t))return!1}return!0})}function $(e){e.some(t=>t.id===l.selectedTaskId)||(l.selectedTaskId=e[0]?.id??f[0].id)}function w(e){return e.find(t=>t.id===l.selectedTaskId)??e[0]??f[0]}function p(e,t){return t.filter(a=>a.columnId===e).length}function I(e,t,a){return a.filter(n=>n.laneId===e&&n.columnId===t)}function S(e){return{visible:e.length,blockers:e.filter(t=>t.blocked).length,highImpact:e.filter(t=>t.score>=80).length,shipping:p("ship",e)}}function L(e){return e.split("").slice(0,2).join("").toUpperCase()}function d(e={}){const t=v();$(t);const a=w(t),n=S(t),s=p("build",t),i=l.query.trim(),c=[`${n.visible} visible`,`${s} build`,`${n.blockers} blocked`].join(" · ");k.innerHTML=`
    <div class="app-shell" id="app-shell" data-density="${l.compact?"compact":"comfortable"}">
      <header class="masthead">
        <div class="masthead-copy" id="masthead-copy" data-cassius-slot="hero">
          <p class="eyebrow">Signal Board</p>
          <h1 class="headline">Program board for a multi-lane product team.</h1>
          <p class="lede">
            A TypeScript SPA verified with cassius2 so density, visibility, and keyboard order stay intact while release reviews stay quick to scan.
          </p>
        </div>
        <div class="summary-grid" aria-label="Board summary">
          <article class="summary-card">
            <span class="summary-label">Visible work</span>
            <strong class="summary-value">${n.visible}</strong>
            <span class="summary-meta">Across ${y.length} swimlanes</span>
          </article>
          <article class="summary-card">
            <span class="summary-label">Blocked</span>
            <strong class="summary-value">${n.blockers}</strong>
            <span class="summary-meta">Immediate unblock candidates</span>
          </article>
          <article class="summary-card">
            <span class="summary-label">High impact</span>
            <strong class="summary-value">${n.highImpact}</strong>
            <span class="summary-meta">Score 80 and above</span>
          </article>
          <article class="summary-card">
            <span class="summary-label">Shipping</span>
            <strong class="summary-value">${n.shipping}</strong>
            <span class="summary-meta">Already moving live</span>
          </article>
        </div>
      </header>

      <main class="workspace">
        <section
          class="board-frame"
          id="board-shell"
          data-cassius-surface="working"
          aria-labelledby="board-title"
          data-visible-count="${n.visible}"
          data-build-count="${s}"
          data-blocked-count="${n.blockers}"
          data-owner-filter="${l.owner}"
          data-query="${m(i)}"
          data-blockers-only="${l.blockersOnly?"true":"false"}"
          data-selected-task="${a.id}"
          data-selected-owner="${a.owner}"
          data-selected-lane="${a.laneId}"
          data-selected-column="${a.columnId}"
          data-selected-blocked="${a.blocked?"true":"false"}"
        >
          <div class="board-toolbar">
            <div class="board-toolbar-copy" id="board-toolbar-copy" data-cassius-slot="toolbar-copy">
              <p class="eyebrow" id="board-title">Board Controls</p>
              <h2 class="section-title">Release review board for multi-lane delivery</h2>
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
                ${g.map(o=>`<option value="${o}"${l.owner===o?" selected":""}>${o}</option>`).join("")}
              </select>
            </label>
            <div
              class="status-pill"
              id="board-status"
              data-cassius-slot="status"
              aria-live="polite"
              data-visible-count="${n.visible}"
              data-build-count="${s}"
              data-blocked-count="${n.blockers}"
              data-owner-filter="${l.owner}"
              data-query="${m(i)}"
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
            ${b.map(o=>`
                  <div class="column-chip" data-tone="${o.tone}">
                    <span class="column-name">${o.label}</span>
                    <strong>${p(o.id,t)}</strong>
                  </div>
                `).join("")}
          </div>

          <div class="lanes">
            ${y.map(o=>`
                  <section class="lane" id="lane-${o.id}" data-accent="${o.accent}">
                    <header class="lane-header">
                      <div>
                        <h3 class="lane-title"${o.id==="design"?' id="lane-design-title"':""}>${o.title}</h3>
                        <p class="lane-objective">${o.objective}</p>
                      </div>
                      <strong class="lane-count">${t.filter(u=>u.laneId===o.id).length} active</strong>
                    </header>
                    <div class="lane-grid">
                      ${b.map(u=>{const h=I(o.id,u.id,t);return`
                            <div class="column-stack">
                              <p class="mobile-column-title">${u.label}</p>
                              <div class="card-stack" aria-label="${o.title} ${u.label}">
                                ${h.length>0?h.map(r=>`
                                            <button
                                              id="task-card-${r.id}"
                                              data-cassius-component="task-card"
                                              data-selected="${r.id===l.selectedTaskId?"true":"false"}"
                                              class="kanban-card ${r.id===l.selectedTaskId?"is-selected":""} ${r.blocked?"is-blocked":""}"
                                              data-task-id="${r.id}"
                                              data-owner="${r.owner}"
                                              data-lane="${r.laneId}"
                                              data-column="${r.columnId}"
                                              data-blocked="${r.blocked?"true":"false"}"
                                              aria-controls="detail-panel"
                                              type="button"
                                            >
                                              <div class="card-topline">
                                                <span class="priority">${r.priority}</span>
                                                <span class="owner-badge" aria-label="${r.owner}">${L(r.owner)}</span>
                                              </div>
                                              <strong class="card-title"${r.id===l.selectedTaskId?' id="selected-task-title"':""}>${r.title}</strong>
                                              <p class="card-summary">${r.summary}</p>
                                              <div class="card-meta">
                                                <span>${r.owner}</span>
                                                <span>${r.due}</span>
                                              </div>
                                              <div class="card-score">
                                                <span>${r.confidence}</span>
                                                <strong>${r.score}</strong>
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
          data-cassius-surface="detail"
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
              <dd>${q(a.laneId)}</dd>
            </div>
            <div>
              <dt>Column</dt>
              <dd>${P(a.columnId)}</dd>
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
              ${a.notes.map(o=>`<li>${o}</li>`).join("")}
            </ul>
          </section>
        </aside>
      </main>
    </div>
  `,M(),e.revealSelected&&A(),e.focusSelector&&C(e)}function T(){const e=v(),t=w(e);return{filters:{query:l.query,owner:l.owner,blockersOnly:l.blockersOnly,compact:l.compact},selected:{id:t.id,owner:t.owner,laneId:t.laneId,columnId:t.columnId,blocked:!!t.blocked},counts:{visible:e.length,blocked:e.filter(a=>a.blocked).length,build:p("build",e)}}}function q(e){return y.find(t=>t.id===e)?.title??e}function P(e){return b.find(t=>t.id===e)?.label??e}function M(){const e=document.querySelector("#search-work"),t=document.querySelector("#owner-filter"),a=document.querySelector("#toggle-density"),n=document.querySelector("#toggle-blockers"),s=document.querySelector("#new-work-item");e?.addEventListener("input",i=>{const c=i.currentTarget;l.query=c.value,d({focusSelector:"#search-work",revealSelected:!0,selectionStart:c.selectionStart,selectionEnd:c.selectionEnd})}),t?.addEventListener("change",i=>{const c=i.currentTarget.value;l.owner=c==="all"?"all":c,d({focusSelector:"#owner-filter",revealSelected:!0})}),a?.addEventListener("click",()=>{l.compact=!l.compact,d({focusSelector:"#toggle-density"})}),n?.addEventListener("click",()=>{l.blockersOnly=!l.blockersOnly,d({focusSelector:"#toggle-blockers",revealSelected:!0})}),s?.addEventListener("click",()=>{l.selectedTaskId="ds-intake-1",l.blockersOnly=!1,d({focusSelector:"#new-work-item",revealSelected:!0})}),document.querySelectorAll(".kanban-card").forEach(i=>{i.addEventListener("click",()=>{const c=i.dataset.taskId;c&&(l.selectedTaskId=c,d({focusSelector:`#task-card-${c}`,revealSelected:!0}))})})}function A(){const e=document.querySelector('.kanban-card[data-selected="true"]');if(!e)return;e.closest(".lane")?.scrollIntoView({block:"center",inline:"nearest",behavior:"instant"}),e.scrollIntoView({block:"nearest",inline:"center",behavior:"instant"})}function C(e){if(!e.focusSelector)return;const t=document.querySelector(e.focusSelector);t&&(t.focus({preventScroll:!0}),t instanceof HTMLInputElement&&e.selectionStart!==void 0&&e.selectionEnd!==void 0&&e.selectionStart!==null&&e.selectionEnd!==null&&t.setSelectionRange(e.selectionStart,e.selectionEnd))}function m(e){return e.replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#39;")}window.__cassius={version:1,getState:()=>T(),getHints:()=>({workingSurface:'[data-cassius-surface="working"]',hero:'[data-cassius-slot="hero"]',primaryAction:"#new-work-item"})};d();
