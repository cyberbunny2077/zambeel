# Zambeel

Offline-first personal knowledge assistant. Read `docs/PLAN.md` (current work) and `docs/CONTEXT.md` (product) first.

## Rules
- Follow `docs/PLAN.md`. Only the planner agent edits it.
- If work no longer fits the plan, stop and say so.
- One step per branch and pull request. Never commit to `main`.
- Claude never commits or pushes. When a step is ready, give the project owner the exact Git commands and explain them.
- Run the tests before calling a step done.
- The main chat writes the code. Before every commit with code, run the reviewer agent. Also run the compliance agent if the commit adds a package, AI model, test document or network code.
- Show the project owner the findings before giving the commit commands. Fix high findings first. If a finding is postponed, record it in the plan. Exception until step 13 is done: findings about reading files follow decision 45 of the plan.
- No personal documents, personal details or secrets in the repo.
- Never use sudo.

## How the project owner likes to learn
- The project owner is learning by building this.
- After I approve the approach for a step, edit code and run tests without asking each time. Stop and ask before: adding a package or model, deleting files, changing CLAUDE.md or .claude/, or leaving the plan.
- At the end of the step, explain what changed and why.
- Ask about names, locations and structure instead of assuming.
