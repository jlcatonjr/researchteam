// Component test for explorer.js in Node, with a minimal DOM shim (no browser, no dependencies; the shim is
// the concept map's, templates/concept-map/tests/component.test.mjs, plus querySelector and replaceChildren).
// It checks what needs no layout: the version check (a newer minor version is refused with a message shown in
// the page, ruling C8); that the 1.2 fields are shown: attribution and counted on evidence (C1, C4), split and
// rollup_rule on codes (C2, C3), and the passages behind a piece of evidence (C5); and contract 1.3: the
// Passages view with its filters, order and pages (D2, D1), and the Codebook view with the links from codes (D3).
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
for (const v of ["1.0", "1.1", "1.2", "1.3"]) ok(versionProblem(withVersion(v)) === null, `opens a ${v} file`);
for (const v of ["1.4", "1.10", "2.0", "0.9", "1", "x"]) ok(typeof versionProblem(withVersion(v)) === "string", `refuses a ${v} file`);
ok(versionProblem({ ...example, schema: "other" }) !== null, "refuses another schema");

{
  const host = new Node_("div");
  let thrown = null;
  try { mount(host, withVersion("1.4")); } catch (e) { thrown = e; }
  const alert = host.all((n) => n.getAttribute("role") === "alert");
  ok(thrown !== null, "mount throws on a newer minor version");
  ok(alert.length === 1 && /1\.4/.test(alert[0].textContent) && /newer than this page/.test(alert[0].textContent),
    "and shows a visible message in the page");
  ok(host.all((n) => n.classList.contains("bibx")).length === 0, "and shows none of the file");
}

// ---- a 1.1 file still renders
const as11 = () => {
  const data = structuredClone(withVersion("1.1"));
  delete data.passages; delete data.codebook; delete data.vocab.passage_attributes; delete data.meta.counts.passages;
  return data;
};
{
  const host = new Node_("div");
  mount(host, as11(), { initial: { view: "person", id: "ada-wickmere" } });
  const text = host.textContent;
  ok(!/Attribution|Not counted|Passages \(/.test(text), "a file without 1.2 fields shows no 1.2 labels");
  const periodsHost = new Node_("div");
  mount(periodsHost, as11());
  ok(!/All passages|Codebook/.test(periodsHost.textContent), "a file without 1.3 data offers no Passages or Codebook view");
  let thrown = null;
  try { mount(new Node_("div"), as11(), { initial: { view: "passages" } }); } catch (e) { thrown = e; }
  ok(thrown !== null, "a Passages target is refused for a file without passages");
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

// ---- contract 1.3: the Passages view (D1, D2)
const buttons = (host, text) => host.all((n) => n.tagName === "button" && n.textContent === text);
const select = (host, suffix) => host.all((n) => n.tagName === "select" && n.attrs.id.endsWith(suffix))[0];
const choose = (host, suffix, value) => select(host, suffix).listeners.change.forEach((f) => f({ target: { value } }));
// The passage id of each entry of the Passages view, in order (not those listed under its evidence).
const passageIds = (host) => host.all((n) => n.tagName === "li" && n.classList.contains("bibx-passage")).map((li) => {
  const dl = li.children[0].children;
  return dl[dl.findIndex((n) => n.tagName === "dt" && n.textContent === "Passage") + 1].textContent;
});
{
  const host = new Node_("div");
  const seen = [];
  const ex = mount(host, example, { onNavigate: (t) => seen.push(t) });
  ok(buttons(host, "All passages (6)").length === 1 && buttons(host, "Codebook").length === 1,
    "the period list leads to the Passages and Codebook views");
  buttons(host, "All passages (6)")[0].listeners.click[0]();
  ok(seen.at(-1).view === "passages", "onNavigate is told of the Passages view");
  ok(JSON.stringify(passageIds(host)) === JSON.stringify(["pa-05", "pa-04", "pa-06", "pa-01", "pa-02", "pa-03"]),
    "passages are sorted by person name (sort name, as in the period list), then passage id");
  ok(host.textContent.includes("Kind of passage") && host.textContent.includes("Reference entry")
    && host.textContent.includes("A scribe's hand"), "a passage's attributes are shown with their labels");
  ok(host.textContent.includes("1–6 of 6") && host.textContent.includes("Page 1 of 1"), "the count and page are shown");
  choose(host, "-attribution", "disputed");
  ok(JSON.stringify(passageIds(host)) === '["pa-03"]', "filter by attribution");
  choose(host, "-attribution", "");
  choose(host, "-counted", "false");
  ok(JSON.stringify(passageIds(host)) === '["pa-05","pa-03"]', "filter by counted");
  ok(host.textContent.includes("1–2 of 2 (6 in all)"), "the count says how many match of all");
  choose(host, "-counted", "");
  choose(host, "-attr-genre", "minute");
  ok(JSON.stringify(passageIds(host)) === '["pa-04","pa-02"]', "filter by a passage attribute");
  choose(host, "-attr-hand", "scribe");
  ok(JSON.stringify(passageIds(host)) === '["pa-02"]', "filters combine");
  choose(host, "-attr-hand", "own");
  ok(passageIds(host).length === 0 && host.textContent.includes("No passage matches."), "no match is said plainly");
  choose(host, "-attr-genre", ""); choose(host, "-attr-hand", "");
  choose(host, "-period", "late");
  ok(JSON.stringify(passageIds(host)) === '["pa-06"]', "filter by the period of the passage's person");
  choose(host, "-period", "");
  const labels = host.all((n) => n.tagName === "label").map((n) => n.getAttribute("for"));
  ok(host.all((n) => n.tagName === "select").every((sel) => labels.includes(sel.attrs.id)), "every filter has a label");
  ex.show({ view: "periods" });
  ex.show({ view: "passages" });
  ok(passageIds(host).length === 6, "the filters are kept between visits, here all cleared");
}

// ---- paging: 200 to a page
{
  const data = structuredClone(example);
  const base = data.passages[0];
  data.passages = Array.from({ length: 450 }, (_, k) => ({ ...base, passage_id: `pb-${String(k).padStart(3, "0")}` }));
  const host = new Node_("div");
  mount(host, data, { initial: { view: "passages" } });
  const [prev] = buttons(host, "Previous");
  const [next] = buttons(host, "Next");
  const focused = [];
  prev.focus = () => focused.push("prev");
  next.focus = () => focused.push("next");
  ok(passageIds(host).length === 200 && host.textContent.includes("1–200 of 450") && prev.disabled === true,
    "the first page holds 200 passages and cannot go back");
  next.listeners.click[0]();
  ok(passageIds(host)[0] === "pb-200" && host.textContent.includes("Page 2 of 3"), "the next page starts at the 201st");
  next.listeners.click[0]();
  ok(passageIds(host).length === 50 && host.textContent.includes("401–450 of 450") && next.disabled === true,
    "the last page holds the rest and cannot go on");
  ok(JSON.stringify(focused) === '["prev"]', "when Next becomes disabled, focus moves to Previous");
  prev.listeners.click[0](); prev.listeners.click[0]();
  ok(prev.disabled === true && focused.at(-1) === "next", "when Previous becomes disabled, focus moves to Next");
  choose(host, "-counted", "true");
  ok(host.textContent.includes("Page 1 of 3"), "a filter change returns to the first page");
}

// ---- contract 1.3: the Codebook view and the links from codes (D3)
{
  const host = new Node_("div");
  const seen = [];
  mount(host, example, { initial: { view: "person", id: "ada-wickmere" }, onNavigate: (t) => seen.push(t) });
  const yes = buttons(host, "Yes");
  ok(yes.length === 1, "a code whose key is a codebook outcome is a link");
  const codeLinks = host.all((n) => n.tagName === "button" && n.classList.contains("bibx-value")).map((n) => n.textContent);
  ok(JSON.stringify(codeLinks) === '["Yes","Not established"]',
    "only codes whose key is a codebook outcome are links (not the period code)");
  yes[0].listeners.click[0]();
  ok(JSON.stringify(seen.at(-1)) === JSON.stringify({ view: "codebook", key: "is-master", value: "Yes" }),
    "the link opens the codebook at that outcome and value");
  const text = host.textContent;
  ok(text.includes("Held guild office") && text.includes("Kept the pattern book"), "the outcomes are listed");
  ok(text.includes("Opened from the code: Yes"), "the code it was opened from is named");
  const current = host.all((n) => n.getAttribute("aria-current") === "true" && n.tagName === "li");
  ok(current.length === 1 && current[0].textContent.startsWith("Yes"), "that code's level is marked");
  ok(text.includes("Projects/lantern-guild/codebooks/is-master.md") && /SHA-256 [0-9a-f]{64}/.test(text),
    "the codebook file is named by path and SHA-256");
  ok(text.includes("sometimes → once") && text.includes("NA"), "merges and NA codes are shown");
  const levels = host.all((n) => n.tagName === "li" && n.classList.contains("bibx-level")).map((n) => n.textContent);
  ok(levels.slice(2).join("|") === "Never never|Once once|Often often", "levels are shown in their order");
  let thrown = null;
  try { mount(new Node_("div"), example, { initial: { view: "codebook", key: "no-such-outcome" } }); } catch (e) { thrown = e; }
  ok(thrown !== null, "a codebook target with an unknown key is refused");
}

console.log(failures ? `${failures} failure(s)` : "all passed");
process.exit(failures ? 1 : 0);
