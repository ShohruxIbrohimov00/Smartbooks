"""Yordam zinapoyasi va o'quvchi oqimi."""

from datetime import timedelta

from app.core.db import SessionLocal
from app.models import Problem, StepState
from tests.conftest import login


def _problem_id(number: str) -> int:
    with SessionLocal() as db:
        return db.query(Problem).filter_by(number=number).one().id


def _start(client, auth, number="45"):
    r = client.post(f"/api/problems/{_problem_id(number)}/sessions", headers=auth)
    assert r.status_code == 200, r.text
    return r.json()


def _answer(client, auth, sid, ans):
    r = client.post(f"/api/sessions/{sid}/answer", json={"answer": ans}, headers=auth)
    assert r.status_code == 200, r.text
    return r.json()


def _help(client, auth, sid):
    return client.post(f"/api/sessions/{sid}/help", headers=auth)


def test_answers_are_never_leaked(client, student):
    s = _start(client, student)
    assert "correct_answer" not in str(s)
    assert s["step"]["index"] == 0 and s["step"]["total"] == 6
    assert s["hints"] == []


def test_full_independent_solve_suggests_twin(client, student):
    s = _start(client, student)
    sid = s["session_id"]
    for ans in ["-4", "2", "-1", "4", "3; 1", "Yuqoriga"]:
        s = _answer(client, student, sid, ans)
        assert s["event"]["type"] == "correct", (ans, s["event"])
    assert s["status"] == "completed"
    assert s["summary"]["outcome"] == "independent"
    assert s["summary"]["independent"] == 6
    assert s["summary"]["twin_problem"]["number"] == "47"


def test_help_requires_trying_first(client, student):
    sid = _start(client, student)["session_id"]
    r = _help(client, student, sid)
    assert r.status_code == 429
    assert r.json()["detail"]["code"] == "try_first"


def test_help_ladder_on_example_problem(client, student, no_wait):
    sid = _start(client, student)["session_id"]
    s = _help(client, student, sid).json()
    assert s["hint_level"] == 1 and [h["level"] for h in s["hints"]] == [1]
    s = _help(client, student, sid).json()
    assert s["hint_level"] == 2 and [h["level"] for h in s["hints"]] == [1, 2]
    s = _help(client, student, sid).json()
    # 3-yordam: ko'rsatildi va keyingi bosqichga o'tildi
    assert s["event"]["type"] == "revealed"
    assert s["event"]["revealed_answer"] == "-4"
    assert s["event"]["worked_solution"]
    assert s["step"]["index"] == 1 and s["hint_level"] == 0


def test_wrong_answer_escalates_help_and_detects_misconception(client, student):
    sid = _start(client, student)["session_id"]
    s = _answer(client, student, sid, "4")  # ishorani unutgan
    assert s["event"]["type"] == "wrong"
    assert "Ishora" in s["event"]["message"]
    assert s["hint_level"] == 1
    s = _answer(client, student, sid, "5")
    assert s["hint_level"] == 2
    s = _answer(client, student, sid, "6")
    assert s["hint_level"] == 2  # xato javob hech qachon 3-darajaga olib bormaydi
    assert s["step"]["index"] == 0
    s = _answer(client, student, sid, "-4")
    assert s["event"]["type"] == "correct"


def test_invalid_input_is_not_counted(client, student):
    sid = _start(client, student)["session_id"]
    s = _answer(client, student, sid, "salom!")
    assert s["event"]["type"] == "invalid" and s["hint_level"] == 0


def test_independent_problem_has_no_reveal(client, student, no_wait):
    sid = _start(client, student, "47")["session_id"]
    assert _help(client, student, sid).json()["hint_level"] == 1
    s = _help(client, student, sid).json()
    assert s["hint_level"] == 2 and s["max_hint_level"] == 2 and not s["can_ask_help"]
    r = _help(client, student, sid)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "no_more_help"


def test_daily_reveal_limit(client, student, no_wait):
    with SessionLocal() as db:
        p = db.query(Problem).filter_by(number="45").one()
        p.book.daily_reveal_limit = 2
        db.commit()
    sid = _start(client, student)["session_id"]
    for _ in range(2):  # 2 bosqichni ko'rsatish orqali o'tamiz
        for _ in range(3):
            assert _help(client, student, sid).status_code == 200
    _help(client, student, sid)
    _help(client, student, sid)
    r = _help(client, student, sid)
    assert r.status_code == 429 and r.json()["detail"]["code"] == "reveal_limit"


def test_help_wait_expires(client, student):
    sid = _start(client, student)["session_id"]
    assert _help(client, student, sid).status_code == 429
    with SessionLocal() as db:
        st = db.query(StepState).filter_by(session_id=sid).one()
        st.shown_at = st.shown_at - timedelta(seconds=31)
        db.commit()
    assert _help(client, student, sid).status_code == 200


def test_resume_returns_same_session(client, student):
    a = _start(client, student)
    _answer(client, student, a["session_id"], "-4")
    b = _start(client, student)
    assert b["session_id"] == a["session_id"] and b["step"]["index"] == 1


def test_free_daily_limit_then_subscription(client, student, admin):
    for n in ["45", "46", "47"]:
        _start(client, student, n)
    r = client.post(f"/api/problems/{_problem_id('48')}/sessions", headers=student)
    assert r.status_code == 402
    r = client.post(
        "/api/admin/subscriptions/activate",
        json={"user_phone": "998900000003", "tariff_code": "premium"},
        headers=admin,
    )
    assert r.status_code == 200, r.text
    assert client.get("/api/subscriptions/me", headers=student).json()["tariff"]["code"] == "premium"
    _start(client, student, "48")


def test_other_student_cannot_touch_session(client, student):
    sid = _start(client, student)["session_id"]
    r = client.post(
        "/api/auth/register",
        json={"phone": "998901112233", "full_name": "Boshqa", "password": "secret12"},
    )
    other = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client.get(f"/api/sessions/{sid}", headers=other).status_code == 404


def test_diagnosis_finds_root_cause(client, student, no_wait):
    # 4-bosqichda (diskriminant) bir necha marta (-4)² = -16 xatosi
    answers = {"45": ["-4", "2", "-1"], "47": ["-6", "3", "-4"], "48": ["-8", "2", "-2"]}
    wrongs = {"45": "-28", "47": "-56", "48": "-112"}
    for i, number in enumerate(["45", "47", "48"]):
        sid = _start(client, student, number)["session_id"]
        for a in answers[number]:
            assert _answer(client, student, sid, a)["event"]["type"] == "correct"
        if i == 1:
            # 2 ta xatodan keyin hali "kuchsiz" deyilmaydi (dalil yetarli emas)
            weak = client.get("/api/progress/me", headers=student).json()["weak_spots"]
            assert "squaring_negative" not in {w["skill"]["code"] for w in weak}
        wrong = wrongs[number]
        s = _answer(client, student, sid, wrong)
        assert "kvadrati" in s["event"]["message"]
    report = client.get("/api/progress/me", headers=student).json()
    weak = {w["skill"]["code"]: w for w in report["weak_spots"]}
    assert "squaring_negative" in weak
    roots = {r["code"] for r in weak["squaring_negative"]["root_causes"]}
    assert "negative_mult" in roots


def test_book_shows_my_status(client, student):
    s = _start(client, student)
    for ans in ["-4", "2", "-1", "4", "1;3", "Yuqoriga"]:
        _answer(client, student, s["session_id"], ans)
    book_id = client.get("/api/books", headers=student).json()[0]["id"]
    detail = client.get(f"/api/books/{book_id}", headers=student).json()
    statuses = {p["number"]: p["my_status"] for p in detail["topics"][0]["problems"]}
    assert statuses == {"45": "independent", "46": "not_started", "47": "not_started", "48": "not_started"}
    assert detail["pdf_url"] is None


def test_login_errors(client):
    assert client.post("/api/auth/login", json={"phone": "998900000003", "password": "xato"}).status_code == 401
    assert client.get("/api/auth/me").status_code == 401
    t = login(client, "998900000003", "student123")
    assert client.get("/api/auth/me", headers=t).json()["role"] == "student"
