# Zambeel: Build Plan

This is the working plan. `docs/CONTEXT.md` explains the product. If the two disagree about current work, this plan wins.

**Current status:** steps 1 to 8b are done. Step 8c is in progress: written and tested on Linux, but not yet committed or run on Windows. Then come step 8d and step 9.

Anything marked **(proposal)** was suggested by the planner or Claude and has not been decided by the project owner. The split into steps, their order and their checks are also proposals, except where section 2 decides them.

---

## 1. First milestone

Import a digital PDF (Portable Document Format) or DOCX (Microsoft Word) file, ask a question on the command line, and get a cited answer or "I don't know".

**It is done when** the 10-question check passes on the project owner's laptop with the real models:

- **6 answerable questions:** at least 5 get the correct answer with the right citation.
- **4 unanswerable questions:** all 4 are refused, which means "I don't know" in English, or its German equivalent when decision 24 calls for German.

**Not in this milestone:** labelled general knowledge, real documents, and everything in sections 5 and 6.

---

## 2. Decisions

These are the project owner's decisions that are valid now. They were made from 2026-12-22 to 2026-12-29, or come from `docs/CONTEXT.md`, section 8. The list was merged and renumbered on 2026-12-29, and older versions are in the Git history. A reason is given only where one was stated or is needed.

### Scope and project setup

1. The first milestone is the one in section 1, and it is done when the 10-question check passes. Labelled general knowledge comes later.
2. The Python core is built first, and the UI (User Interface) later. The later UI is a Tauri 2 desktop app with a Svelte and TypeScript frontend, with the Python core running locally beside it. It follows the design in section 6. A CLI (Command-Line Interface) exists from the start, for testing.
3. Linux and Windows come first, Mac later. Mobile is possible later.
4. The later milestones are listed in section 5. They do not change the first milestone.
5. The project uses Python 3.13, managed with uv. The code lives in `src/zambeel/`, and the command line uses argparse from Python's standard library. The first version number is 0.1.0.
6. Settings are in a TOML (Tom's Obvious Minimal Language) file: `~/.config/zambeel/config.toml` on Linux, and `%APPDATA%\zambeel\config.toml` on Windows. Without a file, defaults apply.
7. The order is step 8c, step 8d, then steps 9 to 13. Reason: every import is complete from the start.

### Storage

8. Storage is SQLite with the sqlite-vec extension, behind a swappable interface. It needs no server or Docker, keeps everything in one file, and is close to the future wallet. sqlite-vec is pinned to exactly 0.1.9, because it has not reached version 1 and an update could change how it works.
9. Each document's full text is stored once, with its page starts and headings. A chunk stores only its start and end in that text. This saves space in very large collections, and citations work without the original file.
10. The database file records its schema version, and the embedding model's name and version. Zambeel refuses to mix vectors from different models, because they cannot be compared.
11. Chunks have up to 800 characters, with about 150 repeated in the next chunk. Cuts are made at the end of a line or between words. These are starting values, to be adjusted after search is tested in step 10.
12. Original pictures are stored separately from the wallet. The wallet stores only information, plus a link to the original file, document or picture. If that link is lost, Zambeel searches other possible sources, or asks the user to point to the new location.

### Test data and tests

13. Test documents are invented, because no real personal documents go in the repository: one PDF and one DOCX in German, and one of each in English, in `tests/fixtures`. Each has at least 3 pages with similar-looking dates, amounts and clauses.
14. There are 8 practice questions for tuning (6 answerable, 2 unanswerable) and 10 final questions (6 answerable, 4 unanswerable), which are used only for the final check. Two of the practice questions ask about exact details (such as "§ 8"), one in German and one in English. They are added before step 10: Claude drafts them, and the project owner reviews them. Every question group covers German and English. A question may be in one language while its answer is in a document in the other, in both directions.
15. Tests on GitHub Actions use a fake model, because they must not need Ollama. The 10-question check runs on the project owner's laptop.
16. The tests for unusual files hide the installed fonts, so that both systems check the same case. One extra test, only on Windows, reads the box with the real font.

### Privacy and models

17. Real documents stay out of Zambeel until wallet encryption is decided and the first entry of section 5 is done. This milestone stores text unencrypted.
18. Text never leaves the computer without permission. Online models are allowed, but are not the default. AI (Artificial Intelligence) models are downloaded only with the user's permission. In this milestone there is no permission setting yet, so Zambeel refuses models that Ollama runs on other servers, and does not use proxies or redirects to reach Ollama.
19. Online permission is a later setting with three choices: disallow, ask every time (per file or per chat), or allow until disallowed. The default is "disallow".
20. Zambeel never installs packages by itself while it runs. New packages are added only during development, after review.
21. The starting models are `qwen3-embedding:0.6b` on the CPU (Central Processing Unit) for embeddings, and `qwen3.5:9b` as the language model, set in configuration. The embedding model is compared with `bge-m3` on the test documents before much is indexed, because changing it means re-embedding every document. Changing the language model needs no re-indexing.
22. Zambeel talks to Ollama with Python's standard library, because only one kind of request is needed. The official `ollama` package can be reconsidered in step 11. Texts that are too long for the embedding model cause an error and are never cut silently.

### Search and answers

23. Every citation stores the filename, exact passage and character offset, plus the page for PDFs and the section heading where available. For an unreadable place in a Word file, an answer names the filename and the section heading, because Word files store no fixed page numbers.
24. English is the primary language. Answers and refusals are in German only when the question is in German or the user explicitly asks for German.
25. Every result has a status in the code: answered, refused or unreadable. It is never detected from the wording. "Unreadable" means that the right place was found, but the fact that was asked for cannot be read. Zambeel then says so and shows the passage, which keeps its � mark. It adds a guess only if other text supports it. A guess is clearly labelled, gives its reasoning, is shown separately from the cited facts, and is never stored as a fact. Reason: always refusing hides that the right place was found, and a normal answer can make a guess look like a fact.
26. All warnings of a document are stored with it (step 9) and shown every time it is queried (steps 10 to 12), also when the result is "I don't know" or unreadable.

### Reading files

27. PDF files are read with pypdfium2 and DOCX files with python-docx, not Docling. In the step 5 comparison, only these two reproduced all four test documents exactly and in order. PyMuPDF is not used, because it is under the AGPL (Affero General Public License) or a paid licence.
28. Later, Zambeel should read all the most common document formats. The first milestone reads PDF and DOCX only.
29. Text must never be ignored, and silent loss of information is unacceptable. Such findings, like security problems, come to the project owner before the commit. Losing a hidden character is acceptable, because it is meant to be hidden.
30. In Word files, tracked changes are read as if accepted, with a warning. A table whose rows are all deleted, or whose cells are all marked as deleted, is ignored as if it never existed.
31. In Word files, footnotes, endnotes and text boxes are read, and each different header and footer once. Text in shapes pasted from PowerPoint or Excel is also read (step 8c). Text in charts and SmartArt diagrams, automatic numbers and bullets in pasted shapes, and descriptions (alt text) of pictures follow in step 8d.
32. A file over a limit is refused, never cut. The limits are 500 MB (megabytes) per file, 5,000 pages per PDF, and for a Word file 1 GB (gigabyte) unpacked, of which 50 MB for everything except pictures, and 50 million characters of text including automatic numbers. They do not apply to Excel, which gets its own.
33. Two limits stop files that would take very long. Above 1,000 dropped symbols on a PDF page, the page gets a single � and the page warning. Above 50 styles based on each other in a Word file, the remaining styles are ignored, with a warning.
34. The warning that a PDF has pages without text, which may be scans, stays until scans can be read.

### Automatic numbers in Word files

35. Zambeel supports common Word numbering: simple numbers, several levels (1.1), letters such as (a), Roman numerals such as iv., restarted lists, and numbers that come from styles. The code is in `src/zambeel/numbering.py`, with its tests in `tests/test_numbering.py`.
36. An automatic number is placed in the text before its clause, for example "2. During a pause, ...". On a heading it is part of the heading, so a citation says "9 Pausing the Membership".
37. Ordinary bullets are read as "• Text". A box or tick used as a bullet keeps its own symbol, for example "☑ Pets allowed".
38. If a number cannot be worked out (a rare format or a damaged rule), � is put in its place, with a warning.
39. A numbered paragraph deleted with tracked changes is not counted. An empty numbered paragraph is counted, as in Word, but adds no line. In table cells, also in tables with one column, the number is kept even without other text, for example "1. | Rent | 900".
40. Where it is not certain what Word shows, Zambeel numbers like LibreOffice, with a warning that these numbers may differ from Word. Only LibreOffice was available for comparison. This covers:
    - A level that was left out: a list that starts at level 2 gives "1.1", then "2.".
    - A list that restarts on level 1 but begins on level 2: it gives "3.1", then "4.".
    - The hidden parts of vertically merged cells, which are not counted.
    - Hidden numbered paragraphs, which are counted.
    - Tracked changes that delete the end of a paragraph just before a table: the first paragraph in the table gets no number, and the next clause is numbered normally.
41. Numbers from old Word fields (LISTNUM and AUTONUM) cause a warning for now. They are read later, before real documents are allowed.

### Symbols and unreadable places

42. Unreadable characters are never dropped silently, because they may have a meaning. Each group is marked with � (U+FFFD), with a warning. The mark is placed next to the closest text on its line, and a line with only � is never a heading.
43. In symbol fonts, in Word files and PDFs, common symbols are translated and the others are marked with �, with a warning. In shapes pasted into Word, signs of a symbol font are translated only when they stand alone, so that the "ü" of "Kündigung" stays a letter. In Word files, U+F020 in a symbol font is read as a space.
44. A symbol whose meaning is not certain is marked with � instead of translated, because a false ticked box is worse than a mark. In PDFs, this applies when PDFium (the library behind pypdfium2):
    - does not know the symbol, and the PDF includes the font.
    - may have confused it with a normal sign. For the font SymbolMT, this is only partly met until the uncertain signs are handled (decision 49).
    - drops a symbol that stands alone in a symbol font that the PDF does not include.
    - gives only the number 32 for a space in a symbol font. A PDF can use that number for another symbol, so it stays marked until decision 49 is carried out, and is then read as a space where that is certain. An unnecessary mark for an invisible space is acceptable.
45. No more rules for fonts or symbols are added during the first milestone, unless one of the four test documents is read wrongly. New findings are recorded in section 5. This never covers silent loss of information (decision 29). Reason: the goal is a working Zambeel first.
46. Later, unreadable places are handled in this order: (a) normal code reads the file, as today; (b) a local vision model looks at a picture of the page; (c) if that fails, Zambeel asks for permission to send only that part to an online model. Parts (a) and (b) come before real documents are allowed, and part (c) later.
47. Word files have no fixed pages, so there is no page picture. An unknown symbol is drawn alone with its font, if the font is available, and shown to the local vision model. If the font is missing, the � stays, and Zambeel asks the user what it says, or for a PDF of the file.
48. Two silent losses must be solved before real documents are allowed: a missing character in a normal font, and the euro sign in SymbolMT. The euro sign is critical and must be read correctly, and errors that are not marked must also be found. For this, Zambeel may check every PDF page, even if imports get slower. The order of the other later milestones, including the rest of OCR (Optical Character Recognition), is undecided.
49. The local vision model is built in any case. It counts as the OCR step for unreadable characters. A test compares it with pypdf (a pure Python PDF library, BSD-3-Clause), and the project owner then decides whether pypdf is added, which needs the compliance agent. The test covers symbols, missing characters and the euro sign, and whether each method shows that the PDF itself states a sign. Only uncertain signs are then marked with �. Without pypdf, uncertain signs stay marked. PaddleOCR-VL can be a candidate in the test.
50. If conflicts remain after that test, Zambeel infers the most expected reading. This is only the last resort, and the result always stays visible as a labelled guess.

### Pictures and knowledge from models

51. Zambeel infers what pictures and diagrams show and stores that as knowledge, with the local vision model, before real documents are allowed. A picture that can be displayed is displayed. Pasted pictures in Word files go directly to the model. There is no warning because a file contains pictures, and until they can be read they are ignored without a message.
52. Text in a picture is direct knowledge. People and items are classified. A person is classified as "a person", and a name is added only if the user gives it. Perhaps later also elderly, young, girl, boy, man, woman, children and so on.
53. "Read by a model" is a third kind of information, besides fact and guess. It keeps that label as its source and is shown beside the passage. The original text keeps its mark.
54. Knowledge from a model needs no confirmation, and reading and storing happen in the background. Undecided files and pictures go into a separate notification bucket, which the user can go through in their free time. If the user clears it without reviewing, clearly read text and the link to the original are kept, and guesses are also kept, with a warning to verify the information.
55. If the vision model is ready before the desktop app, the review works through a simple command, such as `zambeel review`.

### Working rules

56. Only the first milestone is planned in detail. Each step fits in one pull request and teaches one main idea.
57. A pull request is merged as soon as its tests pass on both systems. The next step's branch starts by marking the previous step as done in this plan, so the plan on `main` is one step behind.
58. The main chat writes the code, without a builder agent. The reviewer agent runs before every commit with code. The compliance agent also runs when a commit adds a package, AI model, test document or network code. Findings are shown to the project owner before the commit. High findings are fixed first, and postponed ones are recorded in this plan. This saves tokens, while an agent that did not write the code still checks it.
59. Before every fix, Claude explains the options and asks the project owner. The most convenient fix is not always the right one.

### Critical changes

Only reversals that matter are listed here.

| Date | Before | Now | Why |
|---|---|---|---|
| 2026-12-29 | Text never leaves the computer (2026-12-28). | It may, but only with permission (decisions 18 and 19). | Online models are allowed as an option. The project owner stated no further reason. |
| 2026-12-29 | pypdf was the fixed solution for uncertain symbols in PDFs. | The local vision model is built in any case, and a test decides whether pypdf is added (decision 49). | The two are compared before choosing. The project owner stated no further reason. |
| 2026-12-29 | What a model read was stored as a fact only after the user confirmed it. | No confirmation is needed. It happens in the background, with a bucket for undecided cases (decision 54). | Nobody can confirm thousands of files. |

---

## 3. Steps for the first milestone

A step is marked done only when there is evidence, such as a passing test run. Every step from 3 onwards must also pass on GitHub Actions, on Linux and Windows.

### Steps 1 to 8b: done

**Step 1: Project setup** (2026-12-24)

- **Goal:** a Python package managed by uv, with a `zambeel` command that prints its version.
- **Evidence:** in a fresh clone, `uv sync` and `uv run zambeel --version` printed `zambeel 0.1.0`, as reported by the project owner.

**Step 2: Automated tests** (2026-12-24)

- **Goal:** pytest is set up, with a first test for the version command.
- **Evidence:** `uv run pytest` passed, failed when the output was broken on purpose, and passed again afterwards, as reported by the project owner.

**Step 3: GitHub Actions** (2026-12-25)

- **Goal:** the tests run on every pull request, on Linux and Windows, without Ollama.
- **Evidence:** the step 3 pull request showed passing runs on both systems, as reported by the project owner.

**Step 4: Test documents and questions** (2026-12-25)

- **Goal:** four invented documents, and separate files with practice and final questions.
- **Evidence:** a one-time scripted check, without a committed test by decision of the project owner, confirmed the documents, question splits, languages and expected fields, and that every expected passage appears exactly once in its document's HTML (HyperText Markup Language) source.
- **Still needed:** each answerable question records its expected answer, filename and exact passage, in the document's original language. Each file has answerable cross-language questions in both directions.

**Step 5: Choose a parser, then read PDF and DOCX files** (2026-12-27)

- **Goal:** turn either format into one document object with the filename, full text, pages (PDF only) and section headings where available.
- **Evidence:** pull request #9, run 52051501287: all 13 tests passed on both systems, including the 10 expected passages with the right heading, and the right page for PDFs.
- **Comparison result:** pypdfium2 plus python-docx (about 25 MB) matched the sources, but lose PDF table columns. Docling (about 1.6 GB plus models) keeps the columns, but misplaced tables and mixed clauses in PDFs.
- **Still needed:** character offsets are measured in the extracted text that Zambeel stores, not in the original file.

**Step 6: Split text into chunks** (2026-12-27)

- **Goal:** split a document into overlapping chunks that keep their offset, page and heading.
- **Evidence:** pull request #10, run 52160388384: all 25 tests passed on both systems. Chunks match the stored text at their offsets, neighbours overlap, and no text is lost.

**Step 7: Store chunks and vectors** (2026-12-28)

- **Goal:** save documents, chunks and vectors in one SQLite file, behind a storage interface.
- **Evidence:** pull request #11, run 52194767953: all 34 tests passed on both systems, including reopening the file and finding the nearest chunk with its full citation data.
- **Still needed:** the storage does not save warnings yet (step 9). sqlite-vec by default compares a question with every stored vector, and vectors take more space than text. Very large collections (hundreds of thousands of documents) may later need smaller vectors, or another storage behind the interface.

**Step 8: Create embeddings** (2026-12-28)

- **Goal:** an embedder interface with an Ollama version on the CPU and a predictable fake for tests. The model name comes from configuration.
- **Evidence:** pull request #12, run 52230133236: 57 tests passed on both systems. On the laptop, the real-model test passed with vectors of 1,024 numbers and no graphics memory used.

**Step 8b: Read files safely and completely** (2026-12-29)

- **Goal:** the PDF and DOCX readers never lose text silently, and damaged or harmful files do not crash Zambeel.
- **Evidence:** pull request #14, run 52435004519 (commit 0544af4): 203 passed and 1 skipped on Linux, 204 passed on Windows, and 1 more deselected on each. The project owner decided to skip a planned third review of the final code.
- **Still needed:** the known gaps in section 5, and the limits of decisions 32 and 33.

### Step 8c: Read automatic numbers in Word files

- **Status:** in progress since 2026-12-29. The code is written, and all approved review findings are fixed. On Linux, 286 tests passed, 1 was skipped and 1 was deselected, as reported by the main chat. The last symbol fix (signs in pasted shapes, decision 43) has now been reviewed too, and the reviewer says the code can be committed. Two rare findings are postponed to step 8d, with the project owner's approval. The step is not yet committed or run on Windows.
- **Goal:** the DOCX reader adds the numbers and bullets that Word creates itself, before the text they belong to (decisions 35 to 41). It also reads the text in shapes pasted from PowerPoint or Excel (decision 31).
- **Reason:** without this, the clause numbers below the section headings are missing in both DOCX test documents, and questions about exact details need them.
- **Main idea:** a file can store a rule instead of the text that a person sees.
- **Check:** the clause numbers of both DOCX test documents (43 in the gym contract, 42 in the insurance policy) match the numbered lists in the HTML sources, including lists that start at 2 or 3. Each rule in decisions 30 (deleted tables), 31 (pasted shapes), 32 (50 million characters), 35 to 41 and 43 (signs in pasted shapes) has a test with a small invented file. The existing passage tests still pass, on Linux and Windows.

### Step 8d: Read text in Word charts and diagrams

Accepted by the project owner on 2026-12-29.

- **Status:** not started
- **Goal:** the DOCX reader also reads the text in Word charts and SmartArt diagrams, automatic numbers and bullets in pasted shapes, and the descriptions (alt text) of pictures.
- **Reason:** text must never be ignored (decision 29), and today this text is lost without a warning. Normal code can read it, without a vision model.
- **Main idea:** a Word file is a package of many parts, and the main text is only one of them.
- **Postponed from the review of step 8c**, for text in pasted shapes that has a symbol font set:
  - **Medium:** if a word is split over two text pieces right before a single accented letter, that letter is read as a symbol, without a warning. For example, "Men" + "ü" becomes "Men✓". Fix: check the neighbouring letters across the whole paragraph.
  - **Low:** a one-letter word looks like a symbol, and is read as one without a warning. For example, French "Loyer à Paris" becomes "Loyer → Paris". The text alone may not show which is right.
- **Check:** small invented Word files with a chart, a SmartArt diagram, a pasted shape with an automatic number and a bullet, and a picture with a description first reproduce each loss in a test. After the fix, each text is in the extracted text exactly once. Of the two postponed findings, the medium one is fixed and has a test, and the low one is decided with the project owner. A picture still causes no warning (decision 51), the limits of decision 32 still apply, and the existing tests still pass, on Linux and Windows.

### Step 9: The import command

- **Status:** not started
- **Goal:** `zambeel import <file>` reads, chunks, embeds and stores a document.
- **Reason:** this is the first half of the milestone.
- **Main idea:** a pipeline. Small tested parts combine into one useful action.
- **Check:** a test imports all four documents with the fake embedder. Importing a file twice creates no duplicates, and a failed import leaves nothing half-saved. All warnings of a document are still stored with it after the database is reopened (decision 26).
- **Also needed:**
  - The database file and its folder have private permissions.
  - A file that is not a Zambeel database gives a clear error.
  - Filenames that are not valid text are handled.
  - The database stays out of Git.
  - Control characters are removed from untrusted text before it is printed.
  - The warnings of an imported document are printed, and storage is extended to save them.
- **Proposal:** each of these points gets its own test, except the Git rule, which is checked once with `git check-ignore`.

### Step 10: Search, and compare the embedding models

- **Status:** not started
- **Goal:** `zambeel search "<question>"` lists the closest chunks, including chunks in the other language. Use it to compare `qwen3-embedding:0.6b` with `bge-m3`.
- **Reason:** the language model cannot cite a passage that search did not find.
- **Main idea:** semantic search, measured. Test retrieval separately from answering.
- **Before this step:** add the two practice questions about exact details (decision 14).
- **Before comparing the models:** decide whether to put an instruction before each question, as Qwen3-Embedding recommends.
- **Check:** a test covers the command with the fake embedder. Another confirms that a result from a file with stored warnings shows all of them every time (decision 26). On the laptop, a table shows for both models where the expected passage ranks for each answerable practice question, with same-language and cross-language questions shown separately. The project owner's choice is recorded in section 2.
- **Note:** use only the practice questions. The set is small, so a close result does not prove that one model is better.
- **Note:** search loads the whole document for every match, which may need improving.
- **Option to consider, not a decision to build it (approved by the project owner on 2026-12-28):** hybrid search, which combines vector search with keyword search through FTS5 (SQLite's built-in full-text search) in the same database file. Consider it only if this step's measurements on the practice questions show that vector search misses exact details such as "§ 8" or a contract number. Its cost is a larger file and code to combine two result lists.

### Step 11: Answer from the retrieved passages

- **Status:** not started
- **Goal:** `zambeel ask "<question>"` sends the question and the retrieved chunks to a language model behind an interface, and answers in the language set by decision 24, whatever language the passages are in. There is an Ollama version and a fake. The model name comes from configuration.
- **Reason:** this is the second half of the milestone.
- **Main idea:** RAG (Retrieval-Augmented Generation). The model answers from passages it is given, not from memory.
- **Check:**
  - A test with the fake confirms that the prompt holds the question, the passages, the instructions to use only those passages and to follow decision 24, and the rule about unreadable characters (decision 25).
  - Another test confirms that `zambeel ask` shows all stored warnings of a file when a retrieved passage comes from it, also when the model declines (decision 26).
  - On the laptop, `qwen3.5:9b` answers in the right language for an English question, a German question, a cross-language question in each direction, and an English question that explicitly asks for a German answer.
- **Unreadable characters:** the model is told that � means unreadable. It may guess the missing part only if other text supports the guess, and must clearly say that it is a guess and give its reasoning. If the fact that was asked for is itself unreadable, it reports the status "unreadable" instead of answering or declining (decision 25).
- **Safety:** documents can contain hidden instructions (prompt injection), also in hidden Word text, which is read like normal text. Passages are therefore clearly marked as data, and the model gets no tools or network access.
- **Also needed:** refuse any Ollama address that is not on this computer, for the embedding model and the language model. The other rules of decision 18 also apply to both.
- **Note:** set the Ollama context window to 8K to 16K tokens, as section 9 of `docs/CONTEXT.md` advises.

### Step 12: Verified citations and refusals

- **Status:** not started
- **Goal:** every result has the status answered, refused or unreadable (decision 25). An answer shows its citation, with the exact passage in the document's original language. An unreadable result says that the fact is unreadable, shows the passage with its citation, and adds a labelled guess only if other text supports it. A refusal says "I don't know" in the language set by decision 24.
- **Reason:** source traceability and abstention (declining to answer without support) are core requirements. Checking a status is reliable, and searching for a phrase is not.
- **Main idea:** never trust model output blindly. The model returns structured data, and code checks it.
- **Check:**
  - Tests with the fake cover a valid citation, an invented quote, a missing citation, and a model that declines. Only the first has the status answered, and the others are refused.
  - Two tests cover a fact that is itself unreadable, with and without other text that supports a guess. Both have the status unreadable, the quoted passage keeps its �, and only the first shows a guess, labelled and separate from the cited facts.
  - A cross-language answer keeps its passage in the original language.
  - When a quote starts after a page or heading change inside its chunk, the citation still shows the right page and heading.
  - Refusals are tested for an English question, a German question, and an English question that explicitly asks for a German answer. No code detects a refusal from its wording.
  - Answered, refused and unreadable results each show all stored warnings of the files involved (decision 26).
  - On the laptop, the results for all 8 practice questions are recorded.
- **Required:** the filename, page and position in a citation come only from storage, never from the model. A chunk stores only the page and heading where it starts, so a citation looks them up at the quote's exact position in the document.
- **Required:** if a quoted passage contains �, the answer says so and names the place: the page for a PDF, or the filename and section heading for a Word file (decision 23). The passage keeps its �, and a guess is never stored as a fact (decision 25).
- **Also check:** headings inside table cells or text boxes can lead to a wrong heading in a citation.
- **Proposal:** the model names the passage it used and quotes it. Code confirms that the quote is in that passage and looks up the rest of the citation. If the check fails, the status becomes refused. This proves that the quote exists, not that the answer is correct, which is why step 13 is needed.
- **Proposal:** a refusal has no citation, so it shows the warnings of the files whose passages were retrieved.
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

None of these blocks the first milestone. The project owner will answer them later. One more choice is scheduled inside step 10: the embedding model.

1. If an original file is deleted, should the source viewer show the stored passage instead? Decision 12 is related, but does not answer this.
2. Where should tasks and reminders appear in the app?
3. Who would run the online server: each user, or a service the project owner provides?
4. After going online, do the local and online copies stay in sync, or does the online one take over?
5. Is internet permission asked for each search, or set once in Settings? The setting in decision 19 may also answer this, but that is not confirmed.
6. Decision 24 allows answers only in English or German. Once more languages are supported, should a question in another language, such as French, be answered in that language?
7. Where do the original pictures live (decision 12)? The project owner has two ideas: connect to the user's existing photo libraries and albums, or use the main Zambeel folder, where pictures go from the inbox to Photos, and then into folders or albums by identified content.
8. How will the finished app get its model runtime and models? Today Ollama is a separate install, and the models are downloaded through it (`docs/CONTEXT.md`, section 9). The optional reranker would run from Python with Hugging Face Transformers, not Ollama. No step covers installers or packaging yet. In options 1 and 2, the models must be downloaded once while online, and only with the user's permission (decision 18).
   - **Option 1:** keep Ollama as a prerequisite. The app checks for it and explains how to install it. This is the current assumption.
   - **Option 2:** bundle Ollama with the app, and download the models on first run. This needs a binary for each platform.
   - **Option 3:** bundle everything, including the models. The installer would be well over 7 GB.
   - **(proposal, from Claude)** Option 1 for the first milestone. Decide on packaging when the desktop app step is planned.
   - **Before distributing an app:** check the licences of bundled parts. lxml (used by python-docx) contains two files without a licence, and its binary packages include a library under LGPL (Lesser General Public License).

---

## 5. Later milestones

The order is not decided, except that everything in the first entry comes before real documents are allowed.

- **Before real documents are allowed** (in addition to the encryption decision, decision 17):
  - Parse PDFs and Word files in a separate process with time and memory limits.
  - Limit the total extracted text of PDFs. Word files already have a limit (decision 32).
  - Read notes placed on PDF pages, PDF form fields, and Word comments, which now only cause a warning.
  - Read LISTNUM and AUTONUM numbers in Word files (decision 41).
  - Find missing characters in normal fonts. They look the same as an invisible space, so they can only be found by comparing the text with the visible page (decision 48).
  - Read unreadable places with a local vision model (decisions 46, 47 and 49).
  - Read pictures and diagrams in Word files and PDFs with the same model, in the background, with the notification bucket and, if needed, a simple review command (decisions 51 to 55).
  - In a separate step, mark only the uncertain signs in PDFs. Before it is built, run the test of decision 49, including the space with number 32 (decision 44). Known mix-ups in the font SymbolMT, when the PDF does not state its symbols:
    - **Usual Windows numbering (WinAnsi):** € is read as a space, and ↑ as a minus sign.
    - **Old Apple numbering (MacRoman):** many signs are read as other signs without a warning, for example ≠ as π, ÷ as ∏, and ⇒ as "φι". An attempt to mark uncertain signs was undone, because it also marked correct bullets and signs in normal PDFs. It covered € ∞ → × • √ ∑ °, which can be mixed up too, and missed 13 others.
    - **The opposite also happens:** when a PDF does state its signs in SymbolMT, × (U+00D7), ÷, ¬ and © are marked with �, although they are certain. ® (U+00AE) is read as →, and a middle dot · (U+00B7) as •, both without a warning. •, °, ±, € and ≤ are read correctly.
- **OCR:** read scanned documents.
  - Send a part that the local vision model cannot read to an online model, only with permission. This comes after real documents are allowed (decision 46).
  - Read the font file included in a PDF, to find the real symbol behind a �.
  - **New findings about fonts and symbols** are recorded here (decision 45). None are recorded yet.
- **Labelled general knowledge:** add background from the model, clearly separated from cited facts. Without an internet search, Zambeel says that this knowledge may be outdated.
- **Internet search:** search the internet only with the user's permission.
- **Portable wallet:** decide encryption, schema versioning and export. The wallet stores only information, plus a link to each original (decision 12).
  - **(proposal, from Claude)** Store a fingerprint (hash) of each original's content, so that a moved or renamed file can be recognised. An edited file has a different fingerprint, so then the user is asked.
  - A wallet file received from someone else is untrusted, and is checked before use.
  - Deleted text must really be removed from the file.
- **More file formats:** read all the most common document formats (decision 28). The project owner named EPUB (Electronic Publication, an e-book format), Excel and PowerPoint as examples. The exact list is not decided.
  - **(proposal)** Candidate further formats: plain text, Markdown, HTML, CSV (Comma-Separated Values), RTF (Rich Text Format), OpenDocument files (ODT for text, ODS for spreadsheets, ODP for presentations), emails (EML, the email message file format), and the older Microsoft Office formats DOC (Word), XLS (Excel) and PPT (PowerPoint).
  - **(proposal)** Each format gets its own reader that produces the same document object as step 5, with its own test files.
  - **(proposal)** The document object will need places other than pages and headings, such as slide numbers, or sheet names and rows. Spreadsheet rows must keep their column titles.
  - Excel files of over 400 MB must work. They are read row by row, with their own limits (decision 32).
  - **(proposal)** Large tables may need direct database queries instead of one vector per row.
- **Classification and inbox folder:** detect document types and organise folders automatically. The user drops files into an inbox folder, and Zambeel sorts them. The details it saves depend on the document and are not a fixed list. Two examples:
  - **A receipt:** details such as shop, product and price.
  - **A reminder to submit a tax return:** details such as tax numbers, tax IDs (identification numbers), the reason and the deadline.
- **Document assistance:** the language model does the necessary work for each document, as far as possible. It collects what it can, creates relevant tasks and deadline reminders, and tells the user what to do next, what is missing and what the consequences are. The rule in section 4 of `docs/CONTEXT.md` still applies: facts from the document are cited, and general knowledge is labelled.
- **Adding files in the chat:** paste or upload a file directly in the chat.
- **Languages:** support as many languages as possible, and read documents in any language. This cannot be guaranteed in advance. It depends on the models, and on OCR for scans, so each language needs its own test. Decision 24 (answer language) applies for now.
- **Swappable language model:** Zambeel must also work without a graphics card, using a smaller model. Step 11 already plans the interface, and the model name is in configuration. What remains is the setting for users, and choosing and testing a smaller model.
- **Model profiles:** switch between the standard and uncensored models.
- **Desktop app:** Tauri 2 with Svelte and TypeScript. Section 6 describes its design.
- **Local or online setup:** local is the default, and Zambeel goes online only with the user's explicit permission. Zambeel asks the user whether they want a local-only setup. A user who starts locally can decide to go online later. The local setup is then replicated on the online service, where the user can also use models beyond the limited local ones.
  - Build the online permission setting (decision 19). Until it exists, Zambeel refuses other servers (decision 18).
- **Mobile:** first, the phone connects to Zambeel wherever its server runs, either on the user's own computer or online. Later, a small model runs on the phone itself for offline use.
- **Images:** recognise objects and scenes, and organise albums. Reading pictures inside documents comes earlier, in the first entry of this section.
- **Audio import:** import existing audio files as a source of knowledge, separate from speaking to Zambeel (see Voice).
- **Video import:** import existing video files as a source of knowledge.
- **Voice:** voice notes and spoken corrections.
- **Event-based knowledge:** facts and events that outlive their source files.
- **Local model for coding:** test a local model for coding, once the project is further along.

---

## 6. UI design for the later desktop app

This describes the desktop app of decision 2. It is not part of the first milestone.

- **Main screen:** chat first. The chat fills the window. Documents and settings sit in a sidebar.
- **Style:** warm and friendly, with soft colours and rounded shapes. It should feel more like a personal assistant.
- **Theme:** light or dark follows the system, with a manual switch.
- **UI languages:** German and English for now, with the possibility to add other languages later. This is separate from the answer language, which decision 24 sets.

Features besides the chat:

- **Source viewer:** click a citation to open the document at the quoted passage.
- **Pictures in answers:** an answer shows the picture it uses, if the picture can be displayed (decision 51).
- **Notification bucket:** a separate place for undecided files and pictures (decision 54).
- **Library and Inbox:** browse the sorted files, and correct any detail that Zambeel saved. The details depend on the document, as section 5 describes.
- **Settings:** choose the model, and control the online permission (decision 19).
