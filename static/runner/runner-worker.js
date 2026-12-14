/* Web Worker for the code runner trial (FYP2, report Section 3.4.1).
   Loads Pyodide (Python compiled to WebAssembly) and runs the learner's code
   with harness.py. It runs in the learner's browser, never on the server, and
   off the page's main thread, so a long loop can't freeze the page.
   It is a module worker: Pyodide 314 no longer supports classic workers. */

let pyodide = null;
let harnessRun = null;

async function load(indexURL) {
  const t0 = performance.now();
  const { loadPyodide } = await import(indexURL + "pyodide.mjs");
  pyodide = await loadPyodide({ indexURL });
  const harness = await (await fetch("/static/runner/harness.py")).text();
  pyodide.FS.writeFile("/home/pyodide/harness.py", harness);
  harnessRun = pyodide.pyimport("harness").run;
  return Math.round(performance.now() - t0);
}

self.onmessage = async (event) => {
  const msg = event.data;
  try {
    if (msg.type === "load") {
      const loadMs = await load(msg.indexURL);
      if (msg.interruptBuffer) pyodide.setInterruptBuffer(msg.interruptBuffer);
      self.postMessage({ type: "ready", loadMs, canInterrupt: Boolean(msg.interruptBuffer) });
    } else if (msg.type === "run") {
      if (msg.interruptBuffer) msg.interruptBuffer[0] = 0;
      const t0 = performance.now();
      const result = harnessRun(msg.code, msg.stdin || "", pyodide.toPy(msg.tests || []));
      const data = result.toJs({ dict_converter: Object.fromEntries });
      result.destroy();
      self.postMessage({ type: "result", id: msg.id, runMs: Math.round(performance.now() - t0), ...data });
    }
  } catch (err) {
    // A KeyboardInterrupt from the time limit lands here.
    const interrupted = String(err && err.message).includes("KeyboardInterrupt");
    self.postMessage({ type: interrupted ? "interrupted" : "failed", id: msg.id, message: String(err && err.message || err) });
  }
};
