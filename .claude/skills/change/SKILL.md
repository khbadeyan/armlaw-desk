---
name: change
description: Exact before-and-after analysis and redline of an Armenian law, code, decree, or regulator decision, including transitional rules and compliance duties. Use for /change, an act number, an ARLIS link, or «ի՞նչ է փոխվել».
argument-hint: "[act title, number + adoption date, or ARLIS link]"
---

Target act: $ARGUMENTS

1. Locate and save the act (`python3 tools/find.py "<number>" [YYYY-MM-DD]`, then `python3 tools/save.py <url>`). Armenian act numbers reset every year (`ՀՕ-...-Ն`, decree `N ...-Ն`, CBA `... Լ`), so match both number and adoption date; if several acts match, list them with dates and ask.
2. Identify the versions before and after:
   * **Amending act on ARLIS**: look under `## Links` — ARLIS lists each amended act twice (version before, then version after). If only one version is listed, ARLIS has not consolidated the amendment yet: state that clearly and analyze the amending act's operative clauses against the current consolidated text.
   * **Principal code, law, or decree**: inspect its ARLIS amending-acts list; if the lawyer gave a period, cover all amendments in that window.
3. Save both versions with `save.py` and run `python3 tools/compare.py <old.md> <new.md>`. Read the entire `work/redline-*.txt` diff before deciding what is substantive vs technical.
4. Check the four places Armenian amendments hide legal traps:
   * **Final & transitional provisions** (`Եզրափակիչ մաս և անցումային դրույթներ`) of the **amending act itself** — entry into force, retroactive/prospective application (`տարածվում է ... ծագած հարաբերությունների վրա`), grandfathering of licences/contracts, and deadlines for implementing decrees (ARLIS does not copy these into the consolidated act).
   * **Bare-number points** (`25)` with no text on ARLIS because not yet in force): find the amending act named in the note under the article, save it, and read the actual future text and effective date.
   * **Enabling statute** cited in the preamble (`նախաբան`), which often explains why the rule changed and what subordinate acts remain pending.
   * **Surrounding definitions, conditions, and exceptions** (±3 paragraphs around each changed provision).
5. Write `work/change-<act>-YYYY-MM-DD.md` (Latin filename, e.g. `change-1834-N-2026-12-19.md`):
   * Title, `Law as of:` on its own line, and a 2-sentence executive summary (what changes + from when).
   * Before-and-after table (`Provision`, `Before`, `After`, `Effective from`) with `[S…]` in every row proving every number, date, and article number cited in that row.
   * `## Duties` table: `Who` | `Must do what` | `By when` | `Article / clause` | `Sanction (if stated in text)` — every row backed by `[S…]`.
   * Practical assessment (`View:` and `Open:`) and `## Sources`.
   * If writing in Armenian: keep `Law as of:`, `## Duties`, `View:`, `Open:`, `## Sources`, and `(earlier version)` / `(future version)` / `(draft)` in English for `check.py`, and write all other headings and dates (`2027 թվականի հունվարի 1`) in Armenian.
6. Finish per `rules/documents.md`:
   * Run `python3 tools/check.py` -> run `second-reader` twice (re-running `check.py` after any fix).
   * Keep the modular redline (`work/redline.html#id=<slug>`). Run `python3 tools/word.py` **only** if the lawyer explicitly asked for a Word `.docx` file.
7. In chat: the 2 summary sentences, `work/redline.html#id=<slug>`, the `.md` report path (and `.docx` if requested), any `second-reader` point not followed with the reason, and anything that could not be compared.
