# Kruti Devansh distribution memory

This repository uses project memory format 2.1. Start with the [index](index.yaml).
Each ID is the Markdown path relative to this folder without the `.md` extension.
The index mirrors each entry's `id`, `type`, `title` and `status`.

Keep one subject per file. Use `decisions/` for choices and reasons,
`conventions/` for repeatable practices and `sessions/` for dated outcomes.
Other supported directories are `user/`, `feedback/`, `project/`, `context/`
and `references/`. Create empty directories again when first needed after cloning.

Use YAML frontmatter with a singular type, description, tags, source, creation
and update dates, plus the four index fields. Use ISO dates and set an expiry
for temporary context. Update accepted decisions in place, link to their
evidence, and keep archived entries marked `archived` in both places.
Check live release markers and workflows before relying on a historical session.

Keep credentials, font binaries and machine-specific paths out of memory.
Store shared instructions in [AGENTS.md](../AGENTS.md).
