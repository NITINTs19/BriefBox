"""Checks the voice and language parts with a pretend AI, so that no internet is needed."""
import base64

import pytest

from ai_nitin import ai, assistant, languages, sound
from ai_nitin.analysis import DOUBT
from backend_rakesh import accounts, market, samples, service, store

WAV = base64.b64encode(sound._wav(b"\0\0" * 400)).decode()


@pytest.fixture(autouse=True)
def fresh(tmp_path, monkeypatch):
    monkeypatch.setenv("BRIEFBOX_DB", str(tmp_path / "test.db"))
    monkeypatch.setattr(store, "_ready", False, raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    market._used.clear()


@pytest.fixture
def shop():
    client = accounts.from_token(samples.start({"role": "client"}))
    return client, next(p["id"] for p in market.home(client)["projects"] if "clothing" in p["title"])


def test_recording_becomes_words_and_gets_the_project_words(shop, monkeypatch):
    client, pid = shop
    seen = []
    monkeypatch.setattr(ai, "ask", lambda prompt, schema, made=None, fast=False: seen.append((prompt, made)) or '{"heard": " size-உம்  colour-உம் வேணும் "}')
    assert market.hear(client, {"sound": WAV, "language": "ta-IN", "key": pid})["text"] == "size-உம் colour-உம் வேணும்"
    assert "Size and colour" in seen[0][0] and "Tamil letters" in seen[0][0] and seen[0][1] == WAV


def test_recording_is_refused_without_account_or_when_it_is_not_sound(shop):
    client, pid = shop
    with pytest.raises(service.Problem) as nobody:
        market.hear(None, {"sound": WAV})
    assert nobody.value.code == 401
    for bad in ("", "aGVsbG8gd29ybGQgaGVsbG8=", None, 5):
        with pytest.raises(service.Problem):
            market.hear(client, {"sound": bad, "key": pid})


def test_busy_voice_service_is_reported_so_the_browser_can_take_over(shop):
    client, pid = shop
    with pytest.raises(service.Problem) as busy:
        market.hear(client, {"sound": WAV, "key": pid})
    assert busy.value.code == 503


def test_only_messages_from_the_chat_are_read_aloud(shop, monkeypatch):
    client, pid = shop
    said = []
    monkeypatch.setattr(sound, "speak", lambda text, language: said.append((text, language)) or b"RIFF")
    first = market.chat(pid, client)["messages"][0]
    assert market.voice(pid, client, first["seq"]) == b"RIFF" and said[0][0] == first["text"]
    with pytest.raises(service.Problem):
        market.voice(pid, client, 999)
    stranger = accounts.from_token(samples.start({"role": "client"}))
    with pytest.raises(service.Problem):
        market.voice(pid, stranger, first["seq"])


def test_tanglish_reply_is_shown_in_english_letters_and_read_in_tamil(shop, monkeypatch):
    client, pid = shop
    answer = '{"reply": "Sari, size-um colour-um rendume.", "speech": "சரி, size-உம் colour-உம் ரெண்டுமே.", "answers": [], "ask": "cart"}'
    monkeypatch.setattr(ai, "ask", lambda *a, **k: answer)
    got = market.say(pid, client, {"text": "rendume venum", "ai": True, "language": "ta-Latn"})["messages"][-1]
    assert got["text"].startswith("Sari") and got["speech"].startswith("சரி") and got["language"] == "ta-Latn"


def test_tamil_answer_is_matched_even_when_commas_differ(shop, monkeypatch):
    client, pid = shop
    d = next(d for d in service.read(pid, client)["decisions"] if d["id"] == "options")
    option = d["options"][0]["id"]
    monkeypatch.setattr(ai, "ask", lambda *a, **k: '{"reply": "சரி.", "speech": "", "ask": "", "answers": [{"decision": "options", "option": "%s", "quote": "size-உம் colour-உம் வேணும்"}]}' % option)
    got = market.say(pid, client, {"text": "ஆமா, size-உம், colour-உம் வேணும்.", "ai": True, "language": "ta-IN"})["messages"][-1]
    assert [s["option"] for s in got["suggestions"]] == [option]


@pytest.mark.parametrize("text", ["theriyala", "yosikkanum", "இன்னும் முடிவு பண்ணல", "எனக்கு தெரியல", "अभी पक्का नहीं है", "pata nahi", "sochna padega"])
def test_doubt_is_understood_in_tamil_and_hindi(text):
    assert DOUBT.search(text)


def test_question_left_for_later_is_not_asked_next(shop):
    client, pid = shop
    asked = market.chat(pid, client)["messages"][0]["ask"]
    service.act(pid, {"action": "answer", "decision": asked, "later": True}, client)
    got = market.say(pid, client, {"text": "I will decide this later", "ai": True})["messages"][-1]
    assert got["ask"] and got["ask"] != asked


def test_every_language_is_complete():
    for code, how in languages.LANGUAGES.items():
        assert languages.pick(code) == code and all(how[k] for k in ("name", "script", "style", "like", "voice"))
    assert languages.pick("xx") == "en-IN" and languages.pick(None) == "en-IN"


def test_sound_is_found_and_gets_a_wav_header(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    sent = []
    monkeypatch.setattr(ai, "_post", lambda path, body, timeout: sent.append(body) or {"steps": [{"type": "model_output", "content": [{"type": "audio", "data": base64.b64encode(b"\1\2" * 50).decode()}]}]})
    made = sound.speak("vanakkam", "ta-IN")
    assert made[:4] == b"RIFF" and len(made) == 144 and sent[0]["store"] is False


def test_a_slow_or_failing_model_does_not_hold_up_the_talk():
    import time
    began = time.monotonic()
    assert ai.first_answer([lambda: time.sleep(3) or "late", lambda: "quick"], 0.1, 5) == "quick"
    assert ai.first_answer([lambda: None, lambda: "second"], 3, 5) == "second"  # a failure starts the next one at once
    assert time.monotonic() - began < 1
    assert ai.first_answer([lambda: None, lambda: None], 0.1, 2) is None


@pytest.mark.parametrize("text, quote", [
    ("size-உம் colour-உம் customer choose பண்ணனும் ஆனா payment பத்தி எனக்கு இன்னும் தெரியல.", "size-உம் colour-உம்"),
    ("customer ko size aur colour dono choose karne ka option dena aur payment abhi pakka nahi hai", "dono choose karne ka option dena"),
    ("Size and colour both but payment maybe later", "Size and colour both")])
def test_doubt_about_one_thing_does_not_block_another(text, quote):
    assert not assistant._doubtful(text, quote)
    assert assistant._doubtful(text, "payment")


def test_a_reply_that_repeats_the_question_is_tried_again(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(ai, "_busy", {"until": 0.0})
    asked = []
    again, better = '{"ask": "cart", "answers": [{"decision": "cart"}]}', '{"ask": "pay", "answers": [{"decision": "cart"}]}'
    monkeypatch.setattr(ai, "_try", lambda model, parts, schema: asked.append(model) or (again if len(asked) == 1 else better))
    assert ai.ask("x", {}, good=assistant._goes_on) == better
    monkeypatch.setattr(ai, "_try", lambda *a: again)
    assert ai.ask("x", {}, good=assistant._goes_on) == again  # better than no answer
