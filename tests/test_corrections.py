import backend.database as database


def test_save_get_clear_corrections(temp_db):
    database.save_correction("目标", "A", "B", "add")
    database.save_correction("目标", "C", "D", "remove")
    corrections = database.get_corrections("目标")
    assert {c["from"] for c in corrections} == {"A", "C"}

    database.clear_corrections("目标")
    assert database.get_corrections("目标") == []


def test_same_edge_correction_is_overwritten(temp_db):
    database.save_correction("目标", "A", "B", "add")
    database.save_correction("目标", "A", "B", "remove")
    corrections = database.get_corrections("目标")
    assert len(corrections) == 1
    assert corrections[0]["action"] == "remove"


def test_apply_corrections_reapplies_feedback(temp_db):
    database.save_correction("目标", "A", "B", "add")
    database.save_correction("目标", "A", "C", "remove")
    fresh_graph = {
        "target": "目标",
        "nodes": [{"id": "A", "name": "A"}, {"id": "B", "name": "B"}, {"id": "C", "name": "C"}],
        "edges": [{"from": "A", "to": "C"}],
    }
    result = database.apply_corrections("目标", fresh_graph)
    edges = {(e["from"], e["to"]) for e in result["edges"]}
    assert ("A", "B") in edges
    assert ("A", "C") not in edges


def test_apply_corrections_skips_dangling_add(temp_db):
    database.save_correction("目标", "A", "不存在", "add")
    fresh_graph = {"target": "目标", "nodes": [{"id": "A", "name": "A"}], "edges": []}
    result = database.apply_corrections("目标", fresh_graph)
    assert result["edges"] == []
