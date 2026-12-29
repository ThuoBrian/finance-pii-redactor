<p align="center">
  <img src="assets/data-privacy-ai-dark-nobg.svg"
       alt="A shield enclosing a neural network, over rows of partly redacted data"
       width="640">
</p>

# Finance PII Redactor

[![CI](https://github.com/ThuoBrian/finance-pii-redactor/actions/workflows/ci.yml/badge.svg)](https://github.com/ThuoBrian/finance-pii-redactor/actions/workflows/ci.yml)

This tool takes the real names out of your finance files and puts something
short and meaningless in their place, so you can share the file without
showing who anyone is. It handles Excel, PDF, and Word files.

In Excel and Word that replacement is a code like `STF-10010`. In PDFs it is
a numbered label like `[001]`, with a separate file saying what each label
stands for. The next section shows both, and explains why they differ.

Either way you can still spot patterns, like one vendor showing up across
many payments, without ever seeing who the vendor is. That is the point: the
data stays useful for error-checking and fraud review.

Everything happens on your own computer. Nothing is uploaded anywhere.

*PII means personally identifiable information: names, email addresses, and
anything else that points back to a real person or organization.*

## What it looks like

**Excel and Word** put a stable code straight into the file. The same name
gets the same code in this file and in every file you redact later.

| In your file                    | After redaction                 |
| ------------------------------- | ------------------------------- |
| Paid to **Jane Doe**            | Paid to **STF-10010**           |
| Vendor: **Acme Ltd**            | Vendor: **VND-10011**           |
| Memo: approved by **Jane Doe**  | Memo: approved by **STF-10010** |

**PDF** puts a short numbered label in instead, and tells you separately what
each label stands for.

| In your file                    | After redaction      |
| ------------------------------- | -------------------- |
| Paid to **Jane Doe**            | Paid to **[001]**    |
| Vendor: **Acme Ltd**            | Vendor: **[002]**    |
| Memo: approved by **Jane Doe**  | Memo: approved by **[001]** |

The reason for the difference: a code like `STF-10010` has the master list's
own ID number inside it. Anyone who has the master list can decode a redacted
file on their own, without the mapping. `[001]` means nothing outside the one
PDF it came from, so decoding it takes two separate steps held by two
different people:

```
the PDF        [001]
the mapping    [001]  =  10010
the master list        10010  =  Jane Doe
```

Two consequences worth knowing. **Keep the PDF's mapping file** or the labels
cannot be decoded by anyone, including you. And **labels restart at `[001]` in
every PDF**, so to follow one vendor across several PDFs you join their
mapping files on the ID number, not on the label.

## What gets redacted

Where the codes come from: a spreadsheet called the **master list**, which
your team controls. It says which name gets which code. If a name turns up
that isn't on the list, the tool still gives it a code and marks it so you
can see it wasn't one of yours. Nothing is left showing.
See **[data/README.md](data/README.md)** for what goes in that file.

**All three formats:** the tool finds people, organizations, email
addresses, and website links on its own, whether or not the name is on the
master list. Two name models read each file, and the second one only ever
adds findings: it catches names the first one misses, such as a name alone
in a table cell, initials, `Doe, Jane` order and surnames on their own. PDF
also blacks out images and logos. Spotting a name that isn't on the list is
a guess, and the second model guesses generously, so expect a few things in
the review table to untick, and scans that take longer than a simple search
would.

**Scanned PDFs:** a scanned page is a picture of text. The tool reads its
printed text (OCR), replaces the names it finds with labels, and blacks out
everything it could not read with confidence: signatures, handwriting,
stamps. The page comes out as a cleaned picture. OCR can misread, so the
Review step lists the scanned pages for you to check.

**Addresses, in all three formats:** P.O. boxes, plot, house and L.R.
numbers, and street addresses such as `14 Maple Road` become `[ADDRESS]`.
A town or country name on its own is left alone.

**Links, in Word and PDF:** the destination behind a link (the web address
or `mailto:` behind "click here") is removed. The visible text stays and is
checked like any other text. Excel output never keeps links.

**Comments and tracked changes, in Word:** comments are removed, along with
who wrote them. Tracked changes are accepted: inserted text becomes normal
text and is checked, and deleted text is dropped, so neither the old wording
nor the reviewer's name stays in the file. Footnotes, endnotes, text boxes,
content controls (the fill-in boxes in forms), and every header and footer
(including first-page and even-page ones) are checked like the body. A content
control comes back as plain text.

**Phone numbers, in all three formats:** Kenyan numbers in any usual
layout (`0712 345 678`, `+254 712 345 678`, `020 1234567`) and any number
written with its country code (`+44 20 7946 0958`) become `[PHONE]`. The
tool only catches numbers that exist in a real phone numbering plan, so it
leaves invoice and reference numbers alone. Two kinds slip through: another country's
number written without its country code, and a number Excel stored without
its leading 0 (`712345678`). See
[troubleshooting](docs/troubleshooting.md#a-phone-number-was-not-redacted).

**Bank and payment details, in all three formats:** card numbers, IBANs,
Kenyan bank account numbers, M-Pesa till/paybill numbers, and SWIFT/BIC
codes. They're replaced with a fixed mask such as `[ACCOUNT]` or `[CARD]`,
with nothing to decode and no entry in the crosswalk or mapping file. Card
numbers and IBANs are checked against their checksum. The other three are
only caught when their label is right in front of them ("A/C No:",
"Paybill", "SWIFT"). A bare number could be an invoice number or a staff ID,
so it's left alone, and so is a bare number in an Excel column headed
"Account No". Type it into the words box, or check the column yourself.

## Installing it

You only do this once. Copy the line below, paste it into a terminal
window, and press Enter. It downloads the tool, asks you where you'd like
it saved, and starts it up.

**Windows** (open PowerShell):

```powershell
irm https://raw.githubusercontent.com/ThuoBrian/finance-pii-redactor/main/install.ps1 | iex
```

**macOS (Apple Silicon) / Linux** (open Terminal). Intel Macs aren't
supported, because a library the tool needs has no Intel-Mac build:

```bash
curl -fsSL https://raw.githubusercontent.com/ThuoBrian/finance-pii-redactor/main/install.sh | bash
```

Setup downloads about 2 GB and can take 10–30 minutes, so you need internet
for this part. After that the tool works offline.

A few things that surprise people the first time:

- The tool opens in your **web browser**, like a website would. It isn't
  online though; it's only running on your machine. If the browser doesn't
  open by itself, go to http://127.0.0.1:8501.
- A black window opens too. **Leave it open** while you're working.
- **When you're done, choose "Close the app"** from the **⋯** menu at
  the top right of the page. Closing only the browser tab, or only the
  black window, leaves the other one running; **Close the app** closes
  both.

**Opening it again later:** on Windows, double-click **Finance PII
Redactor** on your desktop, or type "Finance" in the Start menu. The
installer adds that shortcut. If it isn't there, double-click **`run.bat`**
in the folder you installed into. On macOS/Linux, run **`./run.sh`** in that
folder.

**Updating:** paste the same install command again. It installs the latest
release, and your master list is kept as it is.

If your team shares one master list from a Box folder, there's a one-time
setup for that in **[docs/box-setup.md](docs/box-setup.md)**. Installing or
updating never touches that shared folder, so re-running the command above
is always safe.

## Using it

The app walks you through three steps: **File**, **Review** and
**Download**. Going back keeps your choices.

1. **File.** Drop in your Excel, PDF, or Word file, then click **Redact with
   recommended settings**. Open **Customize** only if you need to, for
   example to pick tabs and columns; the **?** buttons explain each option.
   Your Customize choices are remembered for the next file until you close
   the app. A long scan shows how far it has got and roughly how long is
   left, and **Cancel** stops it without changing anything.
2. **Review.** The list on the left shows what was found, likeliest
   mistakes first, each with a line saying why it was found (**Show
   details** adds the kind, source and confidence). **Click a term** to see
   where it is: the **Preview** on the right jumps to the cell (Excel) or
   page (PDF), and **‹ ›** step through every place it occurs. With the
   keyboard, **↑ ↓** move through the list and **Space** ticks or unticks.
   Untick anything that isn't really a name, then click **Apply changes** in
   the bar at the bottom to rebuild the file without them; everything else
   stays redacted. On a long list, **Worth a closer look** shows the model
   guesses most likely to be wrong. Ordinary words sometimes get caught,
   usually because someone added one to the master list as a payee. For a
   PDF or Word file, the folded **Add something the tool missed** box takes
   a name the scan didn't catch, a codename or a case number (and, for a PDF
   with a table, whole columns to redact). Most files need nothing there.
3. **Download.** Two cards: **Safe to share** (Internal) and **Keep private**
   (Confidential). For a PDF, the **label mapping** (Internal, no names)
   is in the **Safe to share** card. Each file shows **✓ Downloaded** once
   you have it. If you try to leave, start over or close the app before
   downloading everything, the app asks first. Files are named `redacted-`
   plus the date and time, never after your original file, and their
   document properties (author, title and the like) are cleared.

The bar at the top shows how many names your master list has; click it
for the details (counts per category, when it last changed, anything to
tidy, where the file is) and **Refresh**. The **⋯** menu has **Start over**
(it asks first, since it drops the findings and downloads), **Help and
troubleshooting**, and **Close the app**. To change which names get which
codes, edit the master list (`Names List - Organized.xlsx`) and click
**Refresh**.

In Excel, every cell the tool changed is highlighted in yellow, so you can
see at a glance what was touched. The Excel copy keeps your formatting
(column widths, fonts, colours, number formats, merged cells, frozen rows).
Formulas become their values, and comments, charts, images and validation
rules are not carried over; the Download step tells you how many were left
behind.

Alongside the redacted file you get a **mapping**: what each code or label
stands for.

- **Excel** and **Word:** a separate CSV that lists the real names next to
  their codes.
- **PDF:** a separate CSV that contains **no names at all**, only
  `[001] = 10010` rows. You need the master list as well to get from there to
  a person or organization. A second CSV with names is available if you
  switch it on.

## Which file is safe to share

The Download step sorts the files for you: everything in **Safe to share** is
**Internal**, everything in **Keep private** is **Confidential**. Internal
means approved for Internal data: not Confidential, not Highly Confidential.

- **The redacted file** (Excel, Word or PDF) is **Internal**. It holds codes
  or labels, not names.
- **PDF label mapping:** no names in it, so it cannot identify anyone on its
  own. It is **Internal**, and you can keep it with the redacted PDF. What has
  to stay locked down is the master list, which is the only thing that turns
  an ID number back into a name.
- **One catch, in every format:** a name that isn't on the master list gets
  a flagged `AUTO-` code made from the name itself. It doesn't show the name,
  but someone who guesses the name can check the guess against it. Before
  sharing outside the team, add flagged names to the master list and run
  again. See
  [troubleshooting](docs/troubleshooting.md#someone-could-work-out-which-name-an-auto--code-stands-for).
- **Excel and Word name mapping, and the optional PDF mapping with names:**
  real names next to their codes, so **Confidential**. Store them somewhere
  else, securely, and never send them with the redacted file.

## If something goes wrong

**[docs/troubleshooting.md](docs/troubleshooting.md)** lists the problems people run into
most and how to fix them. If it isn't covered there, email the maintainer
below.

## Testing with users

Running a round of testing before rollout?
**[docs/user-testing.md](docs/user-testing.md)** walks testers through it: installing,
building a small made-up master list to practise on (never real names), and
working through Excel, PDF, and Word along with the known rough edges. Its
**GLiNER update round** checks the second name model on realistic-sized
files.

## For developers

This README covers day-to-day use. **[CONTRIBUTING.md](CONTRIBUTING.md)**
covers local setup and the checks to run before opening a PR,
**[docs/troubleshooting.md](docs/troubleshooting.md)** covers known issues,
**[data/README.md](data/README.md)** covers the master-list file format,
**[CHANGELOG.md](CHANGELOG.md)** tracks notable changes, and
**[ARCHITECTURE.md](ARCHITECTURE.md)** explains how the code is laid out.

## Maintainer

Brian Thuo, Systems Engineer, bthuo@poverty-action.org

## License

[Apache 2.0](LICENSE)
