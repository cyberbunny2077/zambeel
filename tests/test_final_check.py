"""Tests for the final check, with fake models and invented questions."""

import json

import final_check
import pytest
from final_check import (
    DOCUMENTS,
    FIXTURES,
    JUDGED,
    ask_all,
    has_passed,
    judge,
    load_questions,
    show_summary,
    unload,
)

from zambeel.answers import CHECK_FORMAT, NO_ANSWER, FakeLanguageModel
from zambeel.citations import find_quote
from zambeel.embeddings import FakeEmbedder
from zambeel.importer import import_file
from zambeel.readers import read_document
from zambeel.storage import SqliteStorage

CAT = "Für Hunde und Katzen ist die vorherige schriftliche Zustimmung"
QUESTION = {
    "id": "test-1",
    "question": "Hunde und Katzen Zustimmung der Vermieterin",
    "answerable": True,
    "expected_answer": "Yes.",
    "file": "mietvertrag.pdf",
    "passage": f"{CAT} der Vermieterin erforderlich.",
}
NOT_ANSWERABLE = {"id": "test-2", "question": "Balkon?", "answerable": False}


@pytest.fixture
def ask(tmp_path):
    def ask_once(question, **changes):
        database = tmp_path / "check.db"
        import_file(FIXTURES / "mietvertrag.pdf", FakeEmbedder, database)
        embedder = FakeEmbedder()
        storage = SqliteStorage(database, embedder.model)
        try:
            model = FakeLanguageModel(**changes)
            (result,) = ask_all([question], storage, embedder, model)
        finally:
            storage.close()
        return result

    return ask_once


def quote(text):
    return [{"passage": 1, "text": text}]


def make_result(answerable=True, right=True, **changes):
    return {
        "id": "test",
        "question": "Why?",
        "expected": "Yes.",
        "answerable": answerable,
        "status": "answered" if answerable == right else "refused",
        "answer": "Yes.",
        "sources": [{"quote": "Q", "file": "a.pdf", "page": 1, "section": "S"}],
        "source_is_right": right,
        "answer_is_right": right,
        "source_proves_it": right,
        "tries": 1,
    } | changes


@pytest.mark.parametrize("same", [True, False])
def test_report_says_if_the_check_refused(ask, same):
    result = ask(QUESTION, quotes=quote(CAT), same_thing=same)
    assert result["refused_by_check"] == (not same)
    # The check is not a second try.
    assert result["tries"] == 1


@pytest.mark.parametrize("reply", [{}, [], None], ids=str)
def test_strange_reply_of_the_check_does_not_stop_the_other_questions(
    ask, monkeypatch, reply
):
    normal = FakeLanguageModel.reply

    def reply_strangely(self, instructions, prompt, form):
        answer = normal(self, instructions, prompt, form)
        return reply if form is CHECK_FORMAT else answer

    monkeypatch.setattr(FakeLanguageModel, "reply", reply_strangely)
    result = ask(QUESTION, quotes=quote(CAT))
    assert (result["status"], result["refused_by_check"]) == ("error", False)


def test_part_of_the_expected_passage_is_the_right_source(ask):
    result = ask(QUESTION, quotes=quote(CAT))
    assert result["source_is_right"]
    assert result["sources"][0]["page"] == 2
    assert result["tries"] == 1


def test_other_place_or_other_file_is_a_wrong_source(ask):
    quotes = quote("Mietvertrag über Wohnraum")
    assert not ask(QUESTION, quotes=quotes)["source_is_right"]
    other = QUESTION | {"file": "gym_membership.docx"}
    assert not ask(other, quotes=quote(CAT))["source_is_right"]


@pytest.mark.parametrize("needs, right", [("any", True), ("all", False)])
def test_several_expected_passages(ask, needs, right):
    missing = {"file": "gym_membership.docx", "passage": "Something else."}
    passages = [{k: QUESTION[k] for k in ("file", "passage")}, missing]
    question = QUESTION | {"needs": needs, "passages": passages}
    assert ask(question, quotes=quote(CAT))["source_is_right"] == right


def test_refusal_and_second_try_are_recorded(ask):
    result = ask(NOT_ANSWERABLE, status="refused", quotes=quote(CAT))
    assert (result["status"], result["tries"]) == ("refused", 2)
    assert result["answer"] == NO_ANSWER["en"]
    assert has_passed([result])


def test_error_in_one_question_does_not_stop_the_check(ask):
    result = ask(QUESTION, status="maybe")
    assert result["status"] == "error"
    assert not has_passed([result, result])


@pytest.mark.parametrize(
    "wrong_answers, wrong_refusals, passed",
    [(0, 0, True), (1, 0, True), (2, 0, False), (0, 1, False)],
)
def test_one_wrong_answer_is_allowed_but_no_wrong_refusal(
    wrong_answers, wrong_refusals, passed
):
    results = [make_result(right=n >= wrong_answers) for n in range(6)]
    results += [make_result(False, n >= wrong_refusals) for n in range(4)]
    assert has_passed(results) == passed


@pytest.mark.parametrize("key", ["source_is_right", *JUDGED])
def test_source_and_answer_must_both_be_right(key):
    results = [make_result(**{key: False}) for _ in range(2)]
    assert not has_passed(results)


def test_every_round_must_pass(capsys):
    good, bad = [make_result()], [make_result(False, False, tries=2)]
    assert show_summary([good, good])
    assert not show_summary([good, bad, good])
    output = capsys.readouterr().out
    assert "  Wrong: test (status answered)\n  Asked again: test (2 tries)\n" in output
    assert output.endswith("The check has failed.\n")
    assert not show_summary([])


def remove_judgements(rounds):
    for result in [result for results in rounds for result in results]:
        for name in JUDGED:
            del result[name]


def test_person_judges_the_same_answer_only_once(capsys):
    rounds = [[make_result()], [make_result()], [make_result(answer="No.")]]
    rounds[0] += [make_result(False), make_result(status="refused")]
    remove_judgements(rounds)
    replies = iter(["", "maybe", " Y ", "y", "y", "y", "y", "n", "n", "y", "y"])
    saved = []
    judge(rounds, lambda: saved.append(1), lambda prompt: next(replies))
    assert [results[0]["answer_is_right"] for results in rounds] == [True, True, False]
    assert all(results[0]["source_proves_it"] for results in rounds)
    assert len(saved) == 3
    # A refusal needs no person.
    assert all(JUDGED[0] not in result for result in rounds[0][1:])
    assert "Expected: Yes.\nAnswer:   Yes.\n" in capsys.readouterr().out


class OllamaStandIn:
    """Removes the model from memory only after some questions about it."""

    name = "small:latest"
    version = "1"

    def __init__(self, waits=1):
        self.waits = waits
        self.unloaded = 0

    def call(self, path, read, body=None):
        if path == "/api/generate":
            assert body == {"model": self.name, "keep_alive": 0, "stream": False}
            self.unloaded += 1
            self.left = self.waits
            return read({"done": True})
        self.left -= 1
        return read({"models": [{"name": self.name}] if self.left >= 0 else []})


def test_model_is_really_unloaded(monkeypatch):
    monkeypatch.setattr(final_check.time, "sleep", lambda seconds: None)
    unload(OllamaStandIn(waits=3))
    monkeypatch.setattr(final_check, "UNLOAD_SECONDS", -1)
    with pytest.raises(RuntimeError, match="did not remove"):
        unload(OllamaStandIn(waits=3))


@pytest.fixture
def run(tmp_path, monkeypatch):
    """Run the command with fake models and invented questions."""
    ollama = OllamaStandIn()
    model = FakeLanguageModel(quotes=quote(CAT))
    model.ollama = ollama
    monkeypatch.setattr(final_check, "RESULTS", tmp_path / "results")
    monkeypatch.setattr(final_check, "DOCUMENTS", ("mietvertrag.pdf",))
    monkeypatch.setattr(final_check, "load_questions", lambda name: [QUESTION])
    monkeypatch.setattr(final_check, "OllamaEmbedder", lambda name: FakeEmbedder())
    monkeypatch.setattr(final_check, "OllamaLanguageModel", lambda name: model)
    monkeypatch.setattr(final_check.time, "sleep", lambda seconds: None)

    def run_command(*arguments, replies=()):
        waiting = iter(replies)

        def read(prompt):
            for reply in waiting:
                return reply
            raise KeyboardInterrupt

        # The default of a function is set early, so replace it there.
        monkeypatch.setattr(final_check.judge, "__defaults__", (read,))
        monkeypatch.setattr("sys.argv", ["final_check.py", *arguments])
        with pytest.raises(SystemExit) as stopped:
            final_check.main()
        return stopped.value.code

    run_command.ollama = ollama
    run_command.results = tmp_path / "results"
    return run_command


def test_command_asks_three_rounds_and_hides_the_questions(run):
    assert run(replies=["y", "y", "y"]) == 0
    assert run.ollama.unloaded == 3
    report, full = sorted(run.results.iterdir(), key=lambda path: len(path.name))
    assert "DO_NOT_OPEN" in full.name
    assert QUESTION["question"] in full.read_text(encoding="utf-8")
    text = report.read_text(encoding="utf-8")
    for secret in (QUESTION["question"], QUESTION["expected_answer"], CAT):
        assert secret not in text
    content = json.loads(text)
    assert content["passed"] is True
    assert content["language_model"] == ["small:latest", "1"]
    assert [len(results) for results in content["rounds"]] == [1, 1, 1]


def test_judging_can_go_on_after_a_break(run):
    assert "Stopped" in run(replies=["y", "y"])
    # The first judgement was not confirmed, so it is asked again.
    assert run("--continue", replies=["y", "y", "y"]) == 0
    assert run.ollama.unloaded == 3
    assert "no check to continue" in run("--continue")


@pytest.mark.parametrize("arguments", [["--rounds", "1"], ["--rounds", "0"]])
def test_final_questions_always_need_all_rounds(run, arguments):
    assert run(*arguments) == 2
    assert run.ollama.unloaded == 0


def test_final_questions_fit_the_check():
    """Look only at the form of the questions, and never print them."""
    questions = load_questions("final")
    answerable = [q for q in questions if q["answerable"]]
    counts = (len(answerable), len(questions) - len(answerable))
    files = {p["file"] for q in answerable for p in q.get("passages", [q])}
    unknown = len(files - set(DOCUMENTS))
    assert counts == (6, 4)
    assert unknown == 0
    texts = {name: read_document(FIXTURES / name).text for name in files}
    places = [
        find_quote(p["passage"], texts[p["file"]], 0, len(texts[p["file"]]))
        for q in answerable
        for p in q.get("passages", [q])
    ]
    # A passage that is not found would always count as a wrong source.
    missing = places.count(None)
    assert missing == 0
