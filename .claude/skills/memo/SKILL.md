---
name: memo
description: Answers an Armenian public-law question in a checked 2-page legal memo with verbatim official quotes, Court of Cassation lookup, counter-arguments, and an explicit search audit. Use for /memo, legal research questions, or «իրավական եզրակացություն / տեղեկանք».
argument-hint: "[legal question]"
---

Question: $ARGUMENTS

1. Restate the question in one plain sentence (stripping any client name, TIN `ՀՎՀՀ`, or identifying detail per Rule 5). Confirm `Law as of:` (today by default, or the specific transaction/effective date the question asks about). If the legal outcome turns on missing generic facts (entity form, tax regime, residency, licence tier, threshold), ask at most 3 brief questions now before researching.
2. Send **only the question** (no files, no draft answer) to `second-reader` to obtain an independent list of expected acts across Armenia's legal hierarchy. Keep that list for Step 5.
3. Research, save (`python3 tools/save.py`), and read the governing acts in force on `Law as of:`, checking Armenia's hierarchy of norms («Նորմատիվ իրավական ակտերի մասին» ՀՀ օրենք):
   * Constitution & Constitutional Court decisions (`ՍԴՈ-...`);
   * Directly applicable EAEU (`ԵԱՏՄ`) regulations / ratified treaties (where customs, trade, or technical rules apply);
   * Codes and Laws (`ՀՕ-...-Ն`), testing `lex specialis` against general codes, checking ARLIS bare-number future points (`25)` — `check.py` refuses memos that overlook them!), and reading amending acts' transitional rules;
   * Implementing Government decrees (`N ...-Ն`) and CBA / SRC / PSRC / ministry normative acts;
   * Adopted `(future version)` acts or open e-Draft bills (`(draft)`) that will soon change the rule.
   Look actively for what cuts the other way: statutory exceptions, procedural preconditions, limitation periods, or conflicting subordinate rules.
4. Court practice: run `python3 tools/rulings.py "<keywords or article>" [civil|criminal|admin|anticorruption]` once to search saved rulings (`library/rulings/`, `library/concourt/`) and query `cassationcourt.am` (respects `robots.txt` and site terms; save any relevant URL with `save.py <url>`). Also check `inbox/` or ask whether the lawyer wants to drop PDF/DOCX rulings into `inbox/` (`python3 tools/save.py inbox/<file>`). Record accurately under `## Searched` (`Court rulings:`) what was found or why courts could not be searched.
5. Write `work/memo-<topic>-YYYY-MM-DD.md` (Latin filename, at most 2 pages):
   * Title; `Question:` (one line); `Law as of:` (own line).
   * **Short answer**: direct answer, confidence level, and the main condition it depends on.
   * **Analysis**: governing rules in order of normative rank, every statement and number backed by `[S…]` on that same line (use `{calc: …}` for any computed date or sum).
   * **Counter-arguments & risks**: exceptions, adverse interpretations, or pending amendments.
   * `View:` practical legal view and `Open:` points unsettled by statute (naming which body or court could settle them).
   * `## Searched` with these **exact 8 bullet labels** (each line must have a `[S…]`, an official URL, `searched, nothing found`, or `not searched: <reason>`):

```markdown
## Searched
- Higher-ranking acts: …
- Special laws: …
- Implementing decrees: …
- Transitional rules: …
- Later changes: …
- Drafts under way: …
- Court rulings: …
- Expected by the second reader: acts from its list included here, and any omitted with the reason
```

   * `## Sources`
   * If writing in Armenian: keep `Question:`, `Law as of:`, `View:`, `Open:`, `## Searched` + its 8 English labels, `searched, nothing found` / `not searched:`, `## Sources`, and version marks in English for `check.py` (which `word.py` translates), and write all narrative headings and dates (`2027 թվականի հունվարի 1`) in Armenian.
6. Finish per `rules/documents.md`:
   * Run `python3 tools/check.py` -> run `second-reader` twice (re-running `check.py` after any fix).
   * Run `python3 tools/word.py` **only** if the lawyer explicitly asked for a Word `.docx` file.
7. In chat: the short answer, the weakest/most open point, what was not searched, any `second-reader` point not followed with the reason, and the file path(s).
