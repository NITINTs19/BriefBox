"""Everything a user can do. Each action checks who is allowed to do it."""
import hashlib
import secrets
from datetime import datetime, timezone

from ai_nitin import ai, analysis, changes

from . import brief, rules, store
from .packs import PACK_IDS, fill, pack

MAX_REQUEST, MAX_LINE = 5000, 300
STATUSES = ("confirmed", "unclear", "excluded", "context")


class Problem(Exception):
    def __init__(self, message, code=400):
        super().__init__(message)
        self.message, self.code = message, code


def _text(value, limit=MAX_LINE, name="Text"):
    value = value.strip() if isinstance(value, str) else ""
    if not value:
        raise Problem(f"{name} is empty.")
    if len(value) > limit:
        raise Problem(f"{name} is too long. The limit is {limit} characters.")
    return value


def _money(value, name="Amount"):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 10_000_000:
        raise Problem(f"{name} must be a number from 0 to 1,00,00,000.")
    return int(value)


def _log(p, role, text):
    p["log"].append({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "by": role, "text": text})
    p["log"] = p["log"][-200:]


def build_project(body: dict, owner: str = "freelancer", use_ai: bool = True) -> dict:
    """Reads the message and makes a project. It is not saved yet."""
    text = _text(body.get("text"), MAX_REQUEST, "The request")
    if len(text) < 5:
        raise Problem("Please paste the full request.")
    result = analysis.analyse(text)
    suggestions = ai.suggest(text) if use_ai else None
    found = analysis.verified(text, suggestions or [])
    p = {"id": secrets.token_hex(8), "keys": {"freelancer": "f" + secrets.token_urlsafe(18), "client": "c" + secrets.token_urlsafe(18)},
         "owner": owner, "hired": False, "title": str(body.get("title") or "").strip()[:90],
         "text": text, "pack": result["pack"], "item": result["item"], "used_ai": suggestions is not None,
         "points": analysis.merge(result["points"], found), "answers": {}, "later": [], "edits": {}, "prices": {},
         "quote": 0, "minimum": 0, "ask": None, "approvals": {}, "versions": [], "changes": [], "log": []}
    p["answers"] = rules.clean(pack(p["pack"]), analysis.settled_decisions(text, pack(p["pack"])))
    _log(p, owner, "Request added")
    return p


def create(body: dict) -> dict:
    p = build_project(body)
    store.add(p)
    return {"key": p["keys"]["freelancer"], "client_key": p["keys"]["client"]}


def view(p: dict, role: str) -> dict:
    """What one person may see. The client never receives the minimum price or the freelancer link."""
    chosen, result = pack(p["pack"]), brief.build(p)
    answers = result["answers"]
    decisions = []
    for d in chosen["decisions"]:
        options = [{"id": o["id"], "label": fill(o["label"], p["item"]), "price": rules.option_price(d, o["id"], p["prices"]),
                    "show": o["show"], "words": o["words"]} for o in d["options"]]
        state = "skipped" if not rules.is_open(d, answers) else "waiting" if rules.is_blocked(d, answers) else "open"
        decisions.append({"id": d["id"], "short": d["short"], "screen": d["screen"], "question": fill(d["question"], p["item"]), "why": d["why"],
                          "options": options, "state": state, "skip_text": d.get("skip_text", ""), "answer": answers.get(d["id"]), "later": d["id"] in p["later"],
                          "waits_for": next((x["short"] for x in chosen["decisions"] if x["id"] in d.get("needs", {})), "")})
    out = {"role": role, "text": p["text"], "pack": p["pack"], "packs": [{"id": i, "name": pack(i)["name"]} for i in PACK_IDS], "item": p["item"],
           "used_ai": p["used_ai"], "points": p["points"], "decisions": decisions, "brief": result, "copy": brief.as_text(p, result),
           "screens": [{**s, "text": fill(s["text"], p["item"])} for s in chosen["screens"]],
           "quote": p["quote"], "ask": p["ask"], "base_price": p["prices"].get("base", chosen["base_price"]),
           "approved": {who: p["approvals"].get(who) == result["fingerprint"] for who in ("freelancer", "client")},
           "versions": p["versions"], "intact": seals_ok(p["versions"]), "changes": p["changes"], "log": p["log"][-30:], "saved": store.is_permanent()}
    out.update(id=p["id"], title=p.get("title") or chosen["name"], owner=p.get("owner", "freelancer"), hired=p.get("hired", False),
               can_label=role == "freelancer" or _alone(p))
    if role == "freelancer":
        out["minimum"] = p["minimum"]
        out["client_key"] = p["keys"]["client"]
    return out


def _alone(p: dict) -> bool:
    """A client who posted a project may correct the labels until a freelancer joins."""
    return p.get("owner") == "client" and not p.get("hired")


def _seal(previous: str, text: str) -> str:
    return hashlib.sha256((previous + text).encode()).hexdigest()


def seals_ok(versions: list) -> bool:
    """Recalculates every seal. If a saved version was edited by hand, its seal no longer matches."""
    previous = ""
    for v in versions:
        if v["seal"] != _seal(previous, v["text"]):
            return False
        previous = v["seal"]
    return True


def _save_version(p):
    result = brief.build(p)
    text = brief.as_text(p, result)
    previous = p["versions"][-1]["seal"] if p["versions"] else ""
    p["approvals"] = {"freelancer": result["fingerprint"], "client": result["fingerprint"]}
    if p["versions"] and p["versions"][-1]["text"] == text:
        return
    p["versions"].append({"number": len(p["versions"]) + 1, "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                          "text": text, "seal": _seal(previous, text)})
    _log(p, "system", f"Version {len(p['versions'])} saved with both approvals")


# ---- actions -------------------------------------------------------------------------------

def _answer(p, role, body):
    chosen = pack(p["pack"])
    d = next((d for d in chosen["decisions"] if d["id"] == body.get("decision")), None)
    if not d:
        raise Problem("This question does not exist.")
    if not rules.is_open(d, p["answers"]) or rules.is_blocked(d, p["answers"]):
        raise Problem("This question is not needed right now.")
    p["later"] = [x for x in p["later"] if x != d["id"]]
    p["edits"].pop("d_" + d["id"], None)
    if body.get("later"):
        p["answers"].pop(d["id"], None)
        p["later"].append(d["id"])
        _log(p, role, f"{d['short']}: answer later")
    elif body.get("clear"):
        p["answers"].pop(d["id"], None)
        _log(p, role, f"{d['short']}: answer removed")
    elif "own" in body:
        p["answers"][d["id"]] = {"own": _text(body["own"], name="Your answer")}
        _log(p, role, f"{d['short']}: answered in own words")
    else:
        option = next((o for o in d["options"] if o["id"] == body.get("option")), None)
        if not option:
            raise Problem("Please choose one of the options.")
        p["answers"][d["id"]] = {"option": option["id"]}
        _log(p, role, f"{d['short']}: {option['label']}")
    p["answers"] = rules.clean(chosen, p["answers"])
    if p["ask"] and p["ask"]["status"] == "too_low":
        p["ask"] = None  # the work has changed, so the old suggestions no longer fit


def _point(p, role, body):
    if body.get("add"):
        status = body.get("status", "confirmed")
        if status not in STATUSES:
            raise Problem("Unknown label.")
        label = _text(body["add"], name="The point")
        p["points"].append({"id": "own_" + secrets.token_hex(3), "label": label, "status": status, "kind": "feature", "quote": "",
                            "at": len(p["text"]), "question": f"Please explain: {label}" if status == "unclear" else "", "by": "person"})
        return _log(p, role, f"Point added: {label}")
    point = next((x for x in p["points"] if x["id"] == body.get("id")), None)
    if not point:
        raise Problem("This point does not exist.")
    if body.get("remove"):
        p["points"].remove(point)
        return _log(p, role, f"Point removed: {point['label']}")
    if "label" in body:
        point["label"] = _text(body["label"], name="The point")
    if "status" in body:
        if body["status"] not in STATUSES:
            raise Problem("Unknown label.")
        point["status"] = body["status"]
        point.pop("answer", None)
        if point["status"] == "unclear" and not point["question"]:
            point["question"] = f"Please explain: {point['label']}"
    point["by"] = "person"
    _log(p, role, f"{point['label']}: marked {point['status']}")


def _clarify(p, role, body):
    """Settles an unclear point. Features are answered with yes or no, everything else in the client's words."""
    if body.get("id") == "x_date":
        if any(x["kind"] == "deadline" for x in p["points"]):
            raise Problem("The deadline is already in the list.")
        p["points"].append({"id": "deadline", "label": "Deadline", "status": "confirmed", "kind": "deadline", "quote": "", "at": len(p["text"]),
                            "question": "", "by": "person", "answer": _text(body.get("text"), name="Your answer")})
        return _log(p, role, "Deadline explained")
    point = next((x for x in p["points"] if x["id"] == body.get("id") and x["status"] == "unclear"), None)
    if not point:
        raise Problem("This point is not unclear any more.")
    if point["kind"] in ("feature", "deliverable", "limit"):
        point["status"] = "confirmed" if body.get("yes") else "excluded"
    else:
        point.update(answer=_text(body.get("text"), name="Your answer"), status="confirmed")
    point["by"] = "person"
    _log(p, role, f"{point['label']}: explained")


def _edit(p, role, body):
    line = str(body.get("line", ""))[:80]
    known = [x["id"] for s in brief.build(p)["sections"] for x in s["lines"]]
    if line not in known:
        raise Problem("This line does not exist.")
    p["edits"][line] = _text(body.get("text"), name="The line")
    _log(p, role, "Brief line edited")


def _type(p, role, body):
    if body.get("pack") not in PACK_IDS:
        raise Problem("Unknown project type.")
    p.update(pack=body["pack"], later=[], ask=None, prices={})
    p["answers"] = rules.clean(pack(p["pack"]), analysis.settled_decisions(p["text"], pack(p["pack"])))
    _log(p, role, f"Project type: {pack(p['pack'])['name']}")


def _prices(p, role, body):
    chosen = pack(p["pack"])
    allowed = {"base"} | {f"{d['id']}.{o['id']}" for d in chosen["decisions"] for o in d["options"]}
    for name, value in (body.get("prices") or {}).items():
        if name not in allowed:
            raise Problem("Unknown price.")
        p["prices"][name] = _money(value)
    _log(p, role, "Prices updated")


def _quote(p, role, body):
    quote, minimum = _money(body.get("quote"), "Quotation"), _money(body.get("minimum"), "Minimum price")
    if not quote:
        raise Problem("The quotation must be more than 0.")
    if minimum > quote:
        raise Problem("The minimum price cannot be higher than the quotation.")
    p.update(quote=quote, minimum=minimum, ask=None)
    _log(p, role, f"Quotation: Rs {quote:,}")


def _ask(p, role, body):
    if not p["quote"]:
        raise Problem("The freelancer has not given a quotation yet.")
    less = _money(body.get("less"), "Reduction")
    if not 0 < less < p["quote"]:
        raise Problem("The reduction must be more than 0 and less than the quotation.")
    price = p["quote"] - less
    if price < p["minimum"]:
        ideas = rules.savings(pack(p["pack"]), rules.clean(pack(p["pack"]), p["answers"]), p["prices"])[:4]
        p["ask"] = {"less": less, "price": price, "status": "too_low", "ideas": ideas}
    else:
        p["ask"] = {"less": less, "price": price, "status": "waiting", "ideas": []}
    _log(p, role, f"Asked for Rs {less:,} less")


def _reply(p, role, body):
    if not p["ask"] or p["ask"]["status"] != "waiting":
        raise Problem("There is no request to answer.")
    if body.get("accept"):
        p["quote"] = p["ask"]["price"]
        p["ask"]["status"] = "accepted"
        _log(p, role, f"Accepted. New price: Rs {p['quote']:,}")
    else:
        p["ask"]["status"] = "declined"
        _log(p, role, "Reduction declined")


def _approve(p, role, body):
    result = brief.build(p)
    if not p["quote"]:
        raise Problem("A quotation is needed before approval.")
    if p["ask"] and p["ask"]["status"] == "waiting":
        raise Problem("Please settle the price request first.")
    if body.get("fingerprint") != result["fingerprint"]:
        raise Problem("The brief has changed. Please read it again before you approve.", 409)
    p["approvals"][role] = result["fingerprint"]
    _log(p, role, "Approved the brief and price")
    if p["approvals"].get("freelancer") == p["approvals"].get("client"):
        _save_version(p)


def _change(p, role, body):
    if not p["versions"]:
        raise Problem("Changes start after both sides approve the first version.")
    text = _text(body.get("text"), 500, "The change")
    p["changes"].append({"id": secrets.token_hex(3), "text": text, "status": "new", "price": 0, "days": 0, **changes.check(p, text)})
    _log(p, role, f"Change requested: {text[:80]}")


def _find_change(p, body, status):
    change = next((c for c in p["changes"] if c["id"] == body.get("id")), None)
    if not change or change["status"] != status:
        raise Problem("This change cannot be updated now.")
    return change


def _offer(p, role, body):
    change = _find_change(p, body, "new")
    if body.get("decline"):
        change["status"] = "declined"
        return _log(p, role, "Change declined")
    if body.get("type") not in ("minor", "major"):
        raise Problem("Please mark the change as minor or major.")
    change.update(type=body["type"], price=_money(body.get("price", 0), "Price"), days=min(_money(body.get("days", 0), "Days"), 365), status="offered")
    _log(p, role, f"Change offer: {change['type']}, Rs {change['price']:,}, {change['days']} days")


def _agree(p, role, body):
    change = _find_change(p, body, "offered")
    if body.get("decline"):
        change["status"] = "declined"
        return _log(p, role, "Change offer declined")
    change["status"] = "agreed"
    if change.get("decision"):
        p["answers"][change["decision"]] = {"option": change["option"]}
        p["edits"].pop("d_" + change["decision"], None)
        p["answers"] = rules.clean(pack(p["pack"]), p["answers"])
    _log(p, role, "Change agreed")
    _save_version(p)


def _new_link(p, role, body):
    p["keys"]["client"] = "c" + secrets.token_urlsafe(18)
    _log(p, role, "New client link made. The old link has stopped working")


BOTH, FREELANCER, CLIENT = ("freelancer", "client"), ("freelancer",), ("client",)
ACTIONS = {"answer": (_answer, BOTH), "clarify": (_clarify, BOTH), "edit": (_edit, BOTH), "approve": (_approve, BOTH), "point": (_point, FREELANCER), "type": (_type, FREELANCER),
           "prices": (_prices, FREELANCER), "quote": (_quote, FREELANCER), "reply": (_reply, FREELANCER), "offer": (_offer, FREELANCER),
           "new_link": (_new_link, FREELANCER), "ask": (_ask, CLIENT), "change": (_change, CLIENT), "agree": (_agree, CLIENT)}


def _load(key, user=None):
    """key is a private link, or a project id when the person is signed in and belongs to the project."""
    found = None
    if isinstance(key, str) and len(key) == 16:
        found = store.find_for_user(key, user["id"]) if user else None
    elif isinstance(key, str) and 16 < len(key) < 64:
        found = store.find(key)
    if not found:
        raise Problem("This project was not found. The link may have been replaced or deleted.", 404)
    return found


def read(key: str, user: dict = None) -> dict:
    p, role, _ = _load(key, user)
    return view(p, role)


def act(key: str, body: dict, user: dict = None) -> dict:
    for _ in range(3):  # if the other person saved first, read again and retry
        p, role, revision = _load(key, user)
        if body.get("action") == "delete":
            if role != p.get("owner", "freelancer"):
                raise Problem("Only the person who started the project can delete it.", 403)
            store.remove(p["id"])
            return {"deleted": True}
        handler, allowed = ACTIONS.get(body.get("action"), (None, ()))
        if not handler:
            raise Problem("Unknown action.")
        if role not in allowed and not (role == "client" and body["action"] in ("point", "type") and _alone(p)):
            raise Problem("You cannot do this with your link.", 403)
        handler(p, role, body)
        if store.save(p, revision):
            return view(p, role)
    raise Problem("Someone else is editing. Please try again.", 409)
