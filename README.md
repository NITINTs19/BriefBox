# BriefBox

A freelancing platform where a short message becomes a clear brief. The client decides the missing points, the freelancer prices the real work, and both approve the same version before anyone starts.

Built by team **Zero Guesswork**, Rajalakshmi Engineering College, for the MeetAndHack Hackathon.

## The platform

- **Separate client and freelancer accounts.** Each role has its own sign-in page, menu and permissions. The server checks the role on every request.
- **Clients** post a project, decide open points, open it for proposals, compare them and choose a freelancer.
- **Freelancers** find projects with a brief, send a price, number of days and message. Only clients can post projects, and show earlier work on a profile.
- **Chat with text and voice.** Both sides and an AI assistant share one chat. The assistant turns "I want UPI only" into a suggested answer. Nothing is saved until a person presses the button.
- **Try it without signing up.** "Try as a client" and "Try as a freelancer" open sample accounts, and you can switch sides. A single brief can also be made without an account at `/try`.

## What happens inside a project

1. **Reads one pasted message.** Each point is Confirmed, Unclear, Not included or Already in place, with the client's own words as proof.
2. **Lets the client try the project** in a clickable preview. A yellow box means nobody has decided this yet. Previews: online clothing store, online ordering, business website.
3. **Counts the guesses.** The top of the page shows how many different projects the message can still mean, and the price range. Both get smaller with every answer.
4. **Writes the brief, checklist and questions.** Open points are Missing, Unclear or Pending (answer later).
5. **Voice answers.** The client speaks in English, Tamil, Hindi or a mix of them. The AI hears the sound itself, answers in a natural voice and suggests the answers. The client can also tap an option.
6. **Price and approval.** The freelancer's lowest price stays private. Both sides approve the same version.
7. **Change check.** A later request is compared with the approved brief and marked minor or major, with a reason.

## Folders

| Folder | Team member | What is inside |
|---|---|---|
| `ai_nitin/` | Nitin T S (team leader) | AI connection, request analysis, checking of quoted words, chat assistant, change check, voice |
| `backend_rakesh/` | Rakesh B | Database, API, accounts and roles, proposals, rules between questions, guess count, price range, brief |
| `frontend_pavithra/` | Pavithra S | Start page, sign-in, project lists, chat, preview screens, brief and checklist pages |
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
