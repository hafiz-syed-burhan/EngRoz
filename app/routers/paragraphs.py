"""
routers/paragraphs.py
----------------------
Everything related to browsing the paragraph library: listing with
topic/difficulty filters, fetching a single paragraph with its hard
words, bookmarking, and the admin-only endpoint to add new content
(so the library can keep growing without touching the database by
hand).
"""

import re
from difflib import SequenceMatcher
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Bookmark, HardWord, Paragraph, User, WordMistake, utcnow
from app.schemas import (
    ParagraphCreate,
    ParagraphOut,
    ParagraphSummary,
    TranslationCheckRequest,
    TranslationCheckResponse,
    WordDiffItem,
)
from app.security import get_current_admin, get_current_user, get_current_user_optional

router = APIRouter(prefix="/api/paragraphs", tags=["paragraphs"])


def _tokenize(text: str) -> List[str]:
    """Splits text into words, stripping punctuation, for word-level
    comparison. Keeps the original casing so the returned words look
    natural in the diff, but matching itself is done case-insensitively
    by the caller."""
    return re.findall(r"[A-Za-z']+", text)


_ARTICLES = {"a", "an", "the"}


def _guess_hint(word: str) -> Optional[str]:
    """Best-effort, rule-of-thumb category for a wrong/missing word —
    NOT real grammar analysis (that needs a paid NLP/AI service). This
    just flags a few common patterns so the learner gets a nudge
    ("this looks like an article/tense/plural issue") instead of
    nothing. Treat it as a hint, not a verdict."""
    lower = word.lower()
    if lower in _ARTICLES:
        return "article"
    if lower.endswith("ed") or lower.endswith("ing"):
        return "tense"
    if lower.endswith("s") and not lower.endswith("ss") and len(lower) > 3:
        return "plural/singular"
    return None


def _diff_translation(official_text: str, user_text: str) -> TranslationCheckResponse:
    official_words = _tokenize(official_text)
    user_words = _tokenize(user_text)
    official_lower = [w.lower() for w in official_words]
    user_lower = [w.lower() for w in user_words]

    matcher = SequenceMatcher(None, official_lower, user_lower)
    accuracy = round(matcher.ratio() * 100, 1)

    diff: List[WordDiffItem] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for word in official_words[i1:i2]:
                diff.append(WordDiffItem(word=word, status="correct"))
        elif tag == "replace":
            for word in official_words[i1:i2]:
                diff.append(WordDiffItem(word=word, status="wrong", hint=_guess_hint(word)))
            for word in user_words[j1:j2]:
                diff.append(WordDiffItem(word=word, status="extra"))
        elif tag == "delete":
            for word in official_words[i1:i2]:
                diff.append(WordDiffItem(word=word, status="missing", hint=_guess_hint(word)))
        elif tag == "insert":
            for word in user_words[j1:j2]:
                diff.append(WordDiffItem(word=word, status="extra"))

    return TranslationCheckResponse(
        accuracy_percent=accuracy,
        official_translation=official_text,
        word_diff=diff,
    )


def _record_mistakes(db: Session, user_id: int, word_diff: List[WordDiffItem]) -> None:
    """Upserts a mistake count for every 'wrong' or 'missing' word in
    this attempt. Powers the Weak Words tracker — words the learner
    keeps missing bubble to the top there instead of everything being
    treated the same."""
    missed_words = {item.word.lower() for item in word_diff if item.status in ("wrong", "missing")}
    if not missed_words:
        return

    existing = {
        m.word: m
        for m in db.query(WordMistake).filter(WordMistake.user_id == user_id, WordMistake.word.in_(missed_words)).all()
    }
    for word in missed_words:
        if word in existing:
            existing[word].mistake_count += 1
            existing[word].last_missed_on = utcnow()
        else:
            db.add(WordMistake(user_id=user_id, word=word, mistake_count=1))
    db.commit()


def _to_paragraph_out(paragraph: Paragraph, user: Optional[User], db: Session) -> ParagraphOut:
    is_bookmarked = False
    if user is not None:
        is_bookmarked = (
            db.query(Bookmark)
            .filter(Bookmark.user_id == user.id, Bookmark.paragraph_id == paragraph.id)
            .first()
            is not None
        )
    out = ParagraphOut.model_validate(paragraph)
    out.is_bookmarked = is_bookmarked
    return out


@router.get("", response_model=List[ParagraphSummary])
def list_paragraphs(
    topic: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Paragraph)
    if topic:
        query = query.filter(Paragraph.topic == topic)
    if difficulty:
        query = query.filter(Paragraph.difficulty == difficulty)
    return query.order_by(Paragraph.day_number.asc()).all()


@router.get("/{paragraph_id}", response_model=ParagraphOut)
def get_paragraph(
    paragraph_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    paragraph = db.query(Paragraph).filter(Paragraph.id == paragraph_id).first()
    if not paragraph:
        raise HTTPException(status_code=404, detail="Paragraph not found")
    return _to_paragraph_out(paragraph, current_user, db)


@router.post("/{paragraph_id}/check-translation", response_model=TranslationCheckResponse)
def check_translation(
    paragraph_id: int,
    payload: TranslationCheckRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    paragraph = db.query(Paragraph).filter(Paragraph.id == paragraph_id).first()
    if not paragraph:
        raise HTTPException(status_code=404, detail="Paragraph not found")

    result = _diff_translation(paragraph.english_text, payload.user_translation)

    if current_user is not None:
        _record_mistakes(db, current_user.id, result.word_diff)

    return result


@router.post("/{paragraph_id}/bookmark", status_code=204)
def toggle_bookmark(
    paragraph_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paragraph = db.query(Paragraph).filter(Paragraph.id == paragraph_id).first()
    if not paragraph:
        raise HTTPException(status_code=404, detail="Paragraph not found")

    existing = (
        db.query(Bookmark)
        .filter(Bookmark.user_id == current_user.id, Bookmark.paragraph_id == paragraph_id)
        .first()
    )
    if existing:
        db.delete(existing)
    else:
        db.add(Bookmark(user_id=current_user.id, paragraph_id=paragraph_id))
    db.commit()


@router.get("/bookmarks/mine", response_model=List[ParagraphSummary])
def my_bookmarks(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return (
        db.query(Paragraph)
        .join(Bookmark, Bookmark.paragraph_id == Paragraph.id)
        .filter(Bookmark.user_id == current_user.id)
        .order_by(Paragraph.day_number.asc())
        .all()
    )


@router.post("", response_model=ParagraphOut, status_code=201)
def create_paragraph(
    payload: ParagraphCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
):
    if db.query(Paragraph).filter(Paragraph.day_number == payload.day_number).first():
        raise HTTPException(status_code=400, detail="A paragraph with this day number already exists")

    paragraph = Paragraph(
        topic=payload.topic,
        roman_urdu_text=payload.roman_urdu_text,
        english_text=payload.english_text,
        difficulty=payload.difficulty,
        day_number=payload.day_number,
    )
    db.add(paragraph)
    db.flush()

    for hw in payload.hard_words:
        db.add(HardWord(paragraph_id=paragraph.id, word=hw.word, roman_urdu_meaning=hw.roman_urdu_meaning))

    db.commit()
    db.refresh(paragraph)
    return _to_paragraph_out(paragraph, None, db)
