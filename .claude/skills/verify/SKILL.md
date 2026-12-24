---
name: verify
description: Audits an existing legal memo, draft, or external article clause-by-clause against Armenian official texts in force today. Use for /verify, checking if an old memo is still accurate, or «ստուգել տեղեկանքը / տեքստը».
argument-hint: "[file in work/ or pasted text]"
---

Material to verify: $ARGUMENTS

1. Sanitize first (Rule 5): if text was pasted, strip any client names, TINs (`ՀՎՀՀ`), contract numbers, or identifying matter facts—replacing them with generic roles (`"the company"`)—before saving `work/verify-<topic>-input.md`, and tell the lawyer if anything was redacted. If an existing `work/` file was named, read it directly.
2. Break the text into distinct legal claims (rule, rate, threshold, deadline, addressee, authority, sanction, citation). For each claim, find (`python3 tools/find.py`), save (`python3 tools/save.py`), and read the act **in force today** on ARLIS or the relevant regulator site — and check whether an adopted `(future version)` or bare-number point (`25)`) is already scheduled to change it soon.
3. Write `work/verify-<topic>-YYYY-MM-DD.md` (Latin filename):
   * Title, `Law as of:` (today's date) on its own line;
   * Table of findings: `Claim reviewed` | `Status` (`right`, `wrong`, `outdated`, `soon changing`, or `not found`) | `Official rule & text` (with `[S…]` in every row proving every number, date, and article cited);
   * **`check.py` number rule**: Never repeat an unverified or wrong digit, date, or month name from the old text outside a `[S…]`-backed quote — either describe the old error in non-numeric words (e.g. `"states a longer deadline"`) or quote the repealed version via a saved ARLIS file marked `(earlier version)`.
   * `Open:` claims depending on court practice or unwatched sources, followed by `## Sources`.
   * If writing in Armenian: write narrative headings, table headers, and dates (`2027 թվականի հունվարի 1`) in Armenian, keeping `Law as of:`, `Open:`, `View:`, `## Sources`, and version marks in English.
4. Finish per `rules/documents.md`:
   * Run `python3 tools/check.py` -> run `second-reader` twice (re-running `check.py` after any fix).
   * Run `python3 tools/word.py` **only** if the lawyer explicitly asked for a Word `.docx` file.
5. In chat: list `wrong`, `outdated`, and `soon changing` claims worst-first, note any unwatched sources, name any `second-reader` point not followed, and give the file path(s).
