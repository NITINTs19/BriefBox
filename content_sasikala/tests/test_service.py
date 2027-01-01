import json

import pytest

from backend_rakesh import service, store

TEXT = "Hi, I make cakes at home and take orders on WhatsApp. Need a website where people can see my cakes and order online. It should look premium. Want it before Pongal."
CHOICES = {"customise": "full", "notice": "d2", "pay": "half", "notify": "whatsapp", "full_day": "auto", "cancel": "two_days", "content": "client", "done": "walk"}


@pytest.fixture(autouse=True)
def fresh_database(tmp_path, monkeypatch):
    monkeypatch.setenv("BRIEFBOX_DB", str(tmp_path / "test.db"))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(store, "_ready", False)


@pytest.fixture
def links():
    made = service.create({"text": TEXT})
    return made["key"], made["client_key"]


def do(key, action, **body):
    return service.act(key, {"action": action, **body})


def answer_all(client):
    for decision, option in CHOICES.items():
        result = do(client, "answer", decision=decision, option=option)
    return result


def approve_both(f, c):
    do(f, "approve", fingerprint=service.read(f)["brief"]["fingerprint"])
    return do(c, "approve", fingerprint=service.read(c)["brief"]["fingerprint"])


def test_full_journey_without_ai(links):
    f, c = links
    start = service.read(c)["brief"]
    assert (start["guess"], start["low"], start["high"]) == (5103, 3800, 8000)
    end = answer_all(c)["brief"]
    assert (end["guess"], end["low"], end["high"]) == (1, 6500, 6500)
    assert any("premium" in o["why"] for o in end["open"])  # unclear words stay open even at guess count 1
    do(f, "quote", quote=6500, minimum=5000)
    assert do(c, "ask", less=1000)["ask"]["status"] == "waiting"
    assert do(f, "reply", accept=True)["quote"] == 5500
    done = approve_both(f, c)
    assert len(done["versions"]) == 1 and done["intact"]


def test_skipped_question_is_to_be_confirmed(links):
    _, c = links
    result = do(c, "answer", decision="pay", later=True)
    assert "Payment: to be confirmed" in result["copy"]


def test_client_never_sees_the_minimum_price(links):
    f, c = links
    do(f, "quote", quote=6500, minimum=4321)
    low = do(c, "ask", less=3000)
    assert low["ask"]["status"] == "too_low" and low["quote"] == 6500
    for data in (low, service.read(c)):
        assert "4321" not in json.dumps(data) and "minimum" not in data and "client_key" not in data
    assert f not in json.dumps(service.read(c))


def test_too_low_request_suggests_cheaper_choices(links):
    f, c = links
    answer_all(c)
    do(f, "quote", quote=6500, minimum=6000)
    ideas = do(c, "ask", less=2000)["ask"]["ideas"]
    assert ideas and ideas[0]["saves"] >= ideas[-1]["saves"] > 0


@pytest.mark.parametrize("action", ["quote", "prices", "reply", "point", "type", "offer", "new_link", "delete"])
def test_client_cannot_do_freelancer_actions(links, action):
    with pytest.raises(service.Problem) as error:
        do(links[1], action)
    assert error.value.code == 403


def test_one_project_cannot_open_another(links):
    other = service.create({"text": "Portfolio website for a photographer"})
    assert service.read(other["client_key"])["text"] != service.read(links[1])["text"]
    with pytest.raises(service.Problem) as error:
        service.read("c" + "x" * 24)
    assert error.value.code == 404


def test_approval_is_lost_when_the_brief_changes(links):
    f, c = links
    do(f, "quote", quote=6000, minimum=5000)
    old = service.read(f)["brief"]["fingerprint"]
    assert do(f, "approve", fingerprint=old)["approved"]["freelancer"]
    assert not do(c, "answer", decision="pay", option="full")["approved"]["freelancer"]
    with pytest.raises(service.Problem) as error:
        do(c, "approve", fingerprint=old)
    assert error.value.code == 409


def test_edited_version_breaks_the_seal(links):
    f, c = links
    do(f, "quote", quote=6000, minimum=5000)
    approve_both(f, c)
    p, _, revision = store.find(f)
    p["versions"][0]["text"] = p["versions"][0]["text"].replace("6,000", "9,000")
    store.save(p, revision)
    assert service.read(f)["intact"] is False


def approved(links):
    f, c = links
    answer_all(c)
    do(f, "quote", quote=6500, minimum=5000)
    approve_both(f, c)
    return f, c


@pytest.mark.parametrize("text,kind", [("Please move the menu to the bottom", "minor"), ("Use a different font colour", "minor"),
                                       ("Add a customer login", "major"), ("I want cash on delivery only", "major"), ("Make it dance", "unsure")])
def test_change_check(links, text, kind):
    _, c = approved(links)
    assert do(c, "change", text=text)["changes"][0]["type"] == kind


def test_agreed_change_updates_the_brief_and_saves_a_version(links):
    f, c = approved(links)
    change = do(c, "change", text="I want cash on delivery only")["changes"][0]
    do(f, "offer", id=change["id"], type="major", price=0, days=1)
    result = do(c, "agree", id=change["id"])
    assert "Customer pays on delivery only" in result["copy"] and "refund" not in result["copy"].lower()
    assert len(result["versions"]) == 2 and result["intact"]


def test_menu_change_gets_a_polite_explanation(links):
    _, c = approved(links)
    note = do(c, "change", text="Move the menu to the bottom")["changes"][0]["note"]
    assert len(note["options"]) >= 2 and "wrong" not in note["text"].lower()


def test_new_link_stops_the_old_one(links):
    f, c = links
    new = do(f, "new_link")["client_key"]
    assert new != c and service.read(new)["role"] == "client"
    with pytest.raises(service.Problem):
        service.read(c)


def test_delete_removes_everything(links):
    f, c = links
    do(f, "delete")
    with pytest.raises(service.Problem):
        service.read(c)


def test_ai_failure_does_not_stop_the_product(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "bad")
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("offline")))
    made = service.create({"text": TEXT})
    assert service.read(made["key"])["brief"]["counts"]["confirmed"] >= 3


@pytest.mark.parametrize("body", [{}, {"text": ""}, {"text": "hi"}, {"text": 5}, {"text": "x" * 5001}])
def test_bad_requests_are_refused(body):
    with pytest.raises(service.Problem):
        service.create(body)


def test_unclear_words_can_be_explained(links):
    _, c = links
    do(c, "clarify", id="vague_style", text="Like the Paper Boat website")
    result = do(c, "clarify", id="vague_deadline", text="12 January 2027")
    assert "Look and style: Like the Paper Boat website" in result["copy"] and "Deadline: 12 January 2027" in result["copy"]
    assert result["brief"]["counts"]["unclear"] == 0


def test_unclear_feature_is_settled_with_yes_or_no():
    made = service.create({"text": "I need a website. Maybe online payment later."})
    result = do(made["client_key"], "clarify", id="payment", yes=False)
    assert next(p for p in result["points"] if p["id"] == "payment")["status"] == "excluded"


def test_answer_later_is_pending_and_not_missing(links):
    _, c = links
    before = service.read(c)["brief"]["counts"]
    after = do(c, "answer", decision="notice", later=True)["brief"]["counts"]
    assert after["pending"] == 1 and after["missing"] == before["missing"] - 1
