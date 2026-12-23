QUESTIONS = [
    {
        "stem": "SQL 注入的本质是什么？",
        "options": ["使用参数化查询", "用户输入被拼接进 SQL 改变了语义", "对数据库加密存储", "限制数据库权限"],
        "answer": 1,
        "explanation": "注入的本质是用户输入拼接进 SQL 后改变了原有语义。",
        "difficulty": "入门",
    },
    {
        "stem": "防御 SQL 注入的根本方法是？",
        "options": ["前端做输入校验", "参数化查询（预编译）", "隐藏数据库报错", "对请求限速"],
        "answer": 1,
        "explanation": "参数化查询让数据与语句分离，从根本上阻断拼接。",
        "difficulty": "入门",
    },
]

KNOWLEDGE = "测试知识点"


def cache(client):
    return client.post(
        "/api/exercise/cache",
        json={"knowledge_name": KNOWLEDGE, "scene": "web", "questions": QUESTIONS},
    )


def test_cache_and_fetch_hides_answer(client):
    assert cache(client).status_code == 200
    questions = client.get(f"/api/exercise/{KNOWLEDGE}").json()["questions"]
    assert len(questions) == 2
    assert "answer" not in questions[0]


def test_cache_reuses_existing(client):
    cache(client)
    assert cache(client).json()["reused"] is True


def test_submit_grades_correct_and_wrong(client):
    cache(client)
    qid = client.get(f"/api/exercise/{KNOWLEDGE}").json()["questions"][0]["id"]
    good = client.post("/api/exercise/submit", json={"question_id": qid, "choice": 1}).json()
    assert good["correct"] is True
    assert good["answer"] == 1
    bad = client.post("/api/exercise/submit", json={"question_id": qid, "choice": 0}).json()
    assert bad["correct"] is False


def test_wrong_book_tracks_latest_attempt(client):
    cache(client)
    qid = client.get(f"/api/exercise/{KNOWLEDGE}").json()["questions"][0]["id"]

    client.post("/api/exercise/submit", json={"question_id": qid, "choice": 1})
    assert client.get("/api/exercise/wrong").json()["wrong"] == []

    client.post("/api/exercise/submit", json={"question_id": qid, "choice": 0})
    wrong = client.get("/api/exercise/wrong").json()["wrong"]
    assert len(wrong) == 1
    assert wrong[0]["choice"] == 0

    client.post("/api/exercise/submit", json={"question_id": qid, "choice": 1})
    assert client.get("/api/exercise/wrong").json()["wrong"] == []


def test_stats_summarises_accuracy(client):
    cache(client)
    ids = [q["id"] for q in client.get(f"/api/exercise/{KNOWLEDGE}").json()["questions"]]
    client.post("/api/exercise/submit", json={"question_id": ids[0], "choice": 1})
    client.post("/api/exercise/submit", json={"question_id": ids[1], "choice": 0})

    stats = client.get("/api/exercise/stats").json()
    assert stats["total"] == 2
    assert stats["correct"] == 1
    assert stats["accuracy"] == 0.5
    assert stats["by_scene"][0]["scene"] == "web"


def test_exercise_requires_auth(raw_client):
    assert raw_client.get("/api/exercise/wrong").status_code == 401
    assert raw_client.get("/api/exercise/stats").status_code == 401
