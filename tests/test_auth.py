def test_register_returns_token_and_student_role(client):
    # client 夹具已注册 tester，这里直接验证 /me
    body = client.get("/api/auth/me").json()
    assert body["user"]["username"] == "tester"
    assert body["user"]["role"] == "student"


def test_duplicate_username_rejected(client):
    response = client.post(
        "/api/auth/register",
        json={"username": "tester", "password": "another123"},
    )
    assert response.status_code == 409


def test_login_wrong_password_rejected(raw_client):
    raw_client.post(
        "/api/auth/register", json={"username": "alice", "password": "alice123"}
    )
    response = raw_client.post(
        "/api/auth/login", json={"username": "alice", "password": "wrong123"}
    )
    assert response.status_code == 401


def test_login_success(raw_client):
    raw_client.post(
        "/api/auth/register", json={"username": "bob", "password": "bob12345"}
    )
    response = raw_client.post(
        "/api/auth/login", json={"username": "bob", "password": "bob12345"}
    )
    assert response.status_code == 200
    assert response.json()["user"]["username"] == "bob"
    assert response.json()["token"]


def test_protected_endpoint_requires_token(raw_client):
    assert raw_client.get("/api/progress").status_code == 401
    assert raw_client.get("/api/scenes").status_code == 401


def test_ai_config_requires_login(raw_client):
    # AI 服务凭据不对未登录用户下发
    assert raw_client.get("/api/ai/config").status_code == 401


def test_ai_config_returns_connection_info(client):
    body = client.get("/api/ai/config").json()
    assert body["baseUrl"].startswith("http")
    assert "username" in body
    assert "password" in body
    assert body["model"]["providerID"]
    assert body["model"]["modelID"]


def test_logout_invalidates_token(raw_client):
    token = raw_client.post(
        "/api/auth/register", json={"username": "carol", "password": "carol123"}
    ).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert raw_client.get("/api/progress", headers=headers).status_code == 200
    raw_client.post("/api/auth/logout", headers=headers)
    assert raw_client.get("/api/progress", headers=headers).status_code == 401


def test_progress_is_isolated_per_user(raw_client):
    def register_and_auth(name):
        token = raw_client.post(
            "/api/auth/register", json={"username": name, "password": "secret123"}
        ).json()["token"]
        return {"Authorization": f"Bearer {token}"}

    alice = register_and_auth("alice")
    bob = register_and_auth("bob")

    raw_client.post("/api/progress/toggle", json={"knowledge_id": "SQL注入"}, headers=alice)
    assert raw_client.get("/api/progress", headers=alice).json()["mastered"] == ["SQL注入"]
    assert raw_client.get("/api/progress", headers=bob).json()["mastered"] == []


def test_student_cannot_view_teaching_overview(client):
    assert client.get("/api/teaching/overview").status_code == 403


def test_admin_can_create_user_and_change_role(admin_client):
    created = admin_client.post(
        "/api/admin/users",
        json={"username": "teacher1", "password": "teacher123", "role": "teacher"},
    )
    assert created.status_code == 200
    assert created.json()["user"]["role"] == "teacher"
    uid = created.json()["user"]["id"]

    changed = admin_client.post(
        f"/api/admin/users/{uid}/role", json={"role": "admin"}
    )
    assert changed.status_code == 200

    overview = admin_client.get("/api/teaching/overview").json()
    roles = {u["username"]: u["role"] for u in overview["users"]}
    assert roles["teacher1"] == "admin"
    assert "mastered" in overview["users"][0]


def test_invalid_role_rejected(admin_client):
    response = admin_client.post(
        "/api/admin/users",
        json={"username": "hacker", "password": "hacker123", "role": "superuser"},
    )
    assert response.status_code == 409
