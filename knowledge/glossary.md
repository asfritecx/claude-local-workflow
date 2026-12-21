# Project glossary

The words this project uses, in one place. The main thread reads this file at every local-workflow kickoff, to turn an everyday request into exact terms, and adds to it whenever it learns a term (`references/kickoff.md` in the local-workflow skill). Agents propose entries; they never write here.

- This file holds the entry shapes, the list of areas and the Phrasebook.
- Each area file under `glossary/` holds that area's project names, engineering terms and easily confused pairs.
- At kickoff, read this file, then open only the area files the request touches.

Like every knowledge note, the glossary is advisory: check a `Where:` path in the code before relying on it. No secrets, personal data or `<your project's sensitive data classes>`, in any entry or example.

## Entry shapes

One line per entry, with the date it was added or last corrected.

- Project name: `- **term** — plain meaning. Where: path (symbol). (YYYY-MM-DD)`
- Engineering term: `- **term** — plain meaning. Here: how it shows up in this project, path. (YYYY-MM-DD)`
- Phrasebook: `- "everyday phrase" → **proper term**. (YYYY-MM-DD)`
- Easily confused: `- **A** vs **B** — the difference. (YYYY-MM-DD)`

Rules for an entry:

- The term is the name an engineer would put in a spec: a concept name, or a code identifier in backticks when the identifier is the name people use.
- The plain meaning uses everyday words only, in at most about 25 words.
- Paths and symbols go in backticks, and each one exists in the code on the date given.
- A Phrasebook entry quotes how the user said it. The entries the kit ships with, and any that a seeding pass takes from the wording the screens show, are starting guesses: replace one when the user says it differently.
- An area file past about 80 lines is split in two, with both rows updated below.

## Areas

One row per area file. Add a row when you add a file.

- [The local workflow](glossary/workflow.md) — the main thread, agents, kickoff, briefs, playbooks.
- `<your area>` — add `glossary/<area>.md` and its row here when the project's own terms are seeded (`references/kickoff.md` in the local-workflow skill, § Growing the glossary, says how).

## Phrasebook

Everyday wording on the left, the proper term on the right. One `###` heading per area, in the order of the list above.

### The local workflow

- "the helpers" → **house agents**. (2026-12-21)
- "the instructions you give the helpers" → **brief**. (2026-12-21)
- "the jargon version of what I asked" → **kickoff record**. (2026-12-21)
- "the checklist for this kind of job" → **playbook**. (2026-12-21)
- "the word list" → **glossary**. (2026-12-21)
