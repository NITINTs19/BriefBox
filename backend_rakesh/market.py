"""The freelancing side: posting a project, finding work, proposals, hiring, chat and the demo accounts."""
import json
import secrets
import time

from ai_nitin import assistant, languages, sound

from . import accounts, brief, service, store
from .accounts import need
from .service import Problem, _log, _money, _text


def _now() -> int:
    return int(time.time() * 1_000_000)


def _add_project(p: dict, user: dict):
    store.add(p)
    store.run(("INSERT INTO members (project_id, role, user_id) VALUES (?, ?, ?)", (p["id"], user["role"], user["id"])))


def post(user: dict, body: dict) -> dict:
    """Only a client can post a project."""
    need(user, "client")
    p = service.build_project(body, "client")
    _add_project(p, user)
    return {"id": p["id"]}


def _update(project_id: str, change):
    for _ in range(3):
        found = store.get(project_id)
        if not found:
            raise Problem("This project was not found.", 404)
        p, revision = found
        change(p)
        if store.save(p, revision):
            return p
    raise Problem("Someone else is editing. Please try again.", 409)


def _own(user: dict, project_id: str) -> dict:
    found = store.find_for_user(project_id, user["id"])
    if not found or found[1] != "client":
        raise Problem("This project was not found.", 404)
    return found[0]


def set_listing(user: dict, project_id: str, body: dict) -> dict:
    """The client opens or closes the project for proposals."""
    need(user, "client")
    p = _own(user, project_id)
    if p.get("hired"):
        raise Problem("A freelancer has already joined this project.")
    if body.get("open"):
        title = _text(body.get("title"), 90, "The title")
        _update(project_id, lambda x: (x.update(title=title), _log(x, "client", "Opened for proposals")))
    store.run(("INSERT INTO listings (project_id, space, is_open, listed_at) VALUES (?, ?, ?, ?) ON CONFLICT (project_id) DO UPDATE SET is_open = excluded.is_open",
               (project_id, user["space"], 1 if body.get("open") else 0, _now())))
    return {"open": bool(body.get("open"))}


def _summary(p: dict) -> dict:
    """What a freelancer may see before being hired."""
    r = brief.build(p)
    return {"id": p["id"], "title": p.get("title") or r["title"], "type": r["title"], "text": p["text"], "low": r["low"], "high": r["high"], "guess": r["guess"],
            "counts": r["counts"], "sections": [{"name": s["name"], "lines": [x["text"] for x in s["lines"]]} for s in r["sections"]], "open": [o["text"] for o in r["open"]]}


def jobs(user: dict) -> list:
    need(user, "freelancer")
    found = store.rows("""SELECT p.data, l.listed_at, u.data, (SELECT COUNT(*) FROM proposals x WHERE x.project_id = p.id), (SELECT x.status FROM proposals x WHERE x.project_id = p.id AND x.user_id = ?)
        FROM listings l JOIN projects p ON p.id = l.project_id JOIN members m ON m.project_id = p.id AND m.role = 'client' JOIN users u ON u.id = m.user_id
        WHERE l.is_open = 1 AND l.space = ? ORDER BY l.listed_at DESC LIMIT 60""", user["id"], user["space"])
    return [{**_summary(json.loads(data)), "at": at // 1000, "client": json.loads(who)["name"], "proposals": count, "mine": mine} for data, at, who, count, mine in found]


def job(user: dict, project_id: str) -> dict:
    found = next((j for j in jobs(user) if j["id"] == project_id), None)
    if not found:
        raise Problem("This project is no longer open.", 404)
    mine = store.rows("SELECT data, status FROM proposals WHERE project_id = ? AND user_id = ?", project_id, user["id"])
    return {**found, "proposal": {**json.loads(mine[0][0]), "status": mine[0][1]} if mine else None}


def propose(user: dict, project_id: str, body: dict) -> dict:
    job(user, project_id)
    price, minimum = _money(body.get("price"), "Price"), _money(body.get("minimum") or 0, "Lowest price")
    days = _money(body.get("days"), "Days")
    if not price or not 1 <= days <= 365:
        raise Problem("Add a price, and a number of days from 1 to 365.")
    if minimum > price:
        raise Problem("The lowest price cannot be higher than your price.")
    data = json.dumps({"price": price, "minimum": minimum, "days": days, "note": _text(body.get("note"), 1000, "Your message")})
    store.run(("INSERT INTO proposals (id, project_id, user_id, status, data) VALUES (?, ?, ?, 'sent', ?) ON CONFLICT (project_id, user_id) DO UPDATE SET data = excluded.data, status = 'sent'",
               (secrets.token_hex(8), project_id, user["id"], data)))
    return job(user, project_id)


def proposals(user: dict, project_id: str) -> dict:
    need(user, "client")
    _own(user, project_id)
    found = store.rows("SELECT x.id, x.status, x.data, u.id, u.email, u.role, u.space, u.data FROM proposals x JOIN users u ON u.id = x.user_id WHERE x.project_id = ?", project_id)
    out = []
    for pid, status, data, *who in found:
        offer = json.loads(data)
        offer.pop("minimum")  # the lowest price is private
        out.append({"id": pid, "status": status, **offer, "by": accounts.public(accounts._user(who))})
    listed = store.rows("SELECT is_open FROM listings WHERE project_id = ?", project_id)
    return {"open": bool(listed and listed[0][0]), "proposals": sorted(out, key=lambda x: x["price"])}


def hire(user: dict, project_id: str, body: dict) -> dict:
    need(user, "client")
    _own(user, project_id)
    found = store.rows("SELECT user_id, data FROM proposals WHERE id = ? AND project_id = ?", str(body.get("proposal")), project_id)
    if not found:
        raise Problem("This proposal was not found.", 404)
    freelancer, offer = found[0][0], json.loads(found[0][1])
    done = store.run(("UPDATE listings SET is_open = 0 WHERE project_id = ? AND is_open = 1", (project_id,)),
                     ("INSERT INTO members (project_id, role, user_id) VALUES (?, 'freelancer', ?)", (project_id, freelancer)),
                     ("UPDATE proposals SET status = 'closed' WHERE project_id = ?", (project_id,)),
                     ("UPDATE proposals SET status = 'hired' WHERE id = ?", (str(body.get("proposal")),)))
    if not done:
        raise Problem("This project is not open for proposals.", 409)
    name = accounts.by_id(freelancer)["name"]
    _update(project_id, lambda p: (p.update(hired=True, quote=offer["price"], minimum=offer["minimum"], ask=None), _log(p, "client", f"{name} joined. Quotation: Rs {offer['price']:,}")))
    return {"id": project_id}


def join(user: dict, body: dict) -> dict:
    """Adds a project to an account from its private link. The link decides the role."""
    need(user)
    p, role, _ = service._load(body.get("key"))
    if role != user["role"]:
        raise Problem(f"This is a {role} link, and you have a {user['role']} account.", 403)
    joined = store.run(("INSERT INTO members (project_id, role, user_id) VALUES (?, ?, ?) ON CONFLICT (project_id, role) DO NOTHING", (p["id"], role, user["id"])))
    if not joined and not store.find_for_user(p["id"], user["id"]):
        raise Problem("Another account already has this project.", 409)
    return {"id": p["id"]}


def _next_step(p: dict, role: str, r: dict, waiting: int, is_open: bool) -> str:
    """One short line that tells the person what to do next."""
    ask, approved = p["ask"] or {}, p["approvals"].get(role) == r["fingerprint"]
    states = [c["status"] for c in p["changes"]]
    if role == "client":
        if p.get("owner") == "client" and not p.get("hired"):
            if waiting:
                return f"Read {waiting} proposal{'s' if waiting > 1 else ''}"
            left = len(r["open"])
            return "Waiting for proposals" if is_open else f"Decide {left} open points" if left else "Open it for proposals"
        if "offered" in states:
            return "Answer a change offer"
        if r["counts"]["missing"] + r["counts"]["unclear"]:
            return f"Decide {r['counts']['missing'] + r['counts']['unclear']} open points"
        return "Waiting for a quotation" if not p["quote"] else "Approve the brief" if not approved else "Approved by you"
    if ask.get("status") == "waiting":
        return "Answer a price request"
    if "new" in states:
        return "Check a change request"
    if not p["quote"]:
        return "Send a quotation"
    left = r["counts"]["missing"] + r["counts"]["unclear"]
    return "Approved by you" if approved else f"Client has {left} points to decide" if left else "Approve the brief"


def home(user: dict) -> dict:
    need(user)
    found = store.rows("""SELECT p.data, m.role, (SELECT COUNT(*) FROM proposals x WHERE x.project_id = p.id AND x.status = 'sent'), (SELECT l.is_open FROM listings l WHERE l.project_id = p.id),
        (SELECT u.data FROM members o JOIN users u ON u.id = o.user_id WHERE o.project_id = p.id AND o.role <> m.role), (SELECT MAX(g.seq) FROM messages g WHERE g.project_id = p.id)
        FROM members m JOIN projects p ON p.id = m.project_id WHERE m.user_id = ? ORDER BY p.created_at DESC LIMIT 100""", user["id"])
    out = []
    for raw, role, waiting, is_open, other, last in found:
        p = json.loads(raw)
        r = brief.build(p)
        both = p["versions"] and all(p["approvals"].get(x) == r["fingerprint"] for x in accounts.ROLES)
        out.append({"id": p["id"], "title": p.get("title") or r["title"], "type": r["title"], "text": p["text"][:160], "guess": r["guess"], "low": r["low"], "high": r["high"],
                    "quote": p["quote"] + r["extra"] if p["quote"] else 0, "counts": r["counts"], "proposals": waiting, "other": json.loads(other)["name"] if other else "",
                    "stage": "approved" if both else "agree" if p.get("hired") or p["quote"] else "open" if is_open else "draft", "next": _next_step(p, role, r, waiting, bool(is_open)), "last": last or 0})
    return {"projects": out}


def people(user: dict) -> list:
    need(user, "client")
    found = store.rows("SELECT id, email, role, space, data FROM users WHERE role = 'freelancer' AND space = ? LIMIT 200", user["space"])
    return [accounts.public(u) for u in map(accounts._user, found) if u["headline"] or u["skills"]]


# ---- chat --------------------------------------------------------------------------------------

def _say(project_id: str, message: dict) -> dict:
    seq = _now()
    store.run(("INSERT INTO messages (project_id, seq, data) VALUES (?, ?, ?)", (project_id, seq, json.dumps(message))))
    return {"seq": seq, **message}


def chat(key: str, user, after: int = 0) -> dict:
    p, role, _ = service._load(key, user)
    read = lambda: store.rows("SELECT seq, data FROM messages WHERE project_id = ? AND seq > ? ORDER BY seq DESC LIMIT 200", p["id"], after)
    found = read()
    if role == "client" and not after and not any(json.loads(data)["by"] == "ai" for _, data in found):
        # The assistant speaks first. Its message always has number 1, so two open pages cannot add it twice.
        first = {"by": "ai", "name": "BriefBox AI", "via": "text", "to": role, **assistant.opening(service.view(p, role))}
        store.run(("INSERT INTO messages (project_id, seq, data) VALUES (?, 1, ?) ON CONFLICT (project_id, seq) DO NOTHING", (p["id"], json.dumps(first))))
        found = read()
    return {"messages": [{"seq": seq, **json.loads(data)} for seq, data in reversed(found)], "ai": assistant.available()}


def say(key: str, user, body: dict) -> dict:
    """Sends a message to the other person, and to the assistant when `ai` is true.
    With `ask`, nothing is sent: the assistant only asks the next question in the chosen language."""
    p, role, _ = service._load(key, user)
    language = languages.pick(body.get("language"))
    text = "" if body.get("ask") else _text(body.get("text"), 4000, "The message")
    before = chat(key, user)["messages"]
    if sum(m["seq"] > _now() - 3_600_000_000 for m in before) >= 150:
        raise Problem("This chat is very busy. Please wait a little.", 429)
    sent = [] if body.get("ask") else [_say(p["id"], {"by": role, "name": user["name"] if user else "", "text": text, "via": "voice" if body.get("via") == "voice" else "text", "to": "ai" if body.get("ai") else ""})]
    if body.get("ai") or body.get("ask"):
        answer = assistant.reply(service.view(p, "client"), role, text, before, language)  # the client's view has no private price
        sent.append(_say(p["id"], {"by": "ai", "name": "BriefBox AI", "via": "text", "to": role, **answer}))
    return {"messages": sent}


# ---- voice -------------------------------------------------------------------------------------

_used: dict = {}


def _limit(who: str, most: int):
    """A simple limit for each hour, so that nobody can use up the voice service. It is kept in memory."""
    recent = [t for t in _used.get(who, []) if t > _now() - 3_600_000_000]
    if len(recent) >= most:
        raise Problem("Voice has been used a lot in the last hour. Please type for now.", 429)
    if len(_used) > 5000:
        _used.clear()
    _used[who] = recent + [_now()]


def hear(user, body: dict) -> dict:
    """Changes a recording into words. Needs an account or a project link. The recording is not saved."""
    words, owner = [], f"user {user['id']}" if user else ""
    if body.get("key"):
        p, role, _ = service._load(str(body["key"]), user)
        owner = owner or p["id"]
        words = [x for d in service.view(p, "client")["decisions"] for x in (d["short"], *[o["label"] for o in d["options"]])]
    elif not user:
        raise Problem("Please sign in first.", 401)
    if not sound.is_wav(body.get("sound")):
        raise Problem("The recording could not be read. Please try again.")
    _limit("hear " + owner, 240)
    heard = sound.hear(body["sound"], languages.pick(body.get("language")), words)
    if heard is None:
        raise Problem("The AI voice service is busy.", 503)
    return {"text": heard}


def voice(key: str, user, seq: int) -> bytes:
    """Reads one chat message aloud. Only messages that are in the chat can be read, never any other text."""
    p, _, _ = service._load(key, user)
    found = store.rows("SELECT data FROM messages WHERE project_id = ? AND seq = ?", p["id"], seq)
    if not found:
        raise Problem("This message was not found.", 404)
    _limit("voice " + p["id"], 150)
    message = json.loads(found[0][0])
    made = sound.speak(message.get("speech") or message["text"], message.get("language", ""))
    if not made:
        raise Problem("The AI voice service is busy.", 503)
    return made


# ---- demo --------------------------------------------------------------------------------------

DEMO_WORK = [{"title": "Order page for a sweet shop", "did": "Sample entry. Designed and built the order form and the owner page.", "link": ""}]


def demo(body: dict) -> str:
    """Two linked sample accounts in their own space, so a visitor can try both sides without signing up."""
    role = body.get("role") if body.get("role") in accounts.ROLES else "client"
    space = secrets.token_hex(8)
    locked = "00$no password"  # nobody can sign in to a demo account with a password
    client = accounts.by_id(accounts.add_user(f"client-{space}@demo.invalid", "client", locked, "Priya (sample)", space))
    freelancer = accounts.by_id(accounts.add_user(f"freelancer-{space}@demo.invalid", "freelancer", locked, "Arun (sample)", space, headline="Websites for small shops", skills=["React", "Python", "Payments"],
                                                  rate=5000, about="Sample profile, so that you can try the platform.", works=DEMO_WORK))
    cakes = service.build_project({"title": "Cake ordering website", "text": "Hi, I make cakes at home and take orders on WhatsApp. Need a website where people can see my cakes and order online. It should look premium. Want it before Pongal."}, "client")
    shop = service.build_project({"title": "Online clothing store", "text": "I want to build an online clothing store. Maybe customer login later."}, "client")
    for p in (cakes, shop):
        _add_project(p, client)
        set_listing(client, p["id"], {"open": True, "title": p["title"]})
    propose(freelancer, cakes["id"], {"price": 6500, "minimum": 5000, "days": 12, "note": "I have built order pages for home businesses. I will start once the open points are decided."})
    offer = proposals(client, cakes["id"])["proposals"][0]["id"]
    hire(client, cakes["id"], {"proposal": offer})
    _say(cakes["id"], {"by": "freelancer", "name": freelancer["name"], "via": "text", "to": "", "text": "Hi Priya, thanks for choosing me. Could you go through the preview and decide the yellow boxes?"})
    return accounts.start_session((client if role == "client" else freelancer)["id"])


def demo_switch(user: dict) -> str:
    """Moves a visitor to the other sample account."""
    need(user)
    if not user["space"]:
        raise Problem("Only sample accounts can switch sides.", 403)
    other = store.rows("SELECT id FROM users WHERE space = ? AND role <> ?", user["space"], user["role"])
    return accounts.start_session(other[0][0])
