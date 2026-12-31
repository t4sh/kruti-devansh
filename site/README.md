# Kruti Devansh specimen

The public Eleventy site is generated from this repository's `current/TTF`,
`current/SHA256SUMS` and `current/RELEASE.txt`. It does not read kruti-setup or
need credentials for that private repository.

## Run locally

Install Node 22 or newer, uv, and HarfBuzz with Unicode 18 data (14.5 or newer).
On macOS, `brew install harfbuzz` supplies `hb-shape`.

```sh
cd site
npm ci
uv sync --locked
portless run --name devansh npm run dev
```

Open https://devansh.test. Every build regenerates the specimen before serving.
Use `npm run serve` to serve an existing build.

For releases without native extensions, the generator downloads the
checksum-pinned Noto Serif Devanagari v2.006 reference ZIP into ignored
`.cache/`. `NOTO_ARCHIVE` can point to an existing copy. Fully native releases
do not need this archive. Python dependencies are pinned in `uv.lock`.

## Release to site

The **Sync Windows package** workflow runs when a release is published or
edited, on its six-hour schedule, or when manually dispatched. It calls the
Pages workflow explicitly on `main` with release synchronization enabled.
This also handles release events arriving on tag refs:

1. Select the highest published stable version (1.0.0 or later), falling back
   to numbered betas until the first stable release. Verify the archive and
   compare packaged WOFF2 tables with their TTFs using `tools/sync_release.py`.
2. Stage its current TTFs, checksums, release record and completeness reports.
3. Regenerate all specimen fonts, outlines, Unicode mappings, glyph metrics,
   mark-position comparison panels, the coverage CSV and Alternate DDDA layouts.
4. Verify current TTFs against both their checksum manifest and release ZIP;
   verify all generated asset hashes, build the site and check its asset paths.
5. Commit and push the validated promotion, then deploy the generated site.

A bot push is not expected to trigger another workflow: the release workflow
dispatches Pages explicitly on main using `GITHUB_TOKEN` with Actions write access. No release is created by this automation. Existing
archives are immutable, and older or draft releases cannot downgrade current.

Ordinary main pushes affecting `site/` or `current/` also rebuild and deploy.
The Pages workflow reads main after acquiring its shared deployment lock.
Publishing is serialized, and a failed regeneration or verification stops the
promotion commit and deployment. The last successfully deployed site stays up.
The display version and face list come from generated data; no version label
or specimen snapshot needs a manual update. Generated asset cache keys also
change with the manifest, preventing browsers from reusing old fonts or glyph data.

The public address is https://t4sh.github.io/kruti-devansh/.
To reproduce its path handling locally:

```sh
SITE_BASE_PATH=/kruti-devansh/ npm run build
```

## Font and code boundaries

The approved `current/TTF` files are copied byte for byte into
`specimen-fonts/approved/`. For each face, the generator checks the 86
Vedic and Devanagari extension code points. A fully mapped face supplies its
own preview bytes unchanged. A face with none gets the Noto-derived additions
in the preview copy only. Partial coverage, secondary-only mappings and empty
extension outlines stop the build. Both paths validate Unicode maps, shaping
and Alternate DDDA layouts.
The font notices page identifies builds that use preview additions.

`tools/` contains only the approved specimen extraction, comparison and
extension helpers, licensed under [Apache-2.0](tools/LICENSE-Apache-2.0.txt).
That code license does not license any font outline. Noto and Inter notices
are served from `public/licenses/`. Original Kruti Dev source packs, repair
scripts and engineering evidence remain in private kruti-setup.

For its own native audit only, kruti-setup can supply generated data using
`SPECIMEN_DATA_DIR` and choose an output directory with `SPECIMEN_OUTPUT_DIR`.
The public Pages workflow uses neither override.

## Verification

With HarfBuzz on PATH, run from this directory:

```sh
uv run --locked python -m unittest discover -s ../tools
SITE_BASE_PATH=/kruti-devansh/ npm run build
```

The tests include a newer-beta fixture with changed rupee metrics, regenerated
outlines and 112 DDDA layouts, corrupted current files, archive mismatches and
stale glyph data. The complete build regenerates and checks every current face.

## Selected-face downloads

The heading and body selectors each offer an approved TTF download and the
family TTC when the selected face belongs to a collection in the current
release. TTF links use the unchanged `current/TTF` bytes staged under
`specimen-fonts/approved/`. TTCs are copied unchanged from that same release ZIP
into ignored `downloads/TTC/` and included in the Pages build. No original
source font packs are read or published. For TTF-only faces, the TTC control
is unavailable and the page explains why. Use one installation format per
family when testing.

## Notice scope

The footer links to a neutral Font notices page. Noto is credited there for
actual imported outlines in the extended web specimen, rather than presented
as the license of the approved Kruti Devansh downloads. Keep its copyright and
OFL text with those derived preview assets while they contain imported glyphs.
Removing that dependency requires replacing the imported outlines or omitting
the preview-only extension blocks. Visual inspiration alone is a separate matter.
