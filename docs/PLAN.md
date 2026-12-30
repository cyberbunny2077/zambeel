# Zambeel: Build Plan

This is the working plan. `docs/CONTEXT.md` explains the product. If the two disagree about current work, this plan wins.

**Current status:** steps 1 to 11 are done, including 8b and 8c. Step 12 is ready for its commit and pull request (2026-12-30), but not merged yet. After step 13 comes step 8d.

Anything marked **(proposal)** was suggested by the planner or Claude and has not been decided by the project owner. The split into steps, their order and their checks are also proposals, except where section 2 decides them.

---

## 1. First milestone

Import a digital PDF (Portable Document Format) or DOCX (Microsoft Word) file, ask a question on the command line, and get a cited answer or "I don't know".

**It is done when** the 10-question check passes on the project owner's laptop with the real models:

- **6 answerable questions:** at least 5 get the correct answer with the right citation.
- **4 unanswerable questions:** all 4 are refused, which means "I don't know" in the language set by decision 24.

**Not in this milestone:** labelled general knowledge, real documents, and everything in sections 5 and 6.

---

## 2. Decisions

These are the project owner's decisions that are valid now. They were made from 2026-12-22 to 2026-12-30, or come from `docs/CONTEXT.md`, section 8. The list was merged and renumbered on 2026-12-29, and older versions are in the Git history. A reason is given only where one was stated or is needed.

### Scope and project setup

1. The first milestone is the one in section 1, and it is done when the 10-question check passes. Labelled general knowledge comes later.
2. The Python core is built first, and the UI (User Interface) later. The later UI is a Tauri 2 desktop app with a Svelte and TypeScript frontend, with the Python core running locally beside it. It follows the design in section 6. A CLI (Command-Line Interface) exists from the start, for testing.
3. Linux and Windows come first, Mac later. Mobile is possible later.
4. The later milestones are listed in section 5. They do not change the first milestone.
5. The project uses Python 3.13, managed with uv. The code lives in `src/zambeel/`, and the command line uses argparse from Python's standard library. The first version number is 0.1.0.
6. Settings are in a TOML (Tom's Obvious Minimal Language) file: `~/.config/zambeel/config.toml` on Linux, and `%APPDATA%\zambeel\config.toml` on Windows. Without a file, defaults apply.
7. The order is steps 9 to 13, then step 8d, which stays required before real documents are allowed. Reason, in the project owner's words (2026-12-29): "The aim now is to get a working Zambeel that answers questions from the documents."

### Storage

8. Storage is SQLite with the sqlite-vec extension, behind a swappable interface. It needs no server or Docker, keeps everything in one file, and is close to the future wallet. sqlite-vec is pinned to exactly 0.1.9, because it has not reached version 1 and an update could change how it works.
9. Each document's full text is stored once, with its page starts and headings. A chunk stores only its start and end in that text. This saves space in very large collections, and citations work without the original file. Importing content that is already stored (decision 12) reads it again and replaces the old version, all at once. If anything fails, the old version stays (2026-12-29). Reason: this is simplest, and no outdated text is left behind after the readers improve.
10. The database file records its schema version, and the embedding model's name and version. Zambeel refuses to mix vectors from different models, because they cannot be compared. The schema version is now 3, because the text behind the vectors changed (2026-12-30, decision 21). The file is `~/.local/share/zambeel/zambeel.db` on Linux, and `%LOCALAPPDATA%\zambeel\zambeel.db` on Windows (2026-12-29). If Windows does not name its folder for this file or for the settings (decision 6), the command line uses the usual one (2026-12-29).
11. Chunks have up to 800 characters, with about 150 repeated in the next chunk. Cuts are made at the end of a line or between words. After search was tested in step 10, the project owner kept these values (2026-12-30). They are reconsidered only if step 13 shows wrong answers. For each question, the language model gets 8 passages, at most 5 of them from one file (2026-12-30).
12. Original pictures are stored separately from the wallet. The wallet stores only information, plus a link to the original file, document or picture. If that link is lost, Zambeel searches other possible sources, or asks the user to point to the new location. Decided on 2026-12-29 for imported files:
    - Two files are the same if their content is the same, compared by a fingerprint (SHA-256, Secure Hash Algorithm with 256 bits). The same content in several folders is stored once, but every place (path) is kept with its last modified date. Reason: paths are facts. In the project owner's words: "2024 and 2025 are factually different ... A user can ask, what was the policy in 2024 vs does it still apply in 2025?" The project owner confirmed that this also holds for files with different names: the text and vectors are stored once and point to every place.
    - If a file is opened through a link (a symbolic link to a file or folder), the path of the link is stored as well as the path of the real file. Reason: the folder of the link can matter, for example 2025. Other ways to write the same path on Windows (short names, drive letters of network drives) are not links, so only the real path or network path is stored (2026-12-29). Step 9 records one known exception.
    - When known content is imported again, the import always lists the other places that are kept.
    - A file with other content is always a different document, whatever its name, and is saved with its path and last modified date. There is no overwrite question, and an import never deletes another document. The import says what was replaced and what stays. If files with the same name but other content are stored, it lists them with path and date, and says that nothing changed there.
    - Search results and the prompt include the path and last modified date of each passage's file, as untrusted data, so that questions like the one above can be answered (steps 10 to 12).
    - If several stored files could be meant, results show the most likely file first, followed by something like "other files you may have meant ..." (steps 10 and 12). For now, the list under an answer contains files that share at least half their words with a cited file (2026-12-30).
    - If files contain similar content, the question decides which one is used (steps 11 and 12). If it names a year or file, Zambeel uses the matching file. If it names none, Zambeel prefers the newer one and points out that the other exists. "What changed?" uses both versions.
    - To decide which file is newer, Zambeel uses the year in the text first, then a year in the file or folder name. It uses the last modified date only if there is no year, and says so, because that date only shows when the file was saved (2026-12-30).
    - A year can be only in the folder name. The language model therefore gets the path of each passage, and files with the year of the question come first (2026-12-30).
    - For now, the language model sees the passages of similar files side by side and points out differences. The only automatic check is the comparison of words above. Full recognition of versions comes later, see "Old and new versions" in section 5 (2026-12-30).

### Test data and tests

13. Test documents are invented, because no real personal documents go in the repository: one PDF and one DOCX in German, and one of each in English, in `tests/fixtures`. Each has at least 3 pages with similar-looking dates, amounts and clauses. For step 10, an invented pair for 2024 and 2025 is added, with similar text and some changed facts, because none of these four documents has such a pair (2026-12-29). Decided on 2026-12-30:
    - The pair is in Romanian, in very simple sentences, to see whether Zambeel can handle that language too. The files are DOCX: `tests/fixtures/biblioteca_2024.docx` and `tests/fixtures/biblioteca_2025.docx`.
    - One file uses the older form of the Romanian letters ș and ț (with a cedilla: ş, ţ), the other the current form (with a comma: ș, ț), because real files contain both.
    - The topic is the rules of an invented library. The year is only at the top of each file, so the passages with the facts do not contain it. This is on purpose.
14. There are 18 practice questions for tuning: 8 about the four documents (6 answerable, 2 unanswerable), and 10 about the pair of decision 13. The 10 are 5 questions, each asked in Romanian and in English (2026-12-30): a control question whose answer is the same in both years (it tests only the language), one for 2024, one for 2025, one without a year, and one "what changed?". There are also 10 final questions (6 answerable, 4 unanswerable), which are used only for the final check. Two of the practice questions ask about exact details (§ 11 and a membership number), one in German and one in English. The project owner approved these two (practice-7 and 8) and the 10 about the pair (practice-9 to 18) on 2026-12-30. Every question group covers German and English, except the questions about the pair, which are in Romanian and English (2026-12-30). A question may be in one language while its answer is in a document in the other, in both directions. About 12 more cross-language questions, which measure wrong refusals before and after the change in step 12, are in their own file, `tests/fixtures/translation_questions.toml`. Reason: the 18 practice questions stay comparable (2026-12-30).
15. Tests on GitHub Actions use a fake model, because they must not need Ollama. The 10-question check runs on the project owner's laptop.
16. The tests for unusual files hide the installed fonts, so that both systems check the same case. One extra test, only on Windows, reads the box with the real font.

### Privacy and models

17. Real documents stay out of Zambeel until wallet encryption is decided and the first entry of section 5 is done. This milestone stores text unencrypted.
18. Text never leaves the computer without permission. Online models are allowed, but are not the default. AI (Artificial Intelligence) models are downloaded only with the user's permission. The project owner allowed the download of `bge-m3` on 2026-12-30, for the comparison in step 10, and of `qwen3.5:9b` on the same day, for step 11. Both are downloaded. In this milestone there is no permission setting yet, so Zambeel refuses models that Ollama runs on other servers, and does not use proxies or redirects to reach Ollama.
19. Online permission is a later setting with three choices: disallow, ask every time (per file or per chat), or allow until disallowed. The default is "disallow".
20. Zambeel never installs packages by itself while it runs. New packages are added only during development, after review.
21. The embedding model is `bge-m3`, on the CPU (Central Processing Unit). It was chosen on 2026-12-30 and is now the default, because it ranked the expected passages best in step 10. It replaces the starting model `qwen3-embedding:0.6b`. The language model is `qwen3.5:9b`. Both are set in configuration. Vectors are made from the filename, the title and the passage, because a passage often does not say which year or file it belongs to. The stored text and quotes stay unchanged. There is no instruction before questions (2026-12-30). After a change, Zambeel makes new vectors from the text it already stores, so the original files are not needed and no knowledge is lost (2026-12-29, built later, see section 5). Changing the language model needs no re-indexing. A model is never changed automatically (2026-12-29). It changes only through a planned update of the feature, or when the user explicitly chooses another version, and the pros and cons are explained first. Today Zambeel refuses to import with another version of the embedding model, explains why, and says not to delete the old database. For the later change of the embedding model, the project owner wishes (2026-12-29): "if possible plugin two ollama models until the migration is complete and old db can be safely deleted or the user decisively deletes it." Section 5 explains this under "Swappable language model".
22. Zambeel talks to Ollama with Python's standard library, because only simple requests are needed. This stays so after step 11, unless the project owner decides otherwise. Texts that are too long for the embedding model cause an error and are never cut silently.

### Search and answers

23. Every citation stores the filename, exact passage and character offset, plus the page for PDFs and the section heading where available. For an unreadable place in a Word file, an answer names the filename and the section heading, because Word files store no fixed page numbers.
24. English is the primary language, but a question can be in any supported language. Answers and refusals are in the language of the question, or in the language the user asks for. If either language is not supported, Zambeel says so and asks for a question in one of the languages it has learned. This also applies when a question in an unsupported language asks for an answer in a supported one (2026-12-30). It does not list the languages, and only says that English is preferred (changed on 2026-12-30). For now, the languages are German, English, Spanish, French and Chinese, plus Romanian for the test documents of decision 13. More work on languages comes later (2026-12-30). Reason for Spanish: a Spanish question had been refused only because of our own list. The model names two languages, that of the question and that of the answer, and code checks both (2026-12-30, built in step 12). Reason: this chooses the fixed "I don't know" sentence, and also notices when someone asks for an answer in an unsupported language.
25. Every result has a status in the code: answered, refused, unreadable or unsupported. It is never detected from the wording. "Unsupported" means that the language is not supported (decision 24), and its message is in English (2026-12-30). "Unreadable" means that the right place was found, but the fact that was asked for cannot be read. Zambeel then says so and shows the passage, which keeps its � mark. It adds a guess only if other text supports it. A guess is clearly labelled, gives its reasoning, is shown separately from the cited facts, and is never stored as a fact. Reason: always refusing hides that the right place was found, and a normal answer can make a guess look like a fact.
26. All warnings of a document are stored with it (step 9) and shown every time it is queried (steps 10 to 12), also when the result is "I don't know" or unreadable.

### Reading files

27. PDF files are read with pypdfium2 and DOCX files with python-docx, not Docling. In the step 5 comparison, only these two reproduced all four test documents exactly and in order. PyMuPDF is not used, because it is under the AGPL (Affero General Public License) or a paid licence.
28. Later, Zambeel should read all the most common document formats. The first milestone reads PDF and DOCX only.
29. Text must never be ignored, and silent loss of information is unacceptable for real documents. Such findings, like security problems, come to the project owner before the commit. Until step 13 is done, decision 45 says which of them are fixed and which are only recorded. Losing a hidden character is acceptable, because it is meant to be hidden.
30. In Word files, tracked changes are read as if accepted, with a warning. A table whose rows are all deleted, or whose cells are all marked as deleted, is ignored as if it never existed.
31. In Word files, footnotes, endnotes and text boxes are read, and each different header and footer once. Text in shapes pasted from PowerPoint or Excel is also read (step 8c). Text in charts and SmartArt diagrams, automatic numbers and bullets in pasted shapes, and descriptions (alt text) of pictures follow in step 8d, after step 13.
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
45. Until step 13 is done, new findings about the PDF and DOCX readers are recorded in section 5 and not fixed, unless one of the six test documents is read wrongly (the four first ones and, since 2026-12-30, the Romanian pair) or it is a security problem. Silent losses of information, which stay unacceptable for real documents (decision 29), are recorded in its first entry. All others, such as findings about fonts and symbols, are recorded under OCR. Findings in other code are handled as in decision 58. Reason: the goal is a working Zambeel first.
46. Later, unreadable places are handled in this order: (a) normal code reads the file, as today; (b) a local vision model looks at a picture of the page; (c) if that fails, Zambeel asks for permission to send only that part to an online model. Parts (a) and (b) come before real documents are allowed, and part (c) later.
47. Word files have no fixed pages, so there is no page picture. An unknown symbol is drawn alone with its font, if the font is available, and shown to the local vision model. If the font is missing, the � stays, and Zambeel asks the user what it says, or for a PDF of the file.
48. Before real documents are allowed, these must be solved: two known silent losses (a missing character in a normal font, and the euro sign in SymbolMT), step 8d, and every silent loss recorded in section 5. The euro sign is critical and must be read correctly, and errors that are not marked must also be found. For this, Zambeel may check every PDF page, even if imports get slower. The order of the other later milestones, including the rest of OCR (Optical Character Recognition), is undecided.
49. The local vision model is built in any case. It counts as the OCR step for unreadable characters. A test compares it with pypdf (a pure Python PDF library, BSD-3-Clause), and the project owner then decides whether pypdf is added, which needs the compliance agent. The test covers symbols, missing characters and the euro sign, and whether each method shows that the PDF itself states a sign. Only uncertain signs are then marked with �. Without pypdf, uncertain signs stay marked. PaddleOCR-VL can be a candidate in the test.
50. If conflicts remain after that test, Zambeel infers the most expected reading. This is only the last resort, and the result always stays visible as a labelled guess.

### Pictures and knowledge from models

51. Zambeel infers what pictures and diagrams show and stores that as knowledge, with the local vision model, before real documents are allowed. A picture that can be displayed is displayed. Pasted pictures in Word files go directly to the model. There is no warning because a file contains pictures, and until they can be read they are ignored without a message.
52. Text in a picture is direct knowledge. People and items are classified. A person is classified as "a person", and a name is added only if the user gives it. Perhaps later also elderly, young, girl, boy, man, woman, children and so on.
53. "Read by a model" is a third kind of information, besides fact and guess. It keeps that label as its source and is shown beside the passage. The original text keeps its mark.
54. Knowledge from a model needs no confirmation, and reading and storing happen in the background. Undecided files and pictures go into a separate notification bucket, which the user can go through in their free time. If the user clears it without reviewing, clearly read text and the link to the original are kept, and guesses are also kept, with a warning to verify the information.
55. If the vision model is ready before the desktop app, the review works through a simple command, such as `zambeel review`.

### Working rules

56. Only the first milestone is planned in detail, with step 8d as the one exception. Each step fits in one pull request and teaches one main idea.
57. A pull request is merged as soon as its tests pass on both systems. The next step's branch starts by marking the previous step as done in this plan, so the plan on `main` is one step behind.
58. The main chat writes the code, without a builder agent. The reviewer agent runs before every commit with code. The compliance agent also runs when a commit adds a package, AI model, test document or network code. Every finding is shown to the project owner before the commit. High findings are fixed first, and postponed ones are recorded in this plan. Exception until step 13 is done: findings about reading files follow decision 45. This saves tokens, while an agent that did not write the code still checks it.
59. Before every fix, Claude explains the options and asks the project owner. The most convenient fix is not always the right one.
60. All measured results are kept in a separate research log, `docs/FINDINGS.md`, with raw data and scripts in `docs/findings/` (2026-12-30). Every comparison, trial and evaluation, including step 13, adds an entry with the date, question, setup, result, limits and decision. For now, both stay private and out of Git through `.gitignore`, until the project owner decides otherwise (confirmed on 2026-12-30).

### Critical changes

Only reversals that matter are listed here.

| Date | Before | Now | Why |
|---|---|---|---|
| 2026-12-29 | Text never leaves the computer (2026-12-28). | It may, but only with permission (decisions 18 and 19). | Online models are allowed as an option. The project owner stated no further reason. |
| 2026-12-29 | pypdf was the fixed solution for uncertain symbols in PDFs. | The local vision model is built in any case, and a test decides whether pypdf is added (decision 49). | The two are compared before choosing. The project owner stated no further reason. |
| 2026-12-29 | What a model read was stored as a fact only after the user confirmed it. | No confirmation is needed. It happens in the background, with a bucket for undecided cases (decision 54). | Nobody can confirm thousands of files. |
| 2026-12-29 | Silent loss of information was always brought up for fixing before the commit. | Until step 13 is done, it is recorded and may wait. It stays unacceptable for real documents (decisions 29 and 45). | The goal is a working Zambeel first. |
| 2026-12-29 | With similar files, only the newer content was quoted as fact. | The question decides which file is used (decision 12). | The old rule would have blocked questions about an earlier year. |
| 2026-12-30 | Answers were only in English or German. | They are in the language of the question or the one the user asks for, if it is supported (decision 24). | The project owner stated no reason. |
| 2026-12-30 | One quote that is in none of the passages hid the whole answer. | All quotes are shown, each with its source and date if available. An invented one is marked, and a line says that part of the answer has no proof (step 12). | The project owner stated no reason. |

---

## 3. Steps for the first milestone, and step 8d

A step is marked done only when there is evidence, such as a passing test run. Every step from 3 onwards must also pass on GitHub Actions, on Linux and Windows.

### Steps 1 to 11: done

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
- **Still needed:** sqlite-vec by default compares a question with every stored vector, and vectors take more space than text. Very large collections (hundreds of thousands of documents) may later need smaller vectors, or another storage behind the interface.

**Step 8: Create embeddings** (2026-12-28)

- **Goal:** an embedder interface with an Ollama version on the CPU and a predictable fake for tests. The model name comes from configuration.
- **Evidence:** pull request #12, run 52230133236: 57 tests passed on both systems. On the laptop, the real-model test passed with vectors of 1,024 numbers and no graphics memory used.

**Step 8b: Read files safely and completely** (2026-12-29)

- **Goal:** the PDF and DOCX readers never lose text silently, and damaged or harmful files do not crash Zambeel.
- **Evidence:** pull request #14, run 52435004519 (commit 0544af4): 203 passed and 1 skipped on Linux, 204 passed on Windows, and 1 more deselected on each. The project owner decided to skip a planned third review of the final code.
- **Still needed:** the known gaps in section 5, and the limits of decisions 32 and 33.

**Step 8c: Read automatic numbers in Word files** (2026-12-29)

- **Goal:** the DOCX reader adds the numbers and bullets that Word creates itself, before the text they belong to (decisions 35 to 41). It also reads the text in shapes pasted from PowerPoint or Excel (decision 31).
- **Evidence:** pull request #15 is merged, run 52454700015 (commit cd1bb88): 286 passed and 1 skipped on Linux, 287 passed on Windows, and 1 more deselected on each, as checked on GitHub by the main chat.
- **Still needed:** the two postponed review findings (step 8d), and numbers from old Word fields (decision 41).

**Step 9: The import command** (2026-12-30)

- **Goal:** `zambeel import <file>` reads, chunks, embeds and stores a document with its path, last modified date and warnings, and says what was replaced and what stays (decisions 9, 12 and 26). The code is in `src/zambeel/importer.py`, with its tests in `tests/test_importer.py`.
- **Evidence:** pull request #16 is merged (commit 6d4365b), run 52639578596: 321 passed and 1 skipped on Linux, 316 passed and 6 skipped on Windows, and 1 more deselected on each, as reported by the main chat. On the laptop, all four test documents were imported with the real Ollama model.
- **Known limits (all low).** The project owner accepted the first on 2026-12-29, and approved on the same day that small findings go into this plan:
  - After changing into a linked folder in the terminal, a relative path stores only the real file's place, not the link's. The document is still stored.
  - A link such as `rent.pdf` to a real file without an extension is refused with "only PDF and DOCX files are supported", because the reader is chosen by the real file's name. Possible fix: choose the reader by whichever of the two names has a supported extension.
  - Windows can make single folders distinguish upper and lower case. If `Rent.pdf` and `rent.pdf` in such a folder have the same content, only the last imported place is kept. This is very rare, and no text is lost.

**Step 10: Search, and compare the embedding models** (2026-12-30)

- **Goal:** `zambeel search "<question>"` lists the closest chunks, grouped by file, with every place, date and warning. The most likely file comes first, then "Other files you may have meant:" (decision 12). It was used to choose the embedding model (decision 21).
- **Evidence:** pull request #17 is merged (commit a4c978f), run 52669851552: 344 passed and 1 skipped on Linux, 339 passed and 6 skipped on Windows, and 1 more deselected on each, as reported by the main chat. On the laptop, the Ollama test passed with `bge-m3`.
- **Licence:** `bge-m3` has the MIT licence, according to the [publisher's page](https://huggingface.co/BAAI/bge-m3), checked on 2026-12-30. The licence text that Ollama installs does not name the copyright holder. This matters only if Zambeel ever distributes the model.
- **Comparison (laptop, 2026-12-30):** 43 passages and the 16 answerable practice questions. "First" can be 14 at most, because the two "what changed?" questions need two passages. For the control question, the passage from either file counts.

| Variant | Expected passage first | All expected passages in the best 5 |
|---|---|---|
| `qwen3-embedding:0.6b` | 9 | 15 |
| the same, with name and title | 11 | 15 |
| with instruction | 8 | 15 |
| with instruction, name and title | 9 | 15 |
| `bge-m3` | 11 | 15 |
| **`bge-m3` with name and title (chosen)** | **14** | **15** |

- **Details for the chosen variant:**
  - All German, English and cross-language questions: first. The Romanian control question: first in both languages.
  - Exact details: § 11 and the membership number first. `qwen3-embedding` had § 11 at rank 7 or 8.
  - Questions that name a year: the right year first in all 4, but in only 1 of 4 without name and title.
  - Questions without a year: the newer file first in both. This may be chance, because search has no rule for dates.
  - "What changed?": ranks 6 and 2 in Romanian, 3 and 1 in English.
  - Time to embed all passages, measured once: 15 s, and 31 s for `qwen3-embedding`.
  - The real import and search code gives the same ranks.
- **Known limits:**
  - The set of practice questions is small, so the result is a sign, not proof. Section 7 lists published figures for comparison.
  - The vectors contain neither the folder nor the other names of the same content, only the name that was imported last. Search alone therefore finds a year only through the filename, title or passage. Step 11 adds the path (decision 12).
  - The first heading is used as the title, but it is not always one.
  - A stored place can be out of date, because the file there may now have other content. Results must not suggest that the path still holds the quoted text.
  - For a computer, the two forms of ș and ț are different characters. Results for the pair can differ because of the letters alone, and an exact keyword search would treat them as different words.
  - Search loads the whole document for every match, which may need improving.
- **Not needed now (2026-12-30):** hybrid search, which adds keyword search through FTS5 (SQLite's built-in full-text search). Reason: the chosen variant found both exact details first.

**Step 11: Answer from the retrieved passages** (2026-12-30)

- **Goal:** `zambeel ask "<question>"` answers from the retrieved passages (decision 11), in the language set by decision 24, with a language model behind an interface. The code is in `src/zambeel/answers.py` and `src/zambeel/ollama.py`.
- **Evidence:** pull request #18 is merged (commit f4081d7), run 52678987664: 376 passed, 1 skipped and 2 deselected on Linux, 371 passed, 6 skipped and 2 deselected on Windows, as reported by the main chat. Both Ollama tests pass on the laptop.
- **Licence:** `qwen3.5:9b` has the Apache 2.0 licence, according to the [publisher's page](https://huggingface.co/Qwen/Qwen3.5-9B) and the licence file installed with it. The compliance check (2026-12-30) also confirmed that text goes only to 127.0.0.1.
- **How it works:**
  - The model also gets the first 300 characters of each file, because a year may be only there.
  - The context window is 16K tokens. A text that is too long gives an error and is not cut.
  - The 4 closest passages are always included. The other places go first to files with the year of the question in their path.
  - Passages, paths and dates are marked as data, and the model gets no tools or network access, because documents can contain hidden instructions.
  - The model names the language of the question freely, as a short code, and code checks it. With a short list to choose from, it took Spanish for Romanian.
  - The model gives the quotes before it decides between answered and refused. The instructions say that translating is allowed, and that a year in the name, path or first lines counts for the whole file.
  - Thinking first is off, because it took about 1 to 1.5 minutes per question.
- **Postponed findings, no step chosen yet:**
  - A very long answer ends with an error. It should suggest a narrower question.
  - A file stored in hundreds of folders could make the prompt too long. Limit the number of paths.
  - Two invisible characters that Persian and some Indian languages need are removed from the output.
- **Results on the laptop (2026-12-30, reported by the main chat):**
  - **Practice questions:** after the fixes, all 18 were right again with the real code and models: 16 answered and 2 rightly refused, as judged by the main chat. They were last run before Spanish was added to the list, which changed nothing in what the model receives.
  - **Quotes:** 24 of 25 were exactly in the passage they name.
  - **Languages:** French and Chinese questions worked. Yoruba was reported as unsupported. The English question that asks for a German answer was repeated after an earlier language change and worked. A test now covers every allowed language.
  - **Spanish trial:** of six Spanish questions about the Romanian, German and English documents, 5 were right and 1 was wrongly refused. The model believed that it may not translate a Romanian document (step 12). The trial is in the research log (decision 60).
  - **Speed:** about 3 to 8 seconds per answer. In the trial before, the very first answer took about 1.5 minutes. The model is fully on the graphics card (6.0 GB).
  - **Limit:** the instructions were tuned on these same questions, so this is a sign, not proof.
- **Known limits:**
  - A question in Hawaiian is still taken for English, so Zambeel does not say "not supported". Decision 24 is therefore only partly met.
  - An unsupported question shows no file warnings, because no document is used for an answer.
  - The model applies the order for the newer file (decision 12), so the tests with the fake only confirm that the rule is in the instructions.

### Step 12: Verified citations and refusals

- **Status:** ready for its commit and pull request since 2026-12-30, on the branch `step-12-citations`, but not merged yet. The findings of the first three reviews are fixed, and the four low ones of the fourth are postponed. The step is marked done only after its tests pass on Linux and Windows and the pull request is merged.
- **Local tests (2026-12-30, reported by the main chat):** 538 passed, 1 skipped and 3 deselected. The 3 deselected tests need the real models, and they pass on the laptop.
- **Code plan, approved by the project owner (2026-12-30):**
  - New `src/zambeel/citations.py`: finds each quote in the stored text and looks up its page and section.
  - `src/zambeel/answers.py`: checks the quotes and both languages, and holds the fixed sentences.
  - `src/zambeel/cli.py`: shows the sources.
  - New `tests/test_citations.py` and `tests/fixtures/translation_questions.toml` (decision 14).
- **Goal:** every result has the status answered, refused, unreadable or unsupported (decision 25). An answer shows its citation, with the exact passage in the document's original language, and the path and last modified date of its file. If several files could be meant, the most likely comes first, then "other files you may have meant ..." (decision 12). An unreadable result says that the fact is unreadable, shows the passage with its citation, and adds a labelled guess only if other text supports it. A refusal says "I don't know" in the language set by decision 24.
- **Reason:** source traceability and abstention (declining to answer without support) are core requirements. Checking a status is reliable, and searching for a phrase is not.
- **Main idea:** never trust model output blindly. The model returns structured data, and code checks it.
- **Check:**
  - Tests with the fake cover a valid citation, an answer whose quotes are all invented, a missing citation, and a model that declines. Only the first has the status answered, and the others are refused.
  - If the model refuses with a real quote, it is asked exactly once more. A second refusal has the status refused. Other replies are not asked again.
  - An answer with two real quotes shows both, each with its own source and last modified date.
  - An answer with one real and one invented quote has the status answered. The real quote has its source and date. The invented one is marked "Not found in your documents" and has no source or date. The line "Part of this answer has no proof in your documents." is under the answer.
  - Two more tests have the status answered: a real quote from another passage than the one named gets the corrected source, and a quote from the start of a file gets the right page and section.
  - A test confirms that the fixed "I don't know" sentence exists in every supported language, and that the model's own text is not shown.
  - Two tests cover a fact that is itself unreadable, with and without other text that supports a guess. Both have the status unreadable, the quoted passage keeps its �, and only the first shows a guess, labelled and separate from the cited facts.
  - A cross-language answer keeps its passage in the original language.
  - With two similar files in the folders 2024 and 2025 (decision 12):
    - A question about 2024 is answered from the 2024 file, with its path and date, and the other file is listed after it.
    - A question without a year or file is answered from the 2025 file, and the answer points out that the 2024 file exists.
    - "What changed?" is answered from both files, with a citation from each.
  - When a quote starts after a page or heading change inside its chunk, the citation still shows the right page and heading.
  - Refusals are tested for an English question, a German question, and an English question that explicitly asks for a German answer. No code detects a refusal from its wording.
  - A test with the fake confirms that a question in a supported language that asks for an answer in an unsupported one has the status unsupported (decisions 24 and 25). A second test confirms the same for a question in an unsupported language that asks for an answer in a supported one.
  - Answered, refused and unreadable results each show all stored warnings of the files involved (decision 26).
  - On the laptop, the results for all 18 practice questions are recorded, and separately the wrong refusals among the cross-language questions, before and after the change.
- **Required:** the filename, path, last modified date, page and position in a citation come only from storage, never from the model. A chunk stores only the page and heading where it starts, so a citation looks them up at the quote's exact position in the document.
- **Required:** filenames, paths and other stored text can contain control characters, so they are printed only through the function that removes them (`show` in `src/zambeel/cli.py`). Each quote is printed on one line, so that a document cannot imitate a source (decided on 2026-12-30). Line breaks in the quote are shown as spaces.
- **Required:** if a quoted passage contains �, the answer says so and names the place: the page for a PDF, or the filename and section heading for a Word file (decision 23). The passage keeps its �, and a guess is never stored as a fact (decision 25).
- **Also check:** the model may quote ș and ț in the other form than the file uses (decision 13), so an exact comparison would reject a correct quote. The passage shown always keeps the letters of the file.
- **Also check:** headings inside table cells or text boxes can lead to a wrong heading in a citation. Fix this if a test document is affected or the cause is in the citation code. Otherwise record it (decision 45).
- **Decided by the project owner (2026-12-30):**
  - If a quote is real but in another passage than the model names, code finds the right passage and corrects the source. In step 11, 1 of 25 quotes was not exactly in the passage it named.
  - An answer with several quotes shows all of them, each with its source and date if available. The project owner rejected the proposal to hide an answer when only one of its two quotes is real.
  - An answer with one real and one invented quote is shown in full. The invented quote is marked "Not found in your documents", and a line under the answer says "Part of this answer has no proof in your documents."
  - A quote from the start of a file (the first 300 characters, step 11) is accepted, because the text is really in the file. Code looks up its page and section.
  - "I don't know" is a fixed sentence written by Zambeel in each supported language, not the text of the model.
  - The model names the language of the question and that of the answer, and code checks both (decision 24). The language of the answer chooses the fixed sentence.
  - A question in an unsupported language is not answered, even if it asks for an answer in a supported one (decision 24).
  - An answer without any real quote is not shown. The status is refused, with the fixed "I don't know" sentence.
  - The date shown is the last modified date of the file. In `ask` and `search` it is written as "last changed on <date>" instead of "version of <date>".
  - If the model refuses but gave a real quote, Zambeel asks it once more. A second refusal gives "I don't know". Reason: in the saved runs, only wrong refusals contained real quotes. There were only two such questions, so this is a sign, not proof (F10 of the research log). This is the reason the project owner was given when approving it.
  - The instruction also says that a refusal has no quotes, and that a fact in another language or currency, or from several years, is still an answer.
  - If a dash and a space stand directly before a quoted number ("- 900 euros"), the dash is shown with the quote, because it can be a minus or a point in a list.
- **Limit:** the model names each passage it used and quotes it, and code checks the quotes. This proves that a quote exists, not that the answer is correct, which is why step 13 is needed. If only some quotes are real, part of the answer may have no support.
- **First review (2026-12-30):** it found 2 high, 6 medium and 5 low problems. The project owner approved fixing them, and they are fixed in the code, as reported by the main chat:
  - A quote that cuts a number is rejected.
  - Unreadable text next to a quote is shown with it.
  - Other ways to write the same text are recognised.
  - The status unreadable needs a real quote that contains �.
  - Each text from the model is printed on one line, so it cannot imitate a source.
- **Second review (2026-12-30):** it found 1 high, 3 medium and 2 low problems. All are fixed on the project owner's approval, as reported by the main chat:
  - The page and section come from the quote itself, not from unreadable text shown before it.
  - An error with unreadable text and accent marks is fixed.
  - More quotes that cut a number or a word are rejected.
  - Files that are very long, or made to slow Zambeel down, no longer make the comparison slow.
- **Third review (2026-12-30):** it found no high, 2 medium and 2 low problems. All are fixed on the project owner's approval, as reported by the main chat. They concerned a minus before a currency, full-width Chinese signs, two rare hyphens, and curly quotation marks and apostrophes.
- **Fourth review (2026-12-30):** it found no high or medium problem. Its four low ones are postponed and not fixed now:
  - A minus is still lost in "-US$900", in "-Fr. 900" and after the number ("900,00-"). This must be handled before real bank documents are allowed (section 5, first entry).
  - A dash and a space before a full-width sign ("- ￥900") lead to a rejected quote, instead of a quote shown with its dash. This errs on the safe side.
  - If the name of a shared folder contains one of two named years, the years do not take turns for the extra passages.
  - If the second try fails with an error, the user sees the error instead of "I don't know".
- **Compliance check (2026-12-30):** the compliance agent checked `tests/fixtures/translation_questions.toml` and found no problem.
- **Final results on the laptop (2026-12-30, reported by the main chat, details in F11 of the research log):** 41 questions in three rounds, with the model loaded again before each round.
  - **Status:** the expected one in 41 of 41 questions in every round: 18 practice, 12 cross-language, 6 Spanish, and 5 about the language of the answer. The text was the same in all rounds.
  - **Quotes:** 126 were shown in the three rounds together, and none was invented.
  - **Wrong refusals:** among the 15 cross-language questions with an answer (10 new, 5 Spanish), 1 before the change and 0 after. This is a small difference, so it is a sign, not proof.
  - **Second try:** it was never needed, so it is only tested with the fake.
  - **Speed:** 2.4 to 10.5 seconds per question, without the search.
  - **Limits:** the main chat judged the answers, and the questions were also used for tuning. The expected status does not mean that every answer is exact, see the two weak answers in step 13.
  - **Earlier run:** before the last changes, one run wrongly refused the English question about the late fee (practice-16), although the model had copied both correct sentences. The reply can change after the model is loaded again, which is why there were three rounds.
- **Known limits of the quote check:**
  - Quotes with fewer than 3 letters or digits, such as "Nu.", are never accepted.
  - A part of a number in Chinese characters can be accepted, for example "四天" (4 days) from "十四天" (14 days).
  - In rare cases a good quote is rejected, when a number stands directly before a group of three digits.
- **Other files you may have meant** (decided by the project owner for now, 2026-12-30): this lists files that share at least half their words with a cited file. The two library rules share 69 percent, and all other pairs measured share at most 29 percent.
  - **Limits:** only files that the search found for the question are compared, and only the first 100,000 characters of each.
- **Finished:** the two postponed low findings from the final review of step 11. Both have tests, as reported by the main chat:
  - The model is asked for the two-letter language code, and three-letter codes such as "deu" are accepted too.
  - If a question names several years, the places for extra passages are shared between them.
- **New task (2026-12-30):** reduce wrong refusals because of translation, and measure it with the cross-language questions in their own file (decision 14), before and after the change. In the Spanish trial of step 11, this happened in 1 of 6 questions.
- **From the review of step 11:**
  - Compare quotes with the cleaned passage that the model saw, because "<" in front of a mark name (such as "<file") is replaced there. The citation still shows the stored text.
  - Test a document with a hidden instruction.
- **Proposal:** a refusal has no citation, so it shows the warnings of the files whose passages were retrieved.
- **Proposal:** do not translate the quoted passage in this milestone. The answer itself explains it in the answer's language.

### Step 13: The 10-question check

- **Status:** not started
- **Goal:** one command runs the 10 final questions with the real models and reports the result for each.
- **Reason:** this is the proof that the milestone is done.
- **Main idea:** end-to-end evaluation. Working parts do not guarantee a working whole.
- **Check:** on the laptop, at least 5 of 6 answerable questions are correct with the right citation, and all 4 others have the status refused. The result, model names and date are recorded here, with a full entry in the research log (decision 60).
- **Several rounds:** ask the final questions several times, and load the model again between the rounds. One run is not reliable, because the reply to the same question can change after the model is loaded again (step 12).
- **Open question, before the run:** how many rounds are there, and must every round pass the check?
- **Judge the answers, not only the quotes:** a real quote does not prove that an answer is right. Step 12 showed two weak answers that the quote check cannot find:
  - An answer said "um 9:00 Uhr" (at 9:00) instead of "bis 9:00 Uhr" (by 9:00).
  - The answer about the cat also cites a real sentence from the insurance that does not answer the question.
- **Count the second tries:** report how often the second try of step 12 runs, and check those answers by hand. It could turn a correct refusal into a wrong answer.
- **Before the run:** finish all tuning on the practice questions. Test the command itself with the fake model or the practice questions.
- **Open question, before the run:** is the Romanian pair of decision 13 in the database for the final check, or only the four test documents?
- **Proposal:** code checks the citations and the refused status, and the project owner judges whether each answer is correct. A citation is right when it names the expected file and contains the fact that answers the question.
- **Proposal:** record every run, including failures. If the check fails, reproduce the problem with new practice questions, fix it there, and then run the final check again. Change a final question only if it is wrong, and record why.

### Step 8d: Read text in Word charts and diagrams

Accepted by the project owner on 2026-12-29. It comes after step 13 and is required before real documents are allowed (section 5, first entry).

- **Status:** not started
- **Goal:** the DOCX reader also reads the text in Word charts and SmartArt diagrams, automatic numbers and bullets in pasted shapes, and the descriptions (alt text) of pictures.
- **Reason:** text must never be ignored (decision 29), and today this text is lost without a warning. Normal code can read it, without a vision model.
- **Main idea:** a Word file is a package of many parts, and the main text is only one of them.
- **Postponed from the review of step 8c**, for text in pasted shapes that has a symbol font set:
  - **Medium:** if a word is split over two text pieces right before a single accented letter, that letter is read as a symbol, without a warning. For example, "Men" + "ü" becomes "Men✓". Fix: check the neighbouring letters across the whole paragraph.
  - **Low:** a one-letter word looks like a symbol, and is read as one without a warning. For example, French "Loyer à Paris" becomes "Loyer → Paris". The text alone may not show which is right.
- **Check:** small invented Word files with a chart, a SmartArt diagram, a pasted shape with an automatic number and a bullet, and a picture with a description first reproduce each loss in a test. After the fix, each text is in the extracted text exactly once. Of the two postponed findings, the medium one is fixed and has a test, and the low one is decided with the project owner. A picture still causes no warning (decision 51), the limits of decision 32 still apply, and the existing tests still pass, on Linux and Windows. The text of the four test documents is unchanged, so that the result of step 13 stays valid.

---

## 4. Open questions

None of the numbered questions blocks the first milestone. The project owner will answer them later. These choices are scheduled inside a step, and are needed there:

- **Before step 13:** whether the Romanian pair is in the database for the final check.
- **Before step 13:** how many rounds the final check has, and whether every round must pass.

1. If an original file is deleted, should the source viewer show the stored passage instead? Decision 12 is related, but does not answer this.
2. Where should tasks and reminders appear in the app?
3. Who would run the online server: each user, or a service the project owner provides?
4. After going online, do the local and online copies stay in sync, or does the online one take over?
5. Is internet permission asked for each search, or set once in Settings? The setting in decision 19 may also answer this, but that is not confirmed.
6. Where do the original pictures live (decision 12)? The project owner has two ideas: connect to the user's existing photo libraries and albums, or use the main Zambeel folder, where pictures go from the inbox to Photos, and then into folders or albums by identified content.
7. How will the finished app get its model runtime and models? Today Ollama is a separate install, and the models are downloaded through it (`docs/CONTEXT.md`, section 9). The optional reranker would run from Python with Hugging Face Transformers, not Ollama. No step covers installers or packaging yet. In options 1 and 2, the models must be downloaded once while online, and only with the user's permission (decision 18).
   - **Option 1:** keep Ollama as a prerequisite. The app checks for it and explains how to install it. This is the current assumption.
   - **Option 2:** bundle Ollama with the app, and download the models on first run. This needs a binary for each platform.
   - **Option 3:** bundle everything, including the models. The installer would be well over 7 GB.
   - **(proposal, from Claude)** Option 1 for the first milestone. Decide on packaging when the desktop app step is planned.
   - **Before distributing an app:** check the licences of bundled parts. lxml (used by python-docx) contains two files without a licence, and its binary packages include a library under LGPL (Lesser General Public License).

---

## 5. Later milestones

The order is not decided, except that everything in the first entry comes before real documents are allowed.

- **Before real documents are allowed** (in addition to the encryption decision, decision 17):
  - Do step 8d: read text in Word charts and diagrams, and handle its two postponed findings. It comes right after step 13 (decision 7).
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
  - Before real bank documents: keep the minus in quotes such as "-US$900", "-Fr. 900" and "900,00-" (postponed from the fourth review of step 12).
  - **Newly found silent losses** are recorded here (decision 45). None are recorded yet.
- **OCR:** read scanned documents.
  - Send a part that the local vision model cannot read to an online model, only with permission. This comes after real documents are allowed (decision 46).
  - Read the font file included in a PDF, to find the real symbol behind a �.
  - **Other new findings about reading files** are recorded here (decision 45). None are recorded yet.
- **Labelled general knowledge:** add background from the model, clearly separated from cited facts. Without an internet search, Zambeel says that this knowledge may be outdated.
- **Internet search:** search the internet only with the user's permission.
- **Portable wallet:** decide encryption, schema versioning and export. The wallet stores only information, plus a link to each original (decision 12).
  - **(proposal, from Claude)** When the link to an original is lost, search for the moved or renamed file with its fingerprint. Step 9 already stores the fingerprint and uses it during import (decision 12). An edited file has a different fingerprint, so this search cannot find it, and the user is asked.
  - A wallet file received from someone else is untrusted, and is checked before use.
  - Deleted text must really be removed from the file.
  - Paths from another operating system must be handled. For example, a Linux path that is not valid text cannot be decoded on Windows.
- **Old and new versions:** recognise automatically that documents are old and new versions of each other, and let the user confirm (approved on 2026-12-29). Until then, step 12 only compares the words of files (decision 12).
- **Deleting documents** (decided on 2026-12-29): Zambeel does not delete the user's files. At most it moves them to a folder called "scheduled for deletion", where they stay for at least 6 months, unless the user explicitly chooses a hard delete.
- **More file formats:** read all the most common document formats (decision 28). The project owner named EPUB (Electronic Publication, an e-book format), Excel and PowerPoint as examples. The exact list is not decided.
  - **(proposal)** Candidate further formats: plain text, Markdown, HTML, CSV (Comma-Separated Values), RTF (Rich Text Format), OpenDocument files (ODT for text, ODS for spreadsheets, ODP for presentations), emails (EML, the email message file format), and the older Microsoft Office formats DOC (Word), XLS (Excel) and PPT (PowerPoint).
  - **(proposal)** Each format gets its own reader that produces the same document object as step 5, with its own test files.
  - **(proposal)** The document object will need places other than pages and headings, such as slide numbers, or sheet names and rows. Spreadsheet rows must keep their column titles.
  - Excel files of over 400 MB must work. They are read row by row, with their own limits (decision 32).
  - **(proposal)** Large tables may need direct database queries instead of one vector per row.
- **Classification and inbox folder:** detect document types and organise folders automatically. The user drops files into an inbox folder, and Zambeel sorts them. The details it saves depend on the document and are not a fixed list. Two examples:
  - **A receipt:** details such as shop, product and price.
  - **A reminder to submit a tax return:** details such as tax numbers, tax IDs (identification numbers), the reason and the deadline.
- **Organising files** (project owner, 2026-12-29): Zambeel moves files into its own folder structure and keeps it organised, or sorts the folders on the computer that the user has given permission for. In the project owner's words: "This is the entire purpose of Zambeel." The priority does not change: "let us first get a working zambeel asap."
  - **Consequence:** when Zambeel moves a file, it must update the stored place, and keep the earlier place as a fact (decision 12).
  - **(proposal)** Show the planned moves first, and make them reversible.
- **Cloud storage** (project owner, 2026-12-29): later, cloud storage is linked to Zambeel, so that it can sort documents there too, only with permission (decisions 18 and 19).
- **Plugins** (project owner, 2026-12-29): anyone can make plugins for Zambeel, to add custom features.
  - **(proposal)** Plugins are code from others, so they need permissions and a security design first. They must respect decisions 18 and 20.
- **Document assistance:** the language model does the necessary work for each document, as far as possible. It collects what it can, creates relevant tasks and deadline reminders, and tells the user what to do next, what is missing and what the consequences are. The rule in section 4 of `docs/CONTEXT.md` still applies: facts from the document are cited, and general knowledge is labelled.
- **Adding files in the chat:** paste or upload a file directly in the chat.
- **Languages:** support as many languages as possible, and read documents in any language. This cannot be guaranteed in advance. It depends on the models, and on OCR for scans, so each language needs its own test. Decision 24 sets the answer language and the languages supported for now. Step 11 lists one postponed finding and one known limit about languages.
- **Swappable language model:** Zambeel must also work without a graphics card, using a smaller model. Step 11 built the interface, and the model name is in configuration. What remains is the setting for users, and choosing and testing a smaller model.
  - Change the model, with the pros and cons shown first (decision 21). This covers the embedding model too, where Zambeel makes new vectors from the stored text, without the original files.
  - During a change of the embedding model, the old and new models both stay available, if possible (decision 21). The old database keeps working with the old model until all new vectors are made. It is deleted only when the change is complete and deleting is safe, or when the user explicitly decides to delete it. Check whether this is feasible when it is built.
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

- **First setup:** the app asks the user in simple words where their folders are, not in technical terms.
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

---

## 7. Research notes

Collected by the main chat on 2026-12-29. The figures are mostly the authors' own results on larger collections, so our own test documents decide.

- **Versions of a document (step 11):**
  - [VersionRAG](https://arxiv.org/abs/2510.08109): on 869 questions about software documentation, normal RAG was right in 34 to 58 percent, and version-aware RAG in 84 to 94 percent, depending on the language model.
  - [ClauseGym](https://dev.to/raihan-js/your-rag-has-no-idea-what-year-it-is-a-frozen-benchmark-for-version-leakage-1kf9): with yearly US regulations, the top result came from the wrong year in 80 percent, and in 0 percent with a strict year filter. The filter failed on all "what changed" questions.
- **Search and embedding models (step 10):**
  - [Anthropic](https://www.anthropic.com/engineering/contextual-retrieval): failed searches fell from 5.7 to 2.9 percent with keyword search plus a generated context for each passage.
  - [German MIRACL](https://wz-it.com/en/blog/best-embedding-models-german/): `bge-m3` scored 57.59 and `qwen3-embedding` 0.6B 54.21 (nDCG@10, a ranking score, higher is better).
  - [Qwen model card](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B): the instruction helps by about 1 to 5 percent.
- **Changing the embedding model (decision 21):** [Qdrant](https://qdrant.tech/documentation/tutorials-operations/embedding-model-migration/) describes old and new vectors side by side during a change, which supports the idea in decision 21.
