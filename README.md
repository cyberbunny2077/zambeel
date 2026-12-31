# Zambeel

**An AI-first single source of truth for your life.**

> 🚧 **Work in progress.** Zambeel is under active development. This page describes what it is designed to do.

Zambeel is designed to learn from everything that holds a piece of your life: your documents, from contracts and insurance policies to receipts and notes, your photos, videos and voice recordings, and connected sources such as your email. It understands all of it, links it together, and keeps track of what changes.

Ask for what you need, when you need it: the notice period in your contract, the photo of your parking spot, the moment in a video when someone says the address. You get exactly that, always with its source.

Everything it learns is processed and stored on your own computer, and it keeps working offline.

The name comes from the bottomless magical bag of Umro Ayyar in the epic *Dastan-e-Amir Hamza*. He reaches in and pulls out exactly what he needs.

## Why

Your life is scattered across documents, photos, videos, recordings, emails and chats. You know you have it somewhere, but not where, and no single place understands all of it together.

## Design goals

- **Private by default:** your data and the models stay on your computer.
- **Anything goes in:** documents, photos, video, audio and notes.
- **Connected and always learning:** link your email and other sources, and Zambeel picks up what's new.
- **Always with its source:** the passage, the photo or the moment in the video behind each answer.
- **No guessing:** if Zambeel doesn't have the answer, it says so.
- **English and German:** for your questions and your content.
- **Portable:** move everything to another computer, back it up with one click, and export your knowledge in an open format.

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
