"""
schemas.py
----------
Pydantic models that validate incoming request bodies and shape
outgoing JSON responses. Keeping these separate from the SQLAlchemy
models in models.py means the database layer is free to change
internally (extra columns, renamed fields) without silently leaking
into the public API contract.
"""

import datetime as dt
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


# ---------- Auth ----------

class UserCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    daily_goal_minutes: int = Field(default=30, ge=5, le=240)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    is_admin: bool
    daily_goal_minutes: int

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Hard words ----------

class HardWordOut(BaseModel):
    id: int
    word: str
    roman_urdu_meaning: str

    class Config:
        from_attributes = True


class HardWordCreate(BaseModel):
    word: str
    roman_urdu_meaning: str


# ---------- Paragraphs ----------

class ParagraphCreate(BaseModel):
    topic: str
    roman_urdu_text: str
    english_text: str
    difficulty: str = "beginner"
    day_number: int
    hard_words: List[HardWordCreate] = []


class ParagraphOut(BaseModel):
    id: int
    topic: str
    roman_urdu_text: str
    english_text: str
    difficulty: str
    day_number: int
    hard_words: List[HardWordOut] = []
    is_bookmarked: bool = False

    class Config:
        from_attributes = True


class ParagraphSummary(BaseModel):
    """Lightweight version used in list views where the full text
    would be wasted bandwidth."""

    id: int
    topic: str
    difficulty: str
    day_number: int

    class Config:
        from_attributes = True


# ---------- Translate practice ----------

class TranslationCheckRequest(BaseModel):
    user_translation: str = Field(..., min_length=1, max_length=4000)


class WordDiffItem(BaseModel):
    word: str
    status: str  # "correct" | "wrong" | "missing" | "extra"
    hint: Optional[str] = None  # lightweight heuristic guess: "article" | "tense" | "plural" | None


class TranslationCheckResponse(BaseModel):
    accuracy_percent: float
    official_translation: str
    word_diff: List[WordDiffItem]


class PracticeLogCreate(BaseModel):
    paragraph_id: int
    mode: str = Field(..., pattern="^(reading|typing|translate|pronunciation)$")
    accuracy_percent: Optional[float] = Field(default=None, ge=0, le=100)
    minutes_spent: float = Field(..., ge=0.1, le=600)


class PracticeLogOut(BaseModel):
    id: int
    paragraph_id: int
    mode: str
    accuracy_percent: Optional[float]
    minutes_spent: float
    practiced_on: dt.datetime

    class Config:
        from_attributes = True


# ---------- Streak / dashboard ----------

class StreakOut(BaseModel):
    current_streak_days: int
    best_streak_days: int
    minutes_owed: float
    last_practiced_on: Optional[dt.datetime]

    class Config:
        from_attributes = True


class BadgeOut(BaseModel):
    code: str
    title: str
    description: str
    icon: str
    earned: bool
    earned_at: Optional[dt.datetime] = None


class DashboardStats(BaseModel):
    total_minutes: float
    total_paragraphs_completed: int
    total_words_learned: int
    average_typing_accuracy: Optional[float]
    streak: StreakOut
    weekly_minutes: List[float]  # last 7 days, oldest first
    badges: List[BadgeOut]


# ---------- Weak words / leaderboard ----------

class WeakWordOut(BaseModel):
    word: str
    mistake_count: int
    last_missed_on: dt.datetime

    class Config:
        from_attributes = True


class LeaderboardEntry(BaseModel):
    display_name: str
    best_streak_days: int
    total_minutes: float
    is_you: bool = False
