from backend.grading import build_report

USER = {"id": 1, "username": "s", "role": "student"}


def test_empty_user_gets_weakness_and_suggestions():
    report = build_report(
        USER, [], {"total": 0, "correct": 0, "accuracy": 0.0, "by_scene": []}, 0
    )
    assert report["scores"]["total"] == 0.0
    assert report["scores"]["level"] == "待加强"
    assert report["weaknesses"]
    assert report["suggestions"]


def test_perfect_user_scores_full_marks():
    stats = {
        "total": 20,
        "correct": 20,
        "accuracy": 1.0,
        "scenes": 3,
        "by_scene": [{"scene": "web", "total": 20, "correct": 20, "accuracy": 1.0}],
        "by_difficulty": [
            {"difficulty": "进阶", "total": 10, "correct": 10, "accuracy": 1.0},
            {"difficulty": "深入", "total": 10, "correct": 10, "accuracy": 1.0},
        ],
    }
    mastered = [f"k{i}" for i in range(12)]
    report = build_report(USER, mastered, stats, 0)
    assert report["scores"]["total"] == 100.0
    assert report["scores"]["level"] == "优秀"
    assert report["scores"]["discovery"] == 100.0
    assert report["strengths"]
    assert report["weaknesses"] == []


def test_discovery_combines_advanced_accuracy_and_scene_breadth():
    stats = {
        "total": 10,
        "correct": 8,
        "accuracy": 0.8,
        "scenes": 2,
        "by_scene": [],
        "by_difficulty": [
            {"difficulty": "入门", "total": 8, "correct": 7, "accuracy": 0.875},
            {"difficulty": "进阶", "total": 2, "correct": 1, "accuracy": 0.5},
        ],
    }
    report = build_report(USER, [], stats, 0)
    # 深度 = 1 / max(2, 3) = 0.333；广度 = 2 / 3 = 0.667
    # discovery = 0.6 * 0.333 + 0.4 * 0.667 = 0.467
    assert report["scores"]["discovery"] == 46.7
    assert report["exercise"]["advanced"]["total"] == 2
    assert any("广度不足" in item for item in report["weaknesses"])


def test_report_endpoint_requires_auth(raw_client):
    assert raw_client.get("/api/grade/report").status_code == 401


def test_report_reflects_progress_and_attempts(client):
    client.post(
        "/api/exercise/cache",
        json={
            "knowledge_name": "XSS",
            "scene": "web",
            "questions": [
                {"stem": "?", "options": ["a", "b"], "answer": 1, "explanation": "e", "difficulty": "入门"}
            ],
        },
    )
    qid = client.get("/api/exercise/XSS").json()["questions"][0]["id"]
    client.post("/api/exercise/submit", json={"question_id": qid, "choice": 0})
    client.post("/api/progress/toggle", json={"knowledge_id": "HTTP协议"})

    report = client.get("/api/grade/report").json()
    assert report["exercise"]["total"] == 1
    assert report["exercise"]["wrong"] == 1
    assert report["mastered"]["count"] == 1


def test_student_cannot_view_other_report(client):
    assert client.get("/api/grade/report/1").status_code == 403
