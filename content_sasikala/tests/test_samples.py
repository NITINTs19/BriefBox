"""Reads every message in sample_requests.json and checks the project type and labels."""
import json
from pathlib import Path

import pytest

from ai_nitin import analysis
from backend_rakesh import rules
from backend_rakesh.packs import pack

SAMPLES = json.loads((Path(__file__).parent.parent / "sample_requests.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("sample", SAMPLES, ids=lambda s: s["text"][:40])
def test_sample(sample):
    result = analysis.analyse(sample["text"])
    found = {p["id"]: p["status"] for p in result["points"]}
    assert result["pack"] == sample["type"]
    for name, status in sample["labels"].items():
        assert found.get(name) == status, name


def test_clothing_store_asks_about_delivery_charge_only_when_it_delivers():
    store = pack("online_store")
    charge = next(d for d in store["decisions"] if d["id"] == "charge")
    assert not rules.is_open(charge, {"receive": {"option": "pickup"}})
    assert rules.is_open(charge, {"receive": {"option": "delivery"}})


def test_message_answers_are_not_asked_again():
    found = analysis.settled_decisions("Clothing store with guest checkout and store pickup only", pack("online_store"))
    assert found["account"]["option"] == "guest" and found["receive"]["option"] == "pickup"
