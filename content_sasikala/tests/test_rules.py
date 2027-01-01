"""Guess count and price range, checked against a slow but simple method that lists every project."""
from itertools import product

import pytest

from backend_rakesh import rules
from backend_rakesh.packs import PACK_IDS, pack


def every_project(chosen):
    names = [d["id"] for d in chosen["decisions"]]
    seen = set()
    for combo in product(*[[o["id"] for o in d["options"]] for d in chosen["decisions"]]):
        answers = rules.clean(chosen, {n: {"option": o} for n, o in zip(names, combo)})
        seen.add(tuple(sorted((k, v["option"]) for k, v in answers.items())))
    return seen


def cost(chosen, project):
    return chosen["base_price"] + sum(rules.option_price(next(d for d in chosen["decisions"] if d["id"] == k), o, {}) for k, o in project)


@pytest.mark.parametrize("pack_id", PACK_IDS)
def test_count_and_price_match_every_project(pack_id):
    chosen = pack(pack_id)
    projects = every_project(chosen)
    assert rules.guess_count(chosen, {}) == len(projects)
    costs = [cost(chosen, p) for p in projects]
    assert rules.price_range(chosen, {}, {}) == (min(costs), max(costs))
    for project in projects:  # every single combination ends at exactly 1 project and 1 price
        answers = {k: {"option": o} for k, o in project}
        assert rules.guess_count(chosen, answers) == 1
        assert rules.price_range(chosen, answers, {}) == (cost(chosen, project),) * 2


def test_example_from_the_proposal():
    assert rules.guess_count(pack("online_ordering"), {}) == 5103


@pytest.mark.parametrize("pack_id", PACK_IDS)
def test_numbers_never_grow_as_answers_come_in(pack_id):
    chosen = pack(pack_id)
    for pick in range(3):
        answers, count, width = {}, rules.guess_count(chosen, {}), None
        for d in chosen["decisions"]:
            if not rules.is_open(d, answers) or rules.is_blocked(d, answers):
                continue
            answers[d["id"]] = {"option": d["options"][pick % len(d["options"])]["id"]}
            new = rules.guess_count(chosen, answers)
            low, high = rules.price_range(chosen, answers, {})
            assert new <= count and (width is None or high - low <= width)
            count, width = new, high - low
        assert count == 1


def test_changing_payment_removes_the_refund_rule():
    chosen = pack("online_ordering")
    answers = {"pay": {"option": "delivery"}, "cancel": {"option": "owner"}}
    assert "cancel" not in rules.clean(chosen, answers)


def test_own_words_count_as_decided_but_keep_the_price_open():
    chosen = pack("online_ordering")
    answers = {"content": {"own": "My sister will take the photos"}}
    assert rules.guess_count(chosen, answers) == 5103 // 3
    assert rules.price_range(chosen, answers, {}) == rules.price_range(chosen, {}, {})
