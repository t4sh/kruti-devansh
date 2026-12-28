---
id: decisions/typeface-library
type: decision
title: "One permanent folder for Typeface"
description: >-
  Keep the active TTF set separate from all historical and Windows collection copies.
tags: [typeface, distribution, windows]
source: codex
created: 2026-12-29
updated: 2026-12-29
status: active
---

## Why

The first beta has 279 individual faces. Its 49 Windows collections repeat
238 of them and omit 41. Loading the collections alongside the TTFs duplicates
families. Expanded reviews also expose multiple revisions under the same names.

## How to apply

Use [current/TTF](../../current/TTF) as the only active font folder. Preserve
the directory and stable filenames when updating it. Leave macOS activation
to Typeface. The owner manages its watched folders and has ruled out other
installation methods.

Keep TTCs, old fonts and proofs compressed in [releases](../../releases).
Extract test packages outside the checkout. Local promotion updates the
publishing checkout. Other machines receive changes via `git pull --ff-only`.
Check the [active release](../../current/RELEASE.txt) after a pull.
