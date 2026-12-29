# Troubleshooting

This file records known errors, edge cases, and their solutions when developing or running the Finance PII Redactor.

## Contents

- [Environment and setup](#environment-and-setup)
  - [`uv` is not found when running `run.sh` or `run.bat`](#uv-is-not-found-when-running-runsh-or-runbat)
  - [`en_core_web_lg` spaCy model fails to download](#en_core_web_lg-spacy-model-fails-to-download)
  - [The name model could not be downloaded](#the-name-model-could-not-be-downloaded)
  - [Scans got slower, Review shows more false positives, or disk space dropped](#scans-got-slower-review-shows-more-false-positives-or-disk-space-dropped)
  - [`run.bat` crashes with `'────' is not recognized` or `do was unexpected at this time`](#runbat-crashes-with--is-not-recognized-or-do-was-unexpected-at-this-time)
  - [The app fails to start because port 8501 is in use](#the-app-fails-to-start-because-port-8501-is-in-use)
  - [After updating, the app stops with `No module named ...`](#after-updating-the-app-stops-with-no-module-named-)
  - [The same name gets a different code for different teammates](#the-same-name-gets-a-different-code-for-different-teammates)
  - [The master-list summary shows 0 names after pointing at the shared Box folder](#the-master-list-summary-shows-0-names-after-pointing-at-the-shared-box-folder)
  - [The app fails to read the master list while it is open in Excel](#the-app-fails-to-read-the-master-list-while-it-is-open-in-excel)
- [Code and dependencies](#code-and-dependencies)
  - [Presidio `AnalysisExplanation` keyword arguments changed across versions](#presidio-analysisexplanation-keyword-arguments-changed-across-versions)
  - [`app.py` cannot import from `finance_redactor`](#apppy-cannot-import-from-finance_redactor)
  - [A name gets a flagged `*-AUTO-*` code instead of my curated ID](#a-name-gets-a-flagged--auto--code-instead-of-my-curated-id)
  - [Someone could work out which name an `AUTO-` code stands for](#someone-could-work-out-which-name-an-auto--code-stands-for)
  - [An ordinary word is being redacted](#an-ordinary-word-is-being-redacted)
  - [A typed word gets a flagged code instead of a curated Internal ID](#a-typed-word-gets-a-flagged-code-instead-of-a-curated-internal-id)
  - [A redacted PDF shows `[001]` instead of an ID code](#a-redacted-pdf-shows-001-instead-of-an-id-code)
  - [PDF detects names the same way Excel and Word do](#pdf-detects-names-the-same-way-excel-and-word-do)
  - [Long multi-word names are not matched](#long-multi-word-names-are-not-matched)
  - [A name followed by a bare hyphen resolves to a flagged auto-id](#a-name-followed-by-a-bare-hyphen-resolves-to-a-flagged-auto-id)
  - [The master-list card says there are things to tidy](#the-master-list-status-says-there-are-things-to-tidy)
  - [Editing the master list (or fixing its location) doesn't show up](#editing-the-master-list-or-fixing-its-location-doesnt-show-up)
  - [A legacy name in the old `person.txt` had an ID appended (`Name - 10001`)](#a-legacy-name-in-the-old-persontxt-had-an-id-appended-name---10001)
  - [Mixed-language text causes spaCy NER to miss names](#mixed-language-text-causes-spacy-ner-to-miss-names)
  - [Can't type an accented name (`José`, `Muñoz`, `André`) into the "words to redact" box](#cant-type-an-accented-name-josé-muñoz-andré-into-the-words-to-redact-box)
  - [ALL-CAPS names and acronym false positives](#all-caps-names-and-acronym-false-positives)
  - [PDF text is not replaced, or a typed word/phrase isn't found](#pdf-text-is-not-replaced-or-a-typed-wordphrase-isnt-found)
  - [A short word is redacted inside longer words in a PDF](#a-short-word-is-redacted-inside-longer-words-in-a-pdf)
  - [A scanned PDF page comes out as a picture with black boxes](#a-scanned-pdf-page-comes-out-as-a-picture-with-black-boxes)
  - [Redacting a whole table column in a PDF](#redacting-a-whole-table-column-in-a-pdf)
  - [A blacked-out image or signature could be pulled back out of a PDF](#a-blacked-out-image-or-signature-could-be-pulled-back-out-of-a-pdf)
  - [Comments, form fields, bookmarks and attachments are gone from a redacted PDF](#comments-form-fields-bookmarks-and-attachments-are-gone-from-a-redacted-pdf)
  - [Redacting a name in a PDF also blacks out/deletes part of the line above it](#redacting-a-name-in-a-pdf-also-blacks-outdeletes-part-of-the-line-above-it)
  - [A name inside Word SmartArt, a chart, or an embedded object is not detected](#a-name-inside-word-smartart-a-chart-or-an-embedded-object-is-not-detected)
  - [Word content controls are plain text in the redacted copy](#word-content-controls-are-plain-text-in-the-redacted-copy)
  - [Comments and tracked changes are gone from the redacted Word file](#comments-and-tracked-changes-are-gone-from-the-redacted-word-file)
  - [Why doesn't the tool touch dates/times?](#why-doesnt-the-tool-touch-datestimes)
  - [A town or country name is not redacted](#a-town-or-country-name-is-not-redacted)
  - [A link no longer works in the redacted file](#a-link-no-longer-works-in-the-redacted-file)
  - [What Excel formatting is kept, and what is not](#what-excel-formatting-is-kept-and-what-is-not)
- [Testing and linting](#testing-and-linting)
  - [CI fails with "The committed UI bundle is out of date"](#ci-fails-with-the-committed-ui-bundle-is-out-of-date)
  - [`codespell` flags HTML variable names like `thead` or `ws`](#codespell-flags-html-variable-names-like-thead-or-ws)

## Environment and setup

### `uv` is not found when running `run.sh` or `run.bat`

- **Symptom:** "Installing uv (one-time)..." fails, or `uv: command not found`.
- **Cause:** `uv` is downloaded to `~/.local/bin` on Unix or via PowerShell on Windows, but the session PATH may not include it.
- **Solution:**
  - Unix: `export PATH="$HOME/.local/bin:$PATH"` and re-run `./run.sh`.
  - Windows: close and reopen the terminal, or run `run.bat` again so it refreshes PATH.

### `en_core_web_lg` spaCy model fails to download

- **Symptom:** `uv sync` fails while installing `en_core_web_lg`, or hangs during first-run setup.
- **Cause:** No internet connection or firewall blocking `https://github.com/explosion/spacy-models`. The model is a normal pinned dependency (a wheel URL in `pyproject.toml`) installed by `uv sync` — there is no separate `spacy download` step to fall back to.
- **Solution:** Get a working connection to `https://github.com/explosion/spacy-models` (check firewall/proxy rules), then re-run `uv sync --python 3.12`. Running `python -m spacy download en_core_web_lg` instead does **not** fix a `uv sync` failure — it installs the model outside `uv`'s dependency resolution, out of sync with the pinned version in `pyproject.toml`.

### The name model could not be downloaded

- **Symptom:** The black window says "The name model could not be downloaded." on first start or after an update. Or, for a developer, the app fails on the first scan with `LocalEntryNotFoundError ... outgoing traffic has been disabled`.
- **Cause:** The second name model (GLiNER, about 1.1 GB) is downloaded from `https://huggingface.co` once, by `run.bat` / `run.sh` before the app starts (`finance_redactor/infrastructure/detection/fetch_models.py`). The app itself never goes online: `app.py` turns Hugging Face network access off, so a model that was never downloaded fails loudly instead of being fetched mid-scan. A firewall or proxy blocking huggingface.co, or skipping `just setup`, leaves it missing.
- **Solution:** Get a working connection to `https://huggingface.co`, then start the app again; the download resumes. Developers: run `just setup` (or `uv run python -m finance_redactor.infrastructure.detection.fetch_models`) before `just run`. Once downloaded, starting the app needs no internet.

### Scans got slower, Review shows more false positives, or disk space dropped

- **Symptom:** After the update that added GLiNER, a scan takes several times longer, Review lists more terms that are not names (about 5 per document instead of 2), and about 1.7 GB of disk space is gone.
- **Cause:** By design. GLiNER runs alongside spaCy and can only add findings. On the detection test set it cut names left readable from 138 to 12, at the cost of more false positives and slower scans (see `just eval`). The model lives in each user's Hugging Face cache (`%USERPROFILE%\.cache\huggingface` on Windows, `~/.cache/huggingface` elsewhere), and PyTorch in the app's `.venv`.
- **Solution:** Untick false positives in Review, as before; don't raise the threshold to hide them (a missed name is a leak). Deleting the app folder leaves the model behind: delete the `models--urchade--gliner_multi_pii-v1` and `models--microsoft--mdeberta-v3-base` folders in that cache to reclaim the space. Developers can turn GLiNER off with `gliner_model=None` in `Settings` (`finance_redactor/config.py`), and compare with `just eval --no-gliner`.

### `run.bat` crashes with `'────' is not recognized` or `do was unexpected at this time`

- **Symptom:** Double-clicking `run.bat` prints errors like `'────────────' is not recognized as an internal or external command` and/or `do was unexpected at this time`, instead of showing the banner.
- **Cause:** The combination of `chcp 65001` (switch console to UTF-8) **and** multi-byte characters in the script — box-drawing rules (`─`, 3 bytes each in UTF-8) or em-dashes (`—`). cmd.exe tracks its read position in a batch file by **byte offset**; the multi-byte characters desynchronize that pointer, so cmd jumps into the middle of a line and tries to execute fragments like `────` as commands.
- **Solution:** Keep `run.bat` (and `run.sh`) **strictly ASCII** and do **not** use `chcp 65001`. Use plain ASCII for decoration (`--`, `==`, `+`) and 24-bit truecolor ANSI escapes (`ESC[38;2;R;G;Bm`) for colour — those are ASCII digits and render on Windows 11+ consoles. Verify after editing:

  ```powershell
  $b=[IO.File]::ReadAllBytes('run.bat'); ($b | ? { $_ -gt 127 }).Count   # must be 0
  ```

  For `run.sh`, also confirm it keeps **LF** (not CRLF) line endings, or the `#!/usr/bin/env bash` shebang breaks on Unix.

### The app fails to start because port 8501 is in use

- **Symptom:** The black window says `Port 8501 is already in use` and closes, or nothing opens.
- **Cause:** The app is already running (perhaps in a window you minimised), or another program uses that port.
- **Solution:** Try http://127.0.0.1:8501/ in your browser first: it may already be open. Otherwise close the other window, or use **Close the app** in its ⋯ menu, and start again. Developers can pick another port with the `FPR_PORT` environment variable (for example `FPR_PORT=8502 just run`).

### After updating, the app stops with `No module named ...`

- **Symptom:** The black window shows `ModuleNotFoundError: No module named 'fastapi'` (or another package) right after an update.
- **Cause:** The new version needs packages the old setup did not have. The launchers set the program up again whenever `uv.lock` changes (they keep a copy at `.venv/.synced-uv.lock`), but a launcher from before that check only did so on the very first run.
- **Solution:** Update with the install command, which starts from a fresh folder. Or delete the `.venv` folder in the install folder and start the app again: it sets itself up once more (a few minutes).

### The same name gets a different code for different teammates

- **Symptom:** A name (e.g. `Jane Doe`) pseudonymizes to `STF-10010` on your machine but to a different code — or a flagged `STF-AUTO-*` code — on a colleague's machine, even though you're both running the same version of the tool.
- **Cause:** By default, each installation reads its master list from a `data/` folder next to that installation's own copy of the code (`Settings.names_dir` in `finance_redactor/config.py`), and the installers only ever preserve *that same machine's* existing file across updates — nothing seeds or syncs it from anywhere else. Two people each maintaining their own independent copy of `Names List - Organized.xlsx` will therefore disagree on a name unless the `Internal ID` they assigned it happens to match. This is expected: each machine's list is genuinely separate data, not a bug in the pseudonymization logic.
- **Solution:** Point every teammate's install at **one shared, access-controlled copy** of the workbook by setting the `FPR_MASTER_LIST_DIR` environment variable to that shared location on each machine, then restart the app. See **[Sharing one master list across a team](../data/README.md#sharing-one-master-list-across-a-team)** in `data/README.md` for the exact steps and the compliance note (the shared location must meet the same Confidential-data handling rules as a local copy). Unset (the default), behavior is unchanged — the local `data/` folder next to the code is used, as before.

### The master-list summary shows 0 names after pointing at the shared Box folder

- **Symptom:** After setting `FPR_MASTER_LIST_DIR` and restarting the app, the master-list count at the top shows no names, but there is no error message.
- **Cause:** `MasterListRepository._parse` returns an empty list when the workbook is missing — by design, a bad path or a missing file shows as "0 names," not as a crash (see `finance_redactor/infrastructure/names/master_list_repository.py`). A workbook that is there but can't be read (damaged, password-protected, or locked by Excel) also loads 0 names, and the card's **things to tidy** badge then says "The master list could not be opened" and why. Remove the password or save a fresh copy, close it in Excel, and Refresh. For a missing file, any of the following put the app in that state:
  1. **The environment variable isn't actually set in the process that launched the app.** On Windows, `setx` only takes effect for *new* processes started after it runs — the terminal window you ran `setx` in does not see the update. If you launch by double-clicking `run.bat` from File Explorer rather than a freshly opened terminal, Explorer itself may need to restart (or you need to log off/on) before it picks up a `setx`'d value, not just "open a new terminal."
  2. **The path is wrong for this machine.** Box Drive does not guarantee the same literal path across users/computers (different drive letter, username, or folder nesting) — the value must be *your own* local path to the shared folder, not one copied verbatim from a colleague.
  3. **The filename doesn't match exactly**, or a sync-conflict copy was created — see [Keep the filename exactly as-is](../data/README.md#keep-the-filename-exactly-as-is) in `data/README.md`.
  4. **The file is an online-only Box placeholder that hasn't synced**, so it isn't actually present at that path yet. Right-click the shared folder in Box Drive and choose **Make Available Offline**.
- **Solution:** The app itself now offers an easier fix for cause 1 (by far the most common): whenever 0 names are loaded, it automatically shows a **"Set up your shared master list"** dialog (`frontend/src/components/SetupDialog.tsx`, saved through `/api/master-list/setup`) prompting for the folder path directly in the browser — no terminal, no `setx`, no restart. It persists the choice to a small per-user settings file (`~/.finance_pii_redactor/settings.json`, via `finance_redactor.config.save_master_list_dir`) that takes precedence over `FPR_MASTER_LIST_DIR` and applies straight away. **Skip for now** is remembered in the same file, so the dialog stays closed on later launches; it opens again once a list has loaded with names and then goes back to 0. To get it back sooner, delete `master_list_setup_skipped` from that file. If you'd rather still use the environment-variable route (e.g. for a scripted/team-wide deployment), that keeps working unchanged as a fallback — check causes 2-4 above, close and reopen the terminal (or restart Explorer/log off-on if launched by double-click) before relaunching `run.bat`/`run.sh`, then confirm the master-list count at the top matches what teammates on the same shared list see.

### The app fails to read the master list while it is open in Excel

- **Symptom:** A `PermissionError`, `FileNotFoundError`, or a "failed to read Excel" message appears when the app starts or after refreshing the page.
- **Cause:** Microsoft Excel locks the workbook while it is open, so the app's `pd.read_excel` call cannot access it.
- **Solution:** Save and close the Excel workbook before launching or refreshing the app. You can edit the workbook, save it, close Excel, then click the master-list count at the top and press **Refresh** to pick up the changes.

## Code and dependencies

### Presidio `AnalysisExplanation` keyword arguments changed across versions

- **Symptom:** `TypeError: AnalysisExplanation.__init__() got an unexpected keyword argument ...`.
- **Cause:** Presidio changed the constructor signature between releases.
- **Solution:** Use `inspect.signature(AnalysisExplanation.__init__)` to verify the current signature, or pin `presidio-analyzer` to the version declared in `pyproject.toml`. The current custom recognizer uses `recognizer`, `original_score`, `pattern_name`, `pattern`, and `textual_explanation`.

### `app.py` cannot import from `finance_redactor`

- **Symptom:** `ModuleNotFoundError: No module named 'finance_redactor'`.
- **Cause:** `app.py` was started in a way that does not put its own folder on Python's path, for example `python -c` or `runpy` from another directory.
- **Solution:** Start it as a script: `just run`, `uv run python app.py` from the repository root, or `run.bat`/`run.sh`, which call the virtual environment's Python on `app.py` by its full path.

### A name gets a flagged `*-AUTO-*` code instead of my curated ID

- **Symptom:** A name shows up in the crosswalk as e.g. `PSN-AUTO-3F9A1C07` with **Flagged = yes**, not the `STF-12345` you expected.
- **Cause:** The name was detected but is **not in the master list with a curated `Internal ID`** — either it is missing, the `Internal ID` column is blank, or the spelling/spacing in the master list does not match the document text. Matching is case- and accent-insensitive and whitespace-normalized, and **alias-aware**: organization suffix equivalents (`Ltd`=`Limited`, `Inc`=`Incorporated`, `Corp`=`Corporation`, `Co`=`Company`; `LLC`/`PLC` period-tolerant) and `&`↔`and` swaps are matched automatically, so `Acme Ltd` in the list covers `Acme Limited` in a document. Spelling, word order, middle initials and surnames on their own are **not** matched.
- **Solution:** Add the name to `data/Names List - Organized.xlsx` with the correct sheet/category and a non-blank `Internal ID`, using the exact text as it appears in the data, then click the master-list count at the top and press **Refresh**. The parsed master list is cached, and the cache rebuilds the next time it is needed after the workbook changes; **Refresh** forces it immediately. Auto-codes are deterministic (the same unknown name always yields the same code, even across files), so existing outputs stay consistent until you re-run. The one exception is the change from 5 to 8 hash characters (see the CHANGELOG): codes made before it, like `PSN-AUTO-3F9A1`, don't match the 8-character codes made since. Check the crosswalk's **Possible match** column first — if the flagged name is a near-miss typo of a curated name (e.g. document `Micheal Sample` vs. master-list `Michael Sample`), it already names the likely intended match as a reviewer hint (`finance_redactor/domain/fuzzy.py`); this is advisory only and is never auto-applied, so you still need to fix the name (in your data or the master list) and re-run.

### Someone could work out which name an `AUTO-` code stands for

- **Applies to:** every `AUTO-` code, in all three formats: in the redacted Excel and Word files themselves, and in the PDF label mapping.
- **What happens:** an `AUTO-` code such as `PSN-AUTO-3F9A1C07` is the first 8 characters of a SHA-1 hash of the name (lowercased, with extra spaces removed). The hash has no secret in it, so anyone can run the same calculation. Someone who suspects a file mentions `Jane Doe` can hash `jane doe` and see whether the code matches. With a list of likely names (staff, vendors, a phone book), they can test every one in seconds. The code doesn't reveal a name nobody has guessed, but it does confirm a right guess.
- **Why it works this way:** the code has to come out the same every time, on every machine, so you can join two files on it. Making it impossible to confirm by guessing means mixing in a secret that every user shares. That would change every existing `AUTO-` code, so the tool doesn't do it yet.
- **What to do:** treat an `AUTO-` code as hiding a name from a casual reader, not from someone trying to identify people. Before you share a redacted file or a PDF label mapping outside the team, check the review table or mapping for flagged `AUTO-` rows. Add those names to the master list with an `Internal ID` and run again, so they get a curated code instead. A curated code (`STF-10010`) or a PDF label with an Internal ID leads nowhere without the master list.

### An ordinary word is being redacted

- **Symptom:** An everyday word is replaced in the output - `salaries`, `rent`, `transport`, `bank`. It happens on every occurrence, in every document.
- **First, find out why it matched.** On the Review step, read the line under that word in the findings list, which says why it was found (or tick **Show details** to see its source). It tells you which of three different problems you have:
  - **Master list** - the workbook has a row whose `Name` is that word. Someone added a payee or account called `Salaries`, and the tool matches master-list names exactly, so every occurrence of the word is now a hit in all three formats. This is the common cause in a finance master list.
  - **Model guess** - spaCy guessed. Possible in all three formats. Often an ALL-CAPS label (`SALARIES`) that the recasing pass turns into a name-shaped `Salaries` (see "ALL-CAPS names and acronym false positives" below).
  - **Typed word** - it came from the **Add something the tool missed** box on the Review step. Remove it there and click **Add and rebuild**; the box is not saved between sessions.
- **Fix it for this document:** untick the word in the **Hide in output?** column of the **Review** tab and click **Apply changes**. The file is rebuilt without it, and everything else stays redacted. This works in all three formats and is the only lever PDF has.
- **Fix it for good (the **Master list** case):** edit `data/Names List - Organized.xlsx` - delete the row, or make the name distinctive (`Salaries Account`, `Salaries Ltd`). A multi-word name no longer matches the bare word, because the matcher keys on the whole string. Save, close, then press **Refresh** in the master-list popover (click the name count at the top). Do this rather than unticking every time: an unticked word is per-document and you would repeat it forever.
- **Fix it for good (the **Model guess** case):** raise the **Confidence threshold** under **Customize** on the Options step, in Excel or Word. The Excel and Word sliders stop at **0.85** (`Settings.max_threshold`): the bank-account, M-Pesa and SWIFT patterns (`financial_recognizers.py`) score 0.85, so anything higher would stop masking them, and curated master-list matches score 0.90, so anything above that would stop matching **every** name in the workbook at once.
- **Note on unticking:** it is a deliberate decision to leave text un-redacted, so the word appears in the downloaded file exactly as in the original. The app warns above the download button and lists what it left alone. Re-tick it and click **Apply changes** to undo.

### A typed word gets a flagged code instead of a curated Internal ID

- **Applies to:** PDF. In **Word**, typed words are still never looked up in the master list, so they always get a flagged `CST-AUTO-<hash>` code - that part is expected there, not a bug.
- **Symptom:** In a PDF, a word typed into the Review step's **Add something the tool missed** box shows up in the label mapping with an `AUTO-` placeholder in the **Internal ID** column and a reason under **Flagged**, instead of a real `Internal ID`.
- **Cause:** PDF typed words *are* resolved against the master list, so a flagged row means the lookup genuinely found nothing usable. **Flagged** says which of two things happened:
  - `not in master list` - no row matches that name. Matching is exact on the name (accent- and case-insensitive, plus the usual organization-suffix aliases), so a typo or a reworded form will miss. Check **Possible match** on the Review step's **Mapping** tab: if it names a near-miss, that is the row you probably meant.
  - `ambiguous - matched several master-list rows` - two or more rows matched with **different** `Internal ID`s, so the tool refused to pick one. Writing a coin-flip ID into a mapping that carries no names would be undetectable later, so it declines instead. Fix the duplicate rows (the master-list data-quality panel in the options step already flags them) and re-run.
- **Either way the word is still fully redacted.** The only thing missing is the ability to decode that label back to a name later. If you need that, add the name to the master list with an `Internal ID` and run again.
- The `AUTO-` placeholder is a hash of the name, not the name itself. Because it is derived from the name it is stable: the same unresolved word gets the same placeholder in every document, so two mappings can still be joined on it. The placeholder isn't secret, though: anyone who guesses the name can check the guess against it. See [Someone could work out which name an `AUTO-` code stands for](#someone-could-work-out-which-name-an-auto--code-stands-for).

### A redacted PDF shows `[001]` instead of an ID code

- **Applies to:** PDF only. Word and Excel still write `STF-10010`-style pseudonyms directly into the document.
- **Symptom:** A redacted PDF contains `[001]`, `[002]` and so on rather than codes like `VND-17728`, and the numbers start over at `[001]` in the next PDF you redact.
- **Cause:** Expected. A pseudonym is literally `<prefix>-<Internal ID>`, so putting it in the document hands any holder of the master list everything needed to re-identify the file on its own. The label means nothing outside the one document it came from. Decoding takes two steps: the downloaded mapping says `[001] = 17728`, and the master list says what `17728` is. Those two things sit with different people on purpose.
- **Consequences worth knowing:**
  - **Keep the mapping.** Without it the labels cannot be decoded at all, by anyone.
  - **Numbers are per-document.** `[001]` in two different PDFs is almost certainly two different entities. To track one vendor across several PDFs, join their mapping files on the **Internal ID** column - not on the label.
  - **PDF and Excel outputs of the same data will not match by eye**, since Excel still uses `VND-17728`. Cross-reference through the Internal ID.
  - **The mapping file contains no names**, so it is *Internal* rather than *Confidential* and can travel with the redacted PDF. The master list is what stays access-controlled. Flagged rows are the exception: their `AUTO-` placeholder can confirm a guessed name (see [Someone could work out which name an `AUTO-` code stands for](#someone-could-work-out-which-name-an-auto--code-stands-for)).
  - **If you need names in the mapping**, tick **Also prepare a mapping with names** in the **Keep private** card on the Download step. It gives a second file, `<name>_crosswalk.csv`, with an `Original name` column. That file is *Confidential*, like Word's: do not keep it with the redacted PDF. The default download stays names-free, and the option is off again for every new scan.
- **Solution:** If a term needs a stable, curated ID going forward (not just a flagged one for this run), add it to `data/Names List - Organized.xlsx` as a normal master-list row instead of typing it into the custom-words box. This now helps all three formats: a curated name is detected automatically in PDF too, and only a curated name gets a decodable `Internal ID` in the PDF label mapping. The box is also not saved anywhere between sessions - you'll need to retype it (or the same text) next time, though it does survive uploading a second file in the *same* browser session without retyping.

### PDF detects names the same way Excel and Word do

- **What PDF catches automatically:** names and organizations (on the master list or not), email addresses, websites, phone numbers, bank and payment details, postal and street addresses, and every embedded image ("Also black out images / logos", on by default). It uses the same `PresidioEngine` as Excel and Word, so nothing needs typing in.
- **A name that isn't on the master list** is redacted with a label like any other, and its mapping row is flagged with an `AUTO-` placeholder instead of an `Internal ID`. The placeholder is a hash, so the mapping still holds no names, but someone who guesses the name can confirm it (see [Someone could work out which name an `AUTO-` code stands for](#someone-could-work-out-which-name-an-auto--code-stands-for)). To give it a curated ID, add the name to the master list and run again.
- **False positives:** the model guesses, and ALL-CAPS headings in PDFs (`TOTAL AMOUNT`) can come out as organizations. Untick them on the **Review** tab. PDF has no confidence-threshold widget; it runs at a fixed 0.4.
- **History:** PDF's spaCy pass was once removed, on the grounds that it guessed badly on scanned financial PDFs. A scanned page has no text layer for the model to read, though, so the only effect was that unlisted names were left in the output. For a while after that, PDF caught only emails and URLs, then curated names were added back. Full detection returned on 2026-09-30.
- **Known limits:** only *embedded raster images* count as a "logo" for the image checkbox - a logo drawn as vector art (lines/shapes, not a picture) is not caught. Image scanning is PDF-only today; Word has no equivalent checkbox or behavior yet.

### Long multi-word names are not matched

- **Symptom:** A phrase like `Kenya Commercial Bank` is not detected even though it is in the master list.
- **Cause:** The recognizer matches whole phrases only (a boundary check requires a non-word character, or start/end of text, on either side of a match). It matches organization-suffix equivalents (`Ltd`/`Limited`, `Inc`/`Incorporated`, `Corp`/`Corporation`, `Co`/`Company`) and `&`/`and` swaps automatically, but it does **not** match acronyms or reworded forms. If the cell contains `KCB Bank` but the master list `name` is `Kenya Commercial Bank`, it will not match.
- **Solution:** Add the exact phrases that appear in your data (one row each), or add shorter canonical forms.

### A name followed by a bare hyphen resolves to a flagged auto-id

- **Applies to:** all three formats. It was first found in the PDF flow.
- **Symptom (fixed):** A memo like `Field advance to Jane Doe - Springfield project supervision` redacted to `Field advance to PSN-AUTO-0BA3D5E2 project supervision` instead of the curated `STF-<id>` — and the trailing location (`Springfield`) disappeared from the output along with the name.
- **Cause:** spaCy's NER model sometimes tags a hyphen-joined trailing phrase as part of the same PERSON entity (`"Jane Doe - Springfield"` as one span), which overlaps and outspans the exact master-list match on the name alone (`"Jane Doe"`). The old dedupe rule was pure leftmost/longest with no regard for detection source, so the longer model guess won even though the shorter span was an exact curated match — and the longer string doesn't exist in the master list, so it fell through to a flagged auto-id.
- **Solution:** `dedupe_overlapping` (`finance_redactor/domain/rules.py`) now breaks overlaps by source first: a master-list-sourced detection always wins over an overlapping model-sourced one, regardless of which span is longer. Same-source overlaps still use leftmost/longest as before.
- **Workaround if you hit a similar case elsewhere:** rephrase without a bare hyphen (e.g. `Jane Doe (Springfield)`, `Jane Doe, Springfield`, or an em dash) to stop the model fusing the two into one entity — though this should no longer be necessary for names that are in the master list.

### The master-list status says there are things to tidy

- **Symptom:** The master-list popover (click the name count at the top) shows a **things to tidy** section, with entries like "Cross-category duplicate", "Conflicting IDs", "Reused Internal ID", or "Blank Internal ID".
- **Cause:** On load, `MasterListRepository.quality_report()` scans the workbook and surfaces six issue kinds: rows skipped because their `Category` cell doesn't match their sheet (warning — blank, missing column or different wording; those names are not loaded and will not be detected), a name under more than one category (warning), the same name in one category with two different `Internal ID`s (warning), one `Internal ID` shared by two different names in a category (warning), a name with a blank `Internal ID` (info — supported, gets a flagged auto-code), and a single-token name that's also an ordinary English word (info — e.g. a funder literally named "Across"; every plain-English occurrence of that word gets detected too). Exact duplicate rows (same name and same ID) are benign and are **not** flagged.
- **Solution:** Fix the offending rows in `data/Names List - Organized.xlsx` (merge duplicates, give each name a unique ID, fill in blank IDs), save and close the workbook, then press **Refresh** in the master-list popover. The warnings clear once the workbook is clean. These are advisories — the app still runs with a dirty list, but the IDs it emits may be ambiguous, so fixing them keeps pseudonyms trustworthy.

### Editing the master list (or fixing its location) doesn't show up

- **Symptom:** You edit and save `Names List - Organized.xlsx` (or fix a wrong `FPR_MASTER_LIST_DIR`/in-app path), but the master-list status at the top still shows the old row counts, IDs, or "No names loaded".
- **Cause:** The parsed master list is cached for the life of the app, keyed on the workbook's path and modification time (see "Caching" in [ARCHITECTURE.md](../ARCHITECTURE.md#caching)). The key is checked when something needs the master list (opening the status popover after a reload, or starting a scan), not on a timer. A Box Drive sync that is still copying the file down may not have changed the modification time yet, so the cache looks current.
- **Solution:** Click the master-list status at the top of the page and press **Refresh**. It clears the cache and reads the workbook again, whatever its modification time says.
- **Worth knowing:** the cache belongs to the running app, not to a browser tab, so two tabs open on the same app see the same master list.

### A legacy name in the old `person.txt` had an ID appended (`Name - 10001`)

- **Symptom:** After migrating, a name that previously "never matched" now does.
- **Cause:** The old plain-text lists sometimes embedded an ID in the name itself (`Jane Doe - 10001`). The recognizer searched for the *whole string* including ` - 10001`, so it almost never matched real document text — a latent bug.
- **Solution:** The app now reads `data/Names List - Organized.xlsx` directly and strips a trailing ` - <digits>` from names on every sheet (Staff, Vendors, Funders), using the `Internal ID` column as the curated ID. If you still have legacy `.txt` lists, copy their names into the workbook by hand (the one-off migration script was removed; it is in the git history).
- **Other text after ` - ` is kept.** Only a numeric suffix is the legacy format. A name like `Acme - Kenya` used to be cut to `Acme`, so the full form never matched. It is now kept whole, and `Acme` on its own is matched too, so a document that writes either form is caught. The master-list card lists every such name under "things to tidy" ("name(s) contain ' - '"), because the short part is redacted wherever it appears: if it is an ordinary word, rename the row. If several rows share the short part with different Internal IDs (`Acme - Kenya`, `Acme - Uganda`), a bare `Acme` is still redacted but gets a flagged auto-code instead of a guessed ID.

### Mixed-language text causes spaCy NER to miss names

- **Symptom:** English names are detected but non-English names are not.
- **Cause:** `en_core_web_lg` is an English-only model.
- **Solution:** Add the non-English names to the master list (this is the recommended way, and they get curated IDs). For broader language support, a language-specific spaCy model or a multilingual transformer would be required, but that increases setup size and runtime cost.

### Can't type an accented name (`José`, `Muñoz`, `André`) into the "words to redact" box

- **Symptom:** A Latin American (or other accented) name in a PDF or Word document won't redact, because typing the exact accented characters into the Review step's words box isn't practical on a US/ASCII keyboard. This matters most for a name that is *not* on the master list, where the custom-words box is the only way to catch it - a curated name is matched automatically, with or without its accents (see below), without typing anything.
- **Cause (fixed):** `find_custom_words` (`finance_redactor/domain/custom_words.py`) used to be a purely literal, case-insensitive match, so typing the unaccented approximation (`Jose Garcia`) never matched the accented text (`José García`) in the document.
- **Solution:** `find_custom_words` now folds accents (via `_fold_diacritics`, a length-preserving Unicode NFKD decomposition, the same technique `recasing.recase_uppercase` uses for ALL-CAPS) before matching, in both directions: typing `Jose Garcia` matches `José García` in the text, and typing `José García` matches an unaccented `Jose Garcia` (e.g. from an OCR pass that dropped accents). The detection reported in the crosswalk/review table still shows the real spelling as it appeared in the document, not the folded form.
- **Master-list matching folds accents too.** The master-list recognizer (`finance_redactor/infrastructure/detection/custom_recognizer.py`, used by every format's automatic name/organization matching) folds both the list and the document text with `match_fold`, one character in and one out, so `Jose Garcia` in a document matches a `José García` row and the other way round, and the redaction lands on exactly the characters in the document. The match resolves to that row's curated ID unless two rows of that type differ only by accents and have different IDs; then it gets a flagged auto-code instead of a guess. The fold keeps one character per character: `ß` stays `ß` (so `Strasse` in a document does not match a `Straße` row; add that spelling as its own row) and `İ` matches `i`.
- **Surname-only matching stays off.** A row `Jane Testperson` does not match `Testperson` on its own, nor initials (`J. Testperson`). This is deliberate: single surnames collide with ordinary words and other people, so they'd flood the review with wrong hits and could attach the wrong curated ID. spaCy still catches many standalone surnames as PERSON. If a surname alone must always be redacted, add it as its own row (or type it into the words box).

### ALL-CAPS names and acronym false positives

- **Symptom (fixed):** A fully-uppercase name like `MARY WANJIRU` used to be missed.
- **Cause:** `en_core_web_lg` is trained on mixed-case text and does not tag ALL-CAPS tokens as names. The custom recognizer is case-insensitive but only catches master-list names.
- **Solution:** `PresidioEngine.analyze` now runs a second detection pass on a length-preserving recased copy of the text (`finance_redactor/infrastructure/detection/recasing.py` title-cases all-caps tokens, e.g. `MARY` -> `Mary`), then unions and de-duplicates with the original pass. Spans map back to the original text because recasing preserves length.
- **Side effect:** standalone all-caps acronyms (e.g. `USD`, `KCB`) are recased in the *copy* and may occasionally be flagged as organizations. These are reviewable false positives, not errors — confirm in the detection details / crosswalk before downloading. The original-cased pass is unchanged, so this only ever *adds* detections.

### PDF text is not replaced, or a typed word/phrase isn't found

- **Symptom:** A word/phrase typed into PDF's words box (Review step) (or, for Word, a name/organization) is matched but not replaced, or isn't matched at all even though it's visibly present on the page.
- **Cause 1:** The PDF page is a scanned image and contains no selectable text layer.
- **Solution 1:** Scanned pages are read with OCR (see "A scanned PDF page comes out as a picture with black boxes" below). If **Read the text on scanned pages** is off, or OCR is not installed, the Review step says which pages are scans and what happened to them: the scanned image blacked out with **Also black out images** on (for a plain scan, the whole page), unredacted with it off.
- **Cause 2:** The same span was detected by both the spaCy model and the master list, or a name appears under two categories. In PDF a name under two categories surfaces as an `ambiguous` row in the label mapping rather than a wrong ID.
- **Solution 2:** The code deduplicates overlapping spans (master-list source wins over an overlapping model source regardless of length; leftmost/longest breaks ties within the same source — see the entry above on a name followed by a bare hyphen), but a name listed under two categories (e.g. Vendor *and* Funder) can still conflict. Keep each name in a single category.
- **Cause 3:** PyMuPDF extracts text with artifacts that break exact matching — typographic ligatures (`ﬁ` instead of `fi`), line-break hyphenation (`Acme Sup-\nplies`), and irregular whitespace. Whatever is doing the matching (PDF's `find_custom_words`, or Word/Excel's master-list recognizer and spaCy) sees a different string than the one being searched for.
- **Solution 3:** The PDF flow normalizes extracted text before matching: ligatures are expanded, soft line-break hyphens are removed, and whitespace is collapsed - this applies to a typed custom word/phrase exactly the same way it applies to a detected name. Match spans are mapped back to the original extracted text, and `page.search_for()` tries a small set of fallback variants (whitespace-collapsed, punctuation-stripped, `&`/`and` swapped, common suffix stripped) when the exact text is not found. If no variant is found either, nothing covers the term: it is still listed in the detection details and crosswalk, and the Review step shows a separate warning, "detected term could not be found on the page", naming it and its page. Check that page in the download and cover the term by hand before sharing. The gateway reports these back (`PyMuPdfDocument.redact_page` returns their indices), so they are never counted as hidden.

### A short word is redacted inside longer words in a PDF

- **Symptom (fixed):** Redacting `IPA` in a PDF also blacked out the letters inside `principal`, `participant` or `municipal`.
- **Cause:** Detection was already whole-word. The PDF step then located each detected string with `page.search_for()`, a plain substring search that returns every occurrence on the page, including ones inside longer words. Excel and Word redact by the detection's own position, so they were never affected.
- **Solution:** `_drop_embedded_hits` (`finance_redactor/infrastructure/documents/pdf_gateway.py`) lines each search hit up with the same-numbered occurrence in the page text and drops hits that sit against a word character. Punctuation does not count as a word character, so `(IPA)`, `IPA's` and `IPA-funded` are still redacted.
- **Deliberate limit:** if the number of hits differs from the number of occurrences in the page text (a match that wraps a line, an unusual layout), nothing is dropped. A stray extra redaction in such a layout is accepted over leaving a name visible. If it affects a specific document, tell the maintainer.

### A scanned PDF page comes out as a picture with black boxes

- **What happens:** a scanned page (a picture of text, no text layer) is read with OCR (`infrastructure/ocr/rapid_ocr.py`, RapidOCR on ONNX Runtime, models bundled, no network). Names found in the text are replaced with labels. With **Also black out images** on, every mark the OCR could not read with confidence (below 0.8: signatures, handwriting, stamps, smudged text) is covered by a solid black box over the whole group of marks, so a signature's shape does not show. The page is then rebuilt as a single new picture, so nothing hidden from the original survives.
- **Pages with typed text over a large scan count too.** A page that has a text layer but whose images cover at least 15% of it (`_MIXED_PAGE_IMAGE_SHARE` in `application/redact_pdf.py`) is treated as a scan: a typed heading over a scanned receipt, or a scanner's "searchable PDF" with an invisible text layer over the picture. Its text layer is redacted by search first, then the page is read with OCR and rebuilt like any other scan, so a name visible only in the picture is caught too. A logo or a signature image is usually well under 15% and leaves the page as text. The cost is time: a 200-page searchable scan is now read with OCR page by page.
- **The text on that page is no longer selectable.** It is a picture now; the labels are the only real text on it.
- **OCR text is cleaned up like typed PDF text.** Before detection, the lines OCR read are joined and line-break hyphens are removed, so a name hyphenated across two lines is detected whole and gets a box on each line. Other line breaks are kept: OCR lines are often table rows, and the language model misses more bare names once rows run together.
- **OCR can misread.** A misread name may not be detected. The Review step lists the pages read with OCR: check them in the download before sharing.
- **A word after a name can be redacted with it.** The language model sometimes runs a name into the next line ("Jane Doe" then "Signature:"). This is kept on purpose: stopping it would also split a name that wraps onto the next line, and half a name would show.
- **A form's ruled lines** are blacked out line by line rather than as one box, so the text inside the form stays readable.
- **Slower:** several seconds a page, read one after another. Measured on an 8-core Windows laptop: about 6.5 seconds for a sparse page and 11.5 for a dense one, plus 15-20 seconds to load the model the first time OCR runs in a session. Faster machines do better. Before the run, the Options step estimates the time once reading the scans would take a minute or more (`OCR_SECONDS_PER_PAGE`, 6 seconds, in `application/redact_pdf.py`), and warns about any PDF of 300 pages or more (`LARGE_PDF_PAGES`): a run cannot be stopped halfway, so split a file that long.
- **Turn it off** under **Customize** (**Read the text on scanned pages**) to get the old behaviour.

### Redacting a whole table column in a PDF

- **What happens:** when a PDF holds a table, the Review step lists its columns under **Table columns to redact in full**, inside the folded **Add something the tool missed** box. Every entry in a chosen column is treated like a found name: it gets a label and a row in the mapping. A cell that exactly matches a master-list name gets that name's Internal ID. The header row stays. Columns whose header looks like a name, account or contact (Payee, Name, Account No, Phone, Email, ID) start chosen. Changing the choice rebuilds the file without scanning again.
- **Where tables come from:** on pages with a text layer, PyMuPDF's table finder (`PyMuPdfDocument.page_tables`). On scanned pages, the lines OCR read are grouped into rows and columns by where they sit (`domain/tables.py`, `columns_from_lines`).
- **The same value is redacted everywhere on the page,** not only inside the table, and it gets the same label. This is deliberate over-redaction.
- **A cell beats a name inside it.** If a chosen cell reads `Alex Sample, 12 Example Road`, the whole cell is redacted, not just the name. The cost is that the cell gets a flagged `AUTO-` ID, not the curated one. A cell that is exactly a curated name still gets its ID.
- **One value can still be shown:** untick it in **Hide in output?** like any other term.
- **Known limits:**
  - A table drawn without ruling lines can be missed on a text page.
  - The scanned-page grouping is a guess. A two-column page layout can show up as a "table", and a table with uneven rows can be missed. Neither leaves anything less redacted than before; it only changes the choices offered.
  - Columns with the same header merge into one choice across tables and pages.
  - A column with no header shows as `Column 1`, `Column 2` and so on.
  - Excel and Word already work by column or cell, so this is PDF-only.

### A blacked-out image or signature could be pulled back out of a PDF

- **Symptom (fixed):** With **Also black out images** on, a signature or logo looked blacked out in the downloaded PDF, but the original image was still inside the file. Any PDF tool's "extract images" brought it back, pixels intact.
- **Cause:** `PyMuPdfDocument.redact_page` applied redactions with `images=PDF_REDACT_IMAGE_NONE`, which draws the black box over an image and leaves the image itself untouched.
- **Solution:** It now uses `PDF_REDACT_IMAGE_PIXELS`, which blanks the pixels under every redaction; an image covered completely is dropped, and the save (`garbage=3`) discards the orphaned data. If an unusual image format defeats pixel editing, the page falls back to removing every image a redaction touches: over-redaction, never a leak. Text redactions that overlap an image (a name printed over a background picture) now blank those pixels too.
- **Re-redact old files:** a PDF blacked out before this fix still carries its images. Run the original through the tool again.

### Comments, form fields, bookmarks and attachments are gone from a redacted PDF

- **Cause:** Deliberate. None of these is part of the page text that detection reads, and each can name a person: a comment and its author, a sticky note, a free-text box or stamp, a file attached to a page or to the document, a filled-in form field, a bookmark title. `PyMuPdfDocument.to_bytes` removes them all on save, along with the document properties and XMP metadata. They are removed, not redacted, so their content is lost from the copy rather than checked.
- **Kept:** the page content itself, and links to another page of the same PDF. Links that leave the document are removed separately (see "A link no longer works in the redacted file").
- **Not covered:** JavaScript actions and optional-content (hidden) layers are not inspected.

### Redacting a name in a PDF also blacks out/deletes part of the line above it

- **Symptom (fixed):** In a tightly single-spaced PDF, blacking out (or pseudonymizing) a name also covers, and can even delete, part of an unrelated line directly above it.
- **Cause:** `page.search_for()` returns a rect whose height comes from the font's ascent/descent metrics, not the document's actual line spacing. In a single-spaced or tightly-set document, that metrics-derived box can be taller than the real gap between lines, so the redaction rect overlaps the line above. `page.apply_redactions()` removes any glyph whose box touches the redaction rect — not just glyphs strictly inside the matched text — so the overlap doesn't just look wrong, it can actually delete characters from that other line.
- **Solution:** `PyMuPdfDocument.redact_page` (`finance_redactor/infrastructure/documents/pdf_gateway.py`) now insets every text-match rect vertically by `_LINE_VERTICAL_INSET_RATIO` (`_tighten_to_line`) before covering it, removing the font-metrics padding while still fully covering the matched text — verified empirically (including names with descenders like `g`/`y`/`p`) that the match itself stays fully redacted at insets far larger than the one used. Image-blackout rectangles (from `page_image_rects`) are untouched by this, since they're real image bounding boxes, not font-metrics quads.

### A name inside Word SmartArt, a chart, or an embedded object is not detected

- **Symptom:** A name typed into a SmartArt diagram, a chart, or an embedded object (a pasted Excel sheet, say) is left untouched, even though the same name elsewhere in the document is pseudonymized correctly.
- **Cause:** `PythonDocxDocument` (`finance_redactor/infrastructure/documents/docx_gateway.py`) reads the body, table cells (including nested tables), text boxes, content controls, every header and footer (default, first-page and even-page), and footnotes and endnotes. SmartArt, charts and embedded objects keep their text in separate parts of the file that it doesn't read - the same "only the text layer is processed" limit as the PDF flow, for a Word-specific reason.
- **Solution:** Retype that text as normal paragraph text, or manually redact it.

### Word content controls are plain text in the redacted copy

- **Symptom:** A Word form or template with content controls (fill-in boxes, drop-downs, date pickers) comes back with ordinary text where the controls were.
- **Cause:** Deliberate. `_unwrap_content_controls` replaces each control with its content so the text inside is scanned, and drops its settings. A control can also be bound to a Custom XML part that keeps its own copy of the value, and Word refills the control from it on open, so those parts are dropped too.
- **Solution:** None needed: the text and its formatting stay. Keep the original file if you need the form itself.

### Comments and tracked changes are gone from the redacted Word file

- **Symptom:** The original Word file had comments or tracked changes ("Track Changes" on); the redacted file has neither. Inserted text is plain text, deleted text is gone, and there are no comment balloons.
- **Cause:** This is deliberate. A comment's text and its author's name are both PII, and Word keeps deleted text and every reviewer's name in the file even when they don't show on screen. So on open, `PythonDocxDocument` (`finance_redactor/infrastructure/documents/docx_gateway.py`) accepts every tracked change (insertions and moves become normal text, which is then checked like the rest; deletions, moved-away text and formatting-change records are dropped; a deleted table row is removed), removes every comment with its anchors, and drops the reviewer list (`people.xml`). This happens in the body, headers, footers, footnotes and endnotes.
- **Solution:** None needed. If you need the comments or the change history, keep them in the original file, which is Confidential and stays on your machine. The redacted file is the accepted, final version.

### Why doesn't the tool touch dates/times?

- **Symptom:** A memo date like `Jan-26` is left as plain text instead of being pseudonymized, even though Presidio can detect a `DATE_TIME` entity type.
- **Cause:** This is deliberate, not a gap. `Settings.auto_prefixes` (`finance_redactor/config.py`) intentionally lists only name/organization/email/website entity types, and `Settings.supported_entities` adds only those plus the bank/payment types in `Settings.fixed_masks`. The masked types are the one exception to "names only": they're replaced with a fixed mask like `[ACCOUNT]` and never reach the pseudonymizer, because a pseudonym would put the raw number in the crosswalk (`tests/test_config.py::test_masked_financial_types_are_detected_but_never_pseudonymized`). Dates and times aren't the PII this tool exists to protect, and turning them into fake IDs would be noise, not redaction. Adding one carelessly is also a silent risk: any entity type missing from `auto_prefixes` falls back to `entity_type[:3].upper()` in `Pseudonymizer._auto_pseudonym` (`domain/pseudonyms.py`) instead of raising an error — so a `DATE_TIME` entity would quietly mint junk ids like `DAT-AUTO-4D8F3A61` rather than failing loudly.
- **Solution:** Don't add `DATE_TIME` (or other non-name entity types) to `supported_entities`/`auto_prefixes`. `tests/test_config.py::test_date_time_is_never_a_supported_entity` guards against a regression here.

### A phone number was not redacted

- **Symptom:** A phone number is still readable in the output.
- **Cause:** Deliberate limits. The tool finds phone numbers with the `phonenumbers` library (`infrastructure/detection/phone_recognizer.py`), which only accepts a number that is valid in a real numbering plan. It checks local formats only for the countries in `Settings.phone_regions`, which is Kenya only. It catches a number written with its country code (`+1 202 555 0143`) from any country, but the same number written locally (`(202) 555-0143`) is not: US formats match about a third of random 10-digit reference numbers, and German ones about 8% of all 8 to 12 digit numbers, so adding those regions would mask invoice numbers all over a finance file. The other common miss is an Excel cell where someone typed the phone number as a plain number, so Excel dropped the leading 0 (`712345678`). Without the 0 it could just as well be an amount.
- **Solution:** In Word and PDF, type the number into the words box on the Review step. In Excel, format the column as Text and type the number again with its 0, or redact the column some other way before sharing. To cover another country's local format for everyone, add its two-letter code to `phone_regions` in `finance_redactor/config.py` and run `just eval` to check for new false positives.

### A town or country name is not redacted

- **Symptom:** `Springfield` or `Kenya` stays in the output, while `P.O. Box 123-00100, Springfield` next to it became `[ADDRESS]`.
- **Cause:** Deliberate. Addresses are matched by pattern (`infrastructure/detection/address_recognizers.py`): P.O. boxes and private bags, a bare `Box` only with a postcode, plot/house/L.R. numbers, and capitalised street names ending in Road, Street, Avenue, Lane, Crescent or Highway. Drive, Close and Way count only after a house number, because "Year End Close" is not an address. spaCy's LOCATION type was not used: it tags every town and country, which in a finance document means bank names, project names and currencies, and it misses P.O. boxes.
- **Solution:** Type a place name into the words box for that run. A town that follows a P.O. box is already covered.
- **Known false positives:** a capitalised phrase ending in a street word, such as `Staff Street Party`. Untick it in the review table.

### A link no longer works in the redacted file

- **Applies to:** Word and PDF. Excel output is rebuilt from cell values and never kept links.
- **Cause:** Deliberate. A link's destination can name a person (`mailto:jane.doe@example.org` behind "click here") or a private file path, and nothing on the page shows it. So every link that leaves the document is removed: web and email links, file launches, and links into other PDFs. Links to another page of the same PDF stay. The visible text stays and goes through detection like any other text. The download section says how many were removed.
- **Word detail:** python-docx does not include hyperlinked runs in `paragraph.runs`, so before this change the visible text of a Word hyperlink was never scanned at all. `docx_gateway.py` now unwraps hyperlinks (and `HYPERLINK` field codes) when the file is opened, before any text is read.
- **Not covered:** Word document properties are still open. For PDF, see "Comments, form fields, bookmarks and attachments are gone from a redacted PDF".

### What Excel formatting is kept, and what is not

- **Kept:** column widths and hidden columns, row heights and hidden rows, each cell's font, fill, border, alignment and number format, merged cells, frozen panes, tab colour, zoom, gridlines and the filter range (`finance_redactor/infrastructure/documents/excel_formatting.py`).
- **Not carried over:** formulas (the value is kept), comments, images and charts, data validation and conditional-formatting rules, defined names, print headers/footers and hyperlinks. The Download step says how many formulas, comments, images or charts and rules were left behind.
- **Why:** deliberate. The redacted workbook is rebuilt from cell values so that nothing from the source but cell text can reach it. A comment can hold a name and its author, a formula can contain a literal name and points at cells whose contents were just replaced, and a validation list or format rule can hold readable text. Formatting is copied through an allow-list, so anything not on it is dropped by default.
- **Changed cells are yellow** and replace the source fill on those cells, so reviewers can find what was touched.
- **A number format shows as General:** a custom format with readable text in it (more than 4 characters in quotes, or several escaped letters) is not copied, because the text could be a name.
- **"The formatting could not be read":** the workbook loaded for scanning but openpyxl could not read its styles. The download is plain, with values only. Open it in Excel and save a fresh copy, then upload that.
- **Not fixed by this:** a sheet with a title row above the table still shows `Unnamed: N` in the column picker. That comes from how the sheet is first read: row 1 is always taken as the header.
- **Column headers and tab names are scanned.** Every header in a scanned tab is checked, whether or not its column is chosen under **Columns to scan**, because the whole tab goes into the download. A redacted header is yellow like a changed cell. If two headers redact to the same text, the second gets ` (2)` so neither column is lost. A blank header stays blank.
- **A large workbook is slow, and the app warns first.** Every tab is loaded twice: once as data and once by openpyxl for the formatting. The scan checks each distinct value in the chosen columns once, at roughly 30 to 60 values a second. From 3,000 distinct values, or 500,000 cells, the Options step shows an estimate. There is no chunking: to speed it up, scan fewer tabs or columns.
- **IDs like `0041` keep their zeros.** Cells are read as written (`dtype=object` in `excel_gateway.read_sheets`), so a text `0041` stays `0041`. A number stored as `41` with a `0000` number format also still shows `0041`, because the number format is carried over.

## Testing and linting

### CI fails with "The committed UI bundle is out of date"

- **Symptom:** The `frontend` CI job fails after the build step with that message and a list of changed files under `finance_redactor/presentation/static/`.
- **Cause:** Something under `frontend/` changed (code or `package-lock.json`, including a Dependabot update) but the built bundle was not rebuilt. End users run the committed bundle, so it must match the source.
- **Solution:** Run `just web-build` and commit the changed files in `finance_redactor/presentation/static/`.
- **On a Dependabot PR** (it cannot run the build itself), from the repository root:

  ```bash
  gh pr checkout <number>
  just web-setup      # installs the updated packages
  just web-test       # type check and frontend tests on the new versions
  just web-build
  git add finance_redactor/presentation/static
  git commit -m "chore(ui): rebuild the interface bundle"
  git push
  ```

  For a major update (its own PR), also start the app with `just run` and click through a made-up file before merging. Dependabot stops rebasing a PR once someone else commits to it; that is expected.

### `codespell` flags HTML variable names like `thead` or `ws`

- **Symptom:** False-positive spelling corrections in string literals.
- **Cause:** `codespell` treats short tokens as typos.
- **Solution:** Add the tokens to `ignore-words-list` in `pyproject.toml`.
