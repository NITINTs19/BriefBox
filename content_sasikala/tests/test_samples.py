"""Reads every message in sample_requests.json and checks the project type and labels."""
import json
from pathlib import Path

import pytest

from ai_nitin import analysis
from backend_rakesh import rules
from backend_rakesh.packs import pack

SAMPLES = json.loads((Path(__file__).parent.parent / "sample_requests.json").read_text(encoding="utf-8"))


FOUND = [(s, analysis.analyse(s["text"])) for s in SAMPLES]
LABELS = [(s["text"], name, status, {p["id"]: p["status"] for p in r["points"]}.get(name)) for s, r in FOUND for name, status in s["labels"].items()]


def test_there_are_thirty_samples():
    assert len(SAMPLES) == 30


@pytest.mark.parametrize("sample, result", FOUND, ids=lambda x: x.get("text", "")[:40])
def test_project_type(sample, result):
    assert result["pack"] == sample["type"]


def test_at_least_85_percent_of_labels_are_right():
    """The target in our proposal. This is for the rules alone, without AI."""
    wrong = [row for row in LABELS if row[2] != row[3]]
    share = 100 * (1 - len(wrong) / len(LABELS))
    print(f"{share:.0f}% of {len(LABELS)} labels are right. Wrong: {wrong}")
    assert share >= 85, wrong


@pytest.mark.parametrize("text, name, status, found", [r for r in LABELS if r[2] != "confirmed"], ids=lambda x: str(x)[:30])
def test_doubt_and_no_are_never_confirmed(text, name, status, found):
    assert found != "confirmed"


def test_clothing_store_asks_about_delivery_charge_only_when_it_delivers():
    store = pack("online_store")
    charge = next(d for d in store["decisions"] if d["id"] == "charge")
    assert not rules.is_open(charge, {"receive": {"option": "pickup"}})
    assert rules.is_open(charge, {"receive": {"option": "delivery"}})


def test_message_answers_are_not_asked_again():
    found = analysis.settled_decisions("Clothing store with guest checkout and store pickup only", pack("online_store"))
    assert found["account"]["option"] == "guest" and found["receive"]["option"] == "pickup"
