def flatten(plan):
    return [item for day in plan["days"] for item in day["items"]]


def find_item(items, name):
    return next(item for item in items if item["name"] == name)


def test_sql_injection_plan_attaches_task_steps(client):
    plan = client.get("/api/plan/SQL注入").json()
    items = flatten(plan)

    database = find_item(items, "数据库基础")
    assert database["task_step"] == {
        "index": 1,
        "title": "认识数据库与 SQL 语法",
    }

    sql_syntax = find_item(items, "SQL语法")
    assert sql_syntax["task_step"]["index"] == 1

    http = find_item(items, "HTTP协议")
    assert http["task_step"] == {
        "index": 2,
        "title": "理解 HTTP 请求与注入点",
    }


def test_unmatched_item_has_no_task_step(client):
    plan = client.get("/api/plan/SQL注入").json()
    items = flatten(plan)
    # Web服务器 不出现在 SQL注入 的任务卡步骤文本里，按“宁缺勿误”不应硬凑
    web_server = find_item(items, "Web服务器")
    assert "task_step" not in web_server


def test_plan_keeps_original_shape(client):
    plan = client.get("/api/plan/SQL注入").json()
    assert "days" in plan
    assert "stats" in plan
    for day in plan["days"]:
        assert "day" in day
        for item in day["items"]:
            assert item["type"] in ("learn", "review")
            assert item["name"]


def test_generic_task_card_steps_attach_to_plan(client):
    payload = {
        "target": "自定义计划目标",
        "nodes": [
            {"id": "基础A", "name": "基础A", "difficulty": 1},
            {"id": "自定义计划目标", "name": "自定义计划目标", "difficulty": 3},
        ],
        "edges": [{"from": "基础A", "to": "自定义计划目标"}],
        "scene": "web",
    }
    assert client.post("/api/graph/cache", json=payload).status_code == 200
    plan = client.get("/api/plan/自定义计划目标").json()
    items = flatten(plan)
    assert items
    base = find_item(items, "基础A")
    assert base["task_step"] == {"index": 1, "title": "掌握「基础A」"}
