"""Accounts, roles, proposals, chat and the demo."""
import json

import pytest

from ai_nitin import ai, assistant
from backend_rakesh import accounts, market, samples, service, store
from backend_rakesh.service import Problem

TEXT = "I want to build an online clothing store."


@pytest.fixture(autouse=True)
def fresh_database(tmp_path, monkeypatch):
    monkeypatch.setenv("BRIEFBOX_DB", str(tmp_path / "test.db"))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(store, "_ready", False)


def user(role, name="Anu"):
    return accounts.from_token(accounts.register({"email": f"{name}-{role}@example.com", "password": "long enough", "name": name, "role": role}))


@pytest.fixture
def posted():
    client = user("client")
    pid = market.post(client, {"text": TEXT})["id"]
    market.set_listing(client, pid, {"open": True, "title": "Clothing store"})
    return client, pid


OFFER = {"price": 8000, "minimum": 6000, "days": 10, "note": "I can do this."}


def test_client_and_freelancer_sign_in_separately():
    user("client")
    login = {"email": "Anu-client@example.com", "password": "long enough"}
    assert accounts.from_token(accounts.login({**login, "role": "client"}))["role"] == "client"
    with pytest.raises(Problem, match="client account"):
        accounts.login({**login, "role": "freelancer"})
    with pytest.raises(Problem, match="not right"):
        accounts.login({**login, "role": "client", "password": "wrong one"})


def test_password_and_session_are_not_saved_as_text():
    token = accounts.register({"email": "a@example.com", "password": "my secret word", "name": "A", "role": "client"})
    saved = str(store.rows("SELECT * FROM users")) + str(store.rows("SELECT * FROM sessions"))
    assert "my secret word" not in saved and token not in saved
    accounts.end_session(token)
    assert accounts.from_token(token) is None


def test_account_pauses_after_many_wrong_passwords():
    user("client")
    wrong = {"email": "anu-client@example.com", "password": "nope nope", "role": "client"}
    for _ in range(accounts.TRIES):
        with pytest.raises(Problem, match="not right"):
            accounts.login(wrong)
    with pytest.raises(Problem, match="Too many"):
        accounts.login({**wrong, "password": "long enough"})


@pytest.mark.parametrize("change", [{"email": "no"}, {"password": "short"}, {"role": "admin"}, {"name": ""}])
def test_bad_sign_up_is_refused(change):
    with pytest.raises(Problem):
        accounts.register({"email": "a@example.com", "password": "long enough", "name": "A", "role": "client", **change})


def test_one_email_has_one_account():
    user("client")
    with pytest.raises(Problem, match="already"):
        user("client")


def test_roles_are_checked_on_the_server(posted):
    client, pid = posted
    freelancer = user("freelancer", "Arun")
    for wrong in (lambda: market.jobs(client), lambda: market.propose(client, pid, OFFER), lambda: market.people(freelancer), lambda: market.proposals(freelancer, pid),
                  lambda: market.set_listing(freelancer, pid, {"open": False}), lambda: market.hire(freelancer, pid, {"proposal": "x"}), lambda: market.home(None),
                  lambda: service.act(pid, {"action": "quote", "quote": 1, "minimum": 0}, client)):
        with pytest.raises(Problem) as stopped:
            wrong()
        assert stopped.value.code in (401, 403)


def test_only_members_can_open_a_project(posted):
    client, pid = posted
    for stranger in (None, user("freelancer", "Arun"), user("client", "Other")):
        for read in (lambda: service.read(pid, stranger), lambda: market.chat(pid, stranger), lambda: market.say(pid, stranger, {"text": "hi"})):
            with pytest.raises(Problem, match="not found"):
                read()
    assert service.read(pid, client)["role"] == "client"


def test_from_post_to_approval(posted):
    client, pid = posted
    arun, mala = user("freelancer", "Arun"), user("freelancer", "Mala")
    assert market.jobs(arun)[0]["title"] == "Clothing store"
    market.propose(arun, pid, OFFER)
    market.propose(mala, pid, {**OFFER, "price": 9000})
    got = market.proposals(client, pid)["proposals"]
    assert [p["price"] for p in got] == [8000, 9000]
    assert "minimum" not in json.dumps(got) and "@" not in json.dumps(got)
    market.hire(client, pid, {"proposal": got[0]["id"]})
    seen = service.read(pid, arun)
    assert seen["role"] == "freelancer" and seen["quote"] == 8000 and seen["minimum"] == 6000
    assert "minimum" not in service.read(pid, client)
    assert market.jobs(mala) == []
    with pytest.raises(Problem):
        market.hire(client, pid, {"proposal": got[1]["id"]})
    for person in (arun, client):
        result = service.act(pid, {"action": "approve", "fingerprint": service.read(pid, person)["brief"]["fingerprint"]}, person)
    assert len(result["versions"]) == 1
    assert market.home(client)["projects"][0]["stage"] == "approved"


def test_client_can_correct_labels_only_until_someone_is_hired(posted):
    client, pid = posted
    service.act(pid, {"action": "point", "add": "Gift wrap"}, client)
    arun = user("freelancer", "Arun")
    market.propose(arun, pid, OFFER)
    market.hire(client, pid, {"proposal": market.proposals(client, pid)["proposals"][0]["id"]})
    with pytest.raises(Problem):
        service.act(pid, {"action": "point", "add": "Another"}, client)


def test_link_can_be_added_to_the_right_account():
    made = service.create({"text": TEXT})
    client = user("client")
    assert service.read(market.join(client, {"key": made["client_key"]})["id"], client)["role"] == "client"
    with pytest.raises(Problem):
        market.join(client, {"key": made["key"]})
    with pytest.raises(Problem, match="Another account"):
        market.join(user("client", "Other"), {"key": made["client_key"]})


def test_chat_without_ai_asks_and_understands(posted):
    client, pid = posted
    assert [m["by"] for m in market.chat(pid, client)["messages"]] == ["ai"]  # the assistant speaks first
    first = market.say(pid, client, {"text": "hello", "ai": True})["messages"][1]
    assert first["by"] == "ai" and first["ask"] == "options" and first["suggestions"] == []
    second = market.say(pid, client, {"text": "size and colour please", "ai": True, "via": "voice"})["messages"]
    assert second[0]["via"] == "voice" and second[1]["suggestions"][0]["option"] == "size_colour"
    assert next(d for d in service.read(pid, client)["decisions"] if d["id"] == "options")["answer"] is None  # nothing is saved without a click
    assert len(market.chat(pid, client)["messages"]) == 5
    assert market.chat(pid, client, second[0]["seq"])["messages"][0]["by"] == "ai"


def ai_says(monkeypatch, **reply):
    monkeypatch.setattr(ai, "ask", lambda prompt, schema, **k: json.dumps({"reply": "Okay.", "answers": [], "ask": "", **reply}))


def test_ai_suggestions_are_checked(posted, monkeypatch):
    client, pid = posted
    good = {"decision": "pay", "option": "online", "quote": "upi only"}
    ai_says(monkeypatch, answers=[good, {"decision": "cart", "option": "yes", "quote": "I want a cart"}, {"decision": "account", "option": "secret", "quote": "upi only"}, {"decision": "nothing", "option": "x", "quote": "upi only"}])
    assert [s["decision"] for s in market.say(pid, client, {"text": "UPI only for payment", "ai": True})["messages"][1]["suggestions"]] == ["pay"]
    ai_says(monkeypatch, answers=[good])
    assert market.say(pid, client, {"text": "maybe upi only", "ai": True})["messages"][1]["suggestions"] == []


def test_private_price_never_reaches_the_ai(posted, monkeypatch):
    client, pid = posted
    arun = user("freelancer", "Arun")
    market.propose(arun, pid, {**OFFER, "minimum": 6123})
    market.hire(client, pid, {"proposal": market.proposals(client, pid)["proposals"][0]["id"]})
    seen = []
    monkeypatch.setattr(ai, "ask", lambda prompt, schema, **k: seen.append(prompt))
    market.say(pid, arun, {"text": "what is left?", "ai": True})
    assert seen and "6123" not in seen[0]


def test_demo_accounts_are_separate_from_real_ones():
    priya = accounts.from_token(samples.start({"role": "client"}))
    arun = accounts.from_token(samples.switch(priya))
    assert (priya["role"], arun["role"]) == ("client", "freelancer")
    assert [j["title"] for j in market.jobs(arun)] == ["Online clothing store", "Pickle orders from home", "Dental clinic website"]
    real = user("freelancer", "Real")
    assert market.jobs(real) == [] and market.people(user("client", "Real")) == []
    with pytest.raises(Problem):
        samples.switch(real)
    with pytest.raises(Problem):
        accounts.login({"email": priya["email"], "password": "no password", "role": "client"})


def test_profile_is_cleaned():
    arun = user("freelancer", "Arun")
    saved = accounts.save_profile(arun, {"name": "Arun", "headline": "Shops", "skills": ["React", " "], "rate": 5000, "works": [{"title": "Site", "link": "https://example.com"}]})
    assert saved["skills"] == ["React"] and saved["works"][0]["title"] == "Site"
    with pytest.raises(Problem):
        accounts.save_profile(arun, {"name": "Arun", "works": [{"title": "Site", "link": "javascript:alert(1)"}]})


def test_assistant_asks_the_first_question_once(posted):
    client, pid = posted
    for _ in range(3):
        messages = market.chat(pid, client)["messages"]
    assert len(messages) == 1 and messages[0]["ask"] == "options" and "First question" in messages[0]["text"]
    assert market.say(pid, client, {"text": "size and colour", "ai": True})["messages"][1]["suggestions"][0]["option"] == "size_colour"


def test_conversation_goes_through_every_question_without_ai(posted):
    client, pid = posted
    market.chat(pid, client)
    asked = ["options"]
    for words in ("size and colour", "yes with a cart", "buy as a guest", "upi online only", "home delivery", "show sold out", "exchange", "i will send them", "works on phone"):
        asked.append(market.say(pid, client, {"text": words, "ai": True, "via": "voice"})["messages"][1]["ask"])
    assert len(set(asked)) == len(asked) and asked[-1] == ""  # no question is asked twice, and it reaches the end


def test_long_spoken_message_is_accepted(posted):
    client, pid = posted
    assert market.say(pid, client, {"text": "मुझे एक वेबसाइट चाहिए " * 150, "ai": True, "via": "voice"})["messages"][0]["via"] == "voice"


def test_hindi_is_asked_for_and_ask_sends_nothing(posted, monkeypatch):
    client, pid = posted
    seen = []
    monkeypatch.setattr(ai, "ask", lambda prompt, schema, **k: seen.append(prompt))
    sent = market.say(pid, client, {"ask": True, "language": "hi-IN"})["messages"]
    assert [m["by"] for m in sent] == ["ai"] and "LANGUAGE: Hindi." in seen[0]
    market.say(pid, client, {"text": "upi", "ai": True, "language": "ta-IN"})
    assert "LANGUAGE: Tamil." in seen[1]


def test_only_clients_can_post():
    with pytest.raises(Problem, match="Only a client"):
        market.post(user("freelancer", "Arun"), {"text": TEXT})


def test_assistant_moves_on_when_it_does_not_understand(posted):
    client, pid = posted
    market.chat(pid, client)
    asked = [market.say(pid, client, {"text": "hmm", "ai": True})["messages"][1]["ask"] for _ in range(3)]
    assert asked == ["options", "cart", "cart"]


def test_samples_show_every_stage():
    priya = accounts.from_token(samples.start({"role": "client"}))
    found = {p["id"]: p for p in market.home(priya)["projects"]}
    stage = {name: found[i]["stage"] for name, i in accounts.me(priya)["samples"].items()}
    assert stage == {"cakes": "agree", "shop": "open", "tuition": "approved", "photos": "draft"}
    assert found[priya["samples"]["cakes"]]["guess"] == 5103 and found[priya["samples"]["tuition"]]["guess"] == 1


def test_sample_changes_are_checked_against_the_brief():
    priya = accounts.from_token(samples.start({"role": "client"}))
    seen = service.read(priya["samples"]["tuition"], priya)
    assert [(c["type"], c["status"]) for c in seen["changes"]] == [("minor", "agreed"), ("major", "offered"), ("major", "new")]
    assert "Not included" in seen["changes"][1]["why"] and seen["intact"] and seen["approved"] == {"freelancer": True, "client": True}


def test_each_visitor_has_a_private_copy():
    one, two = (accounts.from_token(samples.start({"role": "client"})) for _ in range(2))
    assert not set(one["samples"].values()) & set(two["samples"].values())
    with pytest.raises(Problem):
        service.read(one["samples"]["cakes"], two)


def test_samples_hide_the_lowest_price_and_allow_a_new_proposal():
    priya = accounts.from_token(samples.start({"role": "client"}))
    shop = priya["samples"]["shop"]
    offers = market.proposals(priya, shop)["proposals"]
    assert [o["price"] for o in offers] == [7800, 9500] and all("minimum" not in o for o in offers)
    arun = accounts.from_token(samples.switch(priya))
    market.propose(arun, shop, {"price": 8000, "minimum": 7500, "days": 11, "note": "I have built stores."})
    assert len(market.proposals(priya, shop)["proposals"]) == 3


def test_assistant_moves_on_even_when_the_ai_asks_the_same_thing(monkeypatch):
    priya = accounts.from_token(samples.start({"role": "client"}))
    said = "Half payment now, balance delivery apo"
    monkeypatch.setattr(ai, "ask", lambda *a, **k: json.dumps({"reply": "Got it, half now. Should they pay all at once or half?", "speech": "", "ask": "pay", "answers": [{"decision": "pay", "option": "half", "quote": said}]}))
    answer = assistant.reply(service.read(priya["samples"]["cakes"], priya), "client", said, [])
    assert answer["suggestions"][0]["option"] == "half" and answer["ask"] == "customise"
    assert answer["text"] == "Got it, half now. Next: What can a customer change on an order?"
