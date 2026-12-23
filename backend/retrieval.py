# 检索增强验证：用"课程库"(语料) 交叉核验大模型生成的依赖边，降低幻觉。
# 做法：把语料切成段落，对每条依赖边检索"同时提到前后两个概念、且距离最近"的段落，
# 用该段落的接近程度作为置信度。属于词法检索（无嵌入模型），但比整篇共现更精确、可溯源。
import re
from collections import deque
from pathlib import Path

from backend.algorithm import learning_path, node_index
from backend.config import BASE_DIR
from backend.models import GraphData

CORPUS_DIR = BASE_DIR / "corpus"


def _norm(term: str) -> str:
    # 去掉空白并小写，便于匹配
    return "".join(term.split()).lower()


def _positions(text_lower: str, term: str) -> list[int]:
    term_n = _norm(term)
    if len(term_n) < 2:
        return []
    poses = []
    start = 0
    while True:
        i = text_lower.find(term_n, start)
        if i == -1:
            break
        poses.append(i)
        start = i + max(1, len(term_n))
    return poses


# 把一个语料文件切成"段落"列表；遇到空行或 "===== 文件：xxx =====" 标题就断开
def _iter_segments(raw: str, source: str):
    buffer: list[str] = []
    for line in raw.splitlines():
        stripped = line.strip()
        heading = re.match(r"^=+\s*文件[:：]\s*(.+?)\s*=+$", stripped)
        if heading:
            if buffer:
                yield {"source": source, "text": "\n".join(buffer).strip()}
                buffer = []
            source = heading.group(1).strip()
            continue
        if not stripped:
            if buffer:
                yield {"source": source, "text": "\n".join(buffer).strip()}
                buffer = []
            continue
        buffer.append(stripped)
    if buffer:
        yield {"source": source, "text": "\n".join(buffer).strip()}


# 读取 corpus/ 下所有 .txt，切成段落（过滤太短的碎片）
def load_segments(corpus_dir: Path | None = None) -> list[dict]:
    corpus_dir = corpus_dir or CORPUS_DIR
    segments: list[dict] = []
    if not corpus_dir.exists():
        return segments
    for path in sorted(corpus_dir.glob("*.txt")):
        raw = path.read_text(encoding="utf-8", errors="ignore")
        for segment in _iter_segments(raw, path.name):
            if len(segment["text"]) >= 20:
                segments.append(segment)
    return segments


# 对一条边，检索"证据最强"的段落，返回 (置信度, 来源)
def _best_evidence(a: str, b: str, segments: list[dict], window: int) -> tuple[float, str | None]:
    best = 0.0
    best_source: str | None = None
    for segment in segments:
        text_lower = segment["text"].lower()
        pa = _positions(text_lower, a)
        pb = _positions(text_lower, b)
        if not pa or not pb:
            continue
        # 同一段落内两词越近，说明这段更可能同时在讲它们的关系
        distance = min(abs(x - y) for x in pa for y in pb)
        confidence = max(0.0, 1.0 - distance / window)
        if confidence > best:
            best = confidence
            best_source = segment["source"]
    return best, best_source


def verify_edges(
    graph: GraphData,
    segments: list[dict],
    window: int = 300,
    threshold: float = 0.3,
    human_labels: dict[tuple[str, str], str] | None = None,
) -> dict:
    """逐条边计算"依赖 A→B 是否在课程库里有段落级证据"。

    若该边已有人工标注，则人工判定优先（correct→置信度 1，wrong→置信度 0），
    体现"人工反馈回流到验证环节"。
    """
    human_labels = human_labels or {}
    nodes = node_index(graph)
    results = []
    low = []
    seen = set()
    corpus_chars = sum(len(segment["text"]) for segment in segments)
    for edge in graph.edges:
        key = (edge.from_, edge.to)
        if key in seen:
            continue
        seen.add(key)
        label = human_labels.get(key)
        if label == "correct":
            confidence, source, corroborated = 1.0, "人工确认", True
        elif label == "wrong":
            confidence, source, corroborated = 0.0, "人工否决", False
        else:
            if edge.from_ not in nodes or edge.to not in nodes:
                confidence, source = 0.0, None
            else:
                confidence, source = _best_evidence(
                    nodes[edge.from_].name, nodes[edge.to].name, segments, window
                )
            corroborated = confidence >= threshold
        results.append(
            {
                "from": edge.from_,
                "to": edge.to,
                "confidence": round(confidence, 3),
                "corroborated": corroborated,
                "source": source,
                "human": label,
            }
        )
        if not corroborated:
            low.append(
                {"from": edge.from_, "to": edge.to, "confidence": round(confidence, 3)}
            )
    return {
        "edges": results,
        "low_confidence": low,
        "corpus_chars": corpus_chars,
        "segments": len(segments),
    }


def build_review_queue(
    graph: GraphData,
    segments: list[dict],
    human_labels: dict[tuple[str, str], str] | None = None,
    top_k: int = 8,
    window: int = 300,
    threshold: float = 0.3,
) -> dict:
    """主动学习的"采样"环节：挑出语料证据最弱（最不确定）且尚未人工标注的边，
    请用户确认或纠错。不确定性 = 1 - 检索置信度。"""
    human_labels = human_labels or {}
    report = verify_edges(graph, segments, window, threshold, human_labels)
    pending = [
        edge for edge in report["edges"] if (edge["from"], edge["to"]) not in human_labels
    ]
    pending.sort(key=lambda edge: edge["confidence"])
    queue = [
        {**edge, "uncertainty": round(1 - edge["confidence"], 3)}
        for edge in pending[:top_k]
    ]
    return {
        "queue": queue,
        "total_edges": len(report["edges"]),
        "labeled": len(human_labels),
    }


def build_learning_schedule(
    graph: GraphData,
    target_id: str,
    mastered_names: set[str],
    difficulty_cap: int = 6,
    review_intervals: list[int] | None = None,
) -> dict:
    """个性化排程：按掌握度剪枝 + 遗忘曲线间隔复习 + 认知负荷均衡。
    返回 days: [{day, items:[{name, type}]}]，type∈{learn, review}。"""
    if review_intervals is None:
        review_intervals = [1, 3, 7]
    nodes = node_index(graph)
    layers = learning_path(graph, target_id, mastered_names)
    order = [nid for layer in layers for nid in layer]

    # 认知负荷均衡：每天难度和不超过 difficulty_cap
    day_assign: list[dict] = []
    cur = {"learn": [], "load": 0}
    for nid in order:
        d = nodes[nid].difficulty
        if cur["learn"] and cur["load"] + d > difficulty_cap:
            day_assign.append(cur)
            cur = {"learn": [], "load": 0}
        cur["learn"].append(nid)
        cur["load"] += d
    if cur["learn"]:
        day_assign.append(cur)

    # 遗忘曲线：学习后第 +1 / +3 / +7 天安排复习
    items_by_day: dict[int, list[dict]] = {}
    for di, day in enumerate(day_assign):
        day_no = di + 1
        items_by_day.setdefault(day_no, [])
        for nid in day["learn"]:
            items_by_day[day_no].append({"name": nodes[nid].name, "type": "learn"})
            for iv in review_intervals:
                rd = day_no + iv
                items_by_day.setdefault(rd, [])
                items_by_day[rd].append({"name": nodes[nid].name, "type": "review"})

    days = [{"day": d, "items": items_by_day[d]} for d in sorted(items_by_day)]
    total_items = sum(len(d["items"]) for d in days)
    return {
        "days": days,
        "stats": {"learn_days": len(day_assign), "items": total_items, "cap": difficulty_cap},
    }
