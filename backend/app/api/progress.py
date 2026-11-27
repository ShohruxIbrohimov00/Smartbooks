from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.timeutil import local_day_start_utc
from app.models import ProblemSession, StudentSkillMastery, User
from app.services import mastery
from app.services.tutor import reveals_used_today

router = APIRouter(prefix="/api/progress", tags=["progress"])


def build_report(db: Session, user_id: int) -> dict:
    rows = db.execute(
        select(ProblemSession.outcome, func.count(ProblemSession.id))
        .where(ProblemSession.user_id == user_id, ProblemSession.status == "completed")
        .group_by(ProblemSession.outcome)
    ).all()
    outcomes = {"independent": 0, "with_help": 0, "shown": 0}
    for outcome, n in rows:
        if outcome in outcomes:
            outcomes[outcome] = n
    skills = db.scalars(select(StudentSkillMastery).where(StudentSkillMastery.user_id == user_id)).all()
    return {
        "solved": outcomes,
        "started_today": db.scalar(
            select(func.count(ProblemSession.id)).where(
                ProblemSession.user_id == user_id, ProblemSession.started_at >= local_day_start_utc()
            )
        ),
        "reveals_used_today": reveals_used_today(db, user_id),
        "skills": [
            {"code": s.skill.code, "name": s.skill.name, "mastery": round(s.mastery, 2), "evidence": s.evidence}
            for s in sorted(skills, key=lambda s: s.mastery)
        ],
        "weak_spots": mastery.diagnose(db, user_id),
    }


@router.get("/me")
def my_progress(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return build_report(db, user.id)
