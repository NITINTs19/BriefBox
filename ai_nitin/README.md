# AI, request analysis and voice

Responsible: **Nitin T S**, team leader

| File | What it does |
|---|---|
| `analysis.py` | Reads the message with rules. Finds each point, its proof, and words of doubt or refusal |
| `language.json` | Words the rules know: features, vague words, festivals, design notes |
| `ai.py` | The only file that calls Gemini for text. Hides phone numbers and email addresses first |
| `assistant.py` | The chat assistant. Turns a reply into suggested answers and checks each one |
| `languages.py` | How it sounds in English, Tamil, Tanglish, Hindi and Hinglish |
| `sound.py` | Changes a recording into words, and a reply into a voice |
| `changes.py` | Compares a later request with the approved brief: minor or major |
| `voice/` | Microphone, pauses and playing the voice in the browser |

Rule of this folder: AI may suggest, but it can never confirm a point or save an answer.
