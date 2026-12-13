"use client";

import { useEffect, useMemo, useState } from "react";

type Prompt = {
  id: string;
  name: string;
  text: string;
  version: number;
  active: boolean;
  category: string;
  difficulty: string;
  exampleInput: string;
  exampleOutput: string;
  ratingCount: number;
  ratingSum: number;
};

const chatDestinations = [
  ["ChatGPT", "OpenAI", "#74d4b7", "https://chatgpt.com/?prompt="],
  ["Claude", "Anthropic", "#df9672", "https://claude.ai/new?q="],
  ["Gemini", "Google", "#9a96f4", "https://gemini.google.com/app?prompt="],
  ["Copilot", "Microsoft", "#79a6eb", "https://copilot.microsoft.com/?q="],
  ["Perplexity", "Perplexity AI", "#75c7c2", "https://www.perplexity.ai/search?q="],
  ["DeepSeek", "DeepSeek", "#79a5ff", "https://chat.deepseek.com/?prompt="],
  ["Grok", "xAI", "#f0f2f5", "https://grok.com/?q="],
] as const;

export default function Home() {
  const [prompts, setPrompts] = useState<Prompt[]>([]);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [sort, setSort] = useState("name");
  const [favorites, setFavorites] = useState<string[]>([]);
  const [favoritesOnly, setFavoritesOnly] = useState(false);
  const [view, setView] = useState("studio");
  const [name, setName] = useState("Untitled prompt");
  const [text, setText] = useState("");
  const [categoryDraft, setCategoryDraft] = useState("General");
  const [difficultyDraft, setDifficultyDraft] = useState("Intermediate");
  const [preview, setPreview] = useState<Prompt | null>(null);
  const [toast, setToast] = useState("");

  async function load() {
    const response = await fetch("/api/prompts", { cache: "no-store" });
    if (response.ok) setPrompts((await response.json()).prompts);
  }

  useEffect(() => {
    load();
    setFavorites(JSON.parse(localStorage.getItem("promptforge-favorites") || "[]"));
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(""), 2200);
    return () => clearTimeout(timer);
  }, [toast]);

  const filtered = useMemo(() => {
    let result = prompts.filter((prompt) => {
      const matchesSearch = !search || `${prompt.name} ${prompt.text}`.toLowerCase().includes(search.toLowerCase());
      return matchesSearch && (!category || prompt.category === category) &&
        (!difficulty || prompt.difficulty === difficulty) &&
        (!favoritesOnly || favorites.includes(prompt.id));
    });
    if (sort === "rating") result = [...result].sort((a, b) => (b.ratingSum / Math.max(b.ratingCount, 1)) - (a.ratingSum / Math.max(a.ratingCount, 1)));
    if (sort === "newest") result = [...result].sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
    else result = [...result].sort((a, b) => a.name.localeCompare(b.name));
    return result;
  }, [prompts, search, category, difficulty, sort, favoritesOnly, favorites]);

  function openPrompt(prompt: Prompt) {
    setName(prompt.name);
    setText(prompt.text);
    setCategoryDraft(prompt.category);
    setDifficultyDraft(prompt.difficulty);
    setView("studio");
  }

  function toggleFavorite(id: string) {
    const next = favorites.includes(id) ? favorites.filter((item) => item !== id) : [...favorites, id];
    setFavorites(next);
    localStorage.setItem("promptforge-favorites", JSON.stringify(next));
  }

  async function savePrompt() {
    if (!name.trim() || name === "Untitled prompt") return setToast("Give your prompt a name");
    if (!text.trim()) return setToast("Write a prompt first");
    const response = await fetch("/api/prompts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, text, category: categoryDraft, difficulty: difficultyDraft }),
    });
    if (!response.ok) return setToast("Prompt could not be saved");
    await load();
    setToast("Prompt saved");
  }

  async function activatePrompt(id: string) {
    const response = await fetch(`/api/prompts/${id}/activate`, { method: "POST" });
    if (!response.ok) return setToast("Could not update this version");
    await load();
    setToast("This version is now current");
  }

  async function copyPrompt(prompt: Prompt) {
    await navigator.clipboard?.writeText(prompt.text);
    setToast("Prompt copied");
  }

  function sendUrl(destination: readonly [string, string, string, string], prompt: Prompt) {
    const message = encodeURIComponent(`Prompt: ${prompt.name}\n\n${prompt.text}`);
    return destination[3] + message;
  }

  function improvePrompt() {
    if (!text.trim()) return setToast("Describe what you want first");
    setText(`Act as an expert assistant.\n\nTask:\n${text.trim()}\n\nInstructions:\n- Ask a clarifying question only when essential.\n- Complete the task directly when context is sufficient.\n- Use clear, concise language.\n- Do not invent facts or unsupported assumptions.\n\nOutput:\nProvide the final answer in a practical, easy-to-use format.`);
    setToast("Prompt improved");
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <button className="brand" onClick={() => setView("studio")} aria-label="PromptForge home">
          <span className="brand-mark">P</span>
          <span>PROMPTFORGE</span>
        </button>
        <nav>
          {[["studio","✦","Prompt Studio"],["library","▦","Prompt Library"],["wizards","✣","Wizards"],["tutorials","□","Tutorials"],["handoff","↗","Open in Chat"],["pricing","◇","Plans & Pricing"]].map(([id, icon, label]) => (
            <button key={id} className={`nav-item ${view === id ? "active" : ""}`} onClick={() => setView(id)}>
              <span className="nav-icon">{icon}</span>{label}
            </button>
          ))}
        </nav>
        <div className="sidebar-footer"><span className="status-dot"/> PostgreSQL workspace</div>
      </aside>

      <section className="workspace">
        <header>
          <div><span>PROMPTFORGE</span><strong>{view === "studio" ? "Prompt Studio" : view}</strong></div>
          <button className="primary" onClick={() => { setName("Untitled prompt"); setText(""); setView("studio"); }}>＋ New prompt</button>
        </header>

        {view === "studio" && (
          <div className="content">
            <div className="page-heading"><div><p className="eyebrow">CREATE</p><h1>Prompt Studio</h1></div></div>
            <div className="studio-grid">
              <article className="panel editor">
                <div className="panel-header"><div><p>YOUR IDEA</p><h2>Draft prompt</h2></div></div>
                <input className="prompt-name" value={name} onChange={(event) => setName(event.target.value)} aria-label="Prompt name"/>
                <div className="meta-grid">
                  <label>Category<select value={categoryDraft} onChange={(event) => setCategoryDraft(event.target.value)}>{["General","Writing","Engineering","Data","Productivity","Education","Support","Product","Content","Research"].map((item) => <option key={item}>{item}</option>)}</select></label>
                  <label>Difficulty<select value={difficultyDraft} onChange={(event) => setDifficultyDraft(event.target.value)}>{["Beginner","Intermediate","Advanced"].map((item) => <option key={item}>{item}</option>)}</select></label>
                </div>
                <textarea value={text} onChange={(event) => setText(event.target.value)} placeholder="Describe what you want the AI to do..." spellCheck/>
                <div className="editor-footer"><span>{text.length} characters</span><button className="secondary" onClick={savePrompt}>Save prompt</button></div>
              </article>
              <aside className="panel coach">
                <div className="panel-header"><div><p>GUIDE</p><h2>Prompt coach</h2></div></div>
                <ol>{["Set the role","State the goal","Add context","Define the format"].map((item, index) => <li key={item}><span>{index + 1}</span><div><strong>{item}</strong><small>{["Tell the AI who to act as.","Be specific about the result.","Include audience and constraints.","Choose the response structure."][index]}</small></div></li>)}</ol>
                <button className="accent full" onClick={improvePrompt}>✦ Improve prompt</button>
              </aside>
            </div>
          </div>
        )}

        {view === "library" && (
          <div className="content">
            <div className="page-heading"><div><p className="eyebrow">DISCOVER</p><h1>Prompt Library</h1></div></div>
            <div className="toolbar">
              <input type="search" placeholder="Search prompts..." value={search} onChange={(event) => setSearch(event.target.value)}/>
              <select value={category} onChange={(event) => setCategory(event.target.value)}><option value="">All categories</option>{["General","Writing","Engineering","Data","Productivity","Education","Support","Product","Content","Research"].map((item) => <option key={item}>{item}</option>)}</select>
              <select value={difficulty} onChange={(event) => setDifficulty(event.target.value)}><option value="">All levels</option>{["Beginner","Intermediate","Advanced"].map((item) => <option key={item}>{item}</option>)}</select>
              <select value={sort} onChange={(event) => setSort(event.target.value)}><option value="name">Name A–Z</option><option value="rating">Highest rated</option><option value="newest">Newest</option></select>
              <button className={`secondary ${favoritesOnly ? "selected" : ""}`} onClick={() => setFavoritesOnly(!favoritesOnly)}>★ Favorites</button>
            </div>
            <div className="library-summary">{filtered.length} prompts</div>
            <div className="prompt-grid">
              {filtered.map((prompt) => (
                <article className="prompt-card" key={prompt.id}>
                  <div className="card-head"><span className="version">v{prompt.version}</span><button className="favorite" onClick={() => toggleFavorite(prompt.id)} aria-label="Favorite">{favorites.includes(prompt.id) ? "★" : "☆"}</button></div>
                  <div className="card-title"><h2>{prompt.name}</h2>{prompt.active && <span>Current</span>}</div>
                  <div className="tags"><span>{prompt.category}</span><span>{prompt.difficulty}</span></div>
                  <p className="prompt-description">{prompt.text}</p>
                  {prompt.exampleInput && <div className="example"><small>EXAMPLE INPUT</small><p>{prompt.exampleInput}</p></div>}
                  <div className="card-actions">
                    {!prompt.active && <button className="secondary" onClick={() => activatePrompt(prompt.id)}>Set current</button>}
                    <button className="secondary" onClick={() => openPrompt(prompt)}>Open</button>
                    <button className="secondary" onClick={() => setPreview(prompt)}>Preview</button>
                    <button className="secondary" onClick={() => copyPrompt(prompt)}>Copy</button>
                  </div>
                  <div className="send-row"><span>Send to</span>{chatDestinations.map((destination) => (
                    <a key={destination[0]} className="send-logo" style={{ color: destination[2] }} href={sendUrl(destination, prompt)} target="_blank" rel="noreferrer" title={`Open in ${destination[0]}`}>{destination[0].slice(0, 2)}</a>
                  ))}</div>
                </article>
              ))}
            </div>
          </div>
        )}

        {view === "wizards" && <WizardView onGenerate={(promptName, promptText) => { setName(promptName); setText(promptText); setView("studio"); }} />}

        {view === "tutorials" && (
          <div className="content"><div className="page-heading"><div><p className="eyebrow">LEARN</p><h1>Prompt Tutorials</h1></div></div><div className="tutorial-grid">{[
            ["Your first useful prompt","Move from a vague request to a precise role, task, context, and format."],
            ["Writing a system prompt","Set durable behavior, boundaries, context, and response structure."],
            ["Building a master prompt","Create a reusable framework with variables, stages, and guardrails."]
          ].map(([title, text], index) => <article className="tutorial-card" key={title}><small>LESSON 0{index + 1}</small><h2>{title}</h2><p>{text}</p></article>)}</div></div>
        )}

        {view === "handoff" && (
          <div className="content"><div className="page-heading"><div><p className="eyebrow">CONTINUE</p><h1>Open in an AI chat</h1></div></div><div className="chat-grid">{chatDestinations.map((destination) => (
            <a className="chat-card" key={destination[0]} style={{ "--brand": destination[2] } as React.CSSProperties} href={destination[3] + encodeURIComponent(text || "Help me create a clear, effective prompt.")} target="_blank" rel="noreferrer"><span>{destination[0].slice(0, 2)}</span><div><strong>{destination[0]}</strong><small>{destination[1]}</small></div><b>↗</b></a>
          ))}</div></div>
        )}

        {view === "pricing" && (
          <div className="content pricing-view"><div className="pricing-hero"><p className="eyebrow">SIMPLE PRICING</p><h1>Build prompts without limits.</h1><p>Start free. Upgrade when PromptForge becomes part of your daily workflow.</p></div><div className="pricing-grid">{[
            ["Free","$0","For learning","Prompt Studio","Basic library","Chat handoff"],
            ["Pro","$16","For creators","Unlimited saves","Guided wizards","Cloud-ready workspace"],
            ["Team","$36","Per user","Shared libraries","Review workflows","Team permissions"]
          ].map(([plan, price, description, ...features]) => <article className={`pricing-card ${plan === "Pro" ? "featured" : ""}`} key={plan}>{plan === "Pro" && <span className="popular">Most popular</span>}<h2>{plan}</h2><div className="price">{price}<small>/month</small></div><p>{description}</p><ul>{features.map((feature) => <li key={feature}>{feature}</li>)}</ul><button className={plan === "Pro" ? "accent full" : "secondary full"}>{plan === "Free" ? "Current plan" : `Choose ${plan}`}</button></article>)}</div></div>
        )}
      </section>

      {preview && <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) setPreview(null); }}><div className="preview-modal"><button className="modal-close" onClick={() => setPreview(null)}>×</button><p className="eyebrow">{preview.category} · {preview.difficulty}</p><h2>{preview.name}</h2><div className="preview-block"><small>PROMPT</small><pre>{preview.text}</pre></div><div className="preview-grid"><div><small>EXAMPLE INPUT</small><p>{preview.exampleInput || "No example input supplied."}</p></div><div><small>EXAMPLE OUTPUT</small><p>{preview.exampleOutput || "No example output supplied."}</p></div></div></div></div>}
      {toast && <div className="toast">{toast}</div>}
    </main>
  );
}

function WizardView({ onGenerate }: { onGenerate: (name: string, text: string) => void }) {
  const [type, setType] = useState<"prompt"|"system"|"master">("prompt");
  const [role, setRole] = useState("");
  const [task, setTask] = useState("");
  const [context, setContext] = useState("");
  const [rules, setRules] = useState("");
  const [output, setOutput] = useState("");
  const title = type === "system" ? "Build a system prompt" : type === "master" ? "Build a master prompt" : "Build a prompt";

  function generate() {
    if (!task.trim()) return;
    const name = title.replace("Build a ", "");
    const text = type === "system"
      ? `# System Prompt\n\n## Role\n${role || "Act as a knowledgeable, accurate assistant."}\n\n## Objective\n${task}\n\n## Context\n${context || "Use only supplied information."}\n\n## Rules\n${rules || "- Stay accurate.\n- Ask only essential clarifying questions.\n- Protect privacy."}\n\n## Output\n${output || "Use clear headings and concise language."}`
      : `Act as ${role || "a knowledgeable specialist"}.\n\nTask:\n${task}\n\nContext:\n${context || "Use the user's information as the primary source."}\n\nRules:\n${rules || "Be accurate, relevant, and concise."}\n\nExpected output:\n${output || "Deliver a clear answer with the next useful action."}`;
    onGenerate(name[0].toUpperCase() + name.slice(1), text);
  }

  return (
    <div className="content"><div className="page-heading"><div><p className="eyebrow">GUIDED BUILDERS</p><h1>Prompt Wizards</h1></div></div>
      <div className="wizard-tabs"><button className={type === "prompt" ? "active" : ""} onClick={() => setType("prompt")}>Build a prompt</button><button className={type === "system" ? "active" : ""} onClick={() => setType("system")}>System prompt</button><button className={type === "master" ? "active" : ""} onClick={() => setType("master")}>Master prompt</button></div>
      <article className="panel wizard-builder"><div className="panel-header"><div><p>GUIDED BUILD</p><h2>{title}</h2></div></div><div className="wizard-form">
        <label>Role or persona<textarea rows={2} value={role} onChange={(event) => setRole(event.target.value)} placeholder="What should the AI act as?"/></label>
        <label>Goal and task<textarea rows={3} value={task} onChange={(event) => setTask(event.target.value)} placeholder="What must the AI accomplish?"/></label>
        <label>Context<textarea rows={3} value={context} onChange={(event) => setContext(event.target.value)} placeholder="Audience, source material, constraints"/></label>
        <label>Rules and boundaries<textarea rows={3} value={rules} onChange={(event) => setRules(event.target.value)} placeholder="What it must or must not do"/></label>
        <label className="wide">Desired output<textarea rows={3} value={output} onChange={(event) => setOutput(event.target.value)} placeholder="Format, length, tone, or sections"/></label>
      </div><div className="wizard-footer"><button className="accent" disabled={!task.trim()} onClick={generate}>Generate prompt</button></div></article>
    </div>
  );
}
