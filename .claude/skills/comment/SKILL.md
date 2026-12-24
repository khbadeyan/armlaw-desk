---
name: comment
description: Drafts formal Armenian legislative comments and replacement wording on an open e-Draft bill or decree before its public consultation deadline. Use for /comment, e-Draft links/numbers, or «առաջարկություններ / առարկություններ e-Draft».
argument-hint: "[e-Draft URL or project ID]"
---

Target draft: $ARGUMENTS

1. Save `https://www.e-draft.am/projects/<id>/about` and **every** attached file (draft act, statement of reasons / `հիմնավորում`, annexes) with `python3 tools/save.py`. Quote the consultation closing date `[S…]` and calculate how many days remain.
2. Save (`save.py`) and read the current ARLIS in-force version of every act the draft amends, plus the enabling provision (`լիազորող նորմ`) of the parent law cited in the draft's preamble.
3. Audit the draft against Armenian legislative drafting and administrative-law rules, keeping **only** objections provable from the saved texts:
   * **Hierarchy & ultra vires** («Նորմատիվ իրավական ակտերի մասին» օրենք): conflict with the Constitution, EAEU/treaty rules, or higher-ranking statutes; secondary decree exceeding its parent law's enabling clause or imposing sanctions/restrictions reserved to statute (`օրենք`);
   * **Legal certainty & administrative procedure** («Վարչարարության հիմունքների և վարչական վարույթի մասին» օրենք): undefined or inconsistent terms, duties without a clear deadline/procedure/competent authority, discretionary rejection without objective grounds or cure window;
   * **Transitional & temporal gaps**: missing grandfathering (`անցումային դրույթներ`) for existing licences, contracts, or pending filings, retroactive effect, or insufficient lead time before entry into force;
   * **Unaccounted compliance impact**: operational or reporting burdens that contradict the `հիմնավորում`.
4. Show a numbered 1-line shortlist of the strongest points and ask the lawyer: (a) which stakeholder group they write from in generic terms (`"commercial banks"`, `"employers"`, `"IT operators"` — never a client name), and (b) which points to draft in full.
5. Write `work/comment-<id>-YYYY-MM-DD.md` in formal legal Armenian:
   * Armenian title, `Law as of:` on its own line;
   * For each chosen point:
     1. Quoted draft provision with `[S…]`;
     2. Legal and practical objection citing the in-force statute/decree `[S…]`;
     3. Proposed wording in full formal Armenian legislative style (`«…» բառերը փոխարինել «…» բառերով` or complete restated provision).
   * All narrative headings and dates (`2027 թվականի հունվարի 1`) must be in Armenian; keep `Law as of:`, `View:`, `Open:`, `## Sources`, and `(draft)` / `(future version)` / `(earlier version)` in English for `check.py`.
   * Under `## Sources`, every quote from the e-Draft page or draft attachments ends with `(draft)`.
6. Finish per `rules/documents.md`:
   * Run `python3 tools/check.py` -> run `second-reader` twice (re-running `check.py` after any fix).
   * Run `python3 tools/word.py` **only** if the lawyer explicitly asked for a Word `.docx` file.
7. In chat: 1-line summary per point, the comment deadline, any `second-reader` point not followed, and the file path(s). Remind the lawyer that they submit the comments themselves.
