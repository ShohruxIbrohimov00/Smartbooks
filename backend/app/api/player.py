"""Misol o'yinchisi: bosqichma-bosqich yechish."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.models import User
from app.schemas import AnswerIn, EventOut, HintOut, SessionOut, StepOut
from app.services import tutor

router = APIRouter(prefix="/api", tags=["player"])


def _out(v: tutor.SessionView) -> SessionOut:
    p = v.problem
    step = None
    if v.step is not None:
        step = StepOut(
            id=v.step.id,
            index=v.session.current_step,
            total=len(p.steps),
            prompt=v.step.prompt,
            answer_label=v.step.answer_label,
            answer_kind=v.step.answer_kind,
            choices=v.step.choices,
            visualization=v.step.visualization,
        )
    return SessionOut(
        session_id=v.session.id,
        status=v.session.status,
        problem={"id": p.id, "number": p.number, "page": p.page, "statement": p.statement, "kind": p.kind},
        step=step,
        hint_level=v.state.hint_level if v.state else 0,
        max_hint_level=p.max_hint_level,
        hints=[HintOut(**h) for h in v.hints],
        can_ask_help=v.can_ask_help,
        help_wait_seconds=v.help_wait_seconds,
        event=EventOut(**v.event.__dict__) if v.event else None,
        summary=v.summary,
    )


def _call(fn, *args):
    try:
        return _out(fn(*args))
    except tutor.TutorError as e:
        raise HTTPException(e.status, {"code": e.code, "message": e.message}) from e


@router.post("/problems/{problem_id}/sessions", response_model=SessionOut)
def start(problem_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _call(tutor.start_or_resume, db, user.id, problem_id)


@router.get("/sessions/{session_id}", response_model=SessionOut)
def get_session(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _call(tutor.get_view, db, user.id, session_id)


@router.post("/sessions/{session_id}/answer", response_model=SessionOut)
def answer(session_id: int, data: AnswerIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _call(tutor.submit_answer, db, user.id, session_id, data.answer)


@router.post("/sessions/{session_id}/help", response_model=SessionOut)
def help_(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """"Topa olmadim" tugmasi."""
    return _call(tutor.request_help, db, user.id, session_id)
