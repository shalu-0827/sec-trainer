def test_demo_graph_is_seeded(client):
    graph = client.get("/api/graph/SQL注入").json()
    assert graph["scene"] == "web"
    assert any(node["name"] == "SQL注入" for node in graph["nodes"])


def test_demo_questions_are_seeded_and_hide_answer(client):
    questions = client.get("/api/exercise/SQL注入").json()["questions"]
    assert len(questions) >= 1
    assert "answer" not in questions[0]


def test_seed_covers_all_three_scenes(client):
    scenes = {scene["id"] for scene in client.get("/api/scenes").json()["scenes"]}
    assert {"web", "intranet", "malware"} <= scenes
    for target in ("SQL注入", "域渗透", "加壳与脱壳"):
        assert client.get(f"/api/graph/{target}").status_code == 200


def test_demo_user_has_progress_attempts_and_report(raw_client):
    token = raw_client.post(
        "/api/auth/login", json={"username": "demo", "password": "demo123"}
    ).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    progress = raw_client.get("/api/progress", headers=headers).json()["mastered"]
    assert len(progress) >= 3

    report = raw_client.get("/api/grade/report", headers=headers).json()
    assert report["exercise"]["total"] >= 3
    assert report["exercise"]["scenes"] >= 2
    assert report["scores"]["discovery"] > 0
    assert report["strengths"] or report["weaknesses"]
