// Component test for explorer.js in Node, with a minimal DOM shim (no browser, no dependencies; the shim is
// the concept map's, templates/concept-map/tests/component.test.mjs, plus querySelector and replaceChildren).
// It checks what needs no layout: the version check of contract 1.2 (a newer minor version is refused with a
// message shown in the page, ruling C8), and that the 1.2 fields are shown: attribution and counted on
// evidence (C1, C4), split and rollup_rule on codes (C2, C3), and the passages behind a piece of evidence (C5).
// Run: node templates/bibliography-explorer/tests/component.test.mjs
// Layout and appearance are checked in a browser, by hand.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));

class ClassList {
  constructor(el) { this.el = el; }
  _get() { return new Set((this.el.attrs.class || "").split(/\s+/).filter(Boolean)); }
  contains(c) { return this._get().has(c); }
}
class Node_ {
  constructor(tag) { this.tagName = tag; this.attrs = {}; this.children = []; this.parentNode = null; this.listeners = {}; this._text = ""; this.classList = new ClassList(this); }
  get className() { return this.attrs.class || ""; }
  set className(v) { this.attrs.class = v; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return k in this.attrs ? this.attrs[k] : null; }
  appendChild(c) { c.parentNode = this; this.children.push(c); return c; }
  append(...cs) { cs.forEach((c) => this.appendChild(typeof c === "string" ? document.createTextNode(c) : c)); }
  replaceChildren(...cs) { this.children = []; cs.filter((c) => c !== null && c !== undefined).forEach((c) => this.appendChild(c)); }
  remove() { if (this.parentNode) this.parentNode.children = this.parentNode.children.filter((c) => c !== this); this.parentNode = null; }
  set textContent(v) { this.children = []; this._text = String(v); }
  get textContent() { return this._text + this.children.map((c) => c.textContent).join(""); }
  addEventListener(t, f) { (this.listeners[t] ||= []).push(f); }
  all(pred, out = []) { for (const c of this.children) { if (pred(c)) out.push(c); c.all(pred, out); } return out; }
  querySelector(sel) { const attr = sel.replace(/^\[|\]$/g, ""); return this.all((n) => attr in n.attrs)[0] || null; }
  focus() {}
  get innerHTML() { throw new Error("innerHTML must not be used"); }
  set innerHTML(v) { throw new Error("innerHTML must not be used"); }
}
globalThis.document = {
  createElement: (t) => new Node_(t),
  createTextNode: (t) => { const n = new Node_("#text"); n._text = String(t); return n; },
};

const { mount, versionProblem } = await import(path.join(here, "..", "explorer.js"));
const example = JSON.parse(readFileSync(path.join(here, "..", "example", "explorer-data.json"), "utf8"));
let failures = 0;
const ok = (cond, msg) => { console.log(`${cond ? "PASS" : "FAIL"} ${msg}`); if (!cond) failures++; };
const withVersion = (v) => ({ ...example, schema_version: v });

// ---- C8: the version check
for (const v of ["1.0", "1.1", "1.2"]) ok(versionProblem(withVersion(v)) === null, `opens a ${v} file`);
for (const v of ["1.3", "1.10", "2.0", "0.9", "1", "x"]) ok(typeof versionProblem(withVersion(v)) === "string", `refuses a ${v} file`);
ok(versionProblem({ ...example, schema: "other" }) !== null, "refuses another schema");

{
  const host = new Node_("div");
  let thrown = null;
  try { mount(host, withVersion("1.3")); } catch (e) { thrown = e; }
  const alert = host.all((n) => n.getAttribute("role") === "alert");
  ok(thrown !== null, "mount throws on a newer minor version");
  ok(alert.length === 1 && /1\.3/.test(alert[0].textContent) && /newer than this page/.test(alert[0].textContent),
    "and shows a visible message in the page");
  ok(host.all((n) => n.classList.contains("bibx")).length === 0, "and shows none of the file");
}

// ---- a 1.1 file and the unchanged example still render
{
  const host = new Node_("div");
  mount(host, withVersion("1.1"), { initial: { view: "person", id: "ada-wickmere" } });
  const text = host.textContent;
  ok(!/Attribution|Not counted|Passages \(/.test(text), "a file without 1.2 fields shows no 1.2 labels");
}

// ---- C1-C5: the 1.2 fields are shown
{
  const data = structuredClone(example);
  const ev3 = data.evidence.find((e) => e.id === "ev-003");
  Object.assign(ev3, { attribution: "disputed", counted: false, not_counted_reason: "attribution-disputed" });
  data.evidence.find((e) => e.id === "ev-001").attribution = "secure";
  const ada = data.persons.find((p) => p.id === "ada-wickmere");
  ada.codes.push({ key: "is-master", label: "Held guild office", value_label: "mixed", established: true,
    split: "practice=gift", rollup_rule: "mixed-if-conflict", evidence_ids: ["ev-004"] });
  data.passages = [{ unit_id: "ada-wickmere", passage_id: "p-02", evidence_id: "ev-003", person_id: "ada-wickmere",
    attribution: "disputed", counted: false, not_counted_reason: "attribution-disputed" }];
  const host = new Node_("div");
  mount(host, data, { initial: { view: "person", id: "ada-wickmere" } });
  const text = host.textContent;
  ok(text.includes("Attribution") && text.includes("secure") && text.includes("disputed"), "attribution is shown on evidence (C1)");
  ok(text.includes("Not counted: attribution-disputed"), "a row that is not counted is marked, with its reason (C4)");
  ok(text.includes("Split: practice=gift"), "a code's split is shown (C2)");
  ok(text.includes("Rollup rule: mixed-if-conflict") && text.includes("mixed"), "a mixed code and its rollup rule are shown (C3)");
  ok(text.includes("Passages (1)") && text.includes("p-02"), "the passages behind a piece of evidence are shown (C5)");
}

console.log(failures ? `${failures} failure(s)` : "all passed");
process.exit(failures ? 1 : 0);
