# Zambeel

Offline-first personal knowledge assistant. Read `docs/PLAN.md` (current work) and `docs/CONTEXT.md` (product) first.

## Rules
- Follow `docs/PLAN.md`. Only the planner agent edits it.
- If work no longer fits the plan, stop and say so.
- One step per branch and pull request. Never commit to `main`.
- Claude never commits or pushes. When a step is ready, give the project owner the exact Git commands and explain them.
- Run the tests before calling a step done.
- No personal documents, personal details or secrets in the repo.
- Never use sudo.

## How the project owner likes to learn
- The project owner is learning by building this.
- Before each edit, or any command that changes something, explain what it does and why, then wait for approval. Reading files needs no approval.
- Ask about names, locations and structure instead of assuming.
