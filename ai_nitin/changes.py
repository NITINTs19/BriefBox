"""Compares a later request with the approved brief."""
import re

from .analysis import analyse
from backend_rakesh.packs import language, pack


def check(p: dict, text: str) -> dict:
    """Suggests minor or major, with a reason. The freelancer can always correct it."""
    lang, chosen = language(), pack(p["pack"])
    agreed = {x["id"]: x for x in p["points"]}
    reasons, touches, decision, option = [], [], None, None

    for point in analyse(text)["points"]:
        if point["kind"] not in ("feature", "deliverable") or point["id"] == "website":
            continue
        known = agreed.get(point["id"])
        if known and known["status"] == "confirmed":
            touches.append("p_" + point["id"])
        elif known and known["status"] == "excluded":
            reasons.append(f"{point['label']} is under “Not included” in the brief.")
        else:
            reasons.append(f"{point['label']} is not in the approved brief.")

    for d in chosen["decisions"]:
        current = p["answers"].get(d["id"])
        topic = lang["topics"].get(d["id"])
        said = next((o for o in d["options"] if o.get("says") and re.search(o["says"], text, re.I)), None)
        if said and (not current or current.get("option") != said["id"]):
            decision, option = d["id"], said["id"]
            reasons.append(f"It changes an agreed decision: {d['short']}." if current else f"It settles an open decision: {d['short']}.")
            touches.append("d_" + d["id"])
        elif current and topic and re.search(rf"\b({topic})\b", text, re.I) and not said:
            reasons.append(f"It may change an agreed decision: {d['short']}.")
            touches.append("d_" + d["id"])

    note = next(({"text": n[1], "options": n[2]} for n in lang["design_notes"] if re.search(n[0], text, re.I)), None)
    if reasons:
        kind, why = "major", " ".join(dict.fromkeys(reasons))
    elif re.search(rf"\b({lang['minor_changes']})\b", text, re.I):
        kind, why = "minor", "It changes how something looks or reads. No feature or agreed decision changes."
    else:
        kind, why = "unsure", "BriefBox cannot match this to the brief. The freelancer needs to decide."
    return {"type": kind, "why": why, "touches": list(dict.fromkeys(touches)), "note": note, "decision": decision, "option": option}
