---
id: decisions/private-beta-series
type: decision
title: "Version and preserve private beta releases"
description: >-
  Choose the highest published beta numerically and preserve original release assets.
tags: [beta, git, archives]
source: codex
created: 2026-12-29
updated: 2026-12-29
status: active
---

## Why

The old stable-only sync selected v0.0.2 with 277 faces even after the approved
279-face review shipped. A scheduled run could undo a local folder cleanup.

## How to apply

The private beta series began at `v0.1.0-beta.1`. Increment the numeric counter
and add a short description, for example `v0.1.0-beta.2.vowel-spacing`.
Reserve 1.x for after beta. The owner has separately authorized public distribution, including existing release history.
The engineering and original-source repository remains private.
Never change a published ZIP or reuse a version number.

Follow the [release procedure](../../MAINTAINING.md#publish-the-next-beta).
Keep the tag, ZIP, checksums, [inventory](../../releases/index.csv), grades and
audit aligned. Keep the unpublished coverage r1 backup local. Preserve existing
tags, source ZIPs, the separate 010 specimen and [rebuild recipes](../../rebuild).

The [sync tool](../../tools/sync_release.py) compares numeric versions and
rejects conflicting tags or assets. Publish the verified package before updating
the [engineering audit](https://github.com/t4sh/kruti-setup/blob/main/.github/workflows/private-font-audit.yml).
