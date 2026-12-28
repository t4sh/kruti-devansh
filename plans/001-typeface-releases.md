# One Typeface folder for Kruti Devansh

**Migration record for private beta · v0.1.0-beta.1 · 29 December 2026**

Use `current/TTF/` for Typeface. The path and filenames stay fixed across updates. The first beta promotes the approved fourth vowel spacing review without changing any font bytes. Keep the 49 Windows collections inside the release ZIP. Their 238 members already appear among the 279 TTFs.

```text
kruti-devansh/
  current/
    TTF/                         279 individual fonts
    RELEASE.txt                  active tag, asset name and SHA-256
    SHA256SUMS                   checksums for the active files
    Test-text.txt                editable Windows checks
  releases/
    index.csv                    tag, original asset, digest, counts and origin
    v0.0.1/
    v0.0.2/
    v0.0.3-…/                    one folder per historical review
    v0.1.0-beta.1/
      Kruti-Devansh-v0.1.0-beta.1.zip
      Kruti-Devansh-v0.1.0-beta.1.zip.sha256
  rebuild/                       existing r3 and r4 recipes
  reports/completeness/          historical grades and active beta
```

## Version policy

- Use the same tag for the folder, package, release marker, completeness report and audit. Use the first title “Unified Typeface library”. Subsequent betas use a numeric counter plus a short description, for example `v0.1.0-beta.2.vowel-spacing` and `v0.1.0-beta.3.reph-joins`. Compare numeric components numerically. Reserve the 1.x series for graduation from beta. A version number does not change the project’s private distribution policy.
- Keep the existing hosted tags and original assets intact. Use the exact tag as each historical folder name, with a normalized ZIP filename and an index mapping back to the original name. Retain original checksums and verify each renamed ZIP. Keep names like `Kruti-Devansh-500-Black-Italic.ttf` stable.
- The release command updates the publishing checkout in place. A different checkout receives updates through `git pull --ff-only`. A remote publication alone cannot update a local Git checkout. Do not add an installer, change Typeface activation or configure a background service.

## Starting point and scope

| Repository | Baseline | Dependency |
| --- | --- | --- |
| kruti-devansh | `0513e8b feat(distribution): 📦 publish the fourth vowel spacing review` | `.github/scripts/sync-windows-package.sh` lines 42–45 and 97–108 select the latest stable release and expand prereleases into previews. This leaves 277 faces in current. |
| quolans-setup | `be0b0b8 fix(fonts): 🐞 rebuild and audit the fourth spacing review` | `src/quolans/rupee_review.py` lines 1326–1341 read coverage r2 and 010 r1 from previews. Line 1385 locates the r4 recipe by the approved tag. The audit and preview loader pin the r4 asset. |

For a repeat migration, run `git status -sb` and `git log -1 --oneline` in each checkout. Recheck changed inputs against these baselines. Keep all engineering sources, font outlines, internal names, style links, Git history and Typeface preferences intact. Only private distribution files belong in kruti-devansh. No binaries belong in quolans-setup Git history.

## Migration order and verification

1. **Back up first.** Stage the ten original published ZIPs and the local coverage r1 ZIP outside the watched project. Resolve each original from the local `quolans-setup/build/` or the matching private GitHub release. Verify against the source `RELEASE.txt` or local checksum. Compare every expanded payload to its archive, normalizing legacy `Fonts/` to `TTF/`. Keep any extra sidecars and original metadata. Do not replace an existing archive with different bytes. Use `shasum -a 256 -c *.zip.sha256` in each folder. All must pass.

   | Existing material | Archive folder |
   | --- | --- |
   | v0.0.1 preview and v0.0.2 current | Original version for each |
   | windows-coverage-review-r1 | v0.0.3-coverage-review-r1, local only and excluded from publication |
   | windows-coverage-review-r2 | v0.0.3-coverage-review-r2 |
   | 010-family-review-r1 | v0.0.3-010-family-review-r1, including the separate 010-family-specimen.png |
   | rupee-review-r1 and vocalic-rr-review-r1 | Prefix each name with v0.0.3- |
   | vowel spacing r1, r2, r3 and r4 | v0.0.3-vowel-spacing-review-r1 through r4 |

2. **Prepare the beta.** Use the verified r4 source ZIP with SHA-256 `2e7593cb486ecac460009b8b7fdce564ef9dc61522c3ce0255eed4fb6bbf2185`. Retain Windows-review.csv, TTC-review.csv, Word text and proofs in the ZIP. Update the package label. Reopen the ZIP and compare every TTF and TTC against r4. Reject duplicates, unsafe paths, missing files and case-insensitive name collisions. Stage only the TTFs in the active font folder. Preserve the folder itself when promoting so Typeface can keep following it.

3. **Switch the rebuild inputs before retiring previews.** In `quolans-setup/src/quolans/rupee_review.py`, read the two archived input ZIPs into temporary folders. Validate the actual font bytes with `verified_checksums`. Resolve the r4 recipe independently of the new beta tag. Keep existing legacy input support during migration. Update `docs/WINDOWS-WORD-REBUILD.md`, both READMEs, `preview/README.md`, the preview label, `preview/prepare_fonts.py` and `.github/workflows/private-font-audit.yml` together. Keep the approved font-set digest unchanged. Run `uv run --locked python -m quolans.rupee_review ../kruti-devansh/releases build/private/check-beta-1` from quolans-setup with a fresh output directory. Expect byte-identical results for 279 TTFs and 49 TTCs. Run `uv run --locked pytest` and `uv run --locked ruff check .`. Cover invalid snapshots, missing inputs and matching audit pins in tests.

4. **Replace the old sync policy.** In kruti-devansh, change `.github/scripts/sync-windows-package.sh` and `.github/workflows/sync-windows-package.yml` together. Use the same validation and promotion routine locally and in Actions. Accept only the approved private release series, including betas. Reject drafts, corrupt assets and conflicting versions. Ignore old edits and stale stable versions. Keep publication, manual and scheduled checks. Compare the candidate to the active marker before writing. Never erase a directory before validation. Replace only managed files, keeping unrelated local files intact. Track the published archives explicitly despite the old local `releases/.gitignore`. Keep coverage r1 private and local. Retire expanded previews and duplicate loose fonts only after backup checks pass. Remove previews from the workflow staging list. Verify that a second identical run and an edit to v0.0.2 both leave the working tree unchanged.

5. **Verify the checkout and publish privately once authorized.** Run `python3 tools/grade_completeness.py` using the project Python with fontTools 4.63.0. Expect 279 Complete, no missing control mappings and all prior reports retained. Run `(cd current && shasum -a 256 -c SHA256SUMS)`. Check that every loose TTF or TTC under the distribution root is one of the 279 active TTFs. Publish the verified distribution checkpoint and private prerelease before pushing the updated audit pins. Verify the remote asset digest, release sync and private Chrome and HarfBuzz audit. Confirm a second checkout gets the same files by pulling main. Windows application testing and Typeface activation remain separate user checks.

## Recovery

If an archive, sidecar or checksum is missing, leave the existing layout intact and reconcile the discrepancy before switching. Keep an external rollback copy until the new checkout and both workflows pass. If promotion fails, restore the previous managed files and marker from that copy. After publication use a new corrective beta from the last verified archive. Never rewrite historical releases or tags.
