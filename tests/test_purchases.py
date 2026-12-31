"""Check the invented purchase files and what is expected from them."""

import re
import tomllib
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from zambeel.readers import read_document

PURCHASES = Path(__file__).parent / "fixtures" / "purchases"
EXPECTED = tomllib.loads((PURCHASES / "expected.toml").read_text(encoding="utf-8"))
FACTS = {fact["id"]: fact for fact in EXPECTED["facts"]}
QUESTIONS = EXPECTED["questions"]
FILES = sorted([*PURCHASES.glob("*.pdf"), *PURCHASES.glob("*.docx")])
BOUGHT = {fact["thing"]: fact for fact in FACTS.values() if fact["kind"] == "purchase"}
# Whether each kind of event costs money (1), brings money back (-1) or neither (0).
KINDS = {
    "purchase": 1,
    "repair": 1,
    "service": 1,
    "cashback": -1,
    "refund": -1,
    "return": 0,
    "exchange": 0,
    "warranty": 0,
    "estimate": 0,
}
ENGLISH = """January February March April May June July August September October November
December"""
GERMAN = """Januar Februar März April Mai Juni Juli August September Oktober November
Dezember"""
MONTHS = {
    name: number
    for names in (ENGLISH, GERMAN)
    for number, name in enumerate(names.split(), start=1)
}


def count(quote, text):
    """Count a quote, allowing line breaks where it has spaces."""
    pattern = r"\s+".join(re.escape(word) for word in quote.split())
    return len(re.findall(rf"(?<!\w){pattern}(?!\w)", text))


def find_amounts(text):
    """Return all amounts in euros, written like €1.50 or 1,50 €."""
    found = re.findall(r"€(\d+\.\d\d)|(\d+,\d\d) €", text)
    return {
        Decimal(english or german.replace(",", ".")) for english, german in found
    }


def find_dates(text):
    """Return all dates, written like 3 March 2026 or 3. März 2026."""
    found = re.findall(r"(\d+)\.? (\w+) (\d{4})", text)
    return {
        date(int(year), MONTHS[month], int(day))
        for day, month, year in found
        if month in MONTHS
    }


def add_costs(facts, thing=None):
    """Add the costs. Unclear links only count if the user has named the thing."""
    clear = [fact for fact in facts if "thing" in fact or thing in fact["candidates"]]
    return sum(Decimal(fact["cost"]) for fact in clear)


def test_every_file_has_a_source_and_a_fact():
    names = {file.name for file in FILES}
    sources = {source.stem for source in (PURCHASES / "sources").glob("*.html")}
    assert len(names) == 20
    assert {file.stem for file in FILES} == sources
    assert {fact["file"] for fact in FACTS.values()} == names
    assert len(FACTS) == len(EXPECTED["facts"])


@pytest.mark.parametrize("file", FILES, ids=lambda file: file.name)
def test_files_are_read_without_warnings(file):
    assert read_document(file).warnings == ()


@pytest.mark.parametrize("fact", FACTS.values(), ids=FACTS)
def test_quotes_prove_the_fact(fact):
    text = read_document(PURCHASES / fact["file"]).text
    for quote in fact["quotes"]:
        assert count(quote, text) == 1, quote

    quotes = "\n".join(fact["quotes"])
    for name in ("product", "shop", "reference", "own_number"):
        assert name not in fact or count(fact[name], quotes)
    assert {fact[name] for name in ("date", "until") if name in fact} <= find_dates(
        quotes
    )
    # Every amount in the quotes was either paid, or is marked as not paid.
    cost = Decimal(fact["cost"])
    amounts = {abs(cost), *map(Decimal, fact.get("no_cost", []))} - {Decimal(0)}
    assert find_amounts(quotes) == amounts
    # 1 if it costs money, -1 if money came back, and 0 if neither.
    assert (cost > 0) - (cost < 0) == KINDS[fact["kind"]]


@pytest.mark.parametrize("fact", FACTS.values(), ids=FACTS)
def test_no_field_is_missing(fact):
    is_purchase = fact["kind"] == "purchase"
    assert ("product" in fact) == ("shop" in fact) == is_purchase
    assert ("until" in fact) == (fact["kind"] == "warranty")
    # Only this file does not say when it happened.
    assert ("date" in fact) == (fact["id"] != "coffee-machine-return")
    if "until" in fact:
        assert fact["date"] < fact["until"]


@pytest.mark.parametrize("fact", FACTS.values(), ids=FACTS)
def test_link_is_clear_only_with_the_same_number(fact):
    text = read_document(PURCHASES / fact["file"]).text
    linked = [thing for thing in BOUGHT if count(BOUGHT[thing]["reference"], text)]
    if "thing" in fact:
        assert linked == [fact["thing"]]
        assert fact["reference"] == BOUGHT[fact["thing"]]["reference"]
    else:
        assert linked == [] and "reference" not in fact
        assert fact["candidates"] and set(fact["candidates"]) <= set(BOUGHT)


def find_mistakes(question):
    """Return what is wrong with a question, without showing any of its content."""
    facts = [FACTS[name] for name in question["facts"]]
    unclear = [fact for fact in facts if "candidates" in fact]
    # A person judges the answers with this text, so it must be right too.
    answer = question.get("expected_answer", "")
    quotes = "\n".join(quote for fact in facts for quote in fact["quotes"])
    totals = {Decimal(question["total"])} if "total" in question else set()
    things = {fact["thing"] for fact in facts if "thing" in fact}
    # The results after the user has said which thing is meant.
    named = question.get("total_if", {})
    candidates = {thing for fact in unclear for thing in fact["candidates"]}

    checks = {
        "answer or facts missing": bool(facts) == bool(answer),
        "ask": question.get("ask", False) == bool(unclear),
        "amount in the answer": find_amounts(answer) <= find_amounts(quotes) | totals,
        "date in the answer": find_dates(answer) <= find_dates(quotes),
    }
    if totals:
        # All costs of the things count, so that none can be forgotten.
        everything = [fact for fact in FACTS.values() if fact.get("thing") in things]
        cost = add_costs(facts)
        is_complete = cost == add_costs(everything)
        checks["total"] = totals == {cost}
        checks["partial"] = question.get("partial", False) != is_complete
        # An answer can say "nothing" instead of €0.00.
        checks["total in the answer"] = totals <= find_amounts(answer) | {Decimal(0)}
        checks["total_if things"] = set(named) == candidates
        checks["total_if"] = all(
            Decimal(total)
            == cost + (add_costs(unclear, thing) if thing in things else 0)
            for thing, total in named.items()
        )
    return [name for name, is_right in checks.items() if not is_right]


@pytest.mark.parametrize("question", QUESTIONS, ids=lambda question: question["id"])
def test_questions_fit_the_facts(question):
    assert find_mistakes(question) == []


def test_the_difficult_cases_are_there():
    unclear = [fact for fact in FACTS.values() if "candidates" in fact]
    assert any(len(fact["candidates"]) > 1 for fact in unclear)
    assert any("no_cost" in fact for fact in FACTS.values())
    # Questions without an answer, with a calculation, and with an unclear link.
    assert sum(not question["facts"] for question in QUESTIONS) == 3
    assert sum("total" in question for question in QUESTIONS) == 8
    assert sum(question.get("ask", False) for question in QUESTIONS) == 2
    assert {question["language"] for question in QUESTIONS} == {"de", "en"}
    shown = {name for question in QUESTIONS for name in question.get("shows", [])}
    assert shown == {"rounded", "several"}


def test_final_questions_fit_the_facts():
    """Show only the number of a wrong question, and never its content."""
    text = (PURCHASES / "final_questions.toml").read_text(encoding="utf-8")
    questions = tomllib.loads(text)["questions"]
    count_of_questions = len(questions)
    count_of_ids = len({question["id"] for question in questions})
    assert (count_of_questions, count_of_ids) == (10, 10)
    wrong = {}
    for number, question in enumerate(questions, start=1):
        try:
            mistakes = find_mistakes(question)
        except Exception:
            # The error itself could show a part of the question.
            mistakes = ["cannot be checked"]
        if mistakes:
            wrong[number] = mistakes
    assert wrong == {}
