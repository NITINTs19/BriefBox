"""The five ways a person can talk to BriefBox, and how the assistant should sound in each."""

TAMIL = ("Speak the Tamil that people in Chennai use every day (pechu Tamil), never textbook or news Tamil. "
         "Keep the English words that people really use: website, order, payment, delivery, size, colour, customer, cart. "
         "Say panrathu, venum, irukku, pannalaam, not seiyyavum, vendum, ullathu. Use the polite neenga form. ")
HINDI = ("Speak the Hindi that people use every day, never textbook or news Hindi. "
         "Keep the English words that people really use: website, order, payment, delivery, size, colour, customer, cart. "
         "Say khareedna, chahiye, theek hai, not kray, vikalp, utpaad. Use the polite aap form. ")

LANGUAGES = {
    "en-IN": {"name": "English", "script": "Write in English.",
              "style": "Use simple Indian English, the way a friendly colleague talks. ",
              "like": "Got it, size and colour both. Can a customer buy several things together with a cart, or one product at a time?",
              "voice": "Warm, clear and friendly Indian English, like a helpful colleague. Natural pace."},
    "ta-IN": {"name": "Tamil", "script": "Write Tamil words in Tamil letters. Write every English word in English letters, for example: size-உம் colour-உம் வேணும், payment பத்தி தெரியல.",
              "style": TAMIL + "Write Tamil words in Tamil letters and the English words in English letters. ",
              "like": "சரி, size-உம் colour-உம் ரெண்டுமே choose பண்ணலாம். Customer ஒரே நேரத்துல நிறைய product வாங்குற மாதிரி cart வேணுமா, இல்ல ஒரு தடவைக்கு ஒரு product போதுமா?",
              "voice": "Warm, natural spoken Chennai Tamil mixed with English words, like a friendly person on a phone call. Natural pace."},
    "ta-Latn": {"name": "Tanglish", "script": "Write everything in plain English letters without accents, the way people type Tamil in WhatsApp.",
                "style": TAMIL + "Write everything in plain English letters without accents, the way people type on WhatsApp. ",
                "like": "Sari, size-um colour-um rendume choose pannalaam. Customer ore nerathula niraya product vaangura maadhiri cart venuma, illa oru thadavaikku oru product podhuma?",
                "voice": "Warm, natural spoken Chennai Tamil mixed with English words, like a friendly person on a phone call. Natural pace."},
    "hi-IN": {"name": "Hindi", "script": "Write Hindi words in Devanagari letters. Write every English word in English letters, for example: size और colour दोनों चाहिए.",
              "style": HINDI + "Write Hindi words in Devanagari letters and the English words in English letters. ",
              "like": "ठीक है, size और colour दोनों choose कर सकते हैं। Customer एक साथ कई चीज़ें ले सके, ऐसा cart चाहिए, या एक बार में एक ही product?",
              "voice": "Warm, natural everyday spoken Hindi mixed with English words, like a friendly person on a phone call. Natural pace."},
    "hi-Latn": {"name": "Hinglish", "script": "Write everything in plain English letters without accents, the way people type Hindi in WhatsApp.",
                "style": HINDI + "Write everything in plain English letters without accents, the way people type on WhatsApp. ",
                "like": "Theek hai, size aur colour dono choose kar sakte hain. Customer ek saath kai cheezein le sake, aisa cart chahiye, ya ek baar mein ek hi product?",
                "voice": "Warm, natural everyday spoken Hindi mixed with English words, like a friendly person on a phone call. Natural pace."},
}


def pick(code) -> str:
    return code if code in LANGUAGES else "en-IN"
