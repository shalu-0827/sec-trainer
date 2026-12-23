def test_curated_task_card_for_sql_injection(client):
    card = client.get("/api/tasks/SQL注入").json()
    assert card["source"] == "curated"
    assert card["target"] == "SQL注入"
    assert len(card["steps"]) >= 4
    assert card["labs"]
    assert [step["index"] for step in card["steps"]] == list(
        range(1, len(card["steps"]) + 1)
    )
    assert all(step["cautions"] for step in card["steps"])


def test_all_demo_targets_have_curated_cards(client):
    for target in ("SQL注入", "域渗透", "加壳与脱壳"):
        card = client.get(f"/api/tasks/{target}").json()
        assert card["source"] == "curated"
        assert len(card["steps"]) >= 4
        assert card["labs"]


def test_generic_task_card_for_custom_target(client):
    payload = {
        "target": "自定义目标",
        "nodes": [
            {"id": "基础", "name": "基础", "difficulty": 1},
            {"id": "自定义目标", "name": "自定义目标", "difficulty": 3},
        ],
        "edges": [{"from": "基础", "to": "自定义目标"}],
        "scene": "web",
    }
    assert client.post("/api/graph/cache", json=payload).status_code == 200
    card = client.get("/api/tasks/自定义目标").json()
    assert card["source"] == "generated"
    assert card["steps"][-1]["title"] == "综合自检"
    assert any(step["title"] == "掌握「基础」" for step in card["steps"])


def test_task_card_requires_cached_graph(client):
    assert client.get("/api/tasks/不存在的目标").status_code == 404


def test_tasks_require_auth(raw_client):
    assert raw_client.get("/api/tasks/SQL注入").status_code == 401
