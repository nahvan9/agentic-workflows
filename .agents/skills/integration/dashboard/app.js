(function () {
  "use strict";

  const byId = (id) => document.getElementById(id);
  const el = (tag, className, value) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (value != null) node.textContent = String(value);
    return node;
  };
  const list = (value) => Array.isArray(value) ? value : [];
  const hasTokens = agent => Number.isSafeInteger(agent.tokens) && agent.tokens >= 0;
  const hasCost = agent => Number.isFinite(agent.costUsd) && agent.costUsd >= 0;
  function summarizeUsage(rows) {
    const usage = new Map();
    function record(id, agent) {
      if (!usage.has(id)) usage.set(id, null);
      if (!hasTokens(agent)) return;
      let entry = usage.get(id);
      if (!entry || agent.tokens > entry.tokens) {
        entry = { tokens: agent.tokens, costs: new Set() };
        usage.set(id, entry);
      }
      // Equally recent snapshots may disagree on the model. Never pick by row order.
      if (entry.tokens === agent.tokens && hasCost(agent)) entry.costs.add(agent.costUsd);
    }
    for (const project of rows) {
      record(project.thread?.toLowerCase() || project, project);
      for (const agent of list(project.agents)) {
        // Canonical agent paths are local to a parent. Thread UUIDs are global.
        const id = agent.id.startsWith("/") ? project.id + ":" + agent.id : agent.id.toLowerCase();
        record(id, agent);
      }
    }
    let sum = 0, missing = 0, priced = 0, cost = 0;
    for (const entry of usage.values()) {
      if (!entry) {
        missing++;
        continue;
      }
      sum += entry.tokens;
      if (entry.costs.size === 1) {
        cost += entry.costs.values().next().value;
        priced++;
      }
    }
    return { sum, missing, known: usage.size - missing, cost: priced ? cost : null, partial: priced > 0 && priced < usage.size };
  }
  if (typeof document === "undefined" && typeof module !== "undefined" && module.exports) {
    module.exports = { summarizeUsage };
    return;
  }

  const agentStates = ["running", "blocked", "failed", "pending", "unknown", "cancelled", "completed"];
  const states = new Set([...agentStates, "idle", "passed", "reused", "stale"]);
  const state = (value) => states.has(value) ? value : "pending";
  const label = (value) => {
    if (value === "observed") return "Log observed · awaiting report";
    const s = state(value);
    return s.charAt(0).toUpperCase() + s.slice(1);
  };
  const done = (value) => value === "passed" || value === "reused";
  const date = (value) => {
    const ms = typeof value === "string" ? Date.parse(value) : NaN;
    return Number.isFinite(ms) ? new Date(ms).toLocaleString() : "—";
  };
  const steps = (project) => list(project.objectives).flatMap((objective) => list(objective.steps));
  const progress = (items) => {
    const count = items.filter((item) => done(state(item.status))).length;
    return { count, total: items.length, percent: items.length ? Math.round(count * 100 / items.length) : 0 };
  };
  const status = (items) => {
    const values = items.map((item) => state(item.status));
    for (const s of ["failed", "blocked", "running", "stale"]) if (values.includes(s)) return s;
    if (values.length && values.every(done)) return "passed";
    return "pending";
  };
  const badge = (value) => {
    const node = el("span", "status-badge", label(value));
    node.dataset.status = state(value);
    return node;
  };
  const bar = (value, name) => {
    const node = el("div", "progress-track");
    node.setAttribute("role", "progressbar");
    node.setAttribute("aria-label", name);
    node.setAttribute("aria-valuemin", "0");
    node.setAttribute("aria-valuemax", "100");
    node.setAttribute("aria-valuenow", String(value.percent));
    const fill = el("div", "progress-fill");
    fill.style.width = value.percent + "%";
    node.append(fill);
    return node;
  };
  const threadLink = (project) => {
    if (typeof project.thread !== "string" || !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(project.thread)) return null;
    const link = el("a", "thread-link", "Open Codex thread ↗");
    link.href = "codex://threads/" + project.thread;
    return link;
  };
  const tabs = byId("project-tabs");
  const view = byId("view");
  let projects = [];
  let selected = "";
  let snapshotKey = "";
  let lastSuccess = null;
  let failures = 0;
  let busy = false;

  function hashId() {
    try { return decodeURIComponent(location.hash.slice(1)); }
    catch (_) { return ""; }
  }
  function select(id, navigate) {
    selected = projects.some((p) => p.id === id) ? id : "";
    if (navigate) history.pushState(null, "", selected ? "#" + encodeURIComponent(selected) : location.pathname + location.search);
    render();
  }
  function renderTabs() {
    const entries = [{ id: "", title: "Overview" }].concat(projects);
    const existing = new Map(Array.from(tabs.children).map((node) => [node.dataset.project, node]));
    const nodes = entries.map((project) => {
      let button = existing.get(project.id);
      if (!button) {
        button = el("button", "project-tab");
        button.type = "button";
        button.dataset.project = project.id;
        button.addEventListener("click", () => select(project.id, true));
      }
      button.textContent = project.title;
      button.setAttribute("aria-current", selected === project.id ? "page" : "false");
      return button;
    });
    if (nodes.length !== tabs.children.length || nodes.some((n, i) => tabs.children[i] !== n)) tabs.replaceChildren(...nodes);
  }
  function field(name, value) {
    const row = el("div", "project-field");
    row.append(el("dt", "", name), el("dd", "", value || "—"));
    return row;
  }
  function milestoneStatus(project) {
    return status(steps(project));
  }
  function referenceName(project, agent) {
    const name = agent ? agent.name : project.title;
    const title = el("strong", "", name);
    if (!project.thread || (agent && !agent.id)) return title;
    let ref = project.title + " (thread: " + project.thread + ")";
    if (agent) ref += " → " + agent.name + " (agent: " + agent.id + ")";
    const button = el("button", "copy-ref");
    button.type = "button";
    const label = "Copy reference for " + name;
    button.title = label;
    button.setAttribute("aria-label", label);
    let reset;
    button.addEventListener("click", async event => {
      event.preventDefault();
      event.stopPropagation();
      try {
        await navigator.clipboard.writeText(ref);
      } catch {
        const dialog = el("dialog", "manual-copy");
        const input = el("input");
        input.readOnly = true;
        input.value = ref;
        input.setAttribute("aria-label", label);
        const close = el("button", "", "Close");
        close.onclick = () => dialog.close();
        dialog.append(el("p", "", "Copy the selected reference with Ctrl+C."), input, close);
        dialog.onclose = () => dialog.remove();
        document.body.append(dialog);
        dialog.showModal();
        input.select();
        return;
      }
      clearTimeout(reset);
      button.textContent = "✓";
      button.title = "Copied";
      button.setAttribute("aria-label", "Copied " + name);
      reset = setTimeout(() => {
        button.textContent = "";
        button.title = label;
        button.setAttribute("aria-label", label);
      }, 1500);
    });
    title.append(button);
    return title;
  }
  const showAllAgents = new Set();
  function agentSwitch(key, title, onChange) {
    const toggle = el("button", "agent-filter", "Active only");
    toggle.type = "button";
    toggle.setAttribute("role", "switch");
    toggle.setAttribute("aria-label", "Active only · " + title);
    toggle.setAttribute("aria-checked", String(!showAllAgents.has(key)));
    toggle.addEventListener("click", () => {
      if (showAllAgents.has(key)) showAllAgents.delete(key);
      else showAllAgents.add(key);
      toggle.setAttribute("aria-checked", String(!showAllAgents.has(key)));
      onChange();
    });
    return toggle;
  }
  function agentList(project, agents) {
    const section = el("section", "agents");
    const header = el("div", "agents-heading");
    const running = agents.filter(a => a.status === "running").length;
    const toggle = agentSwitch(project.id, project.title, () => {
      filter();
      box.scrollTop = 0;
    });
    header.append(el("strong", "", "Subagents · " + running + " running"), toggle,
      el("span", "agents-updated", "Updated " + date(project.agentsUpdated)));
    const box = el("div", "agent-list");
    box.dataset.project = project.id;
    box.tabIndex = 0;
    box.setAttribute("role", "region");
    box.setAttribute("aria-label", project.title + " subagents");
    const inactive = [];
    const rank = agent => agentStates.indexOf(agent.status || "unknown");
    for (const agent of [...agents].sort((a, b) => rank(a) - rank(b))) {
      const record = el("details", "agent");
      if (agent.status !== "running") inactive.push(record);
      record.dataset.key = "agent:" + project.id + ":" + agent.id;
      const summary = el("summary");
      const name = referenceName(project, agent);
      if (agent.model || agent.effort) name.append(modelInfo(agent));
      if (agent.role) name.append(el("span", "row-task", " · " + agent.role));
      summary.append(name, badge(agent.status || "unknown"), el("span", "row-task", agent.task));
      const fields = el("dl", "project-fields");
      if (agent.assignment) fields.append(field("Assignment", agent.assignment));
      fields.append(field("Result", agent.result || "No result reported"));
      record.append(summary, fields);
      box.append(record);
    }
    const empty = el("p", "agent-empty", "No active subagents. Turn off Active only to see the full list.");
    box.append(empty);
    const filter = () => {
      const onlyActive = !showAllAgents.has(project.id);
      for (const record of inactive) record.hidden = onlyActive;
      empty.hidden = !onlyActive || running > 0;
    };
    filter();
    section.append(header, box);
    return section;
  }
  const models = ["gpt-6.3-astra", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6.1-terra",
    "gpt-6.1-sol", "gpt-6-astra", "gpt-6-sol", "gpt-6-luna", "gpt-5.6-luna"];
  const efforts = ["persistent", "ultra", "max", "xhigh", "high", "medium", "low", "minimal", "none"];
  function rank(order, value) {
    const index = order.indexOf((value || "").trim().toLowerCase());
    return index < 0 ? order.length : index;
  }
  function modelInfo(agent) {
    const info = el("span", "agent-model");
    const model = el("span", "model-name", agent.model || "Unknown model");
    model.dataset.family = (agent.model || "").toLowerCase().split("-").pop();
    info.append(model);
    if (agent.effort) {
      const effort = el("span", "model-effort", agent.effort);
      effort.dataset.level = agent.effort.toLowerCase();
      info.append(effort);
    }
    return info;
  }
  const tokenFormat = new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 });
  const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
  const costBasis = "Estimated API cost at Standard short-context rates for displayed models";
  function costLabel(amount) {
    if (amount == null) return "Cost —";
    return amount > 0 && amount < .01 ? "<$0.01" : "≈" + usd.format(amount);
  }
  function totalTokens(thread) {
    const { sum, missing, known, cost, partial } = summarizeUsage(thread ? [thread] : projects);
    const costText = costLabel(cost) + (partial ? " (partial)" : "");
    const amount = known || !missing ? tokenFormat.format(sum) : "—";
    const label = el("small", thread ? "thread-total" : "", amount + " tokens" + (missing ? " (partial)" : " total") + " · " + costText);
    const scope = thread ? "for this thread and all its subagents" : "across active and inactive agents";
    label.title = sum.toLocaleString() + " lifetime tokens " + scope +
      (missing ? " · " + missing + " unavailable" : "") + " · " + costBasis + " " + costText;
    label.setAttribute("aria-label", label.title);
    return label;
  }
  function activeRow(agent, status) {
    const row = el("div", "active-row");
    const known = hasTokens(agent);
    const tokens = el("span", "agent-tokens", known ? tokenFormat.format(agent.tokens) : "—");
    const cost = costLabel(known && hasCost(agent) ? agent.costUsd : null);
    tokens.append(el("small", "", cost));
    tokens.title = (known ? agent.tokens.toLocaleString() + " lifetime tokens" : "Token count unavailable") +
      " · " + costBasis + " " + cost;
    tokens.setAttribute("aria-label", tokens.title);
    row.append(el("span", "active-task", agent.task), modelInfo(agent), tokens);
    const running = status === "running";
    row.dataset.status = status || "unknown";
    const activity = running ? "Active" : status === "idle" ? "Inactive" : label(status || "unknown");
    row.firstChild.append(el("small", "agent-activity", " · " + activity));
    return row;
  }
  function overviewAgentList() {
    const showAll = showAllAgents.has("overview");
    const groups = [];
    let count = 0;
    const byStrength = (a, b) => rank(models, a.model) - rank(models, b.model)
      || rank(efforts, a.effort) - rank(efforts, b.effort) || a.task.localeCompare(b.task);
    for (const project of projects) {
      const running = project.threadStatus === "running";
      const agents = list(project.agents);
      const active = agents.filter(a => a.status === "running");
      if (!showAll && !running && !active.length) continue;
      count += Number(running) + active.length;
      const children = (showAll ? [...agents] : active).sort(byStrength);
      groups.push({ ...project, task: project.current || project.title, running, children });
    }
    groups.sort(byStrength);
    const tasks = el("ul", "agent-list");
    tasks.dataset.project = "overview";
    for (const group of groups) {
      const row = el("li");
      const title = el("strong", "", group.title);
      const total = totalTokens(group);
      if (group.running || showAll) {
        const task = group.title === group.task ? "" : " · " + group.task;
        const parent = activeRow({ ...group, task }, group.threadStatus);
        parent.firstChild.prepend(title, total);
        row.append(parent);
      } else {
        const context = el("div", "agent-empty");
        context.append(title, total, " · Subagents only");
        row.append(context);
      }
      if (group.children.length) {
        const children = el("ul");
        for (const agent of group.children) {
          const child = el("li");
          child.append(activeRow(agent, agent.status));
          children.append(child);
        }
        row.append(children);
      }
      tasks.append(row);
    }
    if (!groups.length) tasks.append(el("li", "agent-empty", showAll ? "No agents recorded." : "No agents running."));
    return { count, tasks };
  }
  function activeAgents() {
    const section = el("details", "active-agents panel");
    section.dataset.key = "active-agents";
    section.open = true;
    const heading = el("summary");
    const { count, tasks } = overviewAgentList();
    heading.append(el("strong", "", "Active agents"), el("span", "", count),
      totalTokens(), el("i", "chevron"));
    const toggle = agentSwitch("overview", "Overview", () => {
      section.lastElementChild.replaceWith(overviewAgentList().tasks);
    });
    section.append(heading, el("div", "cost-note", "API estimates · Standard short-context rates · Current models"), toggle, tasks);
    return section;
  }
  function overview() {
    const heading = el("section", "board-summary");
    const all = progress(projects.filter(p => p.mode !== "tracked").flatMap(steps));
    heading.append(el("h1", "", "Overview"), el("span", "", all.count + " of " + all.total + " steps"),
      el("strong", "", all.percent + "%"), bar(all, "Overall progress"));
    const grid = el("div", "project-list panel");
    for (const project of projects) {
      const disclosure = el("details", "project-disclosure");
      disclosure.dataset.key = "overview:" + project.id;
      const row = el("summary", "project-row");
      row.dataset.status = milestoneStatus(project);
      const p = progress(steps(project));
      const info = el("span", "row-info");
      const title = referenceName(project);
      title.append(totalTokens(project));
      if (project.thread) title.append(el("span", "thread-id", project.thread));
      info.append(title, el("span", "row-task", taskLabel(project, project.blocker || project.current)));
      const latest = project.runs[0];
      const agents = list(project.agents);
      const notes = [];
      if (project.blocker) notes.push("Blocker reported");
      if (["failed", "blocked", "stale"].includes(row.dataset.status)) {
        notes.push("Milestones · " + label(row.dataset.status));
      }
      if (project.integrated) notes.push("Passed in integration · " + project.reconciliations[0].scope);
      if (agents.length) notes.push(agents.filter(a => a.status === "completed").length + "/" + agents.length + " subagents done");
      for (const status of ["blocked", "failed"]) {
        const count = agents.filter(a => a.status === status).length;
        if (count) notes.push(count + " subagent" + (count === 1 ? " " : "s ") + status);
      }
      if (latest && !project.integrated) {
        const source = project.id === "integration" ? "Combined" : "Standalone";
        notes.push(source + " run · " + latest.task + " · " + label(latest.status));
      }
      if (notes.length) info.append(el("span", "row-checks", notes.join(" · ")));
      const meter = el("span", "row-meter");
      meter.append(el("span", "", p.count + "/" + p.total), bar(p, project.title + " progress"));
      row.append(info, badge(project.threadStatus || "unknown"), meter, el("span", "row-arrow", "›"));
      const fields = el("dl", "project-fields");
      if (project.blocker) fields.append(field("Task", project.current));
      fields.append(field("Milestones", label(row.dataset.status)), field("Blocker", project.blocker || "None recorded"),
        field("Next", project.next), field("Branch", project.branch),
        field("Revision", project.revision.slice(0, 10)), field("Updated", date(project.updated)));
      const actions = el("div", "row-actions");
      const open = el("a", "", "View details");
      open.href = "#" + encodeURIComponent(project.id);
      actions.append(open);
      const link = threadLink(project);
      if (link) actions.append(link);
      const extra = el("div", "row-extra");
      if (agents.length) extra.append(agentList(project, agents));
      extra.append(fields, actions);
      disclosure.append(row, extra);
      grid.append(disclosure);
    }
    if (!projects.length) grid.append(el("p", "empty-state", "No projects available yet."));
    return [heading, activeAgents(), grid];
  }
  function taskLabel(project, task = project.current) {
    return (project.mode === "tracked" ? "Monitor only · " : "") + (task || "No current task recorded");
  }
  function detail(project) {
    const heading = el("section", "project-overview");
    const intro = el("div");
    intro.append(el("h1", "", project.title), el("p", "project-note", taskLabel(project)));
    const branch = el("div", "branch");
    branch.textContent = [project.branch, project.revision].filter(Boolean).join(" · ") || "No branch recorded";
    intro.append(branch);
    const link = threadLink(project);
    if (link) intro.append(link);
    const p = progress(steps(project));
    const overall = el("div", "overall");
    const track = bar(p, "Overall progress");
    track.classList.add("overall-track");
    overall.append(el("div", "overall-percent", p.percent + "%"), track, el("div", "overall-fraction", p.count + " of " + p.total + " steps complete"));
    heading.append(intro, overall);
    const grid = el("div", "dashboard-grid");
    const objectives = el("section", "panel objectives-panel");
    const oh = el("div", "panel-header");
    oh.append(el("h2", "", "Objectives"));
    objectives.append(oh);
    for (const objective of list(project.objectives)) {
      const items = list(objective.steps);
      const s = status(items);
      const row = el("details", "objective-row");
      row.dataset.key = project.id + ":" + objective.id;
      row.open = true;
      row.dataset.state = s;
      const summary = el("summary", "objective-summary");
      const icon = el("span", "objective-icon");
      const body = el("span", "objective-body");
      body.append(el("span", "objective-title", objective.title), bar(progress(items), objective.title + " progress"));
      summary.append(icon, body, el("span", "objective-count", progress(items).count + "/" + items.length), el("span", "chevron"));
      const content = el("div", "objective-details");
      const checks = el("ul", "checklist");
      for (const step of items) {
        const item = el("li", "step-row");
        item.dataset.status = state(step.status);
        const result = step.integrated ? "Passed in integration" : label(step.status);
        item.append(el("span", "step-check"), el("span", "", step.title + " · " + result));
        if (step.note) item.append(el("span", "step-note", step.note));
        checks.append(item);
      }
      content.append(checks);
      row.append(summary, content);
      objectives.append(row);
    }
    const side = el("div", "side-column");
    const info = el("section", "panel");
    const ih = el("div", "panel-header");
    ih.append(el("h2", "", "Thread activity"), badge(project.threadStatus || "unknown"));
    const fields = el("dl", "project-fields card-body");
    fields.append(field("Milestones", label(milestoneStatus(project))), field("Blocker", project.blocker || "None recorded"), field("Next", project.next), field("Updated", date(project.updated)));
    info.append(ih, fields);
    side.append(info);
    const runs = el("section", "panel");
    const rh = el("div", "panel-header");
    rh.append(el("h2", "", "Verification"));
    runs.append(rh);
    const rb = el("div", "verification-body");
    for (const [i, record] of list(project.reconciliations).entries()) {
      const { original, combined, revision, candidate } = record.evidence;
      const active = i === 0 && project.integrated;
      const entry = el("div", "run-entry");
      const link = el("a", "", active ? "Passed in integration" : "Historical integration pass");
      link.href = "#integration";
      const failed = original.steps.filter(s => s.status === "failed").map(s => s.name).join(", ");
      entry.append(link, el("div", "", record.scope),
        el("div", "project-note", combined.task + " · " + combined.id + " · " + candidate.slice(0, 10)),
        el("div", "project-note", "Standalone failed · " + failed + " · " + original.id + " · " + revision.slice(0, 10)));
      if (active && project.creditedRelease) {
        entry.append(el("div", "project-note", "Reused by release · " + project.creditedRelease));
      }
      if (record.previous.note) entry.append(el("div", "project-note", "Previous note · " + record.previous.note));
      rb.append(entry);
    }
    for (const run of list(project.runs)) {
      const entry = el("details", "run-entry");
      entry.dataset.key = project.id + ":" + run.id;
      const summary = el("summary", "run-heading");
      summary.append(el("span", "", run.task + " · " + run.id), badge(run.status));
      const checks = el("ul", "checklist");
      for (const step of list(run.steps)) {
        const item = el("li", "step-row");
        item.append(el("span", "", step.name + " · " + label(step.status)));
        checks.append(item);
      }
      entry.append(summary, checks);
      rb.append(entry);
    }
    if (!list(project.runs).length) rb.append(el("p", "project-note", "No verification runs recorded."));
    runs.append(rb);
    side.append(runs);
    const activity = el("section", "panel activity-panel");
    const ah = el("div", "panel-header");
    ah.append(el("h2", "", "Activity"));
    const events = el("ol", "activity-list");
    for (const event of list(project.events)) {
      const item = el("li", "activity-item");
      item.append(el("time", "activity-time", date(event.at)), el("span", "activity-message", event.text));
      if (event.at) item.firstChild.dateTime = event.at;
      events.append(item);
    }
    if (!list(project.events).length) events.append(el("li", "project-note", "No activity recorded."));
    activity.append(ah, events);
    side.append(activity);
    grid.append(objectives, side);
    return [heading, grid];
  }
  function expandMedia(grid, expand) {
    const dialog = el("dialog", "media-dialog");
    const toolbar = el("div", "media-toolbar");
    const previous = el("button", "media-prev", "←");
    const next = el("button", "media-next", "→");
    previous.setAttribute("aria-label", "Previous artifact");
    next.setAttribute("aria-label", "Next artifact");
    const counter = el("span");
    counter.setAttribute("aria-live", "polite");
    const close = el("button", "media-close", "Close");
    toolbar.append(previous, counter, next, close);
    for (const button of [previous, next, close]) button.type = "button";
    close.addEventListener("click", () => dialog.close());
    const onBackdrop = event => {
      const rect = dialog.getBoundingClientRect();
      return event.target === dialog && (event.clientX < rect.left || event.clientX >= rect.right ||
        event.clientY < rect.top || event.clientY >= rect.bottom);
    };
    let startedOutside = false;
    dialog.addEventListener("pointerdown", event => { startedOutside = onBackdrop(event); });
    dialog.addEventListener("click", event => {
      if (startedOutside && onBackdrop(event)) dialog.close();
    });
    const title = el("p", "media-dialog-caption");
    dialog.append(toolbar, title);
    document.body.append(dialog);
    const cards = [...grid.querySelectorAll(".media-card")];
    let index = cards.indexOf(expand.closest(".media-card"));
    let media, inline;
    function restore() {
      if (!media) return;
      if (grid.contains(inline) && !inline.querySelector(".media-unavailable")) inline.prepend(media);
      else media.remove();
    }
    function show(direction) {
      if (media instanceof HTMLVideoElement) media.pause();
      restore();
      index = (index + direction + cards.length) % cards.length;
      const card = cards[index];
      media = card.querySelector("img, video, .media-unavailable");
      inline = media.parentNode;
      dialog.insertBefore(media, title);
      title.textContent = card.querySelector("figcaption strong").textContent;
      dialog.setAttribute("aria-label", title.textContent);
      counter.textContent = (index + 1) + " / " + cards.length;
    }
    function enableSwipes() {
      let swipe = null;
      dialog.addEventListener("touchstart", event => {
        swipe = null;
        if (event.touches.length !== 1 || event.target !== media || window.visualViewport?.scale > 1) return;
        const touch = event.touches[0];
        // Leave the native video controls and seek bar to the browser.
        if (media instanceof HTMLVideoElement && touch.clientY >= media.getBoundingClientRect().bottom - 80) return;
        swipe = touch;
      }, { passive: true });
      // Keep a downward swipe from scrolling the page or triggering pull-to-refresh.
      dialog.addEventListener("touchmove", event => {
        if (!swipe || event.touches.length !== 1 || window.visualViewport?.scale > 1) return;
        if (event.cancelable && event.touches[0].clientY > swipe.clientY) event.preventDefault();
      }, { passive: false });
      dialog.addEventListener("touchcancel", () => { swipe = null; });
      dialog.addEventListener("touchend", event => {
        const start = swipe;
        swipe = null;
        if (!start || event.touches.length || event.target !== media || window.visualViewport?.scale > 1) return;
        const end = event.changedTouches[0];
        const dx = end.clientX - start.clientX;
        const dy = end.clientY - start.clientY;
        const dismiss = dy >= 64 && dy > 1.5 * Math.abs(dx);
        const navigate = cards.length > 1 && Math.abs(dx) >= 48 && Math.abs(dx) >= 1.5 * Math.abs(dy);
        if (!dismiss && !navigate) return;
        if (event.cancelable) event.preventDefault();
        if (dismiss) dialog.close();
        else show(dx < 0 ? 1 : -1);
      }, { passive: false });
    }
    enableSwipes();
    if (cards.length > 1) {
      previous.onclick = () => show(-1);
      next.onclick = () => show(1);
      dialog.addEventListener("keydown", event => {
        if (event.target === media || event.altKey || event.ctrlKey || event.metaKey) return;
        if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
          event.preventDefault();
          show(event.key === "ArrowLeft" ? -1 : 1);
        }
      });
    } else {
      previous.hidden = next.hidden = counter.hidden = true;
    }
    show(0);
    dialog.addEventListener("close", () => {
      if (!inline.isConnected && media instanceof HTMLVideoElement) media.pause();
      restore();
      dialog.remove();
      if (expand.isConnected) expand.focus({ preventScroll: true });
    }, { once: true });
    dialog.showModal();
  }
  function mediaGallery(project) {
    const section = el("section", "panel media-gallery");
    const header = el("div", "panel-header");
    header.append(el("h2", "", "Visual evidence"));
    const items = list(project.media);
    header.append(el("span", "media-count", items.length + (items.length === 1 ? " attachment" : " attachments")));
    section.append(header);
    if (!items.length) {
      section.append(el("p", "media-empty", "No screenshots or videos attached yet."));
      return section;
    }
    const grid = el("div", "media-grid");
    for (const item of items) {
      if (!item || typeof item !== "object") continue;
      const figure = el("figure", "media-card");
      const preview = el("div", "media-preview");
      const caption = typeof item.caption === "string" && item.caption ? item.caption : "Visual evidence";
      const valid = typeof item.url === "string" && /^\/media\/[a-f0-9]{64}\.(png|jpg|webp|mp4|webm)$/.test(item.url);
      const unavailable = () => preview.replaceChildren(el("span", "media-unavailable", "Attachment unavailable"));
      if (valid && item.kind === "image") {
        const expand = el("button", "media-expand");
        expand.type = "button";
        expand.setAttribute("aria-label", "Expand image: " + caption);
        const image = el("img");
        image.alt = caption;
        image.loading = "lazy";
        image.addEventListener("error", unavailable, { once: true });
        image.src = item.url;
        expand.append(image);
        expand.addEventListener("click", () => expandMedia(grid, expand));
        preview.append(expand);
      } else if (valid && item.kind === "video") {
        const video = el("video");
        video.controls = true;
        video.muted = true;
        video.playsInline = true;
        video.preload = "metadata";
        video.setAttribute("aria-label", caption);
        video.addEventListener("error", unavailable, { once: true });
        video.src = item.url;
        const expand = el("button", "video-expand", "⤢ Expand");
        expand.type = "button";
        expand.setAttribute("aria-label", "Expand video: " + caption);
        expand.addEventListener("click", () => expandMedia(grid, expand));
        preview.append(video, expand);
      } else {
        unavailable();
      }
      const description = el("figcaption", "media-caption");
      description.append(el("strong", "", caption));
      const context = el("span", "media-context");
      context.dataset.revision = item.revision || "";
      context.dataset.date = date(item.at);
      description.append(context);
      figure.append(preview, description);
      grid.append(figure);
    }
    if (!grid.children.length) section.append(el("p", "media-empty", "Attachments unavailable."));
    else section.append(grid);
    return section;
  }

  let galleryProject = "";
  let galleryKey = "";
  let galleryNode = null;
  function render() {
    renderTabs();
    const project = projects.find((p) => p.id === selected);
    const key = JSON.stringify([selected, project || projects]);
    if (key === snapshotKey) return;
    snapshotKey = key;
    const opened = new Map(Array.from(view.querySelectorAll("details"), node => [node.dataset.key, node.open]));
    const offsets = new Map(Array.from(view.querySelectorAll(".agent-list"), node => [node.dataset.project, node.scrollTop]));
    if (galleryProject !== selected) document.querySelector(".media-dialog")?.close();
    if (project) {
      const [heading, grid] = detail(project);
      const mediaKey = JSON.stringify(list(project.media));
      if (galleryProject === project.id && galleryKey === mediaKey && galleryNode && galleryNode.isConnected) {
        view.firstElementChild.replaceWith(heading);
        view.lastElementChild.replaceWith(grid);
      } else {
        galleryProject = project.id;
        galleryKey = mediaKey;
        galleryNode = mediaGallery(project);
        view.replaceChildren(heading, galleryNode, grid);
      }
      for (const context of galleryNode.querySelectorAll(".media-context")) {
        const revision = context.dataset.revision;
        const prefix = project.revision && revision !== project.revision ? "Other revision " : "Revision ";
        context.textContent = (revision ? prefix + revision.slice(0, 10) : "Work in progress") + " · " + context.dataset.date;
      }
    } else {
      galleryProject = "";
      galleryKey = "";
      galleryNode = null;
      view.replaceChildren(...overview());
    }
    for (const node of view.querySelectorAll("details")) {
      if (opened.has(node.dataset.key)) node.open = opened.get(node.dataset.key);
    }
    for (const box of view.querySelectorAll(".agent-list")) box.scrollTop = offsets.get(box.dataset.project) || 0;
  }
  function connection() {
    const age = lastSuccess === null ? Infinity : Date.now() - lastSuccess;
    const kind = failures >= 3 || (lastSuccess === null && failures) ? "offline" : failures || age > 15000 || lastSuccess === null ? "stale" : "live";
    byId("connection-status").dataset.state = kind;
    byId("connection-label").textContent = kind.charAt(0).toUpperCase() + kind.slice(1);
    byId("sync-clock").textContent = lastSuccess === null ? "Waiting for sync" : "Last sync at " + new Date(lastSuccess).toLocaleTimeString();
  }
  async function poll() {
    if (busy) return;
    busy = true;
    try {
      const response = await fetch("/api/board", { cache: "no-store", signal: AbortSignal.timeout(8000) });
      if (!response.ok) throw new Error("Board unavailable");
      const board = await response.json();
      if (!Array.isArray(board.projects)) throw new Error("Invalid board");
      projects = board.projects.filter((p) => p && p.mode !== "removed" && typeof p.id === "string" && p.id);
      lastSuccess = Date.now();
      failures = 0;
      if (selected && !projects.some((p) => p.id === selected)) selected = "";
      render();
    } catch (_) {
      failures += 1;
      if (!lastSuccess) {
        view.replaceChildren(el("p", "empty-state", "Dashboard unavailable. Retrying automatically."));
      }
    } finally {
      busy = false;
      connection();
    }
  }
  byId("refresh-button").addEventListener("click", poll);
  window.addEventListener("popstate", () => select(hashId(), false));
  window.addEventListener("hashchange", () => select(hashId(), false));
  selected = hashId();
  render();
  poll();
  setInterval(poll, 3000);
  setInterval(connection, 3000);
})();
