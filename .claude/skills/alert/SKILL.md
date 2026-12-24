---
name: alert
description: Turns a checked /change report into a concise one-page client legal alert in Armenian or English, with zero client identifiers and every figure backed by official text. Use for /alert, client updates, or «հաճախորդի իրազեկում / ծանուցում».
argument-hint: "[change report in work/] [Armenian or English]"
---

Input: $ARGUMENTS

1. Open the checked `/change` report in `work/`. If no checked change report exists yet for this act, run `/change` first. If the target language (Armenian or English) was not specified, ask before drafting.
2. Re-read every paragraph in `library/` that you will cite. Include **nothing** that is not established by the checked change report and saved official texts.
3. Write `work/alert-<act>-YYYY-MM-DD.md` (Latin filename, at most 1 page):
   * Clear, client-facing title stating what changes;
   * `Law as of:` on its own line;
   * Two plain sentences stating what changes and when it takes effect (including any transitional deadline);
   * Section on **who is affected**: broad sector or entity categories only — never client names, and never a description so narrow in Armenia that it identifies 1–2 companies;
   * Section on **what to do and by when**: concrete compliance actions and deadlines, every number/date proved directly by a `[S…]` cited on that same line;
   * `Open:` practical uncertainties (e.g. pending implementing act or undesignated platform URL), naming **no** internal files, paths, or scripts;
   * Plain business prose in one language throughout — **no** `{calc: …}` tags in client copy. If the alert is in Armenian, write all headings (except `## Sources`) and dates (`2027 թվականի հունվարի 1`) in Armenian so `check.py` passes, keeping `Law as of:`, `Open:`, `View:`, `## Sources`, and `(future version)` / `(earlier version)` / `(draft)` in English;
   * `## Sources` containing only the `[S…]` lines cited in the alert, marks included.
4. Finish per `rules/documents.md`:
   * Run `python3 tools/check.py` -> run `second-reader` twice (re-running `check.py` after any fix).
   * Run `python3 tools/word.py` **only** if the lawyer explicitly asked for a Word `.docx` file.
5. In chat: the file path(s), any `second-reader` point not followed, and what the partner must review before sending. The lawyer distributes the alert, never ArmLawDesk.
