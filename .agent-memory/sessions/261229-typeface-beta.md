---
id: sessions/261229-typeface-beta
type: session
title: "First private beta and Typeface migration"
description: >-
  Record the verified upgrade from the previous checkout and the outstanding Windows checks.
tags: [release, verification, typeface]
source: codex
created: 2026-12-29
updated: 2026-12-29
status: active
---

## Outcome

[The first beta](https://github.com/t4sh/kruti-devansh/releases/tag/v0.1.0-beta.1)
promoted the approved r4 fonts unchanged. Ten earlier published packages and
the new beta were archived in Git. Coverage r1 stayed local. The active folder
held 279 unique TTFs, with no other loose fonts in the distribution checkout.

## Verification and follow-up

The [coverage report](../../reports/completeness/v0.1.0-beta.1/index.html)
graded all 279 faces Complete. A separate local checkout pulled the previous
277-face revision forward and retained the same TTF directory. The
[release sync](https://github.com/t4sh/kruti-devansh/actions/runs/52386456574)
verified the beta without rewriting it. Typeface activation was left untouched.

Windows and Word sign-off remains open. Use the [test instructions](../../MAINTAINING.md#test-on-windows)
and [Word text](../../current/Test-text.txt). Check the intentional light
contact in 510 Bold घी before treating it as a regression.
