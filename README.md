<div align="center">

# ArmLawDesk (`armlaw-desk`)

**An AI-powered Armenian legal & regulatory desk for lawyers.**
<br>
Monitor 8 official Armenian sources, generate redlines, draft checked memos, and prepare e-Draft comments—with every legal claim verified word-for-word against saved official texts.

<p>
  <img src="https://img.shields.io/badge/OS-Mac%20%26%20Windows-10284b?style=flat-square" alt="Mac & Windows">
  <img src="https://img.shields.io/badge/AI-Claude%20Code%20%C2%B7%20Antigravity%20%C2%B7%20Codex-2f5ea6?style=flat-square" alt="Claude Code, Antigravity & Codex">
  <img src="https://img.shields.io/badge/Languages-Armenian%20%26%20English-0f5130?style=flat-square" alt="Armenian & English">
  <img src="https://img.shields.io/badge/Verification-Quote%20%26%20Privacy%20Checked-8a2412?style=flat-square" alt="Quote & Privacy Checked">
</p>

<img src="guide/hero.jpg" alt="ArmLawDesk Legal Brief and Redline Comparison Preview" width="880">

</div>

---

## How It Works

```mermaid
flowchart LR
  S["8 Official Sites<br/>(ARLIS, e-Draft, e-Gov, CBA, SRC, PSRC, CPC, CC)"] -->|/today| B["Morning Brief<br/>(work/index.html)"]
  B -->|/change| R["Before/After & Redline<br/>(work/redline.html)"]
  R -->|/alert| A["1-Page Client Alert<br/>(HY / EN)"]
  Q["Legal Question / Draft / Old Memo"] -->|/memo, /comment, /verify| D["Checked Draft<br/>(work/*.md)"]
  D --> V["Python Checks + Second Reader<br/>(check.py · privacy.py · second-reader)"]
  V --> O["Browser Views or Word .docx<br/>(with formal statutory footnotes)"]
```

## What Lawyers Achieve With ArmLawDesk

| Without ArmLawDesk | With ArmLawDesk |
|---|---|
| Manually checking ARLIS, e-Draft, e-gov, CBA, SRC, PSRC, CPC, and Constitutional Court every morning | **`/today`** scans all 8 sites, sorts updates by your practice, and builds a filterable brief ([`work/index.html`](work/index.html)) with zero items silently dropped |
| Comparing old vs. new laws line-by-line by hand | **`/change`** generates a before/after table, interactive browser redline ([`work/redline.html`](work/redline.html)), transitional rules, and a compliance duties table |
| Spending hours checking hierarchy of norms and formatting citations | **`/memo`** drafts a 2-page public-law memo ordered by normative rank, checks `cassationcourt.am` & saved rulings, and audits what was/wasn't searched |
| Drafting legislative feedback from scratch | **`/comment`** audits open e-Draft bills against higher laws & administrative procedure rules and drafts formal Armenian replacement wording |
| Re-checking old memos and client updates manually | **`/verify`** audits old texts clause-by-clause against law in force today; **`/alert`** turns a `/change` report into a 1-page client alert |

---

## Install in 1 Step (Recommended)

Open **Claude Code**, **Antigravity**, or **Codex**, paste this repository link, and say:

> **"Install https://github.com/khbadeyan/armlaw-desk"**

<details>
<summary><strong>Install instructions for the AI agent</strong> (run automatically when a user says "install")</summary>

1. **Clone the repository** (if not already inside it) into `~/Desktop/armlaw-desk` (Mac) or `%USERPROFILE%\Desktop\armlaw-desk` (Windows):
   ```bash
   git clone https://github.com/khbadeyan/armlaw-desk.git armlaw-desk
   cd armlaw-desk
   ```
2. **Verify Python 3.9+ and Poppler (`pdftotext`)**:
   * **Mac:** check `python3 --version` and `pdftotext -v`. If `pdftotext` is missing and Homebrew is installed, run `brew install poppler`.
   * **Windows:** check `python --version` (or `py -3 --version`) and `pdftotext -v`. If missing, install via `winget install Python.Python.3.12` and `winget install oschwartz10612.Poppler`.
3. **Run the offline self-test** (must print `selftest passed`):
   ```bash
   python3 tools/selftest.py   # or: python tools/selftest.py on Windows
   ```
4. **Ensure empty runtime folders exist**: `inbox/` and `library/` (tracked via `.gitkeep`).
5. **Open the welcome guide** (`START.html` or `START-hy.html` in the browser) and instruct the lawyer:
   * **Claude Desktop:** open **Code → Open a folder**, select `armlaw-desk`, set **Runs on** to **Local**, and trust the folder.
   * **Antigravity:** open the `armlaw-desk` folder and select the **`armlaw-desk`** agent.
   * **Codex (App or CLI):** open the `armlaw-desk` folder (or run `codex` inside it). Codex reads `AGENTS.md` automatically; invoke workflows by name or read `.claude/skills/<command>/SKILL.md`.
   * **Updates later:** double-click `update.command` (Mac) or `update.bat` (Windows), or run `git pull --ff-only`.

</details>

---

## Quick-Start Guide for Lawyers

> **Full visual guide:** open [`START.html`](START.html) (English) or [`START-hy.html`](START-hy.html) (Հայերեն) in your browser.

### Step 1 — Open `armlaw-desk`
* **Claude Desktop (Mac or Windows):** Sign in → **Code** → **Open a folder** → select `armlaw-desk` → set **Runs on** to **Local** (trust the folder when asked).
* **Terminal (Mac / Windows):** Double-click `claude-code-mode.command` (Mac) or `claude-code-mode.bat` (Windows).
* **Antigravity:** Open the `armlaw-desk` folder and select the **`armlaw-desk`** agent.
* **Codex (App or CLI):** Open the `armlaw-desk` folder in Codex (or run `codex` inside `armlaw-desk`). Codex reads `AGENTS.md` automatically; ask for `/today`, `/change`, `/memo`, `/comment`, `/alert`, or `/verify` (Codex follows `.claude/skills/<command>/SKILL.md`).

### Step 2 — Choose What You Follow
By default, `watch.md` tracks all major business-law practices so one morning `/today` brief serves the whole firm (filterable by practice in `work/index.html`). You can switch anytime in plain English or Armenian using presets in [`watch-presets/`](watch-presets):
* *"Switch to the Tax watch preset"* (`tax-customs-eaeu.md`)
* *"Follow banking and the Law on Procurement"* (`banking-finance.md`, `corporate-ma.md`, `litigation-disputes.md`, `labour-immigration-realestate.md`, `energy-procurement-competition-it.md`)

### Step 3 — Run a Command (or Just Ask)

| Command | What it produces | Example |
|---|---|---|
| `/today` | Morning brief across 8 sites + practice filter (`work/index.html`) | `/today` or `/today Banking` |
| `/change` | Before/after report + interactive redline (`work/redline.html`) + duties table | `/change Government decree N 1834-Ն of 17 December 2026` |
| `/memo` | 2-page checked memo + Court of Cassation lookup + `## Searched` audit | `/memo Which rules for procurement coordinators change on 1 Jan 2027?` |
| `/comment` | Formal Armenian comments & legislative wording on an e-Draft bill | `/comment https://www.e-draft.am/projects/11195` |
| `/alert` | 1-page client alert (Armenian or English) from a `/change` report | `/alert the report on decree N 1834-Ն, in English` |
| `/verify` | Audits an old memo/article as `right`, `wrong`, `outdated`, or `soon changing` | `/verify [paste text]` |

* **Need a Word document?** Ask *"Export as Word"* — `tools/word.py` generates a `.docx` with formal Armenian/English statutory footnotes (`հոդված / մաս / կետ / Հավելված`). Add your firm's blank letterhead at `template/firm.docx` (gitignored, never pushed to GitHub).
* **Have a court ruling PDF/DOCX?** Drop it into `inbox/` and say *"Read the ruling in inbox and use it in the memo."*
* **Keep memos current:** Say *"I approve this memo. My name is [Name]"* — future `/today` runs will re-check quoted pages and warn you if the law or effective period changes.

---

## Why Lawyers Can Trust It

Every finished document passes **deterministic Python verification** plus an **independent adversarial second-reader** (`second-reader`) before you see it:

1. **Verbatim Quote & Number Verification (`tools/check.py`)** — Every `[S…]` citation, digit, date, and month is checked against the saved official text in `library/`.
2. **In-Force & Bare-Point Guard (`tools/check.py`)** — Confirms each ARLIS act is in force on `Law as of:` and blocks documents that overlook ARLIS bare-number future clauses (e.g. `25)` where text is not yet in force).
3. **Advocate Secrecy / Public-Law Guard (`tools/privacy.py`)** — Automatically blocks 8-digit `ՀՎՀՀ` TINs, `ՀԾՀ` numbers, IDs, private `«…» ՍՊԸ/ՓԲԸ` client entities, emails, and phones. **Never paste client names or confidential matter facts.**
4. **Adversarial Second Reader (`second-reader`)** — Reviews every document twice against surrounding paragraphs (±3 paragraphs), definitions, exceptions, and transitional clauses (`Եզրափակիչ մաս և անցումային դրույթներ`).
5. **Lean & Isolated** — Pre-configured to ignore unrelated coding plugins, hooks, and external MCP servers so sessions stay fast, focused, and token-efficient.

---

## Covered Official Sources

| Watched by `/today` | On-Demand Lookup (`/memo`, `/change`, `/comment`) |
|---|---|
| **ARLIS** (`arlis.am` — normative acts) | **ARLIS Search** by act number & adoption date (`tools/find.py`) |
| **e-Draft** (`e-draft.am` — open draft laws & decrees) | **Court of Cassation** single-question lookup (`tools/rulings.py` on `cassationcourt.am`) |
| **e-Gov** (`e-gov.am` — Government decrees) | **Manual Rulings** via `inbox/` (PDF or DOCX) |
| **SRC** (`src.am` — Tax Service clarifications & orders) | |
| **CBA** (`cba.am` — Central Bank decisions & circulars) | *Not watched:* `parliament.am` (`robots.txt`), `minfin.am` (no dated list), `datalex.am` |
| **PSRC** (`psrc.am` — energy & telecom sessions/tariffs) | |
| **CPC** (`competition.am` — competition rulings) | |
| **Constitutional Court** (`concourt.am` — `ՍԴՈ` rulings) | |

---

## Updating Later

Double-click **`update.command`** (Mac) or **`update.bat`** (Windows), or run `git pull --ff-only`.
Your local `library/`, `inbox/`, `work/` outputs, and `template/firm.docx` are gitignored—updates never overwrite your work.

---

<p><sub>
<strong>Հրաժարում պատասխանատվությունից.</strong> Սույն գործիքակազմը, ամփոփումներն ու տեքստային համեմատությունները կրում են բացառապես տեղեկատվական բնույթ և չեն հանդիսանում իրավաբանական խորհրդատվություն։ Պարտադիր ստուգեք պաշտոնական հրապարակումը։
<br>
<strong>Disclaimer:</strong> This toolkit, its summaries, and redline comparisons are provided for informational purposes only and do not constitute legal advice. Always verify against the official published source.
</sub></p>
