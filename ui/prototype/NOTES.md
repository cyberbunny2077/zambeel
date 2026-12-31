# Notes on the first UI design

Open `index.html` in a browser. All names and documents are invented.

## Only for show
Adding files or folders, copying files, sending text to the internet, forgetting a fact or storing a newer version (the example answers stay the same). To see the sanitize example, first choose "Ask me every time" in the settings.
Also only for show: "Open the original", and "Somewhere else" in the setup.

## Not checked yet
Screen reader, Windows, the Tauri window (another browser engine), touch, 200% zoom, very long documents, many warnings, contrast of borders and placeholder text, and the German texts by a native speaker. Chrome and Edge. Drawing on the picture by touch. With the keyboard, a place can be uncovered or the picture left out, but nothing can be drawn. In Firefox, a temporary script clicked through all screens.

## Undecided, but without an "Idea" label
Document kinds and detail fields, removing folders, shortcuts.

## Needed from the Python core (first draft for UI-2)
- `POST /ask`: answer, similar files, lost minus signs, warnings. Also progress and cancel.
- `GET /documents` and `GET /documents/{id}`: storage has no list and no public ID yet. If the fingerprint is the ID, a text version is needed too.
- `POST /import`: progress and result. `GET/PUT /settings`, `GET /status`.
- Inbox and corrections: nothing exists yet, later steps.
- Warnings and errors need a code and values, so that they can be translated.
- Citations need page, heading, document ID and the range of the shown text, which can be longer than the model's words.
- Offsets count Unicode characters. JavaScript counts an emoji as two.
- Nothing says yet that two quotes disagree, except the text of the answer.
- Security: listen only on this computer, with a new secret at every start.

## Questions for the project owner (with recommendation)
1. Colours? Changed on 2026-12-31: less purple, "a bit more friendly but executive look that looks serious and trustworthy". All three palettes stay, and the user can switch them in the settings: deep blue (the start value, a proposal), dark green, warm copper. `compare.html` shows them side by side.
2. "Du" or "Sie" in German? Answered on 2026-12-31: "du".
3. Save chats? Yes, only locally and easy to delete, after encryption is decided.
4. Language of labels around an answer? The language of the app.
5. Source viewer: stored text or original page? Stored text first.
6. Many warnings? One line per file that opens, if there are more than three.
7. Promise about files in the setup? Answered on 2026-12-31: "I never move, change or delete a file without asking you."
8. Inbox and notification bucket in one place? Answered on 2026-12-31: yes, one page with two parts.
9. Ask before downloading models in the setup? Yes, with the size.

## Direction for later
The project owner wants features like those of AnythingLLM, built over time (2026-12-31). Which ones is not decided, and none is part of UI-1.

## Decided by the project owner on 2026-12-31

**Files dropped into a chat**
- New: ask if it shall be stored. No: discard it after the chat.
- Exactly the same content, also under another name such as "file (1).pdf": say so, name the known place, and offer "Remember this place too".
- A newer version: say so. If it shall be stored, read it and add the new facts. The core cannot be sure what a newer version is, so the app asks.

- No answer means that nothing is stored. A chat ends with "New question" or when the app closes. (Confirmed, as reported by the core chat.)
- "I already know this file" looks inside the open workspace. In other workspaces, Zambeel looks only with permission: a button for each new file, or the setting "Always look".

**Workspaces** (Home, Work, School, own ones)
- Each has its own database. A question searches the open workspace first.
- It reflects the folders on the disk. The sidebar can show them for browsing, but does not have to list all files.

**Two ways to use folders**
- Link: sort nothing, only store the knowledge in the database.
- Import: copy everything into Zambeel's folder and sort it there. Existing folders such as Receipts are kept, and their files are classified by them. If a file seems to belong elsewhere, ask.

**Inbox**
- Show how many files wait, and how many unreadable places a document has.
- For each file: answer, let Zambeel decide, or skip. If Zambeel cannot decide, it asks again for that file.
- Skipped pictures go into a folder suggested by their name, otherwise into "Unsorted". A name from the user is used together with the content of the picture.
- A document with very many unreadable places can be skipped as a whole.

**Also decided**
- The design is fine for now, but not final.
- The older version and its facts are kept with their date. Answers prefer the newer one.
- If a workspace has no answer, Zambeel asks if it may search the others, unless a setting allows it always. The buttons are "Search this time", "Always" and "No". Results are shown under "From other workspaces".
- Old facts are kept, unless the user asks to forget them.
- After an import, Zambeel suggests that the user deletes the originals. It never deletes them itself.
- Skipped files stay searchable.
- Going online: with "Yes, until I turn it off", Zambeel does not ask for this permission again. With "Ask me every time", it offers "Allow for five minutes" and "Allow for the entire chat session". With "Never", it stays offline and does not ask. Choosing "Never" also ends earlier permissions. Each answer shows what was sent.
- Sent are the question, the matching passages and pictures, and the date and start of each file. All of it is sanitized first.
- Folder names are never sent, except years.
- New files in a folder that was copied go into the inbox.
- Decisions that Zambeel makes alone can be undone ("Sorted by Zambeel").
- Before copying, a preview shows how many files, how much space and which folders. The numbers in the prototype are invented.

**Sanitize before sending (project owner, 2026-12-31)**
- Everything is sanitized before it goes online, with one click, and the user approves the result.
- This is its own setting and on by default. It comes up every time something would be sent, also with "Yes, until I turn it off", until the user says "It's fine, don't ask again".
- Documents: addresses, names, important numbers and anything identifiable are changed. Pictures with text: Zambeel covers sensitive places, or the user does it with a tool.
- Proposals in the prototype: the same text always gets the same replacement, and Zambeel puts the real names back into the answer on this computer. Covered places are painted over and not blurred, because blurred text can sometimes be restored. Amounts and dates stay, because answers need them. A warning says that Zambeel can miss something.
- For the core: a local model and fixed rules find the details. File names, the question itself, and hidden data in pictures (place, date, device) must be cleaned too. Clean the whole text before cutting out the start of a file, otherwise half a name can stay in it.

## Assumed, not confirmed
- "Allow for five minutes" counts only for the open chat. If the time ends before the user approves, nothing is sent and Zambeel asks again.
- After "It's fine, don't ask again", Zambeel still sanitizes, but no longer shows the result first.
- If a folder is removed in the settings, its documents stay known.
- The question about other workspaces never says if there is an answer elsewhere.

## Open questions for the project owner
None at the moment.

## Ideas for later, not decided
- Learn from repeated corrections, group similar questions, lock single workspaces.

## Not shown yet
- A note if the original changed between reading and storing.
- Renaming, deleting or combining workspaces.

## From the review, for UI-2 and UI-3
- Without a graphics card, an answer took 45 to 66 seconds (measured by the core chat). The API must report the current step (searching, writing, checking) and allow cancelling.
- An unknown warning code must show a fallback text and not break the answer.
- Paths on Windows use "\". The prototype only splits at "/".
- File names can contain invisible characters that hide the real file type. Make them visible.
- Test in the real app: nothing of one workspace appears in another, text of documents is only shown as text, and every language has the same texts without duplicates.
