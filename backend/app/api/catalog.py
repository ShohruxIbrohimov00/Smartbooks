"""O'quvchi uchun: fanlar, kitoblar, misollar ro'yxati."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.models import Book, ConstructorConfig, Problem, ProblemSession, Subject, User
from app.schemas import BookDetailOut, BookOut, ProblemListItem, SubjectOut, TopicOut

router = APIRouter(prefix="/api", tags=["catalog"])


@router.get("/subjects", response_model=list[SubjectOut])
def subjects(db: Session = Depends(get_db)):
    return db.scalars(select(Subject).order_by(Subject.id)).all()


@router.get("/subjects/{subject_id}/config")
def subject_config(subject_id: int, db: Session = Depends(get_db)):
    cfg = db.scalar(select(ConstructorConfig).where(ConstructorConfig.subject_id == subject_id))
    if cfg is None:
        raise HTTPException(404, "Konstruktor sozlamasi topilmadi")
    return cfg.config


@router.get("/books", response_model=list[BookOut])
def books(subject_id: int | None = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    q = select(Book).where(Book.status == "published").order_by(Book.grade, Book.title)
    if subject_id:
        q = q.where(Book.subject_id == subject_id)
    return db.scalars(q).all()


def _my_statuses(db: Session, user_id: int, problem_ids: list[int]) -> dict[int, str]:
    """Har bir misol uchun eng yaxshi natija."""
    rank = {"in_progress": 0, "shown": 1, "with_help": 2, "independent": 3}
    out: dict[int, str] = {}
    if not problem_ids:
        return out
    rows = db.execute(
        select(ProblemSession.problem_id, ProblemSession.status, ProblemSession.outcome).where(
            ProblemSession.user_id == user_id, ProblemSession.problem_id.in_(problem_ids)
        )
    ).all()
    for pid, st, outcome in rows:
        value = outcome if st == "completed" and outcome else "in_progress"
        if pid not in out or rank[value] > rank[out[pid]]:
            out[pid] = value
    return out


@router.get("/books/{book_id}", response_model=BookDetailOut)
def book_detail(book_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    book = db.get(Book, book_id)
    if book is None or book.status != "published":
        raise HTTPException(404, "Kitob topilmadi")
    problems = db.scalars(
        select(Problem).where(Problem.book_id == book_id, Problem.status == "approved").order_by(Problem.id)
    ).all()
    statuses = _my_statuses(db, user.id, [p.id for p in problems])

    def item(p: Problem) -> ProblemListItem:
        return ProblemListItem(
            id=p.id,
            number=p.number,
            page=p.page,
            kind=p.kind,
            difficulty=p.difficulty,
            my_status=statuses.get(p.id, "not_started"),
        )

    topics = [
        TopicOut(
            id=t.id,
            order=t.order,
            title=t.title,
            theory=t.theory,
            problems=[item(p) for p in problems if p.topic_id == t.id],
        )
        for t in book.topics
    ]
    return BookDetailOut(
        **BookOut.model_validate(book).model_dump(),
        pdf_url=book.pdf_url if book.display_mode == "pdf" else None,
        topics=topics,
        other_problems=[item(p) for p in problems if p.topic_id is None],
    )


@router.get("/problems/{problem_id}")
def problem_detail(problem_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    p = db.get(Problem, problem_id)
    if p is None or p.status != "approved" or p.book.status != "published":
        raise HTTPException(404, "Misol topilmadi")
    # To'g'ri javoblar va yordamlar bu yerda qaytarilmaydi
    return {
        "id": p.id,
        "book_id": p.book_id,
        "number": p.number,
        "page": p.page,
        "statement": p.statement,
        "kind": p.kind,
        "steps_count": len(p.steps),
        "max_hint_level": p.max_hint_level,
    }
