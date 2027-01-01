# Team guide for Git

Nitin puts the first version on `main`. Everyone else pulls it, makes a real change in their own folder and pushes that from their own GitHub account. GitHub shows a person as a contributor only after their own commit is on `main`.

| Member | Folder | Branch |
|---|---|---|
| Nitin | `ai_nitin` and the files outside the four folders | `ai` |
| Rakesh | `backend_rakesh` | `database` |
| Pavithra | `frontend_pavithra` | `frontend` |
| Sasikala | `content_sasikala` | `testing` |

## Nitin, once

On GitHub: **Settings > Collaborators > Add people**. Add the other three. They must accept the invitation.

## Everyone

1. Use the same email as your GitHub account, or GitHub will not show you as a contributor.

```
git config --global user.name "Your Name"
git config --global user.email "your-github-email@example.com"
```

2. Get the project and make your branch. Use your own branch name from the table.

```
git clone https://github.com/NITINTs19/BriefBox.git
cd BriefBox
git checkout -b database
```

3. Make your change in your own folder. Ideas are in the table below. Then run the tests:

```
python -m pytest
```

4. Push it. Use your own folder and branch name, and say what you really changed.

```
git add backend_rakesh
git commit -m "Write here what you changed"
git push -u origin database
```

5. On GitHub press **Compare & pull request**, then **Create pull request**. Nitin presses **Merge pull request**. Do not choose "Squash and merge".

## Real work for each person

The first version was written with AI help, and the README says so. Judges can ask any of us to explain our part, so each person also adds something of their own:

| Member | Be ready to explain | Add |
|---|---|---|
| Nitin | How `judge()` finds doubt, and why AI cannot confirm a point | Turn on Gemini, try 10 Tamil-English messages, try voice on a phone |
| Rakesh | How 5,103 is worked out, and how two people can save at once | Connect Neon, add one rule between two questions |
| Pavithra | How the preview shows yellow boxes | Improve one screen, test on two phones |
| Sasikala | Why each question is asked, and what the tests check | Add 10 sample requests, watch 3 friends use it and write down what confused them |
