# How BriefBox works

```
client's message
   -> ai_nitin/analysis.py        labels each point, with a quote
   -> backend_rakesh/service.py   saves points and answers, checks who may do what
   -> backend_rakesh/rules.py     guess count and price range
   -> backend_rakesh/brief.py     builds the brief, checklist and questions
   -> frontend_pavithra/src       shows it to the freelancer and the client
```

- **Only points and answers are saved.** The brief is built again after every change, so an old fact cannot stay behind.
- **Rules read first, AI second.** AI can add a point only if its quote is really in the message. It can never overrule a rule or confirm something alone that is not on our list.
- **Finding the words is not enough.** "Maybe online payment later" contains "online payment". `judge()` checks the words around it for doubt and refusal.
- **Questions depend on each other.** The delivery charge is asked only if the shop delivers. Refunds are asked only if the customer pays early.
- **Guess count** multiplies the choices still open. The tests compare it with a list of every possible project.
- **Approval** is a separate click by each side, tied to a code made from the exact brief and price. If anything changes, both must approve again.

## Add a new project type

Copy a file in `content_sasikala/questions/`, change the screens and questions, and add its name to `PACK_IDS` in `backend_rakesh/packs.py`. `other` must stay last. Then run the tests.
