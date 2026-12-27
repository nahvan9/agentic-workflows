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
  // Agent paths are local to their parent. Session UUIDs are global.
  const agentId = (project, agent) => agent.id.startsWith("/")
    ? project.id + ":" + agent.id : agent.id.toLowerCase();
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
        record(agentId(project, agent), agent);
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
  function activityGroups(scope, showAll) {
    const groups = [];
    const threads = new Set(scope.map(p => p.thread?.toLowerCase()).filter(Boolean));
    const seen = new Set();
    let count = 0;
    for (const project of scope) {
      // A manual status can represent a non-Codex session without a UUID.
      const thread = project.thread?.toLowerCase() || (project.threadStatus && project);
      const parent = !!thread && !seen.has(thread);
      if (parent) seen.add(thread);
      const running = parent && project.threadStatus === "running";
      const agents = list(project.agents).filter(agent => {
        const id = agentId(project, agent);
        if (threads.has(id) || seen.has(id)) return false;
        seen.add(id);
        return true;
      });
      const active = agents.filter(a => a.status === "running");
      count += Number(running) + active.length;
      const children = showAll ? agents : active;
      const showParent = showAll ? parent : running;
      if (!showParent && !children.length) continue;
      groups.push({ ...project, task: project.current || project.title, showParent, children });
    }
    return { groups, count, total: seen.size };
  }
  function dashboardBrand(rows) {
    const owners = rows.filter(row => row.id === "integration" || row.owner);
    const names = new Set(owners.map(owner => owner.projectName));
    const project = names.size > 1 ? "Multiple projects" : owners[0]?.projectName || "";
    const task = owners.length === 1 && owners[0].taskName || "Integration desk";
    const file = owners[0]?.projectIcon;
    const shared = names.size === 1 && owners.every(owner => owner.projectIcon === file);
    const icon = shared && /^[0-9a-f]{64}\.(svg|png|ico|jpg|webp)$/.test(file)
      ? "/media/" + file : "brand.svg";
    return { project, task, icon };
  }
  if (typeof document === "undefined" && typeof module !== "undefined" && module.exports) {
    module.exports = { summarizeUsage, dashboardBrand, activityGroups };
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
  let allProjects = [];
  let projects = [];
  let selected = "";
  let pendingPreview = false;
  let snapshotKey = "";
  let lastSuccess = null;
  let metricSyncedAt = null;
  let refreshPending = false;
  let failures = 0;
  let busy = false;
  let usageViews = null;
  let usageError = false;
  let usageBusy = false;
  let usageRefreshPending = false;
  let usageVersion = 0;
  let usageGroup = null;
  let pinnedPoint = null;
  let usagePoints = [];
  let modelSeries = new Map();
  let modelEntries = [];
  let modelRowNodes = new Map();
  const modelColors = new Map([["gpt-6.3-astra", "#cbb3ff"], ["gpt-6-luna", "#18d6b3"], ["gpt-6.2-sol", "#ffcc72"]]);
  const palette = ["#76c7ff", "#f68ebd", "#a9d96b", "#ff967e", "#75a7ff", "#dbd173", "#8de1a6", "#e8a7e5", "#c6cde0"];
  function modelColor(name) {
    if (modelColors.has(name)) return modelColors.get(name);
    const used = new Set(modelColors.values());
    let hash = 0;
    for (const char of name) hash = (Math.imul(hash, 31) + char.codePointAt(0)) >>> 0;
    let color = "";
    for (let i = 0; i < palette.length; i++) {
      const candidate = palette[(hash + i) % palette.length];
      if (!used.has(candidate)) { color = candidate; break; }
    }
    if (!color) {
      let hue = (hash * 137.508) % 360;
      color = "hsl(" + hue + " 70% 68%)";
      while (used.has(color)) {
        hue = (hue + 137.508) % 360;
        color = "hsl(" + hue + " 70% 68%)";
      }
    }
    modelColors.set(name, color);
    return color;
  }
  const usageHost = el("div", "usage-host");
  const numberFormat = new Intl.NumberFormat("en-US");
  const percentFormat = new Intl.NumberFormat(undefined, { style: "percent", minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const compactNumber = new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 });
  const localTime = value => new Date(value).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "medium" });
  const svgElement = (tag, attributes) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, String(value));
    return node;
  };
  const usagePanel = el("section", "panel usage-panel");
  const usageHeader = el("div", "panel-header");
  usageHeader.append(el("h2", "", "Token usage since integration began"));
  const usageBody = el("div", "usage-body");
  const usagePeriod = el("p", "usage-period");
  const usageNotice = el("p", "usage-notice");
  usageNotice.setAttribute("role", "status");
  const usageCharts = el("div", "usage-charts");
  const trend = el("section", "usage-trend");
  trend.append(el("h3", "", "Cumulative tokens"));
  const inspection = el("div", "usage-inspection");
  const inspectionCount = el("strong");
  const inspectionCost = el("span", "usage-total-cost");
  const inspectionDate = el("span");
  const followLatest = el("button", "usage-follow", "Follow latest");
  followLatest.type = "button";
  followLatest.hidden = true;
  inspection.append(inspectionCount, inspectionCost, inspectionDate, followLatest);
  const chart = el("div", "usage-chart");
  const yAxis = el("div", "usage-y-axis");
  yAxis.setAttribute("aria-hidden", "true");
  const yLabels = [el("span"), el("span"), el("span")];
  yAxis.append(...yLabels);
  const plot = el("div", "usage-plot");
  plot.tabIndex = 0;
  plot.setAttribute("role", "slider");
  plot.setAttribute("aria-label", "Inspect cumulative token samples");
  const drawing = svgElement("svg", { viewBox: "0 0 640 160", preserveAspectRatio: "none", "aria-hidden": "true" });
  for (const y of [8, 80, 152]) drawing.append(svgElement("line", { x1: 4, y1: y, x2: 636, y2: y, class: "usage-gridline" }));
  const area = svgElement("path", { class: "usage-area" });
  const modelLines = svgElement("g", { class: "usage-model-lines" });
  const line = svgElement("path", { class: "usage-line" });
  const cursor = svgElement("line", { class: "usage-cursor", y1: 8, y2: 152 });
  const modelDots = svgElement("g", { class: "usage-model-dots" });
  const dot = svgElement("circle", { class: "usage-dot", r: 4 });
  drawing.append(area, modelLines, line, cursor, modelDots, dot);
  plot.append(drawing);
  const xAxis = el("div", "usage-x-axis");
  xAxis.setAttribute("aria-hidden", "true");
  const xLabels = [el("span"), el("span"), el("span")];
  xAxis.append(...xLabels);
  chart.append(yAxis, plot, xAxis);
  const legend = el("div", "usage-legend");
  const totalLegend = el("span", "usage-total-legend", "Total");
  const modelLegend = el("span", "", "Model lines match the bars");
  legend.append(totalLegend, modelLegend);
  const hint = el("p", "usage-hint", "Move, tap or use the arrow keys to inspect recorded samples.");
  trend.append(inspection, chart, legend, hint);
  const breakdown = el("section", "usage-breakdown");
  breakdown.append(el("h3", "", "Tokens by model"));
  const modelScopeNote = el("p", "usage-model-note");
  const modelRows = el("div", "usage-models");
  breakdown.append(modelScopeNote, modelRows);
  usageCharts.append(trend, breakdown);
  usageBody.append(usagePeriod, usageNotice, usageCharts,
    el("p", "usage-hint", "Estimated USD at Standard short-context rates for recorded models. Partial estimates include only priced tokens."),
    el("p", "usage-hint", "Distinct threads counted once. Tracked threads are excluded. Agent totals elsewhere are lifetime usage."));
  usagePanel.append(usageHeader, usageBody);
  usageHost.append(usagePanel);
  let plotDomain = [0, 1, 1];
  let usagePaintKey = "";
  function pointPosition(point) {
    const [start, end, ceiling] = plotDomain;
    return [4 + 632 * (point[0] - start) / (end - start || 1), 152 - 144 * point[1] / ceiling];
  }
  function prepareModels(data, samples) {
    const latest = new Map(Object.entries(data.models || {}).filter(([, n]) => Number.isFinite(n) && n >= 0));
    const history = new Map(Object.entries(data.modelPoints || {}));
    const costs = new Map(Object.entries(data.modelCostPoints || {}));
    const rawLength = list(data.points).length;
    const complete = samples.length > 0 && history.size > 0 && [...latest.keys()].every(name => history.has(name))
      && [...history.values()].every(values => Array.isArray(values) && values.length === rawLength
        && values.every(n => Number.isFinite(n) && n >= 0));
    modelSeries = new Map();
    modelLines.replaceChildren();
    modelDots.replaceChildren();
    if (complete) {
      for (const [name, values] of history) {
        const prices = list(costs.get(name));
        modelSeries.set(name, {
          values: samples.map(s => values[s.index]),
          costs: prices.length === rawLength ? samples.map(s => prices[s.index]) : []
        });
      }
    }
    const names = new Set([...latest.keys(), ...(complete ? history.keys() : [])]);
    modelEntries = [...names].map(name => ({
      name, latest: latest.get(name) ?? (modelSeries.get(name)?.values.at(-1) || 0)
    })).sort((a, b) => b.latest - a.latest || a.name.localeCompare(b.name));
    modelScopeNote.textContent = complete ? "At the inspected sample" : "Latest totals · model history unavailable";
    modelLegend.hidden = !complete;
    modelRowNodes = new Map();
    const rows = modelEntries.map(({ name }) => {
      const row = el("div", "usage-model");
      row.style.setProperty("--model-color", modelColor(name));
      const label = el("div", "usage-model-label");
      const title = el("strong", "usage-model-name", name);
      const cost = el("strong", "usage-model-cost");
      const value = el("div", "usage-model-value");
      const share = el("strong");
      const count = el("span");
      value.append(count, share);
      label.append(title, cost);
      const track = el("div", "usage-model-track");
      const fill = el("div", "usage-model-fill");
      track.append(fill);
      row.append(label, value, track);
      modelRowNodes.set(name, { share, count, cost, fill });
      return row;
    });
    modelRows.replaceChildren(...(rows.length ? rows : [el("p", "usage-hint", "No model breakdown available.")]));
    if (!samples.length) updateModelShares(null);
  }
  function drawModels() {
    for (const [name, series] of modelSeries) {
      const path = series.values.map((value, index) => {
        const [x, y] = pointPosition([usagePoints[index][0], value]);
        return (index ? "L" : "M") + x + " " + y;
      }).join(" ");
      const color = modelColor(name);
      modelLines.append(svgElement("path", { class: "usage-model-line", d: path, stroke: color }));
      series.dot = svgElement("circle", { class: "usage-series-dot", r: 3, fill: color });
      modelDots.append(series.dot);
    }
  }
  function updateModelShares(index) {
    const counts = modelEntries.map(({ name, latest }) => modelSeries.get(name)?.values[index] ?? latest);
    const total = counts.reduce((sum, n) => sum + n, 0);
    let priced = 0, amount = 0;
    modelEntries.forEach(({ name }, i) => {
      const nodes = modelRowNodes.get(name);
      const share = total ? counts[i] / total : 0;
      nodes.share.textContent = percentFormat.format(share);
      nodes.count.textContent = numberFormat.format(counts[i]) + " tokens";
      const [covered, cost] = list(modelSeries.get(name)?.costs[index]);
      if (Number.isSafeInteger(covered) && covered > 0 && covered <= counts[i] && Number.isFinite(cost) && cost > 0) {
        priced += covered;
        amount += cost;
        nodes.cost.textContent = costLabel(cost) + (covered < counts[i] ? " (partial)" : "");
      } else {
        nodes.cost.textContent = costLabel(null);
      }
      nodes.fill.style.width = (100 * share) + "%";
    });
    const partial = usageViews.get(usageGroup).partial || priced < usagePoints[index]?.[1];
    inspectionCost.textContent = priced ? costLabel(amount) + (partial ? " (partial)" : "") : costLabel(null);
  }
  function inspectPoint(index, input) {
    if (!usagePoints.length) return;
    index = Math.max(0, Math.min(usagePoints.length - 1, index));
    const point = usagePoints[index];
    if (input) pinnedPoint = { time: point[0], input };
    followLatest.hidden = !pinnedPoint || pinnedPoint.input === "mouse";
    const [x, y] = pointPosition(point);
    cursor.setAttribute("x1", String(x));
    cursor.setAttribute("x2", String(x));
    dot.setAttribute("cx", String(x));
    dot.setAttribute("cy", String(y));
    for (const series of modelSeries.values()) {
      const [mx, my] = pointPosition([point[0], series.values[index]]);
      series.dot.setAttribute("cx", String(mx));
      series.dot.setAttribute("cy", String(my));
    }
    updateModelShares(index);
    inspectionCount.textContent = numberFormat.format(point[1]) + " tokens";
    inspectionDate.textContent = (pinnedPoint ? "Pinned · " : "Latest · ") + localTime(point[0]);
    plot.setAttribute("aria-valuemin", "0");
    plot.setAttribute("aria-valuemax", String(usagePoints.length - 1));
    plot.setAttribute("aria-valuenow", String(index));
    plot.setAttribute("aria-valuetext", inspectionCount.textContent + " at " + localTime(point[0])
      + ", " + (inspectionCost.textContent === "Cost —" ? "cost unavailable" : "estimated cost " + inspectionCost.textContent));
  }
  function nearestPoint(time) {
    let low = 0, high = usagePoints.length - 1;
    while (low < high) {
      const middle = Math.floor((low + high) / 2);
      if (usagePoints[middle][0] < time) low = middle + 1;
      else high = middle;
    }
    return low > 0 && time - usagePoints[low - 1][0] < usagePoints[low][0] - time ? low - 1 : low;
  }
  function pointFromPointer(event) {
    if (!usagePoints.length) return;
    const rect = plot.getBoundingClientRect();
    if (!rect.width) return;
    const x = 640 * (event.clientX - rect.left) / rect.width;
    const fraction = Math.max(0, Math.min(1, (x - 4) / 632));
    inspectPoint(nearestPoint(plotDomain[0] + fraction * (plotDomain[1] - plotDomain[0])), event.pointerType);
  }
  function resumeLatest() {
    pinnedPoint = null;
    inspectPoint(usagePoints.length - 1);
  }
  plot.addEventListener("pointerdown", pointFromPointer);
  plot.addEventListener("pointermove", event => {
    if (event.pointerType === "mouse" || event.buttons) pointFromPointer(event);
  });
  plot.addEventListener("pointerleave", event => {
    if (event.pointerType === "mouse" && pinnedPoint?.input === "mouse") resumeLatest();
  });
  plot.addEventListener("keydown", event => {
    if (!usagePoints.length || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const index = Number(plot.getAttribute("aria-valuenow")) || 0;
    inspectPoint(event.key === "Home" ? 0 : event.key === "End" ? usagePoints.length - 1
      : index + (event.key === "ArrowLeft" ? -1 : 1), "keyboard");
  });
  followLatest.addEventListener("click", () => {
    resumeLatest();
    plot.focus({ preventScroll: true });
  });
  function ceilingFor(value) {
    if (value <= 1) return 1;
    const power = Math.pow(10, Math.floor(Math.log10(value)));
    return Math.ceil(value / power) * power;
  }
  function updateUsagePanel() {
    const group = isGrouped() && selected ? selected : "";
    if (usageGroup !== group) {
      usageGroup = group;
      pinnedPoint = null;
      usagePaintKey = "";
    }
    const data = usageViews?.get(group);
    const key = group + ":" + usageVersion;
    if (key === usagePaintKey) return;
    usagePaintKey = key;
    usageCharts.hidden = !data;
    usagePeriod.hidden = !data;
    usageNotice.hidden = false;
    if (!data) {
      usagePoints = [];
      usageNotice.textContent = usageError ? "Usage history is unavailable. Retrying automatically."
        : usageViews ? "No usage history has been recorded for this view." : "Loading usage history…";
      return;
    }
    const samples = list(data.points).map((point, index) => ({ point, index }))
      .filter(({ point: p }) => Array.isArray(p) && Number.isFinite(p[0]) && Number.isFinite(p[1]) && p[1] >= 0)
      .sort((a, b) => a.point[0] - b.point[0]);
    const points = samples.map(s => s.point);
    usagePoints = points;
    prepareModels(data, samples);
    const start = Number.isFinite(data.start) ? data.start : points[0]?.[0];
    const end = Number.isFinite(data.end) ? data.end : points[points.length - 1]?.[0];
    usagePeriod.textContent = Number.isFinite(start) && Number.isFinite(end)
      ? "Local time · " + localTime(start) + " – " + localTime(end) : "Period unavailable";
    const notices = [];
    if (data.estimatedStart) notices.push("Start time estimated");
    if (data.partial) notices.push("Partial usage");
    if (data.missing) notices.push(numberFormat.format(data.missing)
      + (data.missing === 1 ? " session unavailable" : " sessions unavailable"));
    if (usageError) notices.push("Refresh failed · showing last available data");
    if (!points.length) notices.push("No time samples available");
    usageNotice.textContent = notices.join(" · ");
    usageNotice.hidden = !notices.length;
    trend.hidden = !points.length;
    if (points.length) {
      const first = Math.min(Number.isFinite(start) ? start : points[0][0], points[0][0]);
      const last = Math.max(Number.isFinite(end) ? end : points[points.length - 1][0], points[points.length - 1][0]);
      const ceiling = ceilingFor(points.reduce((max, p) => Math.max(max, p[1]), 0));
      plotDomain = [first, Math.max(first + 1, last), ceiling];
      const coordinates = points.map(point => pointPosition(point));
      const path = coordinates.map(([x, y], i) => (i ? "L" : "M") + x + " " + y).join(" ");
      line.setAttribute("d", path);
      area.setAttribute("d", path + " L" + coordinates[coordinates.length - 1][0] + " 152 L" + coordinates[0][0] + " 152 Z");
      drawModels();
      [ceiling, ceiling / 2, 0].forEach((n, i) => {
        yLabels[i].textContent = compactNumber.format(n);
        yLabels[i].title = numberFormat.format(n) + " tokens";
      });
      const sameDay = new Date(first).toDateString() === new Date(last).toDateString();
      const tick = new Intl.DateTimeFormat(undefined, sameDay
        ? { hour: "numeric", minute: "2-digit", ...(last - first < 300000 ? { second: "2-digit" } : {}) }
        : { month: "short", day: "numeric" });
      [first, first + (last - first) / 2, last].forEach((t, i) => { xLabels[i].textContent = last === first && i ? "" : tick.format(t); });
      inspectPoint(pinnedPoint ? nearestPoint(pinnedPoint.time) : points.length - 1);
    }
  }

  function readRoute() {
    try {
      const hash = decodeURIComponent(location.hash.slice(1));
      const preview = hash.endsWith("/previews");
      return { id: preview ? hash.slice(0, -9) : hash, preview };
    } catch (_) { return { id: "", preview: false }; }
  }
  const isGrouped = () => allProjects.some(p => p.group && p.owner);
  function select(id, navigate, preview = false) {
    selected = allProjects.some(p => p.id === id || (p.group && p.group === id)) ? id : "";
    pendingPreview = preview && allProjects.some(p => p.id === selected);
    if (!pendingPreview) window.scrollTo(0, 0);
    if (navigate) history.pushState(null, "", selected ? "#" + encodeURIComponent(selected) : location.pathname + location.search);
    render();
    revealPreview();
  }
  function revealPreview() {
    if (!pendingPreview) return;
    const gallery = view.querySelector(".media-gallery");
    if (gallery && galleryProject === selected) {
      pendingPreview = false;
      gallery.scrollIntoView({ block: "start" });
    }
  }
  function renderTabs() {
    const grouped = isGrouped();
    tabs.classList.toggle("grouped-tabs", grouped);
    const entries = grouped
      ? [{ id: "", title: "Combined" }, ...allProjects.filter(p => p.owner).map(p => ({ id: p.group, title: p.groupTitle }))]
      : [{ id: "", title: "Overview" }, ...allProjects];
    const tab = grouped ? allProjects.find(p => p.id === selected)?.group || selected : selected;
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
      button.setAttribute("aria-current", tab === project.id ? "page" : "false");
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
  function activityCount(active, total) {
    const ratio = el("span", "agent-count");
    ratio.title = active + " active out of " + total + " sessions";
    ratio.setAttribute("role", "img");
    ratio.setAttribute("aria-label", ratio.title);
    ratio.append(el("span", "count-active", active), " / ", el("span", "count-total", total));
    return ratio;
  }
  function agentList(project, agents) {
    const section = el("section", "agents");
    const header = el("div", "agents-heading");
    const running = agents.filter(a => a.status === "running").length;
    const toggle = agentSwitch(project.id, project.title, () => {
      filter();
      box.scrollTop = 0;
    });
    const title = el("strong", "", "Subagents · Active ");
    title.append(activityCount(running, agents.length));
    header.append(title, toggle,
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
  function totalTokens(thread, scope = projects) {
    const { sum, missing, known, cost, partial } = summarizeUsage(thread ? [thread] : scope);
    const costText = costLabel(cost) + (partial ? " (partial)" : "");
    const amount = known || !missing ? tokenFormat.format(sum) : "—";
    const label = el("small", thread ? "thread-total" : "", amount + " tokens" + (missing ? " (partial)" : " total") + " · " + costText);
    const scopeDescription = thread ? "for this thread and all its subagents" : "across active and inactive agents";
    label.title = sum.toLocaleString() + " lifetime tokens " + scopeDescription +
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
  function overviewAgentList(scope, key) {
    const showAll = showAllAgents.has(key);
    const { groups, count, total } = activityGroups(scope, showAll);
    const byStrength = (a, b) => rank(models, a.model) - rank(models, b.model)
      || rank(efforts, a.effort) - rank(efforts, b.effort) || a.task.localeCompare(b.task);
    for (const group of groups) group.children.sort(byStrength);
    groups.sort(byStrength);
    const tasks = el("ul", "agent-list");
    tasks.dataset.project = key;
    for (const group of groups) {
      const row = el("li");
      const title = el("strong", "", group.title);
      const total = totalTokens(group);
      if (group.showParent) {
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
    return { count, total, tasks };
  }
  function activeAgents(scope, key = "overview", title = "Overview") {
    const section = el("details", "active-agents panel");
    section.dataset.key = "active-agents:" + key;
    section.open = !isGrouped();
    const heading = el("summary");
    const { count, total, tasks } = overviewAgentList(scope, key);
    heading.append(el("strong", "", isGrouped() && title !== "Combined" ? title + " · Active" : "Active"), activityCount(count, total),
      totalTokens(null, scope), el("i", "chevron"));
    const toggle = agentSwitch(key, title, () => {
      section.lastElementChild.replaceWith(overviewAgentList(scope, key).tasks);
    });
    section.append(heading, el("div", "cost-note", "API estimates · Standard short-context rates · Current models"), toggle, tasks);
    return section;
  }
  function summaries() {
    const deck = el("section", "owner-summaries");
    for (const owner of projects.filter(p => p.owner)) {
      const members = projects.filter(p => p.group === owner.group && p.mode !== "tracked");
      const rollup = progress(members.flatMap(steps));
      const link = el("a", "owner-summary");
      link.href = "#" + encodeURIComponent(selected ? owner.id : owner.group);
      const title = el("div", "owner-heading");
      title.append(el("strong", "", selected ? "Integration owner" : owner.groupTitle), badge(owner.threadStatus));
      const numbers = el("div", "owner-numbers");
      const previews = members.reduce((sum, p) => sum + list(p.media).length, 0);
      const features = members.filter(p => p !== owner && list(p.objectives)[0]?.id !== "plan").length;
      const issues = members.filter(p => p.blocker || ["failed", "blocked", "stale"].includes(milestoneStatus(p))).length;
      numbers.append(el("b", "", rollup.count + " of " + rollup.total + " steps"), el("span", "", rollup.percent + "%"));
      link.append(title, numbers, bar(rollup, owner.groupTitle + " steps"),
        el("p", "", owner.blocker || owner.current || "No current task recorded"),
        el("small", "", [features + " features",
          previews + (previews === 1 ? " preview" : " previews"), issues ? issues + " need attention" : "",
          selected ? "Owner details ›" : "View group ›"].filter(Boolean).join(" · ")));
      deck.append(link);
    }
    return deck;
  }
  function overview() {
    const heading = el("section", "board-summary");
    const all = progress(projects.filter(p => p.mode !== "tracked").flatMap(steps));
    const grouped = isGrouped();
    const title = grouped ? (selected ? projects[0].groupTitle : "Combined progress") : "Overview";
    heading.append(el("h1", "", title), el("span", "", all.count + " of " + all.total + " steps"),
      el("strong", "", all.percent + "%"), bar(all, "Overall progress"));
    const grid = el("div", "project-list panel");
    for (const project of projects) {
      if (grouped && project.owner && !selected) {
        const header = el("a", "group-link", project.groupTitle + " ›");
        header.href = "#" + encodeURIComponent(project.group);
        grid.append(header);
      }
      const disclosure = el("details", "project-disclosure");
      disclosure.dataset.key = "overview:" + project.id;
      const row = el("summary", "project-row");
      row.dataset.status = milestoneStatus(project);
      const p = progress(steps(project));
      const info = el("span", "row-info");
      const title = referenceName(project);
      title.append(totalTokens(project));
      const previews = list(project.media).length;
      if (previews) {
        const preview = el("a", "evidence", previews + (previews === 1 ? " preview" : " previews"));
        preview.href = "#" + encodeURIComponent(project.id) + "/previews";
        title.append(preview);
      }
      if (project.thread) title.append(el("span", "thread-id", project.thread));
      info.append(title, el("span", "row-task", taskLabel(project, project.blocker || project.current)));
      const latest = list(project.runs)[0];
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
        const source = project.owner || project.id === "integration" ? "Combined" : "Standalone";
        notes.push(source + " run · " + latest.task + " · " + label(latest.status));
      }
      if (notes.length) info.append(el("span", "row-checks", notes.join(" · ")));
      const meter = el("span", "row-meter");
      if (grouped && project.mode === "tracked") meter.append(el("span", "", "Monitor only"));
      else meter.append(el("span", "", p.count + "/" + p.total), bar(p, project.title + " progress"));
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
    if (!grouped) return [heading, usageHost, activeAgents(projects), grid];
    const agents = selected
      ? activeAgents(projects, "overview:" + selected, projects[0].groupTitle)
      : activeAgents(projects, "overview", "Combined");
    return [heading, summaries(), usageHost, agents, grid];
  }
  function taskLabel(project, task = project.current) {
    return (project.mode === "tracked" ? "Monitor only · " : "") + (task || "No current task recorded");
  }
  function detail(project) {
    const heading = el("section", "project-overview");
    const intro = el("div");
    if (project.group) {
      const back = el("a", "evidence detail-back", "‹ " + project.groupTitle + " overview");
      back.href = "#" + encodeURIComponent(project.group);
      intro.append(back);
    }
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
      const owner = allProjects.find(p => p.group && p.group === project.group && p.owner);
      link.href = "#" + encodeURIComponent(owner ? owner.id : "integration");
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
      const metrics = [];
      if (Number.isFinite(run.elapsedSeconds)) metrics.push(run.elapsedSeconds + "s elapsed");
      if (Number.isFinite(run.waitSeconds)) metrics.push(run.waitSeconds + "s queue wait");
      if (run.execution) metrics.push(run.execution);
      for (const step of list(run.steps)) {
        const item = el("li", "step-row");
        item.append(el("span", "", step.name + " · " + label(step.status)
          + (Number.isFinite(step.seconds) ? " · " + step.seconds + "s" : "")));
        checks.append(item);
      }
      for (const suite of list(run.testCounts)) {
        metrics.push(suite.name + " · " + suite.passed + "/" + suite.total + " passed"
          + (suite.failed ? " · " + suite.failed + " failed" : "")
          + (suite.skipped ? " · " + suite.skipped + " skipped" : ""));
      }
      entry.append(summary);
      if (metrics.length) entry.append(el("p", "project-note", metrics.join(" · ")));
      entry.append(checks);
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
  let requestedIcon = "brand.svg";
  function showIcon(src) {
    const logo = byId("project-icon");
    logo.onerror = src === "brand.svg" ? null : () => showIcon("brand.svg");
    logo.src = byId("project-favicon").href = src;
  }
  function renderTitle() {
    const { project, task, icon } = dashboardBrand(projects);
    if (icon !== requestedIcon) {
      requestedIcon = icon;
      showIcon(icon);
    }
    for (const [id, name] of [["project-name", project], ["task-name", task]]) {
      const node = byId(id);
      if (node.textContent !== name) node.textContent = node.title = name;
    }
    const title = project ? project + " | " + task : task;
    if (document.title !== title) document.title = title;
  }
  function render() {
    const scope = allProjects.find(p => p.id === selected)?.group || selected;
    if (isGrouped()) {
      const owners = allProjects.filter(p => p.owner && (!scope || p.group === scope));
      projects = owners.flatMap(owner => [owner, ...allProjects.filter(p => p.group === owner.group && p !== owner)]);
    } else {
      projects = allProjects;
    }
    renderTitle();
    renderTabs();
    const project = projects.find((p) => p.id === selected);
    const key = JSON.stringify([selected, project || projects]);
    if (key === snapshotKey) return;
    snapshotKey = key;
    const scroll = [window.scrollX, window.scrollY];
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
      const nodes = overview();
      if (usageHost.parentNode === view) {
        for (const child of Array.from(view.children)) if (child !== usageHost) child.remove();
        const index = nodes.indexOf(usageHost);
        usageHost.before(...nodes.slice(0, index));
        usageHost.after(...nodes.slice(index + 1));
      } else {
        view.replaceChildren(...nodes);
      }
      updateUsagePanel();
    }
    for (const node of view.querySelectorAll("details")) {
      if (opened.has(node.dataset.key)) node.open = opened.get(node.dataset.key);
    }
    for (const box of view.querySelectorAll(".agent-list")) box.scrollTop = offsets.get(box.dataset.project) || 0;
    window.scrollTo(scroll[0], scroll[1]);
  }
  function connection() {
    const age = lastSuccess === null ? Infinity : Date.now() - lastSuccess;
    const kind = failures >= 3 || (lastSuccess === null && failures) ? "offline" : failures || age > 15000 || lastSuccess === null ? "stale" : "live";
    byId("connection-status").dataset.state = kind;
    byId("connection-label").textContent = kind.charAt(0).toUpperCase() + kind.slice(1);
    byId("sync-clock").textContent = metricSyncedAt === undefined ? "Metric sync unavailable on this server" :
      metricSyncedAt === null ? "Waiting for metric sync" :
      "Metrics synced at " + new Date(metricSyncedAt).toLocaleTimeString();
  }
  async function poll(force = false) {
    if (busy) {
      refreshPending = refreshPending || force === true;
      return;
    }
    busy = true;
    try {
      // A cold scan of a large session history can outlast an ordinary poll.
      const timeout = force === true || lastSuccess === null ? 45000 : 8000;
      let response = await fetch(force === true ? "/api/board?sync=1" : "/api/board",
        { cache: "no-store", signal: AbortSignal.timeout(timeout) });
      if (force === true && response.status === 404) {
        response = await fetch("/api/board", { cache: "no-store", signal: AbortSignal.timeout(8000) });
      }
      if (!response.ok) throw new Error("Board unavailable");
      const board = await response.json();
      if (!Array.isArray(board.projects)) throw new Error("Invalid board");
      allProjects = board.projects.filter((p) => p && p.mode !== "removed" && typeof p.id === "string" && p.id);
      lastSuccess = Date.now();
      const synced = Date.parse(board.metricsSyncedAt);
      metricSyncedAt = !("metricsSyncedAt" in board) ? undefined : Number.isFinite(synced) ? synced : null;
      failures = 0;
      if (selected && !allProjects.some(p => p.id === selected || (p.group && p.group === selected))) selected = "";
      render();
      revealPreview();
      if (force) pollUsage(true);
    } catch {
      failures += 1;
      if (!lastSuccess) {
        view.replaceChildren(el("p", "empty-state", "Dashboard unavailable. Retrying automatically."));
      }
    } finally {
      busy = false;
      connection();
      if (refreshPending) {
        refreshPending = false;
        poll(true);
      }
    }
  }
  async function pollUsage(force = false) {
    if (usageBusy) {
      usageRefreshPending = usageRefreshPending || force === true;
      return;
    }
    usageBusy = true;
    try {
      const response = await fetch("/api/usage", { cache: "no-store", signal: AbortSignal.timeout(8000) });
      if (!response.ok) throw new Error("Usage unavailable");
      const data = await response.json();
      if (!Array.isArray(data.views)) throw new Error("Invalid usage data");
      usageViews = new Map(data.views.filter(item => item && typeof item.group === "string")
        .map(item => [item.group, item]));
      const names = new Set();
      for (const view of usageViews.values()) {
        for (const name of Object.keys(view.models || {})) names.add(name);
        for (const name of Object.keys(view.modelPoints || {})) names.add(name);
      }
      for (const name of [...names].sort()) modelColor(name);
      usageError = false;
      usageVersion += 1;
    } catch {
      if (!usageError) usageVersion += 1;
      usageError = true;
    } finally {
      usageBusy = false;
      if (usageHost.isConnected) updateUsagePanel();
      if (usageRefreshPending) {
        usageRefreshPending = false;
        pollUsage();
      }
    }
  }
  byId("refresh-button").addEventListener("click", () => poll(true));
  const followRoute = () => {
    const route = readRoute();
    select(route.id, false, route.preview);
  };
  window.addEventListener("popstate", followRoute);
  window.addEventListener("hashchange", followRoute);
  const initialRoute = readRoute();
  selected = initialRoute.id;
  pendingPreview = initialRoute.preview;
  render();
  poll();
  pollUsage();
  setInterval(() => poll(), 3000);
  setInterval(() => pollUsage(), 20000);
  setInterval(connection, 3000);
})();
