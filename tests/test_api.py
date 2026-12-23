TARGET = "SQL注入"
BASE_EDGES = [("数据库基础", "SQL语法"), ("SQL语法", "SQL注入")]


def graph_payload(edges):
    return {
        "target": TARGET,
        "nodes": [
            {"id": "数据库基础", "name": "数据库基础", "difficulty": 1, "category": "数学"},
            {"id": "SQL语法", "name": "SQL语法", "difficulty": 3, "category": "Web安全"},
            {"id": "SQL注入", "name": "SQL注入", "difficulty": 5, "category": "Web安全"},
        ],
        "edges": [{"from": a, "to": b} for a, b in edges],
    }


def cache(client, edges):
    return client.post("/api/graph/cache", json=graph_payload(edges))


def edge_set(response):
    return {(e["from"], e["to"]) for e in response.json()["graph"]["edges"]}


def test_cache_valid_graph(client):
    response = cache(client, BASE_EDGES)
    assert response.status_code == 200
    assert response.json()["ok"] is True


def test_cache_cyclic_graph_rejected(client):
    response = cache(client, [("数据库基础", "SQL语法"), ("SQL语法", "数据库基础")])
    assert response.status_code == 422


def test_add_edge_records_correction_and_survives_regeneration(admin_client):
    cache(admin_client, BASE_EDGES)
    response = admin_client.post(
        f"/api/graph/{TARGET}/edge", json={"from": "数据库基础", "to": "SQL注入"}
    )
    assert response.status_code == 200
    assert response.json()["corrections"] == 1

    listed = admin_client.get(f"/api/graph/{TARGET}/corrections").json()["corrections"]
    assert listed[0]["action"] == "add"

    regenerated = cache(admin_client, BASE_EDGES)
    assert ("数据库基础", "SQL注入") in edge_set(regenerated)


def test_remove_edge_records_correction_and_survives_regeneration(admin_client):
    cache(admin_client, BASE_EDGES)
    response = admin_client.request(
        "DELETE",
        f"/api/graph/{TARGET}/edge",
        json={"from": "数据库基础", "to": "SQL语法"},
    )
    assert response.status_code == 200

    regenerated = cache(admin_client, BASE_EDGES)
    assert ("数据库基础", "SQL语法") not in edge_set(regenerated)


def test_clear_corrections(admin_client):
    cache(admin_client, BASE_EDGES)
    admin_client.post(f"/api/graph/{TARGET}/edge", json={"from": "数据库基础", "to": "SQL注入"})
    response = admin_client.delete(f"/api/graph/{TARGET}/corrections")
    assert response.status_code == 200
    assert admin_client.get(f"/api/graph/{TARGET}/corrections").json()["corrections"] == []


def test_verify_endpoint_returns_edges(admin_client):
    cache(admin_client, BASE_EDGES)
    response = admin_client.get(f"/api/graph/{TARGET}/verify")
    assert response.status_code == 200
    body = response.json()
    assert len(body["edges"]) == len(BASE_EDGES)
    assert "corpus_chars" in body


def test_review_queue_and_correct_label(admin_client):
    cache(admin_client, BASE_EDGES)
    queue = admin_client.get(f"/api/graph/{TARGET}/review").json()
    assert queue["labeled"] == 0
    assert len(queue["queue"]) == len(BASE_EDGES)

    edge = queue["queue"][0]
    response = admin_client.post(
        f"/api/graph/{TARGET}/review",
        json={"from": edge["from"], "to": edge["to"], "label": "correct"},
    )
    assert response.status_code == 200
    assert response.json()["labeled"] == 1


def test_review_wrong_removes_edge_and_persists(admin_client):
    cache(admin_client, BASE_EDGES)
    response = admin_client.post(
        f"/api/graph/{TARGET}/review",
        json={"from": "数据库基础", "to": "SQL语法", "label": "wrong"},
    )
    assert response.status_code == 200

    graph = admin_client.get(f"/api/graph/{TARGET}").json()
    edges = {(e["from"], e["to"]) for e in graph["edges"]}
    assert ("数据库基础", "SQL语法") not in edges

    regenerated = cache(admin_client, BASE_EDGES)
    assert ("数据库基础", "SQL语法") not in edge_set(regenerated)


def test_review_rejects_bad_label(admin_client):
    cache(admin_client, BASE_EDGES)
    response = admin_client.post(
        f"/api/graph/{TARGET}/review",
        json={"from": "数据库基础", "to": "SQL语法", "label": "maybe"},
    )
    assert response.status_code == 422


def test_disclaimer_is_public_and_complete(raw_client):
    """合规声明为公开接口：未登录即可获取，且各条文案字段齐全。"""
    response = raw_client.get("/api/disclaimer")
    assert response.status_code == 200
    body = response.json()
    for field in ("title", "scope", "law", "privacy", "security", "boundary"):
        assert body.get(field)
