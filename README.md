# BriefBox

Turns a vague project request into a clear brief that both the client and the freelancer approve, before anyone starts work.

Built by team **Zero Guesswork**, Rajalakshmi Engineering College, for the MeetAndHack Hackathon.

## What it does

1. **Reads one pasted message.** Each point is Confirmed, Unclear, Not included or Already in place, with the client's own words as proof.
2. **Lets the client try the project** in a clickable preview. A yellow box means nobody has decided this yet. Previews: online clothing store, online ordering, business website.
3. **Counts the guesses.** The top of the page shows how many different projects the message can still mean, and the price range. Both get smaller with every answer.
4. **Writes the brief, checklist and questions.** Open points are Missing, Unclear or Pending (answer later).
5. **Voice answers.** Questions are read aloud. The client speaks, checks the text and saves it.
6. **Price and approval.** The freelancer's lowest price stays private. Both sides approve the same version.
7. **Change check.** A later request is compared with the approved brief and marked minor or major, with a reason.

## Folders

| Folder | Team member | What is inside |
|---|---|---|
| `ai_nitin/` | Nitin T S (team leader) | AI connection, request analysis, checking of quoted words, change check, voice answers |
| `backend_rakesh/` | Rakesh B | Database, API, rules between questions, guess count, price range, brief |
| `frontend_pavithra/` | Pavithra S | Request page, preview screens, brief and checklist pages |
| `content_sasikala/` | Sasikala D B | Questions and options, sample requests, tests, documentation |

`api/index.py` is three lines that tell Vercel where the API is. `run.py` starts everything on a laptop.

## Run it on your computer

You need Python 3.11 or newer and Node.js 20 or newer.

```
pip install -r requirements-dev.txt
npm install
npm run build
python run.py
```

Open http://localhost:8000. Run the tests with `python -m pytest`.

## Put it online

1. Import this repository in Vercel. `vercel.json` has the settings, so change nothing.
2. In the Vercel project open **Storage**, add **Neon Postgres** and connect it. This sets `DATABASE_URL`.
3. Optional: add `GEMINI_API_KEY` under **Environment Variables**.
4. Deploy again and open `/api/health`. `permanent_storage` must be `true`.

## More

- [How it works](content_sasikala/docs/HOW_IT_WORKS.md)
- [Known limits and privacy](content_sasikala/docs/LIMITS.md)
- [Team guide for Git](TEAM_GUIDE.md)

## Tools used

React, TypeScript, esbuild, FastAPI, Pydantic, psycopg, Gemini API (optional), Neon Postgres, Vercel, Google Antigravity.

**AI assistance:** Claude (Anthropic) was used to plan the product and to write most of the first version of the code, tests and documentation, under the team's direction.
