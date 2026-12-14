/* Browser tests for the code runner trial page (/prototype/code-runner).
   Run: node tests/test_code_runner_browser.js
   Needs Playwright with Chromium, and Pyodide in vendor/pyodide (python get_pyodide.py).
   It starts its own Flask server on port 5071 with a temporary database. */
"use strict";
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawn } = require("child_process");
const assert = require("assert/strict");

const ROOT = path.join(__dirname, "..");
const PORT = 5071;
const URL = `http://127.0.0.1:${PORT}/prototype/code-runner`;

let chromium;
try { ({ chromium } = require("playwright")); } catch { /* checked below */ }
if (!chromium || !fs.existsSync(path.join(ROOT, "vendor", "pyodide", "pyodide.mjs"))) {
  console.log("SKIPPED: needs Playwright and vendor/pyodide (run: python get_pyodide.py)");
  process.exit(0);
}

async function startServer() {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "runner-test-"));
  const python = process.platform === "win32" ? "py" : "python";
  const server = spawn(python, ["app.py"], { cwd: ROOT, env: { ...process.env, PORT: String(PORT), FYP_DB: path.join(tmp, "t.db"), LLM_PROVIDER: "fake" } });
  for (let i = 0; i < 50; i++) {
    try { if ((await fetch(URL)).ok) return server; } catch { /* not up yet */ }
    await new Promise((r) => setTimeout(r, 200));
  }
  server.kill();
  throw new Error("The Flask server didn't start");
}

// Picks an example, runs it and returns window.lastResult.
async function run(page, title) {
  const index = await page.$eval("#example", (sel, t) => [...sel.options].findIndex((o) => o.text.startsWith(t)), title);
  assert.ok(index >= 0, `example "${title}" not found`);
  await page.selectOption("#example", String(index));
  await page.waitForSelector("#runBtn:not([disabled])", { timeout: 60000 });
  await page.evaluate(() => { window.lastResult = null; });
  await page.click("#runBtn");
  await page.waitForFunction(() => window.lastResult, null, { timeout: 30000 });
  return page.evaluate(() => window.lastResult);
}

async function openPage(browser, { isolated }) {
  const context = await browser.newContext();
  if (!isolated) {
    // Strip the isolation headers to act like a browser without SharedArrayBuffer.
    await context.route("**/*", async (route) => {
      const response = await route.fetch();
      const headers = { ...response.headers() };
      delete headers["cross-origin-opener-policy"];
      delete headers["cross-origin-embedder-policy"];
      await route.fulfill({ response, headers });
    });
  }
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(URL);
  await page.waitForSelector("#runBtn:not([disabled])", { timeout: 60000 });
  return { page, errors, context };
}

const TESTS = [
  ["page is cross-origin isolated and Python loads", async (b) => {
    const { page, errors } = await openPage(b, { isolated: true });
    assert.equal(await page.evaluate(() => crossOriginIsolated), true);
    assert.match(await page.textContent("#stopMode"), /^Interrupt first/);
    console.log(`    load time: ${await page.textContent("#loadTime")}`);
    assert.deepEqual(errors, []);
  }],
  ["output test cases pass for a correct answer", async (b) => {
    const { page } = await openPage(b, { isolated: true });
    const r = await run(page, "Add two numbers");
    assert.equal(r.status, "done");
    assert.equal(r.output, "7\n");
    assert.equal(r.tests.length, 3);
    assert.ok(r.tests.every((t) => t.passed));
    assert.match(await page.textContent("#runInfo"), /3 of 3 tests passed/);
  }],
  ["value test cases pass and fail correctly", async (b) => {
    const { page } = await openPage(b, { isolated: true });
    assert.ok((await run(page, "is_even function")).passed);
    const wrong = await run(page, "A wrong answer");
    assert.equal(wrong.passed, false);
    assert.deepEqual(wrong.tests.map((t) => t.actual), ["False", "True"]);
    assert.equal(await page.locator("#tests .fail").count(), 2);
  }],
  ["a runtime error comes back with its line number", async (b) => {
    const { page } = await openPage(b, { isolated: true });
    const r = await run(page, "Runtime error");
    assert.deepEqual(r.error, { type: "ZeroDivisionError", message: "division by zero", line: 3 });
    assert.match(await page.textContent("#error"), /ZeroDivisionError on line 3/);
  }],
  ["an infinite loop is interrupted and Python stays loaded", async (b) => {
    const { page } = await openPage(b, { isolated: true });
    const r = await run(page, "Infinite loop");
    assert.equal(r.status, "timeout");
    assert.equal(r.stoppedBy, "interrupt");
    assert.ok(r.totalMs < 4500, `took ${r.totalMs} ms`);
    assert.equal(await page.evaluate(() => document.getElementById("runBtn").disabled), false);
    assert.ok((await run(page, "is_even function")).passed, "runs normally afterwards");
  }],
  ["a loop that catches the interrupt is stopped by ending the worker", async (b) => {
    const { page } = await openPage(b, { isolated: true });
    const r = await run(page, "Infinite loop that ignores");
    assert.equal(r.status, "timeout");
    assert.equal(r.stoppedBy, "terminate");
    assert.ok((await run(page, "is_even function")).passed, "the reloaded worker runs code");
  }],
  ["printing forever is cut off by the output limit", async (b) => {
    const { page } = await openPage(b, { isolated: true });
    const r = await run(page, "Printing forever");
    assert.equal(r.status, "done");
    assert.equal(r.output.length, 10000);
    assert.equal(r.error.type, "OutputLimit");
  }],
  ["without isolation, an infinite loop is stopped by ending the worker", async (b) => {
    const { page, errors } = await openPage(b, { isolated: false });
    assert.equal(await page.evaluate(() => crossOriginIsolated), false);
    assert.match(await page.textContent("#stopMode"), /^End the worker/);
    const r = await run(page, "Infinite loop");
    assert.equal(r.stoppedBy, "terminate");
    assert.ok((await run(page, "Add two numbers")).passed);
    assert.deepEqual(errors, []);
  }],
];

(async () => {
  const server = await startServer();
  const browser = await chromium.launch();
  let failed = 0;
  try {
    for (const [name, fn] of TESTS) {
      try { await fn(browser); console.log(`ok   ${name}`); }
      catch (err) { failed++; console.log(`FAIL ${name}\n     ${err.message}`); }
    }
  } finally {
    await browser.close();
    server.kill();
  }
  console.log(failed ? `${failed} of ${TESTS.length} failed` : `all ${TESTS.length} passed`);
  process.exit(failed ? 1 : 0);
})();
