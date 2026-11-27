import pytest

from app.services.answer_checker import check_answer, is_valid_reference


@pytest.mark.parametrize(
    "student,correct",
    [
        ("2", "2"),
        ("4/2", "2"),
        ("2,0", "2"),
        ("x = 2", "2"),
        ("x₀=2", "2"),
        ("−1", "-1"),
        ("2√3", "2*sqrt(3)"),
        ("sqrt(12)", "2*sqrt(3)"),
        ("0.5", "1/2"),
        ("2x+1", "1+2*x"),
        ("x^2", "x**2"),
        ("x²-1", "(x-1)(x+1)"),
    ],
)
def test_equal(student, correct):
    kind = "expression" if "x" in correct else "number"
    assert check_answer(student, correct, kind).correct


@pytest.mark.parametrize("student,correct", [("3", "2"), ("-2", "2"), ("0.33", "1/3"), ("2x", "x+2")])
def test_not_equal(student, correct):
    r = check_answer(student, correct, "expression")
    assert r.valid and not r.correct


def test_sets_order_independent():
    assert check_answer("3; 1", "1; 3", "set").correct
    assert check_answer("1 va 3", "1; 3", "set").correct
    assert not check_answer("1", "1; 3", "set").correct
    assert not check_answer("1; 1", "1; 3", "set").correct


def test_choice():
    assert check_answer(" yuqoriga ", "Yuqoriga", "choice").correct
    assert not check_answer("Pastga", "Yuqoriga", "choice").correct


@pytest.mark.parametrize(
    "bad",
    ["", "__import__('os')", "9**9**9", "2^1000", "factorial(100000)", "a" * 500, "1;2", "exec(1)", "x@y"],
)
def test_rejects_unsafe_or_garbage(bad):
    r = check_answer(bad, "2", "number")
    assert not r.correct


def test_function_names_are_not_called():
    # "factorial" harflarga bo'linadi, funksiya sifatida chaqirilmaydi
    r = check_answer("factorial(5)", "120", "number")
    assert not r.correct


def test_reference_validation():
    assert is_valid_reference("1; 3", "set")
    assert is_valid_reference("-b/2", "expression")
    assert not is_valid_reference("??", "number")
