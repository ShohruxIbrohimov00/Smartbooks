"""O'qituvchi kontenti uchun qoidalar: tasdiqlash shartlari va 30/70 qoidasi."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Book, Problem, ProblemKind
from app.services.answer_checker import check_answer, is_valid_reference


class ContentError(Exception):
    def __init__(self, message: str, details: list[str] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or []


def problem_issues(problem: Problem) -> list[str]:
    """Misolni o'quvchiga chiqarishdan oldin nima yetishmaydi."""
    issues = []
    if not problem.steps:
        issues.append("Kamida 1 ta bosqich kerak")
    for st in problem.steps:
        tag = f"{st.order}-bosqich"
        if not st.prompt.strip():
            issues.append(f"{tag}: savol matni yo'q")
        if not is_valid_reference(st.correct_answer, st.answer_kind):
            issues.append(f"{tag}: to'g'ri javobni o'qib bo'lmadi ({st.correct_answer!r})")
        if st.answer_kind == "choice" and (not st.choices or st.correct_answer not in st.choices):
            issues.append(f"{tag}: to'g'ri javob variantlar ichida bo'lishi kerak")
        if not (st.hint_direction or "").strip():
            issues.append(f"{tag}: 1-yordam (yo'nalish) yo'q")
        if not (st.hint_formula or "").strip():
            issues.append(f"{tag}: 2-yordam (formula) yo'q")
        if problem.kind == ProblemKind.EXAMPLE and not (st.worked_solution or "").strip():
            issues.append(f"{tag}: namuna misolda 3-yordam (ko'rsatish) majburiy")
        for m in st.misconceptions or []:
            ans = str(m.get("answer", ""))
            if is_valid_reference(ans, st.answer_kind) and check_answer(ans, st.correct_answer, st.answer_kind).correct:
                issues.append(f"{tag}: tipik xato {ans!r} aslida to'g'ri javobga teng")
    if problem.twin_problem_id == problem.id:
        issues.append("Misol o'ziga egizak bo'lolmaydi")
    if problem.twin is not None and problem.twin.book_id != problem.book_id:
        issues.append("Egizak misol shu kitobdan bo'lishi kerak")
    return issues


def example_share(db: Session, book_id: int) -> tuple[int, int]:
    """(namuna misollar soni, jami tasdiqlangan misollar)"""
    base = select(func.count(Problem.id)).where(Problem.book_id == book_id, Problem.status == "approved")
    total = db.scalar(base) or 0
    examples = db.scalar(base.where(Problem.kind == ProblemKind.EXAMPLE)) or 0
    return examples, total


def check_example_ratio(db: Session, book: Book, extra_examples: int = 0, extra_total: int = 0) -> None:
    examples, total = example_share(db, book.id)
    examples += extra_examples
    total += extra_total
    if total and examples / total > book.example_ratio + 1e-9:
        allowed = int(book.example_ratio * total)
        raise ContentError(
            f"Namuna misollar {examples}/{total} ({examples / total:.0%}). "
            f"Ruxsat etilgan: {book.example_ratio:.0%} (hozir ko'pi bilan {allowed} ta).",
        )


def approve_problem(db: Session, problem: Problem, teacher_id: int) -> None:
    issues = problem_issues(problem)
    if issues:
        raise ContentError("Misolni tasdiqlab bo'lmaydi", issues)
    if problem.status != "approved" and problem.book.status == "published":
        is_example = 1 if problem.kind == ProblemKind.EXAMPLE else 0
        check_example_ratio(db, problem.book, extra_examples=is_example, extra_total=1)
    problem.status = "approved"
    problem.approved_by = teacher_id


def publish_book(db: Session, book: Book) -> None:
    examples, total = example_share(db, book.id)
    if total == 0:
        raise ContentError("Kitobda kamida 1 ta tasdiqlangan misol bo'lishi kerak")
    check_example_ratio(db, book)
    book.status = "published"
