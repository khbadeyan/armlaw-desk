# Documents in `work/`

## Form of every document in `work/`

* Under the title stands the day for which the law is stated: `Law as of: 19 December 2026`.
* Write numbers as digits (`10 days`, `AMD 5,000,000`, `7.25%`, `1 January 2027`). Every digit or month name on a content line or table row **must** appear in a `[S…]` cited on that **same** line/row, or inside `{calc: 15 December 2026 + 10 days = 25 December 2026}` so the lawyer checks the arithmetic by hand (do not use `{calc: …}` in client `/alert` copy).
* **Armenian documents are Armenian throughout**, including narrative headings, table headers, and dates (`2027 թվականի հունվարի 1` — never `1 January 2027`). Keep **only** the fixed script labels in English in the `.md` (which `word.py` translates): `Law as of:`, `Prepared:`, `Question:`, `View:`, `Open:`, `## Duties`, `## Searched` + its 8 bullet labels, `searched, nothing found`, `not searched:`, `## Sources`, the brief headings (`# Brief`, `## Look again`, `## Act now`, `## Worth knowing`, `## Left out`, `## Coverage`), and the version marks `(earlier version)`, `(future version)`, `(draft)`. Any other English heading in an Armenian document fails `check.py`.
* The last section is always `## Sources`. Copy official words verbatim (`…` skips words within the cited paragraph or paragraph range):

```text
## Sources
[S1] library/cba/hy-Board-decisions-11027-ed1d-v1.md ¶11 «exact Armenian words»
```

* If a quoted act is not in force on `Law as of:`, end its source line with `(earlier version)`, `(future version)`, or `(draft)` after `»`, and state that status in the prose. If `check.py` flags an act as repealed, find and save its replacement. If a non-ARLIS page has no automatic period, verify applicability from the act's text.
* Never add a `[S…]` merely to silence `check.py`. The quote must prove the entire claim it backs (old text does not prove the new rule; an effective-date clause does not prove nothing else changed). Unproved points belong under `View:` or `Open:`, or are omitted.
* File names in `work/` use Latin letters only: `1834-N`, never `1834-Ն`.
* Read surrounding paragraphs, definitions, exceptions, article-level amendment notes, and entry-into-force clauses before relying on any single paragraph.

## How to finish every document in `work/`

1. Run `python3 tools/check.py work/<file>.md` and fix every reported `PROBLEM` (and review every `note`).
2. Pass the checked `.md` path to the `second-reader` subagent and wait for its critique. Fix every error it proves from the text, then re-run `check.py`.
3. Pass the updated `.md` path **and** the first critique list back to `second-reader` once more (it audits only your fixes and any points you declined). Apply any remaining fix and re-run `check.py`. Do not run a third pass.
4. Output packaging:
   * For `/today` briefs: write the structured chunks under `work/findings/YYYY-MM/YYYY-MM-DD/` and register the date in `work/findings/index.js` per `rules/html.md`, then run `python3 tools/done.py` (unless scoped to a single practice).
   * For `/change` reports: ensure `work/redline.html#id=<slug>` from `compare.py` is ready.
   * For **any** document: run `python3 tools/word.py work/<file>.md` **only** when the lawyer explicitly asks for a Word `.docx` file.
5. In chat, disclose every `second-reader` point you chose not to follow, with the legal reason. Never drop one silently.

If the `second-reader` subagent is unavailable, delegate `.claude/agents/second-reader.md` to a general read-only subagent; if no subagent is available, explicitly warn the lawyer that no second reading was performed.
