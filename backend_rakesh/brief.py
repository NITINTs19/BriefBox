"""Builds everything the user sees from the saved points and answers. Nothing here is stored."""
import hashlib
import json

from . import rules
from .packs import fill, pack


def _line(lid, text, source, edits):
    edited = edits.get(lid)
    return {"id": lid, "text": edited or text, "source": source, "edited": bool(edited and edited != text)}


def answer_text(decision, answer, item):
    if "own" in answer:
        return f"{decision['short']}: {answer['own']}"
    option = next(o for o in decision["options"] if o["id"] == answer["option"])
    return fill(option["brief"], item)


def build(p: dict) -> dict:
    """p is a saved project. Returns the brief, checklist, questions and numbers."""
    chosen, item, edits = pack(p["pack"]), p["item"], p["edits"]
    answers = rules.clean(chosen, p["answers"])
    points = p["points"]
    quote = lambda x: f"“{x['quote']}”" if x.get("quote") else "added by a person"

    sections = {name: [] for name in ("Project", "Features", "Decisions", "Details", "Responsibilities", "Limits", "Not included")}
    checklist, open_items, questions = [], [], []
    place = {"deliverable": "Project", "feature": "Features", "responsibility": "Responsibilities", "limit": "Limits", "deadline": "Limits", "budget": "Limits",
             "style": "Details", "ease": "Details", "amount": "Details", "scope": "Details"}

    for x in points:
        if x["status"] == "confirmed":
            text = x["label"]
            if x.get("answer"):
                text = f"{x['label']}: {x['answer']}"
            elif x["kind"] in ("deadline", "budget", "responsibility") and x["quote"]:
                text = f"{x['label']}: {x['quote']}"
            sections[place.get(x["kind"], "Features")].append(_line("p_" + x["id"], text, "explained by client" if x.get("answer") else quote(x), edits))
            if x["kind"] in ("deliverable", "feature", "limit"):
                checklist.append({"id": "p_" + x["id"], "text": edits.get("p_" + x["id"]) or x["label"]})
        elif x["status"] == "context":
            sections["Limits"].append(_line("p_" + x["id"], f"Already in place: {x['label'].lower()}", quote(x), edits))
        elif x["status"] == "excluded":
            sections["Not included"].append(_line("p_" + x["id"], x["label"], quote(x), edits))
        elif x["status"] == "unclear":
            open_items.append({"id": "p_" + x["id"], "text": x["label"], "why": f"{quote(x)} can mean different things"})

    missing = []
    for d in chosen["decisions"]:
        if not rules.is_open(d, answers):
            continue
        answer = answers.get(d["id"])
        if answer:
            source = f"“{answer['quote']}”" if answer.get("quote") else ("client's own words" if "own" in answer else "chosen by client")
            sections["Decisions"].append(_line("d_" + d["id"], answer_text(d, answer, item), source, edits))
            if "option" in answer:
                task = next(o for o in d["options"] if o["id"] == answer["option"])["task"]
                if task:
                    checklist.append({"id": "d_" + d["id"], "text": fill(task, item)})
        else:
            swing = max(o["price"] for o in d["options"]) - min(o["price"] for o in d["options"])
            missing.append((swing, d))
            open_items.append({"id": "d_" + d["id"], "text": d["short"], "why": "pending, the client will answer later" if d["id"] in p["later"] else "missing from the message"})

    waiting = [d for _, d in missing if d["id"] in p["later"]]  # the client chose "Answer later"
    has_date = any(x["kind"] == "deadline" for x in points)
    if not has_date:
        open_items.append({"id": "x_date", "text": "Deadline", "why": "missing from the message"})
        questions.append("On which date do you need it?")
    unclear = [x for x in points if x["status"] == "unclear"]
    unclear.sort(key=lambda x: x["kind"] != "deadline")
    questions += [x["question"] for x in unclear if x["question"] and x["kind"] == "deadline"]
    for _, d in sorted(missing, key=lambda m: -m[0]):
        if not rules.is_blocked(d, answers):
            questions.append(f"{fill(d['question'], item)} ({' / '.join(o['label'] for o in d['options'])})")
    questions += [x["question"] for x in unclear if x["question"] and x["kind"] != "deadline"]
    questions = list(dict.fromkeys(questions))

    for change in p["changes"]:
        if change["status"] == "agreed" and not change.get("decision"):
            sections["Features" if change["type"] == "major" else "Limits"].append(
                _line("c_" + change["id"], f"Added later: {change['text']}", "agreed change", edits))
            checklist.append({"id": "c_" + change["id"], "text": change["text"]})

    low, high = rules.price_range(chosen, answers, p["prices"])
    extra = sum(c.get("price", 0) for c in p["changes"] if c["status"] == "agreed")
    result = {
        "title": chosen["name"], "answers": answers,
        "sections": [{"name": n, "lines": lines} for n, lines in sections.items() if lines],
        "open": open_items, "checklist": checklist, "questions": questions[:7], "more_questions": max(0, len(questions) - 7),
        "counts": {"confirmed": sum(len(s) for n, s in sections.items() if n != "Not included"),
                   "unclear": len(unclear), "pending": len(waiting),
                   "missing": len(missing) - len(waiting) + (not has_date)},
        "guess": rules.guess_count(chosen, answers), "guess_start": rules.guess_count(chosen, {}),
        "low": low, "high": high, "extra": extra,
    }
    result["fingerprint"] = fingerprint(result, p)
    return result


def fingerprint(result: dict, p: dict) -> str:
    """A short code for this exact brief and price. Any change gives a different code."""
    content = {"sections": [[s["name"], [line["text"] for line in s["lines"]]] for s in result["sections"]],
               "open": [o["text"] for o in result["open"]], "quote": p["quote"], "extra": result["extra"]}
    return hashlib.sha256(json.dumps(content, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def as_text(p: dict, result: dict) -> str:
    """Plain text version for copying."""
    out = [f"PROJECT BRIEF: {result['title']}", ""]
    for section in result["sections"]:
        out += [section["name"].upper()] + [f"- {line['text']}" for line in section["lines"]] + [""]
    if result["open"]:
        out += ["TO BE CONFIRMED"] + [f"- {o['text']}: to be confirmed" for o in result["open"]] + [""]
    out += ["PRICE", f"- {'Rs ' + format(p['quote'] + result['extra'], ',') if p['quote'] else 'To be confirmed'}", "", "CHECKLIST"]
    out += [f"[ ] {c['text']}" for c in result["checklist"]]
    return "\n".join(out)
