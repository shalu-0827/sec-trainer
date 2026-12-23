from backend.models import GraphData
from backend.retrieval import (
    build_learning_schedule,
    build_review_queue,
    load_segments,
    verify_edges,
)


def make_graph(nodes, edges, target=None):
    return GraphData.model_validate(
        {
            "target": target or nodes[-1],
            "nodes": [{"id": n, "name": n, "difficulty": 1} for n in nodes],
            "edges": [{"from": a, "to": b} for a, b in edges],
        }
    )


def test_load_segments_splits_paragraphs(tmp_path):
    corpus = tmp_path / "c.txt"
    corpus.write_text(
        "SQL注入源于用户输入被拼接进查询语句，学习前需要先掌握SQL语法。\n\n"
        "XSS与CSRF是常见的Web前端漏洞，防御需要输出编码与会话令牌校验。\n\n"
        "太短\n",
        encoding="utf-8",
    )
    segments = load_segments(tmp_path)
    assert len(segments) == 2
    assert all(len(segment["text"]) >= 20 for segment in segments)


def test_verify_edges_finds_paragraph_evidence():
    graph = make_graph(["SQL语法", "SQL注入"], [("SQL语法", "SQL注入")])
    segments = [
        {"source": "a.txt", "text": "SQL注入需要先理解SQL语法，才能看懂注入点与语句闭合方式。"},
        {"source": "b.txt", "text": "XSS与CSRF属于前端漏洞，同属Web安全但与注入无关。"},
    ]
    result = verify_edges(graph, segments)
    assert result["edges"][0]["corroborated"] is True
    assert result["edges"][0]["source"] == "a.txt"
    assert result["corpus_chars"] > 0


def test_verify_edges_marks_absent_pair_low_confidence():
    graph = make_graph(["区块链", "SQL注入"], [("区块链", "SQL注入")])
    segments = [{"source": "a.txt", "text": "SQL注入需要先理解SQL语法，才能看懂注入点。"}]
    result = verify_edges(graph, segments)
    assert result["edges"][0]["corroborated"] is False
    assert len(result["low_confidence"]) == 1


def test_verify_edges_respects_human_labels():
    graph = make_graph(["区块链", "SQL注入"], [("区块链", "SQL注入")])
    segments = [{"source": "a.txt", "text": "SQL注入需要先理解SQL语法，才能看懂注入点。"}]
    result = verify_edges(
        graph, segments, human_labels={("区块链", "SQL注入"): "correct"}
    )
    assert result["edges"][0]["corroborated"] is True
    assert result["edges"][0]["confidence"] == 1.0
    assert result["edges"][0]["human"] == "correct"


def test_build_review_queue_orders_by_uncertainty():
    graph = make_graph(
        ["SQL语法", "SQL注入", "区块链"],
        [("SQL语法", "SQL注入"), ("区块链", "SQL注入")],
    )
    segments = [{"source": "a.txt", "text": "SQL注入需要先理解SQL语法，才能看懂注入点。"}]
    result = build_review_queue(graph, segments)
    assert result["queue"][0]["from"] == "区块链"
    assert result["queue"][0]["uncertainty"] == 1.0
    assert result["labeled"] == 0


def test_learning_schedule_prunes_mastered_and_adds_reviews():
    graph = make_graph(
        ["数据库基础", "SQL语法", "SQL注入"],
        [("数据库基础", "SQL语法"), ("SQL语法", "SQL注入")],
    )
    schedule = build_learning_schedule(graph, "SQL注入", {"数据库基础"})
    learned = [item["name"] for day in schedule["days"] for item in day["items"] if item["type"] == "learn"]
    assert "数据库基础" not in learned
    assert "SQL语法" in learned
    reviews = [item for day in schedule["days"] for item in day["items"] if item["type"] == "review"]
    assert reviews, "应安排遗忘曲线复习"
