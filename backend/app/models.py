"""SmartBooks ma'lumotlar modeli.

Asosiy g'oya: misol (Problem) -> bosqichlar (Step). Har bir bosqichda
3 darajali yordam bor (yo'nalish, formula, ko'rsatish) va u ko'nikmalarga
(Skill) bog'langan. O'quvchining har bir javobi (Attempt) saqlanadi va
ko'nikma bo'yicha o'zlashtirish (StudentSkillMastery) hisoblanadi.
"""

from datetime import date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.core.timeutil import utcnow


class Role:
    STUDENT = "student"
    TEACHER = "teacher"
    PARENT = "parent"
    ADMIN = "admin"
    ALL = (STUDENT, TEACHER, PARENT, ADMIN)


class ProblemKind:
    EXAMPLE = "example"  # namuna: 3-yordam (to'liq ko'rsatish) bor
    INDEPENDENT = "independent"  # mustaqil: faqat 1- va 2-yordam
    ALL = (EXAMPLE, INDEPENDENT)


class StepResult:
    INDEPENDENT = "independent"
    HINT1 = "hint1"
    HINT2 = "hint2"
    REVEALED = "revealed"


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


# --- Foydalanuvchilar -------------------------------------------------------


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    phone: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(20), default=Role.STUDENT)
    grade: Mapped[int | None] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class ParentLink(TimestampMixin, Base):
    """Ota-ona <-> bola. Telegram hisobotlari shu orqali yuboriladi."""

    __tablename__ = "parent_links"
    __table_args__ = (UniqueConstraint("parent_id", "student_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    student_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    telegram_chat_id: Mapped[str | None] = mapped_column(String(40))


# --- Fanlar va konstruktor ---------------------------------------------------


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(80))

    config: Mapped["ConstructorConfig | None"] = relationship(back_populates="subject", uselist=False)


class ConstructorConfig(Base):
    """Fan-agnostik konstruktor: yangi fan = yangi config, kod o'zgarmaydi."""

    __tablename__ = "constructor_configs"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), unique=True)
    config: Mapped[dict] = mapped_column(JSON, default=dict)

    subject: Mapped[Subject] = relationship(back_populates="config")


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"))
    code: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    grade: Mapped[int | None] = mapped_column(Integer)

    prerequisites: Mapped[list["Skill"]] = relationship(
        secondary="skill_prerequisites",
        primaryjoin="Skill.id == SkillPrerequisite.skill_id",
        secondaryjoin="Skill.id == SkillPrerequisite.prerequisite_id",
    )


class SkillPrerequisite(Base):
    """skill_id ni bilish uchun avval prerequisite_id ni bilish kerak."""

    __tablename__ = "skill_prerequisites"

    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)
    prerequisite_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)


# --- Kitoblar va misollar -----------------------------------------------------


class Book(TimestampMixin, Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id"))
    title: Mapped[str] = mapped_column(String(200))
    author: Mapped[str | None] = mapped_column(String(200))
    grade: Mapped[int | None] = mapped_column(Integer)
    # "digital": PDF ko'rsatilmaydi (huquq yo'q), "pdf": huquqi olingan
    display_mode: Mapped[str] = mapped_column(String(20), default="digital")
    pdf_url: Mapped[str | None] = mapped_column(String(500))
    cover_url: Mapped[str | None] = mapped_column(String(500))
    # 30/70 qoidasi va 3-yordam limiti: kitob bo'yicha sozlanadi
    example_ratio: Mapped[float] = mapped_column(Float, default=0.3)
    daily_reveal_limit: Mapped[int] = mapped_column(Integer, default=5)
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft | published
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    topics: Mapped[list["Topic"]] = relationship(back_populates="book", order_by="Topic.order")
    problems: Mapped[list["Problem"]] = relationship(back_populates="book")


class Topic(Base):
    """Bob/mavzu. Raqamli kitob ko'rinishida qisqa nazariya shu yerda."""

    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"))
    order: Mapped[int] = mapped_column(Integer, default=0)
    title: Mapped[str] = mapped_column(String(200))
    theory: Mapped[str | None] = mapped_column(Text)

    book: Mapped[Book] = relationship(back_populates="topics")
    problems: Mapped[list["Problem"]] = relationship(back_populates="topic")


class Problem(TimestampMixin, Base):
    __tablename__ = "problems"

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"), index=True)
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="SET NULL"))
    number: Mapped[str] = mapped_column(String(20))  # kitobdagi raqam: "45", "3.12"
    page: Mapped[int | None] = mapped_column(Integer)
    statement: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(String(20), default=ProblemKind.INDEPENDENT)
    # Yechib bo'lgach "endi o'zing ishla" deb beriladigan egizak misol
    twin_problem_id: Mapped[int | None] = mapped_column(ForeignKey("problems.id", ondelete="SET NULL"))
    difficulty: Mapped[int] = mapped_column(Integer, default=2)  # 1..5
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft | approved
    approved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    # PDF kitobda misol joylashgan to'rtburchak (sahifadagi bosish uchun)
    bbox: Mapped[dict | None] = mapped_column(JSON)

    book: Mapped[Book] = relationship(back_populates="problems")
    topic: Mapped[Topic | None] = relationship(back_populates="problems")
    steps: Mapped[list["Step"]] = relationship(
        back_populates="problem", order_by="Step.order", cascade="all, delete-orphan"
    )
    twin: Mapped["Problem | None"] = relationship(remote_side=[id])

    @property
    def max_hint_level(self) -> int:
        return 3 if self.kind == ProblemKind.EXAMPLE else 2


class Step(Base):
    __tablename__ = "steps"

    id: Mapped[int] = mapped_column(primary_key=True)
    problem_id: Mapped[int] = mapped_column(ForeignKey("problems.id", ondelete="CASCADE"), index=True)
    order: Mapped[int] = mapped_column(Integer)
    prompt: Mapped[str] = mapped_column(Text)  # "Parabola uchining x ini top"
    answer_label: Mapped[str | None] = mapped_column(String(40))  # "x₀ ="
    # number | expression | set | choice
    answer_kind: Mapped[str] = mapped_column(String(20), default="number")
    correct_answer: Mapped[str] = mapped_column(String(200))
    choices: Mapped[list | None] = mapped_column(JSON)
    hint_direction: Mapped[str] = mapped_column(Text)  # 1-yordam: nima qilish kerak
    hint_formula: Mapped[str] = mapped_column(Text)  # 2-yordam: formula
    worked_solution: Mapped[str | None] = mapped_column(Text)  # 3-yordam: ko'rsatish
    explanation: Mapped[str | None] = mapped_column(Text)  # to'g'ri javobdan keyin
    # [{"answer": "-2", "feedback": "Ishorani tekshir", "skill_code": "sign_rules"}]
    misconceptions: Mapped[list] = mapped_column(JSON, default=list)
    visualization: Mapped[dict | None] = mapped_column(JSON)  # {"template": "parabola", "params": {...}}

    problem: Mapped[Problem] = relationship(back_populates="steps")
    skills: Mapped[list[Skill]] = relationship(secondary="step_skills")


class StepSkill(Base):
    __tablename__ = "step_skills"

    step_id: Mapped[int] = mapped_column(ForeignKey("steps.id", ondelete="CASCADE"), primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True)


# --- O'quvchi jarayoni --------------------------------------------------------


class ProblemSession(Base):
    """O'quvchi bitta misolni yechish jarayoni."""

    __tablename__ = "problem_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    problem_id: Mapped[int] = mapped_column(ForeignKey("problems.id", ondelete="CASCADE"), index=True)
    current_step: Mapped[int] = mapped_column(Integer, default=0)  # steps ro'yxatidagi indeks
    status: Mapped[str] = mapped_column(String(20), default="in_progress")  # in_progress | completed
    # independent | with_help | shown  (ota-ona hisoboti uchun)
    outcome: Mapped[str | None] = mapped_column(String(20))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    problem: Mapped[Problem] = relationship()
    step_states: Mapped[list["StepState"]] = relationship(back_populates="session", cascade="all, delete-orphan")


class StepState(Base):
    __tablename__ = "step_states"
    __table_args__ = (UniqueConstraint("session_id", "step_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("problem_sessions.id", ondelete="CASCADE"), index=True)
    step_id: Mapped[int] = mapped_column(ForeignKey("steps.id", ondelete="CASCADE"))
    hint_level: Mapped[int] = mapped_column(Integer, default=0)  # 0..3
    wrong_attempts: Mapped[int] = mapped_column(Integer, default=0)
    attempts_since_help: Mapped[int] = mapped_column(Integer, default=0)
    shown_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_help_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    result: Mapped[str | None] = mapped_column(String(20))  # StepResult
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)

    session: Mapped[ProblemSession] = relationship(back_populates="step_states")
    step: Mapped[Step] = relationship()


class Attempt(TimestampMixin, Base):
    """Har bir javob. Tashxisning xom ashyosi."""

    __tablename__ = "attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("problem_sessions.id", ondelete="CASCADE"), index=True)
    step_id: Mapped[int] = mapped_column(ForeignKey("steps.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    answer: Mapped[str] = mapped_column(String(200))
    is_correct: Mapped[bool] = mapped_column(Boolean)
    hint_level: Mapped[int] = mapped_column(Integer)
    misconception_skill: Mapped[str | None] = mapped_column(String(80))


class StudentSkillMastery(Base):
    __tablename__ = "student_skill_mastery"
    __table_args__ = (UniqueConstraint("user_id", "skill_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"))
    mastery: Mapped[float] = mapped_column(Float, default=0.5)  # 0..1
    evidence: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    skill: Mapped[Skill] = relationship()


# --- Obuna va to'lov ----------------------------------------------------------


class Tariff(Base):
    __tablename__ = "tariffs"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    price_monthly: Mapped[int] = mapped_column(Integer)  # so'mda
    currency: Mapped[str] = mapped_column(String(3), default="UZS")
    daily_problem_limit: Mapped[int | None] = mapped_column(Integer)  # None = cheksiz
    max_children: Mapped[int] = mapped_column(Integer, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class Subscription(TimestampMixin, Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    tariff_id: Mapped[int] = mapped_column(ForeignKey("tariffs.id"))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="active")  # active | cancelled | expired
    auto_renew: Mapped[bool] = mapped_column(Boolean, default=False)

    tariff: Mapped[Tariff] = relationship()


class Payment(TimestampMixin, Base):
    """Zamin: Click/Payme integratsiyasi keyingi bosqichda."""

    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    subscription_id: Mapped[int | None] = mapped_column(ForeignKey("subscriptions.id", ondelete="SET NULL"))
    amount: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3), default="UZS")
    provider: Mapped[str] = mapped_column(String(20))  # click | payme | manual
    provider_txn_id: Mapped[str | None] = mapped_column(String(100), unique=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | paid | failed | refunded
