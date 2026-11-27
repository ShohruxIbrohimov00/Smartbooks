"""O'quvchi javobini SymPy bilan tekshirish (AI emas).

`4/2`, `2`, `2,0`, `x=2`, `x₀ = 2` - hammasi 2 ga teng deb qabul qilinadi.
To'plamlar `;` bilan ajratiladi: `1; 3` == `3; 1`.

Xavfsizlik: parse_expr ichida eval ishlatiladi, shuning uchun kirish matni
qat'iy filtrlanadi: ruxsat etilgan belgilar, nomlar va daraja ko'rsatkichi.
"""

import re
from dataclasses import dataclass

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

MAX_LEN = 120
MAX_EXPONENT = 50
FLOAT_TOLERANCE = 1e-9

_TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)
_ALLOWED_CHARS = re.compile(r"^[0-9a-zA-Z+\-*/^().\s]*$")
_ALLOWED_NAMES = {"sqrt", "pi"}
_LOCALS: dict = {"sqrt": sp.sqrt, "pi": sp.pi}
_LOCALS.update({c: sp.Symbol(c) for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"})

_REPLACEMENTS = {
    "√": "sqrt",
    "π": "pi",
    "−": "-",
    "–": "-",
    "×": "*",
    "·": "*",
    "÷": "/",
    ":": "/",
    "²": "^2",
    "³": "^3",
}


class InvalidAnswer(ValueError):
    pass


@dataclass
class CheckResult:
    valid: bool
    correct: bool


def _normalize(text: str) -> str:
    s = text.strip()
    # "x = 2", "x₀=2", "D = 49" -> o'ng tomonini olamiz
    if "=" in s:
        s = s.rsplit("=", 1)[1]
    # √3 -> sqrt(3), √x -> sqrt(x), √(...) -> sqrt(...)
    s = re.sub(r"√\s*(\d+(?:[.,]\d+)?|[a-zA-Z])", r"sqrt(\1)", s)
    for src, dst in _REPLACEMENTS.items():
        s = s.replace(src, dst)
    # O'nli kasr vergul bilan: 2,5 -> 2.5
    s = re.sub(r"(\d),(\d)", r"\1.\2", s)
    return s.strip()


def parse_value(text: str) -> sp.Expr:
    s = _normalize(text)
    if not s or len(s) > MAX_LEN:
        raise InvalidAnswer("bo'sh yoki juda uzun")
    if not _ALLOWED_CHARS.match(s):
        raise InvalidAnswer("ruxsat etilmagan belgi")
    # Faqat sqrt va pi funksiya/konstanta sifatida qoladi. Boshqa ko'p harfli
    # nomlar ("ab", "factorial") harflarga bo'linadi: a*b, f*a*c*... Shunda
    # SymPy ning hech bir funksiyasi chaqirilmaydi.
    s = re.sub(
        r"[a-zA-Z]+",
        lambda m: m.group(0) if m.group(0) in _ALLOWED_NAMES else "*".join(m.group(0)),
        s,
    )
    try:
        expr = parse_expr(s, local_dict=dict(_LOCALS), transformations=_TRANSFORMS, evaluate=False)
    except Exception as exc:  # SymPy turli xil xato tashlaydi
        raise InvalidAnswer("ifodani o'qib bo'lmadi") from exc
    if not isinstance(expr, sp.Basic):
        raise InvalidAnswer("ifoda emas")
    for node in sp.preorder_traversal(expr):
        if isinstance(node, sp.Pow) and node.exp.is_number:
            try:
                if abs(sp.N(node.exp, 15)) > MAX_EXPONENT:
                    raise InvalidAnswer("daraja juda katta")
            except TypeError as exc:
                raise InvalidAnswer("daraja noto'g'ri") from exc
    return expr


def values_equal(a: sp.Expr, b: sp.Expr) -> bool:
    try:
        diff = sp.simplify(sp.sympify(a) - sp.sympify(b))
    except Exception:
        return False
    if diff == 0:
        return True
    if diff.is_number:
        try:
            return abs(complex(sp.N(diff))) < FLOAT_TOLERANCE
        except (TypeError, ValueError):
            return False
    return False


def _split_set(text: str) -> list[str]:
    parts = [p for p in re.split(r"[;]|\bva\b", text) if p.strip()]
    return parts


def check_answer(student: str, correct: str, kind: str = "number") -> CheckResult:
    """kind: number | expression | set | choice"""
    if kind == "choice":
        ok = student.strip().casefold() == correct.strip().casefold()
        return CheckResult(valid=bool(student.strip()), correct=ok)

    if kind == "set":
        try:
            got = [parse_value(p) for p in _split_set(student)]
        except InvalidAnswer:
            return CheckResult(valid=False, correct=False)
        if not got:
            return CheckResult(valid=False, correct=False)
        expected = [parse_value(p) for p in _split_set(correct)]
        if len(got) != len(expected):
            return CheckResult(valid=True, correct=False)
        remaining = list(expected)
        for g in got:
            match = next((e for e in remaining if values_equal(g, e)), None)
            if match is None:
                return CheckResult(valid=True, correct=False)
            remaining.remove(match)
        return CheckResult(valid=True, correct=True)

    try:
        got_v = parse_value(student)
    except InvalidAnswer:
        return CheckResult(valid=False, correct=False)
    return CheckResult(valid=True, correct=values_equal(got_v, parse_value(correct)))


def is_valid_reference(answer: str, kind: str) -> bool:
    """O'qituvchi kiritgan to'g'ri javob o'qiladimi (saqlashdan oldin tekshiruv)."""
    if kind == "choice":
        return bool(answer.strip())
    try:
        parts = _split_set(answer) if kind == "set" else [answer]
        return bool(parts) and all(parse_value(p) is not None for p in parts)
    except InvalidAnswer:
        return False
