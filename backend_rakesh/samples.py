"""Sample accounts and projects, so that a visitor can see every stage without signing up.

Each visitor gets a private copy. All names, messages and prices here are made up.
The projects are made with the same functions as real ones, so the counts, briefs and seals are real results."""
import json
import secrets
import time
from datetime import datetime, timedelta, timezone

from . import accounts, brief, service, store

LOCKED = "00$no password"  # nobody can sign in to a sample account with a password
WORK = lambda title, did: [{"title": title, "did": "Sample entry. " + did, "link": ""}]
PEOPLE = {
    "priya": ("client", "Priya (sample)", {}),
    "rahul": ("client", "Rahul (sample)", {}),
    "arun": ("freelancer", "Arun (sample)", {"headline": "Websites for small shops", "skills": ["React", "Python", "Payments"], "rate": 5000,
             "about": "Sample profile, so that you can try the platform.", "works": WORK("Order page for a sweet shop", "Designed and built the order form and the owner page.")}),
    "meera": ("freelancer", "Meera (sample)", {"headline": "Online stores that are easy to update", "skills": ["Shopify", "Design", "Photos"], "rate": 7000,
              "about": "Sample profile.", "works": WORK("Store for a saree seller", "Set up the products, sizes and delivery charges.")}),
    "karthik": ("freelancer", "Karthik (sample)", {"headline": "Simple and fast business websites", "skills": ["WordPress", "Search", "Hosting"], "rate": 3500,
                "about": "Sample profile.", "works": WORK("Website for a dental clinic", "Made five pages with a map and a call button.")}),
}


def _project(title: str, text: str, answers: dict = None, explain: dict = None) -> dict:
    """Makes a project with our rules only. It does not wait for the AI, so the samples open quickly."""
    p = service.build_project({"title": title, "text": text}, "client", use_ai=False)
    for point in [x for x in p["points"] if x["status"] == "unclear"]:
        if point["id"] in (explain or {}):
            service._clarify(p, "client", {"id": point["id"], **explain[point["id"]]})
    for decision, option in (answers or {}).items():
        service._answer(p, "client", {"decision": decision, "option": option})
    return p


def _cakes() -> dict:
    """Just started: a freelancer has joined and the client has points to decide."""
    p = _project("Cake ordering website", "Hi, I make cakes at home and take orders on WhatsApp. Need a website where people can see my cakes and order online. It should look premium. Want it before Pongal.")
    p.update(hired=True, quote=6500, minimum=5000)
    service._log(p, "client", "Arun (sample) joined. Quotation: Rs 6,500")
    return p


def _tuition() -> dict:
    """Finished agreement: both sides approved, one small change is done and two more are waiting."""
    p = _project("Tuition centre website", "I run a tuition centre for classes 6 to 10. Need a website where parents can read about us and contact us on WhatsApp. No online payment needed.",
                 {"purpose": "contact", "pages": "five", "contact": "whatsapp", "updates": "ask", "content": "client", "done": "approve"})
    service._clarify(p, "client", {"id": "x_date", "text": "Before the new school year starts in June"})
    p["hired"] = True
    service._quote(p, "freelancer", {"quote": 6000, "minimum": 5000})
    for role in ("client", "freelancer"):
        service._approve(p, role, {"fingerprint": brief.build(p)["fingerprint"]})
    for text, offer in (("Please change the heading colour to blue", {"type": "minor"}), ("Add online payment for the monthly fees", {"type": "major", "price": 2500, "days": 4}), ("Also add a photo gallery", None)):
        service._change(p, "client", {"text": text})
        change = p["changes"][-1]["id"]
        if offer:
            service._offer(p, "freelancer", {"id": change, **offer})
        if offer and offer["type"] == "minor":
            service._agree(p, "client", {"id": change})
    return p


def make() -> dict:
    """Saves one private set of samples. Returns the account id for each role."""
    space, now = secrets.token_hex(8), datetime.now(timezone.utc).replace(tzinfo=None)
    ids = {name: secrets.token_hex(8) for name in PEOPLE}
    projects = {
        "photos": _project("Photographer website", "Need a website for my wedding photography. Modern and classy look, should load fast. Need it ASAP."),
        "shop": _project("Online clothing store", "I want to build an online clothing store. Maybe customer login later."),
        "tuition": _tuition(),
        "cakes": _cakes(),
        "pickles": _project("Pickle orders from home", "My mother makes pickles at home. We want people to order online and pay by UPI. Delivery only inside Chennai."),
        "clinic": _project("Dental clinic website", "Need a website for our dental clinic so that patients can read about us and call us.", {"purpose": "learn", "pages": "five", "contact": "call", "updates": "never"}),
    }
    owner = {"pickles": "rahul", "clinic": "rahul"}
    samples = {name: projects[name]["id"] for name in ("cakes", "shop", "tuition", "photos")}
    steps = []
    for name, (role, shown, data) in PEOPLE.items():
        steps.append(("INSERT INTO users (id, email, role, password, space, data) VALUES (?, ?, ?, ?, ?, ?)", (ids[name], f"{name}-{space}@demo.invalid", role, LOCKED, space,
                      json.dumps({"name": shown, "headline": "", "skills": [], "rate": 0, "about": "", "works": [], **data, "samples": samples}))))
    for number, (name, p) in enumerate(projects.items()):  # the last one is shown first
        at = (now - timedelta(minutes=10 - number)).isoformat(sep=" ", timespec="seconds")
        steps.append(("INSERT INTO projects (id, freelancer_key, client_key, revision, data, created_at) VALUES (?, ?, ?, 1, ?, ?)", (p["id"], p["keys"]["freelancer"], p["keys"]["client"], json.dumps(p), at)))
        steps.append(("INSERT INTO members (project_id, role, user_id) VALUES (?, 'client', ?)", (p["id"], ids[owner.get(name, "priya")])))
    stamp = int(time.time() * 1_000_000)
    for number, name in enumerate(("clinic", "pickles", "shop")):
        steps.append(("INSERT INTO listings (project_id, space, is_open, listed_at) VALUES (?, ?, 1, ?)", (projects[name]["id"], space, stamp + number)))
    for name in ("cakes", "tuition"):
        steps.append(("INSERT INTO members (project_id, role, user_id) VALUES (?, 'freelancer', ?)", (projects[name]["id"], ids["arun"])))
    for name, who, price, minimum, days, note in (
            ("shop", "meera", 9500, 8000, 15, "I have set up stores like this one. I can also help you take clear product photos."),
            ("shop", "karthik", 7800, 7000, 10, "I can start this week. Please decide if customers need a login, because it changes my price."),
            ("pickles", "meera", 8200, 7000, 12, "I can start after you decide how you want to hear about new orders.")):
        steps.append(("INSERT INTO proposals (id, project_id, user_id, status, data) VALUES (?, ?, ?, 'sent', ?)",
                      (secrets.token_hex(8), projects[name]["id"], ids[who], json.dumps({"price": price, "minimum": minimum, "days": days, "note": note}))))
    for number, (name, who, text) in enumerate((
            ("cakes", "arun", "Hi Priya, thanks for choosing me. Could you go through the preview and decide the yellow boxes?"),
            ("tuition", "arun", "I have checked the online payment request. It is not in our approved brief, so I sent a price and days for it."),
            ("tuition", "priya", "Thanks, Arun. I will look at it today."))):
        steps.append(("INSERT INTO messages (project_id, seq, data) VALUES (?, ?, ?)", (projects[name]["id"], stamp + number,
                      json.dumps({"by": PEOPLE[who][0], "name": PEOPLE[who][1], "via": "text", "to": "", "text": text}))))
    store.run(*steps)
    return {"client": ids["priya"], "freelancer": ids["arun"]}


def start(body: dict) -> str:
    """Opens a new private sample set and signs the visitor in to one side of it."""
    return accounts.start_session(make()[body.get("role") if body.get("role") in accounts.ROLES else "client"])


def switch(user: dict) -> str:
    """Moves a visitor to the other sample account."""
    accounts.need(user)
    if not user["space"]:
        raise service.Problem("Only sample accounts can switch sides.", 403)
    name = "arun" if user["role"] == "client" else "priya"
    found = store.rows("SELECT id FROM users WHERE space = ? AND email = ?", user["space"], f"{name}-{user['space']}@demo.invalid") \
        or store.rows("SELECT id FROM users WHERE space = ? AND role <> ?", user["space"], user["role"])
    return accounts.start_session(found[0][0])
