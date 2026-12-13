const http = require("http");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const PORT = Number(process.env.PORT || 4173);
const ROOT = __dirname;
const PUBLIC_DIR = path.join(ROOT, "public");
const DATA_DIR = path.join(ROOT, "data");
const DATA_FILE = process.env.PROMPTER_DATA_FILE
  ? path.resolve(process.env.PROMPTER_DATA_FILE)
  : path.join(DATA_DIR, "prompter.json");

fs.mkdirSync(path.dirname(DATA_FILE), { recursive: true });

const models = [
  { id: "gpt-4.1", name: "GPT-4.1", provider: "OpenAI", color: "#ff6b35" },
  { id: "claude-3.7", name: "Claude 3.7", provider: "Anthropic", color: "#c084fc" },
  { id: "gemini-2.5", name: "Gemini 2.5", provider: "Google", color: "#4ade80" },
  { id: "llama-4", name: "Llama 4 Maverick", provider: "Meta", color: "#60a5fa" }
];

function bundledPrompts(now) {
  const templates = [
    ["Writing assistant", "Improve the following text for clarity, tone, and flow. Preserve the original meaning, remove repetition, and keep the result concise. If the audience or goal is unclear, ask one targeted clarifying question first.", "Writing", "Beginner"],
    ["Code reviewer", "Review the code below for correctness, security, performance, and maintainability. Identify only actionable issues, explain their impact, and provide a focused fix. Separate blockers from suggestions and note any assumptions.", "Engineering", "Advanced"],
    ["SQL query writer", "Write a safe, efficient SQL query for the request below. Identify any assumptions, use explicit joins, avoid ambiguous names, and briefly explain the query's key steps. Do not alter or delete data unless explicitly requested.", "Data", "Intermediate"],
    ["Meeting summarizer", "Summarize the meeting notes into decisions, open questions, risks, and next actions. Use a concise table or bullets. Attribute action items to owners and include deadlines when present.", "Productivity", "Beginner"],
    ["Data analyst", "Analyze the provided dataset or metrics. Identify the most important trends, anomalies, and likely drivers. State the evidence for each conclusion and suggest a practical next analysis.", "Data", "Advanced"],
    ["Interview questioner", "Act as an experienced interviewer for the target role. Ask one relevant question at a time, adapt follow-up questions to the candidate's answers, and give brief, constructive feedback after each response.", "Education", "Intermediate"],
    ["Product requirements", "Turn the rough product idea into a practical requirements brief. Include goals, target users, key use cases, in-scope behavior, out-of-scope items, success metrics, constraints, and open decisions.", "Product", "Intermediate"],
    ["Test case generator", "Generate a prioritized set of test cases for the feature below. Cover happy paths, edge cases, validation failures, permissions, integrations, and recovery behavior. Format each case with setup, steps, and expected result.", "Engineering", "Intermediate"],
    ["Content editor", "Edit the draft for grammar, structure, factual ambiguity, and audience fit. Preserve the author's voice. First show the revised copy, then provide a short list of substantive changes.", "Writing", "Beginner"],
    ["Customer response", "Draft a calm, empathetic customer response to the situation below. Acknowledge the impact, explain the next step clearly, avoid unsupported promises, and end with a specific question or action.", "Support", "Beginner"],
    ["Socratic tutor", "Teach the topic through guided questions rather than giving the answer immediately. Adapt difficulty to the learner's responses, provide one hint at a time, and explain the concept once understanding is demonstrated.", "Education", "Intermediate"],
    ["Release note writer", "Convert the change summary into concise release notes. Group updates under Improvements, Fixes, and Breaking Changes. Use plain language, mention affected users, and include migration steps when needed.", "Product", "Beginner"],
    ["Research synthesizer", "Synthesize the supplied sources into an evidence-led summary. Separate established findings from assumptions, note disagreement or uncertainty, and cite each source for material claims.", "Research", "Advanced"],
    ["Job description", "Create a clear, inclusive job description for the role below. Include responsibilities, essential qualifications, preferred qualifications, success outcomes, and a concise team description. Avoid unnecessary credentials or jargon.", "Product", "Intermediate"]
  ];
  return templates.map(([name, text, category, difficulty], index) => ({
    id: `prompt-template-${index + 1}`,
    name,
    text,
    version: 1,
    active: false,
    category,
    difficulty,
    rating: 0,
    ratingCount: 0,
    ratings: {},
    updatedAt: new Date(now - 86400000 * (index + 10)).toISOString()
  }));
}

function seedState() {
  const now = Date.now();
  return {
    users: [],
    prompts: [
      { id: "prompt-1", name: "Support triage", text: "Classify the customer message by urgency and return a concise next action.", version: 1, active: false, category: "Support", difficulty: "Beginner", rating: 0, ratingCount: 0, ratings: {}, updatedAt: new Date(now - 86400000 * 5).toISOString() },
      { id: "prompt-2", name: "Support triage", text: "You are a support triage specialist. Classify urgency as low, medium, or high. Explain the decision in one sentence and provide a concrete next action.", version: 2, active: true, category: "Support", difficulty: "Intermediate", rating: 0, ratingCount: 0, ratings: {}, updatedAt: new Date(now - 86400000).toISOString() },
      ...bundledPrompts(now)
    ],
    evaluations: [
      { id: "eval-1", promptId: "prompt-2", promptName: "Support triage", promptVersion: 2, createdAt: new Date(now - 86400000 * 2).toISOString(), status: "completed", testCount: 24, avgLatency: 1840, avgScore: 91.4, results: [{ modelId: "gpt-4.1", score: 94.2, latency: 1650, passRate: 96 }, { modelId: "claude-3.7", score: 92.8, latency: 1820, passRate: 92 }, { modelId: "gemini-2.5", score: 88.6, latency: 1540, passRate: 88 }, { modelId: "llama-4", score: 90.1, latency: 2350, passRate: 90 }] },
      { id: "eval-2", promptId: "prompt-2", promptName: "Support triage", promptVersion: 2, createdAt: new Date(now - 86400000 * 5).toISOString(), status: "completed", testCount: 24, avgLatency: 2080, avgScore: 87.1, results: [{ modelId: "gpt-4.1", score: 89.4, latency: 1940, passRate: 92 }, { modelId: "claude-3.7", score: 88.1, latency: 2100, passRate: 88 }, { modelId: "gemini-2.5", score: 84.7, latency: 1880, passRate: 84 }, { modelId: "llama-4", score: 86.2, latency: 2400, passRate: 86 }] },
      { id: "eval-3", promptId: "prompt-1", promptName: "Support triage", promptVersion: 1, createdAt: new Date(now - 86400000 * 8).toISOString(), status: "completed", testCount: 24, avgLatency: 2240, avgScore: 81.8, results: [{ modelId: "gpt-4.1", score: 84.6, latency: 2070, passRate: 84 }, { modelId: "claude-3.7", score: 82.9, latency: 2260, passRate: 84 }, { modelId: "gemini-2.5", score: 79.3, latency: 2050, passRate: 78 }, { modelId: "llama-4", score: 80.4, latency: 2580, passRate: 80 }] }
    ]
  };
}

function loadState() {
  if (!fs.existsSync(DATA_FILE)) {
    const state = seedState();
    saveState(state);
    return state;
  }
  try {
    const state = JSON.parse(fs.readFileSync(DATA_FILE, "utf8"));
    if (!Array.isArray(state.prompts) || !Array.isArray(state.evaluations)) {
      throw new Error("Invalid state shape");
    }
    return ensureBundledPrompts(state);
  } catch (error) {
    const backupFile = `${DATA_FILE}.bak`;
    fs.copyFileSync(DATA_FILE, backupFile);
    const state = seedState();
    saveState(state);
    console.error(`Recovered invalid state file; backup saved to ${backupFile}: ${error.message}`);
    return state;
  }
}

function saveState(state) {
  const temporaryFile = `${DATA_FILE}.tmp`;
  fs.writeFileSync(temporaryFile, JSON.stringify(state, null, 2));
  fs.renameSync(temporaryFile, DATA_FILE);
}

function ensureBundledPrompts(state) {
  if (!Array.isArray(state.users)) state.users = [];
  let changed = !Array.isArray(state.users);
  state.prompts.forEach(prompt => {
    if (!prompt.category) { prompt.category = "General"; changed = true; }
    if (!prompt.difficulty) { prompt.difficulty = "Intermediate"; changed = true; }
    if (typeof prompt.rating !== "number") { prompt.rating = 0; changed = true; }
    if (typeof prompt.ratingCount !== "number") { prompt.ratingCount = 0; changed = true; }
    if (!prompt.ratings || typeof prompt.ratings !== "object") { prompt.ratings = {}; changed = true; }
  });
  const existingNames = new Set(state.prompts.map(prompt => prompt.name));
  const additions = bundledPrompts(Date.now()).filter(prompt => !existingNames.has(prompt.name));
  if (additions.length) {
    state.prompts = [...state.prompts, ...additions];
    changed = true;
  }
  if (changed) saveState(state);
  return state;
}

let state = loadState();
const sessions = new Map();

function parseCookies(req) {
  const cookies = {};
  for (const pair of String(req.headers.cookie || "").split(";")) {
    const separator = pair.indexOf("=");
    if (separator > 0) cookies[pair.slice(0, separator).trim()] = decodeURIComponent(pair.slice(separator + 1).trim());
  }
  return cookies;
}

function currentUser(req) {
  const sessionId = parseCookies(req).prompter_session;
  if (!sessionId) return null;
  const userId = sessions.get(sessionId);
  if (!userId) return null;
  const user = state.users.find(item => item.id === userId);
  return user ? { id: user.id, name: user.name, email: user.email } : null;
}

function hashPassword(password, salt = crypto.randomBytes(16).toString("hex")) {
  return { salt, hash: crypto.scryptSync(password, salt, 64).toString("hex") };
}

function verifyPassword(password, stored) {
  const candidate = crypto.scryptSync(password, stored.salt, 64);
  const actual = Buffer.from(stored.hash, "hex");
  return candidate.length === actual.length && crypto.timingSafeEqual(candidate, actual);
}

function send(res, status, body, headers = {}) {
  res.writeHead(status, {
    "Content-Type": "application/json",
    "Cache-Control": "no-store",
    ...headers
  });
  res.end(JSON.stringify(body));
}

function readJson(req) {
  return new Promise((resolve, reject) => {
    let body = "";
    let tooLarge = false;
    req.on("data", chunk => {
      body += chunk;
      if (body.length > 1_000_000) tooLarge = true;
    });
    req.on("end", () => {
      if (tooLarge) {
        const error = new Error("Request body is too large.");
        error.status = 413;
        reject(error);
        return;
      }
      try { resolve(body ? JSON.parse(body) : {}); } catch (error) {
        error.status = 400;
        reject(error);
      }
    });
  });
}

function hashNumber(value) {
  const digest = crypto.createHash("sha256").update(value).digest("hex");
  return parseInt(digest.slice(0, 8), 16);
}

function metricFor(modelId, prompt, testCount) {
  const seed = hashNumber(modelId + prompt);
  const modelIndex = models.findIndex(model => model.id === modelId);
  const bases = [91, 88, 85, 83];
  const score = Math.min(99, bases[modelIndex] + (seed % 7) - 2);
  const latencyBase = [1500, 1720, 1450, 2200][modelIndex];
  const latency = latencyBase + (seed % 400);
  return {
    modelId,
    score: Number(score.toFixed(1)),
    latency,
    passRate: Math.max(70, Math.round(score - ((seed >> 3) % 5)))
  };
}

function serveStatic(req, res) {
  const parsed = new URL(req.url, "http://localhost");
  let relative = parsed.pathname === "/" ? "/index.html" : parsed.pathname;
  const relativePath = relative.replace(/^\/+/, "");
  const file = path.resolve(PUBLIC_DIR, relativePath);
  if (file !== PUBLIC_DIR && !file.startsWith(`${PUBLIC_DIR}${path.sep}`)) {
    res.writeHead(404, { "Content-Type": "text/plain" });
    res.end("Not found");
    return;
  }
  if (!fs.existsSync(file) || !fs.statSync(file).isFile()) {
    res.writeHead(404, { "Content-Type": "text/plain" });
    res.end("Not found");
    return;
  }
  const types = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml" };
  res.writeHead(200, { "Content-Type": types[path.extname(file)] || "application/octet-stream" });
  fs.createReadStream(file).pipe(res);
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, "http://localhost");

  try {
    if (url.pathname === "/api/state" && req.method === "GET") {
      const { users, ...publicState } = state;
      return send(res, 200, { ...publicState, models, user: currentUser(req) });
    }

    if (url.pathname === "/api/auth/register" && req.method === "POST") {
      const body = await readJson(req);
      const name = String(body.name || "").trim().slice(0, 80);
      const email = String(body.email || "").trim().toLowerCase().slice(0, 200);
      const password = String(body.password || "");
      if (name.length < 2) return send(res, 400, { error: "Enter a name with at least 2 characters." });
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return send(res, 400, { error: "Enter a valid email address." });
      if (password.length < 8) return send(res, 400, { error: "Password must be at least 8 characters." });
      if (state.users.some(user => user.email === email)) return send(res, 409, { error: "An account already exists for that email." });
      const passwordData = hashPassword(password);
      const user = { id: `user-${crypto.randomUUID()}`, name, email, password: passwordData, createdAt: new Date().toISOString() };
      state.users.push(user);
      saveState(state);
      const sessionId = crypto.randomBytes(32).toString("hex");
      sessions.set(sessionId, user.id);
      return send(res, 201, { id: user.id, name: user.name, email: user.email }, {
        "Set-Cookie": `prompter_session=${sessionId}; HttpOnly; Path=/; SameSite=Strict; Max-Age=2592000`
      });
    }

    if (url.pathname === "/api/auth/login" && req.method === "POST") {
      const body = await readJson(req);
      const email = String(body.email || "").trim().toLowerCase();
      const password = String(body.password || "");
      const user = state.users.find(item => item.email === email);
      if (!user || !verifyPassword(password, user.password)) return send(res, 401, { error: "Email or password is incorrect." });
      const sessionId = crypto.randomBytes(32).toString("hex");
      sessions.set(sessionId, user.id);
      return send(res, 200, { id: user.id, name: user.name, email: user.email }, {
        "Set-Cookie": `prompter_session=${sessionId}; HttpOnly; Path=/; SameSite=Strict; Max-Age=2592000`
      });
    }

    if (url.pathname === "/api/auth/logout" && req.method === "POST") {
      const sessionId = parseCookies(req).prompter_session;
      if (sessionId) sessions.delete(sessionId);
      return send(res, 200, { ok: true }, {
        "Set-Cookie": "prompter_session=; HttpOnly; Path=/; SameSite=Strict; Max-Age=0"
      });
    }

    if (url.pathname === "/api/prompts" && req.method === "POST") {
      const body = await readJson(req);
      const name = String(body.name || "Untitled prompt").trim().slice(0, 200);
      const text = String(body.text || "").trim();
      if (!name || !text) return send(res, 400, { error: "Name and prompt text are required." });
      if (text.length > 100_000) return send(res, 400, { error: "Prompt text must be 100,000 characters or fewer." });
      const categories = ["General", "Writing", "Engineering", "Data", "Productivity", "Education", "Support", "Product", "Content", "Research"];
      const difficulties = ["Beginner", "Intermediate", "Advanced"];
      const category = categories.includes(body.category) ? body.category : "General";
      const difficulty = difficulties.includes(body.difficulty) ? body.difficulty : "Intermediate";
      const sameName = state.prompts.filter(prompt => prompt.name === name);
      const version = sameName.length ? Math.max(...sameName.map(prompt => prompt.version)) + 1 : 1;
      state.prompts.forEach(prompt => { if (prompt.name === name) prompt.active = false; });
      const prompt = { id: `prompt-${crypto.randomUUID()}`, name, text, version, active: true, category, difficulty, rating: 0, ratingCount: 0, ratings: {}, updatedAt: new Date().toISOString() };
      state.prompts.unshift(prompt);
      saveState(state);
      return send(res, 201, prompt);
    }

    if (/^\/api\/prompts\/[^/]+\/rate$/.test(url.pathname) && req.method === "POST") {
      const user = currentUser(req);
      if (!user) return send(res, 401, { error: "Sign in to rate prompts." });
      const id = decodeURIComponent(url.pathname.split("/")[3]);
      const prompt = state.prompts.find(item => item.id === id);
      if (!prompt) return send(res, 404, { error: "Prompt not found." });
      const body = await readJson(req);
      const rating = Number(body.rating);
      if (!Number.isInteger(rating) || rating < 1 || rating > 5) return send(res, 400, { error: "Rating must be between 1 and 5." });
      prompt.ratings = prompt.ratings && typeof prompt.ratings === "object" ? prompt.ratings : {};
      prompt.ratings[user.id] = rating;
      const values = Object.values(prompt.ratings);
      prompt.ratingCount = values.length;
      prompt.rating = Number((values.reduce((sum, value) => sum + value, 0) / values.length).toFixed(1));
      saveState(state);
      return send(res, 200, { rating: prompt.rating, ratingCount: prompt.ratingCount, userRating: rating });
    }

    if (url.pathname.startsWith("/api/prompts/") && req.method === "POST") {
      const id = decodeURIComponent(url.pathname.split("/").pop());
      const prompt = state.prompts.find(item => item.id === id);
      if (!prompt) return send(res, 404, { error: "Prompt not found." });
      state.prompts.forEach(item => { if (item.name === prompt.name) item.active = item.id === id; });
      prompt.updatedAt = new Date().toISOString();
      saveState(state);
      return send(res, 200, prompt);
    }

    if (url.pathname === "/api/evaluate" && req.method === "POST") {
      const body = await readJson(req);
      const promptText = String(body.promptText || "").trim();
      if (!promptText) return send(res, 400, { error: "Prompt text is required." });
      if (promptText.length > 100_000) return send(res, 400, { error: "Prompt text must be 100,000 characters or fewer." });
      const allowedModelIds = new Set(models.map(model => model.id));
      const selected = Array.isArray(body.modelIds)
        ? [...new Set(body.modelIds.filter(modelId => allowedModelIds.has(modelId)))]
        : ["gpt-4.1"];
      if (!selected.length) return send(res, 400, { error: "Select at least one supported model." });
      const parsedTestCount = Number(body.testCount);
      const testCount = Number.isInteger(parsedTestCount) ? Math.max(1, Math.min(100, parsedTestCount)) : 24;
      const promptName = String(body.promptName || "Untitled prompt").trim().slice(0, 200) || "Untitled prompt";
      const parsedPromptVersion = Number(body.promptVersion);
      const promptVersion = Number.isInteger(parsedPromptVersion) && parsedPromptVersion > 0 ? parsedPromptVersion : 1;
      const results = selected.map(modelId => metricFor(modelId, promptText, testCount));
      if (!results.length) return send(res, 400, { error: "Select at least one supported model." });
      const avgLatency = Math.round(results.reduce((sum, result) => sum + result.latency, 0) / results.length);
      const avgScore = Number((results.reduce((sum, result) => sum + result.score, 0) / results.length).toFixed(1));
      const evaluation = {
        id: `eval-${crypto.randomUUID()}`,
        promptId: body.promptId || null,
        promptName,
        promptVersion,
        createdAt: new Date().toISOString(),
        status: "completed",
        testCount,
        avgLatency,
        avgScore,
        results
      };
      state.evaluations.unshift(evaluation);
      saveState(state);
      return send(res, 201, evaluation);
    }

    if (url.pathname.startsWith("/api/evaluations/") && req.method === "DELETE") {
      const id = decodeURIComponent(url.pathname.split("/").pop());
      const before = state.evaluations.length;
      state.evaluations = state.evaluations.filter(item => item.id !== id);
      if (before === state.evaluations.length) return send(res, 404, { error: "Evaluation not found." });
      saveState(state);
      return send(res, 200, { ok: true });
    }

    if (url.pathname.startsWith("/api/")) {
      return send(res, 404, { error: "API route not found." });
    }

    serveStatic(req, res);
  } catch (error) {
    send(res, error.status || 500, { error: error.status ? error.message : "Internal server error." });
  }
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`Prompter v2.3 running at http://localhost:${PORT}`);
});
