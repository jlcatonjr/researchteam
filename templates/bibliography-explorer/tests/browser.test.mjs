// Browser test for explorer.js in real headless Chrome, driven over the DevTools protocol (CDP).
//
// Contract 1.3, ruling D4 B: what the Node component test cannot check, because it has no layout and no real
// events: the example page loads with no console error; the Passages view's filters and pages work with real DOM
// events; focus stays usable when a pager button becomes disabled; a code links to its level in the Codebook view;
// Tab reaches the view links; nothing overflows at 390 px. It takes screenshots of the Passages and Codebook views
// at 390 px and 1280 px.
//
// No dependencies: Node 22 or later (global WebSocket and fetch) and an installed Chrome or Chromium. Nothing is
// downloaded. The example is served from 127.0.0.1 by a small static server (ES modules do not load from file://).
//
// Run:   node templates/bibliography-explorer/tests/browser.test.mjs [--out <dir>]
// Chrome is $CHROME, else google-chrome, google-chrome-stable, chromium or chromium-browser on PATH, else the
// macOS application. Screenshots go to --out, or to a new folder in the OS temp folder; the path is printed.
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const TEMPLATE = path.resolve(here, "..");
const STEP_MS = 15000;       // every single wait
const TOTAL_MS = 180000;     // the whole run
const WIDTHS = [390, 1280];

let failures = 0;
const ok = (cond, msg) => { console.log(`${cond ? "PASS" : "FAIL"} ${msg}`); if (!cond) failures++; };
const fail = (msg) => { throw new Error(msg); };

// ---------------------------------------------------------------------------- environment
function findChrome() {
  if (process.env.CHROME) return existsSync(process.env.CHROME) ? process.env.CHROME : null;
  for (const name of ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]) {
    for (const dir of (process.env.PATH || "").split(path.delimiter)) {
      const candidate = path.join(dir, name);
      if (dir && existsSync(candidate)) return candidate;
    }
  }
  const mac = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
  return existsSync(mac) ? mac : null;
}

function outDir() {
  const k = process.argv.indexOf("--out");
  if (k !== -1) {
    if (!process.argv[k + 1]) fail("--out needs a folder");
    mkdirSync(process.argv[k + 1], { recursive: true });
    return path.resolve(process.argv[k + 1]);
  }
  return mkdtempSync(path.join(os.tmpdir(), "bibx-screenshots-"));
}

const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css",
  ".json": "application/json" };

// Serves the template folder, read-only, on 127.0.0.1 at a free port.
function serve() {
  const server = http.createServer((req, res) => {
    let rel;
    try {
      rel = decodeURIComponent(new URL(req.url, "http://x").pathname);
    } catch {                                // a malformed % escape: refuse it, do not end the run
      res.writeHead(400).end("bad request");
      return;
    }
    if (rel === "/favicon.ico") {            // the browser asks for one on its own; the example has none
      res.writeHead(204).end();
      return;
    }
    if (rel.endsWith("/")) rel += "index.html";
    const file = path.resolve(TEMPLATE, `.${rel}`);
    if (!file.startsWith(TEMPLATE + path.sep) || !existsSync(file) || !statSync(file).isFile()) {
      res.writeHead(404).end("not found");
      return;
    }
    res.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream",
      "cache-control": "no-store" });
    res.end(readFileSync(file));
  });
  return new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => resolve(server));
  });
}

function launch(chrome, profile) {
  const args = ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run",
    "--no-default-browser-check", "--disable-gpu", "--disable-extensions", "--hide-scrollbars",
    // no traffic of Chrome's own (component updates, field trials, sync): the test needs only 127.0.0.1
    "--disable-background-networking", "--disable-component-update", "about:blank"];
  // Ubuntu runners restrict the unprivileged user namespaces Chrome's sandbox needs. The page is this
  // repository's own example, served from 127.0.0.1, so the sandbox is dropped on Linux only.
  if (process.platform === "linux") args.unshift("--no-sandbox");
  // Its own process group, so cleanup can end Chrome's helper processes too (they write to the profile).
  const proc = spawn(chrome, args, { stdio: ["ignore", "ignore", "pipe"], detached: process.platform !== "win32" });
  const url = new Promise((resolve, reject) => {
    let seen = "";
    const timer = setTimeout(() => reject(new Error(`Chrome printed no DevTools URL within ${STEP_MS} ms:\n${seen}`)),
      STEP_MS);
    proc.stderr.on("data", (chunk) => {
      seen += chunk;
      const m = /DevTools listening on (ws:\/\/\S+)/.exec(seen);
      if (m) { clearTimeout(timer); resolve(m[1]); }
    });
    proc.once("exit", (code) => { clearTimeout(timer); reject(new Error(`Chrome exited (${code}) before it was ready:\n${seen}`)); });
    proc.once("error", (e) => { clearTimeout(timer); reject(e); });
  });
  return { proc, url };
}

// ---------------------------------------------------------------------------- a minimal CDP client
class CDP {
  constructor(ws) {
    this.ws = ws; this.id = 0; this.pending = new Map(); this.listeners = [];
    ws.addEventListener("message", (e) => {
      const msg = JSON.parse(e.data);
      if (msg.id !== undefined && this.pending.has(msg.id)) {
        const { resolve, reject, timer, method } = this.pending.get(msg.id);
        this.pending.delete(msg.id); clearTimeout(timer);
        if (msg.error) reject(new Error(`${method}: ${msg.error.message}`)); else resolve(msg.result);
      } else if (msg.method) {
        for (const l of [...this.listeners]) l(msg);
      }
    });
  }

  static open(url) {
    return new Promise((resolve, reject) => {
      const ws = new WebSocket(url);
      const timer = setTimeout(() => reject(new Error(`no DevTools connection within ${STEP_MS} ms`)), STEP_MS);
      ws.addEventListener("open", () => { clearTimeout(timer); resolve(new CDP(ws)); });
      ws.addEventListener("error", () => { clearTimeout(timer); reject(new Error(`cannot connect to ${url}`)); });
    });
  }

  send(method, params = {}, sessionId) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => { this.pending.delete(id); reject(new Error(`${method}: no answer within ${STEP_MS} ms`)); },
        STEP_MS);
      this.pending.set(id, { resolve, reject, timer, method });
      this.ws.send(JSON.stringify(sessionId ? { id, method, params, sessionId } : { id, method, params }));
    });
  }

  on(fn) { this.listeners.push(fn); }
  close() { try { this.ws.close(); } catch { /* already closed */ } }
}

// ---------------------------------------------------------------------------- the page
async function page(cdp) {
  const { targetId } = await cdp.send("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await cdp.send("Target.attachToTarget", { targetId, flatten: true });
  const send = (method, params) => cdp.send(method, params, sessionId);
  const problems = [];
  cdp.on((msg) => {
    if (msg.sessionId !== sessionId) return;
    if (msg.method === "Runtime.exceptionThrown") problems.push(`exception: ${msg.params.exceptionDetails.text} ${(msg.params.exceptionDetails.exception || {}).description || ""}`);
    if (msg.method === "Runtime.consoleAPICalled" && ["error", "assert"].includes(msg.params.type)) {
      problems.push(`console.${msg.params.type}: ${msg.params.args.map((a) => a.value ?? a.description).join(" ")}`);
    }
    if (msg.method === "Log.entryAdded" && msg.params.entry.level === "error") problems.push(`log: ${msg.params.entry.text} ${msg.params.entry.url || ""}`);
  });
  await send("Runtime.enable");
  await send("Log.enable");
  await send("Page.enable");

  // Evaluates an expression in the page; a thrown error or a rejected promise fails the test with its text.
  async function evaluate(expression) {
    const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) fail(`in the page: ${r.exceptionDetails.text} ${(r.exceptionDetails.exception || {}).description || ""}\n  ${expression}`);
    return r.result.value;
  }

  async function until(expression, what) {
    const end = Date.now() + STEP_MS;
    while (Date.now() < end) {
      if (await evaluate(`Boolean(${expression})`)) return;
      await new Promise((r) => setTimeout(r, 100));
    }
    fail(`timed out after ${STEP_MS} ms waiting for ${what}`);
  }

  async function key(name, code, keyCode) {
    for (const type of ["keyDown", "keyUp"]) {
      await send("Input.dispatchKeyEvent", { type, key: name, code, windowsVirtualKeyCode: keyCode,
        ...(type === "keyDown" && name === "Enter" ? { text: "\r" } : {}) });
    }
  }

  async function width(px) {
    await send("Emulation.setDeviceMetricsOverride", { width: px, height: 900, deviceScaleFactor: 1, mobile: px < 600 });
  }

  async function screenshot(file, px) {
    const { data } = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: false });
    const png = Buffer.from(data, "base64");
    writeFileSync(file, png);
    const signature = png.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]));
    ok(signature && png.subarray(12, 16).toString("latin1") === "IHDR" && png.readUInt32BE(16) === px,
      `${path.basename(file)} is a PNG ${px} px wide`);
  }

  return { send, evaluate, until, key, width, screenshot, problems };
}

// Page-side helpers, defined once in the page.
const HELPERS = `
window.bibxTest = {
  text: (sel) => [...document.querySelectorAll(sel)].map((n) => n.textContent.trim()),
  button: (text) => [...document.querySelectorAll("#explorer button")].find((b) => b.textContent.trim() === text),
  click(text) { const b = this.button(text); if (!b) throw new Error("no button " + JSON.stringify(text)); b.click(); },
  choose(suffix, value) {
    const s = [...document.querySelectorAll("#explorer select")].find((n) => n.id.endsWith(suffix));
    if (!s) throw new Error("no select " + suffix);
    s.value = value; s.dispatchEvent(new Event("change", { bubbles: true }));
  },
  passages: () => [...document.querySelectorAll(".bibx-passage")].length,
  count: () => document.querySelector(".bibx-view p[aria-live]").textContent,
  heading: () => document.querySelector("[data-bibx-heading]").textContent,
  active: () => (document.activeElement ? document.activeElement.textContent.trim() : ""),
  overflow: () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
};
true`;

// ---------------------------------------------------------------------------- the checks
async function run(p, base, out) {
  await p.width(1280);
  await p.send("Page.navigate", { url: `${base}/example/` });
  await p.until("window.explorer && document.querySelector('.bibx')", "the example to mount");
  await p.evaluate(HELPERS);
  ok(p.problems.length === 0, `the example page loads with no console error or exception${p.problems.length ? `: ${p.problems.join("; ")}` : ""}`);

  // The period list.
  const periods = await p.evaluate(`bibxTest.text(".bibx-list .bibx-row-main")`);
  ok(periods.includes("Charter years") && periods.includes("All passages (6)") && periods.includes("Codebook"),
    "the period list shows the periods, All passages and Codebook");

  // Keyboard: Tab reaches the view links.
  await p.evaluate(`document.activeElement && document.activeElement.blur(), true`);
  const reached = [];
  for (let k = 0; k < 30; k++) {
    await p.key("Tab", "Tab", 9);
    reached.push(await p.evaluate("bibxTest.active()"));
  }
  ok(reached.includes("All passages (6)") && reached.includes("Codebook") && reached.some((t) => t.startsWith("Charter years")),
    "Tab reaches the period links and the All passages and Codebook links");
  await p.evaluate(`(document.activeElement.textContent.trim() === "Codebook" ? null : bibxTest.button("All passages (6)").focus(), true)`);
  await p.key("Enter", "Enter", 13);
  await p.until(`bibxTest.heading() === "Passages"`, "Enter on All passages to open the Passages view");
  ok(true, "Enter on a focused link opens the Passages view");

  // Passages view: filters change what is shown.
  const shown = async () => [await p.evaluate("bibxTest.passages()"), await p.evaluate("bibxTest.count()")];
  let [n, count] = await shown();
  ok(n === 6 && count.includes("1–6 of 6"), `all six passages are shown (${n}; "${count}")`);
  await p.evaluate(`bibxTest.choose("-attribution", "disputed"), true`);
  [n, count] = await shown();
  ok(n === 1 && count.includes("of 1 (6 in all)"), `the attribution filter (${n}; "${count}")`);
  await p.evaluate(`bibxTest.choose("-attribution", ""), bibxTest.choose("-counted", "false"), true`);
  [n] = await shown();
  ok(n === 2, `the counted filter (${n})`);
  await p.evaluate(`bibxTest.choose("-counted", ""), bibxTest.choose("-attr-genre", "minute"), true`);
  [n] = await shown();
  ok(n === 2, `a passage-attribute filter (${n})`);
  await p.evaluate(`bibxTest.choose("-attr-genre", ""), bibxTest.choose("-period", "late"), true`);
  [n] = await shown();
  ok(n === 1, `the period filter (${n})`);
  await p.evaluate(`bibxTest.choose("-period", ""), true`);
  [n] = await shown();
  ok(n === 6, "clearing the filters shows every passage again");

  for (const px of WIDTHS) {
    await p.width(px);
    await p.evaluate("window.scrollTo(0, 0), true");
    ok(await p.evaluate("bibxTest.overflow()") <= 0, `the Passages view does not overflow at ${px} px`);
    await p.screenshot(path.join(out, `passages-${px}.png`), px);
  }

  // Codebook: a code on a person's page lands on its level.
  await p.width(1280);
  await p.evaluate(`window.explorer.show({ view: "person", id: "ada-wickmere" }), true`);
  await p.evaluate(`[...document.querySelectorAll("#explorer button.bibx-value")].find((b) => b.textContent === "Yes").click(), true`);
  await p.until(`bibxTest.heading() === "Codebook"`, "the code link to open the Codebook view");
  const outcomes = await p.evaluate(`bibxTest.text(".bibx-outcome h3")`);
  ok(outcomes.some((t) => t.startsWith("Held guild office")) && outcomes.some((t) => t.startsWith("Kept the pattern book")),
    "the Codebook view lists the outcomes");
  ok(await p.evaluate(`bibxTest.text("li[aria-current=true]").join("|")`) === "Yes yes", "the code's level is marked");
  ok((await p.evaluate("bibxTest.active()")).startsWith("Held guild office"), "focus moves to that outcome's heading");
  for (const px of WIDTHS) {
    await p.width(px);
    await p.evaluate("window.scrollTo(0, 0), true");
    ok(await p.evaluate("bibxTest.overflow()") <= 0, `the Codebook view does not overflow at ${px} px`);
    await p.screenshot(path.join(out, `codebook-${px}.png`), px);
  }

  // Paging, with 450 passages: the page is remounted with a copy of the example data.
  await p.width(1280);
  await p.evaluate(`(async () => {
    const { mount } = await import("../explorer.js");
    const data = await (await fetch("./explorer-data.json")).json();
    const base = data.passages[0];
    data.passages = Array.from({ length: 450 }, (_, k) => ({ ...base, passage_id: "pb-" + String(k).padStart(3, "0") }));
    window.explorer.destroy();
    window.explorer = mount(document.getElementById("explorer"), data, { initial: { view: "passages" } });
    return true;
  })()`);
  await p.until(`bibxTest.passages() === 200`, "the first page of 200 passages");
  ok((await p.evaluate("bibxTest.count()")).includes("1–200 of 450"), "the first page holds passages 1 to 200 of 450");
  ok(await p.evaluate(`bibxTest.button("Previous").disabled`), "Previous is disabled on the first page");
  await p.evaluate(`bibxTest.button("Next").focus(), true`);
  await p.key("Enter", "Enter", 13);
  await p.until(`bibxTest.count().includes("201–400")`, "the second page");
  ok(await p.evaluate("bibxTest.active()") === "Next", "Next keeps focus while it is still enabled");
  await p.key("Enter", "Enter", 13);
  await p.until(`bibxTest.count().includes("401–450")`, "the last page");
  ok(await p.evaluate("bibxTest.passages()") === 50 && await p.evaluate(`bibxTest.button("Next").disabled`),
    "the last page holds 50 passages and Next is disabled");
  ok(await p.evaluate("bibxTest.active()") === "Previous", "focus moved from the disabled Next to Previous");
  await p.key("Enter", "Enter", 13);
  await p.key("Enter", "Enter", 13);
  await p.until(`bibxTest.count().includes("1–200")`, "back to the first page");
  ok(await p.evaluate("bibxTest.active()") === "Next", "focus moved from the disabled Previous to Next");

  ok(p.problems.length === 0, `no console error or exception during the run${p.problems.length ? `: ${p.problems.join("; ")}` : ""}`);
}

// ---------------------------------------------------------------------------- main
async function main() {
  const chrome = findChrome();
  if (!chrome) fail("no Chrome found: set CHROME, or put google-chrome or chromium on PATH");
  const major = Number(process.versions.node.split(".")[0]);
  if (major < 22 || typeof WebSocket !== "function") fail(`Node 22 or later is needed (global WebSocket); this is ${process.version}`);
  const out = outDir();
  const profile = mkdtempSync(path.join(os.tmpdir(), "bibx-chrome-profile-"));
  let server = null, browser = null, cdp = null;
  const guard = setTimeout(() => { console.log(`FAIL the run took longer than ${TOTAL_MS} ms`); cleanup().finally(() => process.exit(1)); }, TOTAL_MS);
  async function cleanup() {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    if (browser && browser.proc.exitCode === null) {
      const exited = new Promise((r) => browser.proc.once("exit", r));
      // Close Chrome the orderly way first, so it ends its helper processes itself; then kill the whole group.
      if (cdp) await Promise.race([cdp.send("Browser.close").catch(() => {}), sleep(3000)]);
      await Promise.race([exited, sleep(5000)]);
      if (browser.proc.exitCode === null) {
        try { process.kill(-browser.proc.pid, "SIGKILL"); } catch { browser.proc.kill("SIGKILL"); }
        await Promise.race([exited, sleep(5000)]);
      }
    }
    if (cdp) cdp.close();
    if (server) await new Promise((r) => server.close(r));
    // A helper that outlived the browser can still write a file after a removal, so remove until it stays gone.
    for (let k = 0; k < 50 && existsSync(profile); k++) {
      try { rmSync(profile, { recursive: true, force: true }); } catch { /* retried below */ }
      await sleep(200);
    }
  }
  try {
    server = await serve();
    const base = `http://127.0.0.1:${server.address().port}`;
    browser = launch(chrome, profile);
    cdp = await CDP.open(await browser.url);
    console.log(`Chrome: ${(await cdp.send("Browser.getVersion")).product}`);
    await run(await page(cdp), base, out);
  } catch (e) {
    ok(false, e.message);
  } finally {
    clearTimeout(guard);
    await cleanup();
  }
  ok(!existsSync(profile), "the temporary Chrome profile was removed");
  console.log(`screenshots: ${out}`);
  console.log(failures ? `${failures} failure(s)` : "all passed");
  process.exit(failures ? 1 : 0);
}

main();
