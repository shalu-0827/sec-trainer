from benchmark.eval_graph import _edge_set, metrics


def test_edge_set_resolves_node_ids_to_names():
    graph = {
        "target": "t",
        "nodes": [{"id": "a", "name": "导数"}, {"id": "b", "name": "梯度"}],
        "edges": [{"from": "a", "to": "b"}],
    }
    assert _edge_set(graph) == {("导数", "梯度")}


def test_metrics_perfect_match_across_id_and_name():
    gold = {
        "target": "t",
        "nodes": [{"id": "a", "name": "导数"}, {"id": "b", "name": "梯度"}],
        "edges": [{"from": "a", "to": "b"}],
    }
    pred = {
        "target": "t",
        "nodes": [{"id": "导数", "name": "导数"}, {"id": "梯度", "name": "梯度"}],
        "edges": [{"from": "导数", "to": "梯度"}],
    }
    result = metrics(gold, pred)
    assert result["edges"]["f1"] == 1.0
    assert result["nodes"]["f1"] == 1.0


def test_metrics_reports_relaxed_scores():
    gold = {
        "target": "t",
        "nodes": [{"id": "a", "name": "油炸腐竹"}, {"id": "b", "name": "酸笋清洗预处理"}],
        "edges": [{"from": "a", "to": "b"}],
    }
    pred = {
        "target": "t",
        "nodes": [{"id": "炸腐竹", "name": "炸腐竹"}, {"id": "酸笋处理", "name": "酸笋处理"}],
        "edges": [{"from": "炸腐竹", "to": "酸笋处理"}],
    }
    result = metrics(gold, pred)
    assert result["nodes"]["f1"] == 0.0
    assert result["nodes_relaxed"]["f1"] > 0.0
    assert result["edges_relaxed"]["f1"] > 0.0


def test_metrics_counts_partial_overlap():
    gold = {
        "target": "t",
        "nodes": [{"id": "a", "name": "A"}, {"id": "b", "name": "B"}],
        "edges": [{"from": "a", "to": "b"}],
    }
    pred = {
        "target": "t",
        "nodes": [{"id": "A", "name": "A"}, {"id": "C", "name": "C"}],
        "edges": [{"from": "A", "to": "C"}],
    }
    result = metrics(gold, pred)
    assert result["nodes"]["tp"] == 1
    assert result["edges"]["tp"] == 0
    assert result["edges"]["f1"] == 0.0
