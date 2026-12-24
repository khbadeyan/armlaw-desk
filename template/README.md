# Firm Word Template (`template/firm.docx`)

Place a blank copy of the law firm's Word letterhead here named **`firm.docx`**.

1. Open the firm's standard Word letterhead in Microsoft Word, delete any client or sample body text (keep the header, footer, logo, margins, and styles `Normal`, `Heading 1`–`Heading 4`, `Footnote Text`, `Table Grid`), and save it as `template/firm.docx`.
2. When `template/firm.docx` is present, `python3 tools/word.py work/<file>.md` automatically adopts the firm's header, footer, page setup, and styles while generating formal Armenian or English statutory footnotes (`հոդված / մաս / կետ / Հավելված`) and the bilingual disclaimer.
3. Until `firm.docx` is added, `word.py` uses a clean built-in A4 `Noto Sans Armenian` layout.
