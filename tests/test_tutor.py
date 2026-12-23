def test_tutor_log_records_activity_without_full_answer(client):
    response = client.post(
        "/api/tutor/log",
        json={
            "question": "SQL注入怎么防？",
            "answer": "用参数化查询，并遵循最小权限原则。",
            "target": "SQL注入",
            "scene": "web",
        },
    )
    assert response.status_code == 200
    logs = client.get("/api/logs").json()["logs"]
    entry = next(log for log in logs if log["action"] == "AI答疑")
    assert "SQL注入怎么防" in entry["detail"]
    assert "参数化查询" not in entry["detail"]


def test_tutor_log_rejects_empty_question(client):
    response = client.post("/api/tutor/log", json={"question": ""})
    assert response.status_code == 422


def test_tutor_log_requires_auth(raw_client):
    response = raw_client.post("/api/tutor/log", json={"question": "hello"})
    assert response.status_code == 401
