"""
models.py
---------
All persistent entities for EngRoz. Kept in a single module because
the schema is small enough that splitting it across files would only
add import overhead without improving readability.

Tables
------
users           registered learners (and admins)
paragraphs      the daily Roman Urdu / English study passages
hard_words      difficult vocabulary tied to a paragraph
bookmarks       many-to-many: which users saved which paragraphs
practice_logs   one row per completed practice session (typing mode)
streaks         one row per user tracking current/best streak
badges          catalogue of achievement badges
user_badges     many-to-many: which users earned which badges
"""

import datetime as dt

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> dt.datetime:
    """Single source of truth for 'now' so every table stamps time
    the same way, regardless of the host machine's local timezone."""
    return dt.datetime.utcnow()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    daily_goal_minutes = Column(Integer, default=30, nullable=False)
    created_at = Column(DateTime, default=utcnow)

    bookmarks = relationship("Bookmark", back_populates="user", cascade="all, delete-orphan")
    practice_logs = relationship("PracticeLog", back_populates="user", cascade="all, delete-orphan")
    streak = relationship("Streak", back_populates="user", uselist=False, cascade="all, delete-orphan")
    user_badges = relationship("UserBadge", back_populates="user", cascade="all, delete-orphan")


class Paragraph(Base):
    __tablename__ = "paragraphs"

    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String(80), nullable=False, index=True)
    roman_urdu_text = Column(Text, nullable=False)
    english_text = Column(Text, nullable=False)
    difficulty = Column(String(20), default="beginner", nullable=False)  # beginner/intermediate/advanced
    day_number = Column(Integer, nullable=False, unique=True)
    created_at = Column(DateTime, default=utcnow)

    hard_words = relationship("HardWord", back_populates="paragraph", cascade="all, delete-orphan")
    bookmarks = relationship("Bookmark", back_populates="paragraph", cascade="all, delete-orphan")
    practice_logs = relationship("PracticeLog", back_populates="paragraph", cascade="all, delete-orphan")


class HardWord(Base):
    __tablename__ = "hard_words"

    id = Column(Integer, primary_key=True, index=True)
    paragraph_id = Column(Integer, ForeignKey("paragraphs.id"), nullable=False)
    word = Column(String(80), nullable=False)
    roman_urdu_meaning = Column(String(200), nullable=False)

    paragraph = relationship("Paragraph", back_populates="hard_words")


class Bookmark(Base):
    __tablename__ = "bookmarks"
    __table_args__ = (UniqueConstraint("user_id", "paragraph_id", name="uq_user_paragraph_bookmark"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    paragraph_id = Column(Integer, ForeignKey("paragraphs.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="bookmarks")
    paragraph = relationship("Paragraph", back_populates="bookmarks")


class PracticeLog(Base):
    """One row is created every time a learner finishes a typing
    practice session or marks a reading session complete. This is the
    raw data the dashboard aggregates into charts."""

    __tablename__ = "practice_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    paragraph_id = Column(Integer, ForeignKey("paragraphs.id"), nullable=False)
    mode = Column(String(20), nullable=False)  # "reading" or "typing"
    accuracy_percent = Column(Float, nullable=True)  # only set for typing mode
    minutes_spent = Column(Float, nullable=False, default=0.0)
    practiced_on = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="practice_logs")
    paragraph = relationship("Paragraph", back_populates="practice_logs")


class Streak(Base):
    __tablename__ = "streaks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    current_streak_days = Column(Integer, default=0, nullable=False)
    best_streak_days = Column(Integer, default=0, nullable=False)
    minutes_owed = Column(Float, default=0.0, nullable=False)  # "double tomorrow" debt
    last_practiced_on = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="streak")


class Badge(Base):
    """Static catalogue of achievements, seeded once at startup."""

    __tablename__ = "badges"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False)
    title = Column(String(100), nullable=False)
    description = Column(String(255), nullable=False)
    icon = Column(String(10), nullable=False, default="🏅")
    threshold = Column(Integer, nullable=False)  # meaning depends on `metric`
    metric = Column(String(30), nullable=False)  # "streak_days" | "words_learned" | "paragraphs_done"

    user_badges = relationship("UserBadge", back_populates="badge")


class UserBadge(Base):
    __tablename__ = "user_badges"
    __table_args__ = (UniqueConstraint("user_id", "badge_id", name="uq_user_badge"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    badge_id = Column(Integer, ForeignKey("badges.id"), nullable=False)
    earned_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="user_badges")
    badge = relationship("Badge", back_populates="user_badges")


class WordMistake(Base):
    """Tracks words a learner keeps getting wrong or missing in the
    translate-practice exercise. Powers the Weak Words tracker so
    review can focus on what actually trips this learner up, instead
    of everything being treated equally."""

    __tablename__ = "word_mistakes"
    __table_args__ = (UniqueConstraint("user_id", "word", name="uq_user_word_mistake"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    word = Column(String(80), nullable=False)
    mistake_count = Column(Integer, default=1, nullable=False)
    last_missed_on = Column(DateTime, default=utcnow)

    user = relationship("User")
