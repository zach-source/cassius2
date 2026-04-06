import "./styles.css";

type ColumnId = "intake" | "shape" | "build" | "validate" | "ship";
type LaneId = "design" | "growth" | "reliability";
type Priority = "P0" | "P1" | "P2";
type Owner = "Ari" | "Mina" | "Jules" | "Noah";

type Task = {
  id: string;
  title: string;
  owner: Owner;
  priority: Priority;
  laneId: LaneId;
  columnId: ColumnId;
  due: string;
  confidence: "Locked" | "Tracking" | "Watch";
  score: number;
  blocked?: boolean;
  summary: string;
  notes: string[];
};

type Lane = {
  id: LaneId;
  title: string;
  accent: string;
  objective: string;
};

type FilterState = {
  query: string;
  owner: Owner | "all";
  blockersOnly: boolean;
  compact: boolean;
  selectedTaskId: string;
};

type RenderOptions = {
  focusSelector?: string;
  revealSelected?: boolean;
  selectionStart?: number | null;
  selectionEnd?: number | null;
};

type CassiusBridgeState = {
  filters: {
    query: string;
    owner: Owner | "all";
    blockersOnly: boolean;
    compact: boolean;
  };
  selected: {
    id: string;
    owner: Owner;
    laneId: LaneId;
    columnId: ColumnId;
    blocked: boolean;
  };
  counts: {
    visible: number;
    blocked: number;
    build: number;
  };
};

const columns: Array<{ id: ColumnId; label: string; tone: string }> = [
  { id: "intake", label: "Intake", tone: "salt" },
  { id: "shape", label: "Shaping", tone: "sea" },
  { id: "build", label: "Building", tone: "ember" },
  { id: "validate", label: "Validating", tone: "mint" },
  { id: "ship", label: "Shipped", tone: "ink" }
];

const lanes: Lane[] = [
  {
    id: "design",
    title: "Design Systems",
    accent: "copper",
    objective: "Push the system toward clearer hierarchy and faster assembly."
  },
  {
    id: "growth",
    title: "Growth Loop",
    accent: "verdant",
    objective: "Ship tighter experiments without losing message clarity."
  },
  {
    id: "reliability",
    title: "Reliability",
    accent: "indigo",
    objective: "Cut operational drag and make launch quality legible."
  }
];

const tasks: Task[] = [
  {
    id: "ds-intake-1",
    title: "Narrative board density study",
    owner: "Ari",
    priority: "P1",
    laneId: "design",
    columnId: "intake",
    due: "May 12",
    confidence: "Tracking",
    score: 63,
    summary: "Compare expanded and compact card rhythms for heavy program reviews.",
    notes: ["Audit five team rituals", "Map minimum readable card anatomy"]
  },
  {
    id: "ds-shape-1",
    title: "Tokenized spotlight palette",
    owner: "Mina",
    priority: "P0",
    laneId: "design",
    columnId: "shape",
    due: "May 09",
    confidence: "Locked",
    score: 78,
    summary: "Define a warmer signal palette so risk and opportunity feel distinct.",
    notes: ["Tie cards to semantic tokens", "Document safe contrast pairs"]
  },
  {
    id: "ds-build-1",
    title: "Context rail for selected work item",
    owner: "Jules",
    priority: "P1",
    laneId: "design",
    columnId: "build",
    due: "May 10",
    confidence: "Tracking",
    score: 71,
    summary: "Build a persistent detail rail with owners, risks, and launch notes.",
    notes: ["Keep rail visible on desktop", "Collapse into sheet on mobile"]
  },
  {
    id: "ds-validate-1",
    title: "Hierarchy smoke review",
    owner: "Noah",
    priority: "P2",
    laneId: "design",
    columnId: "validate",
    due: "May 14",
    confidence: "Watch",
    score: 54,
    summary: "Review board scanability with PMs who read the page cold.",
    notes: ["Observe first-click path", "Measure lane comprehension time"]
  },
  {
    id: "growth-intake-1",
    title: "Lifecycle email scoreboard",
    owner: "Mina",
    priority: "P1",
    laneId: "growth",
    columnId: "intake",
    due: "May 16",
    confidence: "Tracking",
    score: 51,
    summary: "Bring open rates, conversion, and confidence notes into one planning surface.",
    notes: ["Reduce deck prep time", "Expose weak experiments sooner"]
  },
  {
    id: "growth-shape-1",
    title: "Pricing test narrative",
    owner: "Ari",
    priority: "P0",
    laneId: "growth",
    columnId: "shape",
    due: "May 08",
    confidence: "Locked",
    score: 84,
    summary: "Reframe experiment docs around customer tension rather than channel output.",
    notes: ["Draft hero message arcs", "Create fallback copy stack"]
  },
  {
    id: "growth-build-1",
    title: "Referral moment handoff",
    owner: "Noah",
    priority: "P0",
    laneId: "growth",
    columnId: "build",
    due: "May 11",
    confidence: "Tracking",
    score: 81,
    blocked: true,
    summary: "Wire referral prompts into the post-success state without breaking flow.",
    notes: ["Need analytics event map", "Blocked on CRM webhook contract"]
  },
  {
    id: "growth-ship-1",
    title: "Activation digest v2",
    owner: "Jules",
    priority: "P1",
    laneId: "growth",
    columnId: "ship",
    due: "Live",
    confidence: "Locked",
    score: 91,
    summary: "Daily digest now surfaces top friction moments and rescue recommendations.",
    notes: ["Adoption up 14%", "Support loop time down by 22%"]
  },
  {
    id: "rel-shape-1",
    title: "Incident command board",
    owner: "Noah",
    priority: "P0",
    laneId: "reliability",
    columnId: "shape",
    due: "May 07",
    confidence: "Locked",
    score: 87,
    summary: "Turn incident response into a visible command board instead of chat archaeology.",
    notes: ["Identify escalation points", "Show owner and next checkpoint"]
  },
  {
    id: "rel-build-1",
    title: "Release readiness dossier",
    owner: "Jules",
    priority: "P1",
    laneId: "reliability",
    columnId: "build",
    due: "May 13",
    confidence: "Tracking",
    score: 73,
    summary: "Bundle risks, mitigations, and launch blockers into a single release dossier.",
    notes: ["Pull test run health", "Keep rollback steps one click away"]
  },
  {
    id: "rel-validate-1",
    title: "Keyboard-only rehearsal",
    owner: "Ari",
    priority: "P1",
    laneId: "reliability",
    columnId: "validate",
    due: "May 12",
    confidence: "Tracking",
    score: 66,
    summary: "Practice the full launch workflow with keyboard-only navigation and alert noise.",
    notes: ["Verify tab flow", "Confirm action buttons stay visible"]
  },
  {
    id: "rel-ship-1",
    title: "Launch rollback drill",
    owner: "Mina",
    priority: "P2",
    laneId: "reliability",
    columnId: "ship",
    due: "Complete",
    confidence: "Locked",
    score: 88,
    summary: "Documented rollback drill with explicit timing windows and decision owners.",
    notes: ["Recovery time under 6m", "Decision tree linked in board"]
  }
];

const owners: Owner[] = ["Ari", "Mina", "Jules", "Noah"];

const state: FilterState = {
  query: "",
  owner: "all",
  blockersOnly: false,
  compact: false,
  selectedTaskId: "ds-intake-1"
};

const appRoot = (() => {
  const node = document.querySelector<HTMLDivElement>("#app");
  if (!node) {
    throw new Error("Kanban SPA mount node '#app' was not found.");
  }
  return node;
})();

function filteredTasks(): Task[] {
  return tasks.filter((task) => {
    if (state.owner !== "all" && task.owner !== state.owner) {
      return false;
    }
    if (state.blockersOnly && !task.blocked) {
      return false;
    }
    if (state.query.trim().length > 0) {
      const query = state.query.trim().toLowerCase();
      const haystack = `${task.title} ${task.summary} ${task.owner} ${task.priority}`.toLowerCase();
      if (!haystack.includes(query)) {
        return false;
      }
    }
    return true;
  });
}

function ensureSelectedTask(visibleTasks: Task[]): void {
  if (visibleTasks.some((task) => task.id === state.selectedTaskId)) {
    return;
  }
  state.selectedTaskId = visibleTasks[0]?.id ?? tasks[0].id;
}

function selectedTaskForState(visibleTasks: Task[]): Task {
  return visibleTasks.find((task) => task.id === state.selectedTaskId) ?? visibleTasks[0] ?? tasks[0];
}

function countInColumn(columnId: ColumnId, visibleTasks: Task[]): number {
  return visibleTasks.filter((task) => task.columnId === columnId).length;
}

function cardsFor(laneId: LaneId, columnId: ColumnId, visibleTasks: Task[]): Task[] {
  return visibleTasks.filter((task) => task.laneId === laneId && task.columnId === columnId);
}

function metrics(visibleTasks: Task[]) {
  return {
    visible: visibleTasks.length,
    blockers: visibleTasks.filter((task) => task.blocked).length,
    highImpact: visibleTasks.filter((task) => task.score >= 80).length,
    shipping: countInColumn("ship", visibleTasks)
  };
}

function initials(owner: Owner): string {
  return owner
    .split("")
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

function render(options: RenderOptions = {}): void {
  const visibleTasks = filteredTasks();
  ensureSelectedTask(visibleTasks);
  const currentTask = selectedTaskForState(visibleTasks);
  const boardMetrics = metrics(visibleTasks);
  const buildCount = countInColumn("build", visibleTasks);
  const activeQuery = state.query.trim();
  const statusSummary = [
    `${boardMetrics.visible} visible`,
    `${buildCount} build`,
    `${boardMetrics.blockers} blocked`,
  ].join(" · ");

  appRoot.innerHTML = `
    <div class="app-shell" id="app-shell" data-density="${state.compact ? "compact" : "comfortable"}">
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
            <strong class="summary-value">${boardMetrics.visible}</strong>
            <span class="summary-meta">Across ${lanes.length} swimlanes</span>
          </article>
          <article class="summary-card">
            <span class="summary-label">Blocked</span>
            <strong class="summary-value">${boardMetrics.blockers}</strong>
            <span class="summary-meta">Immediate unblock candidates</span>
          </article>
          <article class="summary-card">
            <span class="summary-label">High impact</span>
            <strong class="summary-value">${boardMetrics.highImpact}</strong>
            <span class="summary-meta">Score 80 and above</span>
          </article>
          <article class="summary-card">
            <span class="summary-label">Shipping</span>
            <strong class="summary-value">${boardMetrics.shipping}</strong>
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
          data-visible-count="${boardMetrics.visible}"
          data-build-count="${buildCount}"
          data-blocked-count="${boardMetrics.blockers}"
          data-owner-filter="${state.owner}"
          data-query="${escapeHtml(activeQuery)}"
          data-blockers-only="${state.blockersOnly ? "true" : "false"}"
          data-selected-task="${currentTask.id}"
          data-selected-owner="${currentTask.owner}"
          data-selected-lane="${currentTask.laneId}"
          data-selected-column="${currentTask.columnId}"
          data-selected-blocked="${currentTask.blocked ? "true" : "false"}"
        >
          <div class="board-toolbar">
            <div class="board-toolbar-copy" id="board-toolbar-copy" data-cassius-slot="toolbar-copy">
              <p class="eyebrow" id="board-title">Board Controls</p>
              <h2 class="section-title">Release review board for multi-lane delivery</h2>
            </div>
            <div class="toolbar-actions" id="toolbar-actions">
              <button class="ghost-button" id="toggle-density" type="button">
                ${state.compact ? "Comfortable density" : "Compact density"}
              </button>
              <button class="ghost-button ${state.blockersOnly ? "is-active" : ""}" id="toggle-blockers" type="button">
                ${state.blockersOnly ? "Showing blockers" : "Focus blockers"}
              </button>
              <button class="primary-button" id="new-work-item" type="button">
                New work item
              </button>
            </div>
          </div>

          <div class="filter-strip" id="controls-strip">
            <label class="field">
              <span class="field-label">Search work</span>
              <input id="search-work" type="search" placeholder="Search title, owner, or priority" value="${escapeHtml(
                state.query
              )}" />
            </label>
            <label class="field">
              <span class="field-label">Owner</span>
              <select id="owner-filter">
                <option value="all"${state.owner === "all" ? " selected" : ""}>All owners</option>
                ${owners
                  .map(
                    (owner) =>
                      `<option value="${owner}"${state.owner === owner ? " selected" : ""}>${owner}</option>`
                  )
                  .join("")}
              </select>
            </label>
            <div
              class="status-pill"
              id="board-status"
              data-cassius-slot="status"
              aria-live="polite"
              data-visible-count="${boardMetrics.visible}"
              data-build-count="${buildCount}"
              data-blocked-count="${boardMetrics.blockers}"
              data-owner-filter="${state.owner}"
              data-query="${escapeHtml(activeQuery)}"
              data-blockers-only="${state.blockersOnly ? "true" : "false"}"
              data-selected-task="${currentTask.id}"
              data-selected-owner="${currentTask.owner}"
              data-selected-lane="${currentTask.laneId}"
              data-selected-column="${currentTask.columnId}"
              data-selected-blocked="${currentTask.blocked ? "true" : "false"}"
            >
              ${escapeHtml(statusSummary)}
            </div>
          </div>

          <div class="column-bar" aria-label="Workflow columns">
            ${columns
              .map(
                (column) => `
                  <div class="column-chip" data-tone="${column.tone}">
                    <span class="column-name">${column.label}</span>
                    <strong>${countInColumn(column.id, visibleTasks)}</strong>
                  </div>
                `
              )
              .join("")}
          </div>

          <div class="lanes">
            ${lanes
              .map((lane) => {
                return `
                  <section class="lane" id="lane-${lane.id}" data-accent="${lane.accent}">
                    <header class="lane-header">
                      <div>
                        <h3 class="lane-title"${lane.id === "design" ? ' id="lane-design-title"' : ""}>${lane.title}</h3>
                        <p class="lane-objective">${lane.objective}</p>
                      </div>
                      <strong class="lane-count">${visibleTasks.filter((task) => task.laneId === lane.id).length} active</strong>
                    </header>
                    <div class="lane-grid">
                      ${columns
                        .map((column) => {
                          const items = cardsFor(lane.id, column.id, visibleTasks);
                          return `
                            <div class="column-stack">
                              <p class="mobile-column-title">${column.label}</p>
                              <div class="card-stack" aria-label="${lane.title} ${column.label}">
                                ${
                                  items.length > 0
                                    ? items
                                        .map(
                                          (task) => `
                                            <button
                                              id="task-card-${task.id}"
                                              data-cassius-component="task-card"
                                              data-selected="${task.id === state.selectedTaskId ? "true" : "false"}"
                                              class="kanban-card ${
                                              task.id === state.selectedTaskId ? "is-selected" : ""
                                            } ${
                                              task.blocked ? "is-blocked" : ""
                                            }"
                                              data-task-id="${task.id}"
                                              data-owner="${task.owner}"
                                              data-lane="${task.laneId}"
                                              data-column="${task.columnId}"
                                              data-blocked="${task.blocked ? "true" : "false"}"
                                              aria-controls="detail-panel"
                                              type="button"
                                            >
                                              <div class="card-topline">
                                                <span class="priority">${task.priority}</span>
                                                <span class="owner-badge" aria-label="${task.owner}">${initials(task.owner)}</span>
                                              </div>
                                              <strong class="card-title"${task.id === state.selectedTaskId ? ' id="selected-task-title"' : ""}>${task.title}</strong>
                                              <p class="card-summary">${task.summary}</p>
                                              <div class="card-meta">
                                                <span>${task.owner}</span>
                                                <span>${task.due}</span>
                                              </div>
                                              <div class="card-score">
                                                <span>${task.confidence}</span>
                                                <strong>${task.score}</strong>
                                              </div>
                                            </button>
                                          `
                                        )
                                        .join("")
                                    : `<div class="empty-state">No work parked here.</div>`
                                }
                              </div>
                            </div>
                          `;
                        })
                        .join("")}
                    </div>
                  </section>
                `;
              })
              .join("")}
          </div>
        </section>

        <aside
          class="detail-rail"
          id="detail-panel"
          data-cassius-surface="detail"
          data-selected-task="${currentTask.id}"
          data-selected-owner="${currentTask.owner}"
          data-selected-lane="${currentTask.laneId}"
          data-selected-column="${currentTask.columnId}"
          data-selected-blocked="${currentTask.blocked ? "true" : "false"}"
          aria-labelledby="detail-title"
        >
          <div class="detail-header">
            <p class="eyebrow">Selected work item</p>
            <h2 id="detail-title">${currentTask.title}</h2>
            <p class="detail-summary">${currentTask.summary}</p>
          </div>

          <dl class="detail-grid">
            <div>
              <dt>Owner</dt>
              <dd>${currentTask.owner}</dd>
            </div>
            <div>
              <dt>Lane</dt>
              <dd>${laneName(currentTask.laneId)}</dd>
            </div>
            <div>
              <dt>Column</dt>
              <dd>${columnName(currentTask.columnId)}</dd>
            </div>
            <div>
              <dt>Confidence</dt>
              <dd>${currentTask.confidence}</dd>
            </div>
          </dl>

          <div class="detail-callout ${currentTask.blocked ? "is-critical" : ""}">
            <strong>${currentTask.blocked ? "Blocked flow" : "Momentum check"}</strong>
            <p>
              ${
                currentTask.blocked
                  ? "This item needs an external dependency resolved before it can move."
                  : "This item has enough clarity to keep moving without a handoff stall."
              }
            </p>
          </div>

          <section class="detail-notes">
            <h3>Next moves</h3>
            <ul>
              ${currentTask.notes.map((note) => `<li>${note}</li>`).join("")}
            </ul>
          </section>
        </aside>
      </main>
    </div>
  `;

  bindEvents();
  if (options.revealSelected) {
    revealSelectedCard();
  }
  if (options.focusSelector) {
    restoreFocus(options);
  }
}

function currentBridgeState(): CassiusBridgeState {
  const visibleTasks = filteredTasks();
  const selected = selectedTaskForState(visibleTasks);
  return {
    filters: {
      query: state.query,
      owner: state.owner,
      blockersOnly: state.blockersOnly,
      compact: state.compact,
    },
    selected: {
      id: selected.id,
      owner: selected.owner,
      laneId: selected.laneId,
      columnId: selected.columnId,
      blocked: Boolean(selected.blocked),
    },
    counts: {
      visible: visibleTasks.length,
      blocked: visibleTasks.filter((task) => task.blocked).length,
      build: countInColumn("build", visibleTasks),
    },
  };
}

function laneName(laneId: LaneId): string {
  return lanes.find((lane) => lane.id === laneId)?.title ?? laneId;
}

function columnName(columnId: ColumnId): string {
  return columns.find((column) => column.id === columnId)?.label ?? columnId;
}

function bindEvents(): void {
  const search = document.querySelector<HTMLInputElement>("#search-work");
  const ownerFilter = document.querySelector<HTMLSelectElement>("#owner-filter");
  const density = document.querySelector<HTMLButtonElement>("#toggle-density");
  const blockers = document.querySelector<HTMLButtonElement>("#toggle-blockers");
  const createButton = document.querySelector<HTMLButtonElement>("#new-work-item");

  search?.addEventListener("input", (event) => {
    const input = event.currentTarget as HTMLInputElement;
    state.query = input.value;
    render({
      focusSelector: "#search-work",
      revealSelected: true,
      selectionStart: input.selectionStart,
      selectionEnd: input.selectionEnd
    });
  });

  ownerFilter?.addEventListener("change", (event) => {
    const nextValue = (event.currentTarget as HTMLSelectElement).value;
    state.owner = nextValue === "all" ? "all" : (nextValue as Owner);
    render({ focusSelector: "#owner-filter", revealSelected: true });
  });

  density?.addEventListener("click", () => {
    state.compact = !state.compact;
    render({ focusSelector: "#toggle-density" });
  });

  blockers?.addEventListener("click", () => {
    state.blockersOnly = !state.blockersOnly;
    render({ focusSelector: "#toggle-blockers", revealSelected: true });
  });

  createButton?.addEventListener("click", () => {
    state.selectedTaskId = "ds-intake-1";
    state.blockersOnly = false;
    render({ focusSelector: "#new-work-item", revealSelected: true });
  });

  document.querySelectorAll<HTMLButtonElement>(".kanban-card").forEach((button) => {
    button.addEventListener("click", () => {
      const taskId = button.dataset.taskId;
      if (!taskId) {
        return;
      }
      state.selectedTaskId = taskId;
      render({ focusSelector: `#task-card-${taskId}`, revealSelected: true });
    });
  });
}

function revealSelectedCard(): void {
  const selectedCard = document.querySelector<HTMLElement>('.kanban-card[data-selected="true"]');
  if (!selectedCard) {
    return;
  }
  const selectedLane = selectedCard.closest<HTMLElement>(".lane");
  selectedLane?.scrollIntoView({
    block: "center",
    inline: "nearest",
    behavior: "instant"
  });
  selectedCard.scrollIntoView({
    block: "nearest",
    inline: "center",
    behavior: "instant"
  });
}

function restoreFocus(options: RenderOptions): void {
  if (!options.focusSelector) {
    return;
  }

  const target = document.querySelector<HTMLElement>(options.focusSelector);
  if (!target) {
    return;
  }

  target.focus({ preventScroll: true });
  if (
    target instanceof HTMLInputElement &&
    options.selectionStart !== undefined &&
    options.selectionEnd !== undefined &&
    options.selectionStart !== null &&
    options.selectionEnd !== null
  ) {
    target.setSelectionRange(options.selectionStart, options.selectionEnd);
  }
}

function escapeHtml(value: string): string {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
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
    primaryAction: "#new-work-item",
  }),
};

render();
