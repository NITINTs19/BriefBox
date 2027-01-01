# Rules for AI coding agents (Antigravity)

BriefBox is a working product. Improve it in small steps. Do not rebuild it from an empty folder.

## The user
A beginner in full-stack development who knows basic Python. Use simple words. For each change: say what you will change and why, name the file, give the exact command to run, and say what should appear. Do one change at a time and wait.

## Folders
- `ai_nitin/`: request analysis, AI connection, quote check, change check, voice
- `backend_rakesh/`: database, API, rules, guess count, price range, brief
- `frontend_pavithra/`: React screens
- `content_sasikala/`: questions (JSON), sample requests, tests, documentation

Each member changes only their own folder. If a change needs another folder, say so and stop.

## Must stay true
- Never show an AI guess as confirmed. Only the client's own words or a click can confirm a point.
- AI results are checked against the message before saving (`verified()` in `ai_nitin/analysis.py`).
- The brief is always built from saved points and answers, never written by AI.
- Approval is a separate click by each side.
- Check the role on the server for every new request, with `need()` in `backend_rakesh/accounts.py`. Hiding a button is not enough.
- The chat assistant only suggests. A person presses a button to save.
- Never send the freelancer's lowest price to the client.
- Never put API keys or database addresses in code. Use `.env`, which Git ignores.
- No fake features. If something does not work, write it in `content_sasikala/docs/LIMITS.md`.
- Do not add new libraries without asking.

## Before every commit
```
python -m pytest
npm run build
```
Both must pass. Never commit in another team member's name.
