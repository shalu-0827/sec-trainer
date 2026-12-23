def test_actions_are_logged(client):
    client.post("/api/progress/toggle", json={"knowledge_id": "SQL注入"})
    logs = client.get("/api/logs").json()["logs"]
    actions = [entry["action"] for entry in logs]
    assert "注册账号" in actions
    assert "标记已掌握" in actions
    assert all(entry["username"] == "tester" for entry in logs)


def test_logs_requires_auth(raw_client):
    assert raw_client.get("/api/logs").status_code == 401


def test_student_cannot_view_other_logs(client):
    assert client.get("/api/logs/1").status_code == 403


def test_admin_can_view_student_logs(admin_client):
    created = admin_client.post(
        "/api/admin/users",
        json={"username": "stu9", "password": "stu912345", "role": "student"},
    ).json()
    uid = created["user"]["id"]

    response = admin_client.get(f"/api/logs/{uid}")
    assert response.status_code == 200
    assert response.json()["user"]["username"] == "stu9"
