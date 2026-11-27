"""Yordam zinapoyasi: tizim o'quvchi o'rniga yechmaydi.

Qoidalar:
* Har bosqichda o'quvchining o'z javobi talab qilinadi.
* "Topa olmadim" -> yordam bir daraja oshadi:
    1 = yo'nalish, 2 = formula, 3 = ko'rsatish (faqat namuna misollarda).
* "Topa olmadim" darhol ishlamaydi: kamida 1 marta javob yozish yoki
  `help_min_seconds` soniya o'ylash kerak.
* Xato javob yordamni avtomatik 1 darajaga oshiradi (lekin hech qachon
  3-darajaga emas; ko'rsatish faqat o'quvchi so'raganda).
* 3-yordam kunlik limitga ega (kitob sozlamasi).
* Misol tugagach egizak misol taklif qilinadi.
"""

from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.timeutil import as_utc, local_day_start_utc, local_today, utcnow
from app.models import (
    Attempt,
    Problem,
    ProblemKind,
    ProblemSession,
    Skill,
    Step,
    StepResult,
    StepState,
    Subscription,
)
from app.services import mastery
from app.services.answer_checker import check_answer

AUTO_ESCALATE_MAX = 2


class TutorError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


@dataclass
class Event:
    """Oxirgi harakat natijasi (ekranda ko'rsatish uchun)."""

    type: str  # correct | wrong | invalid | help | revealed
    message: str | None = None
    explanation: str | None = None
    revealed_answer: str | None = None
    worked_solution: str | None = None


@dataclass
class SessionView:
    session: ProblemSession
    problem: Problem
    step: Step | None
    state: StepState | None
    event: Event | None = None
    hints: list[dict] = field(default_factory=list)
    can_ask_help: bool = False
    help_wait_seconds: int = 0
    summary: dict | None = None


# --- Yordamchi funksiyalar ----------------------------------------------------


def has_active_subscription(db: Session, user_id: int) -> bool:
    today = local_today()
    return (
        db.scalar(
            select(func.count(Subscription.id)).where(
                Subscription.user_id == user_id,
                Subscription.status == "active",
                Subscription.start_date <= today,
                Subscription.end_date >= today,
            )
        )
        or 0
    ) > 0


def _sessions_started_today(db: Session, user_id: int) -> int:
    return (
        db.scalar(
            select(func.count(ProblemSession.id)).where(
                ProblemSession.user_id == user_id, ProblemSession.started_at >= local_day_start_utc()
            )
        )
        or 0
    )


def reveals_used_today(db: Session, user_id: int) -> int:
    return (
        db.scalar(
            select(func.count(StepState.id))
            .join(ProblemSession, StepState.session_id == ProblemSession.id)
            .where(
                ProblemSession.user_id == user_id,
                StepState.result == StepResult.REVEALED,
                StepState.resolved_at >= local_day_start_utc(),
            )
        )
        or 0
    )


def _state_for(db: Session, session: ProblemSession, step: Step) -> StepState:
    st = next((s for s in session.step_states if s.step_id == step.id), None)
    if st is None:
        st = StepState(step_id=step.id, shown_at=utcnow())
        session.step_states.append(st)
        db.flush()
    return st


def _help_wait(state: StepState) -> int:
    """Necha soniya kutish kerak (0 = hozir so'rash mumkin)."""
    if state.attempts_since_help > 0:
        return 0
    since = as_utc(state.last_help_at or state.shown_at)
    elapsed = (utcnow() - since).total_seconds()
    return max(0, int(get_settings().help_min_seconds - elapsed + 0.999))


def _hints(step: Step, level: int) -> list[dict]:
    out = []
    if level >= 1:
        out.append({"level": 1, "title": "Yo'nalish", "text": step.hint_direction})
    if level >= 2:
        out.append({"level": 2, "title": "Formula", "text": step.hint_formula})
    return out


def _view(db: Session, session: ProblemSession, event: Event | None = None) -> SessionView:
    problem = session.problem
    if session.status != "completed" and session.current_step >= len(problem.steps):
        # O'qituvchi bosqichlarni qisqartirgan bo'lsa
        session.status = "completed"
        session.completed_at = utcnow()
        session.outcome = session.outcome or "with_help"
    if session.status == "completed":
        return SessionView(session, problem, None, None, event=event, summary=_summary(db, session))
    step = problem.steps[session.current_step]
    state = _state_for(db, session, step)
    wait = _help_wait(state)
    return SessionView(
        session,
        problem,
        step,
        state,
        event=event,
        hints=_hints(step, state.hint_level),
        can_ask_help=state.hint_level < problem.max_hint_level and wait == 0,
        help_wait_seconds=wait if state.hint_level < problem.max_hint_level else 0,
    )


def _summary(db: Session, session: ProblemSession) -> dict:
    counts = {StepResult.INDEPENDENT: 0, StepResult.HINT1: 0, StepResult.HINT2: 0, StepResult.REVEALED: 0}
    for st in session.step_states:
        if st.result:
            counts[st.result] += 1
    twin = session.problem.twin
    twin_info = None
    if twin is not None and twin.status == "approved":
        twin_info = {"id": twin.id, "number": twin.number, "page": twin.page}
    return {
        "outcome": session.outcome,
        "independent": counts[StepResult.INDEPENDENT],
        "with_hint": counts[StepResult.HINT1] + counts[StepResult.HINT2],
        "revealed": counts[StepResult.REVEALED],
        "twin_problem": twin_info,
        # Yakunda ko'rsatiladigan grafik (masalan, parabola)
        "visualization": next((s.visualization for s in reversed(session.problem.steps) if s.visualization), None),
    }


def _resolve_step(db: Session, session: ProblemSession, state: StepState, result: str) -> None:
    state.result = result
    state.resolved_at = utcnow()
    step = session.problem.steps[session.current_step]
    mastery.update_mastery(db, session.user_id, list(step.skills), mastery.step_score(result, state.wrong_attempts))

    session.current_step += 1
    if session.current_step >= len(session.problem.steps):
        session.status = "completed"
        session.completed_at = utcnow()
        results = [s.result for s in session.step_states]
        if StepResult.REVEALED in results:
            session.outcome = "shown"
        elif all(r == StepResult.INDEPENDENT for r in results):
            session.outcome = "independent"
        else:
            session.outcome = "with_help"


def _get_session(db: Session, session_id: int, user_id: int) -> ProblemSession:
    session = db.get(ProblemSession, session_id)
    if session is None or session.user_id != user_id:
        raise TutorError("not_found", "Sessiya topilmadi", 404)
    return session


# --- Asosiy amallar -----------------------------------------------------------


def start_or_resume(db: Session, user_id: int, problem_id: int) -> SessionView:
    problem = db.get(Problem, problem_id)
    if problem is None or problem.status != "approved" or problem.book.status != "published":
        raise TutorError("not_found", "Misol topilmadi", 404)
    if not problem.steps:
        raise TutorError("no_steps", "Bu misolda hali bosqichlar yo'q", 409)

    existing = db.scalar(
        select(ProblemSession).where(
            ProblemSession.user_id == user_id,
            ProblemSession.problem_id == problem_id,
            ProblemSession.status == "in_progress",
        )
    )
    if existing is not None:
        return _view(db, existing)

    if not has_active_subscription(db, user_id):
        limit = get_settings().free_daily_problems
        if _sessions_started_today(db, user_id) >= limit:
            raise TutorError(
                "subscription_required",
                f"Bepul tarifda kuniga {limit} ta misol. Davom etish uchun obuna bo'ling.",
                402,
            )

    session = ProblemSession(user_id=user_id, problem_id=problem_id, started_at=utcnow())
    db.add(session)
    db.flush()
    view = _view(db, session)
    db.commit()
    return view


def get_view(db: Session, user_id: int, session_id: int) -> SessionView:
    view = _view(db, _get_session(db, session_id, user_id))
    db.commit()
    return view


def submit_answer(db: Session, user_id: int, session_id: int, answer: str) -> SessionView:
    session = _get_session(db, session_id, user_id)
    if session.status == "completed":
        raise TutorError("completed", "Misol allaqachon yechilgan", 409)
    step = session.problem.steps[session.current_step]
    state = _state_for(db, session, step)

    res = check_answer(answer, step.correct_answer, step.answer_kind)
    if not res.valid:
        # Tushunarsiz javob xato deb hisoblanmaydi
        return _view(db, session, Event("invalid", "Javobni tushunmadim. Masalan: 2, -3/4, 2√3 yoki 1; 3"))

    misconception = None
    if not res.correct:
        for m in step.misconceptions or []:
            if check_answer(answer, str(m.get("answer", "")), step.answer_kind).correct:
                misconception = m
                break

    db.add(
        Attempt(
            session_id=session.id,
            step_id=step.id,
            user_id=user_id,
            answer=answer[:200],
            is_correct=res.correct,
            hint_level=state.hint_level,
            misconception_skill=(misconception or {}).get("skill_code"),
        )
    )

    if res.correct:
        result = StepResult.INDEPENDENT if state.hint_level == 0 else f"hint{state.hint_level}"
        _resolve_step(db, session, state, result)
        event = Event("correct", "To'g'ri! 🎉", explanation=step.explanation)
    else:
        state.wrong_attempts += 1
        state.attempts_since_help += 1
        if misconception and misconception.get("skill_code"):
            skill = db.scalar(select(Skill).where(Skill.code == misconception["skill_code"]))
            if skill is not None:
                mastery.penalize_misconception(db, user_id, skill)
        # Xato javob yordamni biroz kuchaytiradi (lekin ko'rsatishgacha emas)
        if state.hint_level < min(AUTO_ESCALATE_MAX, session.problem.max_hint_level):
            state.hint_level += 1
            state.last_help_at = utcnow()
            state.attempts_since_help = 0
        message = (misconception or {}).get("feedback") or "Hali emas. Yordamni o'qib, yana urinib ko'r."
        event = Event("wrong", message)

    db.flush()
    view = _view(db, session, event)
    db.commit()
    return view


def request_help(db: Session, user_id: int, session_id: int) -> SessionView:
    """"Topa olmadim" tugmasi."""
    session = _get_session(db, session_id, user_id)
    if session.status == "completed":
        raise TutorError("completed", "Misol allaqachon yechilgan", 409)
    problem = session.problem
    step = problem.steps[session.current_step]
    state = _state_for(db, session, step)

    if state.hint_level >= problem.max_hint_level:
        msg = (
            "Bu mustaqil misol: javobni o'zing topishing kerak. Yordamlarni qayta o'qib, yana urinib ko'r."
            if problem.kind == ProblemKind.INDEPENDENT
            else "Barcha yordamlar ko'rsatilgan."
        )
        raise TutorError("no_more_help", msg, 409)

    wait = _help_wait(state)
    if wait > 0:
        raise TutorError("try_first", f"Avval o'zing urinib ko'r: javob yoz yoki yana {wait} soniya o'yla.", 429)

    if state.hint_level + 1 == 3:
        limit = problem.book.daily_reveal_limit
        if reveals_used_today(db, user_id) >= limit:
            raise TutorError(
                "reveal_limit",
                f"Bugun {limit} marta to'liq ko'rsatish ishlatildi. 2-yordam bilan o'zing urinib ko'r.",
                429,
            )
        state.hint_level = 3
        state.last_help_at = utcnow()
        event = Event(
            "revealed",
            "Mana qanday ishlanadi. Diqqat bilan o'qi, keyingi bosqichni o'zing qilasan.",
            revealed_answer=step.correct_answer,
            worked_solution=step.worked_solution,
        )
        _resolve_step(db, session, state, StepResult.REVEALED)
    else:
        state.hint_level += 1
        state.last_help_at = utcnow()
        state.attempts_since_help = 0
        event = Event("help", None)

    db.flush()
    view = _view(db, session, event)
    db.commit()
    return view
