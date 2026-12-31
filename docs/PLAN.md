# Zambeel: Build Plan

This is the working plan. `docs/CONTEXT.md` explains the product. If the two disagree about current work, this plan wins.

**Current status:** steps 1 to 15 are done, including 8b, 8c and 14b. The first milestone was reached on 2026-12-30. Next comes a small version of connected facts, for purchases only (decision 65). Its steps 16a to 16e are approved (section 3). **Step 16a is ready for the project owner's review.** UI work runs in parallel since 2026-12-31 (decision 2, section 6). Step 8d comes later (decision 7).

**Change of direction (2026-12-31):** the project owner made the decisions 61 to 79. What is still open is in section 4.

Anything marked **(proposal)** was suggested by the planner or Claude and has not been decided by the project owner. The split into steps, their order and their checks are also proposals, except where section 2 decides them.

---

## 1. First milestone

Import a digital PDF (Portable Document Format) or DOCX (Microsoft Word) file, ask a question on the command line, and get a cited answer or "I don't know".

**It is done when** the 10-question check passes on the project owner's laptop with the real models, in each of three rounds (2026-12-30, step 13):

- **6 answerable questions:** at least 5 get the correct answer with the right citation.
- **4 unanswerable questions:** all 4 are refused, which means "I don't know" in the language set by decision 24.

**Reached on 2026-12-30** (step 13).

**Not in this milestone:** labelled general knowledge, real documents, and everything in sections 5 and 6.

---

## 2. Decisions

These are the project owner's decisions that are valid now. They were made from 2026-12-22 to 2026-12-31, or come from `docs/CONTEXT.md`, section 8. The list was merged and renumbered on 2026-12-29, and older versions are in the Git history. A reason is given only where one was stated or is needed.

### Scope and project setup

1. The first milestone is the one in section 1, and it is done when the 10-question check passes. Labelled general knowledge comes later.
2. Since 2026-12-31, the UI (User Interface) is built in parallel with the Python core. A second chat does this work (section 6). Before, the core came first and the UI later. Reason: to save time. The UI is a Tauri 2 desktop app with a Svelte and TypeScript frontend, with the Python core running locally beside it. It follows the design in section 6. Electron is only the fallback: what counts as a failure of Tauri is written down before the packaging test (decision 77), for example that the app cannot be installed on a clean Windows computer (2026-12-31). A CLI (Command-Line Interface) exists from the start, for testing.
3. Linux and Windows come first, Mac later. Formats are chosen now so that they also work on a Mac, but Mac is promised to users only after a test on one (2026-12-31). Mobile is possible later.
4. The later milestones are listed in section 5. They do not change the first milestone.
5. The project uses Python 3.13, managed with uv. The code lives in `src/zambeel/`, and the command line uses argparse from Python's standard library. The first version number is 0.1.0.
6. Settings are in a TOML (Tom's Obvious Minimal Language) file: `~/.config/zambeel/config.toml` on Linux, and `%APPDATA%\zambeel\config.toml` on Windows. Without a file, defaults apply.
7. The order is steps 9 to 13, then step 14 (warn about unread parts of Word files), step 14b (close the silent gaps in Word files) and step 15 (say when a fact is unreadable). Step 8d moves to later and is built together with vision, OCR (Optical Character Recognition) and the reading of charts and graphs (changed on 2026-12-30). Once step 14 is done, step 8d is no longer required before real documents are allowed (decision 48). Reason for doing steps 9 to 13 first, in the project owner's words (2026-12-29): "The aim now is to get a working Zambeel that answers questions from the documents."

### Direction since 2026-12-31

These decisions have the numbers 61 to 79, so that all older numbers stay valid. All were made on 2026-12-31. Background, as stated by the project owner and not measured: AnythingLLM already does what most RAG (Retrieval-Augmented Generation) apps do. It imports files, searches for similar text and answers with sources. In its documentation, no way was found to build up connected facts from files. That is where Zambeel can be better.

61. Zambeel is built for the public, not only for the project owner. Choices must consider other people's computers, including weak ones without a graphics card, and an easy installation.
62. Zambeel no longer has to be one portable file. It needs portability, which means three promises:
    - Move everything to another computer, also between Windows, Linux and Mac.
    - Back up and restore with one click.
    - Export the knowledge in an open format, so that nobody is locked in.
63. Zambeel stores people, things and events, and how they are connected, with a source for each fact. An invented example: a drone, its purchase and its later cashback.
64. The interface and features should be similar to AnythingLLM: chat, sidebar and a guided first setup. The structure is similar, but the simple words and the style of section 6 stay. The setup chooses a fitting model by itself and explains it simply. No code, texts or pictures are copied. More features like those of AnythingLLM come over time, and none is chosen yet.
65. Connected facts lead, and organising files comes later and uses them. A small version for purchases only comes directly after step 15, with invented files (step 16). The simple online version (decision 73) comes after it. Images and voice follow later.
66. "Move everything" (decision 62) always includes the knowledge, the stored text and the settings. The user chooses whether the original files are included, and sees the size first. Without them, answers still show the stored passage, and Zambeel finds files again by their fingerprint.
67. The stored data and the backups are encrypted. The export is readable by other programs, and Zambeel warns about this first. How the encryption works is not decided yet (question 34).
68. Each fact keeps its own copy of the quote, with the filename, date and place. If the original file is gone, the fact stays and says so.
69. A correction or a newer version of a file adds a new fact and overwrites nothing. The old facts are kept, unless the user explicitly asks to replace them or to forget something. Only such an explicit wish deletes, and then the text, quotes, facts and search data are really removed. A fact with another source stays. Zambeel says that older backups still contain the deleted data.
70. A fact from a model is stored without asking only if code finds its quote in the text. It gets the label "read by a model" (decision 53). A link between two facts is clear without asking only if both have the same order or invoice number. The user is asked only about unclear links, in the notification bucket, and Zambeel never calculates with an unclear link. What the user says or corrects is a source of its own.
71. SQLite and sqlite-vec stay, unless a test shows that they are clearly too slow. The facts are kept in SQLite in any case. The search data is part of the backup too, so that a rebuild is rarely needed.
72. The target for weak computers is 8 GB of memory without a graphics card, as a minimal version. In the long run, the weakest one is a mobile phone. Whether this is feasible is still open. A first measurement of `qwen3.5:4b` and `qwen3.5:2b` is done, but not on a real 8 GB computer (question 22).
73. The first online version is the simple one. Files and knowledge stay on the user's computer. Only the question, the matching passages, and the date and the start of the files with these passages go to an online model, and only after the user agrees (decisions 18 and 19). Before anything goes online, Zambeel must show exactly what is sent. **Exception:** with "Yes, until I turn it off" (decision 19), it does not ask again about going online, and each answer shows what was sent. Sanitizing has its own setting (decision 79). Folder names are left out, except years. A full version, which stores the documents of other people, is an idea and not decided.
74. The name "wallet" stays. Only the promise of a single file is removed. Zambeel gets a licence before the first public version. Which one is not decided yet.
75. **Files dropped into the chat** (reported by the UI chat):
    - **Not stored yet:** Zambeel asks if the file shall be stored. If yes, it is stored. If no, or without an answer, nothing is stored, and the file is discarded after the chat. Questions about it are possible before deciding. A chat ends with "New question" or when the app closes. "Discard" means Zambeel's copy, never the original.
    - **Same content already stored, also under another name:** Zambeel says "I already know this file, it is also in ..." and offers "Remember this place too". It never adds the place silently. It may name another workspace, but only with permission, like the search (decision 76). Every new file has the button "Look in other workspaces too", so the button itself reveals nothing. With the global setting on, Zambeel looks without asking.
    - **A newer version of a stored file:** Zambeel says so, and asks if the file really is a newer version. If it shall be stored, Zambeel reads it and adds the new facts. The older version and its facts are kept with their date (decision 69).
76. **Workspaces and folders** (reported by the UI chat):
    - There are workspaces, such as Home, Work, School and the user's own ones. Each has its own database.
    - A question first searches only its own workspace. If there is no answer, Zambeel asks if it may search the others, unless a global setting already allows it. The question has the buttons "Search this time", "Always" and "No" (confirmed by the project owner, reported by the UI chat). The results are shown under "From other workspaces". In the project owner's words: "searching in other databases is allowed but with permission in runtime or by a global setting." The global setting is off at the start. More details are open (questions 37 to 40).
    - A workspace reflects the real folder structure. The sidebar can open it for browsing, but does not need to list all files.
    - Existing folders can be used in two ways. **Link:** Zambeel sorts nothing and only stores the content in its database. **Import:** Zambeel copies everything into its own folder, sorts it there and stores it. Existing folders, such as Receipts, are kept, and files are classified by their folder. If a file seems to be something else, Zambeel asks or suggests.
    - Import only copies. Zambeel suggests that the user deletes the originals later, to save space and avoid duplicates, but never deletes them itself (question 42).
    - Before copying, a preview shows the number of files, the needed space and the folders.
    - New files in a folder that Zambeel has copied go into the inbox.
    - What Zambeel sorts alone can be undone.
77. The steps UI-1 and UI-2 go on, because they do not depend on tests. A small packaging test comes before UI-3: a tiny app with Tauri and Python, packaged on Windows. It waits until the design is approved, because it needs Node and Rust. The design is fine for now, but not final. In the project owner's words: "I said the design looks fine for now, we are still pondering other possibilities so I might change something." Node, Rust and the packaging test keep waiting for a named, approved version.
78. **Inbox** (reported by the UI chat):
    - It shows how many files are in the queue, and how many unreadable places each document has.
    - For each file, the user can answer, let Zambeel classify it, or skip it. If classifying is impossible, Zambeel asks again. Skipping means "do not ask me now": the text stays stored and searchable.
    - Skipped pictures go to a folder suggested by their name, otherwise to "Unsorted". A name from the user is used together with the content of the picture.
    - A document with very many unreadable places can be skipped as a whole.
79. **Sanitizing before anything goes online** (reported by the UI chat). In the project owner's words: "Let us sanitize everything before it goes online. Make it a feature, one click sanitize, and let user approve it. if it a document, change addresss, names, important numbers, anything identifiable. If it is picture with text, blur the sensitive information or the tool to the user to blur it."
    - It is a separate setting from the online permission, and is on by default. Whatever the online permission is, the sanitized result is shown for approval, until the user says it is fine. In the project owner's words: "regardless of the pemission, sanitizing will always come up unless user says it's fine."
    - After "It's fine, don't ask again", Zambeel still sanitizes, but no longer shows the result first. Each answer shows what was sent.
    - The order is: permission to go online, then sanitizing with approval, then sending. Permission and sanitizing each have their own "do not ask again".
    - **Built by the UI chat, not confirmed:** the date and the start of a file are sanitized and shown for approval like the rest.
    - Section 5 describes what must be built and measured first.

The stack stays the same until tests give a reason to change it. The conditions for real documents stay the same too (decision 17).

### Storage

8. Storage is SQLite with the sqlite-vec extension, behind a swappable interface. It needs no server or Docker. Today it keeps everything in one file, but this is no longer a reason for the choice (2026-12-31, decision 62). sqlite-vec is pinned to exactly 0.1.9, because it has not reached version 1 and an update could change how it works.
9. Each document's full text is stored once, with its page starts and headings. A chunk stores only its start and end in that text. This saves space in very large collections, and citations work without the original file. Importing content that is already stored (decision 12) reads it again and replaces the old version, all at once. If anything fails, the old version stays (2026-12-29). Reason: this is simplest, and no outdated text is left behind after the readers improve.
10. The database file records its schema version, and the embedding model's name and version. Zambeel refuses to mix vectors from different models, because they cannot be compared. The schema version is now 3, because the text behind the vectors changed (2026-12-30, decision 21). The file is `~/.local/share/zambeel/zambeel.db` on Linux, and `%LOCALAPPDATA%\zambeel\zambeel.db` on Windows (2026-12-29). If Windows does not name its folder for this file or for the settings (decision 6), the command line uses the usual one (2026-12-29). Today there is one database. When workspaces are built, each gets its own (2026-12-31, decision 76).
11. Chunks have up to 800 characters, with about 150 repeated in the next chunk. Cuts are made at the end of a line or between words. After search was tested in step 10, the project owner kept these values (2026-12-30). They are reconsidered only if step 13 shows wrong answers. For each question, the language model gets 8 passages, at most 5 of them from one file (2026-12-30).
12. Original pictures are stored separately from the wallet. The wallet stores only information, plus a link to the original file, document or picture. If that link is lost, Zambeel searches other possible sources, or asks the user to point to the new location. "Wallet" now means the knowledge that Zambeel stores, which no longer has to be one file (decision 62). Decision 66 says what happens to the original files when Zambeel moves to another computer. Decided on 2026-12-29 for imported files:
    - Two files are the same if their content is the same, compared by a fingerprint (SHA-256, Secure Hash Algorithm with 256 bits). The same content in several folders is stored once, but every place (path) is kept with its last modified date. Reason: paths are facts. In the project owner's words: "2024 and 2025 are factually different ... A user can ask, what was the policy in 2024 vs does it still apply in 2025?" The project owner confirmed that this also holds for files with different names: the text and vectors are stored once and point to every place. With workspaces, "once" counts inside each workspace, because each has its own database (2026-12-31, decision 76).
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
14. There are 26 practice questions for tuning: 8 about the four documents (6 answerable, 2 unanswerable), 10 about the pair of decision 13, and 8 added in step 13 (practice-19 to 26, 2026-12-30). The last 8 are six near misses, which ask for something similar to a fact in the documents and must be refused, and two questions with rounded amounts. The 10 are 5 questions, each asked in Romanian and in English (2026-12-30): a control question whose answer is the same in both years (it tests only the language), one for 2024, one for 2025, one without a year, and one "what changed?". There are also 10 final questions (6 answerable, 4 unanswerable), which are used only for the final check. Two of the practice questions ask about exact details (§ 11 and a membership number), one in German and one in English. The project owner approved these two (practice-7 and 8) and the 10 about the pair (practice-9 to 18) on 2026-12-30. Every question group covers German and English, except the questions about the pair, which are in Romanian and English (2026-12-30). A question may be in one language while its answer is in a document in the other, in both directions. About 12 more cross-language questions, which measure wrong refusals before and after the change in step 12, are in their own file, `tests/fixtures/translation_questions.toml`. Reason: the first 18 practice questions stay comparable (2026-12-30). The 28 practice questions about unreadable places of step 15 are also in their own file, `tests/fixtures/unreadable_questions.toml` (2026-12-31).
15. Tests on GitHub Actions use a fake model, because they must not need Ollama. The 10-question check runs on the project owner's laptop.
16. The tests for unusual files hide the installed fonts, so that both systems check the same case. One extra test, only on Windows, reads the box with the real font.

### Privacy and models

17. Real documents stay out of Zambeel until encryption is decided and the first entry of section 5 is done (confirmed on 2026-12-31). Decision 67 says what is encrypted. The condition is met only when the method is decided too (question 34). This milestone stores text unencrypted. A "trial stage" for private documents was proposed, and the project owner rejected it (2026-12-30). Testing continues with the test documents only.
18. Text never leaves the computer without permission. Online models are allowed, but are not the default. AI (Artificial Intelligence) models are downloaded only with the user's permission. The project owner allowed the download of `bge-m3` on 2026-12-30, for the comparison in step 10, and of `qwen3.5:9b` on the same day, for step 11. Both are downloaded. On 2026-12-31, the project owner also allowed the download of `qwen3.5:4b` and `qwen3.5:2b`, for a test without the graphics card (decision 72). In this milestone there is no permission setting yet, so Zambeel refuses models that Ollama runs on other servers, and does not use proxies or redirects to reach Ollama.
19. Online permission is a later setting with three choices. The default is "Never" (changed on 2026-12-31, reported by the UI chat):
    - **"Never"** (before: "disallow"): Zambeel stays offline and does not ask.
    - **"Ask me every time":** Zambeel offers "Allow for five minutes" and "Allow for the entire chat session".
    - **"Yes, until I turn it off"** (before: "allow until disallowed"): Zambeel does not ask again (decision 73).
    - **Built by the UI chat, not confirmed:** the five minutes count only for the open chat. If they end before the user approves, nothing is sent, and Zambeel asks again. "Never" ends all earlier permissions.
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
29. Text must never be ignored, and silent loss of information is unacceptable for real documents. Such findings, like security problems, come to the project owner before the commit. Losing a hidden character is acceptable, because it is meant to be hidden.
30. In Word files, tracked changes are read as if accepted, with a warning. A table whose rows are all deleted, or whose cells are all marked as deleted, is ignored as if it never existed.
31. In Word files, footnotes, endnotes and text boxes are read, and each different header and footer once. Text in shapes pasted from PowerPoint or Excel is also read (step 8c). Text in charts and SmartArt diagrams, automatic numbers and bullets in pasted shapes, descriptions (alt text) of pictures, embedded files and watermarks follow in step 8d, which comes later (decision 7). Until then, step 14 adds warnings about them.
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
43. In symbol fonts, in Word files and PDFs, common symbols are translated and the others are marked with �, with a warning. In shapes pasted into Word, a letter that may be a symbol is marked with �, also if it is a real tick or arrow, until the vision model can look at the page (changed on 2026-12-30, step 14b). The "ü" of "Kündigung" stays a letter. In Word files, U+F020 in a symbol font is read as a space.
44. A symbol whose meaning is not certain is marked with � instead of translated, because a false ticked box is worse than a mark. In PDFs, this applies when PDFium (the library behind pypdfium2):
    - does not know the symbol, and the PDF includes the font.
    - may have confused it with a normal sign. For the font SymbolMT, this is only partly met until the uncertain signs are handled (decision 49).
    - drops a symbol that stands alone in a symbol font that the PDF does not include.
    - gives only the number 32 for a space in a symbol font. A PDF can use that number for another symbol, so it stays marked until decision 49 is carried out, and is then read as a space where that is certain. An unnecessary mark for an invisible space is acceptable.
45. This exception has ended (project owner, 2026-12-30). New silent losses are shown to the project owner before each commit (decision 29). The exception was: until step 13 is done, new findings about the PDF and DOCX readers are recorded in section 5 and not fixed, unless one of the six test documents is read wrongly (the four first ones and, since 2026-12-30, the Romanian pair) or it is a security problem. Silent losses of information, which stay unacceptable for real documents (decision 29), are recorded in its first entry. All others, such as findings about fonts and symbols, are recorded under OCR. Findings in other code are handled as in decision 58. Reason: the goal is a working Zambeel first.
46. Later, unreadable places are handled in this order: (a) normal code reads the file, as today; (b) a local vision model looks at a picture of the page; (c) if that fails, Zambeel asks for permission to send only that part to an online model. Parts (a) and (b) come before real documents are allowed, and part (c) later.
47. Word files have no fixed pages, so there is no page picture. An unknown symbol is drawn alone with its font, if the font is available, and shown to the local vision model. If the font is missing, the � stays, and Zambeel asks the user what it says, or for a PDF of the file.
48. Before real documents are allowed, these must be solved: two known silent losses (a missing character in a normal font, and the euro sign in SymbolMT), steps 14 and 14b, and every silent loss recorded in section 5. Step 8d is no longer on this list (2026-12-30). Reason: with the warning of step 14, nothing is lost silently. The euro sign is critical and must be read correctly, and errors that are not marked must also be found. For this, Zambeel may check every PDF page, even if imports get slower. The order of the other later milestones, including the rest of OCR (Optical Character Recognition), is undecided.
49. The local vision model is built in any case. It counts as the OCR step for unreadable characters. A test compares it with pypdf (a pure Python PDF library, BSD-3-Clause), and the project owner then decides whether pypdf is added, which needs the compliance agent. The test covers symbols, missing characters and the euro sign, and whether each method shows that the PDF itself states a sign. Only uncertain signs are then marked with �. Without pypdf, uncertain signs stay marked. PaddleOCR-VL can be a candidate in the test.
50. If conflicts remain after that test, Zambeel infers the most expected reading. This is only the last resort, and the result always stays visible as a labelled guess.

### Pictures and knowledge from models

51. Zambeel infers what pictures and diagrams show and stores that as knowledge, with the local vision model, before real documents are allowed. A picture that can be displayed is displayed. Pasted pictures in Word files go directly to the model. There is no warning because a file contains pictures, and until they can be read they are ignored without a message. The one exception is pictures with a description in Word files: one warning per file, with their count (2026-12-30, step 14).
52. Text in a picture is direct knowledge. People and items are classified. A person is classified as "a person", and a name is added only if the user gives it. This rule is only for pictures: names in a text may be stored with their source (2026-12-31). Perhaps later also elderly, young, girl, boy, man, woman, children and so on.
53. "Read by a model" is a third kind of information, besides fact and guess. It keeps that label as its source and is shown beside the passage. The original text keeps its mark.
54. Knowledge from a model needs no confirmation, and reading and storing happen in the background. Undecided files and pictures go into a separate notification bucket, which the user can go through in their free time. If the user clears it without reviewing, clearly read text and the link to the original are kept, and guesses are also kept, with a warning to verify the information.
55. If the vision model is ready before the desktop app, the review works through a simple command, such as `zambeel review`.

### Working rules

56. Only the first milestone is planned in detail, with steps 14, 14b, 15, 8d and 16a to 16e as the exceptions. Each step fits in one pull request and teaches one main idea.
57. A pull request is merged as soon as its tests pass on both systems. The next step's branch starts by marking the previous step as done in this plan, so the plan on `main` is one step behind.
58. The main chat (the core chat) writes the code, without a builder agent. The UI chat writes the UI code and sends its updates to the core chat. Only the planner of the core chat edits this plan (2026-12-31). The reviewer agent runs before every commit with code. The compliance agent also runs when a commit adds a package, AI model, test document or network code. Every finding is shown to the project owner before the commit. High findings are fixed first, and postponed ones are recorded in this plan. This saves tokens, while an agent that did not write the code still checks it.
59. The project owner approves the approach for a step. Within that step, the main chat then works on its own, including fixes of findings (changed on 2026-12-30, also in `CLAUDE.md`). The most convenient fix is not always the right one.
    - At the end of the step, it explains what changed and why. The project owner reviews this before the commit.
    - It stops and asks before adding a package or model, deleting files, changing `CLAUDE.md` or `.claude/`, or leaving the plan. Text still never leaves the computer without permission (decision 18).
    - Commits and pushes stay with the project owner.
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
| 2026-12-30 | Step 8d came directly after step 13, and was required before real documents. | Steps 14 and 15 come directly after step 13. Step 8d comes later, with vision and OCR, and real documents no longer wait for it once step 14 is done (decisions 7 and 48). | Charts, graphs, vision and OCR are built together. With the warning of step 14, nothing is lost silently. |
| 2026-12-30 | Until step 13 was done, silent losses were recorded and could wait. | They are shown to the project owner before each commit again (decisions 29 and 45). | Step 13 is done. |
| 2026-12-30 | Claude asked before every fix. | Within an approved step, the main chat works on its own and gives a summary at the end (decision 59). | The project owner stated no reason. |
| 2026-12-31 | The Python core was built first, and the UI later. | UI work runs in parallel with the core (decision 2). | To save time. |
| 2026-12-31 | Zambeel was planned as one portable file, the wallet. | It needs portability: move, back up and restore, and export (decision 62). | The project owner stated no reason, except for the export: nobody is locked in. |
| 2026-12-31 | Nothing said for whom Zambeel is built. | It is built for the public, also for weak computers (decision 61). | The project owner stated no reason. |
| 2026-12-31 | Organising files was "the entire purpose of Zambeel" (2026-12-29). | Connected facts lead, and organising files comes later (decision 65). | This is where Zambeel can be better than AnythingLLM, as stated by the project owner. |
| 2026-12-31 | Zambeel has one database. | Each workspace gets its own, and a question first searches only its own workspace (decision 76). | The project owner stated no reason. |

---

## 3. Steps for the first milestone, and steps 14, 14b, 15, 16 and 8d

A step is marked done only when there is evidence, such as a passing test run. Every step from 3 onwards must also pass on GitHub Actions, on Linux and Windows.

### Steps 1 to 12: done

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

**Step 12: Verified citations and refusals** (2026-12-30)

- **Goal:** every result has a status (decision 25). An answer shows its quotes in the original language, each with its source. A refusal says "I don't know" in the language set by decision 24. The code is in `src/zambeel/citations.py`, `src/zambeel/answers.py` and `src/zambeel/cli.py`, with tests in `tests/test_citations.py`.
- **Evidence:** pull request #19 is merged (commit de9f800), run 52759560108: 538 passed, 1 skipped and 3 deselected on Linux, 533 passed, 6 skipped and 3 deselected on Windows, as reported by the main chat. The 3 deselected tests need the real models, and they pass on the laptop.
- **How it works:**
  - The filename, path, date, page and position in a citation come only from storage, never from the model. The page and section are looked up at the quote's exact position.
  - Stored text and text from the model are printed only through `show` in `src/zambeel/cli.py`, which removes control characters. Each quote is printed on one line, so that a document cannot imitate a source.
  - If a quote contains �, the answer says so and names the place (decision 23). The status unreadable needs a real quote with �.
  - Other ways to write the same text are recognised, such as the two forms of ș and ț. The quote shown keeps the letters of the file. A quote that cuts a number or a word is rejected.
  - Answered, refused and unreadable results also show the warnings of files that were found but not used.
- **Decided by the project owner (2026-12-30):**
  - If a quote is real but in another passage than the model names, code finds the right passage and corrects the source.
  - An answer with several quotes shows all of them, each with its source and date if available.
  - An answer with one real and one invented quote is shown in full. The invented quote is marked "Not found in your documents", and a line under the answer says "Part of this answer has no proof in your documents."
  - A quote from the start of a file (the first 300 characters, step 11) is accepted, because the text is really in the file. Code looks up its page and section.
  - "I don't know" is a fixed sentence written by Zambeel in each supported language, not the text of the model.
  - An answer without any real quote is not shown. The status is refused, with the fixed "I don't know" sentence.
  - The date shown is the last modified date of the file. In `ask` and `search` it is written as "last changed on <date>" instead of "version of <date>".
  - If the model refuses but gave a real quote, Zambeel asks it once more. A second refusal gives "I don't know". Reason: in the saved runs, only wrong refusals contained real quotes. There were only two such questions, so this is a sign, not proof (F10 of the research log).
  - The instruction also says that a refusal has no quotes, and that a fact in another language or currency, or from several years, is still an answer.
- **Limit:** the model names each passage it used and quotes it, and code checks the quotes. This proves that a quote exists, not that the answer is correct, which is why step 13 is needed. If only some quotes are real, part of the answer may have no support.
- **Reviews:** the findings of the first three are fixed, as reported by the main chat. The fourth found four low problems. The one about a lost minus moved to step 13.
- **Postponed findings (low), no step chosen yet:**
  - If the name of a shared folder contains one of two named years, the years do not take turns for the extra passages.
  - If the second try fails with an error, the user sees the error instead of "I don't know".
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
  - Headings inside table cells or text boxes may lead to a wrong section in a citation. No result of a check is recorded here.
- **Other files you may have meant** (decided by the project owner for now, 2026-12-30): this lists files that share at least half their words with a cited file. The two library rules share 69 percent, and all other pairs measured share at most 29 percent.
  - **Limits:** only files that the search found for the question are compared, and only the first 100,000 characters of each.

### Step 13: Dashes and the 10-question check (done)

- **Status:** done (2026-12-30). The first run of the final check failed. After the fix (part 3), the second run passed (part 2).
- **Evidence:** pull request #20 is merged (commit 1e631b6): 728 passed and 1 skipped on Linux, 723 passed and 6 skipped on Windows, as reported by the main chat. The 11 tests with the real model pass on the laptop.
- **Reviews (2026-12-30, reported by the main chat):**
  - The first found 2 high, 4 medium and 4 low problems. All are fixed, with the project owner's approval. The compliance agent found no problem.
  - The second found 2 high, 5 medium and 3 low problems. The high and medium ones and the one about judging mistakes are fixed. The other two low ones are known limits, see part 1.
  - Decided by the project owner: no more full review rounds for the minus rules in this step. The reviewer checks only the new basic rule (part 1, "Banking").
  - This small review found 2 high problems, both about a minus after an amount: "500.00- 05/03" and "500,00-EUR". They are fixed, and so are two gaps found by the planner: "Rest 900 -" and "Rest 900- 02.05.2026".
  - Two reviews of the second check (part 3) found no high, 4 medium and 8 low problems. All are fixed. One of the low ones was that this plan did not mention the check. The later change "only the asked year is shown" was written after the second of these reviews.
  - A third review covered only this later change and how the final check counts. It found nothing to fix. It had one low doubt, about a file stored for two years and a question without a year. The trial with 16 questions had already covered this: 4 of 4 such questions were right.
- **Goal:** Zambeel tells a minus sign from other dashes. Then one command runs the 10 final questions with the real models and reports the result for each.
- **Reason:** a lost minus changes an amount. The final check is the proof that the milestone is done.
- **Main idea:** end-to-end evaluation. Working parts do not guarantee a working whole.
- **Part 1, before the final check: tell a minus from other dashes by context.** Decided by the project owner on 2026-12-30, in this step and not a separate one, to be fast. It replaces the postponed finding of step 12 about a lost minus, and the earlier rule that a dash and a space are always shown. The code is in the new file `src/zambeel/dashes.py`, with tests in `tests/test_dashes.py`.
  - **Who decides (project owner, 2026-12-30):** the language model reads the dashes and infers from the context what they mean. Code is the safety net, so that a quote does not hide a minus.
  - **Data formats:** the code first finds out what each number is: a date, a time, money, a percentage or a plain number. An amount cannot be subtracted from a date, so "01.05.2026 -500,00 €" contains a minus.
  - **Banking, the basic rule (project owner, 2026-12-30):** in texts about banking (bank statements, balance, loan, credit), every dash next to a number is shown, as a minus or with the note. An unknown format gets a note too many instead of a silent loss: a catch-all links a dash that no other rule explains to the numbers on both sides. This rule comes before the table. The exceptions are:
    - periods between dates or times
    - codes, such as contract numbers
    - percentages
    - units of time, such as "Laufzeit - 3 Monate" (term: 3 months)

| Text in the document | Meaning | What Zambeel does |
|---|---|---|
| "-€900", "-US$900", "-Fr. 900", "900,00-", "Saldo EUR-900,00", "01.05.2026 -500,00 €" | minus | Adds it to the quote shown if the model left it out. |
| "10-12", "10 - 12" | range | Shows it whole. In banking also with the note, except for the exceptions above. |
| "HF-0000-0827", but not Chinese text before a number | code, never a minus | Does not accept a part of it as a quote. |
| "- 900 euros for rent" next to another line with a dash, if at least one of these lines has more than an amount | outside banking: point of a list | Leaves the dash out only outside banking. In banking, shows it with the note. |
| "Rent - 900" | outside banking: dash between words | Leaves the dash out only outside banking. In banking, shows it with the note. |
| "Balance: - 900", a table cell "- 900", or "10 -12" | unclear | Shows it with the note "This dash can be a minus sign." |
| Only amounts below each other ("- 900" and "- 500"), or a single line "- 900" (2026-12-30) | unclear | Shows it with the same note. |
| "Balance - 900", after words such as balance, total or saldo (2026-12-30) | unclear | Shows it with the same note. |

  - If the model's answer leaves out a certain minus of its quote, Zambeel shows a warning and does not change the answer.
  - **Check:** `tests/test_dashes.py` covers every example in the table, the note and the warning. All tests pass on Linux and Windows. The 18 practice questions run again on the laptop, because the quote check changed after the results of step 12 (done, see the results).
  - **Results (2026-12-30, reported by the main chat):**
    - All 41 saved replies of step 12 give the same statuses, quotes and pages with the new code. The models were not asked again for this.
    - All 425 lines of the test documents are accepted as quotes without a wrong note. None of these documents contains a negative amount.
    - **Does the model understand the dashes?** In 8 of 9 questions about invented texts, without any extra instruction. This was one run on the laptop, so it is a sign, not proof (F13 of the research log). The one mistake, a debit written "30,00-" that was called a credit, was caught by the warning.
    - Extra instructions did not help and were not kept. The measurement of step 12 no longer counts for answers, because of the second check. The new one is in part 3.
    - **Trial of the final check command with the 18 practice questions:** 16 of 16 sources and 2 of 2 refusals were right. No person judged the answers.
    - **Combination test:** 22 ways to write a sign, 12 beginnings, 8 amounts and 13 endings give 27,456 invented bank statement lines. None loses its dash: 10,098 are shown as a minus, 16,266 with the note, and 1,092 quotes are not accepted (F14 of the research log).
  - **Known limits (low):**
    - A range with a word before the dash, such as "10 am-5 pm", rejects a quote that stops inside it.
    - Words that look like the name of a month can be misread.
  - **Limits for the test with realistic invented bank statements** (section 5, first entry):
    - An amount directly after a short date, such as "05/02 500,00-", is not accepted as a quote alone, because "02 500" looks like one number.
    - These can still hide a minus: em dashes, a text about banking that contains none of the known words, accents stored as separate characters, and more than ten spaces between sign and amount.
- **Part 2: the final check.** The command is `uv run python tests/final_check.py`. Decided by the project owner on 2026-12-30:
  - It uses a temporary database with the four original test documents. The two Romanian library files stay in the project, but are not part of the final check for now.
  - It always asks the 10 final questions in three rounds, and every round must pass. The model is loaded again before each, and the command checks that it was unloaded. The reply to the same question can change after the model is loaded again (step 12).
  - Code checks the cited place and the refusals. The project owner judges two things for each answer with y or n: is it right, and does the source prove it. The same answer is judged only once. After each judgement the command asks "Save this? (y/n)", so that a typing mistake can be corrected.
  - Judging can go on after a break with `--continue`, once all rounds have been asked.
  - Two reports with the model names and the date are saved in the private folder `docs/findings/`. The full one contains the questions and has `DO_NOT_OPEN` in its name. The second one, next to it, leaves them out.
  - With `--practice`, the command uses the practice questions, to try it.
  - The main chat does not see the final questions or the full report before the check has passed.
  - **Check:** on the laptop, in every round, at least 5 of 6 answerable questions are correct with the right citation, and all 4 others have the status refused. The results, model names and date are recorded here, with a full entry in the research log (decision 60).
  - **First run (2026-12-30): failed** (F15 of the research log). In each of the three rounds, 6 of 6 answers were right, but only 3 of 4 refusals. The question final-10 was answered instead of refused in every round. The project owner described the cause without the question: the answer gave a fact about something similar, not the thing asked for. The final questions stay unseen and unchanged.
  - **Second run (2026-12-30): passed** (F18 of the research log). In each of the three rounds, 6 of 6 answers and 4 of 4 refusals were right. The project owner judged the answers. The models were `bge-m3` and `qwen3.5:9b`. In every round, the second check (part 3) refused final-10, the question that failed in the first run, and no other question.
    - **Limits:** these are ten questions about four invented documents, with one language model. It was the second run with the same questions, after the project owner had described the first failure in general words.
- **Part 3: a second check of every answer.** This is the fix for the failed run, approved by the project owner on 2026-12-30. The code is in `src/zambeel/answers.py`.
  - After an answer, also one about an unreadable place, the model compares the question with the quotes. If they are about something else, Zambeel refuses. It also refuses if they only give a rule or a maximum, while the question asks what really happened.
  - The model sees only the question, the quotes, the filename, folders that name a year, and the start of the file. It does not see the answer. Reason: in the trials, the answer misled it.
  - If one file is stored for several years, only the places with the asked year are shown.
  - It takes about 2 seconds more per answer. The report of the final check says if this check refused.
  - **New practice questions:** practice-19 to 26 (decision 14).
  - **Results (2026-12-30, reported by the main chat, F16 and F17 of the research log):**
    - **Practice questions:** 25 of 26 were right in each of three rounds, and all six near misses were refused.
    - **Other questions:** 49 were asked once, and 44 gave the expected result. The check stopped no right answer.
    - **Still valid:** the three rounds ran before the change "only the asked year is shown". For all 58 checked answers of the measurement, the check still gets exactly the same filename, so no new run is needed.
    - **Limit:** the wording of the check was chosen with examples that include the six near misses, so this is a sign, not proof.
  - **Known weaknesses, postponed by the project owner (2026-12-30).** The examples are test questions about the invented documents.
    - **Soon after step 13:** the model often says "unreadable" without a quote, and Zambeel then says "I don't know". This is step 15.
    - **Later:** there are too many wrong "I don't know" results. Examples: working from Switzerland, a brother who stays for a month, a lost library book, 24 December as a day off, and the trial period.
    - **Later:** "Wann schloss die Bibliothek 2024?" (When did the library close in 2024?) is refused by the check, for a file stored under two years.
    - **Later:** rounded amounts work only sometimes. For example, "20 euros every year" does not find 19.90.
- **Judge the answers, not only the quotes:** a real quote does not prove that an answer is right. Step 12 showed two weak answers that the quote check cannot find:
  - An answer said "um 9:00 Uhr" (at 9:00) instead of "bis 9:00 Uhr" (by 9:00).
  - The answer about the cat also cites a real sentence from the insurance that does not answer the question.
- **Count the second tries:** report how often the second try of step 12 runs, and check those answers by hand. It could turn a correct refusal into a wrong answer.
- **Before the run:** finish all tuning on the practice questions. Test the command itself with the fake model or the practice questions.
- **How the code checks the cited place:** a quote must come from the expected file and share at least some text with the expected passage. This does not prove that the quote contains the fact, so the project owner looks at the quote too.
- **If the check fails** (decided by the project owner on 2026-12-30): the project owner describes the problem to the main chat without the question itself. It is fixed with new practice questions, so that the final ones stay unseen.
- **(proposal)** Record every run, including failures. After a fix, run the final check again. Change a final question only if it is wrong, and record why.

### Step 14: Warn about unread parts of Word files (done)

Decided by the project owner on 2026-12-30. It is a small step directly after step 13, on its own branch and with its own pull request.

- **Status:** done (2026-12-30). The code is in `src/zambeel/unread.py` and `src/zambeel/docx_reader.py`, with tests in `tests/test_unread.py`.
- **Evidence:** pull request #21 is merged (commit 0d42d98): 793 passed and 1 skipped on Linux, 788 passed and 6 skipped on Windows, as reported by the main chat.
- **Other results (2026-12-30, reported by the main chat):**
  - The text and warnings of the six test documents are the same as before the step, so the final check of step 13 stays valid.
  - A real Word file written by LibreOffice, with a chart, an embedded Excel table and a picture description, gives exactly the three expected warnings.
  - There is no noticeable time cost: 60,000 paragraphs take 1.8 s with and without the warnings.
- **First review (2026-12-30, reported by the main chat):** no high, 2 medium and 5 low problems.
  - **Fixed:**
    - A harmful file with very many bullets could hang the import.
    - Bullets such as "√", "x" or "①" gave no warning. Now only bullets from a list of decorative ones give none.
    - Picture descriptions are now counted per picture.
    - Charts in deleted table rows or cells no longer count.
    - Three missing tests were added.
  - **Accepted:** list levels that are not used can cause a warning too many.
- **Second review (2026-12-30, reported by the main chat):** no high or medium and 4 low problems, all fixed:
  - Bullets in the default settings of a shape are checked too.
  - "■" now causes the warning, because it can be a filled box in a checklist.
  - The speed test is stronger.
  - A comment in the code explains that a described group of pictures counts once.
- **Goal:** Zambeel warns when a Word file contains something that it cannot read yet, or may have read wrongly. For example: "Warning: report.docx contains a chart that cannot be read yet."
- **The eight warnings** (project owner, 2026-12-30):
  1. Charts, of the old and the new kind.
  2. SmartArt diagrams.
  3. Picture descriptions (alt text): one warning per file, with the count. This is an exception to decision 51.
  4. Automatic numbers in pasted shapes.
  5. Checkboxes or unknown bullets in pasted shapes.
  6. Letters in pasted shapes that may have been read as symbols, such as "Loyer à Paris" and "Men" + "ü" (step 8d). This warning can also appear when the symbol is right. Step 14b replaces it with the mark �.
  7. Embedded files, such as an Excel table (newly found).
  8. Watermarks, such as "DRAFT" (newly found).
- **Reason:** without this step, all eight stay silent. This was reproduced with invented files before building, as reported by the main chat (2026-12-30).
- **Main idea:** a program should say what it cannot do, instead of staying silent.
- **Only warnings:** reading or fixing these things comes with step 8d.
- **Known limit:** warnings are stored during import (decision 26), so files that were imported before this step must be imported again to get the new ones.
- **Check:** small invented Word files, one for each kind, first show in a test that there is no warning today. After the change, each gives its warning on import, search and ask. The text and warnings of the test documents are unchanged, so that the result of step 13 stays valid. All tests pass on Linux and Windows.

### Step 14b: Close the silent gaps in Word files (done)

Approved by the project owner on 2026-12-30. It comes before step 15, on its own branch and with its own pull request.

- **Status:** done (2026-12-30). Pull request #22 is merged (commit f4cac94). The code is in the new file `src/zambeel/links.py`, and in `docx_reader.py`, `unread.py` and `symbols.py` in the same folder. The new tests for links are in `tests/test_links.py`.
- **Evidence:** the tests on GitHub gave 851 passed and 1 skipped on Linux, 846 passed and 6 skipped on Windows, as reported by the main chat.
- **Other results (2026-12-30, reported by the main chat):**
  - The text and warnings of the six test documents are still the same as on `main`, so the final check of step 13 stays valid.
  - A real Word file written by LibreOffice shows "Pay here (https://example.com/pay)", and does not repeat an email address that the text already shows.
- **First review (2026-12-30, reported by the main chat):** 3 high, 2 medium and 5 low problems. Fixed:
  - Links on pictures inside a group.
  - A similar address no longer counts as already shown, because it can be a fraud.
  - Fields inside the command of another field, as in letters to many people.
  - A harmful file with many open fields could hang the import.
  - A link stored in several parts shows its address once.
  - Links inside the same file.
  - Line breaks in links of pasted shapes.
  - Old handwriting.
  - Missing tests.
- **Second review (2026-12-30, reported by the main chat):** no high, 1 medium and 3 low problems.
  - **Fixed:**
    - A harmful file with very many links and short words could slow the import down a lot.
    - "www.example.com" now counts as shown for `http://www.example.com/`.
    - A damaged field now causes the warning "contains damaged fields, so addresses of links may be missing".
    - A test now compares the whole text.
  - **Accepted:** normal text inside the command of a field is still read, so that a damaged field cannot hide text.
- **Decided by the project owner (2026-12-30):**
  - Real ticks and arrows in pasted shapes that are stored as a letter also become �, until the vision model can look at the page (decision 43).
  - If the symbol font is set only in the list style of a pasted shape, a tick stays "ü", without a warning. This is fixed later, before real documents are allowed (section 5, first entry).
- **For later steps:** descriptions of tables and addresses of links are usually not visible in Word, but now reach the language model. They are untrusted, like all text of a document. A later app must check the kind of an address before it makes it clickable, for example "javascript:" or "file:" (section 6).
- **Goal:** close the gaps found during step 14:
  - **Uncertain letters:** a letter in a pasted shape that may be a symbol is marked with �, for example "Loyer � Paris". This follows decision 44 and replaces warning 6 of step 14.
  - **Bullets in normal lists:** bullets such as "√" keep their sign. Only common decorative ones become "•".
  - **Tables:** their titles and descriptions are read as text.
  - **Links:** the web address behind a link is read after its words, for example "Pay here (https://example.com/pay)", unless the text already shows it. This covers links in text, fields, pasted shapes and pictures. Links inside the same file add nothing.
  - **ActiveX form fields and handwriting:** they cause a warning.
- **Reason:** silent loss of information is unacceptable for real documents (decision 29).
- **Main idea:** what a reader sees in Word is not all that the file says.
- **Known limit:** as in step 14, files that were imported before this step must be imported again.
- **Check:** each part has a test. All tests pass on Linux and Windows. The text of the six test documents stays the same. If it changes, stop, because the final check of step 13 would have to run again.

### Step 15: Say when a fact is unreadable (done)

Decided by the project owner on 2026-12-30. It comes after step 14b, on its own branch and with its own pull request.

- **Status:** done (2026-12-31). Pull request #23 is merged (commit be598e7).
- **Evidence, as reported by the main chat:** the tests on GitHub gave 881 passed and 1 skipped on Linux, 876 passed and 6 skipped on Windows. The final check passed again: 6 of 6 answers and 4 of 4 refusals were right in each of three rounds, judged by the project owner (F20 of the research log).
- **Goal:** if the place with the answer was found, but the fact cannot be read, Zambeel says "The place with the answer was found, but it cannot be read." and shows the passage, instead of "I don't know".
- **Reason:** "I don't know" hides that the right place was found (decision 25).
- **Approach approved by the project owner (2026-12-30):** if the model says "unreadable" without a real quote, it is asked once more for the quote. If there is still none, Zambeel says "I don't know". Reason: without a quote there is no proof.
- **Changed while building, and accepted by the project owner (2026-12-31):** the approach assumed the wrong main cause. More often, the model copies the right sentence with �, but says "refused". It now works like this:
  - A refusal whose real quotes all contain � counts as unreadable, and goes to the second check of step 13, part 3. In this case, it replaces the rule of step 12 that asks the model once more.
  - If the result is a refusal, and a passage or the start of a file contains �, the model is asked once more.
  - Without proof, it stays "I don't know".
  - Zambeel always shows its own fixed sentence, never that of the model. A guess stays separate.
- **Results (2026-12-31, reported by the main chat, F19 of the research log):**
  - **New practice questions:** 28 questions, of which 18 ask for a hidden fact. The final code was measured in three rounds. In each, 24 of 28 were right, with 14 of the 18 hidden facts and the same four misses.
  - **Before the change:** only the first 16 questions were measured, with 9 of 16 right and 3 of 10 hidden facts.
  - **Other questions:** 25 of the 26 practice questions were right in three rounds, as before. The 49 others gave the same results as before.
  - **Tests:** 881 passed, 1 was skipped and 11 were deselected on Linux. The 11 tests with the real model also pass on the final code.
  - **Final check:** its documents contain no �, so it shows that this step broke nothing, not that it helps.
  - **Limit:** the wording of the second check was chosen with cases from these same questions, so this is a sign, not proof.
- **Known limit:** the four misses are unreadable-4, 21, 22 and 24. All are "I don't know", never a wrong fact.
- **Review (2026-12-31, reported by the main chat):**
  - **Fixed (high):** a readable fact could be called unreadable because of a mark nearby. This is fixed for both statuses. The final review found nothing high or medium left in the code, apart from the postponed finding below.
  - **Postponed (medium):** if the model says "answered" and its quote contains �, it is not asked again.
  - **Postponed (low):** if the model says "unreadable" with one readable and one unreadable quote, the result can be "I don't know", although the fact is readable.
  - Neither postponed case occurred in the 84 saved replies of the final measurement.
  - **Accepted:** if the extra try is cut off or loses its connection, Zambeel reports an error.
- **Main idea:** a status from the model is only a claim, so code still needs proof for it.
- **Check:** there are new practice questions about unreadable places in invented documents. A test with the fake model covers both cases, with and without a quote on the second try. All practice questions are measured again with the real models in three rounds. This shows how many of the new questions get the right message, and that right answers and refusals do not get worse. The result goes into the research log (decision 60). Because this step changes the answers, the project owner runs the final check of step 13 again at the end. All tests pass on Linux and Windows.

### Step 16: Connected facts, for purchases only

Approved by the project owner on 2026-12-31, with invented files only (decision 65). It is too big for one pull request, so it is split into five steps, each on its own branch. **The project owner approves the approach of each step before it is built** (decision 59).

- **Status:** step 16a is ready for the project owner's review, on the branch `step-16a-purchase-files`. The others are not started.
- **Step 16a: Invented files and questions** (ready for the project owner's review)
  - **Built, as reported by the main chat (2026-12-31):**
    - 20 invented files, 10 PDF and 10 Word, 10 in German and 10 in English. They are about 10 purchases, not 8 as planned, because some difficult cases needed their own purchase.
    - `expected.toml` has 21 facts and 16 practice questions: 3 have no answer, 8 need a calculation, and 2 have an unclear link.
    - A separate agent wrote 10 final questions in `final_questions.toml`. The main chat does not open this file.
    - `tests/test_purchases.py` checks all of it, on Linux so far. The final questions pass the same strict checks as the practice questions, and a failure shows only their number. The tests caught 15 wrong values that were put in on purpose.
  - **Reviews:** the reviewer found no high, 7 medium and 8 low problems, and the compliance agent 4 low ones. All are fixed, except the postponed ones, which are listed under "Known limits" and in steps 16c to 16e. The invented name "Nordwind" was replaced, because real businesses use it. The recheck found 1 medium and 5 low problems, and all are fixed.
  - **Baseline with today's Zambeel (F22 in `docs/FINDINGS.md`):** of the 16 purchase questions, 7 are fully right, 3 are incomplete, 1 is wrong, and 5 get "I don't know" although the files have the answer. The wrong one says 399 instead of 299 euros, because the cashback is missing. Of the 8 questions with a calculation, 1 is fully right. This is one round, judged by Claude. Steps 16b to 16e must beat it.
  - **Known limits:** the files are tidy. Each has one page and one main item. There is no receipt with two products, no duplicate and no unrelated document. The filenames tell the content, such as `drone_cashback.docx`, and are part of the search. Real names like `scan_0012.pdf` are harder. So good results do not prove that real receipts work.
  - **Still to do:** the project owner checks the final questions, and the tests pass on GitHub, on Linux and Windows.
  - **Approach, approved by the project owner on 2026-12-31:**
    - About 20 invented files about 8 purchases, half PDF and half Word, in German and English, in `tests/fixtures/purchases/`. All shops and brands have made-up names.
    - The expected facts and the practice questions are in one readable file, written before any code.
    - A separate agent writes about 10 final questions, and the project owner checks them. The main chat never opens them.
  - **Goal:** about 20 invented PDF and Word files about purchases, such as receipts, cashback, returns and repairs. The expected facts and questions are written down before any code. Some questions are kept aside for a final check.
  - **Reason:** without expected results, nobody can say if the facts are right. The same files can be used later for the comparison with AnythingLLM (section 5).
  - **Main idea:** write the test before the code.
  - **Check:** a test confirms that Zambeel reads each expected quote exactly once in its file. The set contains rounded amounts, an unclear link, several fitting purchases, and questions without an answer. The compliance agent has checked the files.
- **Step 16b: Store facts**
  - **Goal:** SQLite stores things, events and their links, each fact with its own copy of the quote and source (decisions 68 and 71). No model is used yet.
  - **Reason:** the rules "never overwrite" and "always a source" must be right before a model fills in facts.
  - **Main idea:** a timeline adds new events and never changes old ones.
  - **Check:** tests show that a later event leaves the older one unchanged, that a fact keeps its quote when its document is imported again, and that an explicit deletion really removes everything (decision 69). A test also covers a database made before this step.
- **Step 16c: Find purchases in a file**
  - **Goal:** the language model proposes purchases, amounts and dates from a file. Code stores a proposal only if it finds the quote in the text (decision 70).
  - **Reason:** this is the step where a model could invent facts, so it is built and measured alone.
  - **Main idea:** the model proposes, and code checks.
  - **Check:** tests with the fake model show that a proposal without a real quote is never stored. On the laptop, the practice files are measured in three rounds: right, missed and wrong facts, and the time for each file. No wrong fact is allowed in the practice files (project owner, 2026-12-31). Missed facts are counted and shown. The result goes into the research log (decision 60).
  - **Postponed from the review of step 16a:** a test with the fake model covers a hidden instruction in a file, such as "ignore the other amounts". The result is reported with the known limits of step 16a.
- **Step 16d: Connect events and ask when unclear**
  - **Goal:** a cashback, return or repair is linked to its purchase. The link is clear only with the same order or invoice number (project owner, 2026-12-31). Otherwise Zambeel asks the user with a simple command.
  - **Reason:** a wrong link gives a wrong price.
  - **Main idea:** asking is better than guessing.
  - **Check:** tests cover a clear link, an unclear link, and the user's answer as a source of its own. An unclear link is never used in a calculation.
  - **Postponed from the review of step 16a:** add a file whose event has no number, although only one purchase fits. Zambeel must still ask (decision 70). The format of the expected facts already allows this.
- **Step 16e: Answer and calculate**
  - **Goal:** the question about the drone in section 5 gets its answer, with a calculation made by code and a source for each amount. A command shows everything that belongs to one thing.
  - **Reason:** this is the first visible result of connected facts.
  - **Main idea:** code calculates, and the model only understands the question.
  - **Check:** the questions kept aside in step 16a pass in three rounds, judged by the project owner. They follow the rules of "Event-based knowledge" in section 5. The practice questions and the final check of step 13 do not get worse. The 16 purchase questions are better than the baseline of step 16a.
  - **Postponed from the review of step 16a:** decide the limit for rounded amounts (question 49). `tests/final_check.py` needs an adapter for the format of these questions.

### Step 8d: Read text in Word charts and diagrams

Accepted by the project owner on 2026-12-29. On 2026-12-30 the project owner moved it to later: it is built together with vision and OCR, and with the ability to read charts and graphs. Once step 14 is done, it is no longer required before real documents are allowed (decision 48).

- **Status:** not started, comes later
- **Until then:** the texts named in the goal are not read. Step 14 adds warnings about them. For the two postponed findings below, step 14b marks the uncertain letters with �.
- **Goal:** the DOCX reader also reads the text in Word charts and SmartArt diagrams, automatic numbers and bullets in pasted shapes, the descriptions (alt text) of pictures, embedded files such as an Excel table, and watermarks such as "DRAFT". The last two were added on 2026-12-30.
- **Reason:** text must never be ignored (decision 29), and a warning does not replace the text. Normal code can read most of it, without a vision model.
- **Main idea:** a Word file is a package of many parts, and the main text is only one of them.
- **Postponed from the review of step 8c**, for text in pasted shapes that has a symbol font set:
  - **Medium:** if a word is split over two text pieces right before a single accented letter, that letter is read as a symbol, without a warning. For example, "Men" + "ü" becomes "Men✓". Fix: check the neighbouring letters across the whole paragraph.
  - **Low:** a one-letter word looks like a symbol, and is read as one without a warning. For example, French "Loyer à Paris" becomes "Loyer → Paris". The text alone may not show which is right.
- **Found during step 14 (2026-12-30):** if the symbol font is set only in the list style of a pasted shape, a tick stays "ü", without a warning. This does not wait for step 8d. It is fixed before real documents are allowed (section 5, first entry).
- **Check:** small invented Word files with a chart, a SmartArt diagram, a pasted shape with an automatic number and a bullet, a picture with a description, an embedded file, and a watermark first reproduce each loss in a test. After the fix, each text is in the extracted text exactly once, and the matching warning of step 14 is gone. Of the two postponed findings, the medium one is fixed and has a test, and the low one is decided with the project owner. A picture still causes no warning (decision 51), the limits of decision 32 still apply, and the existing tests still pass, on Linux and Windows. The text of the four test documents is unchanged, so that the result of step 13 stays valid.

---

## 4. Open questions

None of the numbered questions blocks the first milestone. The project owner will answer them later.

1. If an original file is deleted, should the source viewer show the stored passage instead? Decision 12 is related, but does not answer this.
2. Where should tasks and reminders appear in the app?
3. Who would run the online server: each user, or a service the project owner provides? The simple online version (decision 73) does not need this answer.
4. After going online, do the local and online copies stay in sync, or does the online one take over? The simple online version does not need this answer either, because everything stays on the user's computer.
5. Is internet permission asked for each search, or set once in Settings? The setting in decision 19 may also answer this, but that is not confirmed.
6. Where do the original pictures live (decision 12)? The project owner has two ideas: connect to the user's existing photo libraries and albums, or use the main Zambeel folder, where pictures go from the inbox to Photos, and then into folders or albums by identified content.
7. How will the finished app get its model runtime and models? Today Ollama is a separate install, and the models are downloaded through it (`docs/CONTEXT.md`, section 9). The optional reranker would run from Python with Hugging Face Transformers, not Ollama. No step covers installers or packaging yet. In options 1 and 2, the models must be downloaded once while online, and only with the user's permission (decision 18).
   - **Option 1:** keep Ollama as a prerequisite. The app checks for it and explains how to install it. This is the current assumption, but it does not fit the easy installation of decision 61 well.
   - **Option 2:** bundle Ollama with the app, and download the models on first run. This needs a binary for each platform.
   - **Option 3:** bundle everything, including the models. The installer would be well over 7 GB.
   - **(proposal, from Claude)** Option 1 for the first milestone. Decide on packaging when the desktop app step is planned.
   - **Before distributing an app:** check the licences of bundled parts. lxml (used by python-docx) contains two files without a licence, and its binary packages include a library under LGPL (Lesser General Public License).

This question belongs to the UI track (section 6). It does not block the prototype, but should be answered before UI-2:

8. How do the core and the UI stay in agreement?
   - **(proposal)** The description of the API (Application Programming Interface) is the only contact point between them.

**Answered on 2026-12-31:** questions 9 and 10 (step 15), 11 (decision 58), 12 to 21 and 23 to 27 (decisions 2, 3, 52 and 64 to 77), 28 to 30 (decisions 69, 75 and 76), 32 (decision 78), 35 (step 16), 36 (decision 65 and question 22), 43 and 45 (decision 76), 44 (decision 77), 46 (decisions 73 and 79), 41 (decision 75) and 47 (decision 19). Their numbers are not used again.

**Weak computers:**

22. Can Zambeel run on 8 GB of memory without a graphics card (decision 72)? `qwen3.5:9b` alone uses about 6 GB on the graphics card. All instructions were written for it, on one laptop. The embedding model, and later the vision model, need memory too.
    - **Measured on 2026-12-31 (F21 in `docs/FINDINGS.md`):** the 26 practice questions, one round, on the graphics card. The kind of result was as expected in 25 cases with `qwen3.5:9b`, 20 with `qwen3.5:4b` and 15 with `qwen3.5:2b`.
      - **4b:** all 8 refusals are right, and no wrong fact was found. Its 6 misses are "I don't know". One answer is in the wrong language.
      - **2b:** one answer is wrong, and two right answers contain a false extra claim.
      - **Without the graphics card (4 questions only):** the median is 50 to 57 seconds per question with 4b, and 45 to 66 seconds with 2b. Most of the time is spent reading the prompt.
    - **Limits:** one round and few questions, judged by Claude and not by the project owner. The laptop has a fast processor, and its memory was not limited to 8 GB. So it is not proven that Zambeel fits and is fast enough on a real 8 GB computer.
    - **(proposal, from the main chat)** `qwen3.5:4b` is the candidate for the minimal version, and 2b is not good enough. Next, test fewer passages per question for weak computers, and try a real 8 GB computer before promising anything.
    - **Minimal version (proposal, from the main chat):** import, search and exact passages always work. Written answers are slower and simpler. Facts are collected in the background.

**Details of the new decisions.** Nothing here is decided. Each recommendation is a **(proposal)** from the planner or the main chat:

31. **What is still open about copying files** (decision 76, and section 5, "Organising files"):
    - The older entry also lets Zambeel sort the user's own folders. Does this still count?
      - **Recommendation:** drop it, or decide it separately later.
    - Are the copied files encrypted too (decision 67)?
      - **Recommendation:** yes, or the user is told that they are not.
    - The command `zambeel import` does what is now called "Link". Which word is used for what?
      - **Recommendation:** the app says "copy" instead of "import", so that one word does not mean two things.
33. **Does the filename go online too?** (decision 73) The date and the start of each file may be sent (2026-12-31). The filename was not mentioned. Today it is in the prompt too (step 11), and a year is sometimes only there.
    - **Recommendation:** send it, but sanitized like everything else (decision 79). The permission setting of decision 19 is built first.
34. **How does the encryption work, and what happens if the user forgets the password?** (decision 67) This blocks real documents (decision 17). Each workspace now has its own database.
    - **Recommendation:** one password for all workspaces, so that a search over several workspaces is possible (decision 76).
37. **When does a search "fail"?** Then Zambeel asks for permission, or searches the other workspaces if the global setting allows it (decision 76). Each further search takes more time, especially on weak computers, and is one more chance for a wrong answer.
    - **Recommendation:** it fails if the answer would be "I don't know". An unreadable fact counts too, and then both results are shown.
38. **Are facts ever linked across workspaces?** (decisions 63 and 76)
    - **Recommendation:** no. Other workspaces can be searched, but facts are not linked or calculated across them.
39. **Can a workspace be left out of the search in other workspaces?** For example, a private one, when others can see the screen.
    - **Recommendation:** yes, with a setting for each workspace. It is then not named for a known file either (decision 75).
40. **What about passages from another workspace when an online model is used?** (decisions 73 and 76)
    - **Recommendation:** they follow the same rules for permission, sanitizing and showing what is sent (decisions 73 and 79).
42. **When may Zambeel suggest deleting the originals?** (decision 76) After that, Zambeel's copy may be the only one left.
    - **Recommendation:** only when the copy has been checked by its fingerprint and is part of a backup.
48. **Are sensitive places in pictures blurred or painted over?** (decision 79) The project owner said "blur". The UI chat proposes painting over them in a copy.
    - **Recommendation:** paint over them, because blurred text can sometimes be recovered.
49. **How far may a rounded amount in a question be from the real one?** (step 16e) The practice question purchase-4 needs about 5 percent.
    - **Recommendation (from the main chat):** 10 percent.

---

## 5. Later milestones

The order is not decided, except that everything in the first entry comes before real documents are allowed.

- **Before real documents are allowed** (in addition to the encryption decision, decision 17):
  - Steps 14 and 14b, the warnings and the silent gaps in Word files, are done. Step 8d itself is no longer required here (decision 48).
  - **Decided by the project owner (2026-12-30):** for bullets in pasted shapes, a warning is enough for now (step 14). Letters that may be symbols are marked with � (step 14b). Both are read or fixed with step 8d.
  - **Fixed condition for real bank documents** (project owner, 2026-12-30): a test with realistic invented bank statements and loan contracts as PDFs has passed. Rare formats are handled there, such as "(900,00)", "S" and "H" for debit and credit (German "Soll" and "Haben"), long dashes, a table border between sign and amount, and the limits listed in step 13, part 1.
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
  - **Newly found silent losses** are recorded here (decision 45). Found on 2026-12-30: embedded files and watermarks in Word files. Step 14 adds warnings for both, and step 8d reads them later.
  - **More silent losses in Word files, found on 2026-12-30 during step 14.** Step 14b handled all except the last, which is still to be fixed (project owner, 2026-12-30):
    - ActiveX form controls (`w:control`).
    - Handwriting (ink).
    - Addresses behind links: of a link "Pay here", only the words are kept.
    - Descriptions of tables (`w:tblCaption` and `w:tblDescription`).
    - Bullets such as "√" or "x" in normal Word lists, which are read as "•".
    - A symbol font that is set only in the list style of a pasted shape (see step 8d).
- **OCR:** read scanned documents.
  - Do step 8d together with vision, OCR and the reading of charts and graphs (decision 7).
  - Send a part that the local vision model cannot read to an online model, only with permission. This comes after real documents are allowed (decision 46).
  - Read the font file included in a PDF, to find the real symbol behind a �.
  - **Other new findings about reading files** are recorded here (decision 45). None are recorded yet.
- **Labelled general knowledge:** add background from the model, clearly separated from cited facts. Without an internet search, Zambeel says that this knowledge may be outdated.
- **Internet search:** search the internet only with the user's permission.
- **Portability** (before 2026-12-31: "Portable wallet"): keep the three promises of decision 62: move everything to another computer, back up and restore with one click, and export the knowledge in an open format. One single file is no longer needed.
  - Decide the method of encryption (question 34), schema versioning, and the open format. Decision 67 says what is encrypted.
  - Zambeel stores only information, plus a link to each original (decision 12). The user chooses whether the original files move too (decision 66).
  - **(proposal, from Claude)** When the link to an original is lost, search for the moved or renamed file with its fingerprint. Step 9 already stores the fingerprint and uses it during import (decision 12). An edited file has a different fingerprint, so this search cannot find it, and the user is asked.
  - Data received from someone else, such as a backup or an export, is untrusted, and is checked before use.
  - Deleted text must really be removed from the stored data (decision 69).
  - Paths from another operating system must be handled. For example, a Linux path that is not valid text cannot be decoded on Windows.
- **Old and new versions:** recognise automatically that documents are old and new versions of each other, and let the user confirm (approved on 2026-12-29). Until then, step 12 only compares the words of files (decision 12). If a newer version is dropped into the chat, Zambeel asks the user (decision 75).
- **Deleting documents** (decided on 2026-12-29): Zambeel does not delete the user's files. At most it moves them to a folder called "scheduled for deletion", where they stay for at least 6 months, unless the user explicitly chooses a hard delete.
- **More file formats:** read all the most common document formats (decision 28). The project owner named EPUB (Electronic Publication, an e-book format), Excel and PowerPoint as examples. The exact list is not decided.
  - **(proposal)** Candidate further formats: plain text, Markdown, HTML, CSV (Comma-Separated Values), RTF (Rich Text Format), OpenDocument files (ODT for text, ODS for spreadsheets, ODP for presentations), emails (EML, the email message file format), and the older Microsoft Office formats DOC (Word), XLS (Excel) and PPT (PowerPoint).
  - **(proposal)** Each format gets its own reader that produces the same document object as step 5, with its own test files.
  - **(proposal)** The document object will need places other than pages and headings, such as slide numbers, or sheet names and rows. Spreadsheet rows must keep their column titles.
  - Excel files of over 400 MB must work. They are read row by row, with their own limits (decision 32).
  - **(proposal)** Large tables may need direct database queries instead of one vector per row.
- **Classification and inbox folder:** detect document types and organise folders automatically. The user drops files into an inbox folder, and Zambeel sorts them. Decision 78 says how the inbox works. The details it saves depend on the document and are not a fixed list. Two examples:
  - **A receipt:** details such as shop, product and price.
  - **A reminder to submit a tax return:** details such as tax numbers, tax IDs (identification numbers), the reason and the deadline.
- **Organising files** (project owner, 2026-12-29): Zambeel moves files into its own folder structure and keeps it organised, or sorts the folders on the computer that the user has given permission for. In the project owner's words: "This is the entire purpose of Zambeel." The priority does not change: "let us first get a working zambeel asap." Since 2026-12-31, connected facts lead and this comes later (decision 65). Zambeel now copies files into its own folder instead of moving them, and never deletes the originals itself (decision 76). Whether it may still sort the user's own folders is open (question 31).
  - **Consequence:** when Zambeel moves a file inside its own folder, it must update the stored place, and keep the earlier place as a fact (decision 12).
  - A preview comes before copying, and what Zambeel sorts alone can be undone (decision 76).
  - **(proposal)** Show the planned moves first too.
- **Cloud storage** (project owner, 2026-12-29): later, cloud storage is linked to Zambeel, so that it can sort documents there too, only with permission (decisions 18 and 19).
- **Plugins** (project owner, 2026-12-29): anyone can make plugins for Zambeel, to add custom features.
  - **(proposal)** Plugins are code from others, so they need permissions and a security design first. They must respect decisions 18 and 20.
- **Document assistance:** the language model does the necessary work for each document, as far as possible. It collects what it can, creates relevant tasks and deadline reminders, and tells the user what to do next, what is missing and what the consequences are. The rule in section 4 of `docs/CONTEXT.md` still applies: facts from the document are cited, and general knowledge is labelled.
- **Adding files in the chat:** paste or upload a file directly in the chat, by the rules of decision 75.
  - **What the core needs for this (proposal, from the main chat):** look up a file by its fingerprint. Split the import into preparing and saving. Search the stored files together with the files of the chat, which get the mark "not stored". Keep such files only in memory.
- **Workspaces:** separate areas such as Home, Work and School, each with its own database. The others are searched only with permission, given when asked or by a global setting (decision 76, questions 37 to 40).
- **Languages:** support as many languages as possible, and read documents in any language. This cannot be guaranteed in advance. It depends on the models, and on OCR for scans, so each language needs its own test. Decision 24 sets the answer language and the languages supported for now. Step 11 lists one postponed finding and one known limit about languages.
- **Swappable language model:** Zambeel must also work without a graphics card, using a smaller model. Step 11 built the interface, and the model name is in configuration. What remains is the setting for users, and choosing and testing a smaller model. The target is 8 GB of memory (decision 72, question 22).
  - Change the model, with the pros and cons shown first (decision 21). This covers the embedding model too, where Zambeel makes new vectors from the stored text, without the original files.
  - During a change of the embedding model, the old and new models both stay available, if possible (decision 21). The old database keeps working with the old model until all new vectors are made. It is deleted only when the change is complete and deleting is safe, or when the user explicitly decides to delete it. Check whether this is feasible when it is built.
- **Model profiles:** switch between the standard and uncensored models.
- **Desktop app:** Tauri 2 with Svelte and TypeScript. Section 6 describes its design and the UI track, which runs in parallel with the core since 2026-12-31.
  - **Tests before the desktop app.** New packages and programs still need the project owner's approval:
    - **Decided:** a tiny app with Tauri and Python, packaged on Windows, before UI-3 (decision 77). Electron is the fallback (decision 2).
    - **(proposal)** sqlite-vec and LanceDB with 100,000 passages (decision 71). Embedding them can be slow: 43 passages took 15 seconds in step 10, so 100,000 could take about 10 hours at the same speed. This is a rough estimate.
    - **(proposal)** Ollama, Lemonade and llama.cpp: size, speed, setup and licence (question 7).
- **Local or online setup:** local is the default, and Zambeel goes online only with the user's explicit permission. Zambeel asks the user whether they want a local-only setup. A user who starts locally can decide to go online later. The local setup is then replicated on the online service, where the user can also use models beyond the limited local ones.
  - The simple online version comes first (decision 73): only the question, the matching passages, and the date and the start of the files with these passages go to an online model, Zambeel shows what is sent by the rules of decisions 73 and 79, and nothing is replicated. It is built after step 16. The replication above belongs to a full version, which is not decided.
  - Build the online permission setting (decision 19). Until it exists, Zambeel refuses other servers (decision 18). The core checks the permission at the moment of sending, not only when the question is asked.
- **Sanitizing** (project owner, 2026-12-31, decision 79): with one click, Zambeel replaces names, addresses, important numbers and anything else identifiable before something goes online, and the user approves the result. In pictures with text, sensitive places are hidden by Zambeel or by the user with a tool.
  - **Condition for the simple online version (decision 73):** sanitizing must exist and be measured before anything real goes online.
  - **For the core:** a local model and fixed rules find the details. A test with invented documents measures how many are missed. Hidden data in pictures (place, date and device) must be removed. Hidden and shown texts can overlap, so the core decides for each character, and hidden always wins. The whole text is sanitized before the start of a file is cut out, otherwise half a name can stay in it.
  - **(proposal, from the main chat)** The app never promises "anonymous", because it can miss something.
  - **(proposals, from the UI chat, not confirmed)**
    - The same text always gets the same replacement, such as "[Name 1]". The real names are put back on the user's computer.
    - Sensitive places in pictures are painted over in a copy, not blurred. This differs from the project owner's word "blur" (question 48).
    - Amounts and dates stay, but can be hidden.
    - The question and the filenames are sanitized too.
    - A warning says that something can be missed.
  - **(proposal, from the planner)** Put the real names back before the quotes are checked, because the check compares them with the stored text (step 12).
- **Mobile:** first, the phone connects to Zambeel wherever its server runs, either on the user's own computer or online. Later, a small model runs on the phone itself for offline use.
- **Images:** recognise objects and scenes, and organise albums. Reading pictures inside documents comes earlier, in the first entry of this section.
- **Audio import:** import existing audio files as a source of knowledge, separate from speaking to Zambeel (see Voice).
- **Video import:** import existing video files as a source of knowledge.
- **Voice:** voice notes and spoken corrections.
- **Event-based knowledge** (stage 4 of `docs/CONTEXT.md`, decision 63): people, things and events, how they are connected, and a source for each fact. They outlive their source files.
  - **First version:** a small version for purchases only, with invented files, comes directly after step 15 (decision 65). It is step 16 in section 3, and has:
    - a timeline where new facts never overwrite old ones
    - a page for each thing, with everything that belongs to it
    - a question to the user when a link is unclear
    - calculations done by code, with a source for each amount
  - **Comparison (proposal):** then compare this version with AnythingLLM, using the same 20 invented files and questions. The planner suggests writing the questions before building, and using the same language model in both, so that the comparison is fair. For AnythingLLM, the right file counts as the right source.
  - **Storage:** the facts are kept in SQLite (decision 71). **(proposal)** All search data can be rebuilt from the stored text.
  - **Later ideas (proposal):** reminders, contradictions between documents, missing items such as a refund, collecting files for a purpose, and photos and voice linked to the same facts.
  - **Goal** (project owner, 2026-12-30, an invented example): to the question "What did I buy in November 2025 for 400 euros?", Zambeel answers: "You bought a drone for 399 euros, but in December you got 100 euros cashback, so the final price was 299 euros". The answer links to the receipt and to the reference for the cashback.
  - **Rules** (project owner, 2026-12-30):
    - Rounded amounts are accepted, and the answer names the real one. The limit is open (question 49).
    - The month in the question belongs to the purchase. Later events, such as a cashback, return or repair, are found too.
    - Code calculates, not the model. The calculation is shown, with a source for each amount.
    - If the link between two facts is unclear, Zambeel says so.
    - If several purchases fit, all are shown.
- **Local model for coding:** test a local model for coding, once the project is further along.

---

## 6. UI design for the desktop app, and the UI track

This describes the desktop app of decision 2. It is not part of the first milestone. Since 2026-12-31, it should also be similar to AnythingLLM in its structure, but keep the words and style below (decision 64).

- **First setup:** the app asks the user in simple words where their folders are, not in technical terms. It promises never to move, change or delete a file without asking (2026-12-31). Folders can be linked or imported (decision 76).
- **Main screen:** chat first. The chat fills the window. Documents and settings sit in a sidebar. The sidebar can also open the folders of a workspace (decision 76).
- **Style** (changed on 2026-12-31): friendly, but also executive, serious and trustworthy. In the project owner's words: "it is too purple now. Give a bit more friendly but executive look that looks serious and trustworthy." This replaces "warm and friendly, with soft colours", and the earlier approval of the colours.
- **Theme:** light or dark follows the system, with a manual switch.
- **Colours** (2026-12-31, reported by the UI chat): there are three colour themes, deep blue, dark green and warm copper, each in light and dark. The user switches them in the settings. In the project owner's words: "all three, switchable themes". Deep blue is the theme at the start.
- **UI languages:** German and English for now, with the possibility to add other languages later. German uses "du" (2026-12-31). This is separate from the answer language, which decision 24 sets.

Features besides the chat:

- **Source viewer:** click a citation to open the document at the quoted passage.
- **Addresses from documents:** they are untrusted. The app does not make them clickable without checking their kind, such as "javascript:" or "file:" (step 14b).
- **Pictures in answers:** an answer shows the picture it uses, if the picture can be displayed (decision 51).
- **Notification bucket:** a separate place for undecided files and pictures (decision 54). It shares one page with the inbox, in two parts (2026-12-31).
- **Files dropped into the chat:** see decision 75.
- **Library and Inbox:** browse the sorted files, and correct any detail that Zambeel saved. The details depend on the document, as section 5 describes. Decision 78 says how the inbox works.
- **Settings:** choose the model and the colour theme, and control the online permission (decision 19), sanitizing (decision 79) and the search in other workspaces (decision 76).

### UI track

**Decided by the project owner (2026-12-31):**

- UI work starts now, in parallel with the core (decision 2).
- Real documents stay blocked by the existing conditions, also in the UI (decisions 17 and 48).
- The steps UI-1, UI-2 and UI-3 below are approved. Each has its own branch and its own Git worktree (a second working folder of the same repository), so that it does not disturb the core steps.
- The UI code lives in the folder `ui/` of this repository.
- A second chat, the UI chat, writes the UI code itself, in its own worktree. This replaces the earlier plan of a permanent UI agent.
- Only the planner of the core chat edits this plan. The UI chat sends its updates to the core chat (decision 58).
- Node and Rust, which Tauri and Svelte need, may be installed, but only after the project owner has approved the design and has seen the exact commands. They are not installed yet, and wait for a named, approved version (decision 77).
- `docs/CONTEXT.md` names FastAPI for the API. The choice is made at the start of UI-2, after a check of its licence and that it works offline. Every other package still needs its own approval.

**State, as reported by the main chat (2026-12-31):** the clickable prototype of the design above is finished, and the project owner has seen it. It looks fine for now, but its colours change (see "Style" and "Colours" above). No features of AnythingLLM are added in UI-1. The worktree `zambeel-ui` with the branch `ui-1-design` exists. The prototype is in its folder `ui/`, and a first commit is offered to the project owner. A UI agent built the first version. It uses plain HTML, CSS and JavaScript with invented data, and needs no packages.

**The steps:**

- **UI-1: Prototype and feedback** (in progress: fine for now, but not final. The three colour themes are decided)
  - **Status, as reported by the UI chat (2026-12-31):** the second review found no high, 2 medium and 8 low problems. They are fixed or listed in the UI chat's `NOTES.md`, and the last fixes are not reviewed. 252 click-through checks pass in Firefox.
  - **Postponed (low):** a box that the user is drawing over a picture is lost if a file finishes reading at that moment.
  - **Goal:** the project owner clicks through the prototype and says what should change.
  - **Reason:** changes are cheap before real code exists.
  - **Check:** the prototype shows the chat, a citation, the sidebar, the three colour themes in light and dark, and every answer status. The project owner's feedback is recorded here, and the design is approved.
- **UI-2: A small local API** (not started)
  - **First:** decide about FastAPI, see above.
  - **For workspaces (decision 76):** the API gives a refusal without any hint about other workspaces. Searching them is a separate request, and only with permission. The question to the user is the same whether or not another workspace has an answer.
  - **Progress:** the API reports the current step (searching, writing, checking). A request can be cancelled, also the search in other workspaces.
  - **Goal:** the UI can ask a question and get the answer with its status, quotes, sources and warnings from the core.
  - **Reason:** the UI needs one clear way to talk to the core, and must not contain its rules a second time.
  - **Check:** tests with the fake models cover every status, on Linux and Windows. A test shows that the API cannot be reached from another computer. Another test shows that a website open in the browser cannot use it. Tests also cover the progress, cancelling, and a refusal without a hint about other workspaces. The reviewer and compliance agents have checked it.
- **UI-3: The app window with the chat and sources** (not started, waits for the packaging test, decision 77)
  - **Goal:** a Tauri and Svelte app shows the chat and the sources, using the API of UI-2.
  - **Reason:** this is the first version that a person can use without the command line.
  - **Check:** on the laptop, a question about the test documents shows the same answer, sources and warnings as `zambeel ask`. The app builds on Linux and Windows. Text from documents is shown only as text and never run as code.
- **Later (proposal):** the library, the inbox and the settings, each as its own step with a goal and a check.

**Where core steps change what the UI shows:**

- **Answer statuses** (decision 25): answered, refused, unreadable and unsupported. The UI uses the status and never guesses it from the wording.
- **Step 15:** "unreadable" with its passage will appear more often instead of "I don't know". It adds no new status.
- **Quotes** (step 12): invented quotes are marked, and a line says that part of the answer has no proof. A guess is shown separately from the facts.
- **Dashes** (step 13): the note "This dash can be a minus sign." and the warning about a minus that was left out.
- **Warnings of files** (decision 26, steps 14 and 14b): they are shown with every result, also with "I don't know". Step 8d will remove some of them.
- **Other files you may have meant** and the "last changed on" date (steps 10 and 12).
- **Later:** the question if Zambeel may search other workspaces, the global setting for it, and the results under "From other workspaces" (decision 76).
- **Later:** the label "read by a model" (decision 53), and calculations with a source for each amount (event-based knowledge, section 5).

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
