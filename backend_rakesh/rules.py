"""Decisions, guess count and price range. Ordinary code, no AI.

`answers` maps a decision id to {"option": id} or {"own": "client's own words"}.
"""
from itertools import product


def is_open(decision: dict, answers: dict) -> bool:
    """A decision is asked only if the answers it depends on allow it.

    If the answer it depends on is not known yet, it may still be needed.
    """
    for parent, allowed in decision.get("needs", {}).items():
        answer = answers.get(parent)
        if answer and answer.get("option") not in allowed and "own" not in answer:
            return False
    return True


def is_blocked(decision: dict, answers: dict) -> bool:
    """True while the decision waits for another answer to come first."""
    return any(parent not in answers for parent in decision.get("needs", {}))


def clean(pack: dict, answers: dict) -> dict:
    """Drops answers that no longer apply, so an old fact never stays behind."""
    kept = dict(answers)
    for decision in pack["decisions"]:
        if decision["id"] in kept and not (is_open(decision, kept) and not is_blocked(decision, kept)):
            del kept[decision["id"]]
    return kept


def _choices(decision: dict, answers: dict) -> list:
    answer = answers.get(decision["id"])
    if answer is None:
        return [option["id"] for option in decision["options"]]
    return [answer["option"]] if "option" in answer else ["own"]


def _parents(pack: dict) -> list:
    names = {p for d in pack["decisions"] for p in d.get("needs", {})}
    return [d for d in pack["decisions"] if d["id"] in names]


def _applies(decision: dict, picked: dict) -> bool:
    return all(picked[p] in allowed or picked[p] == "own" for p, allowed in decision.get("needs", {}).items())


def guess_count(pack: dict, answers: dict) -> int:
    """How many different projects the request can still mean."""
    parents = _parents(pack)
    others = [d for d in pack["decisions"] if d not in parents]
    total = 0
    for combo in product(*[_choices(d, answers) for d in parents]):
        picked = dict(zip([d["id"] for d in parents], combo))
        ways = 1
        for decision in others:
            if _applies(decision, picked):
                ways *= len(_choices(decision, answers))
        total += ways
    return total


def option_price(decision: dict, option_id: str, prices: dict) -> int:
    option = next(o for o in decision["options"] if o["id"] == option_id)
    return prices.get(f"{decision['id']}.{option_id}", option["price"])


def _span(decision: dict, choices: list, prices: dict) -> tuple:
    if choices == ["own"]:  # own words: the freelancer has not priced it, so the full span stays
        choices = [o["id"] for o in decision["options"]]
    values = [option_price(decision, c, prices) for c in choices]
    return min(values), max(values)


def price_range(pack: dict, answers: dict, prices: dict) -> tuple:
    """Lowest and highest price that is still possible."""
    base = prices.get("base", pack["base_price"])
    parents = _parents(pack)
    others = [d for d in pack["decisions"] if d not in parents]
    lows, highs = [], []
    for combo in product(*[_choices(d, answers) for d in parents]):
        picked = dict(zip([d["id"] for d in parents], combo))
        spans = [_span(d, [picked[d["id"]]], prices) for d in parents]
        spans += [_span(d, _choices(d, answers), prices) for d in others if _applies(d, picked)]
        lows.append(base + sum(s[0] for s in spans))
        highs.append(base + sum(s[1] for s in spans))
    return min(lows), max(highs)


def savings(pack: dict, answers: dict, prices: dict) -> list:
    """Cheaper choices the client could accept to reduce the price, biggest first."""
    now = price_range(pack, answers, prices)[1]
    found = []
    for decision in pack["decisions"]:
        current = answers.get(decision["id"], {}).get("option")
        if not current:
            continue
        for option in decision["options"]:
            trial = clean(pack, {**answers, decision["id"]: {"option": option["id"]}})
            saved = now - price_range(pack, trial, prices)[1]
            if option["id"] != current and saved > 0:
                found.append({"decision": decision["id"], "option": option["id"], "short": decision["short"],
                              "label": option["label"], "saves": saved})
    best = {}
    for item in sorted(found, key=lambda f: -f["saves"]):
        best.setdefault(item["decision"], item)
    return list(best.values())
