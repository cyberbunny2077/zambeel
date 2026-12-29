# Zambeel: Build Plan

This is the working plan. `docs/CONTEXT.md` explains the product. If the two disagree about current work, this plan wins.

**Current status:** steps 1 to 8 are done. Step 8b is in progress.

Anything marked **(proposal)** was suggested by the planner and has not been decided by the project owner. The split into steps, their order and their checks are also proposals, except where section 2 decides them.

---

## 1. First milestone

Import a digital PDF (Portable Document Format) or DOCX (Microsoft Word) file, ask a question on the command line, and get a cited answer or "I don't know".

**It is done when** the 10-question check passes on the project owner's laptop with the real models:

- **6 answerable questions:** at least 5 get the correct answer with the right citation.
- **4 unanswerable questions:** all 4 are refused, which means "I don't know" in English, or its German equivalent when decision 17 calls for German.

**Not in this milestone:** labelled general knowledge, real documents, and everything in sections 5 and 6.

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

### Made by the project owner on 2026-12-24

| # | Decision | Reason |
|---|---|---|
| 19 | The branch for step 1 is `step-1-project-setup`. | Not stated. |
| 20 | The project uses Python 3.13, managed with uv. | Not stated. |
| 21 | The code lives in `src/zambeel/`. | Not stated. |
| 22 | The command line uses argparse, which is part of Python's standard library. | Not stated. |
| 23 | The first version number is 0.1.0. | Not stated. |
| 24 | These are added to the later milestones in section 5: the inbox folder, document assistance (tasks, reminders and next steps), adding files in the chat, internet search with permission, testing a local model for coding, a swappable language model that also works without a graphics card, a local or online setup, mobile, and more languages. The first milestone does not change. | Not stated. |
| 25 | The later desktop app follows the design in section 6. | Not stated. |

### Made by the project owner on 2026-12-25

| # | Decision | Reason |
|---|---|---|
| 26 | The test data of step 4 is checked once, without a committed test. | Not stated. |
| 27 | PDF files are read with pypdfium2 and DOCX files with python-docx, not Docling. | Not stated. Context: in the step 5 comparison, only these two reproduced the text of all four test documents exactly and in order. |
| 28 | Zambeel should later read all the most common document formats, not only PDF and DOCX, and not only PowerPoint, Excel and EPUB (Electronic Publication, an e-book format). The first milestone does not change: step 5 stays PDF and DOCX only. | Not stated. |

### Made by the project owner on 2026-12-27

| # | Decision | Reason |
|---|---|---|
| 29 | Original pictures are stored separately from the wallet. The wallet stores only information, plus a link to the original file, document or picture. If that link is lost, Zambeel searches other possible sources, or asks the user to point to the new location. The first milestone does not change. | Not stated. |
| 30 | Chunks have up to 800 characters, with about 150 repeated in the next chunk. Cuts are made at the end of a line or between words. | Not stated. Context: clauses in the test documents are typically 340 to 400 characters long, and the longest is 881. These are starting values, to be adjusted after search is tested in step 10. |
| 31 | A pull request is merged as soon as its tests pass on both systems. The next step's branch starts by marking the previous step as done in this plan. | Not stated. Context: the plan on `main` is therefore one step behind. |
| 32 | Each document's full text is stored once, with its page starts and headings. A chunk stores only its start and end in that text. | The project owner was concerned about size for very large collections. This avoids storing overlapping text twice, and citations work without the original file. |
| 33 | The database file records its schema version, and the embedding model's name and version. Zambeel refuses to mix vectors from different models. | Not stated. Context: vectors from different models cannot be compared. |
| 34 | sqlite-vec is pinned to exactly 0.1.9. | Not stated. Context: it has not reached version 1, so an update could change how it works. |

### Made by the project owner on 2026-12-28

| # | Decision | Reason |
|---|---|---|
| 35 | Zambeel talks to Ollama with Python's standard library. | Not stated. Context: only one kind of request is needed, so no extra package. The official `ollama` package can be reconsidered in step 11. |
| 36 | Settings are in a TOML (Tom's Obvious Minimal Language) file: `~/.config/zambeel/config.toml` on Linux, and `%APPDATA%\zambeel\config.toml` on Windows. Without a file, defaults apply. | Not stated. |
| 37 | Texts that are too long for the embedding model cause an error and are never cut silently. | Not stated. Context: Ollama cuts them by default. |
| 38 | Two practice questions about exact details (such as "§ 8"), one German and one English, are added before step 10. Claude drafts them and the project owner reviews them. Both are answerable, which makes 6 answerable and 2 unanswerable practice questions. The final questions do not change. This changes decisions 11 and 14 (6 practice questions, 4 of them answerable). | Not stated. |
| 39 | The main chat writes the code, without a builder agent. The reviewer agent runs before every commit with code. The compliance agent also runs when a commit adds a package, AI (Artificial Intelligence) model, test document or network code. Findings are shown to the project owner before the commit. High findings are fixed first, and postponed ones are recorded in this plan. | This saves tokens, while the code is still checked by an agent that did not write it. |
| 40 | A new step 8b, "Read files safely and completely", comes before step 9. | The review of steps 5 to 8 found that some DOCX text is silently lost. |
| 41 | Zambeel refuses embedding models that Ollama runs on other servers, and does not use proxies or redirects to reach Ollama. | Text must not leave the computer. |

### Made by the project owner on 2026-12-29

| # | Decision | Reason |
|---|---|---|
| 42 | Step 8b stays one pull request. | Speed up the work. |
| 43 | In Word files, tracked changes are read as if accepted, with a warning. Footnotes, endnotes and text boxes are read, and each different header and footer once. | Not stated. |
| 44 | Unreadable characters are never dropped silently. Each group is marked with � (U+FFFD), with a warning, and OCR (Optical Character Recognition) recovers the meaning later. | They may have a meaning, and the context must not be lost. |
| 45 | The limits are 500 MB (megabytes) per file, 1 GB (gigabyte) unpacked for a Word file, of which 50 MB for everything except pictures, and 5,000 pages per PDF. A file over a limit is refused, never cut. The limits do not apply to Excel, which gets its own. | Not stated. Context: 48 MB of Word text needed 861 MB of memory. |
| 46 | Before every fix, Claude explains the options and asks the project owner. | The most convenient fix is not always the right one. |
| 47 | The language model may guess an unreadable part (�), but must clearly say that it is a guess and give its reasoning. | Not stated. |
| 48 | Letters formatted in an old symbol font in Word files are handled in step 8b. Common symbols are translated, and the others are marked with �, with a warning. | Not stated. |
| 49 | Automatic numbers in Word files are read before the import command, in a new step 8c. | Every import is complete from the start. |
| 50 | For an unreadable place in a Word file, an answer names the filename and the section heading. | Not stated. Context: Word files have no page numbers (decision 3). |
| 51 | If the fact that was asked for is itself unreadable, the result has a third status, such as "unreadable", neither answered nor refused. Zambeel says that the fact is unreadable, shows the passage, and adds a labelled guess only if other text supports it. The quoted passage keeps its �, the guess is shown separately from the cited facts, and a guess is never stored as a fact. This limits decision 47. | Always refusing hides that the right place was found, and a normal answer can make a guess look like a fact. |
| 52 | Symbol fonts in PDFs are handled like in Word files, in step 8b: common symbols are translated, and the others are marked with �, with a warning. | Not stated. Context: an empty box in Wingdings was read as the letter "o". |
| 53 | The third status of decision 51 is called "unreadable". | Not stated. |
| 54 | If PDFium (the library behind pypdfium2) drops a symbol that stands alone in a symbol font that the PDF does not include, Zambeel puts � in its place, with a warning, in step 8b. | Not stated. Context: a box in front of "Pets allowed" disappeared without a sign. |
| 55 | A symbol is marked with � instead of translated when its meaning is not certain: if PDFium does not know it and the PDF includes the font, or if PDFium may have confused it with a normal sign. For SymbolMT in PDFs, this is only partly met until decision 59 is carried out. | A false ticked box is worse than a mark. |
| 56 | A mark is placed next to the closest text on its line, and a line with only � is never a heading. An invisible space in a symbol font may get an unnecessary mark. | Not stated for the first two rules. For the third: nothing is lost this way. |
| 57 | There are limits against files that would take very long: 1,000 dropped symbols per PDF page, and 50 styles based on each other in Word files, with a warning above that. Above the first limit, the page gets a single � and the page warning. Above the second, the remaining styles are ignored, with a warning. | Such files would take very long. |
| 58 | The two silent losses in the OCR entry of section 5 (a missing character in a normal font, and the euro sign in SymbolMT) must be solved before real documents are allowed. | Not stated. |
| 59 | Before real documents are allowed, a separate step uses pypdf (a pure Python PDF library, BSD-3-Clause) to find out whether a PDF states the meaning of its symbols, and which character numbering its font uses. Then only uncertain signs are marked with �. Until then, only the test documents are used, and none of them uses the font SymbolMT. pypdf is chosen but untested, and adding it needs the compliance agent. This completes decision 55 for SymbolMT, and solves the euro sign of decision 58. | PDFium returns a sign, but does not say whether the PDF stated it or PDFium guessed it. Context: an attempt to mark eight uncertain SymbolMT signs now was undone, because it also marked correct bullets and signs in normal PDFs. |
| 60 | The part of OCR that finds missing characters in normal fonts comes before real documents are allowed. The order of the other later milestones, including the rest of OCR, stays undecided. | Decision 58 requires this loss to be solved before real documents, and OCR is the planned solution. |
| 61 | The tests for unusual files hide the installed fonts. One extra test, only on Windows, reads the box with the real font. | Both systems then check the same case. |
| 62 | In PDFs, a space in a symbol font of which PDFium gives only the number (32) stays marked with � until the pypdf step (decision 59), which should read it as a space where that is certain. This fits decisions 44 and 56. | A PDF can use number 32 for another symbol, and a test showed that reading it as a space lost that symbol without a warning. |
| 63 | In Word files, U+F020 in a symbol font is read as a space. | Not stated. |
| 64 | If conflicts remain after testing with pypdf, Zambeel uses the most expected reading, which it infers itself. How this fits decisions 44, 47, 51 and 55 is open (section 4, question 9). | In the project owner's words: "If we still face conflicts, then we go with what is most expected. We will let Zambeel infer that, it should be smart enough." |

### Carried over from `docs/CONTEXT.md`, section 8 (dated December 2026, no exact day)

| Decision | Reason given there |
|---|---|
| The Python core is built first, and the UI (User Interface) later. | None given. |
| The later UI is a Tauri 2 desktop app with a Svelte and TypeScript frontend, with the Python core running locally beside it. A CLI (Command-Line Interface) exists from the start. | The CLI is for testing. |
| Linux and Windows first, Mac later. Mobile is possible later. | None given. |
| Storage is SQLite with the sqlite-vec extension, behind a swappable interface. It replaces Qdrant. | No server or Docker, everything in one file, and close to the future wallet. |

This plan also uses uv and Ollama from section 9 of `docs/CONTEXT.md`. The parsers were chosen in step 5 (decision 27).

---

## 3. Steps for the first milestone

A step is marked done only when there is evidence, such as a passing test run. Every step from 3 onwards must also pass on GitHub Actions.

### Step 1: Project setup

- **Status:** done on 2026-12-24. Evidence: in a fresh clone, `uv sync` and then `uv run zambeel --version` printed `zambeel 0.1.0`, as reported by the project owner.
- **Goal:** a Python package managed by uv, with a `zambeel` command that prints its version, a `.gitignore`, and the `docs/` folder committed.
- **Reason:** every later step needs a project that installs the same way on every machine.
- **Main idea:** reproducible environments. A lock file pins the exact version of every dependency.
- **Check:** in a fresh clone, `uv sync` and then `uv run zambeel --version` print the version.
- **Note:** decisions 19 to 23 set the branch name, Python version, code folder, command-line library and version number.

### Step 2: Automated tests

- **Status:** done on 2026-12-24. Evidence: `uv run pytest` passed, failed when the version output was broken on purpose, and passed again after the break was undone, as reported by the project owner.
- **Goal:** pytest (proposal) is set up, with a first test for the version command.
- **Reason:** tests are the evidence that marks later steps as done.
- **Main idea:** an automated test states expected behaviour and fails when it breaks.
- **Check:** `uv run pytest` passes. Breaking the version output on purpose makes it fail.

### Step 3: GitHub Actions

- **Status:** done on 2026-12-25. Evidence: the step 3 pull request showed passing runs on Linux and Windows, without Ollama, as reported by the project owner.
- **Goal:** the tests run on every pull request, on Linux and Windows.
- **Reason:** these are the first two platforms, and problems on one should show up early.
- **Main idea:** continuous integration. A clean machine checks every change.
- **Check:** a pull request shows passing runs on both systems, without Ollama.

### Step 4: Test documents and questions

- **Status:** done on 2026-12-25. Evidence: a one-time scripted check by Claude, not a committed test, confirmed that all four documents exist, the splits are 4 and 2 (practice) and 6 and 4 (final), every group has both languages, cross-language questions exist in both directions in each file, every answerable question has its expected fields, no question is in both files, and every expected passage appears exactly once in its document's HTML source. Each document has 3 pages when rendered with LibreOffice.
- **Goal:** the four invented documents, plus two separate question files: 6 practice questions (4 answerable, 2 unanswerable), and 10 final questions (6 answerable, 4 unanswerable). Each document has at least 3 pages with similar-looking dates, amounts and clauses. Every question group covers both German and English, and some answerable questions are in a different language from the document that answers them, in both directions. Each answerable question records its expected answer, filename and exact passage, with the passage in the document's original language.
- **Reason:** similar-looking details make search and answering prove themselves. Writing the answers before the system exists keeps the check honest.
- **Main idea:** ground truth, with separate practice and final sets. A system tuned on its final questions proves nothing.
- **Check:** a one-time check is enough, without a committed test, by decision of the project owner on 2026-12-25. It confirms that all four files exist, the practice split is 4 and 2, the final split is 6 and 4, every group has both languages, cross-language questions exist in both directions, every answerable question has its expected fields, and no question is in both files. The project owner confirms the page counts, and that no document answers the unanswerable questions.
- **Proposal:** the groups are answerable and unanswerable questions, in each file. Each file has at least one answerable cross-language question in each direction.

### Step 5: Choose a parser, then read PDF and DOCX files

- **Status:** done on 2026-12-27. Evidence: pull request #9 is merged. In its GitHub Actions run 52051501287, all 13 tests passed on Linux and on Windows. They include the 10 expected passages from step 4, each found with the right heading, and with the right page for PDFs. The project owner accepted the passing Windows run as proof for Windows. It is not an offline test, because GitHub's machines are online.
- **Goal:** first compare Docling with pypdfium2 plus python-docx on the four test documents. After the project owner chooses, turn either format into one document object holding the filename, full text, pages (PDF only) and section headings where available.
- **Reason:** citations are only as good as the positions recorded here.
- **Main idea:** a common data model. Later code does not care which format a file had, or which parser read it.
- **Check, comparison:** a table shows extraction quality, install size including any downloaded models, and offline use on Linux and Windows. The project owner's choice is recorded in section 2 before the rest of the step is built.
- **Result, comparison:** two independent checks, by Claude and the tester agent, on Linux, with Docling 2.159.2 without OCR, pypdfium2 5.16.0 and python-docx 1.2.0.

  | | Docling | pypdfium2 plus python-docx |
  |---|---|---|
  | PDF text and order | Misplaced tables in both PDFs, one missed heading, and mixed or split clauses | Identical to the source |
  | DOCX text and order | Correct | Correct |
  | PDF headings | 29 of 30 | 30 of 30 with a font-size rule |
  | PDF tables | Keeps columns | One line per row, columns lost |
  | DOCX tables | Keeps rows and columns | Keeps rows and columns |
  | Installed size | About 1.6 GB plus 669 MB of downloaded models (506 MB are enough) | About 25 MB together |
  | Offline | Works on Linux. Windows packages are available, but not run on Windows. | Works on Linux. Windows packages are available, but not run on Windows. |

- **Check, reading:** tests find every expected passage from step 4 in the extracted text, with the right page for PDFs.
- **Proposal:** judge extraction quality by reading order, whether the practice passages come out intact, page numbers, headings and tables.
- **Proposal:** measure character offsets in the extracted text that Zambeel stores, not in the original file.
- **Note:** finding the final passages in the text only validates the test data. It does not run the final questions.

### Step 6: Split text into chunks

- **Status:** done on 2026-12-27. Evidence: pull request #10 is merged. In its GitHub Actions run 52160388384, all 25 tests passed on Linux and on Windows. They include checks on all four test documents that each chunk matches the stored text at its offsets, that neighbouring chunks overlap, and that no text is lost.
- **Goal:** split a document into overlapping chunks that keep their offset, page and heading.
- **Reason:** search works on small passages, and each one must be traceable to its source.
- **Main idea:** chunking is a trade-off. Small chunks are precise, and large ones keep context.
- **Check:** for every chunk, cutting the stored text at its offsets returns exactly the chunk text. Neighbouring chunks overlap, and no text is lost.

### Step 7: Store chunks and vectors

- **Status:** done on 2026-12-28. Evidence: pull request #11 is merged. In its GitHub Actions run 52194767953, all 34 tests passed on Linux and on Windows. They include saving to a file, reopening it, and finding the nearest chunk with the document's full text, page starts and headings unchanged.
- **Goal:** save documents, chunks and vectors in one SQLite file, behind a storage interface, with the sqlite-vec version pinned (decision 34). Each document's full text is stored once, with its page starts and headings, and a chunk stores only its start and end in that text (decision 32).
- **Reason:** knowledge must survive a restart, and storage must stay swappable.
- **Main idea:** an interface separates what storage does from how it does it.
- **Check:** with small handmade vectors, tests save data, reopen the file, and find the nearest chunk with its full citation data, on Linux and Windows. The full text, page starts and headings are still there after reopening the file.
- **Decided:** the file records its schema version, and the embedding model's name and version. Zambeel refuses to mix vectors from different models (decision 33).
- **Note:** vectors take more space than text, and sqlite-vec by default compares a question with every stored vector. Very large collections (hundreds of thousands of documents) may later need smaller vectors, or another storage behind the interface.

### Step 8: Create embeddings

- **Status:** done on 2026-12-28. Evidence: pull request #12 is merged. In its GitHub Actions run 52230133236, 57 tests passed on Linux and on Windows, without Ollama. On the laptop, the separate real-model test passed: the vectors have 1,024 numbers, a question about a dog is closer to an English and a German sentence about pets than to one about rent, and Ollama used no graphics memory.
- **Goal:** an embedder interface with two versions: Ollama running `qwen3-embedding:0.6b` on the CPU, and a predictable fake for tests. The model name comes from configuration.
- **Reason:** GitHub Actions has no Ollama, and step 10 needs to swap models.
- **Main idea:** test doubles. A fake replaces a slow external service in tests.
- **Check:** tests pass with the fake. On the laptop, a separate test gets a real vector from Ollama, and Ollama shows the model running on the CPU. Tests also cover the settings file and its defaults (decision 36), texts that are too long (decision 37), and the refusal of models on other servers, proxies and redirects (decision 41).

### Step 8b: Read files safely and completely

It is named 8b so that the later step numbers stay valid (decision 40).

- **Status:** in progress
- **Goal:** fix the findings below in the PDF and DOCX readers of step 5.
- **Reason:** text that is lost silently can never be found or cited, and a damaged or harmful file must not crash Zambeel.
- **Main idea:** never trust input files, and never lose text silently.
- **Findings, tested** (reproduced by the main chat):
  - DOCX tracked insertions, content controls and tables inside table cells are silently lost. Tracked changes are read as if accepted, with a warning (decision 43).
  - Merged DOCX cells are repeated, and 1,500 vertically merged rows crash with a `RecursionError`.
  - Damaged files give unclear errors. For example, a damaged DOCX is reported as "not found".
- **Findings, reported** (by the reviewer agent, to be reproduced with a test before fixing):
  - DOCX headers, footers, footnotes, endnotes and text boxes are not read. Read them (decision 43).
  - Unreadable characters must be marked with �, with a warning (decision 44).
  - Letters formatted in an old symbol font in Word files and PDFs are read as normal letters, without a warning. For example, an empty box in Wingdings was read as the letter "o". Translate common symbols, and mark the others with �, with a warning (decisions 48 and 52).
  - PDFium drops a symbol that stands alone in a symbol font that the PDF does not include. For example, a box in front of "Pets allowed" disappeared without a sign. Put � in its place, with a warning (decision 54).
  - Small files can use up the memory, such as a ZIP bomb (a small file that unpacks to a huge size) or a huge `gridSpan` (the number of columns a DOCX cell covers). Refuse files over the limits of decision 45.
  - Password-protected files, and DOCX files without a default paragraph style, are not handled properly.
  - Scanned pages in an otherwise digital PDF are skipped without a warning.
  - PDF heading detection may use a wrong character index after some special characters.
- **Check:** each finding and each limit of decision 45 has a small invented file or a test, and the existing passage tests still pass, on Linux and Windows.
- **Before the commit:** the reviewer agent runs a third time, on the final code.
- **Windows result:** in GitHub Actions run 52431662431 (commit e735f5e), Linux passed. On Windows, 181 tests passed and 18 failed:
  - 16 failed because Windows has the font Wingdings, so the ticked box was read correctly (☑) where the tests expected �.
  - 2 failed because a normal space in Wingdings became �. The likely cause, not confirmed, is that PDFium gives only its number there.
  - The fix (decisions 61 to 63) is written, but not yet committed or run on Windows.

### Step 8c: Read automatic numbers in Word files

It comes before step 9, so that every import is complete from the start (decision 49).

- **Status:** not started
- **Goal:** the DOCX reader adds the numbers that Word creates itself to the extracted text.
- **Reason:** Word can create clause numbers itself, and the reader only warns that they are missing. In both DOCX test documents, the numbers of the clauses below the section headings are missing, such as the second clause of section 9. "§ 8" is not an example: it is typed text in a PDF and is already read. Decision 38 asks questions about exact details.
- **Main idea:** a file can store a rule instead of the text that a person sees.
- **Check:** the clause numbers of both DOCX test documents are in the extracted text and match the HTML sources, and the existing passage tests still pass.
- **Note:** in the HTML sources of both documents, the section numbers (such as "10 Cancellation") are typed text and are already read. The numbers of the clauses below them come from numbered lists (`<ol>`, some with a `start` value), so the check must work them out from those lists.

### Step 9: The import command

- **Status:** not started
- **Goal:** `zambeel import <file>` reads, chunks, embeds and stores a document.
- **Reason:** this is the first half of the milestone.
- **Main idea:** a pipeline. Small tested parts combine into one useful action.
- **Check:** a test imports all four documents with the fake embedder. Importing a file twice creates no duplicates, and a failed import leaves nothing half-saved.
- **Also needed (from the review on 2026-12-28):**
  - The database file and its folder have private permissions.
  - A file that is not a Zambeel database gives a clear error.
  - Filenames that are not valid text are handled.
  - The database stays out of Git.
  - Control characters are removed from untrusted text before it is printed.
  - The warnings of an imported document are printed, because storage does not save them.
- **Proposal:** each of these points gets its own test, except the Git rule, which is checked once with `git check-ignore`.

### Step 10: Search, and compare the embedding models

- **Status:** not started
- **Goal:** `zambeel search "<question>"` lists the closest chunks, including chunks in the other language. Use it to compare `qwen3-embedding:0.6b` with `bge-m3`.
- **Reason:** the language model cannot cite a passage that search did not find.
- **Main idea:** semantic search, measured. Test retrieval separately from answering.
- **Check:** a test covers the command with the fake embedder. On the laptop, a table shows for both models where the expected passage ranks for each answerable practice question, with same-language and cross-language questions shown separately. The project owner's choice is recorded in section 2.
- **Before this step:** add the two practice questions about exact details (decision 38). Both are answerable, which makes 8 practice questions: 6 answerable and 2 unanswerable.
- **Before comparing the models:** decide whether to put an instruction before each question, as Qwen3-Embedding recommends.
- **Note:** search loads the whole document for every match, which may need improving.
- **Note:** use only the practice questions. The set is small, so a close result does not prove that one model is better.
- **Option to consider, not a decision to build it (approved by the project owner on 2026-12-28):** hybrid search, which combines vector search with keyword search through FTS5 (SQLite's built-in full-text search) in the same database file. Consider it only if this step's measurements on the practice questions show that vector search misses exact details such as "§ 8" or a contract number. Its cost is a larger file and code to combine two result lists.

### Step 11: Answer from the retrieved passages

- **Status:** not started
- **Goal:** `zambeel ask "<question>"` sends the question and the retrieved chunks to a language model behind an interface, and answers in the language set by decision 17, whatever language the passages are in. There is an Ollama version and a fake. The model name comes from configuration.
- **Reason:** this is the second half of the milestone.
- **Main idea:** RAG (Retrieval-Augmented Generation). The model answers from passages it is given, not from memory.
- **Check:** a test with the fake confirms that the prompt holds the question, the passages, and the instructions to use only those passages and to follow decision 17. It also confirms that the prompt contains the rule about unreadable characters (decisions 47 and 51). On the laptop, `qwen3.5:9b` answers in the right language for an English question, a German question, a cross-language question in each direction, and an English question that explicitly asks for a German answer.
- **Note:** set the Ollama context window to 8K to 16K tokens, as section 9 of `docs/CONTEXT.md` advises.
- **Safety:** documents can contain hidden instructions (prompt injection). Passages are therefore clearly marked as data, and the model gets no tools or network access. Decision 41 applies to the language model too. Hidden Word text is read like normal text, so it can contain hidden instructions.
- **Unreadable characters:** the model is told that � means unreadable (decision 44). It may guess the missing part only if other text supports the guess, and must clearly say that it is a guess and give its reasoning (decisions 47 and 51). If the fact that was asked for is itself unreadable, it reports the status "unreadable" instead of answering or declining (decision 53).
- **Also needed (from the compliance check):** refuse any Ollama address that is not on this computer, for the embedding model and the language model.

### Step 12: Verified citations and refusals

- **Status:** not started
- **Goal:** every result has a status: answered, refused or unreadable (decisions 51 and 53). An answer shows its citation, with the exact passage in the document's original language. An unreadable result says that the fact is unreadable, shows the passage with its citation, and adds a labelled guess only if other text supports it. A refusal says "I don't know" in the language set by decision 17.
- **Reason:** source traceability and abstention (declining to answer without support) are core requirements. Checking a status is reliable, and searching for a phrase is not.
- **Main idea:** never trust model output blindly. The model returns structured data, and code checks it.
- **Check:** tests with the fake cover a valid citation, an invented quote, a missing citation, and a model that declines. Only the first has the status answered, and the others are refused. Two more tests cover a fact that is itself unreadable, with and without other text that supports a guess. Both have the status unreadable, the quoted passage keeps its �, and only the first shows a guess, labelled and separate from the cited facts. A cross-language answer keeps its passage in the original language. When a quote starts after a page or heading change inside its chunk, the citation still shows the right page and heading. Refusals are tested for an English question, a German question, and an English question that explicitly asks for a German answer, and no code detects a refusal from its wording. On the laptop, the results for all 8 practice questions are recorded.
- **Required:** the filename, page and position in a citation come only from storage, never from the model.
- **Required:** if a quoted passage contains �, the answer says so and names the place: the page for a PDF, or the filename and section heading for a Word file (decision 50).
- **Required:** the quoted passage keeps its �, the guess is shown separately from the cited facts, and a guess is never stored as a fact (decision 51).
- **Also check:** headings inside table cells or text boxes can lead to a wrong heading in a citation.
- **Proposal:** the model names the passage it used and quotes it. Code confirms that the quote is in that passage and looks up the rest of the citation. If the check fails, the status becomes refused. This proves that the quote exists, not that the answer is correct, which is why step 13 is needed.
- **Proposal:** do not translate the quoted passage in this milestone. The answer itself explains it in the answer's language.
- **Note:** a chunk stores only the page and heading where it starts. A citation must therefore look up the page and heading at the quote's exact position in the document.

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

None of these blocks step 1 or the first milestone. The project owner will answer them later.

1. If an original file is deleted, should the source viewer show the stored passage instead? Decision 29 is related, but does not answer this.
2. Where should tasks and reminders appear in the app?
3. Who would run the online server: each user, or a service the project owner provides?
4. After going online, do the local and online copies stay in sync, or does the online one take over?
5. Is internet permission asked for each search, or set once in Settings?
6. Decision 17 allows answers only in English or German. Once more languages are supported, should a question in another language, such as French, be answered in that language?
7. Where do the original pictures live (decision 29)? The project owner has two ideas: connect to the user's existing photo libraries and albums, or use the main Zambeel folder, where pictures go from the inbox to Photos, and then into folders or albums by identified content.
8. How will the finished app get its model runtime and models? Today Ollama is a separate install (`docs/CONTEXT.md`, section 9), and `qwen3.5:9b` (about 6.6 GB) and `qwen3-embedding:0.6b` (0.6 to 1.5 GB) are downloaded through it. The optional reranker would run from Python with Hugging Face Transformers, not Ollama. No step covers installers or packaging yet. In options 1 and 2, the models must be downloaded once while online before Zambeel works offline. The options are:
   - **Option 1:** keep Ollama as a prerequisite. The app checks for it and explains how to install it. This is the current assumption.
   - **Option 2:** bundle Ollama with the app, and download the models on first run. This needs the internet once, and a binary for each platform.
   - **Option 3:** bundle everything, including the models. The installer would be well over 7 GB.
   - **(proposal, from Claude)** Option 1 for the first milestone. Decide on packaging when the desktop app step is planned.
   - **Before distributing an app:** check the licences of bundled parts. The compliance check found that lxml (used by python-docx) contains two files without a licence, and that its binary packages include a library under LGPL (Lesser General Public License).
9. If Zambeel infers the most expected reading of a sign (decision 64), does that sign stay visible as a guess, for example with a warning? Decisions 44, 47, 51 and 55 ask for marks when a sign is uncertain, and for labelled guesses that are never stored as facts. To be answered in the pypdf step (decision 59).

Two earlier questions were closed on 2026-12-22:

- **Language of answers and refusals:** closed by decision 17, which refines decision 12.
- **Real documents before encryption:** closed by decision 13.

One choice is scheduled inside a step: the embedding model (step 10).

---

## 5. Later milestones

The order is not decided, except that everything in the first entry, including one part of OCR (decision 60), comes before real documents are allowed.

- **Before real documents are allowed:** parse PDFs and Word files in a separate process with time and memory limits. This comes in addition to the encryption decision (decision 13). Also needed:
  - Limit the total extracted text.
  - Read notes placed on PDF pages, PDF form fields, and Word comments, which now only cause a warning.
  - Build the part of OCR that finds missing characters in normal fonts, listed under OCR in this section (decisions 58 and 60).
  - In a separate step, use pypdf to mark only the uncertain signs in PDFs (decision 59, which completes decision 55). Known mix-ups in the font SymbolMT, when the PDF does not state its symbols:
    - **Usual Windows numbering (WinAnsi):** € is read as a space (decision 58), and ↑ as a minus sign.
    - **Old Apple numbering (MacRoman):** many signs are read as other signs without a warning, for example ≠ as π, ÷ as ∏, and ⇒ as "φι". 13 were found that the undone fix did not cover. The signs that it covered (€ ∞ → × • √ ∑ °) can be mixed up too.
    - **The opposite also happens:** when a PDF does state its signs in SymbolMT, × (U+00D7), ÷, ¬ and © are marked with �, although they are certain. ® (U+00AE) is read as →, and a middle dot · (U+00B7) as •, both without a warning. •, °, ±, € and ≤ are read correctly.
    - **Also test:** the space with number 32 in a symbol font (decision 62).
    - **Also answer:** whether an inferred sign stays visible as a guess (decision 64, and question 9 in section 4).
- **Labelled general knowledge:** add background from the model, clearly separated from cited facts. Without an internet search, Zambeel says that this knowledge may be outdated.
- **Internet search:** search the internet only with the user's permission.
- **Portable wallet:** decide encryption, schema versioning and export. Real documents wait for the encryption decision. The wallet stores only information, plus a link to each original. If a link is lost, Zambeel searches other possible sources or asks the user (decision 29).
  - **(proposal, from Claude)** Store a fingerprint (hash) of each original's content, so that a moved or renamed file can be recognised. An edited file has a different fingerprint, so then the user is asked.
  - A wallet file received from someone else is untrusted, and is checked before use.
  - Deleted text must really be removed from the file.
- **More file formats:** read all the most common document formats (decision 28). The project owner named EPUB (e-books), Excel and PowerPoint as examples. The exact list of formats is not decided. Scans and images stay under the OCR and Images entries in this section.
  - **(proposal)** Candidate further formats: plain text, Markdown, HTML (HyperText Markup Language), CSV (Comma-Separated Values), RTF (Rich Text Format), OpenDocument files (ODT for text, ODS for spreadsheets, ODP for presentations), emails (EML, the email message file format), and the older Microsoft Office formats DOC (Word), XLS (Excel) and PPT (PowerPoint).
  - **(proposal)** Each format gets its own reader that produces the same document object as step 5, with its own test files.
  - **(proposal)** The document object will need places other than pages and headings, such as slide numbers, or sheet names and rows. Spreadsheet rows must keep their column titles.
  - Excel files of over 400 MB must work. They are read row by row, with their own limits (decision 45).
  - **(proposal)** Large tables may need direct database queries instead of one vector per row.
- **OCR (Optical Character Recognition):** read scanned documents, and pages with unreadable characters (decision 44). Two silent losses are known (decision 58):
  - A missing character in a normal font looks the same as an invisible space. It can only be found by comparing the text with the visible page. This part of OCR comes before real documents are allowed (decision 60).
  - In one kind of Symbol font (SymbolMT without a Unicode table), PDFium turns the euro sign into a space. This is solved with pypdf, not OCR (decision 59).
  - Also planned here: read the font file included in a PDF, to find the real symbol behind a � (decision 55).
- **Classification and inbox folder:** detect document types and organise folders automatically. The user drops files into an inbox folder, and Zambeel sorts them. The details it saves depend on the document and are not a fixed list. Two examples:
  - **A receipt:** details such as shop, product and price.
  - **A reminder to submit a tax return:** details such as tax numbers, tax IDs (identification numbers), the reason and the deadline.
- **Document assistance:** the language model does the necessary work for each document, as far as possible. It collects what it can, creates relevant tasks and deadline reminders, and tells the user what to do next, what is missing and what the consequences are. The rule in section 4 of `docs/CONTEXT.md` still applies: facts from the document are cited, and general knowledge is labelled.
- **Adding files in the chat:** paste or upload a file directly in the chat.
- **Languages:** support as many languages as possible, and read documents in any language. This cannot be guaranteed in advance. It depends on the models, and on OCR for scans, so each language needs its own test. Decision 17 (answer language) applies for now. Whether it changes later is an open question in section 4.
- **Swappable language model:** keep the language model behind a swappable interface, like storage, and make the model a setting. Zambeel must also work without a graphics card, using a smaller model. Step 11 already plans the interface, and decision 6 already puts the model name in configuration. What remains is the setting for users, and choosing and testing a smaller model.
- **Model profiles:** switch between the standard and uncensored models.
- **Desktop app:** Tauri 2 with Svelte and TypeScript. Section 6 describes its design.
- **Local or online setup:** local is the default, and Zambeel goes online only with the user's explicit permission (`docs/CONTEXT.md`, sections 6 and 13). Zambeel asks the user whether they want a local-only setup. A user who starts locally can decide to go online later. The local setup is then replicated on the online service, where the user can also use models beyond the limited local ones.
- **Mobile:** first, the phone connects to Zambeel wherever its server runs, either on the user's own computer or online. Later, a small model runs on the phone itself for offline use.
- **Images:** recognise objects and scenes, and organise albums. Original pictures are stored separately from the wallet (decision 29). Where they live is an open question in section 4.
- **Audio import:** import existing audio files as a source of knowledge, separate from speaking to Zambeel (see Voice).
- **Video import:** import existing video files as a source of knowledge.
- **Voice:** voice notes and spoken corrections.
- **Event-based knowledge:** facts and events that outlive their source files.
- **Local model for coding:** test a local model for coding, once the project is further along.

---

## 6. UI design for the later desktop app

This describes the Tauri 2 desktop app from section 5. It is not part of the first milestone. The project owner decided it on 2026-12-24 (decision 25).

- **Main screen:** chat first. The chat fills the window. Documents and settings sit in a sidebar.
- **Style:** warm and friendly, with soft colours and rounded shapes. It should feel more like a personal assistant.
- **Theme:** light or dark follows the system, with a manual switch.
- **UI languages:** German and English for now, with the possibility to add other languages later. This is separate from the answer language, which decision 17 sets.

Features besides the chat:

- **Source viewer:** click a citation to open the document at the quoted passage.
- **Library and Inbox:** browse the sorted files, and correct any detail that Zambeel saved. The details depend on the document, as section 5 describes. Shop, product and price on a receipt are only examples.
- **Settings:** choose the model, and control the internet permission.
