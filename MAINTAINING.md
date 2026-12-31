# Maintaining Kruti Devansh

Release and application-review instructions for maintainers. For downloads
and installation, see the [project README](README.md).

## Publish the next beta

1. Give each approved iteration a new number and short name, such as
   `v0.1.0-beta.2.vowel-spacing`. Increment the numeric beta component even if
   the description changes. Reserve the 1.x series for after beta.
2. Prepare `Kruti-Devansh-<tag>.zip` outside the checkout. Include the full
   TTF and TTC sets, Test-text.txt, Windows-review.csv and TTC-review.csv.
   Verify the candidate against the approved build. Install the
   [site tooling](site/README.md#run-locally), then promote using the approved
   digest from the repository root. The site lockfile pins the Python tools.

   ```sh
   uv run --project site --locked python tools/sync_release.py --local "$tag" "$zip" "$sha256"
   (cd current && shasum -a 256 -c SHA256SUMS)
   uv run --project site --locked python -m unittest discover -s tools
   (cd site && SITE_BASE_PATH=/kruti-devansh/ npm run build)
   ```

3. Review the updated `current/`, `releases/` and `reports/` together. Publish
   the verified commit on main, then create a GitHub prerelease at
   that revision with the identical ZIP and checksum. Keep older assets intact.
4. The public specimen follows current automatically; no separate snapshot or
   site version label needs updating. Update the approved tag, ZIP digest and
   native audit pins in private kruti-setup.
   Verify the rebuild against the new approved font hashes and check both
   the release sync and the private Chrome and HarfBuzz audit.

## Stable release automation

After stable approval, use the same validation and promotion steps with a
final tag such as `v1.0.0` and a regular GitHub release. The archive must
include a lossless `WOFF2/<stem>.woff2` for each `TTF/<stem>.ttf`. Use Brotli
without glyph transforms so the decompressed font tables match the desktop
files, apart from checksum adjustment and the compression flag. Stable TTFs
and TTC members require a revision of at least 1 and final name ID 5 strings
such as `Version 1.000`. Renaming a beta ZIP cannot satisfy these checks.
WOFF2 files ship in the ZIP. The specimen still serves the exact TTFs and TTCs.

**Sync Windows package** checks published and edited releases, manual runs and
a six-hour schedule. It prefers the highest numeric stable `vMAJOR.MINOR.PATCH`
with major version 1 or higher. Until then it selects the newest numbered
0.x beta marked as a prerelease. It skips drafts, release candidates, legacy
0.x stable tags and mismatched GitHub prerelease flags. A beta cannot replace
an active stable release. Conflicting beta numbers or changed assets stop sync.
Automation consumes published releases. It never creates tags or publishes packages.
To run the complete release-to-site process manually, dispatch **Sync Windows
package** in Actions. The shared [Pages pipeline](site/README.md#release-to-site)
validates regenerated glyph data before committing a promotion and deploying.
The local `.github/scripts/sync-windows-package.sh` promotes package files only;
run the site build before publishing a local promotion. Use a new version for
a correction.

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

Use all TTFs for a full pass. Betas 1 and 2 have 279 faces, including 238
in 49 TTCs. From beta 3 onward, sync expects 282 TTFs, 282 matching WOFF2s
and 241 members in 49 TTCs. Verify 040 Bold, 500 Regular and 540 Regular
in their respective collections. The remaining 41 faces are TTF-only.
Use one format per family.

The Windows ZIP includes the TTCs, test sheets and proofs. Extract it outside
the checkout. The [Devanagari specimen atlas in Figma](https://www.figma.com/design/hwlKQ7YKdlGhSDkTQ4bpNF?node-id=3-2)
also has editable test lines.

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
