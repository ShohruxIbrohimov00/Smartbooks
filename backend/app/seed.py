"""Demo ma'lumotlar: Algebra 9-sinf, "Kvadrat funksiya" mavzusi.

Ishga tushirish:  python -m app.seed
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models import (
    Book,
    ConstructorConfig,
    Problem,
    ProblemKind,
    Role,
    Skill,
    SkillPrerequisite,
    Step,
    Subject,
    Tariff,
    Topic,
    User,
)
from app.services.content_rules import problem_issues, publish_book

MATH_CONFIG = {
    "subject": "mathematics",
    "display_name": "Matematika",
    "component_types": ["text", "formula", "input", "choice", "graph_plot", "geometry_figure"],
    "answer_kinds": ["number", "expression", "set", "choice"],
    "visualization_templates": ["parabola", "linear_function", "triangle"],
}

# (kod, nomi, sinf, [oldin bilish kerak])
SKILLS = [
    ("negative_mult", "Manfiy sonlarni ko'paytirish", 6, []),
    ("sign_rules", "Qavs va ishoralar bilan ishlash", 6, ["negative_mult"]),
    ("squaring_negative", "Manfiy sonni kvadratga oshirish", 7, ["negative_mult"]),
    ("substitute_eval", "Ifodaga son qo'yib hisoblash", 7, ["sign_rules", "squaring_negative"]),
    ("sqrt_basic", "Kvadrat ildiz chiqarish", 8, []),
    ("quad_coefficients", "Kvadrat uchhadda a, b, c ni aniqlash", 8, ["sign_rules"]),
    ("vertex_formula", "Parabola uchi: x₀ = −b / 2a", 9, ["quad_coefficients", "sign_rules"]),
    ("discriminant", "Diskriminant: D = b² − 4ac", 9, ["quad_coefficients", "squaring_negative", "negative_mult"]),
    ("quadratic_roots", "Kvadrat tenglama ildizlari", 9, ["discriminant", "sqrt_basic"]),
    ("parabola_direction", "Parabola tarmoqlari yo'nalishi", 9, ["quad_coefficients"]),
]


def _n(v: int) -> str:
    """Manfiy sonni qavsga oladi: -4 -> (−4)"""
    return f"(−{abs(v)})" if v < 0 else str(v)


def _s(v: int) -> str:
    """Matnda chiroyli minus: -4 -> −4"""
    return f"−{abs(v)}" if v < 0 else str(v)


def _poly(a: int, b: int, c: int) -> str:
    def term(coef: int, var: str, first: bool) -> str:
        if coef == 0:
            return ""
        sign = "−" if coef < 0 else ("" if first else "+")
        mag = abs(coef)
        body = (str(mag) if mag != 1 or not var else "") + var
        return f"{sign}{body}" if first else f" {sign} {body}"

    return "y = " + term(a, "x²", True) + term(b, "x", False) + term(c, "", False)


def quadratic_steps(a: int, b: int, c: int, with_solution: bool) -> list[dict]:
    """y = ax² + bx + c uchun 6 bosqich. Ildizlar butun son bo'lishi kerak."""
    x0 = -b / (2 * a)
    x0s = str(int(x0)) if x0 == int(x0) else f"{-b}/{2 * a}"
    y0 = a * x0 * x0 + b * x0 + c
    y0s = str(int(y0)) if y0 == int(y0) else str(y0)
    d = b * b - 4 * a * c
    r = int(d**0.5)
    x1, x2 = sorted(((-b - r) / (2 * a), (-b + r) / (2 * a)))
    roots = f"{int(x1)}; {int(x2)}"
    direction = "Yuqoriga" if a > 0 else "Pastga"

    def sol(text: str) -> str | None:
        return text if with_solution else None

    return [
        {
            "prompt": f"{_poly(a, b, c)} funksiyada b koeffitsient nechaga teng?",
            "answer_label": "b =",
            "correct_answer": str(b),
            "hint_direction": "Funksiyani y = ax² + bx + c ko'rinishi bilan solishtir. b — x oldidagi son, ishorasi bilan birga.",
            "hint_formula": "x² oldida a, x oldida b, ozod had c. Ishora (+ yoki −) ham songa kiradi.",
            "worked_solution": sol(f"{_poly(a, b, c)} da x oldida {_s(b)} turibdi, demak b = {_s(b)}."),
            "misconceptions": [
                {"answer": str(-b), "feedback": "Ishorani unutding: b ishorasi bilan olinadi.", "skill_code": "quad_coefficients"}
            ],
            "skills": ["quad_coefficients"],
        },
        {
            "prompt": "Parabola uchining abssissasini (x₀) top.",
            "answer_label": "x₀ =",
            "correct_answer": x0s,
            "hint_direction": "Parabola uchi simmetriya o'qida yotadi. Uning x i faqat a va b ga bog'liq.",
            "hint_formula": f"x₀ = −b / (2a). Bu yerda a = {_s(a)}, b = {_s(b)}. Qo'yib hisobla.",
            "worked_solution": sol(f"x₀ = −b / (2a) = −{_n(b)} / (2·{_n(a)}) = {_s(-b)}/{_s(2 * a)} = {_s(int(x0)) if x0 == int(x0) else x0s}"),
            "misconceptions": [
                {"answer": str(b / (2 * a)), "feedback": f"Formuladagi minusni tekshir: −b = −{_n(b)}.", "skill_code": "sign_rules"}
            ]
            if b != 0
            else [],
            "skills": ["vertex_formula", "sign_rules"],
        },
        {
            "prompt": "Parabola uchining ordinatasini (y₀) top.",
            "answer_label": "y₀ =",
            "correct_answer": y0s,
            "hint_direction": "Uchning y i — funksiyaning x₀ nuqtadagi qiymati. Topgan x₀ ni funksiyaga qo'y.",
            "hint_formula": f"y₀ = a·x₀² + b·x₀ + c = {a}·{_n(int(x0))}² + {_n(b)}·{_n(int(x0))} + {_n(c)}",
            "worked_solution": sol(
                f"y₀ = {a}·{_n(int(x0))}² + {_n(b)}·{_n(int(x0))} + {_n(c)} = "
                f"{int(a * x0 * x0)} + {_n(int(b * x0))} + {_n(c)} = {_s(int(y0))}"
            ),
            "misconceptions": [
                {"answer": str(int(a * x0 * x0 - b * x0 + c)), "feedback": "b·x₀ ko'paytmaning ishorasini tekshir.", "skill_code": "negative_mult"}
            ],
            "skills": ["substitute_eval"],
        },
        {
            "prompt": f"Endi y = 0 bo'ladigan nuqtalarni topamiz. Avval diskriminantni hisobla: D = b² − 4ac",
            "answer_label": "D =",
            "correct_answer": str(d),
            "hint_direction": "Diskriminant tenglamaning nechta ildizi borligini ko'rsatadi. Unga a, b, c kerak.",
            "hint_formula": f"D = b² − 4ac = {_n(b)}² − 4·{_n(a)}·{_n(c)}",
            "worked_solution": sol(f"D = {_n(b)}² − 4·{_n(a)}·{_n(c)} = {b * b} − {_n(4 * a * c)} = {_s(d)}"),
            "misconceptions": [
                {"answer": str(-b * b - 4 * a * c), "feedback": f"{_n(b)}² ni tekshir: manfiy sonning kvadrati musbat.", "skill_code": "squaring_negative"},
                {"answer": str(b * b + 4 * a * c), "feedback": "−4ac dagi ishorani tekshir.", "skill_code": "negative_mult"},
            ],
            "skills": ["discriminant"],
        },
        {
            "prompt": "Funksiyaning nollarini (x₁ va x₂) top. Javobni nuqtali vergul bilan yoz: masalan 1; 3",
            "answer_label": "x₁; x₂ =",
            "answer_kind": "set",
            "correct_answer": roots,
            "hint_direction": "D > 0 bo'lsa ikkita ildiz bor. Ular uch formula bilan topiladi: biri √D ni qo'shib, biri ayirib.",
            "hint_formula": f"x = (−b ± √D) / (2a) = (−{_n(b)} ± √{d}) / (2·{_n(a)})",
            "worked_solution": sol(
                f"√D = √{d} = {r}. x₁ = ({_s(-b)} − {r}) / {_n(2 * a)} = {_s(int((-b - r) / (2 * a)))}, "
                f"x₂ = ({_s(-b)} + {r}) / {_n(2 * a)} = {_s(int((-b + r) / (2 * a)))}"
            ),
            "misconceptions": [
                {"answer": f"{int(-x1)}; {int(-x2)}", "feedback": "−b ni tekshir: ishora teskari chiqdi.", "skill_code": "sign_rules"}
            ],
            "skills": ["quadratic_roots"],
        },
        {
            "prompt": "Parabola tarmoqlari qayerga yo'nalgan?",
            "answer_kind": "choice",
            "choices": ["Yuqoriga", "Pastga"],
            "correct_answer": direction,
            "hint_direction": "Tarmoqlar yo'nalishini faqat bitta koeffitsient belgilaydi.",
            "hint_formula": "a > 0 bo'lsa yuqoriga, a < 0 bo'lsa pastga.",
            "worked_solution": sol(f"a = {a} {'> 0' if a > 0 else '< 0'}, demak tarmoqlar {direction.lower()} yo'nalgan."),
            "explanation": f"Parabola uchi ({_s(int(x0)) if x0 == int(x0) else x0s}; {_s(int(y0))}), "
            f"nollari {_s(int(x1))} va {_s(int(x2))}.",
            "visualization": {"template": "parabola", "params": {"a": a, "b": b, "c": c}},
            "skills": ["parabola_direction"],
        },
    ]


def _add_problem(db: Session, book: Book, topic: Topic, number: str, page: int, coeffs, kind: str, skills) -> Problem:
    a, b, c = coeffs
    p = Problem(
        book_id=book.id,
        topic_id=topic.id,
        number=number,
        page=page,
        statement=f"{_poly(a, b, c)} funksiya grafigini tahlil qiling: uchini, nollarini va tarmoqlar yo'nalishini toping.",
        kind=kind,
        status="approved",
    )
    db.add(p)
    db.flush()
    for i, s in enumerate(quadratic_steps(a, b, c, with_solution=kind == ProblemKind.EXAMPLE), start=1):
        step = Step(
            problem_id=p.id,
            order=i,
            prompt=s["prompt"],
            answer_label=s.get("answer_label"),
            answer_kind=s.get("answer_kind", "number"),
            correct_answer=s["correct_answer"],
            choices=s.get("choices"),
            hint_direction=s["hint_direction"],
            hint_formula=s["hint_formula"],
            worked_solution=s.get("worked_solution"),
            explanation=s.get("explanation"),
            misconceptions=s.get("misconceptions", []),
            visualization=s.get("visualization"),
        )
        step.skills = [skills[code] for code in s["skills"]]
        db.add(step)
    return p


def seed(db: Session) -> None:
    if db.scalar(select(Subject).where(Subject.code == "mathematics")):
        print("Seed allaqachon bajarilgan")
        return

    users = {
        "admin": User(phone="998900000001", full_name="Admin", password_hash=hash_password("admin123"), role=Role.ADMIN),
        "teacher": User(phone="998900000002", full_name="O'qituvchi", password_hash=hash_password("teacher123"), role=Role.TEACHER),
        "student": User(phone="998900000003", full_name="Aziz", password_hash=hash_password("student123"), role=Role.STUDENT, grade=9),
    }
    db.add_all(users.values())

    math = Subject(code="mathematics", name="Matematika")
    db.add(math)
    db.flush()
    db.add(ConstructorConfig(subject_id=math.id, config=MATH_CONFIG))

    skills: dict[str, Skill] = {}
    for code, name, grade, _ in SKILLS:
        skills[code] = Skill(subject_id=math.id, code=code, name=name, grade=grade)
        db.add(skills[code])
    db.flush()
    for code, _, _, pres in SKILLS:
        for pre in pres:
            db.add(SkillPrerequisite(skill_id=skills[code].id, prerequisite_id=skills[pre].id))

    db.add_all(
        [
            Tariff(code="premium", name="Premium", price_monthly=20000, daily_problem_limit=None, max_children=1),
            Tariff(code="family", name="Oila", price_monthly=35000, daily_problem_limit=None, max_children=3),
        ]
    )

    book = Book(
        subject_id=math.id,
        title="Algebra 9-sinf (demo)",
        author="SmartBooks",
        grade=9,
        display_mode="digital",
        created_by=users["teacher"].id,
    )
    db.add(book)
    db.flush()
    topic = Topic(
        book_id=book.id,
        order=1,
        title="Kvadrat funksiya",
        theory=(
            "y = ax² + bx + c (a ≠ 0) funksiyaning grafigi — parabola.\n"
            "• a > 0 bo'lsa tarmoqlar yuqoriga, a < 0 bo'lsa pastga.\n"
            "• Uchi: x₀ = −b / (2a), y₀ = y(x₀).\n"
            "• Nollari: D = b² − 4ac, x = (−b ± √D) / (2a)."
        ),
    )
    db.add(topic)
    db.flush()

    p45 = _add_problem(db, book, topic, "45", 23, (1, -4, 3), ProblemKind.EXAMPLE, skills)
    p46 = _add_problem(db, book, topic, "46", 23, (-1, 2, 3), ProblemKind.INDEPENDENT, skills)
    p47 = _add_problem(db, book, topic, "47", 23, (1, -6, 5), ProblemKind.INDEPENDENT, skills)
    p48 = _add_problem(db, book, topic, "48", 24, (2, -8, 6), ProblemKind.INDEPENDENT, skills)
    p45.twin_problem_id = p47.id
    p46.twin_problem_id = p48.id
    db.flush()

    for p in (p45, p46, p47, p48):
        db.refresh(p)
        issues = problem_issues(p)
        if issues:
            raise RuntimeError(f"{p.number}-misol: {issues}")
    publish_book(db, book)
    db.commit()
    print("Seed tayyor: 3 foydalanuvchi, 10 ko'nikma, 1 kitob, 4 misol")


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)


if __name__ == "__main__":
    main()
