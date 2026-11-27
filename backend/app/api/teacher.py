"""O'qituvchi paneli: kitob, mavzu, misol va bosqichlar konstruktori."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import require_teacher
from app.models import Book, Problem, Role, Skill, SkillPrerequisite, Step, Subject, Topic, User
from app.schemas import (
    BookIn,
    BookOut,
    BookPatch,
    ProblemFullOut,
    ProblemIn,
    ProblemPatch,
    SkillIn,
    SkillOut,
    StepFullOut,
    StepIn,
    StepOrderIn,
    StepPatch,
    TopicIn,
)
from app.services.answer_checker import is_valid_reference
from app.services.content_rules import (
    ContentError,
    approve_problem,
    check_example_ratio,
    example_share,
    problem_issues,
    publish_book,
)

router = APIRouter(prefix="/api/teacher", tags=["teacher"])


def _content_error(e: ContentError) -> HTTPException:
    return HTTPException(422, {"message": e.message, "details": e.details})


def _own_book(db: Session, book_id: int, user: User) -> Book:
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(404, "Kitob topilmadi")
    if user.role != Role.ADMIN and book.created_by != user.id:
        raise HTTPException(403, "Bu kitob sizniki emas")
    return book


def _own_problem(db: Session, problem_id: int, user: User) -> Problem:
    p = db.get(Problem, problem_id)
    if p is None:
        raise HTTPException(404, "Misol topilmadi")
    _own_book(db, p.book_id, user)
    return p


def _skills(db: Session, codes: list[str]) -> list[Skill]:
    skills = db.scalars(select(Skill).where(Skill.code.in_(codes))).all() if codes else []
    missing = set(codes) - {s.code for s in skills}
    if missing:
        raise HTTPException(422, f"Noma'lum ko'nikmalar: {', '.join(sorted(missing))}")
    return list(skills)


def _step_out(s: Step) -> StepFullOut:
    return StepFullOut(
        id=s.id,
        order=s.order,
        prompt=s.prompt,
        answer_label=s.answer_label,
        answer_kind=s.answer_kind,
        correct_answer=s.correct_answer,
        choices=s.choices,
        hint_direction=s.hint_direction,
        hint_formula=s.hint_formula,
        worked_solution=s.worked_solution,
        explanation=s.explanation,
        misconceptions=s.misconceptions or [],
        visualization=s.visualization,
        skill_codes=[k.code for k in s.skills],
    )


def _problem_out(p: Problem) -> ProblemFullOut:
    return ProblemFullOut(
        id=p.id,
        book_id=p.book_id,
        topic_id=p.topic_id,
        number=p.number,
        page=p.page,
        statement=p.statement,
        kind=p.kind,
        twin_problem_id=p.twin_problem_id,
        difficulty=p.difficulty,
        status=p.status,
        steps=[_step_out(s) for s in p.steps],
        issues=problem_issues(p),
    )


def _revalidate_approved(db: Session, p: Problem) -> None:
    """Tasdiqlangan misol tahrirlansa ham qoidalarga mos qolishi shart."""
    db.flush()
    db.refresh(p)
    if p.status != "approved":
        return
    issues = problem_issues(p)
    if issues:
        db.rollback()
        raise HTTPException(422, {"message": "Tasdiqlangan misol qoidalarga mos kelmay qoladi", "details": issues})
    if p.book.status == "published":
        try:
            check_example_ratio(db, p.book)
        except ContentError as e:
            db.rollback()
            raise _content_error(e) from e


# --- Ko'nikmalar ---


@router.get("/skills", response_model=list[SkillOut])
def list_skills(subject_id: int | None = None, db: Session = Depends(get_db), _: User = Depends(require_teacher)):
    q = select(Skill).order_by(Skill.grade, Skill.code)
    if subject_id:
        q = q.where(Skill.subject_id == subject_id)
    return db.scalars(q).all()


@router.post("/skills", response_model=SkillOut, status_code=201)
def create_skill(data: SkillIn, db: Session = Depends(get_db), _: User = Depends(require_teacher)):
    if db.get(Subject, data.subject_id) is None:
        raise HTTPException(422, "Fan topilmadi")
    if db.scalar(select(Skill).where(Skill.code == data.code)):
        raise HTTPException(409, "Bu kod band")
    pres = _skills(db, data.prerequisite_codes)
    skill = Skill(subject_id=data.subject_id, code=data.code, name=data.name, grade=data.grade)
    db.add(skill)
    db.flush()
    for pre in pres:
        db.add(SkillPrerequisite(skill_id=skill.id, prerequisite_id=pre.id))
    db.commit()
    return skill


# --- Kitoblar ---


@router.get("/books")
def my_books(db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    q = select(Book).order_by(Book.id)
    if user.role != Role.ADMIN:
        q = q.where(Book.created_by == user.id)
    out = []
    for b in db.scalars(q).all():
        examples, total = example_share(db, b.id)
        out.append(
            {
                **BookOut.model_validate(b).model_dump(),
                "status": b.status,
                "example_ratio": b.example_ratio,
                "daily_reveal_limit": b.daily_reveal_limit,
                "approved_problems": total,
                "example_problems": examples,
                "draft_problems": sum(1 for p in b.problems if p.status != "approved"),
            }
        )
    return out


@router.post("/books", response_model=BookOut, status_code=201)
def create_book(data: BookIn, db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    if db.get(Subject, data.subject_id) is None:
        raise HTTPException(422, "Fan topilmadi")
    book = Book(**data.model_dump(), created_by=user.id)
    db.add(book)
    db.commit()
    return book


@router.patch("/books/{book_id}", response_model=BookOut)
def update_book(book_id: int, data: BookPatch, db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    book = _own_book(db, book_id, user)
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(book, k, v)
    if book.status == "published" and data.example_ratio is not None:
        try:
            check_example_ratio(db, book)
        except ContentError as e:
            db.rollback()
            raise _content_error(e) from e
    db.commit()
    return book


@router.post("/books/{book_id}/publish")
def publish(book_id: int, db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    book = _own_book(db, book_id, user)
    try:
        publish_book(db, book)
    except ContentError as e:
        raise _content_error(e) from e
    db.commit()
    return {"status": book.status}


@router.post("/books/{book_id}/topics", status_code=201)
def create_topic(book_id: int, data: TopicIn, db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    _own_book(db, book_id, user)
    t = Topic(book_id=book_id, **data.model_dump())
    db.add(t)
    db.commit()
    return {"id": t.id, "title": t.title, "order": t.order}


@router.get("/books/{book_id}/problems", response_model=list[ProblemFullOut])
def book_problems(book_id: int, db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    book = _own_book(db, book_id, user)
    return [_problem_out(p) for p in sorted(book.problems, key=lambda p: p.id)]


# --- Misollar ---


def _check_refs(db: Session, book_id: int, topic_id: int | None, twin_id: int | None, self_id: int | None = None):
    if topic_id is not None:
        t = db.get(Topic, topic_id)
        if t is None or t.book_id != book_id:
            raise HTTPException(422, "Mavzu shu kitobga tegishli emas")
    if twin_id is not None:
        if twin_id == self_id:
            raise HTTPException(422, "Misol o'ziga egizak bo'lolmaydi")
        twin = db.get(Problem, twin_id)
        if twin is None or twin.book_id != book_id:
            raise HTTPException(422, "Egizak misol shu kitobdan bo'lishi kerak")


@router.post("/books/{book_id}/problems", response_model=ProblemFullOut, status_code=201)
def create_problem(book_id: int, data: ProblemIn, db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    _own_book(db, book_id, user)
    _check_refs(db, book_id, data.topic_id, data.twin_problem_id)
    p = Problem(book_id=book_id, **data.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return _problem_out(p)


@router.get("/problems/{problem_id}", response_model=ProblemFullOut)
def get_problem(problem_id: int, db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    return _problem_out(_own_problem(db, problem_id, user))


@router.patch("/problems/{problem_id}", response_model=ProblemFullOut)
def update_problem(
    problem_id: int, data: ProblemPatch, db: Session = Depends(get_db), user: User = Depends(require_teacher)
):
    p = _own_problem(db, problem_id, user)
    patch = data.model_dump(exclude_unset=True)
    _check_refs(db, p.book_id, patch.get("topic_id"), patch.get("twin_problem_id"), self_id=p.id)
    for k, v in patch.items():
        setattr(p, k, v)
    _revalidate_approved(db, p)
    db.commit()
    return _problem_out(p)


@router.post("/problems/{problem_id}/approve", response_model=ProblemFullOut)
def approve(problem_id: int, db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    p = _own_problem(db, problem_id, user)
    try:
        approve_problem(db, p, user.id)
    except ContentError as e:
        raise _content_error(e) from e
    db.commit()
    return _problem_out(p)


@router.post("/problems/{problem_id}/unapprove", response_model=ProblemFullOut)
def unapprove(problem_id: int, db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    p = _own_problem(db, problem_id, user)
    p.status = "draft"
    db.commit()
    return _problem_out(p)


# --- Bosqichlar ---


def _validate_answer(kind: str, answer: str, choices: list[str] | None):
    if not is_valid_reference(answer, kind):
        raise HTTPException(422, f"To'g'ri javobni o'qib bo'lmadi: {answer!r}")
    if kind == "choice" and (not choices or answer not in choices):
        raise HTTPException(422, "To'g'ri javob variantlar ichida bo'lishi kerak")


@router.post("/problems/{problem_id}/steps", response_model=StepFullOut, status_code=201)
def add_step(problem_id: int, data: StepIn, db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    p = _own_problem(db, problem_id, user)
    _validate_answer(data.answer_kind, data.correct_answer, data.choices)
    skills = _skills(db, data.skill_codes)
    fields = data.model_dump(exclude={"skill_codes", "order"})
    fields["misconceptions"] = [m.model_dump() for m in data.misconceptions]
    order = data.order if data.order is not None else (max((s.order for s in p.steps), default=0) + 1)
    step = Step(problem_id=p.id, order=order, **fields)
    step.skills = skills
    p.steps.append(step)
    _revalidate_approved(db, p)
    db.commit()
    return _step_out(step)


@router.patch("/steps/{step_id}", response_model=StepFullOut)
def update_step(step_id: int, data: StepPatch, db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    step = db.get(Step, step_id)
    if step is None:
        raise HTTPException(404, "Bosqich topilmadi")
    p = _own_problem(db, step.problem_id, user)
    patch = data.model_dump(exclude_unset=True)
    codes = patch.pop("skill_codes", None)
    for k, v in patch.items():
        setattr(step, k, v)
    _validate_answer(step.answer_kind, step.correct_answer, step.choices)
    if codes is not None:
        step.skills = _skills(db, codes)
    _revalidate_approved(db, p)
    db.commit()
    return _step_out(step)


@router.delete("/steps/{step_id}", status_code=204)
def delete_step(step_id: int, db: Session = Depends(get_db), user: User = Depends(require_teacher)):
    step = db.get(Step, step_id)
    if step is None:
        raise HTTPException(404, "Bosqich topilmadi")
    p = _own_problem(db, step.problem_id, user)
    p.steps.remove(step)
    _revalidate_approved(db, p)
    db.commit()


@router.put("/problems/{problem_id}/steps/order", response_model=list[StepFullOut])
def reorder_steps(
    problem_id: int, data: StepOrderIn, db: Session = Depends(get_db), user: User = Depends(require_teacher)
):
    p = _own_problem(db, problem_id, user)
    if sorted(data.step_ids) != sorted(s.id for s in p.steps):
        raise HTTPException(422, "Misolning barcha bosqichlari aynan bir martadan berilishi kerak")
    by_id = {s.id: s for s in p.steps}
    for i, sid in enumerate(data.step_ids, start=1):
        by_id[sid].order = i
    db.commit()
    db.refresh(p)
    return [_step_out(s) for s in p.steps]
