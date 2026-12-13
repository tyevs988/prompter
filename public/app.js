const state = {
  data: null,
  user: null,
  selectedModels: new Set(["gpt-4.1", "claude-3.7", "gemini-2.5", "llama-4"])
};

const $ = selector => document.querySelector(selector);
const $$ = selector => [...document.querySelectorAll(selector)];

async function api(path, options = {}) {
  const response = await fetch(path, { headers: { "Content-Type": "application/json" }, ...options });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Request failed");
  return body;
}

function modelById(id) {
  return state.data.models.find(model => model.id === id);
}

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = value;
  return div.innerHTML;
}

function relativeDate(value) {
  const date = new Date(value);
  const diff = Date.now() - date.getTime();
  if (diff < 86400000) return "Today";
  const days = Math.floor(diff / 86400000);
  if (days === 1) return "Yesterday";
  if (days < 7) return `${days} days ago`;
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

function initials(name) {
  return name.split(/[\s-]/).map(part => part[0]).join("").slice(0, 2).toUpperCase();
}

function showToast(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove("show"), 2600);
}

function chatLogo(type) {
  const logos = {
    chatgpt: '<svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 5.2c-2.8-2.1-6.8-.9-8 2.4-3.1.6-5.1 3.7-4.2 6.7-2.4 2.1-2.4 6 0 8.1-.9 3 1.2 6.1 4.3 6.7 1.2 3.3 5.2 4.5 7.9 2.4 2.8 2.1 6.8.9 8-2.4 3.1-.6 5.1-3.7 4.2-6.7 2.4-2.1 2.4-6 0-8.1.9-3-1.2-6.1-4.3-6.7-1.1-3.3-5.1-4.5-7.9-2.4Z" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="12" r="4" fill="currentColor"/><circle cx="20" cy="20" r="4" fill="currentColor"/></svg>',
    claude: '<svg viewBox="0 0 32 32" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M16 3v26M3 16h26M6.8 6.8l18.4 18.4M25.2 6.8 6.8 25.2"/><path d="M10.5 4.8l11 22.4M4.8 21.5l22.4-11M21.5 4.8l-11 22.4M27.2 21.5l-22.4-11"/></g></svg>',
    gemini: '<svg viewBox="0 0 32 32" aria-hidden="true"><path d="M16 2c1.9 8.4 5.6 12.1 14 14-8.4 1.9-12.1 5.6-14 14-1.9-8.4-5.6-12.1-14-14 8.4-1.9 12.1-5.6 14-14Z" fill="currentColor"/></svg>',
    copilot: '<svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="10" cy="16" r="7" fill="none" stroke="currentColor" stroke-width="3"/><circle cx="22" cy="16" r="7" fill="none" stroke="currentColor" stroke-width="3"/><path d="M13 11c2-2 4-2 6 0M13 21c2 2 4 2 6 0" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    perplexity: '<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="4" y="4" width="24" height="24" rx="6" fill="none" stroke="currentColor" stroke-width="2"/><path d="m10 22 6-12 6 12M13 17h6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
  };
  return logos[type];
}

function renderChatLinks() {
  const prompt = $("#prompt-text")?.value.trim() || "";
  const promptName = $("#prompt-name")?.value.trim();
  const message = promptName && prompt ? `Prompt: ${promptName}\n\n${prompt}` : prompt;
  const encoded = encodeURIComponent(message);
  const links = [
    ["chatgpt", "ChatGPT", "OpenAI", `https://chatgpt.com/?prompt=${encoded}`],
    ["claude", "Claude", "Anthropic", `https://claude.ai/new?q=${encoded}`],
    ["gemini", "Gemini", "Google", `https://gemini.google.com/app?prompt=${encoded}`],
    ["copilot", "Copilot", "Microsoft", `https://copilot.microsoft.com/?q=${encoded}`],
    ["perplexity", "Perplexity", "Perplexity AI", `https://www.perplexity.ai/search?q=${encoded}`]
  ];
  $("#chat-links").innerHTML = links.map(([type, name, provider, href]) => `
    <a class="chat-link chat-link-${type}" href="${href}" target="_blank" rel="noopener noreferrer" aria-label="Open prompt in ${name}">
      <span class="chat-logo">${chatLogo(type)}</span>
      <span class="chat-meta"><strong>${name}</strong><small>${provider}</small></span>
      <span class="chat-arrow" aria-hidden="true">↗</span>
    </a>`).join("");
}

function renderModelSelector() {
  $("#model-selector").innerHTML = state.data.models.map(model => `
    <button type="button" class="model-option ${state.selectedModels.has(model.id) ? "selected" : ""}" data-model="${model.id}" aria-pressed="${state.selectedModels.has(model.id)}">
      <div class="model-checkbox">${state.selectedModels.has(model.id) ? "✓" : ""}</div>
      <div class="provider-logo" style="background:${model.color}">${initials(model.name)}</div>
      <div class="model-meta"><strong>${escapeHtml(model.name)}</strong><small>${escapeHtml(model.provider)}</small></div>
    </button>`).join("");
  $("#model-count").textContent = `${state.selectedModels.size} selected`;
  $$(".model-option").forEach(option => option.addEventListener("click", () => {
    const id = option.dataset.model;
    state.selectedModels.has(id) ? state.selectedModels.delete(id) : state.selectedModels.add(id);
    renderModelSelector();
  }));
}

function renderScoreChart() {
  const rangeDays = $("#score-range").value === "Last 7 days" ? 7 : 30;
  const cutoff = Date.now() - rangeDays * 86400000;
  const evals = [...state.data.evaluations]
    .filter(evaluation => new Date(evaluation.createdAt).getTime() >= cutoff)
    .sort((a, b) => new Date(a.createdAt) - new Date(b.createdAt))
    .slice(-8);
  if (!evals.length) { $("#score-chart").innerHTML = '<div class="chart-empty"><span>◷</span><strong>No runs in this range</strong><small>Run a benchmark to begin tracking scores.</small></div>'; return; }
  const width = 620, height = 210, left = 38, right = 12, top = 14, bottom = 28;
  const plotW = width - left - right, plotH = height - top - bottom;
  const min = Math.max(0, Math.floor(Math.min(...evals.map(e => e.avgScore)) / 10) * 10 - 10);
  const max = 100;
  const points = evals.map((evaluation, index) => {
    const x = left + (evals.length === 1 ? plotW / 2 : index * plotW / (evals.length - 1));
    const y = top + (max - evaluation.avgScore) / (max - min) * plotH;
    return [x, y];
  });
  const line = points.map((point, index) => `${index ? "L" : "M"}${point[0]},${point[1]}`).join(" ");
  const area = `${line} L${points.at(-1)[0]},${top + plotH} L${points[0][0]},${top + plotH} Z`;
  const grid = [100, 90, 80, 70].map(value => {
    const y = top + (max - value) / (max - min) * plotH;
    return `<line x1="${left}" y1="${y}" x2="${width-right}" y2="${y}" stroke="#e8e7e1" stroke-width="1"/><text x="6" y="${y+3}" fill="#a1a398" font-size="9">${value}</text>`;
  }).join("");
  const dots = points.map((point, index) => `<circle cx="${point[0]}" cy="${point[1]}" r="3.5" fill="#fbfaf7" stroke="#ff6541" stroke-width="2"><title>${evals[index].avgScore}%</title></circle>`).join("");
  $("#score-chart").innerHTML = `<svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none">${grid}<path d="${area}" fill="#ff6844" opacity=".08"/><path d="${line}" fill="none" stroke="#ff6541" stroke-width="2"/>${dots}</svg>`;
}

function renderModelChart() {
  const latest = state.data.evaluations[0];
  if (!latest) return;
  $("#model-chart").innerHTML = latest.results.map(result => {
    const model = modelById(result.modelId);
    return `<div class="bar-row"><span class="bar-name">${escapeHtml(model?.name || result.modelId)}</span><div class="bar-track"><div class="bar-fill" style="width:${result.score}%;background:${model?.color || "#777"}"></div></div><span class="bar-score">${result.score}</span></div>`;
  }).join("");
}

function renderMetrics() {
  const evals = state.data.evaluations;
  $("#metric-runs").textContent = evals.length;
  if (!evals.length) return;
  const latest = evals[0];
  $("#metric-score").textContent = latest.avgScore;
  const passRate = latest.results.length ? latest.results.reduce((sum, result) => sum + result.passRate, 0) / latest.results.length : 0;
  $("#metric-pass").innerHTML = `${passRate.toFixed(1)}<span>%</span>`;
  $("#metric-latency").innerHTML = `${(latest.avgLatency / 1000).toFixed(2)}<span>s</span>`;
}

function rowHtml(evaluation, full = false) {
  const models = evaluation.results.map(result => {
    const model = modelById(result.modelId);
    return `<span class="model-pill" title="${escapeHtml(model?.name || result.modelId)}" style="background:${model?.color || "#777"}">${initials(model?.name || result.modelId)}</span>`;
  }).join("");
  return `<tr>
    <td><div class="prompt-cell">${escapeHtml(evaluation.promptName)}<small>Version ${evaluation.promptVersion}</small></div></td>
    <td><div class="model-pills">${models}</div></td>
    ${full ? `<td>${evaluation.testCount}</td>` : ""}
    <td class="score-cell">${evaluation.avgScore}%</td>
    <td>${(evaluation.avgLatency / 1000).toFixed(2)}s</td>
    ${full ? `<td>${relativeDate(evaluation.createdAt)}</td>` : `<td>${relativeDate(evaluation.createdAt)}</td>`}
    <td><button class="delete-button" data-delete="${evaluation.id}" title="Delete evaluation">×</button></td>
  </tr>`;
}

function renderTables() {
  const evals = state.data.evaluations;
  $("#recent-table").innerHTML = evals.slice(0, 4).map(evaluation => rowHtml(evaluation)).join("");
  $("#history-table").innerHTML = evals.map(evaluation => rowHtml(evaluation, true)).join("");
  $$("[data-delete]").forEach(button => button.addEventListener("click", async () => {
    if (!confirm("Delete this evaluation?")) return;
    await api(`/api/evaluations/${encodeURIComponent(button.dataset.delete)}`, { method: "DELETE" });
    await load();
    showToast("Evaluation deleted");
  }));
}

function renderPrompts() {
  const search = $("#prompt-search")?.value.trim().toLowerCase() || "";
  const category = $("#category-filter")?.value || "";
  const difficulty = $("#difficulty-filter")?.value || "";
  const prompts = state.data.prompts.filter(prompt => {
    const matchesSearch = !search || prompt.name.toLowerCase().includes(search) || prompt.text.toLowerCase().includes(search);
    const matchesCategory = !category || prompt.category === category;
    const matchesDifficulty = !difficulty || prompt.difficulty === difficulty;
    return matchesSearch && matchesCategory && matchesDifficulty;
  });
  $("#prompt-count").textContent = `${prompts.length} ${prompts.length === 1 ? "prompt" : "prompts"}`;
  $("#prompt-library").innerHTML = prompts.length ? prompts.map(prompt => `
    <article class="prompt-card">
      <div class="prompt-version-icon">v${prompt.version}</div>
      <div>
        <strong>${escapeHtml(prompt.name)} <span class="active-badge">${prompt.active ? "Active" : `Version ${prompt.version}`}</span></strong>
        <div class="prompt-tags"><span>${escapeHtml(prompt.category || "General")}</span><span class="difficulty-${(prompt.difficulty || "Intermediate").toLowerCase()}">${escapeHtml(prompt.difficulty || "Intermediate")}</span></div>
        <p>${escapeHtml(prompt.text)}</p>
        <div class="prompt-rating" data-rating-prompt="${prompt.id}">
          <span class="rating-stars">${[1,2,3,4,5].map(star => `<button type="button" data-rate="${star}" aria-label="Rate ${star} stars">${star <= Math.round(prompt.rating || 0) ? "★" : "☆"}</button>`).join("")}</span>
          <span>${prompt.rating ? `${prompt.rating.toFixed(1)} · ${prompt.ratingCount} ${prompt.ratingCount === 1 ? "rating" : "ratings"}` : "No ratings yet"}</span>
        </div>
      </div>
      <div class="prompt-actions">${prompt.active ? "" : `<button class="secondary-button" data-activate="${prompt.id}">Activate</button>`}<button class="secondary-button" data-use="${prompt.id}">Use prompt</button></div>
    </article>`).join("") : '<div class="library-empty"><strong>No prompts found</strong><span>Try a different name or instruction.</span></div>';
  $$("[data-activate]").forEach(button => button.addEventListener("click", async () => {
    await api(`/api/prompts/${encodeURIComponent(button.dataset.activate)}`, { method: "POST" });
    await load();
    showToast("Prompt activated");
  }));
  $$("[data-use]").forEach(button => button.addEventListener("click", () => {
    const prompt = state.data.prompts.find(item => item.id === button.dataset.use);
    $("#prompt-name").value = prompt.name;
    $("#prompt-text").value = prompt.text;
    $("#prompt-category").value = prompt.category || "General";
    $("#prompt-difficulty").value = prompt.difficulty || "Intermediate";
    $("#editor-version").textContent = `v${prompt.version}`;
    $("#char-count").textContent = `${prompt.text.length} characters`;
    renderChatLinks();
    switchView("benchmarks");
  }));
  $$("[data-rate]").forEach(button => button.addEventListener("click", async () => {
    if (!state.user) {
      openAuth("login");
      showToast("Sign in to rate prompts");
      return;
    }
    const promptId = button.closest("[data-rating-prompt]").dataset.ratingPrompt;
    try {
      await api(`/api/prompts/${encodeURIComponent(promptId)}/rate`, {
        method: "POST",
        body: JSON.stringify({ rating: Number(button.dataset.rate) })
      });
      await load();
      showToast("Rating saved");
    } catch (error) {
      showToast(error.message);
    }
  }));
}

function renderAll() {
  renderMetrics();
  renderScoreChart();
  renderModelChart();
  renderTables();
  renderPrompts();
  renderModelSelector();
}

async function load() {
  state.data = await api("/api/state");
  renderAll();
}

function switchView(view) {
  $$(".content").forEach(section => section.classList.add("hidden"));
  $(`#${view}-view`).classList.remove("hidden");
  $$(".nav-item").forEach(item => {
    const active = item.dataset.view === view;
    item.classList.toggle("active", active);
    if (active) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  });
  $("#page-title").textContent = view[0].toUpperCase() + view.slice(1);
  window.scrollTo({ top: 0, behavior: "smooth" });
}

$$(".nav-item").forEach(item => item.addEventListener("click", () => switchView(item.dataset.view)));
$$("[data-view-link]").forEach(button => button.addEventListener("click", () => switchView(button.dataset.viewLink)));
$("#new-benchmark").addEventListener("click", () => switchView("benchmarks"));
$("#prompt-new").addEventListener("click", () => switchView("benchmarks"));
$("#prompt-search").addEventListener("input", renderPrompts);

$("#prompt-text").addEventListener("input", event => {
  $("#char-count").textContent = `${event.target.value.length} characters`;
  renderChatLinks();
});
$("#char-count").textContent = `${$("#prompt-text").value.length} characters`;
$("#prompt-name").addEventListener("input", renderChatLinks);
renderChatLinks();
$("#score-range").addEventListener("change", renderScoreChart);

$("#save-prompt").addEventListener("click", async () => {
  const name = $("#prompt-name").value.trim();
  const text = $("#prompt-text").value.trim();
  if (!name || !text) return showToast("Name and prompt text are required");
  const prompt = await api("/api/prompts", { method: "POST", body: JSON.stringify({ name, text }) });
  $("#editor-version").textContent = `v${prompt.version}`;
  await load();
  showToast(`Saved ${prompt.name} v${prompt.version}`);
});

$("#run-benchmark").addEventListener("click", async () => {
  if (!state.selectedModels.size) return showToast("Select at least one model");
  const button = $("#run-benchmark");
  button.disabled = true;
  button.innerHTML = "<span>◌</span> Running...";
  try {
    const evaluation = await api("/api/evaluate", {
      method: "POST",
      body: JSON.stringify({
        promptName: $("#prompt-name").value.trim() || "Untitled prompt",
        promptText: $("#prompt-text").value.trim(),
        promptId: null,
        promptVersion: Number($("#editor-version").textContent.replace("v", "")),
        testCount: Number($("#test-count").value),
        modelIds: [...state.selectedModels]
      })
    });
    await load();
    $("#run-results").classList.remove("hidden");
    $("#result-cards").innerHTML = evaluation.results.map(result => {
      const model = modelById(result.modelId);
      return `<article class="result-card"><h3>${escapeHtml(model.name)}</h3><div class="big">${result.score}%</div><dl><div><dt>Latency</dt><dd>${(result.latency / 1000).toFixed(2)}s</dd></div><div><dt>Pass rate</dt><dd>${result.passRate}%</dd></div></dl></article>`;
    }).join("");
    $("#run-results").scrollIntoView({ behavior: "smooth", block: "nearest" });
    showToast("Benchmark completed");
  } catch (error) {
    showToast(error.message);
  } finally {
    button.disabled = false;
    button.innerHTML = "<span>▶</span> Run benchmark";
  }
});

$("#refresh-button").addEventListener("click", async () => {
  await load();
  showToast("Data refreshed");
});

$("#theme-button").addEventListener("click", () => {
  document.body.classList.toggle("dark");
  localStorage.setItem("prompter-theme", document.body.classList.contains("dark") ? "dark" : "light");
});

if (localStorage.getItem("prompter-theme") === "dark") {
  document.body.classList.add("dark");
}

load().catch(error => showToast(error.message));
