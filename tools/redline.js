/* ArmLawDesk Modular Redline Reader — external JS
 * Loads per-comparison chunks from work/redlines/ via <script> tags so opening
 * work/redline.html directly from file:// works without CORS or a local server.
 */
(() => {
  "use strict";

  const T = {
    en: {
      all: "All",
      reworded: "Reworded",
      added: "Added",
      removed: "Removed",
      note: "Notes by ARLIS",
      figures: "Numbers and dates",
      before: "Before",
      after: "After",
      future: "Not yet in force",
      search: "Search the old and the new text",
      previous: "Previous change",
      next: "Next change",
      side: "Side by side",
      whole: "Whole act",
      print: "Print",
      menu: "List of changes",
      unchanged: "unchanged paragraphs",
      page: "changes on the ARLIS page that are not the text of the act",
      nothing: "Nothing found.",
      bare: "ARLIS shows only the number of this point. Its text may not be in force yet: look in the amending act.",
      hint: "Struck through: removed. Underlined: added. Differences only in spaces, quotation marks and hyphens are not shown.",
      navBriefs: "Briefs",
      navRedlines: "Redlines",
      redlineLabel: "Redline",
      loadingUnchanged: "Loading unchanged paragraphs…",
    },
    hy: {
      all: "Բոլորը",
      reworded: "Փոփոխված",
      added: "Ավելացված",
      removed: "Հանված",
      note: "ARLIS-ի նշումներ",
      figures: "Թվեր և ամսաթվեր",
      before: "Նախկին խմբագրություն",
      after: "Նոր խմբագրություն",
      future: "Դեռ ուժի մեջ չէ",
      search: "Որոնել հին և նոր տեքստերում",
      previous: "Նախորդ փոփոխությունը",
      next: "Հաջորդ փոփոխությունը",
      side: "Կողք կողքի",
      whole: "Ամբողջ ակտը",
      print: "Տպել",
      menu: "Փոփոխությունների ցանկ",
      unchanged: "անփոփոխ պարբերություն",
      page: "փոփոխություն ARLIS-ի էջում, որն ակտի տեքստ չէ",
      nothing: "Ոչինչ չի գտնվել։",
      bare: "ARLIS-ում կա միայն այս կետի համարը։ Հնարավոր է՝ տեքստը դեռ ուժի մեջ չէ. տե՛ս փոփոխող ակտը։",
      hint: "Վրագծված՝ հանված է։ Ընդգծված՝ ավելացված է։ Միայն բացատների, չակերտների և գծիկների տարբերությունները չեն նշվում։",
      navBriefs: "Ամփոփագրեր",
      navRedlines: "Համեմատություններ",
      redlineLabel: "Համեմատություն",
      loadingUnchanged: "Բեռնվում են անփոփոխ պարբերությունները…",
    },
  };

  const state = {
    manifest: null,
    activeId: null,
    meta: null,
    changes: [],
    unchanged: null,
    unchangedLoaded: false,
    unchangedPromise: null,
    filter: "all",
    language: "en",
    cards: [],
    gaps: [],
    links: [],
    searchIndex: new Map(),
  };

  window.ARMLAW_REDLINE = {
    registerManifest(manifest) {
      state.manifest = manifest;
    },
    registerMeta(id, meta) {
      if (id === state.activeId) state.meta = meta;
    },
    registerChanges(id, changes) {
      if (id === state.activeId && Array.isArray(changes)) state.changes = changes;
    },
    registerUnchanged(id, groups) {
      if (id === state.activeId && Array.isArray(groups)) {
        state.unchanged = groups;
        state.unchangedLoaded = true;
      }
    },
  };

  const $ = (id) => document.getElementById(id);
  const all = (css, from = document) => [...from.querySelectorAll(css)];

  function el(tag, attrs = {}, children = []) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v === null || v === undefined || v === false) continue;
      if (k === "class") node.className = v;
      else if (k === "text") node.textContent = v;
      else node.setAttribute(k, v === true ? "" : String(v));
    }
    for (const c of Array.isArray(children) ? children : [children]) {
      if (c === null || c === undefined || c === false) continue;
      node.append(typeof c === "string" ? document.createTextNode(c) : c);
    }
    return node;
  }

  function renderParts(parts) {
    const tagMap = { "=": "span", "-": "del", "+": "ins" };
    const frag = document.createDocumentFragment();
    for (const [kind, text] of parts || []) {
      const tag = tagMap[kind] || "span";
      frag.append(el(tag, { text }));
    }
    return frag;
  }

  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = location.protocol.startsWith("http") ? `${src}?v=${Date.now()}` : src;
      s.async = false;
      s.onload = () => { s.remove(); resolve(); };
      s.onerror = () => { s.remove(); reject(new Error(`Could not load ${src}`)); };
      document.head.append(s);
    });
  }

  function speak(language) {
    state.language = language === "hy" ? "hy" : "en";
    for (const node of all("[data-t]")) {
      const words = T[state.language][node.dataset.t];
      if (!words) continue;
      if (node.matches("input, nav, #previous, #next")) node.setAttribute("aria-label", words);
      else node.textContent = words;
      if (node.matches("input")) node.placeholder = words;
      if (node.matches("#previous, #next")) node.title = words;
      node.lang = state.language;
    }
    for (const b of all("[data-language]")) {
      b.setAttribute("aria-pressed", String(b.dataset.language === state.language));
    }
    try { localStorage.setItem("armlaw-language", state.language); } catch { /* ignore */ }
    measure();
  }

  function buildSearchIndex() {
    state.searchIndex = new Map();
    for (const block of all("article p, main .gap p")) {
      const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
      const nodes = [];
      while (walker.nextNode()) {
        if (walker.currentNode.parentNode.nodeName !== "SMALL") nodes.push(walker.currentNode);
      }
      const sets = (block.querySelector("del, ins") ? ["DEL", "INS"] : [""]).map((skip) => {
        const parts = nodes.filter((n) => n.parentNode.nodeName !== skip);
        return { parts, text: parts.map((n) => n.data).join("") };
      });
      state.searchIndex.set(block, sets);
    }
  }

  function pattern(words) {
    const clean = words.trim()
      .replace(/[\\^$.*+?()[\]{}|\/]/g, "\\$&")
      .replace(/և|եւ/giu, "(?:և|եւ)")
      .replace(/\s+/g, "\\s+")
      .replace(/[-‐‑–—]/g, "[-‐‑–—]");
    return clean.length > 1 ? new RegExp(clean, "giu") : null;
  }

  function look(box, find, ranges) {
    let hit = false;
    for (const block of all("p", box)) {
      for (const { parts, text } of state.searchIndex.get(block) ?? []) {
        for (const m of text.matchAll(find)) {
          hit = true;
          const range = new Range();
          let at = 0;
          let begun = false;
          for (const node of parts) {
            const end = at + node.length;
            if (!begun && m.index < end) {
              range.setStart(node, m.index - at);
              begun = true;
            }
            if (begun && m.index + m[0].length <= end) {
              range.setEnd(node, m.index + m[0].length - at);
              break;
            }
            at = end;
          }
          ranges.push(range);
        }
      }
    }
    return hit;
  }

  function renderVersions(meta) {
    const today = new Date().toLocaleDateString("sv");
    const box = $("versions");
    const card = (info, name, wordKey) => {
      const url = info?.url || "";
      const link = url.startsWith("http")
        ? el("a", { href: url, target: "_blank", rel: "noopener noreferrer", text: url })
        : url;
      const isFuture = Boolean(info?.fromDate && info.fromDate > today);
      return el("div", { class: `version ${name}` }, [
        el("h2", { "data-t": wordKey, text: T[state.language][wordKey] }),
        el("p", { lang: "hy", text: info?.state || "" }),
        isFuture ? el("p", { class: "future", "data-t": "future", text: T[state.language].future }) : null,
        el("p", { class: "soft" }, [link]),
      ]);
    };
    box.replaceChildren(
      card(meta.before, "before", "before"),
      card(meta.after, "after", "after"),
    );
  }

  function renderFilters(counts) {
    const defs = [
      ["all", counts.total || 0],
      ["reworded", counts.reworded || 0],
      ["added", counts.added || 0],
      ["removed", counts.removed || 0],
      ["note", counts.note || 0],
      ["figures", counts.figures || 0],
    ].filter(([key, n]) => key === "all" || n > 0);

    $("filters").replaceChildren(...defs.map(([key, n]) =>
      el("button", {
        type: "button",
        "data-filter": key,
        "aria-pressed": String(state.filter === key),
      }, [
        el("span", { "data-t": key, text: T[state.language][key] }),
        " ",
        el("b", { text: String(n) }),
      ]),
    ));
  }

  function buildGap(group, openAll) {
    const details = el("details", {
      class: "gap",
      "data-gap-id": group.id,
      open: openAll ? true : false,
    }, [
      el("summary", {}, [
        el("b", { text: String(group.items.length) }),
        " ",
        el("span", { "data-t": "unchanged", text: T[state.language].unchanged }),
      ]),
      ...group.items.map((item) =>
        el("p", {}, [
          el("small", { text: `¶${item.key}` }),
          " ",
          item.text,
        ]),
      ),
    ]);
    return details;
  }

  function buildArticle(c) {
    const inlineP = el("p", {}, [renderParts(c.parts)]);
    const textWrap = el("div", { class: "text" }, [inlineP]);

    for (const [name, wordKey, dropTag] of [["was", "before", "ins"], ["now", "after", "del"]]) {
      const copy = inlineP.cloneNode(true);
      for (const node of all(dropTag, copy)) node.remove();
      textWrap.append(el("div", { class: name }, [
        el("small", { "data-t": wordKey, text: T[state.language][wordKey] }),
        copy,
      ]));
    }

    const attrs = {
      id: c.id,
      class: c.kind,
      "data-kind": c.kind,
    };
    if (c.figure) attrs["data-figures"] = "true";

    return el("article", attrs, [
      el("header", {}, [
        el("h2", { text: c.label || `¶${c.key}` }),
        el("span", { class: "kind", "data-t": c.kind, text: T[state.language][c.kind] || c.kind }),
        el("small", { text: c.ref || "" }),
      ]),
      c.head ? el("p", { class: "head", text: c.head }) : null,
      textWrap,
      c.noteParts ? el("p", { class: "note" }, [renderParts(c.noteParts)]) : null,
      c.bare ? el("p", { class: "bare", "data-t": "bare", text: T[state.language].bare }) : null,
    ]);
  }

  function renderBody(openUnchanged = false) {
    const main = $("main");
    const toc = $("toc-list");
    const mainNodes = [];
    const tocNodes = [];

    const gapsByAnchor = new Map();
    if (state.unchangedLoaded && Array.isArray(state.unchanged)) {
      for (const g of state.unchanged) {
        const key = g.beforeCardId || "__end__";
        if (!gapsByAnchor.has(key)) gapsByAnchor.set(key, []);
        gapsByAnchor.get(key).push(g);
      }
    }

    for (const c of state.changes) {
      if (gapsByAnchor.has(c.id)) {
        for (const g of gapsByAnchor.get(c.id)) mainNodes.push(buildGap(g, openUnchanged));
      }
      mainNodes.push(buildArticle(c));
      tocNodes.push(el("li", {}, [
        el("a", { href: `#${c.id}`, class: c.kind }, [
          el("b", { text: c.label || `¶${c.key}` }),
          c.snippet ? ` ${c.snippet}` : "",
        ]),
      ]));
    }

    if (gapsByAnchor.has("__end__")) {
      for (const g of gapsByAnchor.get("__end__")) mainNodes.push(buildGap(g, openUnchanged));
    }

    main.replaceChildren(...mainNodes);
    toc.replaceChildren(...tocNodes);

    state.cards = all("main > article");
    state.gaps = all("main > .gap");
    state.links = all("#toc a");
    buildSearchIndex();
  }

  function renderPageChanges(meta) {
    const box = $("page-changes");
    const items = meta.pageChanges || [];
    if (!items.length) {
      box.replaceChildren();
      return;
    }
    box.replaceChildren(el("details", { class: "gap page" }, [
      el("summary", {}, [
        el("b", { text: String(items.length) }),
        " ",
        el("span", { "data-t": "page", text: T[state.language].page }),
      ]),
      ...items.map((parts) => el("p", {}, [renderParts(parts)])),
    ]));
  }

  async function ensureUnchangedLoaded(entry, openAll = false) {
    if (state.unchangedLoaded || !entry?.unchanged) return;
    if (!state.unchangedPromise) {
      const btn = $("whole");
      btn.disabled = true;
      btn.textContent = T[state.language].loadingUnchanged;
      state.unchangedPromise = loadScript(entry.unchanged)
        .then(() => {
          renderBody(openAll);
          speak(state.language);
          apply();
        })
        .catch((err) => {
          $("loading").hidden = false;
          $("loading").textContent = err.message;
        })
        .finally(() => {
          btn.disabled = state.filter !== "all";
          btn.dataset.t = "whole";
          btn.textContent = T[state.language].whole;
        });
    }
    await state.unchangedPromise;
  }

  function apply() {
    const find = pattern($("search").value);
    const ranges = [];
    state.cards.forEach((card, i) => {
      const kind = state.filter === "all"
        || card.dataset.kind === state.filter
        || (state.filter === "figures" && "figures" in card.dataset);
      const hit = !find || look(card, find, ranges);
      card.hidden = !(kind && hit);
      if (state.links[i]) state.links[i].parentNode.hidden = card.hidden;
    });
    for (const gap of state.gaps) {
      gap.hidden = state.filter !== "all" || Boolean(find && !look(gap, find, ranges));
      if (find && !gap.hidden) gap.open = true;
    }
    for (const b of all("[data-filter]")) {
      b.setAttribute("aria-pressed", String(b.dataset.filter === state.filter));
    }
    $("whole").disabled = state.filter !== "all";
    $("nothing").hidden = [...state.cards, ...state.gaps].some((node) => !node.hidden);
    if (globalThis.CSS?.highlights) {
      CSS.highlights.set("found", new Highlight(...ranges));
    }
    mark();
  }

  function measure() {
    const bar = $("bar");
    const height = getComputedStyle(bar).position === "sticky" ? bar.offsetHeight : 0;
    document.documentElement.style.setProperty("--bar", `${height}px`);
    document.documentElement.style.scrollPaddingTop = `${height + 12}px`;
  }

  const visible = () => state.cards.filter((c) => !c.hidden);
  const reading = (list) => {
    const pad = parseFloat(document.documentElement.style.scrollPaddingTop) || 0;
    return list.findLastIndex((c) => c.getBoundingClientRect().top <= pad + 4);
  };

  function mark() {
    const list = visible();
    const i = reading(list);
    $("count").textContent = list.length ? `${Math.max(i + 1, 1)} / ${list.length}` : "0";
    const now = list[Math.max(i, 0)];
    state.cards.forEach((card, n) => {
      const link = state.links[n];
      if (!link) return;
      if (card !== now) return link.removeAttribute("aria-current");
      if (link.hasAttribute("aria-current")) return;
      link.setAttribute("aria-current", "true");
      const nav = $("toc");
      const a = link.getBoundingClientRect();
      const b = nav.getBoundingClientRect();
      if (a.top < b.top || a.bottom > b.bottom) nav.scrollTop += a.top - b.top - b.height / 3;
    });
  }

  function go(step) {
    const list = visible();
    const i = reading(list);
    list[Math.min(Math.max(i + step, 0), list.length - 1)]?.scrollIntoView();
  }

  function activeEntry() {
    return state.manifest?.redlines?.find((r) => r.id === state.activeId) || null;
  }

  async function loadRedline(id) {
    const entry = state.manifest?.redlines?.find((r) => r.id === id);
    if (!entry) return;

    state.activeId = id;
    state.meta = null;
    state.changes = [];
    state.unchanged = null;
    state.unchangedLoaded = false;
    state.unchangedPromise = null;
    state.filter = "all";
    $("search").value = "";
    $("whole").setAttribute("aria-pressed", "false");
    $("loading").hidden = false;
    $("loading").textContent = "Loading modular redline…";
    $("main").replaceChildren();
    $("toc-list").replaceChildren();
    $("page-changes").replaceChildren();

    try {
      await loadScript(entry.meta);
      await loadScript(entry.changes);
    } catch (err) {
      $("loading").textContent = `Error loading redline: ${err.message}`;
      return;
    }

    const meta = state.meta || {};
    $("loading").hidden = true;
    document.title = meta.title ? `${meta.title} — ArmLawDesk Redline` : "ArmLawDesk — Redline";
    $("doc-title").textContent = meta.title || entry.label || id;
    $("doc-subtitle").textContent = `${meta.counts?.total || 0} changes · ${meta.counts?.unchangedParas || 0} unchanged paragraphs (lazy-loaded)${meta.generatedAt ? ` · Built ${meta.generatedAt}` : ""}`;
    $("disclaimer-hy").textContent = meta.disclaimer?.hy || "";
    $("disclaimer-en").textContent = meta.disclaimer?.en || "";
    $("chunk-info").textContent = entry.txt ? `Plain text for review: ${entry.txt} · Data folder: redlines/${id}/` : `Data folder: redlines/${id}/`;

    const totalDocs = state.manifest?.redlines?.length || 0;
    $("doc-count-note").textContent = totalDocs === 1 ? "1 comparison available" : `${totalDocs} comparisons available`;

    renderVersions(meta);
    renderFilters(meta.counts || {});
    renderBody(false);
    renderPageChanges(meta);
    speak(state.language);
    apply();

    if (history.replaceState) {
      history.replaceState(null, "", `#id=${encodeURIComponent(id)}`);
    }
  }

  function bindControls() {
    $("search").addEventListener("input", async () => {
      const find = pattern($("search").value);
      if (find && !state.unchangedLoaded) {
        await ensureUnchangedLoaded(activeEntry(), false);
      }
      apply();
    });

    $("filters").addEventListener("click", (e) => {
      const b = e.target.closest("button[data-filter]");
      if (!b) return;
      state.filter = b.dataset.filter;
      apply();
    });

    $("previous").addEventListener("click", () => go(-1));
    $("next").addEventListener("click", () => go(1));

    $("side").addEventListener("click", (e) => {
      const btn = e.currentTarget;
      const next = btn.getAttribute("aria-pressed") !== "true";
      btn.setAttribute("aria-pressed", String(next));
      document.body.classList.toggle("side", next);
      mark();
    });

    $("whole").addEventListener("click", async (e) => {
      const btn = e.currentTarget;
      const next = btn.getAttribute("aria-pressed") !== "true";
      btn.setAttribute("aria-pressed", String(next));
      if (next && !state.unchangedLoaded) {
        await ensureUnchangedLoaded(activeEntry(), true);
        return;
      }
      for (const gap of state.gaps) gap.open = next;
      mark();
    });

    $("print").addEventListener("click", () => print());

    for (const b of all("[data-language]")) {
      b.addEventListener("click", () => speak(b.dataset.language));
    }

    $("redline-select").addEventListener("change", (e) => {
      loadRedline(e.target.value);
    });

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
      } catch { /* ignore */ }
      metaScheme.content = target === system ? "light dark" : target;
    });
    window.addEventListener("storage", (e) => {
      if (e.key === "color-scheme") metaScheme.content = e.newValue ?? "light dark";
    });

    let waiting = false;
    addEventListener("scroll", () => {
      if (!waiting) {
        waiting = true;
        requestAnimationFrame(() => { waiting = false; mark(); });
      }
    }, { passive: true });
    addEventListener("resize", () => { measure(); mark(); });
  }

  function initialId(list) {
    const hashMatch = location.hash.match(/(?:^#|&)id=([^&]+)/);
    const paramId = new URLSearchParams(location.search).get("id");
    const wanted = paramId || (hashMatch ? decodeURIComponent(hashMatch[1]) : "");
    if (wanted && list.some((r) => r.id === wanted)) return wanted;
    return list[0].id;
  }

  function init() {
    let lang = navigator.language?.startsWith("hy") ? "hy" : "en";
    try {
      const saved = localStorage.getItem("armlaw-language");
      if (saved === "hy" || saved === "en") lang = saved;
    } catch { /* ignore */ }
    state.language = lang;

    bindControls();
    const list = state.manifest?.redlines || [];
    if (!list.length) {
      $("loading").textContent = "No redlines registered in work/redlines/index.js yet. Run tools/compare.py on two saved acts.";
      speak(lang);
      return;
    }

    const sel = $("redline-select");
    sel.replaceChildren(...list.map((r) =>
      el("option", { value: r.id, text: r.label || r.id }),
    ));
    const chosen = initialId(list);
    sel.value = chosen;
    loadRedline(chosen);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
