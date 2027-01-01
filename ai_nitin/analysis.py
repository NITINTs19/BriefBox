"""Reads a request and labels each point, always with the client's own words as proof.

The rule used everywhere: finding the words is not enough. The clause around them is
checked for doubt ("maybe", "later") and refusal ("no", "don't need") first.
"""
import re

from backend_rakesh.packs import PACK_IDS, language, pack

DOUBT = re.compile(r"\b(may ?be|might|perhaps|possibly|probably|not sure|if possible|if (we|i) can|later|in (the )?future|"
                   r"some ?day|think(ing)? (about|of)|consider(ing)?|would be nice|nice to have|optional(ly)?|eventually|or something|"
                   r"oruvela|appuram|apparam|pinnadi|shayad|baad me(in)?|theriyala|theriyathu|theriyadhu|yosi(ch|kk)\w*|mudivu pann?ala|pa[ak]+kalaam?|pata nahi+n?|pakka nahi+n?|soch\w*)\b"
                   # the same words in Tamil and Hindi letters
                   r"|ஒருவேளை|அப்புறம்|பின்னாடி|பிறகு|தெரியல|தெரியாது|யோசி|முடிவு பண்ணல|பார்க்கலாம்|பாக்கலாம்|शायद|बाद में|पता नहीं|पक्का नहीं|सोच", re.I)
REFUSAL = re.compile(r"\b(no|not|don'?t|do not|doesn'?t|does not|without|never|skip|avoid|exclude|won'?t)\b", re.I)
# Tamil and Hindi put the refusal after the word: "login vendam", "payment nahi chahiye".
REFUSAL_AFTER = re.compile(r"^(\W+\w+)?\W+(vendaa?m?|venaam|illai?|illaa?ma(l|a)?|nahi+n?|nako)\b", re.I)
NOT_A_REFUSAL = re.compile(r"\b(don'?t forget|do not forget|not only|not just|no problem|no issue|why not)\b", re.I)
ALREADY = re.compile(r"\b(already|currently|right now|at present|at the moment|existing)\b|\btake orders (on|through|via|by)\b", re.I)
REQUEST_QUESTION = re.compile(r"^\W*(\w+\W+){0,3}?(can|could|would|will) (you|u)\b", re.I)

MONTHS = "jan(uary)?|feb(ruary)?|mar(ch)?|apr(il)?|may|june?|july?|aug(ust)?|sep(t(ember)?)?|oct(ober)?|nov(ember)?|dec(ember)?"
FULL_DATE = re.compile(rf"\b(\d{{1,2}}(st|nd|rd|th)?( of)? ({MONTHS})( \d{{4}})?|({MONTHS}) \d{{1,2}}(st|nd|rd|th)?(,? \d{{4}})?|"
                       r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})\b", re.I)
SPAN = re.compile(r"\b(in|within|under|max(imum)?) (the next )?(\d+|a|one|two|three|four|five|six|ten) (days?|weeks?|months?)\b", re.I)
MONEY = re.compile(r"(₹|\brs\.?|\binr\b|\$)\s?\d[\d,]*(\.\d+)?\s?(k|lakhs?)?\b|\b\d[\d,]*\s?(k|lakhs?)?\s?(rupees|rs\b|inr\b)|\bbudget\b[^.\d\n]{0,20}\d[\d,]*k?\b", re.I)
ABOUT = re.compile(r"\b(around|about|approx(imately)?|roughly|nearly|up ?to|between)\b|\d\s?(-|to)\s?\d", re.I)
PAGES = re.compile(r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)[- ]pages?\b", re.I)
CLIENT_GIVES = re.compile(r"\b(i|we)('ll| will| can)? (send|give|provide|share)\b[^.!?\n]{0,60}", re.I)
BUILDER_GIVES = re.compile(r"\byou(r team)? (will|should|must|need to|have to|can) (send|give|provide|write|make|arrange|create)\b[^.!?\n]{0,60}", re.I)

SENTENCE = re.compile(r"[^.!?\n;]+(?:\.(?=\d)[^.!?\n;]+)*[.!?;]?")
CLAUSE = re.compile(r",? but | and (?=(?:maybe|may be|perhaps|possibly|no|not) )|, (?=(?:and |also |then |maybe |no |not |without )?)", re.I)


def clauses(text: str) -> list:
    """Splits text into (clause, start, sentence). Positions always point into the original text."""
    found = []
    for match in SENTENCE.finditer(text):
        sentence, base, cursor = match.group(), match.start(), 0
        for cut in list(CLAUSE.finditer(sentence)) + [None]:
            end = cut.start() if cut else len(sentence)
            piece = sentence[cursor:end]
            if piece.strip():
                lead = len(piece) - len(piece.lstrip())
                found.append((piece.strip(), base + cursor + lead, sentence))
            cursor = cut.end() if cut else end
    return found


def judge(clause: str, sentence: str, at: int = 0, end: int = 0) -> str:
    """Decides what the client meant by the words from `at` to `end`: confirmed, unclear, excluded or context."""
    asks = sentence.rstrip().endswith("?") and not REQUEST_QUESTION.search(sentence)
    if DOUBT.search(clause) or asks:
        return "unclear"
    refusal = REFUSAL.search(clause)
    if refusal and not NOT_A_REFUSAL.search(clause) and refusal.start() <= at:
        return "excluded"
    if REFUSAL_AFTER.search(clause[max(at, end):]):
        return "excluded"
    if ALREADY.search(clause):
        return "context"
    return "confirmed"


def detect_pack(text: str) -> str:
    low = text.lower()
    scores = {}
    for pack_id in PACK_IDS[:-1]:
        scores[pack_id] = sum(bool(re.search(rf"\b({word})\b", low)) for word in pack(pack_id)["detect"])
    if not re.search(r"\b(web ?site|web ?page|site|online|store|shop|portfolio|blog|landing|app|e-?commerce)\b", low):
        return "other"
    if re.search(r"\bapp\b", low) and not re.search(r"\b(web ?site|web ?page|site|online|store|shop)\b", low):
        return "other"  # a phone app is not one of our website previews
    selling = re.search(r"\b(order|orders|ordering|sell|selling|buy|cart|e-?commerce|store|shop|delivery)\b", low)
    if selling and scores["online_store"]:
        return "online_store"
    if selling and scores["online_ordering"]:
        return "online_ordering"
    return "basic_website" if scores["basic_website"] or scores["online_ordering"] else "other"


def detect_item(text: str) -> str:
    for word in language()["items"]:
        if re.search(rf"\b{word}(s|es|ries|lery)?\b", text, re.I):
            return "jewellery item" if word == "jewel" else word
    return "product"


def _point(pid, label, status, kind, quote, at, question=""):
    return {"id": pid, "label": label, "status": status, "kind": kind, "quote": quote, "at": at, "question": question, "by": "rules"}


def analyse(text: str) -> dict:
    """Rule based reading. Works with no AI service at all."""
    lang, points, parts = language(), {}, clauses(text)
    rank = {"excluded": 3, "unclear": 2, "confirmed": 1, "context": 0}

    def add(point):
        old = points.get(point["id"])
        # "I need login" and later "maybe no login" must not stay confirmed: the more careful reading wins.
        if old is None or rank[point["status"]] > rank[old["status"]]:
            points[point["id"]] = point

    for clause, start, sentence in parts:
        for fid, label, pattern, kind in lang["features"]:
            match = re.search(pattern, clause, re.I)
            if not match:
                continue
            status = judge(clause, sentence, match.start(), match.end())
            quote = clause if status in ("unclear", "excluded") else match.group()
            question = f"Do you want this in the first version: {label.lower()}?" if status == "unclear" else ""
            add(_point(fid, label, status, kind, quote, start + (0 if quote == clause else match.start()), question))

        for pattern, area, question in lang["vague"]:
            for match in re.finditer(rf"\b({pattern})\b", clause, re.I):
                word = match.group()
                add(_point(f"vague_{area}", {"style": "Look and style", "ease": "Ease of use", "deadline": "Deadline", "budget": "Budget",
                                              "amount": "Exact amount", "scope": "Exact features"}[area],
                           "unclear", area, word, start + match.start(), question))

        _dates_and_money(clause, start, sentence, lang, add)

        for pattern, pid, label in ((CLIENT_GIVES, "client_gives", "Client provides"), (BUILDER_GIVES, "builder_gives", "Freelancer provides")):
            match = pattern.search(clause)
            if match:
                add(_point(pid, label, judge(clause, sentence, match.start(), match.end()), "responsibility", match.group().strip(), start + match.start(),
                           "Please confirm who provides this."))

    if "deadline" in points and points["deadline"]["status"] == "confirmed":
        points.pop("vague_deadline", None)
    if "budget" in points and points["budget"]["status"] == "confirmed":
        points.pop("vague_budget", None)
    if "listing" in points and "ordering" in points:
        points["ordering"]["label"] = "Order online"
    _contradictions(text, points)
    return {"pack": detect_pack(text), "item": detect_item(text), "points": sorted(points.values(), key=lambda p: p["at"])}


def _dates_and_money(clause, start, sentence, lang, add):
    date = FULL_DATE.search(clause)
    if date:
        add(_point("deadline", "Deadline", judge(clause, sentence, date.start()), "deadline", date.group(), start + date.start(), "Is this the final date?"))
    else:
        span = SPAN.search(clause)
        festival = re.search(rf"\b(before|by|for|around|until|till|on|from)\s+(the\s+)?({lang['festivals']})\b", clause, re.I)
        match = span or festival
        if match:
            add(_point("vague_deadline", "Deadline", "unclear", "deadline", match.group(), start + match.start(), "On which date do you need it?"))
    money = MONEY.search(clause)
    if money:
        rough = ABOUT.search(clause)
        status = "unclear" if rough else judge(clause, sentence, money.start())
        add(_point("vague_budget" if status == "unclear" else "budget", "Budget", status, "budget", money.group(), start + money.start(),
                   "What is the highest amount you can spend?"))


def _contradictions(text, points):
    """Two different page counts in one message cannot both be right."""
    pages = {m.group(1).lower(): m for m in PAGES.finditer(text)}
    if len(pages) > 1:
        last = list(pages.values())[-1]
        points["pages"] = _point("pages", "Number of pages", "unclear", "amount", last.group(), last.start(),
                                 "Your message mentions " + " and ".join(m.group() for m in pages.values()) + ". Which one is right?")


def settled_decisions(text: str, chosen: dict) -> dict:
    """Decisions the message already answers, for example "cash on delivery". They are not asked again."""
    found = {}
    contradiction = len({m.group(1).lower() for m in PAGES.finditer(text)}) > 1
    for decision in chosen["decisions"]:
        if decision["id"] == "pages" and contradiction:
            continue
        for option in decision["options"]:
            if "says" not in option:
                continue
            for clause, start, sentence in clauses(text):
                match = re.search(option["says"], clause, re.I)
                own_no = match and match.group().lower().startswith("no ")
                if match and (own_no or judge(clause, sentence, match.start(), match.end()) == "confirmed"):
                    found[decision["id"]] = {"option": option["id"], "quote": match.group(), "from": "message"}
    return found


def verified(text: str, suggestions: list) -> list:
    """Checks every AI suggestion. No matching words in the message means it is thrown away."""
    names = {f[0]: (f[1], f[3]) for f in language()["features"]}
    kept = []
    for item in suggestions:
        quote = (item.get("quote") or "").strip(" \n\t.,;:\"'“”")
        at = text.lower().find(quote.lower()) if len(quote) >= 3 else -1
        if at < 0:
            continue
        for clause, start, sentence in clauses(text):
            if start <= at < start + len(clause) + 1:
                status = judge(clause, sentence, at - start, at - start + len(quote.split()[0]))
                break
        else:
            status = "unclear"
        if item.get("certain") is False and status == "confirmed":
            status = "unclear"
        known = names.get(item.get("feature"))
        label = known[0] if known else str(item.get("label", "")).strip()[:60]
        if not label:
            continue
        pid = item["feature"] if known else "extra_" + re.sub(r"\W+", "_", label.lower())[:40]
        if not known and status == "confirmed":
            status = "unclear"  # outside our list: a person has to look at it
        real = text[at:at + len(quote)]
        point = _point(pid, label, status, known[1] if known else "feature", real, at, f"Do you want this in the first version: {label.lower()}?" if status == "unclear" else "")
        point["by"] = "ai"
        kept.append(point)
    return kept


def merge(rule_points: list, ai_points: list) -> list:
    """AI can add a point the rules missed. It can never overrule a rule."""
    have = {p["id"] for p in rule_points}
    taken = [(p["at"], p["at"] + len(p["quote"])) for p in rule_points]
    extra = [p for p in ai_points if p["id"] not in have
             and not (p["id"].startswith("extra_") and any(a <= p["at"] < b for a, b in taken))]
    unique = {p["id"]: p for p in extra}
    return sorted(rule_points + list(unique.values()), key=lambda p: p["at"])
