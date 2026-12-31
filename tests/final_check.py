"""Ask the final questions with the real models, and judge the answers.

Run it with: uv run python tests/final_check.py
Code checks the sources and the refusals. A person judges if an answer is right and
if its source proves it. To go on after a break, add: --continue
"""

import argparse
import json
import sys
import tempfile
import time
import tomllib
from collections.abc import Callable
from contextlib import closing
from datetime import datetime
from pathlib import Path

from zambeel.answers import (
    CHECK_FORMAT,
    REPLY_FORMAT,
    SEARCH_LIMIT,
    Answer,
    LanguageModel,
    OllamaLanguageModel,
    answer_question,
    choose_passages,
)
from zambeel.citations import find_quote
from zambeel.cli import show
from zambeel.config import Config
from zambeel.embeddings import Embedder, OllamaEmbedder
from zambeel.importer import import_file
from zambeel.ollama import Ollama
from zambeel.storage import Match, SqliteStorage

FIXTURES = Path(__file__).parent / "fixtures"
RESULTS = Path(__file__).parent.parent / "docs" / "findings"
DOCUMENTS = (
    "employment_contract.pdf",
    "gym_membership.docx",
    "haftpflichtversicherung.docx",
    "mietvertrag.pdf",
)
# Only the practice questions ask about these.
PRACTICE_DOCUMENTS = ("biblioteca_2024.docx", "biblioteca_2025.docx")
ROUNDS = 3
# The full report contains the questions. Nobody who works on Zambeel reads it before
# the check has passed, because the questions must stay unknown.
FULL = "_DO_NOT_OPEN"
# How many answers can be wrong in a round. A refusal can never be wrong.
WRONG_ANSWERS = 1
# What a person decides about every answer.
JUDGED = ("answer_is_right", "source_proves_it")
# What a report can contain without giving away the questions.
PUBLIC = (
    "id",
    "answerable",
    "status",
    "refused_by_check",
    "source_is_right",
    *JUDGED,
    "tries",
    "seconds",
)
# How long to wait until Ollama has removed the model from memory.
UNLOAD_SECONDS = 30


class CountingModel:
    """Counts the tries, and notices if the check of an answer refused it."""

    def __init__(self, model: LanguageModel):
        self.model = model
        self.count = 0
        self.refused_by_check = False

    def reply(self, instructions: str, prompt: str, form: dict = REPLY_FORMAT) -> dict:
        # The check of an answer is not another try.
        self.count += form is REPLY_FORMAT
        reply = self.model.reply(instructions, prompt, form)
        if form is CHECK_FORMAT:
            # A strange reply is reported later, as an error of this question.
            same = reply.get("same_thing") if isinstance(reply, dict) else None
            self.refused_by_check = same is False
        return reply


def load_questions(name: str) -> list[dict]:
    text = (FIXTURES / f"{name}_questions.toml").read_text(encoding="utf-8")
    return tomllib.loads(text)["questions"]


def ask_all(
    questions: list[dict],
    storage: SqliteStorage,
    embedder: Embedder,
    model: LanguageModel,
) -> list[dict]:
    """Ask every question once, and check what code can check."""
    results = []
    vectors = embedder.embed([question["question"] for question in questions])
    for question, vector in zip(questions, vectors, strict=True):
        counting = CountingModel(model)
        matches = storage.find_closest(vector, SEARCH_LIMIT)
        passages = choose_passages(question["question"], matches)
        start = time.monotonic()
        try:
            answer = answer_question(question["question"], passages, counting)
        except RuntimeError as error:
            # A failed question counts as wrong, but the others are still asked.
            answer = Answer("error", str(error))
        results.append(
            {
                "id": question["id"],
                "question": question["question"],
                "answerable": question["answerable"],
                "expected": question.get("expected_answer", ""),
                "status": answer.status,
                "answer": answer.text,
                "sources": [
                    {
                        "quote": citation.text,
                        "file": citation.match and citation.match.document.filename,
                        "page": citation.page,
                        "section": citation.heading,
                    }
                    for citation in answer.citations
                ],
                "source_is_right": has_right_source(question, answer, matches),
                "refused_by_check": counting.refused_by_check,
                "tries": counting.count,
                "seconds": round(time.monotonic() - start, 1),
            }
        )
        show(f"  {question['id']}: {answer.status}")
    return results


def has_right_source(question: dict, answer: Answer, matches: list[Match]) -> bool:
    """Say if the answer cites the place where the expected passage is."""
    if not question["answerable"]:
        return False
    documents = {match.document.filename: match.document for match in matches}
    found = []
    for expected in question.get("passages", [question]):
        document = documents.get(expected["file"])
        place = document and find_quote(
            expected["passage"], document.text, 0, len(document.text)
        )
        found.append(
            bool(place)
            and any(
                citation.match
                and citation.match.document.filename == expected["file"]
                and citation.start < place[1]
                and place[0] < citation.end
                for citation in answer.citations
            )
        )
    return any(found) if question.get("needs") == "any" else all(found)


def judge(
    rounds: list[list[dict]],
    save: Callable[[], None],
    read: Callable[[str], str] = input,
) -> None:
    """Let a person judge every answer. The same answer is shown only once.

    Answers that were judged before a break are not asked again.
    """
    judged: dict[str, dict] = {}
    for result in [result for results in rounds for result in results]:
        if not result["answerable"] or result["status"] != "answered":
            continue
        key = json.dumps([result[name] for name in ("id", "answer", "sources")])
        if JUDGED[0] in result:
            judged[key] = {name: result[name] for name in JUDGED}
        elif key not in judged:
            judged[key] = ask_person(result, read)
        result.update(judged[key])
        save()


def ask_person(result: dict, read: Callable[[str], str]) -> dict[str, bool]:
    show("")
    show(f"Question: {result['question']}")
    show(f"Expected: {result['expected']}")
    show(f"Answer:   {result['answer']}")
    for source in result["sources"]:
        place = [source["file"] or "not found in the documents"]
        place += [f"page {source['page']}"] if source["page"] else []
        place += [f'section "{source["section"]}"'] if source["section"] else []
        show(f'Source:   "{source["quote"]}" ({", ".join(place)})')
    while True:
        judgement = {
            "answer_is_right": ask_yes_or_no("Is the answer right? (y/n) ", read),
            "source_proves_it": ask_yes_or_no("Does the source prove it? (y/n) ", read),
        }
        if ask_yes_or_no("Save this? (y/n) ", read):
            return judgement


def ask_yes_or_no(text: str, read: Callable[[str], str]) -> bool:
    while True:
        reply = read(text).strip().casefold()
        if reply in ("y", "n"):
            return reply == "y"


def is_right(result: dict) -> bool:
    if not result["answerable"]:
        return result["status"] == "refused"
    return result["source_is_right"] and all(result.get(name) for name in JUDGED)


def has_passed(results: list[dict]) -> bool:
    wrong = [result for result in results if not is_right(result)]
    return len(wrong) <= WRONG_ANSWERS and all(r["answerable"] for r in wrong)


def show_summary(rounds: list[list[dict]]) -> bool:
    """Show the result of every round, and return if all have passed."""
    show("")
    for number, results in enumerate(rounds, start=1):
        for name, answerable in (("answers", True), ("refusals", False)):
            group = [is_right(r) for r in results if r["answerable"] == answerable]
            show(f"Round {number}: {sum(group)} of {len(group)} {name} right")
        for result in results:
            if not is_right(result):
                show(f"  Wrong: {result['id']} ({explain(result)})")
        again = [f"{r['id']} ({r['tries']} tries)" for r in results if r["tries"] > 1]
        if again:
            show(f"  Asked again: {', '.join(again)}")
    passed = bool(rounds) and all(has_passed(results) for results in rounds)
    show(f"The check has {'passed' if passed else 'failed'}.")
    return passed


def explain(result: dict) -> str:
    if result["status"] != ("answered" if result["answerable"] else "refused"):
        return f"status {result['status']}"
    if not result["source_is_right"]:
        return "wrong source"
    if not result.get("answer_is_right"):
        return "wrong answer"
    return "source does not prove it"


def save_report(report: dict, file: Path) -> None:
    """Save the full report, and a second one without the questions."""
    rounds = [
        [{name: r[name] for name in PUBLIC if name in r} for r in results]
        for results in report["rounds"]
    ]
    for path, content in (
        (file, report),
        (file.with_name(file.name.replace(FULL, "")), report | {"rounds": rounds}),
    ):
        text = json.dumps(content, ensure_ascii=False, indent=1)
        # Replace the old file in one go, so that a stop never leaves half a file.
        new = path.with_suffix(".new")
        new.write_text(text, encoding="utf-8")
        new.replace(path)


def find_unfinished(name: str) -> tuple[dict, Path]:
    """Return the latest report whose answers are not all judged."""
    files = sorted(RESULTS.glob(f"{name}_check_*{FULL}.json"))
    if files:
        report = json.loads(files[-1].read_text(encoding="utf-8"))
        if "passed" not in report and len(report["rounds"]) == report["planned"]:
            return report, files[-1]
    sys.exit("Error: there is no check to continue, so start a new one.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--practice", action="store_true", help="try the command")
    parser.add_argument("--rounds", type=int, help="only together with --practice")
    parser.add_argument(
        "--continue", action="store_true", dest="go_on", help="judge the other answers"
    )
    arguments = parser.parse_args()
    if arguments.rounds is not None and not arguments.practice:
        parser.error(f"the final questions always need {ROUNDS} rounds")
    if arguments.rounds is not None and arguments.rounds < 1:
        parser.error("at least one round is needed")

    name = "practice" if arguments.practice else "final"
    try:
        if arguments.go_on:
            report, file = find_unfinished(name)
        else:
            report, file = ask_rounds(name, arguments.rounds or ROUNDS)
        judge(report["rounds"], lambda: save_report(report, file))
    except (KeyboardInterrupt, EOFError):
        show("")
        sys.exit("Stopped. If all rounds were done, go on with: --continue")
    except RuntimeError as error:
        sys.exit(f"Error: {error}")
    report["passed"] = show_summary(report["rounds"])
    save_report(report, file)
    show(f"Saved in {RESULTS}")
    sys.exit(0 if report["passed"] else 1)


def ask_rounds(name: str, rounds: int) -> tuple[dict, Path]:
    """Ask all questions in every round, with a database only for this check."""
    documents = DOCUMENTS + (PRACTICE_DOCUMENTS if name == "practice" else ())
    # The models come first, so that a missing one is reported at once.
    embedder = OllamaEmbedder(Config().embedding_model)
    model = OllamaLanguageModel(Config().language_model)
    questions = load_questions(name)
    now = datetime.now()
    report = {
        "date": now.isoformat(timespec="seconds"),
        "questions": name,
        "documents": documents,
        "embedding_model": [embedder.model.name, embedder.model.version],
        "language_model": [model.ollama.name, model.ollama.version],
        "planned": rounds,
        "rounds": [],
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    file = RESULTS / f"{name}_check_{now:%Y-%m-%d_%H-%M-%S}{FULL}.json"
    with tempfile.TemporaryDirectory() as folder:
        database = Path(folder) / "check.db"
        show("Importing the documents ...")
        for document in documents:
            import_file(FIXTURES / document, lambda: embedder, database)
        with closing(SqliteStorage(database, embedder.model)) as storage:
            for number in range(1, rounds + 1):
                show(f"Round {number} of {rounds}: loading the model again ...")
                unload(model.ollama)
                report["rounds"].append(ask_all(questions, storage, embedder, model))
                save_report(report, file)
    return report, file


def unload(ollama: Ollama) -> None:
    """Remove the model from memory. The next question loads it again."""
    body = {"model": ollama.name, "keep_alive": 0, "stream": False}
    ollama.call("/api/generate", lambda answer: answer["done"], body)
    end = time.monotonic() + UNLOAD_SECONDS
    while ollama.name in ollama.call(
        "/api/ps", lambda answer: [model["name"] for model in answer["models"]]
    ):
        if time.monotonic() > end:
            raise RuntimeError("Ollama did not remove the model from memory")
        time.sleep(0.5)


if __name__ == "__main__":
    main()
