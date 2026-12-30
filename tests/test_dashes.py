"""Tests for telling a minus sign from other dashes."""

import itertools
import time

import pytest
from test_citations import cite, make_match

from zambeel.dashes import find_dashes, find_lost_minus


@pytest.mark.parametrize(
    "quote, text, shown",
    [
        ("€900", "Balance: -€900", "-€900"),
        ("900 euros", "Balance: -900 euros", "-900 euros"),
        ("900 euros", "Balance: -€900 euros", "-€900 euros"),
        ("€ 900,00", "Saldo: -€ 900,00", "-€ 900,00"),
        ("$900 due", "Balance: -US$900 due", "-US$900 due"),
        ("900 fällig", "Saldo: -Fr. 900 fällig", "-Fr. 900 fällig"),
        ("CHF 900", "Saldo -CHF 900", "-CHF 900"),
        ("￥900", "余额：－￥900", "－￥900"),
        ("900 euros", "Balance: \u2212900 euros", "\u2212900 euros"),
        ("900 euros", "Balance: \u2010900 euros", "\u2010900 euros"),
        ("900 euros", "Balance: -\u200b900 euros", "-\u200b900 euros"),
        ("5 °C warm", "Es ist -5 °C warm", "-5 °C warm"),
        ("Saldo 900,00", "Saldo 900,00- vom Mai", "Saldo 900,00-"),
        ("Saldo 900", "Saldo 900 €- vom Mai", "Saldo 900 €-"),
        ("1.900,00", "Saldo: (-1.900,00)", "-1.900,00"),
        ("900元", "余额-900元。", "-900元"),
        ("900,00", "Saldo EUR-900,00", "-900,00"),
        ("900,00", "Saldo-900,00", "-900,00"),
        ("1 900,00", "Saldo 1 900,00- vom Mai", "1 900,00-"),
        # Nothing can be subtracted from a date or a time.
        ("500,00 € Miete", "01.05.2026 -500,00 € Miete", "-500,00 € Miete"),
        ("500,00 € Miete", "01.05. -500,00 € Miete", "-500,00 € Miete"),
        ("500,00 € Miete", "2026-05-01 -500,00 € Miete", "-500,00 € Miete"),
        ("€500 rent", "1 May 2026 -€500 rent", "-€500 rent"),
        ("€500 rent", "05/01/2026-€500 rent", "-€500 rent"),
        ("500,00 € Miete", "9:30 -500,00 € Miete", "-500,00 € Miete"),
        ("500,00 €", "1.200,00 € -500,00 €", "-500,00 €"),
        ("500,00 €", "Miete-500,00 €", "-500,00 €"),
        ("Miete-500,00 €", "Miete-500,00 €", "Miete-500,00 €"),
        ("500,00", "Konto\n1.200,00 500,00-", "500,00-"),
        ("Miete 500,00", "Konto\nMiete 500,00-\n02.05. Strom 80,00-", "Miete 500,00-"),
        ("Miete 500,00", "Miete 500,00- 02.05.2026", "Miete 500,00-"),
        ("Miete 500,00", "Konto\nMiete 500,00-\n80,00- Strom", "Miete 500,00-"),
    ],
)
def test_minus_is_shown_with_its_number(quote, text, shown):
    citation = cite(quote, make_match(text))
    assert citation.text == shown
    assert len(citation.negative) == 1
    assert not citation.unclear_dash


@pytest.mark.parametrize(
    "quote, text, shown",
    [
        ("12 days", "It takes 10-12 days", "10-12 days"),
        ("12 days", "It takes 10 \u2013 12 days", "10 \u2013 12 days"),
        ("It takes 10", "It takes 10-12 days", "It takes 10-12"),
        ("€12 per day", "Costs: €10-€12 per day", "€10-€12 per day"),
        ("12 % Zinsen", "Es sind 10 %-12 % Zinsen", "10 %-12 % Zinsen"),
        ("3. Mai", "Vom 1.-3. Mai", "1.-3. Mai"),
        ("17:00 geöffnet", "Von 9:00-17:00 geöffnet", "9:00-17:00 geöffnet"),
        ("05.05.2026", "01.05.2026 - 05.05.2026", "01.05.2026 - 05.05.2026"),
        ("3 May", "Open 1-3 May", "1-3 May"),
        ("17:00 Uhr", "Geöffnet 9-17:00 Uhr", "9-17:00 Uhr"),
        ("05.05.", "Kontoauszug 01.05. - 05.05.", "01.05. - 05.05."),
        ("11 % Zinsen", "Kredit: 9 - 11 % Zinsen", "9 - 11 % Zinsen"),
        ("开放时间10-12点", "图书馆的开放时间10-12点。", "开放时间10-12点"),
        ("12点", "图书馆的开放时间10-12点。", "10-12点"),
        ("12 days", "Rules:\n- 10 - 12 days\n- Ask", "10 - 12 days"),
        ("03-01 begins", "On 2027-03-01 begins", "2027-03-01 begins"),
    ],
)
def test_range_is_shown_whole(quote, text, shown):
    citation = cite(quote, make_match(text))
    assert citation.text == shown
    assert citation.negative == ()
    assert not citation.unclear_dash


@pytest.mark.parametrize("quote", ["0000-0827", "0827", "HF-0000", "number HF"])
def test_part_of_a_code_is_not_a_quote(quote):
    match = make_match("The number HF-0000-0827 is yours")
    assert cite(quote, match).match is None
    whole = cite("number HF-0000-0827", match)
    assert whole.text == "number HF-0000-0827"
    assert whole.negative == ()


@pytest.mark.parametrize(
    "quote, text",
    [
        ("900 euros", "Costs:\n- 900 euros for rent\n- 20 euros for water"),
        ("20 euros", "- 900 euros for rent\n- 20 euros"),
        ("900 euros", "Costs:\n- Rent\n- 900 euros"),
        ("900 euros", "Rent - 900 euros"),
        ("900 euros", "Rent \u2013 900 euros"),
        ("The rent is 24", "The rent is 24- und 36-monatlich"),
        ("Preis: 900", "Preis: 900,- Euro"),
        ("Pets", "Rules: - Pets"),
    ],
)
def test_other_dashes_are_left_out(quote, text):
    citation = cite(quote, make_match(text))
    assert citation.text == quote
    assert citation.negative == ()
    assert not citation.unclear_dash


@pytest.mark.parametrize(
    "quote, text, shown",
    [
        ("900 euros", "Balance: - 900 euros", "- 900 euros"),
        ("900 due", "Balance: - €900 due", "- €900 due"),
        ("900 due", "Balance: - CHF 900 due", "- CHF 900 due"),
        ("900", "Balance | - 900 | May", "- 900"),
        ("900 euros", "Kontostand - 900 euros", "- 900 euros"),
        ("900 euros", "Rent\n- 900 euros\nPets", "- 900 euros"),
        ("900 euros", "May:\n- 900 euros\n- 20 euros", "- 900 euros"),
        ("900,00", "Saldo EUR - 900,00", "- 900,00"),
        ("900", "Balance (EUR) - 900", "- 900"),
        ("900", "- 900 | May\n- 500 | June", "- 900"),
        ("12 days", "It takes 10 -12 days", "-12 days"),
        ("500,00 €", "01.05.2026 - 500,00 €", "- 500,00 €"),
        # In a text about banking, no dash before an amount is left out.
        ("900 euros", "Bank statement\nRent - 900 euros", "- 900 euros"),
        ("900", "Kontoauszug\n- Miete\n- 900\n- Strom", "- 900"),
        ("500,00", "Darlehen: 900,00 - 500,00", "900,00 - 500,00"),
        ("Rest 900", "Kredit, Rest 900- im Mai", "Rest 900-"),
        ("Rest 900,00", "Konto\nRest 900,00 -\nEnde", "Rest 900,00 -"),
        ("900", "Kredit: 900 - 500", "900 - 500"),
        ("900 Miete", "Kontoauszug\n- 900 Miete\n- 20 Strom", "- 900 Miete"),
        ("900 Franken", "Konto\nAbhebung - 900 Franken", "- 900 Franken"),
        ("500,00 €", "Konto\nMiete Mai 2026 - 500,00 €", "- 500,00 €"),
        ("500,00 €", "Konto\nMiete 05/2026 - 500,00 €", "- 500,00 €"),
        ("300,00 €", "Konto\nRechnung 4711 - 300,00 €", "- 300,00 €"),
        ("$500", "Loan\nMay 1st, 2026 - $500", "- $500"),
        ("12.50.", "Bank\nFee - 12.50.", "- 12.50."),
        ("500", "Konto\nMiete-500 bezahlt", "-500"),
        ("900 lei", "Extras de cont\nChirie - 900 lei", "- 900 lei"),
        ("900 euros", "Hipoteca\nPago - 900 euros", "- 900 euros"),
        ("900 euros", "Hypothèque\nLoyer - 900 euros", "- 900 euros"),
        ("900 Euro", "Hypothek\nRate - 900 Euro", "- 900 Euro"),
        ("900 pounds", "Mortgage\nRate - 900 pounds", "- 900 pounds"),
        ("900 人民币", "对账单\n取款 - 900 人民币", "- 900 人民币"),
        ("20,00", "- 900,00 €\n- 20,00 €\nEnd", "- 20,00 €"),
        ("Balance: - 900", "Balance: - 900 due", "Balance: - 900"),
        ("￥900 押金", "余额：- ￥900 押金", "- ￥900 押金"),
    ],
)
def test_unclear_dash_is_shown_and_marked(quote, text, shown):
    citation = cite(quote, make_match(text))
    assert citation.text == shown
    assert citation.unclear_dash
    assert citation.negative == ()


@pytest.mark.parametrize(
    "answer, lost",
    [
        ("The balance is 1,900.00 euros.", ["1.900,00"]),
        ("The balance is 1900 euros.", ["1.900,00"]),
        ("The balance is -1,900 euros.", []),
        ("The balance is -€1,900.00.", []),
        ("The balance is negative.", []),
        ("Balance: - 1900", []),
        ("It is minus 1,900 euros.", []),
        ("Der Saldo ist minus €1.900.", []),
    ],
)
def test_minus_that_is_missing_in_the_answer_is_found(answer, lost):
    assert find_lost_minus(answer, ["1.900,00", "1.900,00"]) == lost


def test_minus_in_front_of_a_range_is_kept():
    citation = cite("10 °C kalt", make_match("Es ist -5 - 10 °C kalt"))
    assert citation.text == "-5 - 10 °C kalt"
    assert citation.negative == ("5",)


def test_title_can_say_that_a_text_is_about_banking():
    text = "Bank statement\n" + "Some words. " * 100 + "\nRent - 900 euros"
    assert cite("900 euros", make_match(text)).unclear_dash
    loan = make_match("Kredit\nLaufzeit - 3 Monate")
    assert cite("3 Monate", loan).text == "3 Monate"


@pytest.mark.parametrize(
    "text", ["-", "1-", "a-1", "A", "9 ", "1 000 ", "1.", "1 May-"]
)
def test_long_unusual_text_takes_no_time(text):
    long = text * (6_000 // len(text))
    start = time.monotonic()
    find_dashes(long, 0, len(long))
    assert time.monotonic() - start < 5


BEFORE = ("", "Rest ", "05/02 ", "02.05.2026 ", "02.05. 03.05. ", "Mai 2026 ")
BEFORE += ("RG-4711 ", "Miete | ", "Miete Müller      ", "(", "Rate 3 ", "10:30 ")
AFTER = ("", " Miete", " 05/03 80.00", " 02.05.2026", " 4711", "\n02.05. Strom 80,00")
AFTER += ("\n80,00 Strom", " | 155,00", ".", ")", " an Max", " 1.200,00", " 9:30")
AMOUNTS = ("500,00", "500.00", "1.500,00", "1 500,00", "1,500.00", "1'500.00")
AMOUNTS += ("500", "125")
SIGNED = (
    *("-{}", "- {}", "\u2212{}", "\u2013 {}", "-   {}", "-€{}", "-€ {}", "- EUR {}"),
    *("EUR -{}", "EUR - {}", "-SGD {}", "-₹{}", "-Euro {}", "-EUR  {}", "- | {}"),
    *("{}-", "{} -", "{}-EUR", "{} EUR-", "{} EUR -", "{} €-", "{}\u2212"),
)


@pytest.mark.parametrize("signed", SIGNED)
def test_no_combination_loses_a_minus_in_a_text_about_banking(signed):
    """Every quote with the amount shows its dash, or it is not accepted."""
    lost = []
    for before, amount, after in itertools.product(BEFORE, AMOUNTS, AFTER):
        text = f"Kontoauszug\n{before}{signed.format(amount)}{after}"
        citation = cite(amount, make_match(text))
        marked = citation.negative or citation.unclear_dash
        if citation.match and not marked:
            lost.append((text, citation.text))
    assert (len(lost), lost[:5]) == (0, [])


@pytest.mark.parametrize(
    "quote, text",
    [
        ("Laufzeit - 3 Monate", "Kredit\nLaufzeit - 3 Monate"),
        ("3 Monate", "Kredit\nLaufzeit - 3 Monate"),
        ("24-monatlich", "Kredit\nZahlung 24-monatlich"),
        ("Zahlung 24", "Kredit\nZahlung 24-monatlich"),
        ("KB-0000-4711", "Bank\nKundennummer KB-0000-4711"),
        ("Miete", "Kontoauszug\n01.05.2026 - Miete"),
        ("01.05.2026", "Kontoauszug\n01.05.2026 - Miete"),
        ("9 - 11 % Zinsen", "Kredit\n9 - 11 % Zinsen"),
        ("01.05. - 05.05.", "Kontoauszug 01.05. - 05.05."),
        ("500,00", "Kontoauszug\n02.05. Miete 500,00\n- Ende"),
    ],
)
def test_text_about_banking_gets_no_note_without_a_reason(quote, text):
    citation = cite(quote, make_match(text))
    assert citation.text == quote
    assert citation.negative == ()
    assert not citation.unclear_dash
