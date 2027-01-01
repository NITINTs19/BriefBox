# Database, API and project rules

Responsible: **Rakesh B**

| File | What it does |
|---|---|
| `app.py` | The web API. Receives requests and returns data |
| `accounts.py` | Registration, sign-in, sessions and roles |
| `market.py` | Posting, finding work, proposals, hiring and chat |
| `service.py` | Everything that happens inside one project: answers, price, approval, changes |
| `rules.py` | Which questions apply, the guess count and the price range |
| `brief.py` | Builds the brief, checklist and questions from the saved answers |
| `store.py` | Seven tables. PostgreSQL online, SQLite on a laptop |
| `packs.py` | Loads the question files |

Rule of this folder: the server checks the role on every request, and the client never receives the freelancer's lowest price.
