# User testing script

A checklist for testers to work through before a release goes to everyone.
Pairs with **[README.md](../README.md)** (how the tool works) and
**[docs/troubleshooting.md](troubleshooting.md)** (known issues) — this file turns known edge
cases into things to actually click through and confirm.

## Before you start

- **Use synthetic test data only** — made-up names/vendors/funders, not real
  staff, vendor, or funder records. This round is about the tool's behavior,
  not a review of real Confidential data, and the fewer real identities
  involved the easier it is to share results/screenshots with the team.
- The same rule applies to anything committed to this repository, including
  test fixtures, docstrings, and examples in these docs. It is enforced by
  `tests/test_no_real_pii_in_repo.py`, which fails if a known real name,
  organization, or `Internal ID` reappears in a tracked file. It stores those
  values as hashes rather than plaintext, so a failure tells you the file and
  line but not the matched value — look at the line it reports. Use IDs from
  the `10001`+ synthetic block so they can never collide with real ones.
- Each tester installs their own local copy (do **not** point at the shared
  Box master list for this round — see [Test data](#test-data) below).
- Have a way to report issues open before you begin: [open a GitHub
  issue](https://github.com/ThuoBrian/finance-pii-redactor/issues/new) or
  reply to whoever sent you this link.

## Install

**Windows** — open PowerShell and paste:

```powershell
irm https://raw.githubusercontent.com/ThuoBrian/finance-pii-redactor/main/install.ps1 | iex
```

**macOS/Linux** — open a terminal and paste:

```bash
curl -fsSL https://raw.githubusercontent.com/ThuoBrian/finance-pii-redactor/main/install.sh | bash
```

Pick a folder when asked, then wait — first run downloads about 2 GB (the
language models and OCR), can take 10–30 minutes, and needs internet once,
including access to `huggingface.co`. The app opens in your browser when it's
ready.

If something goes wrong here, check **[troubleshooting.md's "Environment and
setup"](troubleshooting.md#environment-and-setup)** section before reporting it.

## Test data

Build a small test `Names List - Organized.xlsx` (see
**[data/README.md's File format](../data/README.md#file-format)**) with a
handful of made-up entries across all three sheets (`Staff`, `Vendors`,
`Funders`) — 5-10 rows each is enough. Put it in the local `data/` folder the
installer created (do not set `FPR_MASTER_LIST_DIR`, so this stays your own
sandbox, separate from the shared team list).

Then create a few small test files (Excel, PDF, Word) containing some of
those made-up names/vendors/funders in normal sentences — e.g. "Paid to
[test name] on behalf of [test funder]" — plus at least one email address
and one website URL.

## Test scenarios

Check each box against your own test files. For anything that doesn't
match, note: file type, exact text you typed/uploaded, what you expected,
what happened instead — then file it.

### Excel

- [ ] Upload a workbook; text columns are pre-selected, numeric/date columns
  aren't.
- [ ] A test name/vendor/funder in your master list redacts to its curated
  ID (e.g. `STF-10010`), consistently on every occurrence.
- [ ] A name **not** in your master list still redacts, to a flagged
  `*-AUTO-*` ID (check the crosswalk's **Flagged** column).
- [ ] Lowering the confidence threshold flags more text; raising it flags
  less.
- [ ] Unchecking an entity type (e.g. `ORGANIZATION`) stops it from being
  redacted.
- [ ] The Review step fills the window's width (the other steps stay in a
  centered column), with the findings on the left and the panel on the right.
- [ ] The **Preview** panel shows one table you can scroll: **Redacted**, or
  **Original** with the switch above it. Changed cells are yellow and start
  with `»`. A tab over 500 rows shows 500 at a time, says how many changed
  cells are in rows not shown, and **Rows to preview** moves to the next block.
- [ ] A made-up name used as a column header is replaced in the download, and
  a text ID such as `0041` stays `0041`.
- [ ] A workbook with nothing to find still offers the download.
- [ ] The downloaded workbook has **no** Crosswalk sheet. The name mapping is a
  separate CSV in the **Keep private** card.
- [ ] The app opens one step at a time: Upload, Options, Review, Download.
  **Back** keeps your choices (open Customize, change something, go to
  Review, come back). Options has **Back to upload** too: the file is still
  there, **Continue to options** goes on with your choices intact, and
  dropping in a different file starts that one fresh. **Start over** (in
  the **⋯** menu) asks first, then empties the file and the results;
  **Cancel** leaves everything as it was.
- [ ] Build a made-up formatted workbook (bold coloured header, a title row
  with merged cells, a currency column, a date column, a frozen header row,
  wide first column). The download looks the same in Excel, apart from yellow
  cells where a name was replaced.
- [ ] Add a comment, a formula and a dropdown list to that workbook. None of
  them is in the download, the formula cell shows its value, and the Download
  step says how many were left behind.
- [ ] A workbook with several tabs: every tab is offered under **Tabs to scan**
  (hidden ones too), the download keeps each tab in order, and the same name
  gets the same ID on every tab.
- [ ] A tab named after a made-up person or vendor is renamed in the download.
  A tab you untick is **not** in the download.
- [ ] Editing the master list workbook, saving, and clicking **Refresh** in
  the master-list popover (click the name count at the top) picks up the
  change without restarting the app. The popover shows the counts per
  category, a "things to tidy" section when there is anything to tidy, the
  workbook's path, and **Refresh**. The dot beside the count is green, amber
  when there are warnings, red with no names.

### File names and properties (all formats)

- [ ] Upload a file whose name is a made-up person's name. The download is
  called `redacted-<date>-<time>`, nothing from the original name, and the
  mapping CSV (PDF, Word) has the same stem.
- [ ] Set an author and title on your test PDF and Word file first. In the
  download, right-click > Properties (or File > Info in Word) shows both
  blank.

### PDF

- [ ] An email address and a website URL redact automatically, with nothing
  typed in.
- [ ] A name/organization **that is on your test master list** redacts with
  nothing typed into the Review step's "Add something the tool missed"
  box.
- [ ] A made-up name the scan missed, typed into that box on the Review step,
  is redacted after **Add and rebuild**, with no second scan, and shows up in
  the review list.
- [ ] A name that is **not** on the master list still redacts, with a flagged
  row in the mapping (see
  [troubleshooting.md](troubleshooting.md#pdf-detects-names-the-same-way-excel-and-word-do)).
- [ ] A P.O. box or street address becomes `[ADDRESS]`, with no mapping row.
- [ ] The Download step offers one mapping download (no names) by default,
  in the **Safe to share** card as **Download label mapping**. Tick
  **Also prepare a mapping with names** in the **Keep private** card: a
  second download appears with a Confidential warning, and its CSV has an
  `Original name` column. The first file still has no names. Redact the PDF
  again (or upload another) and the option is off again.
- [ ] A link in the PDF (for example a `mailto:` behind someone's name) no
  longer opens anything in the downloaded file.
- [ ] The master-list count at the top shows the same number as for Excel
  and Word. If it shows 0 names, curated names
  will silently not be redacted — that is the check that catches it.
- [ ] Typing a name into that box redacts every occurrence, case-insensitive.
- [ ] Redacted text is replaced by a numbered label (`[001]`, `[002]`, and so on),
  **not** an ID code, and the same name gets the same label everywhere in
  that one PDF.
- [ ] Redact a **second** PDF: its labels start over at `[001]`. Expected -
  labels are per-document by design.
- [ ] A name that **is** in your test master list shows a real `Internal ID`
  in the mapping's **Internal ID** column.
- [ ] A name that is **not** in the master list still redacts, and its
  mapping row shows an `AUTO-` placeholder plus a reason under **Flagged**.
  A warning about it appears *above* the mapping panel, not buried inside it.
- [ ] **Download the label mapping (CSV) and confirm it contains no names.**
  This is the most important check on this page: the file is only safe to
  keep with the redacted PDF because it cannot identify anyone alone.
- [ ] The mapping's **Master list** column names the workbook it was made
  from, with a timestamp and row count.
- [ ] Redact a PDF that already contains bracketed numbers of its own (e.g.
  a footnote marker `[4]`) — a note in the **Label mapping** section says
  the PDF had bracketed numbers of its own, and that the mapping names every
  label the tool added.
- [ ] A PDF where nothing was found says "there is no mapping file" under the
  cards instead of showing nothing.
- [ ] Excel with tabs left unselected: the Download warning names the first
  two and "+ N more", not every tab. A formatting note, if any, is folded
  under **What is not carried over** in the Safe to share card.
- [ ] Switching **Replace with labels** vs **Black out** (under Customize) changes the output as
  described in each option's help text. Blackout produces no mapping, since
  there is nothing to decode.
- [ ] With "Also black out images/logos" checked (default), an embedded
  image on the page is covered by a black box. Then open the download in a
  PDF tool and extract its images: the original picture (a signature, a logo)
  must **not** come back.
- [ ] A scanned PDF with a made-up name and a signature: the name becomes a
  label, the printed text stays readable, the signature is a solid black box
  (no shape showing), and the Review step says the page was read with OCR.
- [ ] While a PDF scans, a progress bar counts the pages checked (Word
  counts paragraphs), so a long OCR run visibly moves.
- [ ] Same file with **Read the text on scanned pages** off: the Review step warns
  which pages are scans and says their scanned image is blacked out (images
  on) or unredacted (images off). Names inside a scan are not read yet.

### Word

- [ ] A test name in the document body, a table cell, and a header/footer
  are all redacted.
- [ ] A name in a text box or a content control (a fill-in box in a form)
  is redacted too. The control comes back as plain text.
- [ ] A name in SmartArt or a chart is **not** redacted — expected (see
  [troubleshooting.md](troubleshooting.md#a-name-inside-word-smartart-a-chart-or-an-embedded-object-is-not-detected)).
- [ ] Downloaded document keeps original formatting (bold, tables, etc.)
  around the redacted text.
- [ ] A made-up word typed into "Add something the tool missed" on the
  Review step is redacted after **Add and rebuild**. The box starts folded.

### Finding your way around Review (all formats)

- [ ] Click a term in the list. Its tick box does not change. The panel on
  the right switches to **Preview** (Excel, PDF) or **Where found** (Word),
  and a bar shows "place 1 of N". In Excel the cell is outlined, on the
  right tab and block of rows, even past row 500; a name in a column header
  outlines the header. In a PDF the preview shows the right page.
- [ ] **‹ ›** step through every place the term occurs; **×** clears the
  selection. Changing tab or page by hand afterwards stays where you put it.
- [ ] Keyboard only: Tab into the list, **↑ ↓** move between terms (the
  preview follows), **Space** ticks or unticks.
- [ ] On a list of more than 12 terms with model guesses that have a hint,
  **Worth a closer look** shows just those.
- [ ] After **Apply changes**, a short "Rebuilt the file" message appears at
  the bottom and clears itself after a few seconds.
- [ ] The Mapping and Where found tables sort when you click a column
  header, and a long table has a search box.

### Settings, scans and finishing (all formats)

- [ ] The step tracker reads **File → Review → Download**. After a file is
  dropped, the same stage shows **Ready to redact** with **Redact with
  recommended settings**; changing anything under **Customize** turns it
  into **Redact with your settings**.
- [ ] Change the confidence threshold (or the PDF style), finish, and open a
  second file of the same kind: the setting is remembered. Close the app
  and open it again: back to the recommended settings.
- [ ] Start a long scan (a big workbook or a PDF with many scanned pages).
  The progress line adds "about N minutes left" after a while. **Cancel**
  stops it within a page or two and returns to the settings screen with
  "Scan cancelled. Nothing was changed."
- [ ] Download only the redacted file, then try to close the browser tab: the
  browser asks whether to leave. **Redact another file**, **Start over** and
  **Close the app** each name what has not been downloaded yet. Apply a
  change on Review after downloading: the file counts as not downloaded
  again, because the old copy is out of date.
- [ ] With an empty master list (or after "Skip for now"), the Upload screen
  shows "No names loaded from the master list" with **Set up master list**,
  which opens the setup.
- [ ] Each step change moves the screen reader to the new step's heading.
  With "reduce motion" on in your system settings, nothing spins or slides.

### Rejecting a false positive

- [ ] Add a row to your test master list whose `Name` is an ordinary word
  (`Salaries` works), then redact a document that uses that word normally.
  It should be redacted — that is the bug this control exists for.
- [ ] On the Review step, the word appears as **one** row, not one per
  occurrence, with "On your master list" under it. Tick **Show details**:
  the row shows its source (Master list) and how many times it occurs
  (`3×`), and your ticks are unchanged.
- [ ] Untick it, then click **Apply changes**. The file rebuilds, and the
  downloaded file now contains the word while **every other detection is
  still redacted**. That second half is the important check.
- [ ] Before clicking Apply, nothing rebuilds no matter how many rows you
  tick/untick - reviewing several terms and applying once is the point of
  the button.
- [ ] A warning appears above the download button naming what was left
  un-redacted.
- [ ] Re-tick it and click **Apply changes** again. The file goes back to
  fully redacted.
- [ ] Untick a term and apply, then go **Back to options** and click **Redact
  my file** again. The term is still unticked, with a note saying so, and the
  rest of the review is unchanged.
- [ ] With a mix of terms (a few ordinary words, an ALL-CAPS heading, a
  curated name), the likeliest false positives are at the top and the curated
  name is last. The status line above the table matches what you see.
- [ ] The Review step has a summary line under its heading saying how many
  terms were found and of which kinds, e.g. "57 terms: 2 model guesses, 55
  master-list names". The panel on the right has **Preview** (Excel and
  PDF), **Mapping** and **Where found**; the step tracker reads Upload,
  Options, Review, Download. Kinds and sources read plainly ("Email
  address", "Model guess"), not as codes. A file with nothing found says
  so instead of showing an empty list.
- [ ] The bar at the bottom of Review counts the hidden terms and any left
  visible. Unticking a term without applying shows "1 change not applied"
  and greys out **Continue to download** until you apply or undo it.
- [ ] With a dozen terms or fewer, there is no filter, search or "Untick all"
  row above the table, just the list. With more, they appear.
- [ ] A scanned PDF warns about its scanned pages on Review. The **Before you
  share this PDF** box (scanned pages, items the mapping can't decode) is on
  the Download step, as one box, not several.
- [ ] There is one **Apply changes** button, under the table. The line at the
  top says what is left: guesses to check, terms left visible, changes not
  applied yet.
- [ ] **Find a term** narrows the table as you type; untick a match, clear the
  box, and it is still unticked.
- [ ] After **Apply changes**, a green "Rebuilt the file" note appears once.
- [ ] Untick a row and, without applying, try **Continue to download**: it is
  disabled with a note until you apply or undo the change.
- [ ] A file where every term is a master-list name or a strict pattern shows
  "Nothing here is a guess" with the table folded under **Review anyway**.
- [ ] **Show** narrows the table to one source. Untick a row, switch the
  filter so it is hidden, switch back: it is still unticked, and the pending
  count never changed.
- [ ] **Untick all shown** and **Tick all shown** state their counts, act only
  on the rows shown, and **Apply changes** still has to be clicked.
- [ ] Try the same in all three formats. All three rebuild from the already-
  cached scan (no re-run of spaCy), so none should pause noticeably longer
  than another - the old "Word re-runs the language model" pause no longer
  applies now that Word has its own scan/redact split.

### Edge cases worth specifically trying

- [ ] An ALL-CAPS name (e.g. `JANE MUTHONI`) is still detected.
- [ ] An org name with a suffix variant not in the master list (list has
  `Acme Ltd`, document says `Acme Limited`) still resolves to the same ID.
- [ ] An accented name (`José García`) typed into a PDF/Word custom-words
  box (using the unaccented approximation, `Jose Garcia`) still matches the
  accented text in the document.
- [ ] Deliberately create a data-quality issue in your test master list (two
  rows with the same name in different categories, or two names sharing one
  `Internal ID`) — the master-list card shows a **things to tidy** badge the
  next time you load a file.
- [ ] Put the **same name in two categories with different `Internal ID`s**,
  then type it into a PDF's words box. It should still redact, but its
  mapping row should say `ambiguous` and carry no `Internal ID` — the tool
  refuses to guess between the two rather than recording a wrong ID.
- [ ] Redact the **same data** as both an Excel file and a PDF. The outputs
  deliberately look different (`STF-10010` vs `[001]`); they can only be
  cross-referenced through the `Internal ID`, not by eye.

## GLiNER update round

The update that added a second name model (GLiNER) catches more names but
scans more slowly and flags more things that aren't names. This round checks
whether that trade-off works on realistic files. Same rule as above:
**synthetic data only**, so every result can be shared as-is.

**Setup**

- [ ] Update by pasting the install command again (your test master list is
  kept). The first start downloads about 2 GB; leave the black window open
  until the app opens in your browser.
- [ ] If it says "The name model could not be downloaded", note which network
  you were on, try another connection, and report it (see
  [troubleshooting](troubleshooting.md#the-name-model-could-not-be-downloaded)).
- [ ] Close the app, turn Wi-Fi off, and start it again. It should open and
  scan as normal: after setup it never goes online.

**Test files.** Make them the size of your real work, not toy examples: for
example a 10-page PDF, a 200-row Excel sheet and a few pages of Word, plus a
scanned PDF if you can make one (print and scan a page, or save a page as an
image and back to PDF). Use made-up names from your test master list, and
also some made-up names that are **not** in it.

- [ ] A name on its own in a table cell is caught (Excel, and a table in a
  PDF).
- [ ] A name in an Excel column header is caught.
- [ ] Initials (`J. M.`), `Surname, Given` order (`Doe, Jane`) and a
  surname on its own are caught.
- [ ] Nothing that the previous version caught is now missed.

**Record per file** (a short table is fine):

- File type and size (pages or rows).
- Roughly how long the scan took.
- How many items you unticked in Review as not names, with a few examples.
- Any name that wasn't caught, and where it was (page, sheet, column).

Keep using Review as usual. Don't raise the confidence slider to make the
extra flags go away: it hides real names too.

## Reporting results

For each unchecked box or unexpected result, [open a GitHub
issue](https://github.com/ThuoBrian/finance-pii-redactor/issues/new) with:

- What you did (exact file type, text, and settings).
- What you expected vs. what happened — a screenshot of the **Review** tab
  and/or the mapping helps a lot.
- Whether it's reproducible on a second try.

Check **[troubleshooting.md](troubleshooting.md)** first — several things that look like bugs
(no PDF name detection, SmartArt not scanned, scanned PDFs untouched) are
documented, deliberate limits, not something to file.
