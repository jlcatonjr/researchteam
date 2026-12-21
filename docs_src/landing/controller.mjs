// Production controller for the unified ResearchTeam Obsidian Signal landing page.

import {
  LAYER_PROOFS,
  UPDATE_MODES,
  TOPOLOGIES,
  TOPOLOGY_ORDER,
  PROVENANCE_ACTIONS,
  AUDIENCES,
  DOCS_NAV,
  GLOSSARY,
  HONEST_CEILING_TEXT,
  esc,
  loadApiCliData,
  parseExplorerHash,
  evaluateProvenance,
  renderPipelineSvg,
  renderOwnershipMatrixHtml,
  renderSymbolDetailHtml,
} from "./runtime.mjs";

export function mountLanding({ defaultTheme = "dark" } = {}) {
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => [...document.querySelectorAll(s)];

  const root = document.documentElement;
  if (!root.getAttribute("data-theme")) root.setAttribute("data-theme", defaultTheme);
  function isDark() {
    return root.getAttribute("data-theme") === "dark";
  }

  const themeBtn = $("#theme-toggle");
  function syncThemeLabel() {
    if (!themeBtn) return;
    themeBtn.textContent = isDark() ? "Light" : "Dark";
    themeBtn.setAttribute("aria-label", `Switch to ${isDark() ? "light" : "dark"} mode`);
  }
  syncThemeLabel();
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      root.setAttribute("data-theme", isDark() ? "light" : "dark");
      syncThemeLabel();
      redrawTopology();
    });
  }

  const ceilingEl = $("#a-ceiling-text");
  if (ceilingEl) ceilingEl.textContent = HONEST_CEILING_TEXT;

  // Shared Workflow & Layer Topology State
  const sim = {
    topoId: "empirical",
    modeId: "update-full",
    stageIdx: 0,
    selectedStageId: "init",
    timer: null,
  };

  // 5-View Routing (symmetric with agentteams)
  const VIEWS = ["overview", "topology", "provenance", "api", "docs"];
  function showView(v, pushHash = true) {
    if (!VIEWS.includes(v)) v = "overview";
    VIEWS.forEach((id) => {
      const el = $(`#view-${id}`);
      if (el) el.hidden = id !== v;
    });
    $$(".mode-nav button").forEach((b) => {
      if (b.dataset.view === v) b.setAttribute("aria-current", "page");
      else b.removeAttribute("aria-current");
    });
    if (v !== "overview" && v !== "topology") stopPlay();
    if (v === "overview" || v === "topology") redrawTopology();
    if (pushHash) {
      const nextHash = `#/${v}${v === "topology" ? "/" + sim.topoId : ""}`;
      if (location.hash !== nextHash) history.pushState(null, "", nextHash);
    }
    const h = $(`#view-${v} h1, #view-${v} h2`);
    if (h) h.focus({ preventScroll: true });
  }
  $$(".mode-nav button").forEach((b) => b.addEventListener("click", () => showView(b.dataset.view)));
  $$("[data-go]").forEach((el) =>
    el.addEventListener("click", (e) => {
      e.preventDefault();
      showView(el.dataset.go);
      window.scrollTo({ top: 0 });
    })
  );

  // Copy install command
  const copyBtn = $("#copy-install");
  const installCmd = 'pip install "researchteam[update] @ git+https://github.com/jlcatonjr/researchteam.git@v1.7.2"';
  if (copyBtn) {
    copyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(installCmd);
        copyBtn.textContent = "Copied";
      } catch {
        copyBtn.textContent = "Copy";
      }
      setTimeout(() => {
        copyBtn.textContent = "Copy";
      }, 1400);
    });
  }

  // Hero Live Two-Layer Ownership Proof
  $$("[data-hero-layer]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const res = LAYER_PROOFS[btn.dataset.heroLayer];
      const out = $("#hero-proof-out");
      if (!out || !res) return;
      out.className = "proof-out " + res.cls;
      out.textContent = `${res.verdict} [${res.rule}] — ${res.owner}. ${res.detail}`;
    });
  });

  // 4-Audience Switcher
  const audTabs = $("#a-aud-tabs");
  if (audTabs) {
    Object.values(AUDIENCES).forEach((a) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = a.label;
      b.dataset.aud = a.id;
      b.addEventListener("click", () => selectAud(a.id));
      audTabs.appendChild(b);
    });
  }
  function selectAud(id) {
    const a = AUDIENCES[id];
    if (!a) return;
    $$("#a-aud-tabs button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.aud === id)));
    $("#a-aud-title").textContent = `${a.label} — ${a.tagline}`;
    $("#a-aud-summary").textContent = a.summary;
    $("#a-aud-code").textContent = a.snippet;
    $("#a-aud-links").innerHTML = a.nextLinks
      .map(
        (l) =>
          `<a class="btn sm" href="${esc(l.href)}"${l.external ? ' target="_blank" rel="noopener noreferrer"' : ""}>${esc(l.label)} ↗</a>`
      )
      .join("");
  }
  selectAud("solo");

  // Populate Workflow Archetype & Update Mode controls
  const heroTabs = $("#hero-topo-tabs");
  const tSelect = $("#t-select");
  const tMode = $("#t-mode");
  if (heroTabs) {
    TOPOLOGY_ORDER.forEach((id) => {
      const t = TOPOLOGIES[id];
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = t.label;
      b.dataset.tid = id;
      b.addEventListener("click", () => initTopology(id));
      heroTabs.appendChild(b);
    });
  }
  if (tSelect) {
    TOPOLOGY_ORDER.forEach((id) => {
      const o = document.createElement("option");
      o.value = id;
      o.textContent = TOPOLOGIES[id].label;
      tSelect.appendChild(o);
    });
    tSelect.addEventListener("change", () => initTopology(tSelect.value));
  }
  if (tMode) {
    UPDATE_MODES.forEach((m) => {
      const o = document.createElement("option");
      o.value = m.id;
      o.textContent = m.label;
      tMode.appendChild(o);
    });
    tMode.addEventListener("change", () => {
      sim.modeId = tMode.value;
      redrawTopology();
    });
  }

  function stopPlay() {
    if (sim.timer) {
      clearInterval(sim.timer);
      sim.timer = null;
    }
    ["#hero-play", "#t-play"].forEach((s) => {
      const b = $(s);
      if (b) {
        b.textContent = "Play";
        b.setAttribute("aria-pressed", "false");
      }
    });
  }

  function stepTopology() {
    const topo = TOPOLOGIES[sim.topoId];
    sim.stageIdx = (sim.stageIdx + 1) % topo.stages.length;
    sim.selectedStageId = topo.stages[sim.stageIdx].id;
    redrawTopology();
  }

  function togglePlay() {
    if (sim.timer) {
      stopPlay();
      return;
    }
    ["#hero-play", "#t-play"].forEach((s) => {
      const b = $(s);
      if (b) {
        b.textContent = "Pause";
        b.setAttribute("aria-pressed", "true");
      }
    });
    sim.timer = setInterval(stepTopology, 1300);
  }

  function initTopology(id) {
    stopPlay();
    sim.topoId = TOPOLOGIES[id] ? id : "empirical";
    const topo = TOPOLOGIES[sim.topoId];
    sim.modeId = topo.defaultMode;
    sim.stageIdx = 0;
    sim.selectedStageId = topo.stages[0].id;
    if (tSelect) tSelect.value = sim.topoId;
    if (tMode) tMode.value = sim.modeId;
    $$("#hero-topo-tabs button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.tid === sim.topoId)));
    const roleSel = $("#t-role-select");
    if (roleSel) {
      roleSel.innerHTML = topo.stages.map((st) => `<option value="${esc(st.id)}">${esc(st.label)} (${esc(st.layer)})</option>`).join("");
    }
    redrawTopology();
  }

  function bindSvgNodes(container) {
    if (!container) return;
    container.querySelectorAll(".topo-node").forEach((g) => {
      const pick = () => {
        sim.selectedStageId = g.dataset.stageId;
        redrawTopology();
      };
      g.addEventListener("click", pick);
      g.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          pick();
        }
      });
    });
  }

  function redrawTopology() {
    const topo = TOPOLOGIES[sim.topoId];
    const mode = UPDATE_MODES.find((m) => m.id === sim.modeId) || UPDATE_MODES[0];
    const stage = topo.stages[sim.stageIdx];
    const sel = topo.stages.find((st) => st.id === sim.selectedStageId) || stage;
    const svg = renderPipelineSvg(topo, sim.stageIdx, sim.selectedStageId);

    if ($("#hero-question")) $("#hero-question").textContent = topo.question;
    if ($("#hero-world-slot")) {
      $("#hero-world-slot").innerHTML = svg;
      bindSvgNodes($("#hero-world-slot"));
    }
    if ($("#hero-kpis")) {
      $("#hero-kpis").innerHTML = `
        <div class="kpi"><small>Stage</small><strong>${sim.stageIdx + 1} / ${topo.stages.length}</strong></div>
        <div class="kpi"><small>Layer</small><strong style="font-size:0.95rem;">${esc(sel.layer)}</strong></div>
        <div class="kpi"><small>Status</small><strong style="font-size:0.95rem;color:${sel.status === "GATE" ? "var(--warn)" : "var(--ok)"}">${esc(sel.status)}</strong></div>
        <div class="kpi"><small>Owner</small><strong style="font-size:0.82rem;">${esc(sel.owner)}</strong></div>
      `;
    }
    if ($("#hero-stage-note")) $("#hero-stage-note").textContent = sel.detail;

    if ($("#t-question")) $("#t-question").textContent = `${topo.question} (${topo.cliExample})`;
    if ($("#t-world")) {
      $("#t-world").innerHTML = svg;
      bindSvgNodes($("#t-world"));
    }
    if ($("#t-status")) {
      $("#t-status").textContent = `${stage.label} · ${mode.cli}`;
    }
    if ($("#t-role-select")) $("#t-role-select").value = sel.id;
    if ($("#t-inspector")) {
      $("#t-inspector").innerHTML = `
        <div style="display:grid;gap:0.32rem;margin-bottom:0.75rem;">
          <div style="display:flex;justify-content:space-between;border-bottom:1px solid var(--border);padding:0.2rem 0;"><span style="color:var(--muted)">Stage</span><span class="mono">${esc(sel.label)}</span></div>
          <div style="display:flex;justify-content:space-between;border-bottom:1px solid var(--border);padding:0.2rem 0;"><span style="color:var(--muted)">Layer</span><span class="mono">${esc(sel.layer)}</span></div>
          <div style="display:flex;justify-content:space-between;border-bottom:1px solid var(--border);padding:0.2rem 0;"><span style="color:var(--muted)">Owner</span><span class="mono">${esc(sel.owner)}</span></div>
          <div style="display:flex;justify-content:space-between;border-bottom:1px solid var(--border);padding:0.2rem 0;"><span style="color:var(--muted)">Update Mode</span><span class="mono">${esc(mode.cli)}</span></div>
        </div>
        <div style="background:var(--code-bg);border:1px solid var(--border);border-radius:7px;padding:0.55rem 0.75rem;margin-bottom:0.55rem;">
          <div class="meta-label" style="margin-bottom:0.25rem;">Paths / Surface</div>
          <div class="mono" style="color:var(--ok);font-size:0.82rem;">${esc(sel.paths)}</div>
        </div>
        <div style="background:var(--code-bg);border:1px solid var(--border);border-radius:7px;padding:0.55rem 0.75rem;margin-bottom:0.55rem;font-size:0.84rem;color:var(--text-2);">
          <strong class="mono" style="color:var(--accent);font-size:0.76rem;">GATE:</strong> ${esc(sel.gate)}<br>
          <strong class="mono" style="color:var(--text);font-size:0.76rem;">MODE EFFECT:</strong> ${esc(mode.scope)}
        </div>
        <div style="font-size:0.82rem;color:var(--muted);">${esc(sel.detail)}</div>
      `;
    }
    if ($("#t-matrix")) $("#t-matrix").innerHTML = renderOwnershipMatrixHtml(topo);
  }

  $("#hero-step")?.addEventListener("click", stepTopology);
  $("#t-step")?.addEventListener("click", stepTopology);
  $("#hero-play")?.addEventListener("click", togglePlay);
  $("#t-play")?.addEventListener("click", togglePlay);
  $("#hero-reset")?.addEventListener("click", () => initTopology(sim.topoId));
  $("#t-reset")?.addEventListener("click", () => initTopology(sim.topoId));
  $("#t-role-select")?.addEventListener("change", (e) => {
    sim.selectedStageId = e.target.value;
    redrawTopology();
  });
  $("#t-open-prov")?.addEventListener("click", () => showView("provenance"));

  // Update & Provenance Sandbox
  const pActionSel = $("#p-action");
  if (pActionSel) {
    PROVENANCE_ACTIONS.forEach((a) => {
      const o = document.createElement("option");
      o.value = a.id;
      o.textContent = a.label;
      pActionSel.appendChild(o);
    });
  }
  function provState() {
    return {
      tagOk: Boolean($("#p-tag-ok")?.checked),
      frozenOk: Boolean($("#p-frozen-ok")?.checked),
      localCustom: Boolean($("#p-custom")?.checked),
      dryRun: Boolean($("#p-dry-run")?.checked),
      yesFlag: Boolean($("#p-yes")?.checked),
      acceptUpstream: Boolean($("#p-accept")?.checked),
      noCodex: Boolean($("#p-no-codex")?.checked),
    };
  }
  function syncProvSummary() {
    const st = provState();
    if ($("#p-state")) {
      $("#p-state").textContent =
        `tag=${st.tagOk ? "verified" : "UNVERIFIED"} · frozen=${st.frozenOk ? "intact" : "DRIFT"} · custom=${st.localCustom ? "yes" : "no"} · flags=${[st.dryRun && "--dry-run", st.yesFlag && "--yes", st.acceptUpstream && "--accept-upstream", st.noCodex && "--no-codex"].filter(Boolean).join(" ") || "none"}`;
    }
  }
  function runProvCheck(actionId) {
    const res = evaluateProvenance(actionId, provState());
    const ul = $("#p-log");
    if (!ul) return;
    const li = document.createElement("li");
    li.className = res.cls;
    li.innerHTML = `<strong>${esc(res.verdict)}</strong> · ${esc(res.action.label)} <span class="mono" style="color:var(--muted);">[${esc(res.rule)}]</span><br>${esc(res.reason)}<span class="log-py">CLI: ${esc(res.action.cli)}</span>`;
    ul.prepend(li);
  }
  ["#p-tag-ok", "#p-frozen-ok", "#p-custom", "#p-dry-run", "#p-yes", "#p-accept", "#p-no-codex"].forEach((s) =>
    $(s)?.addEventListener("change", syncProvSummary)
  );
  $("#p-run")?.addEventListener("click", () => runProvCheck(pActionSel?.value || "update"));
  $("#p-run-suite")?.addEventListener("click", () => {
    PROVENANCE_ACTIONS.forEach((a) => runProvCheck(a.id));
  });
  $("#p-clear")?.addEventListener("click", () => {
    if ($("#p-log")) $("#p-log").innerHTML = "";
  });

  // CLI, Bridge & API Browser + Command Palette
  let apiData = null;
  let cmdHits = [];
  let cmdIdx = 0;
  let cmdPrevFocus = null;

  function jumpToApiQuery(q) {
    $("#api-q").value = q;
    $("#api-group").value = "";
    $$('input[name="api-kind"]').forEach((c) => {
      c.checked = true;
    });
    renderApiList();
    showView("api");
  }

  const baseCmdItems = [
    ...TOPOLOGY_ORDER.map((id) => ({
      label: `Workflow: ${TOPOLOGIES[id].label}`,
      tag: "topology",
      run: () => {
        initTopology(id);
        showView("topology");
      },
    })),
    { label: "Update & Provenance Sandbox (toolchain.lock)", tag: "provenance", run: () => showView("provenance") },
    { label: "CLI, Bridge & Public API Browser", tag: "api", run: () => showView("api") },
    { label: "Guides, Protocols & Ecosystem Hub", tag: "docs", run: () => showView("docs") },
    { label: "Overview", tag: "home", run: () => showView("overview") },
  ];
  let cmdItems = [...baseCmdItems];

  function showSymDetail(mod, sym) {
    $("#api-detail").innerHTML = renderSymbolDetailHtml(mod, sym, { tryProvId: "jump-prov" });
    $("#jump-prov")?.addEventListener("click", () => showView("provenance"));
  }

  function renderApiList() {
    if (!apiData) return;
    const q = $("#api-q").value.trim().toLowerCase();
    const terms = q ? q.split(/\s+/) : [];
    const grp = $("#api-group").value;
    const totalKinds = $$('input[name="api-kind"]').length;
    const kinds = new Set($$('input[name="api-kind"]:checked').map((c) => c.value));
    $("#api-reset").disabled = !q && !grp && kinds.size === totalKinds;
    const ul = $("#api-list");
    ul.innerHTML = "";
    let count = 0;
    let first = null;
    for (const mod of apiData.modules) {
      if (grp && mod.group !== grp) continue;
      const matches = (mod.symbols || []).filter((s) => {
        if (!kinds.has(s.kind)) return false;
        if (!terms.length) return true;
        const hay = `${mod.module} ${mod.group} ${s.name} ${s.signature || ""} ${s.summary || ""}`.toLowerCase();
        return terms.every((t) => hay.includes(t));
      });
      if (!matches.length) continue;
      const hdr = document.createElement("li");
      hdr.className = "mod-hdr";
      hdr.textContent = `${mod.module} (${matches.length})`;
      ul.appendChild(hdr);
      for (const sym of matches) {
        count++;
        const li = document.createElement("li");
        const b = document.createElement("button");
        b.type = "button";
        b.innerHTML = `<span class="sym-kind">${esc(sym.kind)}</span><span class="mono">${esc(sym.name)}</span>`;
        b.addEventListener("click", () => {
          $$("#api-list button").forEach((x) => x.removeAttribute("aria-current"));
          b.setAttribute("aria-current", "true");
          showSymDetail(mod, sym);
        });
        li.appendChild(b);
        ul.appendChild(li);
        if (!first) first = { b, mod, sym };
      }
    }
    $("#api-count").textContent = `${count} symbol${count === 1 ? "" : "s"}`;
    if (first) {
      first.b.setAttribute("aria-current", "true");
      showSymDetail(first.mod, first.sym);
    } else {
      $("#api-detail").innerHTML = `<p style="color:var(--muted)">No matching CLI commands, bridge checks, or API symbols.</p>`;
    }
  }
  $("#api-q")?.addEventListener("input", renderApiList);
  $("#api-group")?.addEventListener("change", renderApiList);
  $$('input[name="api-kind"]').forEach((c) => c.addEventListener("change", renderApiList));
  $("#api-reset")?.addEventListener("click", () => {
    $("#api-q").value = "";
    $("#api-group").value = "";
    $$('input[name="api-kind"]').forEach((c) => {
      c.checked = true;
    });
    renderApiList();
  });

  // Accessible Command Palette (ARIA combobox + focus trap + focus restore)
  const cmdBackdrop = $("#cmd-backdrop");
  const cmdInput = $("#cmd-input");
  const cmdList = $("#cmd-list");
  function openCmd() {
    if (!cmdBackdrop) return;
    cmdPrevFocus = document.activeElement;
    cmdBackdrop.hidden = false;
    cmdInput.value = "";
    cmdIdx = 0;
    cmdInput.setAttribute("aria-expanded", "true");
    renderCmd("");
    cmdInput.focus();
  }
  function closeCmd() {
    if (!cmdBackdrop || cmdBackdrop.hidden) return;
    cmdBackdrop.hidden = true;
    cmdInput.setAttribute("aria-expanded", "false");
    cmdInput.removeAttribute("aria-activedescendant");
    if (cmdPrevFocus && typeof cmdPrevFocus.focus === "function") cmdPrevFocus.focus();
  }
  function renderCmd(q) {
    if (!cmdList) return;
    const ql = q.trim().toLowerCase();
    cmdHits = cmdItems
      .filter((it) => !ql || it.label.toLowerCase().includes(ql) || it.tag.toLowerCase().includes(ql))
      .slice(0, 14);
    cmdIdx = Math.min(cmdIdx, Math.max(0, cmdHits.length - 1));
    cmdList.innerHTML = "";
    cmdHits.forEach((it, i) => {
      const li = document.createElement("li");
      li.setAttribute("role", "none");
      const b = document.createElement("button");
      b.type = "button";
      b.setAttribute("role", "option");
      b.id = `cmd-opt-${i}`;
      b.setAttribute("aria-selected", String(i === cmdIdx));
      b.innerHTML = `<span>${esc(it.label)}</span><span class="kbd">${esc(it.tag)}</span>`;
      b.addEventListener("click", () => {
        closeCmd();
        it.run();
      });
      li.appendChild(b);
      cmdList.appendChild(li);
    });
    if (cmdHits.length) cmdInput.setAttribute("aria-activedescendant", `cmd-opt-${cmdIdx}`);
    else cmdInput.removeAttribute("aria-activedescendant");
  }
  $("#open-cmd")?.addEventListener("click", openCmd);
  cmdBackdrop?.addEventListener("click", (e) => {
    if (e.target === cmdBackdrop) closeCmd();
  });
  cmdInput?.addEventListener("input", (e) => {
    cmdIdx = 0;
    renderCmd(e.target.value);
  });
  cmdInput?.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      cmdIdx = (cmdIdx + 1) % Math.max(1, cmdHits.length);
      renderCmd(cmdInput.value);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      cmdIdx = (cmdIdx - 1 + Math.max(1, cmdHits.length)) % Math.max(1, cmdHits.length);
      renderCmd(cmdInput.value);
    } else if (e.key === "Enter" && cmdHits[cmdIdx]) {
      e.preventDefault();
      const chosen = cmdHits[cmdIdx];
      closeCmd();
      chosen.run();
    } else if (e.key === "Tab") {
      e.preventDefault();
      cmdInput.focus();
    }
  });
  document.addEventListener("keydown", (e) => {
    if (
      (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) ||
      ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k")
    ) {
      e.preventDefault();
      openCmd();
    } else if (e.key === "Escape") {
      closeCmd();
    }
  });

  // WCAG 1.4.13 Hoverable <dfn> glossary tooltips
  const tip = $("#gloss-tip");
  if (tip) {
    let tipTimer = null;
    let activeDfn = null;
    const showG = (el) => {
      clearTimeout(tipTimer);
      const def = GLOSSARY[el.dataset.term];
      if (!def) return;
      activeDfn = el;
      el.setAttribute("aria-describedby", "gloss-tip");
      tip.innerHTML = `<b>${esc(el.dataset.term)}</b>${esc(def)}`;
      tip.hidden = false;
      const r = el.getBoundingClientRect();
      tip.style.left = Math.min(window.innerWidth - 340, Math.max(12, r.left)) + "px";
      tip.style.top = (r.bottom + 8 + 125 > window.innerHeight ? Math.max(12, r.top - tip.offsetHeight - 8) : r.bottom + 8) + "px";
    };
    const hideG = () => {
      clearTimeout(tipTimer);
      tipTimer = setTimeout(() => {
        tip.hidden = true;
        if (activeDfn) {
          activeDfn.removeAttribute("aria-describedby");
          activeDfn = null;
        }
      }, 180);
    };
    tip.addEventListener("mouseenter", () => clearTimeout(tipTimer));
    tip.addEventListener("mouseleave", hideG);
    $$("dfn[data-term]").forEach((el) => {
      el.tabIndex = 0;
      el.addEventListener("mouseenter", () => showG(el));
      el.addEventListener("focus", () => showG(el));
      el.addEventListener("mouseleave", hideG);
      el.addEventListener("blur", hideG);
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        clearTimeout(tipTimer);
        tip.hidden = true;
        if (activeDfn) {
          activeDfn.removeAttribute("aria-describedby");
          activeDfn = null;
        }
      }
    });
  }

  // Render Docs Directory
  if ($("#docs-grid")) {
    $("#docs-grid").innerHTML = DOCS_NAV.map(
      (g) => `
      <div class="card">
        <span class="meta-label">${esc(g.group)}</span>
        <div style="display:grid;gap:0.55rem;margin-top:0.25rem;">
          ${g.items
            .map(
              (it) =>
                `<div><a href="${esc(it.href)}"${it.external ? ' target="_blank" rel="noopener noreferrer"' : ""} style="font-weight:600;">${esc(it.label)}</a><p style="font-size:0.83rem;color:var(--muted);">${esc(it.desc)}</p></div>`
            )
            .join("")}
        </div>
      </div>`
    ).join("");
  }

  // Load api-cli-index.json
  loadApiCliData()
    .then((data) => {
      apiData = data;
      if ($("#ver-pill")) $("#ver-pill").textContent = `v${data.version}`;
      if ($("#foot-ver")) $("#foot-ver").textContent = `v${data.version}`;
      if ($("#api-stat-pill") && data.stats) {
        $("#api-stat-pill").textContent = `${data.stats.api_modules} MODULES · ${data.stats.cli_commands + data.stats.bridge_commands} CMDS`;
      }
      [...new Set(data.modules.map((m) => m.group))].forEach((g) => {
        const o = document.createElement("option");
        o.value = g;
        o.textContent = g;
        $("#api-group").appendChild(o);
      });
      renderApiList();

      cmdItems = [
        ...baseCmdItems,
        ...data.modules.flatMap((mod) =>
          (mod.symbols || []).map((sym) => ({
            label: `${mod.module} · ${sym.name}`,
            tag: sym.kind,
            run: () => jumpToApiQuery(sym.name),
          }))
        ),
      ];
    })
    .catch((err) => {
      const al = $("#global-alert");
      if (al) {
        al.hidden = false;
        al.textContent = `CLI & API index unavailable: ${err.message}`;
      }
    });

  // Boot & Hash Deep-Link Hydration
  initTopology("empirical");
  syncProvSummary();
  runProvCheck("update");

  function applyHash() {
    const h = parseExplorerHash("overview");
    if (h.view === "topology" && h.parts[1] && TOPOLOGIES[h.parts[1]]) {
      initTopology(h.parts[1]);
    }
    showView(h.view, false);
  }
  window.addEventListener("hashchange", applyHash);
  if (location.hash) applyHash();
}
