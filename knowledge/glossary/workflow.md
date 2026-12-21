# Glossary: the local workflow

Part of the [project glossary](../glossary.md), which owns the entry shapes and the Phrasebook.

## Project names

- **local workflow** — The working method this project uses with its AI assistant: one main thread plans and decides, and helper agents do bounded pieces. Where: `.claude/skills/local-workflow/SKILL.md`. (2026-12-21)
- **main thread** — The conversation the user talks to. It owns the scope, the decisions and the final answer. Where: `.claude/skills/local-workflow/SKILL.md`. (2026-12-21)
- **house agent** — A helper with one narrow job, such as reading, writing or reviewing. Where: `.claude/rules/agents-roster.md`. (2026-12-21)
- **domain expert** — A read-only house agent that knows one area of the project. Where: `.claude/skills/local-workflow/references/domain-expert-template.md`. (2026-12-21)
- **kickoff** — The first step of every new task: turn the request into exact terms, confirm it in plain words, and record new terms. Where: `.claude/skills/local-workflow/references/kickoff.md`. (2026-12-21)
- **kickoff record** — The saved engineering version of a request, the file `kickoff.md`. It is kept for a feature, bug fix, multi-phase or autonomous job. Where: `.claude/skills/local-workflow/references/kickoff.md`. (2026-12-21)
- **playbook** — The step list for one kind of task, such as a feature, a bug fix or a review. Where: `.claude/skills/local-workflow/references/playbooks/feature.md`. (2026-12-21)
- **brief** — The written instructions one agent receives, in nine fixed fields. Where: `.claude/skills/local-workflow/references/brief-contract.md`. (2026-12-21)
- **review gate** — The independent check that follows every code change. Where: `.claude/skills/local-workflow/references/review-gate.md`. (2026-12-21)
- **run folder** — The folder holding one run's status, decisions, standing orders and, where there is one, the kickoff record. Where: described in `.claude/skills/local-workflow/references/playbooks/multi-phase.md`. (2026-12-21)
- **standing orders** — The user's instructions in force for a run, each one quoted and dated. Where: `.claude/skills/local-workflow/references/brief-contract.md`. (2026-12-21)
- **knowledge proposal** — A note update an agent suggests. It goes to an inbox, and the main thread applies, rejects or defers it. Where: `docs/agent-knowledge/PROPOSALS.md`, `.claude/skills/local-workflow/references/knowledge-proposals.md`. (2026-12-21)

## Engineering terms

- **subagent** — A separate AI helper the main thread starts for one task. It sees only its brief and reports back once. Here: `.claude/rules/agents-roster.md`. (2026-12-21)
- **skill** — A packaged set of instructions the assistant loads for a particular kind of task. Here: `.claude/skills/local-workflow/SKILL.md`. (2026-12-21)
- **glossary** — A list of terms with their meanings. Here: this folder and its index, `docs/agent-knowledge/glossary.md`. (2026-12-21)
- **acceptance criteria** — The observable results that must be true for a piece of work to count as done. Here: a section of every kickoff record, `.claude/skills/local-workflow/references/kickoff.md`. (2026-12-21)
- **scope** — What a piece of work includes, and what it leaves out. Here: a field of every brief, `.claude/skills/local-workflow/references/brief-contract.md`. (2026-12-21)
- **invariant** — A rule that must hold after every change, whatever else happens. Here: the kickoff record lists the ones a job touches, `.claude/skills/local-workflow/references/kickoff.md`. (2026-12-21)

## Easily confused

- **kickoff record** vs **brief** — The record is the request in exact terms, written once per run. A brief is the instruction sheet for one agent, and draws on the record. (2026-12-21)
- **reader** vs **writer** — A reader agent only looks and reports. A writer agent changes files, and only the ones its brief names. (2026-12-21)
