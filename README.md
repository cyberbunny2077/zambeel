# Zambeel

**A personal portable knowledge wallet.** Zambeel is an offline-first assistant that answers questions about your own documents and shows the exact passage behind each answer.

> 🚧 **Work in progress.** Zambeel is under active development. This page describes what it is designed to do.

## Why

Contracts, insurance policies and receipts are saved but hard to use. A file manager can find a file, but it can't tell you your notice period.

The name comes from the bottomless magical bag of Umro Ayyar in the epic *Dastan-e-Amir Hamza*.

## Design goals

- **Private by default:** documents and models stay on your computer.
- **Cited answers:** every fact about you points to its source passage.
- **No guessing:** if your documents don't contain the answer, Zambeel says so.
- **English and German:** for both questions and documents.
- **Portable:** your knowledge lives in one file that you can take with you.

## Technology

| Part | Choice |
|---|---|
| Core | Python 3.13, uv |
| Tests and continuous integration | pytest, GitHub Actions |
| Local models | Ollama |
| Storage and vector search | SQLite with sqlite-vec |
| Desktop app | Tauri 2, Svelte, TypeScript |

## How it is built

I build Zambeel in small steps, each with its own pull request and a check that must pass. I use Claude Code with custom planner, reviewer and compliance agents, which are in `.claude/agents/`.

- [Build plan](docs/PLAN.md)
- [Product concept](docs/CONTEXT.md)
