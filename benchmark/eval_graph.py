# 人工标注评测基准：对比"大模型生成的图谱"与"人工标注的 gold 标准"，
# 量化节点集与依赖边集的 precision / recall / F1，验证大模型知识组织能力。
#
# 关键修正：gold 里的边用"节点 id"，生成图里的边用"节点名称"。
# 两边必须都解析成"节点名称"再比较，否则边级指标会恒为 0。
#
# 用法（在项目根目录下，用后端 venv 运行）：
#   .venv\Scripts\python.exe benchmark\eval_graph.py                 # 评测所有 gold_*.json
#   .venv\Scripts\python.exe benchmark\eval_graph.py SQL注入          # 只评测指定目标
#   .venv\Scripts\python.exe benchmark\eval_graph.py --selftest      # 自检指标逻辑
#
# 生成结果来源：优先读 benchmark\generated_<target>.json；没有则从后端缓存 data.db 读取。
# 评测前先在系统里用 AI 生成对应目标的图谱，否则读到的是预置演示图。

import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

# 名称归一化：去掉括号里的补充说明、标点和空白，再转小写。
# 这样 "SQL注入（联合查询）" 与 "SQL注入" 视为同一知识点。
_PARENTHETICAL = re.compile(r"[（(][^）)]*[）)]")
_PUNCTUATION = re.compile(r"[\s，。、；：,.;:·\-—_/\[\]【】\"'“”‘’]")


def _canonical(name: str) -> str:
    text = _PARENTHETICAL.sub("", str(name))
    return _PUNCTUATION.sub("", text).lower()


def _name_of(node: dict) -> str:
    return _canonical(node.get("name", ""))


def _id_to_name(graph: dict) -> dict:
    return {node.get("id"): _name_of(node) for node in graph.get("nodes", [])}


def _edge_set(graph: dict) -> set:
    """把边统一解析成 (起点名称, 终点名称)，这样 gold 与预测才可比。"""
    names = _id_to_name(graph)
    edges = set()
    for edge in graph.get("edges", []):
        src = names.get(edge.get("from"), edge.get("from"))
        dst = names.get(edge.get("to"), edge.get("to"))
        if src is not None and dst is not None:
            edges.add((str(src).strip(), str(dst).strip()))
    return edges


def _node_set(graph: dict) -> set:
    return {_name_of(node) for node in graph.get("nodes", []) if _name_of(node)}


def load_gold_files() -> list[dict]:
    return [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted((BASE / "benchmark").glob("gold_*.json"))
    ]


def load_generated(target: str) -> dict:
    generated_file = BASE / "benchmark" / f"generated_{target}.json"
    if generated_file.exists():
        return json.loads(generated_file.read_text(encoding="utf-8"))
    import backend.database as db

    graph = db.get_graph(target)
    if graph is None:
        raise FileNotFoundError(f"缓存中也没有 target={target} 的图")
    print(f"[提示] 未找到 benchmark/generated_{target}.json，改用 data.db 缓存图谱；"
          f"若尚未用 AI 重新生成，指标反映的是预置演示图，不代表模型真实表现。")
    return graph


def _prf(gold: set, pred: set, tp: int | None = None) -> dict:
    tp = len(gold & pred) if tp is None else tp
    precision = tp / len(pred) if pred else 0.0
    recall = tp / len(gold) if gold else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "tp": tp,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
    }


def _char_jaccard(a: str, b: str) -> float:
    sa, sb = set(a), set(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def _greedy_match(gold: set, pred: set, sim, threshold: float) -> int:
    """贪心一对一匹配，用于"宽松"指标：不要求名称完全相同，只要足够相似。"""
    pred_list = list(pred)
    used = [False] * len(pred_list)
    matched = 0
    for g in gold:
        best_i, best_score = -1, -1.0
        for i, p in enumerate(pred_list):
            if used[i]:
                continue
            score = sim(g, p)
            if score > best_score:
                best_score, best_i = score, i
        if best_i >= 0 and best_score >= threshold:
            used[best_i] = True
            matched += 1
    return matched


def _edge_sim(a, b) -> float:
    return min(_char_jaccard(a[0], b[0]), _char_jaccard(a[1], b[1]))


def metrics(gold: dict, pred: dict, relaxed_threshold: float = 0.5) -> dict:
    gold_nodes, pred_nodes = _node_set(gold), _node_set(pred)
    gold_edges, pred_edges = _edge_set(gold), _edge_set(pred)
    node_hits = _greedy_match(gold_nodes, pred_nodes, _char_jaccard, relaxed_threshold)
    edge_hits = _greedy_match(gold_edges, pred_edges, _edge_sim, relaxed_threshold)
    return {
        "gold_target": gold.get("target"),
        "pred_target": pred.get("target"),
        "nodes": _prf(gold_nodes, pred_nodes),
        "edges": _prf(gold_edges, pred_edges),
        "nodes_relaxed": _prf(gold_nodes, pred_nodes, node_hits),
        "edges_relaxed": _prf(gold_edges, pred_edges, edge_hits),
        "gold_nodes": len(gold_nodes),
        "pred_nodes": len(pred_nodes),
        "gold_edges": len(gold_edges),
        "pred_edges": len(pred_edges),
    }


def print_report(target: str, m: dict) -> None:
    print(f"== target: {target} ==")
    print(
        f"  节点(严格)  gold={m['gold_nodes']} pred={m['pred_nodes']} "
        f"P={m['nodes']['precision']} R={m['nodes']['recall']} F1={m['nodes']['f1']}"
    )
    print(
        f"  边(严格)    gold={m['gold_edges']} pred={m['pred_edges']} "
        f"P={m['edges']['precision']} R={m['edges']['recall']} F1={m['edges']['f1']}"
    )
    print(
        f"  节点(宽松)  P={m['nodes_relaxed']['precision']} "
        f"R={m['nodes_relaxed']['recall']} F1={m['nodes_relaxed']['f1']}"
    )
    print(
        f"  边(宽松)    P={m['edges_relaxed']['precision']} "
        f"R={m['edges_relaxed']['recall']} F1={m['edges_relaxed']['f1']}"
    )


def evaluate(gold: dict) -> dict:
    pred = load_generated(gold["target"])
    return metrics(gold, pred)


def selftest() -> None:
    """用合成数据验证指标逻辑：完全命中应为 1.0，gold 用 id、预测用名称也能对齐。"""
    gold = {
        "target": "t",
        "nodes": [{"id": "a", "name": "SQL语法"}, {"id": "b", "name": "SQL注入"}],
        "edges": [{"from": "a", "to": "b"}],
    }
    pred = {
        "target": "t",
        "nodes": [{"id": "SQL语法", "name": "SQL语法"}, {"id": "SQL注入", "name": "SQL注入"}],
        "edges": [{"from": "SQL语法", "to": "SQL注入"}],
    }
    m = metrics(gold, pred)
    assert m["edges"]["f1"] == 1.0, m
    assert m["nodes"]["f1"] == 1.0, m

    empty = {"target": "t", "nodes": [], "edges": []}
    assert metrics(gold, empty)["edges"]["f1"] == 0.0
    assert metrics(gold, empty)["nodes"]["recall"] == 0.0
    print("selftest ok：边/节点指标在'id vs 名称'场景下对齐正确")


def main(argv: list[str]) -> None:
    if "--selftest" in argv:
        selftest()
        return

    golds = load_gold_files()
    if argv:
        wanted = set(argv)
        golds = [g for g in golds if g.get("target") in wanted]
    if not golds:
        print("未找到 gold 标注（benchmark/gold_*.json）")
        return

    for gold in golds:
        target = gold.get("target")
        try:
            print_report(target, evaluate(gold))
        except Exception as exc:
            print(f"== target: {target} ==  [跳过] {exc}")


if __name__ == "__main__":
    main(sys.argv[1:])
