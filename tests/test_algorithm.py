from backend.algorithm import (
    dedupe_nodes,
    diagnose,
    learning_path,
    prereq_dist,
    validate_graph,
)
from backend.models import GraphData


def make_graph(nodes, edges):
    return GraphData.model_validate(
        {
            "target": nodes[-1]["name"],
            "nodes": nodes,
            "edges": [{"from": a, "to": b} for a, b in edges],
        }
    )


def node(nid, name, difficulty=1, category=""):
    return {"id": nid, "name": name, "difficulty": difficulty, "category": category}


def test_valid_graph_has_no_errors():
    graph = make_graph(
        [node("a", "网络基础"), node("b", "SQL注入")],
        [("a", "b")],
    )
    assert validate_graph(graph) == []


def test_cycle_is_rejected():
    graph = make_graph(
        [node("a", "A"), node("b", "B")],
        [("a", "b"), ("b", "a")],
    )
    assert "存在环" in validate_graph(graph)


def test_self_loop_is_rejected():
    graph = make_graph([node("a", "A")], [("a", "a")])
    assert "存在自环" in validate_graph(graph)


def test_dangling_edge_is_rejected():
    graph = make_graph([node("a", "A"), node("b", "B")], [("a", "missing")])
    assert "存在悬空边" in validate_graph(graph)


def test_missing_target_is_rejected():
    graph = make_graph([node("a", "A")], [])
    graph.target = "不存在"
    assert "图中缺少目标知识点" in validate_graph(graph)


def test_dedupe_merges_same_name_and_drops_self_loop():
    graph = GraphData.model_validate(
        {
            "target": "目标",
            "nodes": [node("id1", "SQL语法"), node("id2", "SQL语法"), node("id3", "目标")],
            "edges": [
                {"from": "id1", "to": "id2"},
                {"from": "id1", "to": "id3"},
                {"from": "id1", "to": "id3"},
            ],
        }
    )
    result = dedupe_nodes(graph)
    assert len(result.nodes) == 2
    assert len(result.edges) == 1
    assert {e.from_ for e in result.edges} == {"SQL语法"}


def test_prereq_dist_counts_depth_from_target():
    graph = make_graph(
        [node("a", "网络基础"), node("b", "信息收集"), node("c", "域渗透")],
        [("a", "b"), ("b", "c")],
    )
    dist = prereq_dist(graph, "c")
    assert dist == {"b": 1, "a": 2}


def test_learning_path_layers_deepest_first():
    graph = make_graph(
        [node("a", "网络基础", 1), node("b", "信息收集", 2), node("c", "域渗透", 3)],
        [("a", "b"), ("b", "c")],
    )
    layers = learning_path(graph, "c", set())
    names = [[n for n in layer] for layer in layers]
    assert names == [["a"], ["b"]]


def test_diagnose_marks_critical_when_depended_on_twice():
    # a 被 b、c 依赖（>=2）→ 关键缺失
    graph = make_graph(
        [
            node("a", "网络基础", 1),
            node("b", "信息收集", 2),
            node("c", "权限提升", 2),
            node("d", "域渗透", 3),
        ],
        [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")],
    )
    result = diagnose(graph, "d", set())
    assert "网络基础" in result["critical"]
    assert result["missing_count"] == 3
