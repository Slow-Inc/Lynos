# Lynos — agent operating manual

Thai handwritten text generation on top of One-DM. Public repo: `Slow-Inc/Lynos`.

**North star:** the shortest path to readable Thai handwriting in the user's style, measured
(CER), never assumed. **Never commit handwriting, labels, outputs or weights** — the repo is public.

## `using-t4` is a standing default

Invoke `using-t4` at session start and **re-route at every phase boundary**: after writing code →
`simplify`; before merge → `code-review` + `scrutinize`; touched auth/secrets/untrusted input →
`security-review`; done → `verify`. A check at task start does not discharge a later trigger.

## Session-start read protocol

1. `Obsidian-Lynos/Home.md`, then only the notes the task touches.
2. `docs/OPEN-WORK-LEDGER.md`.
3. `gh issue view <n> --comments` for the item you pick up.

## Layout

| Path | Holds |
|---|---|
| `lynos/` | our library code |
| `scripts/` | numbered CLI entry points (thin wrappers over `lynos/`) |
| `tests/` | pytest |
| `third_party/One-DM/` | upstream at `dde2205`; keep edits small and traceable, never reformat |
| `configs/`, `assets/` | training configs, fonts |
| `data/`, `outputs/`, `model_zoo/` | local only, ignored |

## Commands

`uv sync` · `uv run pytest -q` · `uv run ruff check .` · `uv run ruff format --check .`

## Writing conventions

Chat in Thai. Issue, PRD and PR bodies are bilingual (English + a full Thai mirror); identifiers,
code, commit messages and comments are English.

## Developer notifications

Notify when a long task or TDD cycle finishes, when a decision is needed, or when an AFK batch ends.

## Delegation

`clink` is not configured on this machine (2026-12-20), so neither `clink-subagents` nor
`clink-masteragent` is wired as a default. Companion ecosystems (superpowers, matt pocock, 9arm)
are installed.

## Agent skills

### Issue tracker

GitHub Issues on `Slow-Inc/Lynos`. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical roles plus type and severity. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: glossary in `docs/agents/domain.md`, decisions in `docs/adr/`.
