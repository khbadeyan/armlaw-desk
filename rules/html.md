# HTML output, findings, and redlines layout

Build modular HTML instead of Word `.docx` files (run `word.py` only if the lawyer explicitly asks for Word). The checked `.md` file in `work/` remains the source of truth for `check.py`, `done.py`, and `approve.py`.

## Folder structure

```text
work/
  index.html                        # Thin brief shell — no inline CSS, no inline finding data
  redline.html                      # Thin redline shell — no inline CSS, no inline diff data
  assets/
    styles.css                      # Brief stylesheet (light/dark, responsive, print)
    app.js                          # Brief client script (loads manifest + chunks, renders, filters)
    redline.css                     # Redline stylesheet (light/dark, side-by-side, responsive, print)
    redline.js                      # Redline client script (switcher, lazy unchanged text, search, hy/en)
    images/                         # External images/SVGs if any
  findings/
    index.js                        # Manifest of brief dates and source chunk paths
    YYYY-MM/
      YYYY-MM-DD/
        meta.js                     # Prepared date, Law as of, coverage, left-out groups, notes
        <source>.js                 # One file per official source: arlis.js, cba.js, edraft.js, egov.js, psrc.js, concourt.js, src.js, cpc.js
  redlines/
    index.js                        # Manifest of all redline comparisons for the document switcher
    <old>-to-<new>/
      meta.js                       # Title, before/after versions, counts, ARLIS page-only changes, disclaimer
      changes.js                    # Changed provisions only (loaded immediately)
      unchanged.js                  # Unchanged paragraph gaps (lazy-loaded on "Whole act" or search)
  redline-<old>-to-<new>.txt        # Plain-text redline for the agent to read in full
```

## Format rules

1. **Works directly via `file://` and `http://`.** Brief files register via `window.ARMLAW.register*()` and redline files register via `window.ARMLAW_REDLINE.register*()`, loaded dynamically as `<script>` tags so opening `work/index.html` or `work/redline.html` directly from Finder works without CORS errors or a local server. Only append `?v=` cache-busting query strings on `http:`/`https:`.
2. **No inline assets or bundled data.** Keep all CSS in `assets/*.css`, all logic in `assets/*.js`, any images in `assets/images/`, findings in `findings/YYYY-MM/YYYY-MM-DD/<source>.js`, and redlines in `redlines/<slug>/*.js`. The only inline script permitted in `index.html` or `redline.html` is the 1-line color-scheme FOUC-prevention snippet.
3. **Never overwrite earlier redlines.** `tools/compare.py` appends/updates each comparison in `work/redlines/index.js`, so the redline dropdown switcher in `work/redline.html` lets the lawyer change which comparison they are reviewing (`#id=<slug>` deep-links work too). Both headers cross-link between **Briefs** (`index.html`) and **Redlines** (`redline.html`).
4. **Organize findings by publish date and source.** Each finding object carries: `id`, `title`, `priority` (`act-now` | `worth-knowing`), `source` (`arlis` | `cba` | `edraft` | `egov` | `psrc` | `concourt` | `src` | `cpc`), `sourceLabel`, `docNumber`, `publishedDate`, `effectiveDate`, `effectiveStatus` (`in-force` | `future` | `draft` | `pending`), `practices` (array), `waitingIds` (array of `#N`), `whatChanges`, `fromWhen`, `whoAffected`, `view`, `openPoints`, `officialUrls` (array of `{label, url}`), and `sources` (array of `{id, path, para, quote, status, eye}` copied verbatim from the checked `.md`).
5. **Verbatim citations, searchable disclosures.** Render `[S…]` citations as native `<details>` disclosures so exact Armenian quotes stay expandable on demand, printable, and searchable via Find in Page.
6. **Preserve the ArmLawDesk visual language.** Use the firm desk palette (`#10284b` navy ink, `#eef4fc` wash, `#ffb56b` accent, `#0f5130`/`#dcf3e4` proof/in-force, `#8a2412`/`#fde8e4` alert), `light-dark()` with `prefers-color-scheme` fallbacks, clean typography supporting Armenian (`Noto Sans Armenian`), container-query cards, and print styles.
7. **Updating later.** To update one source or add a new brief date, add or edit only the relevant `findings/YYYY-MM/YYYY-MM-DD/<source>.js` file and `findings/index.js`, after updating and re-checking the corresponding `.md` file with `check.py`. For a redline, re-run `python3 tools/compare.py <old.md> <new.md>`.
