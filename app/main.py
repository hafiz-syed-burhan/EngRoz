"""
main.py
-------
Application entrypoint. Wires together:
  * the SQLAlchemy startup (create tables + seed starter data)
  * the JSON API routers (auth, paragraphs, words, progress)
  * server-rendered page routes (Jinja2) that serve the HTML shells
    the frontend JavaScript then hydrates with data from the API

Run locally with:
    uvicorn app.main:app --reload

Run in Docker with the CMD baked into the Dockerfile in this repo.
"""

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.database import SessionLocal, init_db
from app.routers import auth, paragraphs, progress, words
from app.seed_data import seed_all

app = FastAPI(
    title="EngRoz API",
    description="Roman Urdu to English daily-practice learning app",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.include_router(auth.router)
app.include_router(paragraphs.router)
app.include_router(words.router)
app.include_router(progress.router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()


@app.get("/health")
def health_check():
    """Used by Docker HEALTHCHECK and the Jenkins pipeline's smoke
    test stage to confirm the container came up correctly."""
    return {"status": "ok"}


# ---------- Page routes (server-rendered shells) ----------

@app.get("/")
def landing_page(request: Request):
    return templates.TemplateResponse("landing.html", {"request": request})


@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})


@app.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})


@app.get("/dashboard")
def dashboard_page(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})


@app.get("/paragraphs")
def paragraphs_page(request: Request):
    return templates.TemplateResponse("paragraph_list.html", {"request": request})


@app.get("/paragraphs/{paragraph_id}")
def paragraph_detail_page(request: Request, paragraph_id: int):
    return templates.TemplateResponse(
        "paragraph.html", {"request": request, "paragraph_id": paragraph_id}
    )


@app.get("/practice/{paragraph_id}")
def practice_page(request: Request, paragraph_id: int):
    return templates.TemplateResponse(
        "practice.html", {"request": request, "paragraph_id": paragraph_id}
    )


@app.get("/translate/{paragraph_id}")
def translate_page(request: Request, paragraph_id: int):
    return templates.TemplateResponse(
        "translate.html", {"request": request, "paragraph_id": paragraph_id}
    )


@app.get("/words")
def words_page(request: Request):
    return templates.TemplateResponse("words.html", {"request": request})


@app.get("/pronounce/{paragraph_id}")
def pronunciation_page(request: Request, paragraph_id: int):
    return templates.TemplateResponse(
        "pronunciation.html", {"request": request, "paragraph_id": paragraph_id}
    )


@app.get("/weak-words")
def weak_words_page(request: Request):
    return templates.TemplateResponse("weak_words.html", {"request": request})


@app.get("/leaderboard")
def leaderboard_page(request: Request):
    return templates.TemplateResponse("leaderboard.html", {"request": request})
