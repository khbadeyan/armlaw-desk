/* ArmLawDesk Legal Brief Reader — external JS
 * Loads per-date, per-source files from work/findings/ via <script> tags so
 * opening work/index.html directly from file:// works without CORS or a server.
 */
(() => {
  "use strict";

  const state = {
    manifest: null,
    activeBriefId: null,
    meta: null,
    findings: [],
    priority: "all",
    source: "all",
    practice: "all",
    sort: "priority",
    query: "",
    pendingScripts: new Set(),
  };

  // Global registration API consumed by findings/index.js, meta.js, and <source>.js
  window.ARMLAW = {
    registerManifest(manifest) {
      state.manifest = manifest;
    },
    registerMeta(briefId, meta) {
      if (briefId === state.activeBriefId) state.meta = meta;
    },
    registerFindings(briefId, items) {
      if (briefId === state.activeBriefId && Array.isArray(items)) {
        state.findings.push(...items);
      }
    },
  };

  const $ = (id) => document.getElementById(id);

  function el(tag, attrs = {}, children = []) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") node.className = v;
      else if (k === "text") node.textContent = v;
      else if (k.startsWith("on") && typeof v === "function") node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v === true ? "" : String(v));
    }
    for (const c of Array.isArray(children) ? children : [children]) {
      if (c === null || c === undefined || c === false) continue;
      node.append(typeof c === "string" ? document.createTextNode(c) : c);
    }
    return node;
  }

  // Highlight inline [S12] markers using safe DOM nodes
  function renderTextWithCitations(text) {
    const frag = document.createDocumentFragment();
    const parts = String(text || "").split(/(\[S\d+\])/g);
    for (const part of parts) {
      if (/^\[S\d+\]$/.test(part)) {
        frag.append(el("span", { class: "s-ref", text: part }));
      } else if (part) {
        frag.append(document.createTextNode(part));
      }
    }
    return frag;
  }

  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = location.protocol.startsWith("http") ? `${src}?v=${Date.now()}` : src;
      s.async = false;
      s.onload = () => {
        s.remove();
        resolve();
      };
      s.onerror = () => {
        s.remove();
        reject(new Error(`Could not load ${src}`));
      };
      document.head.append(s);
    });
  }

  function formatStatusLabel(status) {
    switch (status) {
      case "in-force": return "In force";
      case "future": return "Future";
      case "draft": return "Draft";
      case "pending": return "Pending";
      default: return status || "";
    }
  }

  function formatPriorityLabel(priority) {
    return priority === "act-now" ? "Act now" : "Worth knowing";
  }

  async function loadBrief(briefId) {
    const entry = state.manifest?.briefs?.find((b) => b.id === briefId);
    if (!entry) return;
    state.activeBriefId = briefId;
    state.meta = null;
    state.findings = [];
    state.priority = "all";
    state.source = "all";
    state.practice = "all";

    $("loading-state").hidden = false;
    $("act-now-section").hidden = true;
    $("worth-section").hidden = true;
    $("leftout-section").hidden = true;
    $("coverage-section").hidden = true;
    $("empty-state").hidden = true;

    try {
      await loadScript(entry.meta);
      await Promise.all(entry.sources.map((src) => loadScript(src)));
    } catch (err) {
      $("loading-state").textContent = `Error loading findings: ${err.message}`;
      return;
    }

    $("loading-state").hidden = true;
    renderHeaderAndStats();
    populatePracticeSelect();
    renderSourceChips();
    renderLeftOut();
    renderCoverage();
    renderAll();

    // Support URL fragment deep-links after dynamic render
    if (location.hash) {
      const target = document.getElementById(location.hash.slice(1));
      if (target) target.scrollIntoView({ behavior: "instant", block: "start" });
    }
  }

  function renderHeaderAndStats() {
    const m = state.meta || {};
    $("header-subtitle").textContent =
      `Prepared ${m.prepared || "—"} · Law as of ${m.lawAsOf || "—"} · ${m.quotesChecked || 0} quotes verified`;
    $("footer-source").textContent = m.mdPath ? `Checked source: ${m.mdPath}` : "";

    const actCount = state.findings.filter((f) => f.priority === "act-now").length;
    const worthCount = state.findings.filter((f) => f.priority === "worth-knowing").length;
    const leftOutCount = (m.leftOut || []).reduce((sum, g) => sum + (g.ids?.length || 0), 0);
    const failedSites = (m.coverage || []).filter((c) => c.status !== "ok").length;

    const band = $("summary-stats");
    band.replaceChildren(
      el("div", { class: "stat stat-act" }, [
        el("span", { class: "stat-label", text: "Act now" }),
        el("span", { class: "stat-num", text: String(actCount) }),
        el("span", { class: "stat-sub", text: "Time-sensitive items" }),
      ]),
      el("div", { class: "stat" }, [
        el("span", { class: "stat-label", text: "Worth knowing" }),
        el("span", { class: "stat-num", text: String(worthCount) }),
        el("span", { class: "stat-sub", text: "General & watched items" }),
      ]),
      el("div", { class: "stat" }, [
        el("span", { class: "stat-label", text: "Left out" }),
        el("span", { class: "stat-num", text: String(leftOutCount) }),
        el("span", { class: "stat-sub", text: "Grouped with reasons" }),
      ]),
      el("div", { class: `stat ${failedSites ? "stat-act" : "stat-ok"}` }, [
        el("span", { class: "stat-label", text: "Sources" }),
        el("span", { class: "stat-num", text: `${(m.coverage || []).length - failedSites}/${(m.coverage || []).length}` }),
        el("span", { class: "stat-sub", text: failedSites ? `${failedSites} failed` : "All watched sites ok" }),
      ]),
      el("div", { class: "stat" }, [
        el("span", { class: "stat-label", text: "Look again" }),
        el("span", { class: "stat-num", text: String((m.lookAgain || []).length) }),
        el("span", { class: "stat-sub", text: "Approved docs flagged" }),
      ]),
    );
  }

  function populatePracticeSelect() {
    const sel = $("practice-filter");
    const practices = [...new Set(state.findings.flatMap((f) => f.practices || []))].sort();
    sel.replaceChildren(
      el("option", { value: "all", text: "All practices" }),
      ...practices.map((p) => el("option", { value: p, text: p })),
    );
    const hashMatch = location.hash.match(/^#practice=(.+)$/);
    const wanted = hashMatch ? decodeURIComponent(hashMatch[1]) : (() => {
      try { return localStorage.getItem("armlaw-practice") || "all"; } catch { return "all"; }
    })();
    state.practice = practices.includes(wanted) ? wanted : "all";
    sel.value = state.practice;
  }

  function renderSourceChips() {
    const counts = new Map();
    for (const f of state.findings) {
      counts.set(f.source, (counts.get(f.source) || 0) + 1);
    }
    const labels = new Map();
    for (const f of state.findings) labels.set(f.source, f.sourceLabel || f.source.toUpperCase());

    const wrap = $("source-chips");
    const chips = [
      el("button", {
        type: "button",
        class: "source-chip",
        "aria-pressed": state.source === "all" ? "true" : "false",
        onclick: () => { state.source = "all"; renderSourceChips(); renderAll(); },
      }, ["All ", el("span", { class: "chip-n", text: String(state.findings.length) })]),
    ];

    for (const [src, n] of [...counts.entries()].sort((a, b) => b[1] - a[1])) {
      chips.push(el("button", {
        type: "button",
        class: "source-chip",
        "aria-pressed": state.source === src ? "true" : "false",
        onclick: () => { state.source = state.source === src ? "all" : src; renderSourceChips(); renderAll(); },
      }, [labels.get(src), " ", el("span", { class: "chip-n", text: String(n) })]));
    }
    wrap.replaceChildren(...chips);
  }

  function getFilteredFindings() {
    const q = state.query.trim().toLowerCase();
    const list = state.findings.filter((f) => {
      if (state.priority !== "all" && f.priority !== state.priority) return false;
      if (state.source !== "all" && f.source !== state.source) return false;
      if (state.practice !== "all" && !(f.practices || []).includes(state.practice)) return false;
      if (!q) return true;
      const hay = [
        f.title,
        f.docNumber,
        f.sourceLabel,
        f.whatChanges,
        f.fromWhen,
        f.whoAffected,
        f.view,
        f.openPoints,
        ...(f.practices || []),
        ...(f.waitingIds || []),
        ...(f.sources || []).map((s) => `${s.id} ${s.quote} ${s.path}`),
      ].join(" ").toLowerCase();
      return hay.includes(q);
    });

    const sorter = {
      priority: (a, b) => {
        if (a.priority !== b.priority) return a.priority === "act-now" ? -1 : 1;
        return (b.publishedDate || "").localeCompare(a.publishedDate || "");
      },
      published: (a, b) => (b.publishedDate || "").localeCompare(a.publishedDate || ""),
      effective: (a, b) => (a.effectiveDate || "9999-99-99").localeCompare(b.effectiveDate || "9999-99-99"),
      source: (a, b) => (a.sourceLabel || "").localeCompare(b.sourceLabel || ""),
    }[state.sort] || (() => 0);

    return list.sort(sorter);
  }

  function buildCard(f) {
    const badges = [
      el("span", { class: "badge badge-source", text: f.sourceLabel || f.source.toUpperCase() }),
      f.priority === "act-now" ? el("span", { class: "badge badge-act", text: "Act now" }) : null,
      f.effectiveStatus ? el("span", { class: `badge badge-${f.effectiveStatus}`, text: formatStatusLabel(f.effectiveStatus) }) : null,
      ...(f.practices || []).map((p) => el("span", { class: "badge badge-practice", text: p })),
      f.docNumber ? el("span", { class: "doc-num", text: f.docNumber }) : null,
    ];

    const metaStrip = el("div", { class: "meta-strip" }, [
      f.publishedDate ? el("span", {}, ["Published: ", el("strong", { text: f.publishedDate })]) : null,
      f.effectiveDate ? el("span", {}, [f.effectiveStatus === "draft" ? "Deadline / target: " : "Effective: ", el("strong", { text: f.effectiveDate })]) : null,
    ]);

    const fields = [];
    if (f.whatChanges) fields.push(el("div", { class: "field-row" }, [el("dt", { text: "What changes" }), el("dd", {}, renderTextWithCitations(f.whatChanges))]));
    if (f.fromWhen) fields.push(el("div", { class: "field-row" }, [el("dt", { text: "From when" }), el("dd", {}, renderTextWithCitations(f.fromWhen))]));
    if (f.whoAffected) fields.push(el("div", { class: "field-row" }, [el("dt", { text: "Who" }), el("dd", {}, renderTextWithCitations(f.whoAffected))]));
    if (f.view) fields.push(el("div", { class: "field-row" }, [el("dt", { text: "View" }), el("dd", { class: "field-view" }, renderTextWithCitations(f.view))]));
    if (f.openPoints) fields.push(el("div", { class: "field-row" }, [el("dt", { text: "Open" }), el("dd", { class: "field-open" }, renderTextWithCitations(f.openPoints))]));

    let citations = null;
    if (f.sources?.length) {
      citations = el("details", { class: "citations" }, [
        el("summary", { text: `Sources & exact quotes (${f.sources.length})` }),
        el("ul", { class: "citations-list" }, f.sources.map((s) =>
          el("li", { class: "cite-item" }, [
            el("div", { class: "cite-head" }, [
              el("span", { class: "cite-id", text: `[${s.id}]` }),
              el("span", { class: "cite-path", text: `${s.path} ¶${s.para}` }),
              s.status ? el("span", { class: "cite-tag", text: s.status }) : null,
              s.eye ? el("span", { class: "cite-tag", text: "read by eye" }) : null,
            ]),
            el("q", { class: "cite-quote", text: `«${s.quote}»` }),
          ]),
        )),
      ]);
    }

    const copyBtn = el("button", {
      type: "button",
      class: "btn-link-copy",
      text: "Copy link",
      onclick: async (ev) => {
        const url = `${location.href.split("#")[0]}#${f.id}`;
        try {
          await navigator.clipboard.writeText(url);
          ev.currentTarget.textContent = "Copied";
          setTimeout(() => { ev.currentTarget.textContent = "Copy link"; }, 1400);
        } catch {
          location.hash = f.id;
        }
      },
    });

    const footer = el("footer", {}, [
      el("div", { class: "official-links" }, [
        ...(f.officialUrls || []).map((u) => el("a", { href: u.url, target: "_blank", rel: "noopener noreferrer", text: `${u.label} ↗` })),
        copyBtn,
      ]),
      f.waitingIds?.length ? el("span", { class: "waiting-ids", text: f.waitingIds.join(", ") }) : null,
    ]);

    return el("article", { id: f.id, class: `finding-card priority-${f.priority}` }, [
      el("header", {}, [
        el("div", { class: "badge-row" }, badges),
        el("h3", {}, [el("a", { href: `#${f.id}`, text: f.title })]),
        metaStrip,
      ]),
      el("dl", { class: "finding-fields" }, fields),
      citations,
      footer,
    ]);
  }

  function renderLeftOut() {
    const groups = state.meta?.leftOut || [];
    const list = $("leftout-list");
    if (!groups.length) {
      $("leftout-section").hidden = true;
      return;
    }
    list.replaceChildren(...groups.map((g) =>
      el("li", {}, [
        el("strong", { text: `${g.reason} (${g.ids.length})` }),
        el("span", { class: "leftout-ids", text: g.ids.join(", ") }),
      ]),
    ));
    $("leftout-section").hidden = false;
  }

  function renderCoverage() {
    const cov = state.meta?.coverage || [];
    const grid = $("coverage-grid");
    grid.replaceChildren(...cov.map((c) =>
      el("div", { class: `cov-row ${c.status !== "ok" ? "is-fail" : ""}` }, [
        el("span", {}, [el("strong", { text: c.site }), ` · ${c.count} new`]),
        el("span", { class: "cov-badge", text: c.status.toUpperCase() }),
      ]),
    ));
    const nw = state.meta?.notWatched || [];
    $("not-watched").textContent = nw.length ? `Not watched: ${nw.join(", ")}` : "";
    $("coverage-section").hidden = !cov.length;
  }

  function renderToc(actItems, worthItems) {
    const toc = $("toc-list");
    const items = [];
    for (const f of actItems) {
      items.push(el("li", {}, [el("a", { href: `#${f.id}`, class: "is-act", text: f.title })]));
    }
    for (const f of worthItems) {
      items.push(el("li", {}, [el("a", { href: `#${f.id}`, class: "is-worth", text: f.docNumber ? `${f.docNumber} — ${f.title}` : f.title })]));
    }
    items.push(
      el("li", { class: "toc-sep" }, [el("a", { href: "#leftout-section", text: "Left out ledger" })]),
      el("li", {}, [el("a", { href: "#coverage-section", text: "Site coverage" })]),
    );
    toc.replaceChildren(...items);
  }

  function renderAll() {
    const filtered = getFilteredFindings();
    const act = filtered.filter((f) => f.priority === "act-now");
    const worth = filtered.filter((f) => f.priority === "worth-knowing");

    $("result-count").textContent = `${filtered.length} of ${state.findings.length} shown`;

    $("act-now-cards").replaceChildren(...act.map(buildCard));
    $("act-now-section").hidden = !act.length;
    $("act-now-meta").textContent = `${act.length} item${act.length === 1 ? "" : "s"}`;

    $("worth-cards").replaceChildren(...worth.map(buildCard));
    $("worth-section").hidden = !worth.length;
    $("worth-meta").textContent = `${worth.length} item${worth.length === 1 ? "" : "s"}`;

    $("empty-state").hidden = filtered.length > 0;
    renderToc(act, worth);
  }

  function bindControls() {
    $("search-input").addEventListener("input", (e) => {
      state.query = e.target.value;
      renderAll();
    });

    document.querySelectorAll("[data-priority]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.priority = btn.dataset.priority;
        document.querySelectorAll("[data-priority]").forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
        renderAll();
      });
    });

    $("practice-filter").addEventListener("change", (e) => {
      state.practice = e.target.value;
      try {
        if (state.practice === "all") localStorage.removeItem("armlaw-practice");
        else localStorage.setItem("armlaw-practice", state.practice);
      } catch { /* ignore storage errors */ }
      renderAll();
    });

    $("sort-select").addEventListener("change", (e) => {
      state.sort = e.target.value;
      renderAll();
    });

    $("expand-all-btn").addEventListener("click", () => {
      document.querySelectorAll("details.citations").forEach((d) => { d.open = true; });
    });

    $("collapse-all-btn").addEventListener("click", () => {
      document.querySelectorAll("details.citations").forEach((d) => { d.open = false; });
    });

    $("reset-filters-btn").addEventListener("click", () => {
      state.priority = "all";
      state.source = "all";
      state.practice = "all";
      state.query = "";
      try { localStorage.removeItem("armlaw-practice"); } catch { /* ignore storage errors */ }
      $("search-input").value = "";
      $("practice-filter").value = "all";
      document.querySelectorAll("[data-priority]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.priority === "all")));
      renderSourceChips();
      renderAll();
    });

    $("brief-select").addEventListener("change", (e) => {
      loadBrief(e.target.value);
    });

    // Two-state color-scheme toggle per MWG dark-mode-toggle guide
    const metaScheme = document.querySelector('meta[name="color-scheme"]');
    const mqDark = matchMedia("(prefers-color-scheme: dark)");
    $("theme-toggle").addEventListener("click", () => {
      const stored = (() => { try { return localStorage.getItem("color-scheme"); } catch { return null; } })();
      const rendered = stored || (mqDark.matches ? "dark" : "light");
      const target = rendered === "dark" ? "light" : "dark";
      const system = mqDark.matches ? "dark" : "light";
      try {
        if (target === system) localStorage.removeItem("color-scheme");
        else localStorage.setItem("color-scheme", target);
      } catch { /* ignore storage errors */ }
      metaScheme.content = target === system ? "light dark" : target;
    });
    window.addEventListener("storage", (e) => {
      if (e.key === "color-scheme") metaScheme.content = e.newValue ?? "light dark";
    });
  }

  function init() {
    bindControls();
    const briefs = state.manifest?.briefs || [];
    if (!briefs.length) {
      $("loading-state").textContent = "No findings registered in work/findings/index.js.";
      return;
    }
    const sel = $("brief-select");
    sel.replaceChildren(...briefs.map((b) => el("option", { value: b.id, text: b.label || b.id })));
    const initial = briefs[0].id;
    sel.value = initial;
    loadBrief(initial);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
