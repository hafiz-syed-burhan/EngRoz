# EngRoz

Daily Roman Urdu → English practice app. Every day gives you a short
paragraph in Roman Urdu with its English translation, a glossary of
hard words, a typing-practice mode, a streak tracker (miss a day,
double tomorrow — same rule as the notebook method it's based on),
a progress dashboard, and achievement badges.

Built with **FastAPI + SQLite** on the backend and plain **HTML/CSS/JS**
on the frontend (no build step needed), containerized with **Docker**
and deployed through a **Jenkins** pipeline — set up as a DevOps
practice project on an Ubuntu machine.

## Features

1. Email/password auth (JWT)
2. Daily paragraph library with topic + difficulty filters
3. Hard-word glossary per paragraph, plus global searchable vocabulary
4. Typing practice mode with live accuracy highlighting
5. Reading-complete tracking
6. Streak tracker with a miss-a-day-doubles-tomorrow rule
7. Progress dashboard: total minutes, paragraphs done, words learned,
   average accuracy, weekly bar chart
8. Achievement badges (first paragraph, 7-day streak, 30-day streak,
   50 words learned, 10 paragraphs)
9. Bookmarks
10. Downloadable plain-text progress report
11. Admin endpoint to add new paragraphs without touching the database
12. Dark / light theme toggle

## Run locally (no Docker)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Visit http://localhost:8000

A demo admin account is seeded automatically:
`admin@engroz.local` / `ChangeMe123`

## Run with Docker

```bash
docker build -t engroz .
docker run -d -p 8000:8000 -v engroz_data:/app/data engroz
```

## Run with Docker Compose

```bash
docker compose up -d --build
```

Data persists in the `engroz_data` named volume, so `docker compose down`
does not wipe the database.

## CI/CD with Jenkins

The included `Jenkinsfile` defines a pipeline that:

1. Checks out the repo
2. Installs dependencies and runs a lint pass
3. Builds the Docker image
4. Runs the container and hits `/health` as a smoke test
5. Redeploys via `docker compose up -d --build`
6. Runs a post-deploy health check

Point a Jenkins pipeline job at this repo on your Ubuntu machine (with
Docker installed and the Jenkins user added to the `docker` group) and
it will build → test → deploy on every push.

## Environment variables

| Variable            | Default                          | Purpose                        |
|---------------------|-----------------------------------|---------------------------------|
| `DATABASE_URL`       | `sqlite:///./data/engroz.db`     | SQLAlchemy connection string    |
| `ENGROZ_SECRET_KEY`  | `dev-only-secret-change-me...`   | JWT signing secret — set a real value in production |

## Where to edit what (cheat sheet)

Confused which file to open for a given change? Use this:

| Tumhe ye change karna hai... | Iss file mein jao |
|---|---|
| Naya paragraph add karna (Roman Urdu + English) | `app/seed_data.py` |
| Colors, fonts, spacing (design) | `static/css/style.css` |
| Kisi page ka layout/text | `templates/<page-name>.html` |
| Login/register ka backend logic | `app/routers/auth.py` |
| Streak/badge calculation ka logic | `app/routers/progress.py` |
| Translate-check (accuracy scoring) ka logic | `app/routers/paragraphs.py` (function `_diff_translation`) |
| Database table/column add karna | `app/models.py` |
| API response ka shape (kya fields aati hain) | `app/schemas.py` |
| Typing practice ka JS behavior | `static/js/practice.js` |
| Translate practice ka JS behavior | `static/js/translate.js` |
| Dashboard chart/stats ka JS | `static/js/dashboard.js` |
| Docker build steps | `Dockerfile` |
| Deployment pipeline (Jenkins) | `Jenkinsfile` |

**Golden rule:** Backend logic (calculations, database) → `app/` folder. Look aur design → `static/css/style.css`. Page structure/text → `templates/`. Page behavior (buttons, API calls) → `static/js/`.

## Project structure

```
engroz/
├── app/
│   ├── main.py          FastAPI app, page routes, startup seeding
│   ├── database.py      SQLAlchemy engine/session
│   ├── models.py        ORM models
│   ├── schemas.py       Pydantic request/response schemas
│   ├── security.py      Password hashing + JWT
│   ├── seed_data.py     Starter paragraphs, badges, demo admin
│   └── routers/         auth, paragraphs, words, progress
├── static/               CSS, JS, logo
├── templates/             Jinja2 page shells
├── Dockerfile
├── docker-compose.yml
├── Jenkinsfile
└── requirements.txt
```
