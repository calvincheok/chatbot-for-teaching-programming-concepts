/* Code runner for the trial page (FYP2, report Section 3.4.1).
   Runs learner Python in a Web Worker (runner-worker.js) with a time limit.

   Stopping an infinite loop, in two steps:
   1. If the page is cross-origin isolated, SharedArrayBuffer works, so the
      runner sets Pyodide's interrupt buffer. Python then raises
      KeyboardInterrupt inside the loop and the loaded worker is kept.
   2. If that isn't available, or the code ignores it (for example a bare
      "except:" that swallows KeyboardInterrupt), the worker is terminated and
      a new one is loaded. This always works but costs a fresh Pyodide load. */
"use strict";

window.CodeRunner = class CodeRunner {
  constructor(indexURL, { timeoutMs = 3000, graceMs = 1000, onStatus = () => {} } = {}) {
    this.indexURL = indexURL;
    this.timeoutMs = timeoutMs;
    this.graceMs = graceMs;
    this.onStatus = onStatus;
    this.nextId = 1;
    this.busy = false;
    this.restarts = 0;
    this.start();
  }

  start() {
    this.worker = new Worker("/static/runner/runner-worker.js", { type: "module" });
    this.buffer = self.crossOriginIsolated ? new Uint8Array(new SharedArrayBuffer(1)) : null;
    this.onStatus("loading");
    this.ready = new Promise((resolve, reject) => {
      this.worker.onmessage = (e) => {
        if (e.data.type === "ready") { this.onStatus("ready", e.data); resolve(e.data); }
        else { this.onStatus("failed", e.data); reject(e.data); }
      };
      this.worker.onerror = (e) => { this.onStatus("failed", e); reject({ message: e.message || "The code runner could not start." }); };
    });
    this.ready.catch(() => {});
    this.worker.postMessage({ type: "load", indexURL: this.indexURL, interruptBuffer: this.buffer });
  }

  async run(code, { stdin = "", tests = [] } = {}) {
    if (this.busy) throw { message: "Code is already running." };
    await this.ready;
    this.busy = true;
    const id = this.nextId++;
    const started = performance.now();
    const answer = new Promise((resolve) => {
      this.worker.onmessage = (e) => { if (e.data.id === id) resolve(e.data); };
    });
    this.worker.postMessage({ type: "run", id, code, stdin, tests });
    try {
      let reply = await Promise.race([answer, wait(this.timeoutMs)]);
      if (reply) return this.finish(reply, started);
      // Time is up. Step 1: ask Python to stop.
      if (this.buffer) {
        this.buffer[0] = 2;   // 2 = SIGINT
        reply = await Promise.race([answer, wait(this.graceMs)]);
        if (reply) return { status: "timeout", stoppedBy: "interrupt", timeoutMs: this.timeoutMs, totalMs: ms(started) };
      }
      // Step 2: end the worker and load a new one.
      this.worker.terminate();
      this.restarts++;
      this.start();
      return { status: "timeout", stoppedBy: "terminate", timeoutMs: this.timeoutMs, totalMs: ms(started) };
    } finally {
      this.busy = false;
    }
  }

  finish(reply, started) {
    if (reply.type === "result") return { status: "done", totalMs: ms(started), ...reply };
    if (reply.type === "interrupted") return { status: "timeout", stoppedBy: "interrupt", timeoutMs: this.timeoutMs, totalMs: ms(started) };
    return { status: "failed", message: reply.message, totalMs: ms(started) };
  }
};

function wait(msDelay) { return new Promise((resolve) => setTimeout(() => resolve(null), msDelay)); }
function ms(since) { return Math.round(performance.now() - since); }
