"""Accounts, sign-in and roles. A client account and a freelancer account are separate, and each can do different things."""
import hashlib
import hmac
import json
import re
import secrets
import time

from . import store
from .service import Problem, _text

ROLES = ("client", "freelancer")
DAYS = 14
TRIES, WAIT = 8, 600  # wrong passwords before a pause, and its length in seconds
EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")


def _hash(password: str, salt: str = "") -> str:
    salt = salt or secrets.token_hex(16)
    return salt + "$" + hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1).hex()


NOBODY = _hash("nobody")  # checked when the email is unknown, so both cases take the same time


def _matches(password: str, saved: str) -> bool:
    return hmac.compare_digest(_hash(password, saved.split("$")[0]), saved)


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _user(row) -> dict:
    return {"id": row[0], "email": row[1], "role": row[2], "space": row[3], **json.loads(row[4])}


def by_id(user_id: str) -> dict:
    found = store.rows("SELECT id, email, role, space, data FROM users WHERE id = ?", user_id)
    return _user(found[0]) if found else None


def public(user: dict) -> dict:
    """What other people may see. Never the email."""
    return {k: user.get(k) for k in ("id", "role", "name", "headline", "skills", "rate", "about", "works")}


def me(user: dict) -> dict:
    return {**public(user), "email": user["email"], "demo": bool(user["space"]), "samples": user.get("samples") or {}}


def start_session(user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    store.run(("INSERT INTO sessions (token, user_id, expires) VALUES (?, ?, ?)", (_token_hash(token), user_id, int(time.time()) + DAYS * 86400)))
    return token


def from_token(token: str):
    if not token:
        return None
    found = store.rows("SELECT u.id, u.email, u.role, u.space, u.data FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ? AND s.expires > ?",
                       _token_hash(token), int(time.time()))
    return _user(found[0]) if found else None


def end_session(token: str):
    if token:
        store.run(("DELETE FROM sessions WHERE token = ?", (_token_hash(token),)))


def need(user, role: str = ""):
    """Stops the request unless the person is signed in, with the right role."""
    if not user:
        raise Problem("Please sign in first.", 401)
    if role and user["role"] != role:
        raise Problem(f"Only a {role} account can do this.", 403)
    return user


def add_user(email, role, password, name, space="", **data) -> str:
    user_id = secrets.token_hex(8)
    made = {"name": name, "headline": "", "skills": [], "rate": 0, "about": "", "works": [], **data}
    added = store.run(("INSERT INTO users (id, email, role, password, space, data) VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (email) DO NOTHING",
                       (user_id, email, role, password, space, json.dumps(made))))
    if not added:
        raise Problem("There is already an account with this email. Sign in instead.", 409)
    return user_id


def register(body: dict) -> str:
    email, password, role = str(body.get("email") or "").strip().lower(), body.get("password"), body.get("role")
    name = _text(body.get("name"), 60, "Your name")
    if role not in ROLES:
        raise Problem("Choose a client or a freelancer account.")
    if len(email) > 200 or not EMAIL.match(email):
        raise Problem("Check the email address.")
    if not isinstance(password, str) or not 8 <= len(password) <= 200:
        raise Problem("Use a password with at least 8 characters.")
    return start_session(add_user(email, role, _hash(password), name))


def login(body: dict) -> str:
    email, password, role = str(body.get("email") or "").strip().lower(), body.get("password"), body.get("role")
    if not isinstance(password, str) or len(password) > 200:
        raise Problem("The email or password is not right.", 401)
    found = store.rows("SELECT id, password, role, data FROM users WHERE email = ?", email)
    user_id, saved, real_role, raw = found[0] if found else ("", NOBODY, "", "{}")
    data = json.loads(raw)
    if data.get("locked", 0) > time.time():
        raise Problem("Too many wrong tries. Wait 10 minutes and try again.", 429)
    if not _matches(password, saved) or not found:
        if found:
            data["fails"] = data.get("fails", 0) + 1
            if data["fails"] >= TRIES:
                data.update(fails=0, locked=int(time.time()) + WAIT)
            store.run(("UPDATE users SET data = ? WHERE id = ?", (json.dumps(data), user_id)))
        raise Problem("The email or password is not right.", 401)
    if role != real_role:
        raise Problem(f"This is a {real_role} account. Use the {real_role} sign-in page.", 403)
    if data.pop("fails", 0):
        store.run(("UPDATE users SET data = ? WHERE id = ?", (json.dumps(data), user_id)))
    return start_session(user_id)


def save_profile(user: dict, body: dict) -> dict:
    optional = lambda key, limit: str(body.get(key) or "").strip()[:limit]
    rate = body.get("rate") or 0
    if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not 0 <= rate <= 10_000_000:
        raise Problem("Check the starting price.")
    works = []
    for w in (body.get("works") or [])[:8]:
        link = str(w.get("link") or "").strip()[:300]
        if link and not re.match(r"^https?://", link):
            raise Problem("A project link must start with https://")
        if str(w.get("title") or "").strip():
            works.append({"title": str(w["title"]).strip()[:80], "did": str(w.get("did") or "").strip()[:300], "link": link})
    raw = json.loads(store.rows("SELECT data FROM users WHERE id = ?", user["id"])[0][0])
    raw.update(name=_text(body.get("name"), 60, "Your name"), headline=optional("headline", 100), about=optional("about", 800), rate=int(rate), works=works,
               skills=[str(s).strip()[:30] for s in (body.get("skills") or []) if str(s).strip()][:12])
    store.run(("UPDATE users SET data = ? WHERE id = ?", (json.dumps(raw), user["id"])))
    return me(by_id(user["id"]))
