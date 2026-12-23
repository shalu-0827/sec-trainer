def test_targets_lists_seeded_graphs(client):
    targets = client.get("/api/targets").json()["targets"]
    assert "SQL注入" in targets
    assert "域渗透" in targets


def test_network_returns_url_list(client):
    body = client.get("/api/network").json()
    assert isinstance(body["urls"], list)


def test_meta_endpoints_require_auth(raw_client):
    assert raw_client.get("/api/targets").status_code == 401
    assert raw_client.get("/api/network").status_code == 401
