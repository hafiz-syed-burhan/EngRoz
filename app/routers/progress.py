"""
routers/progress.py
--------------------
The "brain" of the app: recording practice sessions, maintaining the
streak (including the miss-a-day-doubles-tomorrow rule Burhan uses in
his own study method), computing the numbers shown on the dashboard,
and unlocking badges as milestones are crossed.

Streak rule
-----------
* Practising again on the same calendar day as your last session just
  logs the session; the streak itself does not move.
* Practising exactly one calendar day after your last session extends
  the streak by one and clears any owed minutes.
* Skipping one or more full days breaks the streak back down to 1 (you
  are starting a new streak today) but doubles today's minute goal as
  a catch-up debt, mirroring the "miss a day, double tomorrow" rule.
"""

import datetime as dt
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Badge, HardWord, Paragraph, PracticeLog, Streak, User, UserBadge, WordMistake
from app.schemas import BadgeOut, DashboardStats, LeaderboardEntry, PracticeLogCreate, PracticeLogOut, StreakOut, WeakWordOut
from app.security import get_current_user, get_current_user_optional

router = APIRouter(prefix="/api/progress", tags=["progress"])


def _update_streak_on_practice(db: Session, user: User) -> Streak:
    streak = db.query(Streak).filter(Streak.user_id == user.id).first()
    if streak is None:
        streak = Streak(user_id=user.id, current_streak_days=0, best_streak_days=0, minutes_owed=0.0)
        db.add(streak)
        db.flush()

    today = dt.datetime.utcnow().date()

    if streak.last_practiced_on is None:
        streak.current_streak_days = 1
        streak.minutes_owed = 0.0
    else:
        last_date = streak.last_practiced_on.date()
        gap_days = (today - last_date).days

        if gap_days == 0:
            pass  # already practiced today, streak count doesn't change again
        elif gap_days == 1:
            streak.current_streak_days += 1
            streak.minutes_owed = 0.0
        else:
            # missed at least one full day: streak restarts today, but
            # today's requirement doubles as a catch-up debt
            streak.current_streak_days = 1
            streak.minutes_owed = float(user.daily_goal_minutes)

    streak.best_streak_days = max(streak.best_streak_days, streak.current_streak_days)
    streak.last_practiced_on = dt.datetime.utcnow()
    db.commit()
    db.refresh(streak)
    return streak


def _words_learned_count(db: Session, user: User) -> int:
    paragraph_ids = (
        db.query(PracticeLog.paragraph_id).filter(PracticeLog.user_id == user.id).distinct()
    )
    return db.query(HardWord).filter(HardWord.paragraph_id.in_(paragraph_ids)).count()


def _paragraphs_completed_count(db: Session, user: User) -> int:
    return (
        db.query(PracticeLog.paragraph_id)
        .filter(PracticeLog.user_id == user.id)
        .distinct()
        .count()
    )


def _award_badges(db: Session, user: User, streak: Streak) -> None:
    words_learned = _words_learned_count(db, user)
    paragraphs_done = _paragraphs_completed_count(db, user)

    metric_values = {
        "streak_days": streak.best_streak_days,
        "words_learned": words_learned,
        "paragraphs_done": paragraphs_done,
    }

    already_earned_ids = {
        ub.badge_id for ub in db.query(UserBadge).filter(UserBadge.user_id == user.id).all()
    }

    for badge in db.query(Badge).all():
        if badge.id in already_earned_ids:
            continue
        current_value = metric_values.get(badge.metric, 0)
        if current_value >= badge.threshold:
            db.add(UserBadge(user_id=user.id, badge_id=badge.id))

    db.commit()


@router.post("/log", response_model=PracticeLogOut, status_code=201)
def log_practice(
    payload: PracticeLogCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paragraph = db.query(Paragraph).filter(Paragraph.id == payload.paragraph_id).first()
    if not paragraph:
        raise HTTPException(status_code=404, detail="Paragraph not found")

    log = PracticeLog(
        user_id=current_user.id,
        paragraph_id=payload.paragraph_id,
        mode=payload.mode,
        accuracy_percent=payload.accuracy_percent,
        minutes_spent=payload.minutes_spent,
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    streak = _update_streak_on_practice(db, current_user)
    _award_badges(db, current_user, streak)

    return log


@router.get("/streak", response_model=StreakOut)
def get_streak(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    streak = db.query(Streak).filter(Streak.user_id == current_user.id).first()
    if streak is None:
        streak = Streak(user_id=current_user.id, current_streak_days=0, best_streak_days=0, minutes_owed=0.0)
        db.add(streak)
        db.commit()
        db.refresh(streak)
    return streak


@router.get("/dashboard", response_model=DashboardStats)
def dashboard(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    total_minutes = (
        db.query(func.coalesce(func.sum(PracticeLog.minutes_spent), 0.0))
        .filter(PracticeLog.user_id == current_user.id)
        .scalar()
    )
    average_accuracy = (
        db.query(func.avg(PracticeLog.accuracy_percent))
        .filter(PracticeLog.user_id == current_user.id, PracticeLog.mode == "typing")
        .scalar()
    )

    streak = db.query(Streak).filter(Streak.user_id == current_user.id).first()
    if streak is None:
        streak = Streak(user_id=current_user.id, current_streak_days=0, best_streak_days=0, minutes_owed=0.0)
        db.add(streak)
        db.commit()
        db.refresh(streak)

    # Last 7 calendar days of practice minutes, oldest first, so the
    # frontend can render it directly into a bar chart.
    today = dt.datetime.utcnow().date()
    weekly_minutes: List[float] = []
    for offset in range(6, -1, -1):
        day = today - dt.timedelta(days=offset)
        day_start = dt.datetime.combine(day, dt.time.min)
        day_end = dt.datetime.combine(day, dt.time.max)
        minutes = (
            db.query(func.coalesce(func.sum(PracticeLog.minutes_spent), 0.0))
            .filter(
                PracticeLog.user_id == current_user.id,
                PracticeLog.practiced_on >= day_start,
                PracticeLog.practiced_on <= day_end,
            )
            .scalar()
        )
        weekly_minutes.append(round(minutes or 0.0, 1))

    earned = {
        ub.badge_id: ub.earned_at
        for ub in db.query(UserBadge).filter(UserBadge.user_id == current_user.id).all()
    }
    badges_out = [
        BadgeOut(
            code=b.code,
            title=b.title,
            description=b.description,
            icon=b.icon,
            earned=b.id in earned,
            earned_at=earned.get(b.id),
        )
        for b in db.query(Badge).all()
    ]

    return DashboardStats(
        total_minutes=round(total_minutes or 0.0, 1),
        total_paragraphs_completed=_paragraphs_completed_count(db, current_user),
        total_words_learned=_words_learned_count(db, current_user),
        average_typing_accuracy=round(average_accuracy, 1) if average_accuracy else None,
        streak=StreakOut.model_validate(streak),
        weekly_minutes=weekly_minutes,
        badges=badges_out,
    )


@router.get("/export")
def export_report(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Builds a plain-text progress report the learner can download
    and keep (or attach to a Fiverr portfolio, share with a teacher,
    etc). Returned as a Response with a Content-Disposition header so
    the browser triggers a file download instead of navigating."""
    from fastapi.responses import Response

    stats = dashboard(db=db, current_user=current_user)  # reuse the same aggregation logic
    lines = [
        "EngRoz - Progress Report",
        "=" * 30,
        f"Learner: {current_user.full_name} ({current_user.email})",
        f"Generated: {dt.datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        f"Total minutes practiced : {stats.total_minutes}",
        f"Paragraphs completed    : {stats.total_paragraphs_completed}",
        f"Words learned           : {stats.total_words_learned}",
        f"Average typing accuracy : {stats.average_typing_accuracy or 'N/A'}",
        f"Current streak          : {stats.streak.current_streak_days} day(s)",
        f"Best streak             : {stats.streak.best_streak_days} day(s)",
        "",
        "Badges earned:",
    ]
    earned_badges = [b for b in stats.badges if b.earned]
    if earned_badges:
        for b in earned_badges:
            lines.append(f"  {b.icon}  {b.title} - {b.description}")
    else:
        lines.append("  (none yet - keep practicing!)")

    report_text = "\n".join(lines)
    return Response(
        content=report_text,
        media_type="text/plain",
        headers={"Content-Disposition": "attachment; filename=engroz_progress_report.txt"},
    )


@router.get("/logs", response_model=List[PracticeLogOut])
def my_logs(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return (
        db.query(PracticeLog)
        .filter(PracticeLog.user_id == current_user.id)
        .order_by(PracticeLog.practiced_on.desc())
        .limit(50)
        .all()
    )


@router.get("/weak-words", response_model=List[WeakWordOut])
def weak_words(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Words this learner keeps getting wrong or missing in translate
    practice, worst-first. This is the whole point of the tracker:
    review time goes to what actually trips *this* learner up."""
    return (
        db.query(WordMistake)
        .filter(WordMistake.user_id == current_user.id)
        .order_by(WordMistake.mistake_count.desc(), WordMistake.last_missed_on.desc())
        .limit(30)
        .all()
    )


@router.get("/leaderboard", response_model=List[LeaderboardEntry])
def leaderboard(db: Session = Depends(get_db), current_user: User = Depends(get_current_user_optional)):
    """Top learners by best streak, then total minutes. First names
    only (not full names/emails) to keep this reasonably private for
    a small-group / friends deployment."""
    rows = (
        db.query(User, Streak)
        .join(Streak, Streak.user_id == User.id)
        .order_by(Streak.best_streak_days.desc())
        .limit(20)
        .all()
    )
    entries = []
    for user, streak in rows:
        total_minutes = (
            db.query(func.coalesce(func.sum(PracticeLog.minutes_spent), 0.0))
            .filter(PracticeLog.user_id == user.id)
            .scalar()
        )
        entries.append(
            LeaderboardEntry(
                display_name=user.full_name.split(" ")[0],
                best_streak_days=streak.best_streak_days,
                total_minutes=round(total_minutes or 0.0, 1),
                is_you=(current_user is not None and current_user.id == user.id),
            )
        )
    return entries
