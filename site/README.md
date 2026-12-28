# Kruti Devansh specimen

The public Eleventy site lives here. The engineering pipeline in the private
kruti-setup repository exports the pinned specimen archive. This frontend builds
using Node 22 or newer and Python 3's standard library.

## Run locally

```sh
cd site
npm ci
portless run --name devansh npm run dev
```

Open https://devansh.test. The development command builds the site before serving.
Use `npm run serve` to serve an existing build and `npm run build` to refresh it.

## GitHub Pages

The Pages workflow runs on main pushes affecting site files or current fonts.
It sets `SITE_BASE_PATH=/kruti-devansh/`, verifies the pinned snapshot and current
font hashes, then uploads only `site/dist`. The public address is
https://t4sh.github.io/kruti-devansh/.

To reproduce that build locally:

```sh
SITE_BASE_PATH=/kruti-devansh/ npm run build
```

The archive contains extended specimen copies and glyph inventories for all 279
faces. The exact approved TTFs are copied from current/TTF into the output's
specimen-fonts/approved directory. The site loads faces on selection.
The published font and inventory assets are publicly accessible.
This repository and its historical releases are public. Original source fonts
and the engineering pipeline stay in the private kruti-setup repository.

## Refresh the font snapshot

In the sibling kruti-setup checkout, run the native generator, then export:

```sh
uv run --locked python preview/prepare_fonts.py
uv run --locked python preview/export_site.py
```

Review the generated archive and release metadata together before publishing.
A current release change requires a matching regenerated specimen snapshot.
