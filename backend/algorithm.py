from collections import deque

from backend.models import Edge, GraphData, Node


# 去掉名称首尾空格，作为统一标识
def normalize_name(name: str) -> str:
    return name.strip()


# 把边列表整理成"前置 → 后续"的邻接表
def build_adjacency(graph: GraphData) -> dict[str, list[str]]:
    adj: dict[str, list[str]] = {}
    for edge in graph.edges:
        adj.setdefault(edge.from_, []).append(edge.to)
    return adj


# 归一化图：同名节点合并、去重边、丢弃自环边
def dedupe_nodes(graph: GraphData) -> GraphData:
    merged: dict[str, Node] = {}
    id_to_name: dict[str, str] = {}
    for node in graph.nodes:
        name = normalize_name(node.name)
        existing = merged.get(name)
        if existing is None or (not existing.category and node.category):
            merged[name] = node.model_copy(update={"name": name, "id": name})
        id_to_name[node.id] = name
    seen_edges: set[tuple[str, str]] = set()
    edges: list[Edge] = []
    for edge in graph.edges:
        f = id_to_name.get(edge.from_, edge.from_)
        t = id_to_name.get(edge.to, edge.to)
        if f == t or (f, t) in seen_edges:
            continue
        seen_edges.add((f, t))
        edges.append(Edge(from_=f, to=t))
    return GraphData(
        target=graph.target,
        nodes=list(merged.values()),
        edges=edges,
        scene=graph.scene,
    )


# 用 DFS 检测图中是否存在环（有环则学习顺序走不完）
def find_cycle(graph: GraphData) -> list[str] | None:
    adj = build_adjacency(graph)
    WHITE, GRAY, BLACK = 0, 1, 2
    color: dict[str, int] = {node.id: WHITE for node in graph.nodes}
    stack: list[str] = []

    def dfs(node_id: str) -> bool:
        color[node_id] = GRAY
        stack.append(node_id)
        for neighbor in adj.get(node_id, []):
            if color.get(neighbor, WHITE) == GRAY:
                return True
            if color.get(neighbor, WHITE) == WHITE and dfs(neighbor):
                return True
        stack.pop()
        color[node_id] = BLACK
        return False

    for node in graph.nodes:
        if color[node.id] == WHITE and dfs(node.id):
            return stack
    return None


# 校验图谱合法性：缺目标/无节点/自环/悬空边/有环 → 返回错误列表（对应 422）
def validate_graph(graph: GraphData) -> list[str]:
    errors: list[str] = []
    if not normalize_name(graph.target):
        errors.append("缺少目标")
    if not graph.nodes:
        errors.append("图中没有知识点")
    target_name = normalize_name(graph.target)
    node_ids = {node.id for node in graph.nodes}
    node_names = {normalize_name(node.name) for node in graph.nodes}
    if target_name not in node_names:
        errors.append("图中缺少目标知识点")
    for edge in graph.edges:
        if edge.from_ == edge.to:
            errors.append("存在自环")
        if edge.from_ not in node_ids or edge.to not in node_ids:
            errors.append("存在悬空边")
    if find_cycle(graph):
        errors.append("存在环")
    return errors


# 从目标反向 BFS，算出每个前置知识"离目标有几层"
def prereq_dist(graph: GraphData, target_id: str) -> dict[str, int]:
    reverse: dict[str, list[str]] = {}
    for edge in graph.edges:
        reverse.setdefault(edge.to, []).append(edge.from_)
    dist: dict[str, int] = {}
    seen = {target_id}
    queue: deque[tuple[str, int]] = deque([(target_id, 0)])
    while queue:
        node_id, depth = queue.popleft()
        for prereq in reverse.get(node_id, []):
            if prereq not in seen:
                seen.add(prereq)
                dist[prereq] = depth + 1
                queue.append((prereq, depth + 1))
    return dist


# 把节点列表变成 id → 节点 的字典，方便查找
def node_index(graph: GraphData) -> dict[str, Node]:
    return {node.id: node for node in graph.nodes}


# 生成学习路径：按"离目标层数"从深到浅分层，同层内按难度/重要性排序
def learning_path(
    graph: GraphData, target_id: str, mastered_names: set[str]
) -> list[list[str]]:
    dist = prereq_dist(graph, target_id)
    nodes = node_index(graph)
    missing = [nid for nid in dist if nodes[nid].name not in mastered_names]
    layers: dict[int, list[str]] = {}
    for nid in missing:
        layers.setdefault(dist[nid], []).append(nid)

    def dependents_within_graph(nid: str) -> int:
        return sum(1 for to in build_adjacency(graph).get(nid, []) if to in dist)

    result: list[list[str]] = []
    for depth in sorted(layers, reverse=True):
        layer = sorted(
            layers[depth],
            key=lambda nid: (
                nodes[nid].difficulty,
                -dependents_within_graph(nid),
                nodes[nid].name,
            ),
        )
        result.append(layer)
    return result


# 诊断：统计缺失知识、找出"关键缺失"（被很多知识点依赖的），给出推荐学习顺序
def diagnose(
    graph: GraphData, target_id: str, mastered_names: set[str]
) -> dict:
    dist = prereq_dist(graph, target_id)
    nodes = node_index(graph)
    missing = {nid for nid in dist if nodes[nid].name not in mastered_names}
    adj = build_adjacency(graph)
    counts: dict[str, int] = {}
    for nid in missing:
        counts[nid] = sum(1 for to in adj.get(nid, []) if to in missing)
    critical = sorted(
        (nid for nid in missing if counts[nid] >= 2),
        key=lambda nid: -counts[nid],
    )
    others = sorted(
        (nid for nid in missing if counts[nid] < 2),
        key=lambda nid: nodes[nid].difficulty,
    )
    recommended = critical + others
    return {
        "missing_count": len(missing),
        "critical": [nodes[nid].name for nid in critical],
        "recommended": [nodes[nid].name for nid in recommended],
    }


# 按名称找到目标节点的 id
def find_target_id(graph: GraphData, target_name: str) -> str | None:
    name = normalize_name(target_name)
    for node in graph.nodes:
        if node.name == name:
            return node.id
    return None
