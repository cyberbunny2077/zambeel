# Zambeel: Project Context

*The Augmented Mind That Lives in Your Pocket. A personal portable knowledge wallet.*

This document is the master reference for the Zambeel project. It describes what Zambeel is, what has been decided and what is still open.

The build plan lives in `docs/PLAN.md`. If this document and the plan disagree about the current work, the plan wins.

---

## 1. Summary

Zambeel is a personal, offline-first assistant. It reads a person's own documents, learns from them, combines that personal knowledge with the general knowledge a language model already holds, and answers natural-language questions about the person's documents and life. Every factual answer about the person is traced back to its source passage.

The intended experience: asking Zambeel feels like asking the voice in your own head and getting the answer instantly. The assistant knows what you know.

---

## 2. The name

Zambeel is the Urdu word for a bag or wallet. The reference is the Zambeel of Umro Ayyar from the classical epic Dastan-e-Amir Hamza. Umro Ayyar, a legendary spy and trickster, carries a magical bag of infinite capacity. He reaches in and pulls out exactly what he needs, whenever he needs it, and the bag travels with him everywhere.

The metaphor maps onto the project directly:

- **Bottomless:** it holds everything the user has ever fed it.
- **Portable:** it travels with the user and plugs into any compatible system.
- **On demand:** the user does not browse or search it; the user asks, and it produces what is needed.
- **Personal:** it belongs to one person and reflects that person's world.
- **Self-contained:** it works without depending on anything external.

Naming conventions: the product is called **Zambeel**. Its description is **"a personal portable knowledge wallet"**. Its tagline is **"The Augmented Mind That Lives in Your Pocket"**.

---

## 3. The problem

People accumulate documents across their whole lives, starting well before adulthood: school reports, certificates, rental and purchase contracts, insurance policies, employment agreements, university transcripts, tax records, invoices and correspondence. Most of these are now digital, yet in practice they remain inaccessible.

The problem has three layers:

1. **Collection is manual.** Saving a document takes a deliberate act at an inconvenient moment: downloading an attachment, choosing a folder, naming the file. Most people do this inconsistently.
2. **Organisation decays.** Folder structures that seem logical when created become unnavigable within months. Filenames chosen in a hurry lose their meaning. File managers find documents by name or keyword, but they cannot interpret meaning or intent.
3. **Retrieval is laborious.** To get a specific answer, the user has to locate the document, open it, read dense text and interpret the relevant passage unaided. A file manager can find a file. It cannot answer a question about what the file says.

In short: everything is saved, and nothing is accessible.

---

## 4. The core idea

Zambeel combines two sources of knowledge. Each is insufficient alone.

1. **Parametric knowledge:** what the language model learned during training. This covers laws, regulations, standard contract terms and general world knowledge, up to the model's training cutoff.
2. **Personal knowledge:** what the user has given Zambeel, meaning their specific contracts, policies, transcripts and receipts, and the facts extracted from them.

The language model knows tenancy law in general, but not whether *your* lease permits a pet. Your lease contains the clause, but it does not explain where that clause sits in the legal framework. Zambeel draws on both at once:

> "Does my landlord have the right to enter without notice?"

Zambeel retrieves the relevant clause from the user's contract and interprets it against the tenancy law the model knows. It then answers directly and cites the clause.

### Rule for combining the two sources

This rule resolves the tension between using the model's knowledge and refusing to hallucinate:

- **Facts about the user** (dates, amounts, clauses, obligations, what the user owns or signed) must come from the user's documents and must be cited. If no document supports such a fact, Zambeel says that it does not know. This behaviour is called abstention, and it is a core product requirement.
- **Unreadable facts:** if the right passage was found, but the fact in it cannot be read, Zambeel says so and shows the passage. It may add a guess only if other text supports it. The guess must be labelled, explained and kept separate from cited facts, and it is never stored as a fact.
- **General knowledge** (law, regulation, definitions) may come from the model's training. It must be labelled as general background and must never be presented as coming from the user's documents. It can be outdated beyond the model's training cutoff or specific to a jurisdiction, and it is not legal advice.

---

## 5. The portable knowledge wallet

The wallet is everything Zambeel has learned about one person: the extracted knowledge, the text passages that prove it, and the details of the documents. Since 31 December 2026, it no longer has to be one single file. Instead, Zambeel makes three promises:

1. **Move:** everything can be moved to another computer, also between Windows, Linux and Mac.
2. **Back up:** backup and restore take one click.
3. **Export:** the knowledge can be exported in an open format, so nobody is locked in.

### Connected facts

Zambeel stores people, things and events, and how they are connected, with a source for each fact. For example, it connects a drone with its purchase and its later cashback. This is where Zambeel aims to be better than apps that only search for similar text and answer from it.

### Defining properties

- **It does not need the original files.** The wallet holds the extracted knowledge plus the text passages needed to cite it. Once a document has been learned, the original file is optional. This is similar to a crypto wallet: it holds proof of value, not the coins themselves.
- **Knowledge outlives the source file.** Deleting or losing a source document does not delete what Zambeel learned. The knowledge persists until it is updated or deliberately removed.
- **It is portable and pluggable.** A compatible system that receives the exported knowledge inherits the user's personal context without needing access to the original documents.

### Technical requirements that follow from these properties

- **Embedding model provenance.** Vectors produced by one embedding model are meaningless to another. The wallet must record which embedding model, and which version, produced its vectors. A receiving system must either use the same model or re-embed the stored text passages. This is why the wallet stores text passages alongside vectors, not vectors alone.
- **Versioned schema.** The stored data, backups and exports carry a schema version, so those created by older versions stay readable.
- **Privacy and security.** The wallet contains personal information extracted from sensitive documents, so it is as sensitive as the documents themselves. It should be encrypted at rest.
- **Deliberate forgetting.** Because knowledge outlives files, the user must be able to delete individual facts or entire documents from the wallet explicitly.

### Persistence example (long-term vision, Stage 4)

- **September:** the user scans a receipt. Zambeel records that a DJI drone was bought for 440 Euros. The extracted fact is stored independently of the receipt file.
- **October:** the user deletes the receipt file. The fact remains in Zambeel, and only the pointer to the source is flagged as unavailable.
- **November:** the user says, by text or voice, that DJI paid a 100 Euro cashback for that drone. Zambeel resolves "that drone" to the existing record and appends a new event. The effective cost recomputes to 340 Euros.
- **December:** the user asks what they bought in September for 440 Euros. Zambeel answers: a DJI drone for 440 Euros, with a 100 Euro cashback received in November, so the effective cost was 340 Euros. It never consults the original receipt.

The underlying principle is that facts are never overwritten. Each update is appended as a timestamped event with a source reference and a confidence score. This preserves the full audit trail, supports corrections, and lets derived values recompute as new information arrives.

---

## 6. How it works (high level)

1. **Ingestion.** Documents enter through direct digital import (PDF, Portable Document Format, and DOCX, the Microsoft Word document format), or through camera or scan with OCR (Optical Character Recognition). Text is extracted and split into overlapping chunks, so that sentence context survives across retrieval boundaries.
2. **Classification and organisation.** Each document is classified by type, for example contract, invoice, policy or transcript, and filed into folders by type and date automatically.
3. **Embedding and indexing.** An embedding model converts each chunk into a dense vector. The vectors are stored in a vector database together with metadata: source filename, document type, exact passage, character offset, page number for PDFs, and section heading where available.
4. **RAG (Retrieval-Augmented Generation).** A natural-language question is embedded, and the most semantically similar chunks are retrieved. The question and the retrieved chunks go to the language model, which answers according to the rule in section 4: it cites the source passage for personal facts and declines when the documents do not contain the answer.
5. **The wallet.** Everything learned is stored in the portable wallet described in section 5, where facts are connected and keep their sources.

**Offline-first, cloud-optional.** Everything runs on the user's own machine by default, with no cloud API (Application Programming Interface), no internet connection and no data leaving the device. Cloud services can be connected only when the user explicitly grants permission.

---

## 7. The long-term vision

The full concept is modular and grows in stages:

- **Stage 1, documents:** ingestion, classification, organisation, and RAG question answering with citations. This is where the build starts.
- **Stage 2, images:** object identification, scene tagging, and album organisation, with slow inference running in the background.
- **Audio and video import (after images, no stage number yet):** import of existing audio and video files as a source of knowledge, separate from the voice notes in Stage 3.
- **Stage 3, voice:** voice notes and spoken corrections that update existing records hands-free.
- **Stage 4, persistent event-based knowledge:** structured facts and events that exist independently of source files, entity resolution across documents (for example linking a purchase to its warranty, its support emails and its accessories), derived values, and the three promises of section 5.

Since 31 December 2026, a small first version of stage 4, for purchases only, comes before stages 2 and 3. Connected facts lead, and organising files comes later and uses them.

Target deployment surfaces, each retaining its processing state so that work is never duplicated:

1. Offline on a mobile app
2. Online, when the user grants access
3. On a locally hosted server
4. On a desktop application

The architecture is a set of swappable plugins:

- **Capture modalities:** camera, file scan, audio and video file import, email, clipboard and voice.
- **Processors:** classifier, OCR, extractor, embedder and relation engine.
- **Storage backends.**

New extensions implement a plugin interface and do not require changes to existing stages. Scheduled and asynchronous work, such as folder-watch ingestion or nightly re-embedding, belongs to an orchestration layer (for example n8n), not to the latency-sensitive query path.

---

## 8. Product direction and decisions (December 2026)

**Decided:**

- **Audience:** Zambeel is built for the public. Choices must consider other people's computers, including weak ones without a graphics card, and an easy installation.
- **Connected facts:** Zambeel stores people, things and events, and how they are connected, with a source for each fact (section 5).
- **Portability:** the three promises in section 5, instead of one single file.
- **Order:** the Python core was built first. Work on the UI (User Interface) runs in parallel since 31 December 2026.
- **Later UI:** a Tauri 2 desktop app with a Svelte and TypeScript frontend. The interface and features should be similar to AnythingLLM: chat, sidebar and a guided first setup. The Python core runs locally beside it. A CLI (Command-Line Interface) exists from the start, for testing.
- **Platforms:** Linux and Windows first, Mac later. Mobile is possible later.
- **Storage:** SQLite with the sqlite-vec extension, behind a swappable interface. It needs no server and no Docker. It replaces Qdrant. The stack stays the same until tests give a reason to change it.

**Current starting point, confirmed on 2026-12-22 in `docs/PLAN.md`:**

- **First milestone:** import a digital PDF (Portable Document Format) or DOCX (Microsoft Word) file, ask a question on the command line, and get a cited answer or "I don't know".
- **Embedding model:** `bge-m3` on the CPU (Central Processing Unit). It was chosen on 30 December 2026, after a comparison with `qwen3-embedding:0.6b` on invented German, English and Romanian documents.
- **Language model:** `qwen3.5:9b`, set in configuration.

---

## 9. Technology stack (reviewed December 2026)

Zambeel is built for the public. The target is that a minimal version runs on a computer with 8 GB (gigabytes) of memory and no graphics card, and in the long run on a phone. The standard language model below is too large for it. In a first test, the smaller `qwen3.5:4b` gave the expected kind of result for 20 of 26 practice questions, and the standard model for 25. Without a graphics card, it needed almost a minute per question. It has not been tested on a computer with 8 GB.

So far, every choice below was made and measured on one laptop, with an RTX 4070 laptop GPU (Graphics Processing Unit) that has 8 GB of VRAM (Video Random Access Memory). All components run locally.

| Component | Choice | Notes |
|---|---|---|
| Model runtime | Ollama | Kept. It serves both the standard and the uncensored models, so switching is a configuration change. |
| Language model, standard profile | `qwen3.5:9b` (Qwen 3.5, 9 billion parameters) | Replaces Mistral 7B and Qwen2.5 7B. Apache 2.0 licence, 256K-token trained context, about 6.6 GB download at 4-bit. Alternatives: `gemma4:e4b` (Gemma 4) and `granite4.1:8b` (IBM Granite 4.1, 5.3 GB, aimed at RAG). |
| Language model, uncensored profile | `huihui_ai/qwen3.5-abliterated:9b` | The same base model with its refusal behaviour removed. Alternative pair: `huihui_ai/gemma-4-abliterated:e4b` with `gemma4:e4b`. |
| Embeddings | `bge-m3`, with `qwen3-embedding:0.6b` as the alternative | `bge-m3` found the right passage first more often in our own test. Both are multilingual. `qwen3-embedding:0.6b` gives the best quality per gigabyte of VRAM and a 32K-token context. `bge-m3` supports dense and sparse (keyword) retrieval in one model, with an 8K-token context. |
| Reranker (optional) | Qwen3-Reranker-0.6B or bge-reranker-v2-m3, run from Python (Hugging Face Transformers) | A reranker re-scores the top retrieved chunks before they reach the language model, which improves citation precision. Neither is available in Ollama. |
| Document parsing | pypdfium2 for PDF, python-docx for DOCX | Chosen in step 5 of `docs/PLAN.md` (decision 27), because both reproduced the test documents exactly and in order. Docling keeps PDF table columns, but it mixed up clauses and misplaced tables. |
| OCR (later milestone) | PaddleOCR-VL-1.6 (0.9 billion parameters) or Docling's built-in OCR, with Tesseract 5 and OCRmyPDF as a CPU (Central Processing Unit) baseline | Published OCR benchmarks cover only Chinese and English. Test German scans before choosing. |
| Classification (later milestone) | The language model of the active profile | No separate model is needed. |
| Storage | SQLite with sqlite-vec | No server. sqlite-vec is still before version 1, so pin its version and keep it behind an interface. |
| Backup and export formats | Open decision | Section 5 describes the three promises they must keep. |
| API layer | FastAPI | Added when the desktop app needs it. The CLI calls the core directly. |
| Interface | CLI first, Tauri 2 desktop app later | See section 8. |
| Python tooling | uv | Already the project standard |

### VRAM budget

- `qwen3.5:9b` takes about 6.6 GB and the embedding model 0.6 to 1.5 GB, so loading both at once exceeds 8 GB. There are two options. The first is to run the embedding model on the CPU: indexing is a batch job, and a query embeds only one short sentence. The second is to choose `granite4.1:8b` at 5.3 GB.
- Set the Ollama context window (`num_ctx`) to 8K to 16K tokens. The default of 4,096 tokens is too small for RAG, and anything larger takes VRAM for the KV (key-value) cache.
- Switching the language model does not require re-indexing. Switching the embedding model does: every document must be re-embedded, because vectors from different embedding models are not compatible.

### Model profiles: standard and uncensored

- One configuration file defines the profiles. Each profile names a language model tag and a prompt template, and the profile is selected per session or per request (for example `--profile uncensored`).
- Each uncensored model is paired with the stock version of the same base model. Any difference in the answers then comes from the refusal removal, not from using a different model.
- Both profiles share the same embedding model and the same vector index, so switching profiles never touches the stored knowledge.
- Every answer is logged with the profile and the exact model tag that produced it, so the evaluation stays traceable.

### Uncensored models and the evaluation

- Abliteration removes the direction in a model's weights that triggers refusals. Research shows side effects beyond refusals: abliterated Gemma 4 and Qwen 3 models made more optimistic judgements and used fewer uncertainty words in self-critiques (arXiv 2607.17427). Practitioner guides also report sloppier instruction following and weaker multi-step reasoning.
- This affects a core requirement. Zambeel's abstention depends on the model following the instruction "answer only from the provided context and say when the answer is missing". An abliterated model may decline less often and hallucinate more.
- Recommendation: run the benchmark against both profiles. The evaluation harness makes the extra run cheap, and the comparison becomes a finding in its own right.
- 4-bit quantization costs abliterated and stock models about the same accuracy. Avoid 2-bit quantization, which loses noticeably more (arXiv 2612.06673).

---

## 10. Representative questions

- **"Does my rental contract allow me to keep a pet?"** Zambeel finds the clause, states the rule and cites the paragraph. It may add labelled general background on tenancy law.
- **"What is my notice period according to my employment contract?"** Zambeel extracts the termination clause and shows the supporting sentence.
- **"Does my liability insurance cover damage I cause while cycling?"** Zambeel reads the policy schedule, identifies the inclusion or exclusion, and cites the section.
- **"Which of my university modules gave me more than 8 credit points?"** Zambeel parses the transcript, filters it, and returns a cited list.
- **"When does my gym membership expire?"** Zambeel states the date and cites the clause. If no contract was imported, it says so.

---

## 11. Project status (December 2026)

Importing documents and searching them works on the command line. Written answers with citations come next. The planner agent keeps `docs/PLAN.md` up to date.

---

## 12. Open product decisions

1. **Language model.** `qwen3.5:9b` is the confirmed starting choice. `gemma4:e4b` and `granite4.1:8b` are the alternatives, each with its uncensored counterpart where one exists. Test it on invented German and English documents.
2. **Backup and export formats.** One single file is no longer needed (section 5). The stored data and backups will be encrypted. How, and in which open format the knowledge is exported, is still open.
3. **Weak computers.** Which smaller language model is good enough for 8 GB of memory without a graphics card? What follows the first milestone is decided: connected facts, starting with purchases.

---

## 13. Guiding principles

1. **Knowledge outlives files.** Extraction is permanent, and source files become optional once their content has been learned.
2. **Events, not overwrites.** Every update is appended with a timestamp, a source reference and a confidence score.
3. **Offline-first, cloud-optional.** Zambeel runs locally by default and uses the cloud only with explicit permission.
4. **Source traceability is non-negotiable.** Every personal fact is cited. This is what separates Zambeel from a chatbot that hallucinates.
5. **Modular by design.** Capture, processing and storage are swappable, and new stages do not require rewrites.
6. **Honest evaluation.** The quality gap of local models is a finding to measure, not a flaw to hide.

---

## 14. Working conventions for Claude in this project

- Never use em dashes as sentence punctuation; use commas, colons or periods instead. Hyphens in compound words and date ranges are fine.
- Expand every abbreviation in brackets the first time it is used.
- When asked to change one element, such as a heading, change only that element. Do not rewrite the surrounding text.
- When the user says a document is good, keep its content word for word and apply only the requested changes.
- In generated documents, use an automatic total-pages field for page numbering and never hardcode the total.
- Be direct. Skip unsolicited commentary.

---

## 15. Glossary

- **RAG (Retrieval-Augmented Generation):** retrieving relevant document passages and passing them to a language model, so that its answer is grounded in those passages.
- **Parametric knowledge:** knowledge stored in a model's weights during training, as opposed to knowledge supplied at query time.
- **Embedding:** a numeric vector that represents the meaning of a piece of text, so that texts with similar meanings have similar vectors.
- **Vector store:** a database that indexes embeddings for similarity search.
- **Chunk:** a short segment of a document that is embedded and retrieved as one unit.
- **Quantization:** storing model weights at lower numeric precision (for example 4-bit) to reduce memory use, at some cost in quality.
- **Abstention:** the system declining to answer when the documents do not contain the answer.
- **Hallucination:** an answer containing a claim that no source supports.
- **Faithfulness (groundedness):** whether an answer is consistent with the retrieved text.
- **Ground truth:** correct answers and supporting passages recorded by hand in advance, against which the system is scored.
- **Benchmark:** the labelled dataset of questions, answers and passages.
- **Evaluation harness:** the code that runs the benchmark and computes the metrics.
- **Abliteration:** editing a model's weights to remove the internal direction that causes refusals, which produces an "uncensored" model without retraining.
- **Reranker:** a model that re-scores retrieved chunks by their relevance to the question before they are passed to the language model.
- **Model profile:** a named configuration (for example standard or uncensored) that selects the language model and its prompt template.
