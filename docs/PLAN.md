# Zambeel: Build Plan

This is the working plan. `docs/CONTEXT.md` explains the product. If the two disagree about current work, this plan wins.

**Current status:** nothing is built yet. The next step is step 1.

Anything marked **(proposal)** was suggested by the planner and has not been decided by the project owner. The split into steps, their order and their checks are also proposals, except where section 2 decides them.

---

## 1. First milestone

Import a digital PDF (Portable Document Format) or DOCX (Microsoft Word) file, ask a question on the command line, and get a cited answer or "I don't know".

**It is done when** the 10-question check passes on the project owner's laptop with the real models:

- **6 answerable questions:** at least 5 get the correct answer with the right citation.
- **4 unanswerable questions:** all 4 are refused, which means "I don't know" in English, or its German equivalent when decision 17 calls for German.

**Not in this milestone:** labelled general knowledge, real documents, and everything in section 5.

---

## 2. Decisions

### Made by the project owner on 2026-12-22

| # | Decision | Reason |
|---|---|---|
| 1 | The first milestone is confirmed as written in `docs/CONTEXT.md`. Labelled general knowledge comes later. | Not stated. |
| 2 | The milestone is done when the 10-question check in section 1 passes. | Not stated. |
| 3 | Every citation stores the filename, exact passage and character offset, plus the page for PDFs and the section heading where available. | Not stated. Context: DOCX files store no fixed page numbers. |
| 4 | Test documents are invented: one PDF and one DOCX in German, and one of each in English. They are committed in `tests/fixtures`. | No real personal documents go in the repo. |
| 5 | Start with `qwen3-embedding:0.6b` on the CPU (Central Processing Unit). Compare it with `bge-m3` on the test documents before indexing much. | Changing the embedding model means re-embedding every document (`docs/CONTEXT.md`, section 9). |
| 6 | Start with `qwen3.5:9b` as the language model, set in configuration. | Changing it needs no re-indexing (`docs/CONTEXT.md`, section 9). |
| 7 | Tests on GitHub Actions use a fake model. The 10-question check runs on the project owner's laptop. | GitHub Actions must not need Ollama. |
| 8 | Only the first milestone is planned in detail. Each step fits in one pull request and teaches one main idea. | Not stated. |
| 9 | pypdfium2 replaces PyMuPDF as the PDF fallback. | PyMuPDF is under the AGPL (Affero General Public License) or a paid licence. |
| 10 | Step 5 starts with a short comparison of Docling and pypdfium2 plus python-docx. It covers extraction quality, install size, and offline use on Linux and Windows. The project owner chooses the parser from the results. | Not stated. |
| 11 | Each test document has at least 3 pages with similar-looking dates, amounts and clauses. 6 practice questions are added for tuning. The 10 final questions are used only for the final check. | Not stated. |
| 12 | A refusal is a separate status in the code, not detected from its wording. The language rule first recorded here is now decision 17. | Not stated. |
| 13 | Real documents stay out of Zambeel until wallet encryption is decided. | Not stated. Context: this milestone stores text unencrypted. |
| 14 | Of the 6 practice questions, 4 are answerable and 2 are unanswerable. | Not stated. |
| 15 | Every question group covers both German and English. | Not stated. |
| 16 | A question may be in one language while its answer is in a document in the other, in both directions. | Not stated. |
| 17 | English is the primary language. Answers and refusals are in German only when the question is in German or the user explicitly asks for German. | Not stated. |
| 18 | Audio import and video import are added to the later milestones. The first milestone does not change. | Not stated. |

### Carried over from `docs/CONTEXT.md`, section 8 (dated December 2026, no exact day)

| Decision | Reason given there |
|---|---|
| The Python core is built first, and the UI (User Interface) later. | None given. |
| The later UI is a Tauri 2 desktop app with a Svelte and TypeScript frontend, with the Python core running locally beside it. A CLI (Command-Line Interface) exists from the start. | The CLI is for testing. |
| Linux and Windows first, Mac later. Mobile is possible later. | None given. |
| Storage is SQLite with the sqlite-vec extension, behind a swappable interface. It replaces Qdrant. | No server or Docker, everything in one file, and close to the future wallet. |

This plan also uses uv and Ollama from section 9 of `docs/CONTEXT.md`. The parser is chosen in step 5.

---

## 3. Steps for the first milestone

A step is marked done only when there is evidence, such as a passing test run. Every step from 3 onwards must also pass on GitHub Actions.

### Step 1: Project setup

- **Status:** not started
- **Goal:** a Python package managed by uv, with a `zambeel` command that prints its version, a `.gitignore`, and the `docs/` folder committed.
- **Reason:** every later step needs a project that installs the same way on every machine.
- **Main idea:** reproducible environments. A lock file pins the exact version of every dependency.
- **Check:** in a fresh clone, `uv sync` and then `uv run zambeel --version` print the version.

### Step 2: Automated tests

- **Status:** not started
- **Goal:** pytest (proposal) is set up, with a first test for the version command.
- **Reason:** tests are the evidence that marks later steps as done.
- **Main idea:** an automated test states expected behaviour and fails when it breaks.
- **Check:** `uv run pytest` passes. Breaking the version output on purpose makes it fail.

### Step 3: GitHub Actions

- **Status:** not started
- **Goal:** the tests run on every pull request, on Linux and Windows.
- **Reason:** these are the first two platforms, and problems on one should show up early.
- **Main idea:** continuous integration. A clean machine checks every change.
- **Check:** a pull request shows passing runs on both systems, without Ollama.

### Step 4: Test documents and questions

- **Status:** not started
- **Goal:** the four invented documents, plus two separate question files: 6 practice questions (4 answerable, 2 unanswerable), and 10 final questions (6 answerable, 4 unanswerable). Each document has at least 3 pages with similar-looking dates, amounts and clauses. Every question group covers both German and English, and some answerable questions are in a different language from the document that answers them, in both directions. Each answerable question records its expected answer, filename and exact passage, with the passage in the document's original language.
- **Reason:** similar-looking details make search and answering prove themselves. Writing the answers before the system exists keeps the check honest.
- **Main idea:** ground truth, with separate practice and final sets. A system tuned on its final questions proves nothing.
- **Check:** a test confirms that all four files exist, the practice split is 4 and 2, the final split is 6 and 4, every group has both languages, cross-language questions exist in both directions, every answerable question has its expected fields, and no question is in both files. The project owner confirms the page counts, and that no document answers the unanswerable questions.
- **Proposal:** the groups are answerable and unanswerable questions, in each file. Each file has at least one answerable cross-language question in each direction.

### Step 5: Choose a parser, then read PDF and DOCX files

- **Status:** not started
- **Goal:** first compare Docling with pypdfium2 plus python-docx on the four test documents. After the project owner chooses, turn either format into one document object holding the filename, full text, pages (PDF only) and section headings where available.
- **Reason:** citations are only as good as the positions recorded here.
- **Main idea:** a common data model. Later code does not care which format a file had, or which parser read it.
- **Check, comparison:** a table shows extraction quality, install size including any downloaded models, and offline use on Linux and Windows. The project owner's choice is recorded in section 2 before the rest of the step is built.
- **Check, reading:** tests find every expected passage from step 4 in the extracted text, with the right page for PDFs.
- **Proposal:** judge extraction quality by reading order, whether the practice passages come out intact, page numbers, headings and tables.
- **Proposal:** measure character offsets in the extracted text that Zambeel stores, not in the original file.
- **Note:** finding the final passages in the text only validates the test data. It does not run the final questions.

### Step 6: Split text into chunks

- **Status:** not started
- **Goal:** split a document into overlapping chunks that keep their offset, page and heading.
- **Reason:** search works on small passages, and each one must be traceable to its source.
- **Main idea:** chunking is a trade-off. Small chunks are precise, and large ones keep context.
- **Check:** for every chunk, cutting the stored text at its offsets returns exactly the chunk text. Neighbouring chunks overlap, and no text is lost.

### Step 7: Store chunks and vectors

- **Status:** not started
- **Goal:** save documents, chunks and vectors in one SQLite file, behind a storage interface, with the sqlite-vec version pinned.
- **Reason:** knowledge must survive a restart, and storage must stay swappable.
- **Main idea:** an interface separates what storage does from how it does it.
- **Check:** with small handmade vectors, tests save data, reopen the file, and find the nearest chunk with its full citation data, on Linux and Windows.
- **Proposal:** record a schema version and the embedding model name and version from the start, because section 5 of `docs/CONTEXT.md` requires them for the wallet.

### Step 8: Create embeddings

- **Status:** not started
- **Goal:** an embedder interface with two versions: Ollama running `qwen3-embedding:0.6b` on the CPU, and a predictable fake for tests. The model name comes from configuration.
- **Reason:** GitHub Actions has no Ollama, and step 10 needs to swap models.
- **Main idea:** test doubles. A fake replaces a slow external service in tests.
- **Check:** tests pass with the fake. On the laptop, a separate test gets a real vector from Ollama, and Ollama shows the model running on the CPU.

### Step 9: The import command

- **Status:** not started
- **Goal:** `zambeel import <file>` reads, chunks, embeds and stores a document.
- **Reason:** this is the first half of the milestone.
- **Main idea:** a pipeline. Small tested parts combine into one useful action.
- **Check:** a test imports all four documents with the fake embedder. Importing a file twice creates no duplicates, and a failed import leaves nothing half-saved.

### Step 10: Search, and compare the embedding models

- **Status:** not started
- **Goal:** `zambeel search "<question>"` lists the closest chunks, including chunks in the other language. Use it to compare `qwen3-embedding:0.6b` with `bge-m3`.
- **Reason:** the language model cannot cite a passage that search did not find.
- **Main idea:** semantic search, measured. Test retrieval separately from answering.
- **Check:** a test covers the command with the fake embedder. On the laptop, a table shows for both models where the expected passage ranks for each answerable practice question, with same-language and cross-language questions shown separately. The project owner's choice is recorded in section 2.
- **Note:** use only the practice questions. The set is small, so a close result does not prove that one model is better.

### Step 11: Answer from the retrieved passages

- **Status:** not started
- **Goal:** `zambeel ask "<question>"` sends the question and the retrieved chunks to a language model behind an interface, and answers in the language set by decision 17, whatever language the passages are in. There is an Ollama version and a fake. The model name comes from configuration.
- **Reason:** this is the second half of the milestone.
- **Main idea:** RAG (Retrieval-Augmented Generation). The model answers from passages it is given, not from memory.
- **Check:** a test with the fake confirms that the prompt holds the question, the passages, and the instructions to use only those passages and to follow decision 17. On the laptop, `qwen3.5:9b` answers in the right language for an English question, a German question, a cross-language question in each direction, and an English question that explicitly asks for a German answer.
- **Note:** set the Ollama context window to 8K to 16K tokens, as section 9 of `docs/CONTEXT.md` advises.

### Step 12: Verified citations and refusals

- **Status:** not started
- **Goal:** every result has a status, answered or refused. An answer shows its citation, with the exact passage in the document's original language. A refusal says "I don't know" in the language set by decision 17.
- **Reason:** source traceability and abstention (declining to answer without support) are core requirements. Checking a status is reliable, and searching for a phrase is not.
- **Main idea:** never trust model output blindly. The model returns structured data, and code checks it.
- **Check:** tests with the fake cover a valid citation, an invented quote, a missing citation, and a model that declines. Only the first has the status answered. A cross-language answer keeps its passage in the original language. Refusals are tested for an English question, a German question, and an English question that explicitly asks for a German answer, and no code detects a refusal from its wording. On the laptop, the results for all 6 practice questions are recorded.
- **Proposal:** the model names the passage it used and quotes it. Code confirms that the quote is in that passage and fills in the filename, offset, page and heading itself. If the check fails, the status becomes refused. This proves that the quote exists, not that the answer is correct, which is why step 13 is needed.
- **Proposal:** do not translate the quoted passage in this milestone. The answer itself explains it in the answer's language.

### Step 13: The 10-question check

- **Status:** not started
- **Goal:** one command runs the 10 final questions with the real models and reports the result for each.
- **Reason:** this is the proof that the milestone is done.
- **Main idea:** end-to-end evaluation. Working parts do not guarantee a working whole.
- **Check:** on the laptop, at least 5 of 6 answerable questions are correct with the right citation, and all 4 others have the status refused. The result, model names and date are recorded here.
- **Before the run:** finish all tuning on the practice questions. Test the command itself with the fake model or the practice questions.
- **Proposal:** code checks the citations and the refused status, and the project owner judges whether each answer is correct. A citation is right when it names the expected file and contains the fact that answers the question.
- **Proposal:** record every run, including failures. If the check fails, reproduce the problem with new practice questions, fix it there, and then run the final check again. Change a final question only if it is wrong, and record why.

---

## 4. Open questions

None. Both earlier questions were closed on 2026-12-22:

- **Language of answers and refusals:** closed by decision 17, which refines decision 12.
- **Real documents before encryption:** closed by decision 13.

Two choices are scheduled inside steps: the parser (step 5) and the embedding model (step 10).

---

## 5. Later milestones

The order is not decided.

- **Labelled general knowledge:** add background from the model, clearly separated from cited facts.
- **Portable wallet:** decide encryption, schema versioning and export. Real documents wait for the encryption decision.
- **OCR (Optical Character Recognition):** read scanned documents.
- **Classification:** detect document types and organise folders automatically.
- **Model profiles:** switch between the standard and uncensored models.
- **Desktop app:** Tauri 2 with Svelte and TypeScript.
- **Images:** recognise objects and scenes, and organise albums.
- **Audio import:** import existing audio files as a source of knowledge, separate from speaking to Zambeel (see Voice).
- **Video import:** import existing video files as a source of knowledge.
- **Voice:** voice notes and spoken corrections.
- **Event-based knowledge:** facts and events that outlive their source files.
