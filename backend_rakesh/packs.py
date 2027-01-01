"""Loads the question files (content_sasikala) and the word lists (ai_nitin)."""
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACK_IDS = ("online_store", "online_ordering", "basic_website", "other")


@lru_cache(None)
def load(name: str) -> dict:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def pack(pack_id: str) -> dict:
    if pack_id not in PACK_IDS:
        raise KeyError(pack_id)
    return load(f"content_sasikala/questions/{pack_id}.json")


def language() -> dict:
    return load("ai_nitin/language.json")


def fill(text: str, item: str) -> str:
    """Puts the client's own product word into a sentence: {items} becomes cakes."""
    plural = item[:-1] + "ies" if item.endswith("y") else item + ("es" if item.endswith(("s", "x", "ch", "sh")) else "s")
    return text.replace("{items}", plural).replace("{Items}", plural.capitalize()).replace("{item}", item)
