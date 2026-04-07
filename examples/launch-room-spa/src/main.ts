import "./styles.css";

type PhaseId = "prep" | "review" | "dry-run" | "approvals" | "go-live" | "follow-through";
type TrackId = "narrative" | "pipeline" | "support";
type Owner = "Ari" | "Mina" | "Jules" | "Noah";
type RiskTone = "Clear" | "Watch" | "Critical";

type Milestone = {
  id: string;
  title: string;
  trackId: TrackId;
  phaseId: PhaseId;
  owner: Owner;
  risk: RiskTone;
  critical: boolean;
  window: string;
  summary: string;
  checklist: string[];
};

type Track = {
  id: TrackId;
  title: string;
  accent: string;
  objective: string;
};

type RenderOptions = {
  focusSelector?: string;
  revealSelected?: boolean;
  selectionStart?: number | null;
  selectionEnd?: number | null;
};

type State = {
  query: string;
  owner: Owner | "all";
  criticalOnly: boolean;
  selectedMilestoneId: string;
};

type CassiusBridgeState = {
  filters: {
    query: string;
    owner: Owner | "all";
    criticalOnly: boolean;
  };
  selected: {
    id: string;
    owner: Owner;
    phaseId: PhaseId;
    trackId: TrackId;
    critical: boolean;
  };
  counts: {
    visible: number;
    critical: number;
    tracks: number;
  };
};

const phases: Array<{ id: PhaseId; label: string; cue: string }> = [
  { id: "prep", label: "Prep", cue: "Shape the narrative and dependencies." },
  { id: "review", label: "Review", cue: "Pressure test the plan with partners." },
  { id: "dry-run", label: "Dry Run", cue: "Walk the workflow before launch." },
  { id: "approvals", label: "Approvals", cue: "Lock owners, dates, and rollback path." },
  { id: "go-live", label: "Go Live", cue: "Run the launch window with clear calls." },
  { id: "follow-through", label: "Follow Through", cue: "Measure signal and close gaps." }
];

const tracks: Track[] = [
  {
    id: "narrative",
    title: "Narrative orbit and launch framing",
    accent: "sun",
    objective: "Keep message, launch story, and customer framing aligned."
  },
  {
    id: "pipeline",
    title: "Pipeline integrity and approvals",
    accent: "sea",
    objective: "Hold the delivery chain together from data handoff through approvals."
  },
  {
    id: "support",
    title: "Support readiness and escalation flow",
    accent: "moss",
    objective: "Make the launch legible for support, sales, and success teams."
  }
];

const milestones: Milestone[] = [
  {
    id: "narrative-prep-framing",
    title: "Problem framing packet",
    trackId: "narrative",
    phaseId: "prep",
    owner: "Ari",
    risk: "Watch",
    critical: false,
    window: "Apr 8",
    summary: "Align the release story around user tension, not feature inventory.",
    checklist: ["Rewrite launch headline set", "Lock primary customer proof point"]
  },
  {
    id: "narrative-review-tour",
    title: "Executive walkthrough",
    trackId: "narrative",
    phaseId: "review",
    owner: "Mina",
    risk: "Clear",
    critical: false,
    window: "Apr 10",
    summary: "Pressure test the release story with leadership before dry run edits.",
    checklist: ["Capture objections", "Confirm top-three claims"]
  },
  {
    id: "narrative-go-live-brief",
    title: "Live room cue cards",
    trackId: "narrative",
    phaseId: "go-live",
    owner: "Jules",
    risk: "Watch",
    critical: false,
    window: "Apr 16",
    summary: "Prepare concise talking points for the launch room and partner standups.",
    checklist: ["Condense message ladder", "Prepare fallback phrasing"]
  },
  {
    id: "pipeline-prep-map",
    title: "Dependency map",
    trackId: "pipeline",
    phaseId: "prep",
    owner: "Jules",
    risk: "Clear",
    critical: false,
    window: "Apr 7",
    summary: "Map dependencies across analytics, billing, docs, and release coordination.",
    checklist: ["Mark blocking systems", "Assign sign-off owners"]
  },
  {
    id: "pipeline-dry-run-cutover",
    title: "Cutover rehearsal",
    trackId: "pipeline",
    phaseId: "dry-run",
    owner: "Ari",
    risk: "Watch",
    critical: false,
    window: "Apr 12",
    summary: "Exercise the deployment cutover with the real notification cadence.",
    checklist: ["Timebox each step", "Confirm rollback handoff"]
  },
  {
    id: "pipeline-approvals-contracts",
    title: "Compliance sign-off lock",
    trackId: "pipeline",
    phaseId: "approvals",
    owner: "Noah",
    risk: "Critical",
    critical: true,
    window: "Apr 14",
    summary: "Secure the final compliance approval before the billing change can ship.",
    checklist: ["Resolve contract rider note", "Attach signed approval packet"]
  },
  {
    id: "pipeline-follow-through-audit",
    title: "Post-launch audit trail",
    trackId: "pipeline",
    phaseId: "follow-through",
    owner: "Mina",
    risk: "Clear",
    critical: false,
    window: "Apr 19",
    summary: "Capture the launch trail so the team can replay decisions and approvals later.",
    checklist: ["Export room log", "Archive approval notes"]
  },
  {
    id: "support-prep-guides",
    title: "Support macro pack",
    trackId: "support",
    phaseId: "prep",
    owner: "Mina",
    risk: "Watch",
    critical: false,
    window: "Apr 9",
    summary: "Draft support macros and escalation guide before the release window opens.",
    checklist: ["Write top five macros", "Link escalation owner map"]
  },
  {
    id: "support-review-training",
    title: "Success team review",
    trackId: "support",
    phaseId: "review",
    owner: "Jules",
    risk: "Clear",
    critical: false,
    window: "Apr 11",
    summary: "Review the talk track with success leads so customer handoffs stay crisp.",
    checklist: ["Collect top objections", "Revise response matrix"]
  },
  {
    id: "support-go-live-rehearsal",
    title: "Support lead rehearsal",
    trackId: "support",
    phaseId: "go-live",
    owner: "Noah",
    risk: "Critical",
    critical: true,
    window: "Apr 16",
    summary: "Run the live-room support lead rehearsal with escalation timing and inbox load.",
    checklist: ["Confirm live inbox monitor", "Practice two escalation paths"]
  }
];

const owners: Owner[] = ["Ari", "Mina", "Jules", "Noah"];

const state: State = {
  query: "",
  owner: "all",
  criticalOnly: false,
  selectedMilestoneId: "narrative-prep-framing"
};

const appRoot = (() => {
  const node = document.querySelector<HTMLDivElement>("#app");
  if (!node) {
    throw new Error("Launch Room mount node '#app' was not found.");
  }
  return node;
})();

function getVisibleMilestones(): Milestone[] {
  const query = state.query.trim().toLowerCase();
  return milestones.filter((milestone) => {
    if (state.owner !== "all" && milestone.owner !== state.owner) {
      return false;
    }
    if (state.criticalOnly && !milestone.critical) {
      return false;
    }
    if (!query) {
      return true;
    }
    const haystack = [
      milestone.title,
      milestone.summary,
      milestone.owner,
      milestone.phaseId,
      milestone.trackId,
      milestone.risk
    ]
      .join(" ")
      .toLowerCase();
    return haystack.includes(query);
  });
}

function ensureSelection(visible: Milestone[]): Milestone {
  const selected =
    visible.find((milestone) => milestone.id === state.selectedMilestoneId) ?? visible[0] ?? milestones[0];
  state.selectedMilestoneId = selected.id;
  return selected;
}

function selectedMilestoneForState(visible: Milestone[]): Milestone {
  return visible.find((milestone) => milestone.id === state.selectedMilestoneId) ?? visible[0] ?? milestones[0];
}

function renderApp(options: RenderOptions = {}): void {
  const visibleMilestones = getVisibleMilestones();
  const selected = ensureSelection(visibleMilestones);
  const criticalVisible = visibleMilestones.filter((milestone) => milestone.critical).length;
  const activeTracks = new Set(visibleMilestones.map((milestone) => milestone.trackId)).size;

  appRoot.innerHTML = `
    <div
      class="launch-room-shell"
      id="launch-room-shell"
      data-query="${escapeAttr(state.query)}"
      data-owner-filter="${state.owner}"
      data-critical-only="${String(state.criticalOnly)}"
      data-selected-item="${selected.id}"
      data-selected-phase="${selected.phaseId}"
      data-selected-owner="${selected.owner}"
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
              ${visibleMilestones.length} checkpoints · ${activeTracks} tracks · ${selected.title}.
            </p>
            <section class="hero-highlight" aria-label="Selected checkpoint summary">
              <p class="hero-highlight-label">Selected checkpoint</p>
              <strong>${selected.title}</strong>
              <p class="hero-highlight-meta">${phaseLabel(selected.phaseId)} phase · ${selected.owner} · ${selected.window}</p>
            </section>
            <section class="signal-ribbon" aria-label="Launch metrics">
              <article class="signal-chip">
                <span class="signal-label">Visible</span>
                <strong class="signal-value">${visibleMilestones.length}</strong>
              </article>
              <article class="signal-chip">
                <span class="signal-label">Critical</span>
                <strong class="signal-value">${criticalVisible}</strong>
              </article>
              <article class="signal-chip">
                <span class="signal-label">Selected owner</span>
                <strong class="signal-value">${selected.owner}</strong>
              </article>
              <article class="signal-chip">
                <span class="signal-label">Phase</span>
                <strong class="signal-value">${phaseLabel(selected.phaseId)}</strong>
              </article>
              <article class="signal-chip">
                <span class="signal-label">Window</span>
                <strong class="signal-value">${selected.window}</strong>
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
                ${visibleMilestones.length} checkpoints · ${activeTracks} tracks · ${selected.title}.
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
                value="${escapeAttr(state.query)}"
              />
            </label>
            <label class="field">
              <span class="field-label">Owner</span>
              <select id="owner-filter">
                ${renderOwnerOptions()}
              </select>
            </label>
            <button
              class="ghost-button ${state.criticalOnly ? "is-active" : ""}"
              id="toggle-critical"
              type="button"
              aria-pressed="${String(state.criticalOnly)}"
            >
              ${state.criticalOnly ? "Critical only on" : "Show critical only"}
            </button>
          </div>
          <div class="phase-legend" aria-hidden="true">
            <div class="phase-spacer"></div>
            <div class="phase-labels">
              ${phases.map((phase) => `<div class="phase-chip"><span>${phase.label}</span><small>${phase.cue}</small></div>`).join("")}
            </div>
          </div>
          <div class="timeline-scroll" id="timeline-scroll">
            <div class="timeline-grid">
              ${tracks.map((track) => renderTrack(track, visibleMilestones, selected.id)).join("")}
            </div>
          </div>
        </section>
        <aside class="detail-rail" id="detail-panel" data-cassius-surface="detail">
          <p class="eyebrow">Selected checkpoint</p>
          <h2 id="detail-title">${selected.title}</h2>
          <p class="detail-summary">${selected.summary}</p>
          <div class="detail-meta">
            <span class="status-pill">Owner ${selected.owner}</span>
            <span class="status-pill">Phase ${phaseLabel(selected.phaseId)}</span>
            <span class="status-pill ${selected.critical ? "is-critical" : ""}">${selected.risk}</span>
            <span class="status-pill">Window ${selected.window}</span>
          </div>
          <div class="detail-callout">
            <p class="detail-callout-label">Why it matters</p>
            <p>
              ${selected.critical
                ? "This checkpoint blocks the launch room from closing the window cleanly."
                : "This checkpoint keeps a supporting thread synchronized with the launch room."}
            </p>
          </div>
          <ul class="checklist">
            ${selected.checklist.map((item) => `<li>${item}</li>`).join("")}
          </ul>
        </aside>
      </section>
    </div>
  `;

  wireInteractions();

  if (options.focusSelector) {
    const target = document.querySelector<HTMLElement>(options.focusSelector);
    target?.focus();
    if (
      target instanceof HTMLInputElement &&
      typeof options.selectionStart === "number" &&
      typeof options.selectionEnd === "number"
    ) {
      target.setSelectionRange(options.selectionStart, options.selectionEnd);
    }
  }

  if (options.revealSelected) {
    const selectedNode = document.querySelector<HTMLElement>(`#milestone-${state.selectedMilestoneId}`);
    selectedNode?.scrollIntoView({ block: "nearest", inline: "center", behavior: "auto" });
  }
}

function renderTrack(track: Track, visibleMilestones: Milestone[], selectedId: string): string {
  return `
    <section class="track-row" id="track-${track.id}">
      <div class="track-meta">
        <div class="track-heading">
          <p class="eyebrow">Track</p>
          <h3 id="track-${track.id}-title">${track.title}</h3>
        </div>
        <p class="track-objective">${track.objective}</p>
      </div>
      <div class="track-strip">
        ${phases
          .map((phase) => {
            const phaseMilestones = visibleMilestones.filter(
              (milestone) => milestone.trackId === track.id && milestone.phaseId === phase.id
            );
            return `
              <div class="phase-column">
                <div class="mobile-phase-label">${phase.label}</div>
                ${
                  phaseMilestones.length > 0
                    ? phaseMilestones
                        .map((milestone) => renderMilestoneCard(milestone, selectedId, track.accent))
                        .join("")
                    : '<div class="empty-slot">No checkpoint</div>'
                }
              </div>
            `;
          })
          .join("")}
      </div>
    </section>
  `;
}

function renderMilestoneCard(milestone: Milestone, selectedId: string, accent: string): string {
  return `
    <button
      class="milestone-card ${selectedId === milestone.id ? "is-selected" : ""}"
      id="milestone-${milestone.id}"
      data-cassius-component="milestone-card"
      data-milestone-id="${milestone.id}"
      data-owner="${milestone.owner}"
      data-phase="${milestone.phaseId}"
      data-track="${milestone.trackId}"
      data-critical="${String(milestone.critical)}"
      data-accent="${accent}"
      type="button"
    >
      <span class="card-topline">
        <span class="phase-pill">${phaseLabel(milestone.phaseId)}</span>
        <span class="owner-pill">${milestone.owner}</span>
      </span>
      <strong class="card-title">${milestone.title}</strong>
      <span class="card-summary">${milestone.summary}</span>
      <span class="card-meta">
        <span>${milestone.window}</span>
        <span class="risk-pill ${milestone.critical ? "is-critical" : ""}">${milestone.risk}</span>
      </span>
    </button>
  `;
}

function renderOwnerOptions(): string {
  return [`<option value="all"${state.owner === "all" ? " selected" : ""}>All owners</option>`]
    .concat(
      owners.map((owner) => `<option value="${owner}"${state.owner === owner ? " selected" : ""}>${owner}</option>`)
    )
    .join("");
}

function wireInteractions(): void {
  const searchInput = document.querySelector<HTMLInputElement>("#search-milestones");
  const ownerSelect = document.querySelector<HTMLSelectElement>("#owner-filter");
  const criticalToggle = document.querySelector<HTMLButtonElement>("#toggle-critical");

  if (searchInput) {
    searchInput.addEventListener("input", () => {
      state.query = searchInput.value;
      renderApp({
        focusSelector: "#search-milestones",
        selectionStart: searchInput.selectionStart,
        selectionEnd: searchInput.selectionEnd
      });
    });
  }

  if (ownerSelect) {
    ownerSelect.addEventListener("change", () => {
      const value = ownerSelect.value;
      state.owner = value === "all" ? "all" : (value as Owner);
      renderApp({ focusSelector: "#owner-filter" });
    });
  }

  if (criticalToggle) {
    criticalToggle.addEventListener("click", () => {
      state.criticalOnly = !state.criticalOnly;
      renderApp({ focusSelector: "#toggle-critical" });
    });
  }

  document.querySelectorAll<HTMLButtonElement>(".milestone-card").forEach((button) => {
    button.addEventListener("click", () => {
      state.selectedMilestoneId = button.dataset.milestoneId ?? state.selectedMilestoneId;
      renderApp({ focusSelector: `#${button.id}`, revealSelected: true });
    });
  });

  const syncButton = document.querySelector<HTMLButtonElement>("#sync-briefs");
  syncButton?.addEventListener("click", () => {
    state.query = "";
    state.owner = "all";
    state.criticalOnly = false;
    renderApp({ focusSelector: "#sync-briefs" });
  });

  const noteButton = document.querySelector<HTMLButtonElement>("#new-launch-note");
  noteButton?.addEventListener("click", () => {
    const detail = document.querySelector<HTMLElement>("#detail-panel");
    detail?.scrollIntoView({ block: "start", inline: "nearest", behavior: "auto" });
  });
}

function currentBridgeState(): CassiusBridgeState {
  const visibleMilestones = getVisibleMilestones();
  const selected = selectedMilestoneForState(visibleMilestones);
  return {
    filters: {
      query: state.query,
      owner: state.owner,
      criticalOnly: state.criticalOnly,
    },
    selected: {
      id: selected.id,
      owner: selected.owner,
      phaseId: selected.phaseId,
      trackId: selected.trackId,
      critical: selected.critical,
    },
    counts: {
      visible: visibleMilestones.length,
      critical: visibleMilestones.filter((milestone) => milestone.critical).length,
      tracks: new Set(visibleMilestones.map((milestone) => milestone.trackId)).size,
    },
  };
}

function phaseLabel(phaseId: PhaseId): string {
  return phases.find((phase) => phase.id === phaseId)?.label ?? phaseId;
}

function escapeAttr(value: string): string {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll('"', "&quot;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

(
  window as Window & {
    __cassius?: {
      version: number;
      getState: () => CassiusBridgeState;
      getHints: () => Record<string, string>;
    };
  }
).__cassius = {
  version: 1,
  getState: () => currentBridgeState(),
  getHints: () => ({
    workingSurface: '[data-cassius-surface="working"]',
    hero: '[data-cassius-slot="hero"]',
    primaryAction: "#new-launch-note",
  }),
};

renderApp();
