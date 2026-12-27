# Kruti Devansh

Private Windows distribution for the Kruti Devansh fonts.

## Test the 010 and 050 corrections on Windows

Run these commands from your Windows checkout on `main` in PowerShell.

```powershell
git pull --ff-only
$package = ".\previews\v0.0.3-vocalic-rr-review-r1"
Invoke-Item "$package\TTF"
Invoke-Item "$package\Test-text.txt"
```

Check `ॾॄ` in 010 Regular, 010 Wide and all seven 050 styles. The vowel sign
should sit below the horizontal bar. In 050, check that it also clears the
nukta in `ऴॄ`. The new gap is 12 font units. The outlines and widths are unchanged.

The [vocalic RR preview](previews/v0.0.3-vocalic-rr-review-r1) includes all 279
individual TTFs. For a separate collection test, the 49 TTCs cover 238 of
the same faces. The remaining 41 are TTF-only. Use one format per family.
Copy the test lines into Word and compare `₹ २०` and `₹१००` with
`Rupee-review.html` in the package. The [offline completeness report](reports/completeness/v0.0.3-vocalic-rr-review-r1/index.html)
lists the Unicode and outline checks for each face.

## Get the current package from Git

In your Windows checkout, update the published fonts and open the offline report
from PowerShell:

```powershell
git pull --ff-only
Start-Process .\reports\completeness\index.html
```

For a first checkout, run `git clone https://github.com/t4sh/kruti-devansh.git`
and open the `kruti-devansh` directory. Sign in with an account that has access.

| What to test | Where to find it |
| --- | --- |
| Latest stable release | [current/TTF](current/TTF) and [current/TTC](current/TTC) |
| Published Windows review cuts | [previews](previews), one directory per release tag |
| Per-face grades and character gaps | [Offline report index](reports/completeness/index.html) |
| Visual comparisons and editable Word test lines | [Devanagari specimen atlas in Figma](https://www.figma.com/design/hwlKQ7YKdlGhSDkTQ4bpNF?node-id=3-2) |

Each package includes the source release in `RELEASE.txt`, per-font SHA-256
checksums in `SHA256SUMS`, and any review notes from its ZIP. The sync workflow
follows [GitHub’s latest stable release](https://github.com/t4sh/kruti-devansh/releases/latest)
for `current/`. It refreshes the fonts and grades on release publication or
edits, and checks every six hours for missed updates. To trigger a check
immediately, run **Sync Windows package** in the Actions tab.

## Install on Windows

1. For a Git checkout, open the selected `TTF/` or `TTC/` folder. For a release
   ZIP, right-click it in File Explorer, choose **Extract All**, and open the
   extracted folder.
2. Close Word and any other apps using Kruti Devansh. If you are replacing an
   earlier version, remove the older copies under **Settings → Personalization
   → Fonts** before installing the new files.
3. Right-click the font files you want and select **Install**. If you use 050,
   choose one of the two options below.
4. Reopen Word and select the Kruti Devansh family and style from the font menu.

[Microsoft’s guide to managing fonts in Windows](https://support.microsoft.com/en-us/windows/experience/personalization/manage-fonts-in-windows)

## Choose the 050 format

- **050 TTC** — install `TTC/Kruti-Devansh-050.ttc` to get all seven styles from
  one file.
- **Individual 050 TTFs** — install the `TTF/Kruti-Devansh-050-*.ttf` files for
  the styles you need. You can install all seven individually.

Use one 050 format at a time. When switching formats, uninstall the current
050 collection or individual 050 fonts first. You can install the other Kruti
Devansh families alongside either 050 format.

In Word, Regular, Bold, Italic, and Bold Italic appear under **Kruti Devansh 050**.
Thin, Condensed, and Wide may appear as **Kruti Devansh 050 Thin**,
**Kruti Devansh 050 Condensed**, and **Kruti Devansh 050 Wide**.
