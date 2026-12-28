# Kruti Devansh

Private Windows distribution for the Kruti Devansh fonts.

## Test vowel spacing on Windows

From your checkout on `main`, run these commands in PowerShell.

```powershell
git pull --ff-only
$package = ".\previews\v0.0.3-vowel-spacing-review-r4"
Invoke-Item "$package\TTF"
Invoke-Item "$package\Test-text.txt"
```

The [fourth vowel spacing preview](previews/v0.0.3-vowel-spacing-review-r4)
updates all 279 faces and includes the earlier corrections. Use the
[Word test lines](previews/v0.0.3-vowel-spacing-review-r4/Test-text.txt)
and compare the PNG proofs in the same folder.

- Compare काठमाडौँ, काठमाडौँ? and काठमाडौँ! with काठमाडौं in all faces.
- Check the reph in विद्यार्थी and the next vowel in विद्यार्थीमैत्री.
- Compare नहीं, साथी, खुशी, अभी, घी, हँसी, खेती and नदी at 12 and 24 pt.
- For 510 Bold, keep the light contact in घी as shown in the approved font.

Use the 279 TTFs for a full pass. The 49 TTCs contain 238 of those same
faces. The remaining 41 are TTF-only. Use one format per family.
The [offline completeness report](reports/completeness/v0.0.3-vowel-spacing-review-r4/index.html)
lists the Unicode and outline checks for each face. Windows sign-off is pending.

The [private edits archive](rebuild/v0.0.3-vowel-spacing-review-r4.zip)
is a build input for `quolans-setup`. Windows testing needs only the preview.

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
