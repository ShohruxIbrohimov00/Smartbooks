"""Ko'nikma bo'yicha o'zlashtirish va tub sababni topish."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timeutil import utcnow
from app.models import Skill, StepResult, StudentSkillMastery

# Bosqich qanday yechilgani -> ko'nikma uchun ball
RESULT_SCORE = {
    StepResult.INDEPENDENT: 1.0,
    StepResult.HINT1: 0.7,
    StepResult.HINT2: 0.4,
    StepResult.REVEALED: 0.0,
}
WRONG_ATTEMPT_PENALTY = 0.1
MIN_ALPHA = 0.3

WEAK_THRESHOLD = 0.6
MIN_EVIDENCE = 3


def step_score(result: str, wrong_attempts: int) -> float:
    return max(0.0, RESULT_SCORE[result] - WRONG_ATTEMPT_PENALTY * wrong_attempts)


def update_mastery(db: Session, user_id: int, skills: list[Skill], score: float) -> None:
    for skill in skills:
        row = db.scalar(
            select(StudentSkillMastery).where(
                StudentSkillMastery.user_id == user_id, StudentSkillMastery.skill_id == skill.id
            )
        )
        if row is None:
            row = StudentSkillMastery(user_id=user_id, skill_id=skill.id, mastery=0.5, evidence=0)
            db.add(row)
        # Birinchi kuzatuvlar ko'proq og'irlikka ega, keyin silliq o'rtacha
        alpha = max(MIN_ALPHA, 1.0 / (row.evidence + 1))
        row.mastery = row.mastery + alpha * (score - row.mastery)
        row.evidence += 1
        row.updated_at = utcnow()


def penalize_misconception(db: Session, user_id: int, skill: Skill) -> None:
    """Tipik xato aniq bir ko'nikmani ko'rsatsa, o'sha ko'nikmaga 0 ball."""
    update_mastery(db, user_id, [skill], 0.0)


def _is_weak(m: StudentSkillMastery | None) -> bool:
    return m is not None and m.evidence >= MIN_EVIDENCE and m.mastery < WEAK_THRESHOLD


def diagnose(db: Session, user_id: int) -> list[dict]:
    """Kuchsiz ko'nikmalar va ularning tub sababi.

    Kuchsiz ko'nikmadan boshlab "oldin bilish kerak" bog'lanishlari bo'ylab
    pastga tushamiz. Eng pastdagi kuchsiz (yoki hali tekshirilmagan)
    ko'nikmalar tub sabab sifatida qaytariladi.
    """
    rows = db.scalars(select(StudentSkillMastery).where(StudentSkillMastery.user_id == user_id)).all()
    by_skill = {r.skill_id: r for r in rows}

    def roots(skill: Skill, seen: set[int]) -> list[tuple[Skill, str]]:
        found: list[tuple[Skill, str]] = []
        for pre in skill.prerequisites:
            if pre.id in seen:
                continue
            seen.add(pre.id)
            m = by_skill.get(pre.id)
            if _is_weak(m):
                deeper = roots(pre, seen)
                found.extend(deeper or [(pre, "weak")])
            elif m is None or m.evidence < MIN_EVIDENCE:
                found.append((pre, "untested"))
        return found

    result = []
    for r in sorted(rows, key=lambda r: r.mastery):
        if not _is_weak(r):
            continue
        causes = roots(r.skill, {r.skill_id})
        result.append(
            {
                "skill": {"code": r.skill.code, "name": r.skill.name, "grade": r.skill.grade},
                "mastery": round(r.mastery, 2),
                "root_causes": [
                    {"code": s.code, "name": s.name, "grade": s.grade, "status": status} for s, status in causes
                ],
            }
        )
    return result
