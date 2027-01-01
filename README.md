# BriefBox

[![Tests](https://github.com/NITINTs19/BriefBox/actions/workflows/tests.yml/badge.svg)](https://github.com/NITINTs19/BriefBox/actions/workflows/tests.yml)

A freelancing platform where a short message becomes a clear brief. The client decides the missing points, the freelancer prices the real work, and both approve the same version before anyone starts.

**Live product: https://briefbox-one.vercel.app** (no sign-up needed)

Team **Zero Guesswork**, Rajalakshmi Engineering College. MeetAndHack Hackathon, Round 2: The Build.

![A client answers in Tanglish and the assistant suggests the clear answers](content_sasikala/docs/images/chat.jpg)

## Check it in three minutes

1. Open the live product and press **Try as a client**. It opens a sample account with two projects.
2. Open **Cake ordering website** and answer a yellow box. The number of possible projects at the top gets smaller.
3. In the chat, choose a language, then tap an option, type or press **Talk**. Try: "Half payment now, balance delivery apo. Order vantha WhatsApp message venum."
4. Save a suggested answer, then open **Brief** to see it with its source.
5. Press **Freelancer side**, open **Find work** and send a proposal for the clothing store. Go back to the client side and choose it.
6. Approve on both sides, then ask for a change such as "Add customer login". BriefBox says if it is minor or major.

## The platform

- **Separate client and freelancer accounts.** Each role has its own sign-in page, menu and permissions. The server checks the role on every request.
- **Clients** post a project, decide open points, open it for proposals, compare them and choose a freelancer.
- **Freelancers** find projects with a brief, send a price, number of days and message, and show earlier work on a profile. Only clients can post projects.
- **Chat with text and voice.** Both sides and an AI assistant share one chat. The assistant turns "I want UPI only" into a suggested answer. An AI suggestion is saved only when a person presses the button or says "save it".
- **Try it without signing up.** "Try as a client" and "Try as a freelancer" open sample accounts, and you can switch sides. A single brief can also be made without an account at `/try`.

## What happens inside a project

1. **Reads one pasted message.** Each point is Confirmed, Unclear, Not included or Already in place, with the client's own words as proof.
2. **Lets the client try the project** in a clickable preview. A yellow box means nobody has decided this yet. Previews: online clothing store, online ordering, business website.
3. **Counts the guesses.** The top of the page shows how many different projects the message can still mean, and the price range. Both get smaller with every answer.
4. **Writes the brief, checklist and questions.** Open points are Missing, Unclear or Pending (answer later).
5. **Voice answers.** The client speaks in English, Tamil, Hindi or a mix of them. The AI hears the sound itself, answers in a natural voice and suggests the answers. The client can also tap an option.
6. **Price and approval.** The freelancer's lowest price stays private. Both sides approve the same version.
7. **Change check.** A later request is compared with the approved brief and marked minor or major, with a reason.

## Who is responsible for what

| Folder | Team member | What is inside |
|---|---|---|
| [`ai_nitin/`](ai_nitin) | Nitin T S (team leader) | AI connection, request analysis, checking of quoted words, chat assistant, change check, voice |
| [`backend_rakesh/`](backend_rakesh) | Rakesh B | Database, API, accounts and roles, proposals, rules between questions, guess count, price range, brief |
| [`frontend_pavithra/`](frontend_pavithra) | Pavithra S | Start page, sign-in, project lists, chat, preview screens, brief and checklist pages |
| [`content_sasikala/`](content_sasikala) | Sasikala D B | Questions and options, sample requests, tests, documentation |

Each folder has its own README. The few files outside them start and publish the product: `api/index.py` tells Vercel where the API is, `run.py` starts everything on a laptop, and `build.mjs` builds the screens.

## How the parts fit together

```
Browser (React)  ->  FastAPI on Vercel  ->  Neon PostgreSQL
                          |
                          +->  our rules read the message first
                          +->  Gemini suggests, hears and speaks
```

The guess count, price, brief, approval and change check do not use AI. The AI can only suggest, and our code checks every suggestion: the question must be open, the option must exist, and the person must have said those words without doubt. If the AI is off, the rules still work. More in [How it works](content_sasikala/docs/HOW_IT_WORKS.md).

## Run it on your computer

You need Python 3.11 or newer and Node.js 20 or newer.

```
pip install -r requirements-dev.txt
npm install
npm run build
python run.py
```

Open http://localhost:8000. Run the 182 tests with `python -m pytest`.

## Put it online

1. Import this repository in Vercel. `vercel.json` has the settings, so change nothing.
2. In the Vercel project open **Storage**, add **Neon Postgres** and connect it. This sets `DATABASE_URL`.
3. Optional: add `GEMINI_API_KEY` under **Environment Variables**.
4. Deploy again and open `/api/health`. `permanent_storage` must be `true`.

## More

- [How it works](content_sasikala/docs/HOW_IT_WORKS.md)
- [Known limits and privacy](content_sasikala/docs/LIMITS.md)
- [How we work with Git](CONTRIBUTING.md)

## Tools used

React, TypeScript, esbuild, FastAPI, Pydantic, psycopg, Gemini API, Neon Postgres, Vercel, Google Antigravity.

**AI assistance:** Claude (Anthropic) was used to plan the product and to write most of the first version of the code, tests and documentation, under the team's direction.
