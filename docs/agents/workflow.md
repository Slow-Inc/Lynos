# Agent workflow

1. `/grill-me` → `/grill-with-docs` (developer-invoked)
2. Survey every change site
3. `/to-prd` → `/to-issues` on `Slow-Inc/Lynos`
4. `/tdd`

Never open a PR without a referenced issue.

| Trigger | Skill |
|---|---|
| Bug or stack trace | `/debug-mantra`, then `/post-mortem` |
| After writing code | `/simplify` |
| Before merge | `/code-review` + `/scrutinize` |
| Untrusted input, secrets | `/security-review` |
| Done | `/verify` |

**Verify:** `uv run pytest -q`; for anything that renders, also open the image and look at it.
