import json

from backend.lab_kb import KB_FILE, load_kb

REQUIRED_POINTS = {
    "sqli-numeric",
    "sqli-character",
    "sqli-search",
    "sqli-widebyte",
    "xss-reflected-get",
    "xss-stored",
    "xss-dom",
    "csrf-get",
    "bf-form",
    "rce-eval",
    "upload-client",
    "fi-local",
    "over-horizontal",
    "over-vertical",
    "ssrf-curl",
    "xxe-basic",
    "unserialize-basic",
}

# 明显的完整 payload 片段；知识库只允许写排查方向，不允许出现这些
FORBIDDEN = [
    "<script",
    "alert(",
    "union select",
    "or 1=1",
    "../",
    "file://",
    "php://",
    "sleep(",
    "whoami",
]


def test_list_pikachu_points_is_public(raw_client):
    response = raw_client.get("/api/lab/kb?lab=pikachu")
    assert response.status_code == 200
    body = response.json()
    assert body["lab"] == "pikachu"
    assert body["count"] >= 30
    assert any(item["point"] == "sqli-numeric" for item in body["points"])


def test_get_sqli_numeric_entry(raw_client):
    response = raw_client.get("/api/lab/kb?lab=pikachu&point=sqli-numeric")
    assert response.status_code == 200
    entry = response.json()
    assert entry["point"] == "sqli-numeric"
    assert entry["lab"] == "pikachu"
    assert entry["source"] == "vul/sqli/sqli_id.php"
    assert entry["principle"]
    assert entry["entry_hint"]
    assert entry["check"]


def test_missing_point_returns_friendly_404(raw_client):
    response = raw_client.get("/api/lab/kb?lab=pikachu&point=not-exist")
    assert response.status_code == 404
    detail = response.json()["detail"]
    assert "未找到关卡" in detail
    assert "sqli-numeric" in detail


def test_unknown_lab_returns_404(raw_client):
    response = raw_client.get("/api/lab/kb?lab=dvwa&point=sqli-numeric")
    assert response.status_code == 404
    assert "暂无靶场" in response.json()["detail"]


def test_kb_covers_required_levels():
    points = {entry["point"] for entry in load_kb()}
    assert REQUIRED_POINTS <= points


def test_kb_has_no_obvious_payloads():
    for entry in load_kb():
        text = f"{entry['principle']} {entry['entry_hint']} {entry['check']}".lower()
        for bad in FORBIDDEN:
            assert bad not in text, f"{entry['point']} 含有疑似 payload: {bad}"


def test_kb_json_is_valid_array():
    data = json.loads(KB_FILE.read_text(encoding="utf-8"))
    assert isinstance(data, list)
    assert len(data) >= 30
