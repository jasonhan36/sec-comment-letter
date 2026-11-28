# Learnings

Personal cheat sheet: patterns and idioms used in this project, one line each.

## Regex

| Pattern | What it does | Used in |
|---|---|---|
| `^UPLOAD` | `^` anchors to the start of a line, so only rows whose first column is UPLOAD match, not names containing "upload" | `grep` on form.idx |

## pandas

| Idiom | What it does / why | Used in |
|---|---|---|
| `pd.DataFrame(list_of_dicts)` | Each dict becomes a row, keys become columns | warm-up |
| `df.dtypes` / `.astype(int)` / `pd.to_datetime(col, format="%Y-%m-%d")` | Check and fix types; everything read from text starts as `str` (pandas 3's text type, formerly `object`) | warm-up |
| IDs stay text | CIKs and accession numbers are identifiers: no arithmetic, and `int` drops leading zeros | warm-up |
| `(col < 2000).mean()` | Mean of a True/False column = share of Trues | warm-up |
| `pd.cut(col, bins=[...], labels=[...])` | Bucket numbers into labelled ranges; bins are right-closed `(a, b]` by default (`right=False` flips it) | warm-up |
| `df.groupby(key).agg(n=("col", "size"), med=("col", "median"))` | Named aggregation, like `COUNT(*) AS n, MEDIAN(col) AS med` | warm-up |
| `.dt.month` | Date parts from a datetime column (only after `to_datetime`) | warm-up |
| `.str.extract(r"(\d{10}-\d{2}-\d{6})", expand=False)` | Regex on every row at once; the parentheses mark what to keep | warm-up |
| `df["col"]` over `df.col` | Attribute access breaks for names with spaces or names that clash with methods (`df.size`, `df.count`) | warm-up |
| `duckdb.sql("SELECT … FROM df").df()` | DuckDB queries a DataFrame by its variable name and returns a DataFrame | warm-up |

## DuckDB / SQL

| Idiom | What it does / why | Used in |
|---|---|---|

## EDGAR / data gotchas

- `form.idx` is fixed-width text padded with spaces (no tabs, no commas). 8 preamble lines + a header line + a dashes line, so data starts on line 11.
- The column headers in `form.idx` sit 5 characters left of the data (header `CIK` at 74, data at 79). Never take column positions from the header line.
- Company names contain spaces, commas, `&` and leading digits (`5&2 Studios, Inc.`), so neither "split on spaces" nor CSV parsing works.
- File name column `edgar/data/{cik}/{accession}.txt`; the filing folder is the accession with dashes removed: `edgar/data/1877461/000000000026000867/`.
- UPLOAD accession numbers start with `0000000000`: the SEC itself is the filer, not the company.
- Q1 2026: 767 UPLOAD letters; `form.idx` is 57.8 MB.
- An UPLOAD folder holds: `{acc}-index.html` (human index page; its table shows each document's Type, e.g. LETTER), `{acc}-index-headers.html` (filing header as HTML), `{acc}.txt` (complete submission: header + every document), `filename1.pdf` (the letter, type LETTER) and `filename2.txt` (type TEXT-EXTRACT: SEC's own text version of the PDF).
- The complete submission `.txt` header has `STANDARD INDUSTRIAL CLASSIFICATION: SERVICES-PREPACKAGED SOFTWARE [7372]`, i.e. the SIC code without the submissions JSON.
- TEXT-EXTRACT text has hard line breaks mid-sentence (`your\nregistration\nstatement`), so lines must be re-joined before regex on sentences.
- Not every letter is "review complete": some say "we have not reviewed and will not review" (no-review letters). Both have zero numbered comments.
- In a random sample of 10 Q1 folders, every one had `filename1.pdf` + `filename2.txt`. PDF size is ~27.5 KB of fixed overhead regardless of length; use the **text** file size as the proxy for letter length (1 KB ≈ short no-comment letter).
- Anatomy of a comment letter (Elite Pharmaceuticals, 10-K): date → address → `Re:` block (company / form reviewed / filed date / File No.) → boilerplate ("We have limited our review…", "Please respond… within ten business days", "After reviewing your response…") → heading lines → `1.` comments → `In closing, we remind you…` → contact names → signature with the Corp Fin office (e.g. "Office of Life Sciences", a free industry signal).
- Headings are a stack of short lines before a comment: form → statement area → `Note 1. Summary of Significant Accounting Policies` → `Revenue Recognition, page F-8`. A comment with no heading of its own (comment 3) inherits the previous one.
- Splitter traps seen in TEXT-EXTRACT: hard wraps mid-sentence (wrapped lines can start at column 0); page header `March 4, 2026` / `Page 2` inside a comment; bullets dropped (sub-items only show as deeper indentation); `Note 14.` in headings; a wrapped line starting `50-40,` (ASC 280-10-50-40); references like "response to prior comment four"; the last comment runs straight into "In closing" with no blank line.
- `Re:` block variations: several forms in one letter (`Form 10-K…` + `Form 8-K furnished…`), `Amendment No. 1 to Draft Registration Statement on Form S-1` (draft IPO; shows `CIK No.` not `File No.`), and follow-ups with a `Response Dated …` line.
- The first heading line names the form each comment is about, so one letter can hold 10-K comments and 8-K comments.
- Comments end at "In closing, we remind you…" OR straight at "Please contact…". Two contact pairs ("comments on the financial statements and related matters" + "any other questions") means the letter mixes accounting and legal comments.
- More splitter traps: a wrapped `19.` alone on a line (from "Staff Legal Bulletin No. 19."), `5.1 to remove` (Exhibit 5.1), `13 that` (page 13), a heading split by a page header, a heading wrapped over two lines, two-digit numbers with less padding (`10.    We`). Real comment numbers sit at column 0 and run in sequence 1, 2, 3, so checking "is this previous + 1?" rejects most false hits.
- Curly quotes and apostrophes are lost in TEXT-EXTRACT and become runs of spaces (`Staff   s`, `   other charges/gains.   `).
- 20-F letters cite IFRS (`IFRS 7.35H`), not ASC. Keyword rules need both.
- Python: adjacent string literals join automatically (`"a " 'b'` → `a b`); mind the trailing space when splitting a long message across lines.
