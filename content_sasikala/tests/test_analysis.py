import pytest

from ai_nitin import ai, analysis
from backend_rakesh.packs import pack


def labels(text):
    return {p["id"]: p["status"] for p in analysis.analyse(text)["points"]}


def test_example_from_the_problem_statement():
    found = labels("Build a modern website quickly.")
    assert found == {"website": "confirmed", "vague_style": "unclear", "vague_deadline": "unclear"}


@pytest.mark.parametrize("text", ["Maybe online payment later.", "Online payment if possible", "Not sure about online payment", "Do we need online payment?",
                                  "I am thinking about online payment", "Online payment would be nice", "online payment in the future"])
def test_doubt_is_never_confirmed(text):
    assert labels("I need a website. " + text)["payment"] == "unclear"


@pytest.mark.parametrize("text", ["No online payment.", "We don't need online payment", "Please do it without online payment", "skip online payment for now"])
def test_refusal_is_not_included(text):
    assert labels("I need a website. " + text)["payment"] == "excluded"


@pytest.mark.parametrize("text", ["Don't forget to add online payment", "Can you add online payment?", "It must have online payment"])
def test_real_requests_are_confirmed(text):
    assert labels("I need a website. " + text)["payment"] == "confirmed"


def test_careful_reading_wins_when_the_client_says_both():
    assert labels("I need login. Actually maybe login is not needed.")["login"] == "unclear"


def test_things_the_client_already_has_are_not_work():
    assert labels("Build a website. We already have a logo.")["logo"] == "context"


def test_every_quote_is_in_the_message():
    text = "We need a 5 page website, contact form and gallery. Maybe blog later. No login. Deadline 20 January 2027. Budget around Rs 15,000."
    for p in analysis.analyse(text)["points"]:
        assert text[p["at"]:p["at"] + len(p["quote"])] == p["quote"]


def test_exact_date_is_confirmed_and_festival_is_not():
    assert labels("Website by 20 January 2027")["deadline"] == "confirmed"
    assert labels("Website before Pongal")["vague_deadline"] == "unclear"


def test_two_page_counts_are_a_contradiction():
    assert labels("I need a 5 page website. Keep it to 3 pages.")["pages"] == "unclear"


def test_answers_in_the_message_are_not_asked_again():
    found = analysis.settled_decisions("Online store for dresses, cash on delivery only", pack("online_ordering"))
    assert found["pay"]["option"] == "delivery" and found["pay"]["quote"] == "cash on delivery"
    assert "pay" not in analysis.settled_decisions("Online store, maybe cash on delivery", pack("online_ordering"))


def test_project_type():
    assert analysis.detect_pack("I need a website to sell cakes and take orders") == "online_ordering"
    assert analysis.detect_pack("Portfolio website for a photographer") == "basic_website"
    assert analysis.detect_pack("Design a logo for my gym") == "other"


def test_ai_cannot_invent_a_point():
    text = "I need a website for my shop"
    assert analysis.verified(text, [{"feature": "login", "label": "Login", "quote": "customer login", "certain": True}]) == []


def test_ai_cannot_confirm_a_doubtful_point():
    text = "Website please. Maybe online payment later."
    found = analysis.verified(text, [{"feature": "payment", "label": "", "quote": "online payment", "certain": True}])
    assert found[0]["status"] == "unclear"


def test_ai_point_outside_the_list_needs_a_person():
    text = "Website with a loyalty stamp card"
    assert analysis.verified(text, [{"feature": "", "label": "Loyalty card", "quote": "loyalty stamp card", "certain": True}])[0]["status"] == "unclear"


def test_ai_never_overrules_the_rules():
    rule = analysis.analyse("Website. No login needed.")["points"]
    merged = analysis.merge(rule, [{"id": "login", "label": "Customer login", "status": "confirmed", "kind": "feature", "quote": "login", "at": 12, "question": "", "by": "ai"}])
    assert next(p for p in merged if p["id"] == "login")["status"] == "excluded"


def test_private_details_are_hidden_before_the_ai():
    text = "Call me on +91 98765 43210 or mail anu@example.com about 5 pages"
    hidden = ai.hide_private(text)
    assert "98765" not in hidden and "anu@" not in hidden and "5 pages" in hidden and len(hidden) == len(text)


@pytest.mark.parametrize("text", ["Login vendam.", "website la login vendam", "login page vendaam", "login nahi chahiye", "Website venum, login vendam, payment venum"])
def test_tamil_and_hindi_refusals(text):
    assert labels("Oru website venum. " + text)["login"] == "excluded"
    assert labels("Oru website venum. " + text)["website"] == "confirmed"


def test_tamil_refusal_only_covers_its_own_word():
    found = labels("Website venum, login vendam, online payment venum")
    assert found["login"] == "excluded" and found["payment"] == "confirmed"
    assert labels("Website venum. Oruvela online payment.")["payment"] == "unclear"


def test_ai_cannot_confirm_a_tamil_refusal():
    text = "Website venum. Login vendam."
    for quote in ("Login", "Login vendam"):
        assert analysis.verified(text, [{"feature": "login", "label": "", "quote": quote, "certain": True}])[0]["status"] == "excluded"
