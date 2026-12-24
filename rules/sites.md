# How to read the sites

* **ARLIS** has the law in force. An amending act's saved page lists, under `## Links`, each act it changes **twice: the version before, then the version after**. Save both and compare them: that is the redline. If only one is there, ARLIS has not incorporated the change yet: say so, and read the instruction in the amending act.
* **A point with only a number**, such as `25)`: ARLIS leaves out text that is not in force yet, and `check.py` refuses a document that quotes that section without addressing it. Never treat `25)` as empty. Find the amending act in the notes under the article, save and cite it, and say from when it applies (or disclose it under `Open:` if the amending act cannot be read).
* Act numbers repeat every year. Match the number **and** the adoption date.
* **Court rulings**: Constitutional Court rulings (`ՍԴՈ-...`) are watched on `concourt.am`. For a legal question in `/memo`, run `python3 tools/rulings.py "<keywords or article>" [civil|criminal|admin|anticorruption]` once to check already-saved rulings in `library/rulings/` and query `cassationcourt.am` (respecting `robots.txt` and site terms; no bulk scraping). Save any relevant hit with `save.py <url>`. If `cassationcourt.am` is unavailable or returns a client-side shell, ask the lawyer to drop PDF/DOCX rulings into `inbox/` (`save.py inbox/<file>`) and note what was or was not searched under `## Searched`.
* **e-Draft**: save `https://www.e-draft.am/projects/<id>/about`. If the text or `հիմնավորում` is in an attached file, save that file too.
* **Government decrees** are on ARLIS as text and on `e-gov.am` as PDF. Same number and date = one decree: describe it once and name both `#N` items. Prefer ARLIS for quotes and `Կարգավիճակ`.
* **PSRC** files are mostly scans, and the site adds files to a session page later. Save the page again to see if it changed.
* When `save.py` says there is no readable text, open the PDF with Read and follow its message.
* WebSearch may help you find an official address. Never quote a search result.
