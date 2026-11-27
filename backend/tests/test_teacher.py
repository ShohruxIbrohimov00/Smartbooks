"""O'qituvchi konstruktori va 30/70 qoidasi."""

from tests.conftest import login

STEP = {
    "prompt": "x ni top: 2x = 6",
    "answer_label": "x =",
    "correct_answer": "3",
    "hint_direction": "Ikkala tomonni bir xil songa bo'l.",
    "hint_formula": "x = 6 / 2",
    "worked_solution": "x = 6 / 2 = 3",
    "misconceptions": [{"answer": "12", "feedback": "Ko'paytirma, bo'l.", "skill_code": "sign_rules"}],
    "skill_codes": ["sign_rules"],
}


def _book(client, teacher):
    return client.get("/api/teacher/books", headers=teacher).json()[0]


def _new_problem(client, teacher, book_id, number, kind="independent"):
    r = client.post(
        f"/api/teacher/books/{book_id}/problems",
        json={"number": number, "statement": "2x = 6", "kind": kind},
        headers=teacher,
    )
    assert r.status_code == 201, r.text
    return r.json()


def test_students_cannot_use_teacher_api(client, student):
    assert client.get("/api/teacher/books", headers=student).status_code == 403


def test_create_and_approve_problem(client, teacher, student):
    book = _book(client, teacher)
    p = _new_problem(client, teacher, book["id"], "50")
    assert p["issues"] == ["Kamida 1 ta bosqich kerak"]
    r = client.post(f"/api/teacher/problems/{p['id']}/steps", json=STEP, headers=teacher)
    assert r.status_code == 201, r.text
    r = client.post(f"/api/teacher/problems/{p['id']}/approve", headers=teacher)
    assert r.status_code == 200, r.text
    # Endi o'quvchi ko'radi
    r = client.post(f"/api/problems/{p['id']}/sessions", headers=student)
    assert r.status_code == 200


def test_draft_problem_hidden_from_students(client, teacher, student):
    p = _new_problem(client, teacher, _book(client, teacher)["id"], "51")
    assert client.post(f"/api/problems/{p['id']}/sessions", headers=student).status_code == 404


def test_example_needs_worked_solution(client, teacher):
    p = _new_problem(client, teacher, _book(client, teacher)["id"], "52", kind="example")
    client.post(f"/api/teacher/problems/{p['id']}/steps", json={**STEP, "worked_solution": None}, headers=teacher)
    r = client.post(f"/api/teacher/problems/{p['id']}/approve", headers=teacher)
    assert r.status_code == 422
    assert any("3-yordam" in d for d in r.json()["detail"]["details"])


def test_rejects_unparseable_answer_and_wrong_misconception(client, teacher):
    p = _new_problem(client, teacher, _book(client, teacher)["id"], "53")
    r = client.post(f"/api/teacher/problems/{p['id']}/steps", json={**STEP, "correct_answer": "uch?"}, headers=teacher)
    assert r.status_code == 422
    bad = {**STEP, "misconceptions": [{"answer": "6/2", "feedback": "x"}]}
    client.post(f"/api/teacher/problems/{p['id']}/steps", json=bad, headers=teacher)
    r = client.post(f"/api/teacher/problems/{p['id']}/approve", headers=teacher)
    assert r.status_code == 422
    assert any("aslida to'g'ri" in d for d in r.json()["detail"]["details"])


def test_example_ratio_30_percent(client, teacher):
    book = _book(client, teacher)
    assert (book["example_problems"], book["approved_problems"]) == (1, 4)  # 25%
    p = _new_problem(client, teacher, book["id"], "60", kind="example")
    client.post(f"/api/teacher/problems/{p['id']}/steps", json=STEP, headers=teacher)
    r = client.post(f"/api/teacher/problems/{p['id']}/approve", headers=teacher)
    assert r.status_code == 422  # 2/5 = 40% > 30%
    assert "30%" in r.json()["detail"]["message"]
    # Mavjud mustaqil misolni namunaga aylantirish ham taqiqlanadi
    other = client.get(f"/api/teacher/books/{book['id']}/problems", headers=teacher).json()
    p47 = next(x for x in other if x["number"] == "47")
    r = client.patch(f"/api/teacher/problems/{p47['id']}", json={"kind": "example"}, headers=teacher)
    assert r.status_code == 422


def test_edit_cannot_break_approved_problem(client, teacher):
    probs = client.get(f"/api/teacher/books/{_book(client, teacher)['id']}/problems", headers=teacher).json()
    p45 = next(x for x in probs if x["number"] == "45")
    step_id = p45["steps"][0]["id"]
    r = client.patch(f"/api/teacher/steps/{step_id}", json={"worked_solution": ""}, headers=teacher)
    assert r.status_code == 422
    r = client.patch(f"/api/teacher/steps/{step_id}", json={"hint_direction": "Yangi matn"}, headers=teacher)
    assert r.status_code == 200 and r.json()["hint_direction"] == "Yangi matn"


def test_reorder_steps(client, teacher):
    probs = client.get(f"/api/teacher/books/{_book(client, teacher)['id']}/problems", headers=teacher).json()
    p = probs[0]
    ids = [s["id"] for s in p["steps"]]
    r = client.put(f"/api/teacher/problems/{p['id']}/steps/order", json={"step_ids": ids[::-1]}, headers=teacher)
    assert [s["id"] for s in r.json()] == ids[::-1]
    r = client.put(f"/api/teacher/problems/{p['id']}/steps/order", json={"step_ids": ids[:2]}, headers=teacher)
    assert r.status_code == 422


def test_other_teacher_cannot_edit(client, admin):
    from app.core.db import SessionLocal
    from app.core.security import hash_password
    from app.models import User

    with SessionLocal() as db:
        db.add(User(phone="998907777777", full_name="T2", password_hash=hash_password("teach22"), role="teacher"))
        db.commit()
    t2 = login(client, "998907777777", "teach22")
    assert client.get("/api/teacher/books", headers=t2).json() == []
    assert client.get("/api/teacher/books/1/problems", headers=t2).status_code == 403
