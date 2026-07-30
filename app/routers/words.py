"""
routers/words.py
-----------------
A dedicated glossary view over all hard words across every
paragraph, independent of which paragraph they belong to. This
powers the "Vocabulary" tab where a learner can search everything
they've encountered (or could encounter) without opening each
paragraph one by one.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import HardWord
from app.schemas import HardWordOut

router = APIRouter(prefix="/api/words", tags=["words"])


@router.get("", response_model=List[HardWordOut])
def list_words(
    search: Optional[str] = Query(default=None, min_length=1, max_length=60),
    db: Session = Depends(get_db),
):
    query = db.query(HardWord)
    if search:
        like = f"%{search}%"
        query = query.filter(or_(HardWord.word.ilike(like), HardWord.roman_urdu_meaning.ilike(like)))
    return query.order_by(HardWord.word.asc()).limit(200).all()
