[[_TOC_]]

# Work tool: SQL / SAS Flow (prototype), a guided tour of the core code

> **How to read this:** each part says *what it does*, *the key lines*, *what you can change* and *what breaks if you do*.
> **Origin:** the idea comes from the Excel VBA "table flow" macro (SAS code to a flow chart). This chapter is the same idea as a web page, so no Excel is needed.
> **Files:** `projects/sqlflow/sasparse.js` (reads the SAS code), `game.js` (the page), `sample.js` (a small SAS program), `body.html`, `game.css`, `meta.json`.
> **Privacy:** the file is read in the browser with `File.text()`. Nothing is uploaded.

---

## 1. The whole thing in four ideas

- **Idea 1, a SAS program is a list of statements ending in `;`.** First remove the noise (comments, quotes, DATALINES), then cut the rest into statements.
- **Idea 2, every step has inputs and outputs.** `DATA out; SET in;` reads `in`, makes `out`. PROC SQL `CREATE TABLE out AS SELECT ... FROM a JOIN b` reads `a`, `b`, makes `out`. `PROC SORT DATA=a OUT=b` reads `a`, makes `b`.
- **Idea 3, tables are boxes and steps are arrows.** One edge per input and output pair. A box's *column* is the longest path from a source table.
- **Idea 4, everything remembers its line number.** That is what lets you click a box and jump to the code, or search and list every line.

## 2. Part A: cleaning the code (`SASPARSE`, steps 1 and 2)

- **DATALINES / CARDS:** the data lines are blanked out (but the line count is kept), so words inside the data are not read as code.
- **Tokenizer:** one pass over the characters. It skips `/* ... */`, `* ... ;` and `%* ... ;` comments, turns a quoted string into one token, and treats letters, digits and `_ & . % $ # @` as part of a word (so `mylib.sales` and `table_&mmm.` stay whole).
- Every token has `ln` (line number). Newlines are counted even inside comments and strings.
- **Careful:** a `*` only starts a comment at the start of a statement, because otherwise it would also be multiplication.

## 3. Part B: statements and steps (steps 3 and 4)

- `DATA a b(opts);` starts a DATA step: the names are outputs (`_NULL_` is ignored; dataset options in `( )` are skipped).
- Inside it, `SET / MERGE / UPDATE / MODIFY x y;` adds inputs. Words followed by `=` (like `end=eof`) and anything after `BY` are skipped. `if ... then set a; else set b;` is handled.
- `PROC SQL;` makes every statement stand alone:
  - output: `CREATE TABLE x` / `CREATE VIEW x` / `INSERT INTO x`
  - inputs: names after `FROM` (comma lists too) and after `JOIN`; sub-queries and pass-through brackets are found because the scan looks at every token
  - guards: `EXTRACT(year FROM x)`, `SUBSTRING(x FROM 2)`, `DELETE FROM` are not tables
- Other PROCs: any `DATA=` is an input and any `OUT=` or `BASE=` (PROC APPEND) is an output, in the PROC line or inside it (`OUTPUT OUT=x`).
- A step ends at `RUN;`, `QUIT;`, or when the next `DATA` / `PROC` starts.
- `work.x` and `x` are the same table; names are compared in upper case.
- **A table that reads itself** (`create table test1 as select ... from test1 ...`, `data a; set a; run;`, `proc sort data=a out=a`) is drawn as **two boxes**: the old `test1` (what was read) and `test1 (v2)` (what was made). `latest` remembers the newest version of each name, so every later statement reads from the newest one, and a second rewrite becomes `(v3)`. This is done in `flush` for DATA and PROC steps, in `sqlStmt` for PROC SQL, and in the SQL reader for CREATE, INSERT and SELECT INTO. MERGE and UPDATE on the same table stay one box.

## 3b. Part B2: plain SQL files (`DETECT`, `SQLPARSE`)

- **Detecting:** `DETECT(text)` counts strong SAS signs (`PROC x`, `DATA x;`, `RUN;`, `QUIT;`, `%macro`, `%let`, `libname`) and SQL signs (`SELECT ... FROM`, `CREATE TABLE/VIEW`, `INSERT INTO`, `MERGE INTO`, `--` comments). Any SAS sign means SAS (a PROC SQL file is SAS), otherwise SQL signs mean SQL. The menu can force *Read as SAS* or *Read as SQL*.
- **Tokenizer differences:** `--` and `/* */` comments, `'...'` strings, and `"quoted"`, `` `quoted` `` and `[quoted]` names that can be joined with dots (`"mart"."segments"` becomes `mart.segments`).
- **Statements:** split on `;` outside brackets. Each statement is looked at on its own:
  - output: `CREATE [OR REPLACE] TABLE/VIEW x`, `INSERT [INTO|OVERWRITE] x`, `MERGE INTO x`, `UPDATE x`, `SELECT ... INTO x`
  - inputs: names after `FROM` (comma lists too), `JOIN`, and `MERGE ... USING`
  - not tables: `EXTRACT(year FROM x)`, `SUBSTRING(x FROM 2)`, `TRIM(... FROM x)` (a stack of open brackets remembers which function a bracket belongs to), `DELETE FROM`, `IS DISTINCT FROM`, and `name(...)` function calls such as `generate_series(...)`
  - `DROP`, `ALTER`, `GRANT` and similar are ignored
- **WITH (CTE) names** become their own purple boxes. Each CTE gets an arrow from the tables in its body, and the main statement reads from the CTE box instead of from those tables. A CTE name is private to its statement (`CTE:NAME@statementNo`), so two statements can both use the name `spend`.
- A loose `SELECT` with no CREATE or INSERT becomes a final **query @ line N** box.
- Both readers end in the same function, `FINISH`, which gives every table a column (level) and a role (source, made and used, final).

## 4. Part C: the layout (`layout`)

- **Column** = `level` (longest path from a table that nothing makes). Loops are cut by limiting the number of passes.
- **Row order** inside a column: repeated sweeps that sort boxes by the average position of their neighbours (the barycentre method), which keeps arrows short and crossings low.
- Box width grows with the name (about 7.3 px per letter, between 110 and 300).
- **No arrows behind boxes:** an arrow that jumps over several columns gets a small hidden *slot* (a "dummy node") in every column it crosses. The slots are ordered together with the real boxes, so the arrow travels through a free gap between two boxes. The arrow is then a polyline of straight segments (`route`). Source tables are also moved next to the first table that uses them, which shortens arrows.
- Arrows end with a small triangle drawn by hand, so it can change colour when selected.
- **Moving a box:** drag it (pointer events, with a 4 px dead zone so a click still selects). The arrows of a moved box become straight lines between the two box edges (`clip` finds where the line leaves a box), and **Reset layout** puts everything back.
- **Change it:** `GAP_X`, `GAP_Y`, `BOX_H`, `DUMMY_H`. **Check:** a test samples points along every arrow and confirms none falls inside another box (0 overlaps on the sample and on a 78-table random program).

## 5. Part D: the page

- **Select a box:** `reach(id, up)` walks edges to find everything upstream and downstream. Those boxes and arrows light up, everything else fades (`.focus`). The info panel lists where the table is created and read as clickable line chips.
- **Jump:** `jump(line)` scrolls only the code panel (not the whole page) and flashes the row.
- **Click a code line that creates a table:** `lineNode` maps line numbers to table ids, so it selects that box and scrolls the chart to it.
- **Search:** builds a regular expression from your text (with *Aa* match case and *Word* whole word options), marks matching code lines, lists them with the match highlighted, and highlights matching table boxes with a dashed outline. Enter / the ▲▼ buttons step through matches.
- **Zoom and move:** `+`, `−`, `Fit`, Ctrl+wheel to zoom, and drag the empty background with a mouse.
- Load by button, by dragging a file onto the page, or by pasting code.

## 6. Limits of this prototype

- Macro variables are shown as written, not resolved (`table_&mmm.`).
- SQL: stored procedures (`BEGIN ... END`), dynamic SQL in strings, `FROM` lists that continue after a sub-query, and dialect extras are not handled yet. Tested on one sample script only.
- `%include`d files are not followed.
- Two programs that use the same `work.x` name would merge into one box (there is one program at a time here).
- Not yet: several files at once, a PNG or SVG export, a "show only this table's lineage" mode, collapsing big flows.
- Tested on a sample program only, not on a real large program.

## 7. Exercises

1. Colour boxes by library (`mylib.` green, `work` grey).
2. Save moved box positions in the browser, per file.
3. Add an "Export SVG" button (copy the `<svg>` text into a file download).
3. Show the kind of step on each arrow (DATA / SQL / PROC).
4. Add a mode that shows only the selected table's lineage.
5. Resolve simple `%let name = value;` macro variables before reading.

## 8. Glossary

- **Token:** a small piece of code such as a word, a string or a `;`.
- **Statement:** tokens up to the next `;`.
- **Source / final table:** one that nothing makes / one that nothing reads.
- **Lineage:** everything a table came from, and everything made from it.
- **Barycentre ordering:** sort by the average position of linked boxes.

## Update (Oct 2026): editing, sizing, export
- **Full-width panel**: `--main-w:none` plus smaller page padding, so the panel background spans the screen.
- **Resizable panels**: a splitter between code and chart (width) and a bar under them (height). Both are saved in the browser.
- **Box text**: width comes from real measured text (`canvas.measureText`), long names wrap at `.` or `_`. Double-click a box (or Edit box) for a multi-line editor: Enter = new line, Ctrl+Enter or click away = done, Esc = cancel. After an edit the layout is recalculated.
- **Resize a box**: drag the little corner mark. Reset layout clears all edits.
- **Export PNG**: the SVG is cloned with colours written inline, drawn onto a canvas with the watermark, and saved. Size is capped at about 16 megapixels.
- **Watermark**: "Kevin Hau (Oct 2026) SQL SAS Flow" bottom right, background colour +10 in each of R, G and B.
- Edits (text, sizes, moved boxes) are remembered per file name and length.
- **Resize while editing**: the editor box has a drag corner; the new size is saved as the box size when you finish.
- **Heights per panel**: the code panel and the chart panel each have their own height bar. The splitter between them sets the widths.
- Resize handles sit on the box edges and corner and are invisible until you hover or select a box (CSS needed extra specificity so they did not copy the box outline).
- **Clearer export**: text is now semi-bold 13px mono, PNG scale up to 4x (caps 12000px per side, 60 megapixels), and a new **Export SVG** button saves a vector file that stays sharp at any zoom.
