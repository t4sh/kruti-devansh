# Kruti Devansh

Public beta font distribution and interactive specimen for Kruti Devansh.

Explore the [interactive specimen](https://t4sh.github.io/kruti-devansh/),
including all 279 faces, the typography playground and glyph viewer.
The Eleventy frontend and GitHub Pages instructions live in [site](site/README.md).
The site, this repository and its release history are public.
The source and engineering repository, `kruti-setup`, remains private.

## Current fonts

Use [current/TTF](current/TTF) as the one folder for Typeface on macOS.
It contains all **279 faces** as individual TTFs. Keep the folder selected across
releases. The filenames stay stable. No installer or activation script runs.

The first private beta, [v0.1.0-beta.1](https://github.com/t4sh/kruti-devansh/releases/tag/v0.1.0-beta.1),
promotes the approved vowel spacing r4 fonts unchanged. See [the active
version](current/RELEASE.txt) and the [completeness report index](reports/completeness/index.html).
Windows and Word sign-off for this beta is pending.

The publishing checkout updates during local promotion. On another machine,
run `git pull --ff-only` on main. GitHub Actions verifies and promotes the newest published beta, regenerates
the specimen glyph data and deploys the site in the same workflow. A local checkout receives those changes on pull.

## Test on Windows

From the checkout in PowerShell, run

```powershell
git pull --ff-only
Get-Content .\current\RELEASE.txt
Invoke-Item .\current\TTF
Invoke-Item .\current\Test-text.txt
Invoke-Item .\reports\completeness\index.html
```

For a first checkout, use `git clone https://github.com/t4sh/kruti-devansh.git`
on any machine.

- Compare काठमाडौँ, काठमाडौँ? and काठमाडौँ! with काठमाडौं in all faces.
- Check the reph in विद्यार्थी and the next vowel in विद्यार्थीमैत्री.
- Compare नहीं, साथी, खुशी, अभी, घी, हँसी, खेती and नदी at 12 and 24 pt.
- For 510 Bold, keep the light contact in घी as shown in the approved font.

Use the 279 TTFs for a full pass. The 49 TTCs contain 238 of those same
faces. The remaining 41 are TTF-only. Use one format per family.

The Windows ZIP includes the TTCs, test sheets and proofs. Extract it outside
the checkout. The [Devanagari specimen atlas in Figma](https://www.figma.com/design/hwlKQ7YKdlGhSDkTQ4bpNF?node-id=3-2)
also has editable test lines.

## Archives and rebuilds

See the [release inventory](releases/index.csv) for each original GitHub asset,
normalized ZIP name, digest and font counts. Each published archive lives at
`releases/<tag>/Kruti-Devansh-<tag>.zip` with its matching `.sha256` file.
Legacy RELEASE.txt and SHA256SUMS files describe the original assets and
expanded font trees. All earlier tags and comparison reports remain available.
Keep the local-only coverage r1 folder outside Git.

Keep [rebuild](rebuild) separate from the Windows packages. The engineering
[rebuild guide](https://github.com/t4sh/kruti-setup/blob/main/docs/WINDOWS-WORD-REBUILD.md)
uses the coverage r2 and 010 r1 ZIPs plus the r4 recipe.

## Publish the next beta

1. Give each approved iteration a new number and short name, such as
   `v0.1.0-beta.2.vowel-spacing`. Increment the numeric beta component even if
   the description changes. Reserve the 1.x series for after beta.
2. Prepare `Kruti-Devansh-<tag>.zip` outside the checkout. Include the full
   TTF and TTC sets, Test-text.txt, Windows-review.csv and TTC-review.csv.
   Verify the candidate against the approved build. With Python 3.12 and
   fontTools 4.63.0, run the local promotion using the approved digest.

   ```sh
   python3 tools/sync_release.py --local "$tag" "$zip" "$sha256"
   (cd current && shasum -a 256 -c SHA256SUMS)
   python3 -m unittest discover -s tools
   ```

3. Review the updated `current/`, `releases/` and `reports/` together. Publish
   the verified commit on main, then create a GitHub prerelease at
   that revision with the identical ZIP and checksum. Keep older assets intact.
4. The public specimen follows current automatically; no separate snapshot or
   site version label needs updating. Update the approved tag, ZIP digest and
   native audit pins in private kruti-setup.
   Verify the rebuild against the new approved font hashes and check both
   the release sync and the private Chrome and HarfBuzz audit.

**Sync Windows package** checks published and edited releases, manual runs and
a six-hour schedule. It selects the highest numeric beta, skips drafts and
legacy releases, and rejects duplicate version numbers or changed assets.
To run the complete release-to-site process manually, dispatch **Sync Windows
package** in Actions. The shared [Pages pipeline](site/README.md#release-to-site)
validates regenerated glyph data before committing a promotion and deploying.
The local `.github/scripts/sync-windows-package.sh` promotes package files only;
run the site build before publishing a local promotion. Use a new version for
a correction.

## Install on Windows

1. For a Git checkout, open `current/TTF/`. For a release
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
