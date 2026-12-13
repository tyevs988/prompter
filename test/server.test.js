const test = require("node:test");
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

test("Prompter serves state and validates benchmark requests", async () => {
  const temporaryDirectory = fs.mkdtempSync(path.join(os.tmpdir(), "prompter-test-"));
  const dataFile = path.join(temporaryDirectory, "state.json");
  const port = 4197;
  const child = spawn(process.execPath, ["server.js"], {
    cwd: path.resolve(__dirname, ".."),
    env: { ...process.env, PORT: String(port), PROMPTER_DATA_FILE: dataFile },
    stdio: "ignore"
  });

  try {
    let ready = false;
    for (let attempt = 0; attempt < 30; attempt += 1) {
      try {
        const response = await fetch(`http://127.0.0.1:${port}/api/state`);
        if (response.ok) {
          ready = true;
          break;
        }
      } catch {}
      await new Promise(resolve => setTimeout(resolve, 50));
    }
    assert.equal(ready, true, "server should become ready");

    const stateResponse = await fetch(`http://127.0.0.1:${port}/api/state`);
    const state = await stateResponse.json();
    assert.equal(state.models.length, 4);
    assert.ok(state.prompts.length >= 14);
    assert.equal(state.evaluations.length, 3);

    const pageResponse = await fetch(`http://127.0.0.1:${port}/`);
    const page = await pageResponse.text();
    assert.match(page, /Open with an AI chat/);

    const invalidResponse = await fetch(`http://127.0.0.1:${port}/api/evaluate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ promptText: "Test prompt", modelIds: ["unknown"] })
    });
    assert.equal(invalidResponse.status, 400);

    const benchmarkResponse = await fetch(`http://127.0.0.1:${port}/api/evaluate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        promptName: "Test prompt",
        promptText: "Classify this message.",
        testCount: 12,
        modelIds: ["gpt-4.1", "claude-3.7"]
      })
    });
    assert.equal(benchmarkResponse.status, 201);
    const benchmark = await benchmarkResponse.json();
    assert.equal(benchmark.testCount, 12);
    assert.equal(benchmark.results.length, 2);

    const malformedResponse = await fetch(`http://127.0.0.1:${port}/api/prompts`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{"
    });
    assert.equal(malformedResponse.status, 400);

    assert.equal(fs.existsSync(dataFile), true);
  } finally {
    child.kill("SIGTERM");
    fs.rmSync(temporaryDirectory, { recursive: true, force: true });
  }
});
