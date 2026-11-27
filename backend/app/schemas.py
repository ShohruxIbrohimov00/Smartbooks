from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AnswerKind = Literal["number", "expression", "set", "choice"]
PHONE_PATTERN = r"^\+?[0-9]{9,15}$"


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Auth ---
class RegisterIn(BaseModel):
    phone: str = Field(pattern=PHONE_PATTERN)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=6, max_length=72)
    role: Literal["student", "parent"] = "student"
    grade: int | None = Field(default=None, ge=1, le=11)


class LoginIn(BaseModel):
    phone: str
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class TokenOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserOut(ORM):
    id: int
    phone: str
    full_name: str
    role: str
    grade: int | None


# --- Subjects ---
class SubjectOut(ORM):
    id: int
    code: str
    name: str


# --- Skills ---
class SkillIn(BaseModel):
    subject_id: int
    code: str = Field(pattern=r"^[a-z0-9_]{2,80}$")
    name: str
    grade: int | None = None
    prerequisite_codes: list[str] = []


class SkillOut(ORM):
    id: int
    code: str
    name: str
    grade: int | None


# --- Books (student) ---
class ProblemListItem(BaseModel):
    id: int
    number: str
    page: int | None
    kind: str
    difficulty: int
    my_status: Literal["not_started", "in_progress", "independent", "with_help", "shown"]


class TopicOut(BaseModel):
    id: int
    order: int
    title: str
    theory: str | None
    problems: list[ProblemListItem]


class BookOut(ORM):
    id: int
    subject_id: int
    title: str
    author: str | None
    grade: int | None
    display_mode: str
    cover_url: str | None


class BookDetailOut(BookOut):
    pdf_url: str | None
    topics: list[TopicOut]
    other_problems: list[ProblemListItem]


# --- Player ---
class AnswerIn(BaseModel):
    answer: str = Field(max_length=200)


class HintOut(BaseModel):
    level: int
    title: str
    text: str


class StepOut(BaseModel):
    id: int
    index: int
    total: int
    prompt: str
    answer_label: str | None
    answer_kind: str
    choices: list | None
    visualization: dict | None


class EventOut(BaseModel):
    type: str
    message: str | None = None
    explanation: str | None = None
    revealed_answer: str | None = None
    worked_solution: str | None = None


class SessionOut(BaseModel):
    session_id: int
    status: str
    problem: dict
    step: StepOut | None
    hint_level: int
    max_hint_level: int
    hints: list[HintOut]
    can_ask_help: bool
    help_wait_seconds: int
    event: EventOut | None
    summary: dict | None


# --- Teacher ---
class BookIn(BaseModel):
    subject_id: int
    title: str
    author: str | None = None
    grade: int | None = None
    display_mode: Literal["digital", "pdf"] = "digital"
    pdf_url: str | None = None
    cover_url: str | None = None
    example_ratio: float = Field(default=0.3, ge=0, le=1)
    daily_reveal_limit: int = Field(default=5, ge=0, le=100)


class BookPatch(BaseModel):
    title: str | None = None
    author: str | None = None
    grade: int | None = None
    display_mode: Literal["digital", "pdf"] | None = None
    pdf_url: str | None = None
    cover_url: str | None = None
    example_ratio: float | None = Field(default=None, ge=0, le=1)
    daily_reveal_limit: int | None = Field(default=None, ge=0, le=100)


class TopicIn(BaseModel):
    title: str
    order: int = 0
    theory: str | None = None


class ProblemIn(BaseModel):
    number: str
    statement: str
    topic_id: int | None = None
    page: int | None = None
    kind: Literal["example", "independent"] = "independent"
    twin_problem_id: int | None = None
    difficulty: int = Field(default=2, ge=1, le=5)
    bbox: dict | None = None


class ProblemPatch(BaseModel):
    number: str | None = None
    statement: str | None = None
    topic_id: int | None = None
    page: int | None = None
    kind: Literal["example", "independent"] | None = None
    twin_problem_id: int | None = None
    difficulty: int | None = Field(default=None, ge=1, le=5)
    bbox: dict | None = None


class Misconception(BaseModel):
    answer: str
    feedback: str
    skill_code: str | None = None


class StepIn(BaseModel):
    prompt: str
    answer_label: str | None = None
    answer_kind: AnswerKind = "number"
    correct_answer: str
    choices: list[str] | None = None
    hint_direction: str
    hint_formula: str
    worked_solution: str | None = None
    explanation: str | None = None
    misconceptions: list[Misconception] = []
    visualization: dict | None = None
    skill_codes: list[str] = []
    order: int | None = None


class StepPatch(BaseModel):
    prompt: str | None = None
    answer_label: str | None = None
    answer_kind: AnswerKind | None = None
    correct_answer: str | None = None
    choices: list[str] | None = None
    hint_direction: str | None = None
    hint_formula: str | None = None
    worked_solution: str | None = None
    explanation: str | None = None
    misconceptions: list[Misconception] | None = None
    visualization: dict | None = None
    skill_codes: list[str] | None = None


class StepOrderIn(BaseModel):
    step_ids: list[int]


class StepFullOut(ORM):
    id: int
    order: int
    prompt: str
    answer_label: str | None
    answer_kind: str
    correct_answer: str
    choices: list | None
    hint_direction: str
    hint_formula: str
    worked_solution: str | None
    explanation: str | None
    misconceptions: list
    visualization: dict | None
    skill_codes: list[str]


class ProblemFullOut(BaseModel):
    id: int
    book_id: int
    topic_id: int | None
    number: str
    page: int | None
    statement: str
    kind: str
    twin_problem_id: int | None
    difficulty: int
    status: str
    steps: list[StepFullOut]
    issues: list[str]


# --- Subscriptions ---
class TariffOut(ORM):
    id: int
    code: str
    name: str
    price_monthly: int
    currency: str
    daily_problem_limit: int | None
    max_children: int


class SubscriptionOut(ORM):
    id: int
    tariff: TariffOut
    start_date: date
    end_date: date
    status: str
    auto_renew: bool


class ActivateIn(BaseModel):
    user_phone: str
    tariff_code: str
    months: int = Field(default=1, ge=1, le=12)
    amount_paid: int | None = None
