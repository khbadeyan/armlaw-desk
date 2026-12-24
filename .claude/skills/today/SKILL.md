---
name: today
description: Shared firm or single-practice morning legal brief across Armenia's 8 watched official sites (ARLIS, e-Draft, e-gov, CBA, SRC, PSRC, CPC, Constitutional Court), tagged by practice with zero items silently dropped. Use for /today, "what is new", or «ի՞նչ նոր բան կա».
argument-hint: "[optional: practice or act, e.g. Tax or Banking only]"
---

Scope filter (if any): $ARGUMENTS

1. Run `python3 tools/still.py` (re-checks pages quoted in `work/approved.md`), then `python3 tools/new.py`. Read `watch.md` — if `## Practices` and `## Acts` are both empty, ask which practice preset from `watch-presets/` to load first. Read **all** of `library/waiting.txt` (in chunks if long; never skip lines).
2. Triage **every** `#N` item (if `$ARGUMENTS` names one practice or act, triage only matching items and leave the rest waiting for the next full brief):
   * **Act now**: matches `watch.md`, and took effect in the last 7 days, takes effect in the next 14 days, or closes for e-Draft comments in the next 14 days.
   * **Worth knowing**: matches `watch.md`, or a general normative act (`-Ն`, law/code amendment, general CBA/SRC/PSRC rule, Constitutional Court `ՍԴՈ-...`) affecting businesses broadly.
   * **Left out**: everything else (single-entity `-Ա` exemptions/licences/appointments outside watched sectors, state/municipal budget transfers, internal state admin), grouped with a clear reason. Whenever a title does not settle relevance, save and inspect the text first.
3. For **Act now** and **Worth knowing**, run `python3 tools/save.py <url>` and read the saved text:
   * Merge duplicate Government decrees appearing on both `arlis` and `egov` (same number and date = one entry listing both `#N` ids; prefer ARLIS text for quotes and `Կարգավիճակ` in-force status).
   * Distinguish adoption/signing date, publication date, and entry-into-force date (plus any retroactive or transitional clause). Flag ARLIS bare-number points (`25)`) whose future wording lives in an amending act.
   * Tag each item with one or more canonical firm practice labels (`Corporate`, `Tax`, `Banking`, `Disputes`, `Labour`, `Immigration`, `Real Estate`, `Procurement`, `Competition`, `Energy`, `Telecom`, `IP/IT`) so every lawyer filtering `work/index.html` by their practice sees their items immediately.
   * Update `watch.md` under `## Open drafts`: add newly surfaced open e-Draft bills with closing dates, remove closed ones, re-save watched open drafts with `save.py`, and report any draft whose text changed.
4. Write `work/brief-YYYY-MM-DD.md` (append `-2` for a second brief the same day) with these exact English section headings (required by `check.py` and `done.py`):

```markdown
# Brief
Prepared: 24 December 2026
Law as of: 24 December 2026

## Look again
- Each approved document flagged LOOK AGAIN by still.py, with every reason and any unreadable page. Omit this section if none.

## Act now
### Action-oriented headline, at most 12 words
- **Practices:** Tax, Corporate
- **What changes:** … [S1]
- **From when:** … [S2]
- **Who is affected:** … [S1]
- **View:** practical step for counsel; `Open:` any unresolved gap
- **Official text:** [ARLIS](https://…) (#12, #45)

## Worth knowing
- **[Banking]** One concise sentence with effective status. [S3] [Official text](https://…) (#13)

## Left out
- Clear group reason: #14, #15, #16

## Coverage
The COVERAGE lines of new.py verbatim, including every FAILED and NOT WATCHED source.

## Sources
[S1] …
```

   * Write every item number in full (`#14, #15, #16`, never `#14–16`).
   * Every digit or month on a content line must appear in a `[S…]` cited on that same line, or inside `{calc: …}`.
5. Finish per `rules/documents.md` and `rules/html.md`:
   * Run `python3 tools/check.py` -> run `second-reader` twice (re-running `check.py` after any fix).
   * Write `work/findings/YYYY-MM/YYYY-MM-DD/meta.js` and `<source>.js` files (setting each finding's `practices` array to the canonical practice labels above) and register the brief at the top of `work/findings/index.js` so `work/index.html` renders and filters by practice cleanly.
   * Run `python3 tools/done.py work/brief-YYYY-MM-DD.md` (skip `done.py` only when `$ARGUMENTS` restricted the brief to one practice/act; instead state how many items remain waiting).
   * Run `python3 tools/word.py` **only** if the lawyer explicitly asked for a Word `.docx` file.
6. In chat (at most 12 lines): any `LOOK AGAIN` warnings first, **Act now** headlines grouped or tagged by practice with dates, counts (read / included / left out), any `FAILED` site, `work/index.html`, and `work/brief-YYYY-MM-DD.md`.
