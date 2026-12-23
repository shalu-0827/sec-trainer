import hashlib
import json
import secrets
import sqlite3
from contextlib import contextmanager

from backend.config import DB_PATH

DEFAULT_USER = "default"
ROLES = ("student", "teacher", "admin")
DEFAULT_ADMIN_USER = "admin"
DEFAULT_ADMIN_PASSWORD = "admin123"


# 打开 SQLite 连接（返回带列名的结果）。
# 用 contextmanager 保证退出时提交并关闭，避免连接泄漏导致 "database is locked"。
@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


# 初始化数据库：建三张表（图谱缓存 / 资料缓存 / 学习进度）
def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS graph_cache (
                target TEXT PRIMARY KEY,
                graph_data TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS detail_cache (
                knowledge_name TEXT PRIMARY KEY,
                detail_data TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS user_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT DEFAULT 'default',
                knowledge_id TEXT NOT NULL,
                mastered INTEGER DEFAULT 0,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, knowledge_id)
            );
            CREATE TABLE IF NOT EXISTS graph_corrections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target TEXT NOT NULL,
                from_name TEXT NOT NULL,
                to_name TEXT NOT NULL,
                action TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(target, from_name, to_name)
            );
            CREATE TABLE IF NOT EXISTS edge_labels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target TEXT NOT NULL,
                from_name TEXT NOT NULL,
                to_name TEXT NOT NULL,
                label TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(target, from_name, to_name)
            );
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'student',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                knowledge_name TEXT NOT NULL,
                scene TEXT DEFAULT '',
                stem TEXT NOT NULL,
                options TEXT NOT NULL,
                answer INTEGER NOT NULL,
                explanation TEXT DEFAULT '',
                difficulty TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                question_id INTEGER NOT NULL,
                choice INTEGER NOT NULL,
                correct INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                username TEXT DEFAULT '',
                action TEXT NOT NULL,
                target TEXT DEFAULT '',
                detail TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        _seed_default_admin(conn)


# 首次初始化时建一个默认管理员，保证系统始终有一个可登录的管理入口
def _seed_default_admin(conn: sqlite3.Connection) -> None:
    row = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()
    if row["n"] > 0:
        return
    salt = secrets.token_hex(16)
    conn.execute(
        "INSERT INTO users (username, password_hash, salt, role) VALUES (?, ?, ?, ?)",
        (DEFAULT_ADMIN_USER, _hash_password(DEFAULT_ADMIN_PASSWORD, salt), salt, "admin"),
    )


# 保存（或覆盖）一张图谱到缓存
def save_graph(target: str, graph_data: dict) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO graph_cache (target, graph_data) VALUES (?, ?)",
            (target, json.dumps(graph_data, ensure_ascii=False)),
        )


# 从缓存读取一张图谱
def get_graph(target: str) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT graph_data FROM graph_cache WHERE target = ?", (target,)
        ).fetchone()
    return json.loads(row["graph_data"]) if row else None


# 列出已缓存图谱的目标名称（供前端输入框做自动补全）
def list_graph_targets() -> list[str]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT target FROM graph_cache ORDER BY created_at DESC, target"
        ).fetchall()
    return [row["target"] for row in rows]


# 保存某个知识点的资料到缓存
def save_detail(knowledge_name: str, detail_data: dict) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO detail_cache (knowledge_name, detail_data) VALUES (?, ?)",
            (knowledge_name, json.dumps(detail_data, ensure_ascii=False)),
        )


# 从缓存读取某个知识点的资料
def get_detail(knowledge_name: str) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT detail_data FROM detail_cache WHERE knowledge_name = ?",
            (knowledge_name,),
        ).fetchone()
    return json.loads(row["detail_data"]) if row else None


# 读取某用户已掌握的知识点列表
def get_progress(user_id: str = DEFAULT_USER) -> list[str]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT knowledge_id FROM user_progress WHERE user_id = ? AND mastered = 1",
            (user_id,),
        ).fetchall()
    return [row["knowledge_id"] for row in rows]


# 切换某用户某知识点的掌握状态，返回切换后是否"已掌握"
def toggle_progress(knowledge_id: str, user_id: str = DEFAULT_USER) -> bool:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT mastered FROM user_progress WHERE user_id = ? AND knowledge_id = ?",
            (user_id, knowledge_id),
        ).fetchone()
        if row:
            new_value = 1 - row["mastered"]
            conn.execute(
                "UPDATE user_progress SET mastered = ?, updated_at = CURRENT_TIMESTAMP WHERE user_id = ? AND knowledge_id = ?",
                (new_value, user_id, knowledge_id),
            )
        else:
            new_value = 1
            conn.execute(
                "INSERT INTO user_progress (user_id, knowledge_id, mastered) VALUES (?, ?, ?)",
                (user_id, knowledge_id, new_value),
            )
    return bool(new_value)


# 清空某用户的所有进度
def reset_progress(user_id: str = DEFAULT_USER) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM user_progress WHERE user_id = ?", (user_id,))


# 修改缓存图谱的依赖边（add=True 加边，False 删边），返回修改后的图
def update_graph_edge(target: str, from_id: str, to_id: str, add: bool) -> dict | None:
    graph = get_graph(target)
    if graph is None:
        return None
    edges = graph.get("edges", [])
    new_edges = [e for e in edges if not (e.get("from") == from_id and e.get("to") == to_id)]
    if add:
        new_edges.append({"from": from_id, "to": to_id})
    graph["edges"] = new_edges
    save_graph(target, graph)
    return graph


# 记录一条人工修正（action 为 "add" 或 "remove"）。
# 同一条边被反复修正时，只保留最新动作（INSERT OR REPLACE）——这就是"反馈"。
def save_correction(target: str, from_name: str, to_name: str, action: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO graph_corrections (target, from_name, to_name, action) "
            "VALUES (?, ?, ?, ?)",
            (target, from_name, to_name, action),
        )


# 读取某个目标下用户做过的全部人工修正
def get_corrections(target: str) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT from_name, to_name, action FROM graph_corrections "
            "WHERE target = ? ORDER BY created_at, id",
            (target,),
        ).fetchall()
    return [
        {"from": row["from_name"], "to": row["to_name"], "action": row["action"]}
        for row in rows
    ]


# 清空某个目标下的人工修正记录
def clear_corrections(target: str) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM graph_corrections WHERE target = ?", (target,))


# 把历史人工修正叠加到一张（通常是新生成的）图上，实现"反馈驱动图谱迭代"。
# 先执行所有删除，再执行添加；添加的边要求两端节点都存在且不是自环。
def apply_corrections(target: str, graph: dict) -> dict:
    corrections = get_corrections(target)
    if not corrections:
        return graph
    node_ids = {node.get("id") for node in graph.get("nodes", [])}
    edges = list(graph.get("edges", []))
    for correction in corrections:
        src, dst = correction["from"], correction["to"]
        edges = [e for e in edges if not (e.get("from") == src and e.get("to") == dst)]
        if correction["action"] == "add" and src in node_ids and dst in node_ids and src != dst:
            edges.append({"from": src, "to": dst})
    result = dict(graph)
    result["edges"] = edges
    return result


# 记录人工对一条边的判定：label 为 "correct"（确认正确）或 "wrong"（确认错误）。
# 这是"主动学习"里的人工标注结果，供检索验证时回流使用。
def save_edge_label(target: str, from_name: str, to_name: str, label: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO edge_labels (target, from_name, to_name, label) "
            "VALUES (?, ?, ?, ?)",
            (target, from_name, to_name, label),
        )


# 读取某目标下的人工标注：{(from, to): label}
def get_edge_labels(target: str) -> dict[tuple[str, str], str]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT from_name, to_name, label FROM edge_labels WHERE target = ?",
            (target,),
        ).fetchall()
    return {(row["from_name"], row["to_name"]): row["label"] for row in rows}


# 清空某目标下的人工标注
def clear_edge_labels(target: str) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM edge_labels WHERE target = ?", (target,))


# ---------- 账号与权限（学员 / 教师 / 管理员） ----------


# 口令加盐哈希：pbkdf2-hmac-sha256，迭代 10 万次，避免明文/弱哈希存储
def _hash_password(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 100_000
    ).hex()


# 对外暴露的用户信息（不含口令哈希与盐）
def _public_user(row: sqlite3.Row) -> dict:
    return {"id": row["id"], "username": row["username"], "role": row["role"]}


# 创建用户；用户名重复或角色非法时抛 ValueError
def create_user(username: str, password: str, role: str = "student") -> dict:
    username = username.strip()
    if role not in ROLES:
        raise ValueError("非法角色")
    salt = secrets.token_hex(16)
    with get_connection() as conn:
        exists = conn.execute(
            "SELECT 1 FROM users WHERE username = ?", (username,)
        ).fetchone()
        if exists:
            raise ValueError("用户名已存在")
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, salt, role) VALUES (?, ?, ?, ?)",
            (username, _hash_password(password, salt), salt, role),
        )
        uid = cur.lastrowid
    return {"id": uid, "username": username, "role": role}


# 校验用户名口令；成功返回公开用户信息，失败返回 None
def authenticate(username: str, password: str) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username.strip(),)
        ).fetchone()
    if row is None:
        return None
    if _hash_password(password, row["salt"]) != row["password_hash"]:
        return None
    return _public_user(row)


# 罗列全部用户（供教师 / 管理员查看，不含敏感字段）
def list_users() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, username, role, created_at FROM users ORDER BY id"
        ).fetchall()
    return [
        {
            "id": row["id"],
            "username": row["username"],
            "role": row["role"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]


# 修改用户角色（管理员操作）
def set_user_role(user_id: int, role: str) -> None:
    if role not in ROLES:
        raise ValueError("非法角色")
    with get_connection() as conn:
        conn.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))


# 登录成功后签发一个随机会话令牌
def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO sessions (token, user_id) VALUES (?, ?)", (token, user_id)
        )
    return token


# 按 id 取用户（教师 / 管理员查看某学员报告时用）
def get_user_by_id(user_id: int) -> dict | None:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _public_user(row) if row else None


# 按令牌取用户；令牌无效返回 None
def get_user_by_token(token: str) -> dict | None:
    if not token:
        return None
    with get_connection() as conn:
        row = conn.execute(
            "SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ?",
            (token,),
        ).fetchone()
    return _public_user(row) if row else None


# 登出：删除会话令牌
def delete_session(token: str) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))


# ---------- 习题与错题本 ----------


# 把 questions 表的一行转成对外字典（options 从 JSON 还原）
def _question_row(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "knowledge_name": row["knowledge_name"],
        "scene": row["scene"],
        "stem": row["stem"],
        "options": json.loads(row["options"]),
        "answer": row["answer"],
        "explanation": row["explanation"],
        "difficulty": row["difficulty"],
    }


# 保存一批题目（含答案），返回落库后的题目（带 id）
def save_questions(knowledge_name: str, scene: str, questions: list[dict]) -> list[dict]:
    stored: list[dict] = []
    with get_connection() as conn:
        for question in questions:
            cur = conn.execute(
                "INSERT INTO questions (knowledge_name, scene, stem, options, answer, explanation, difficulty) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    knowledge_name,
                    scene,
                    question["stem"],
                    json.dumps(question["options"], ensure_ascii=False),
                    question["answer"],
                    question.get("explanation", ""),
                    question.get("difficulty", ""),
                ),
            )
            stored.append(
                {
                    "id": cur.lastrowid,
                    "knowledge_name": knowledge_name,
                    "scene": scene,
                    "stem": question["stem"],
                    "options": question["options"],
                    "answer": question["answer"],
                    "explanation": question.get("explanation", ""),
                    "difficulty": question.get("difficulty", ""),
                }
            )
    return stored


# 取某知识点下已缓存的题目（含答案，供后端批改）
def get_questions(knowledge_name: str) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM questions WHERE knowledge_name = ? ORDER BY id",
            (knowledge_name,),
        ).fetchall()
    return [_question_row(row) for row in rows]


# 按 id 取单题
def get_question(question_id: int) -> dict | None:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM questions WHERE id = ?", (question_id,)
        ).fetchone()
    return _question_row(row) if row else None


# 记录一次作答
def record_attempt(user_id: str, question_id: int, choice: int, correct: bool) -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO attempts (user_id, question_id, choice, correct) VALUES (?, ?, ?, ?)",
            (user_id, question_id, choice, 1 if correct else 0),
        )


# 错题本：每个题目取该用户最近一次作答，只保留做错的
def get_wrong_questions(user_id: str) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT q.*, a.choice AS choice
            FROM attempts a
            JOIN questions q ON q.id = a.question_id
            JOIN (
                SELECT question_id, MAX(id) AS mid
                FROM attempts WHERE user_id = ?
                GROUP BY question_id
            ) latest ON latest.question_id = a.question_id AND latest.mid = a.id
            WHERE a.user_id = ? AND a.correct = 0
            ORDER BY a.id DESC
            """,
            (user_id, user_id),
        ).fetchall()
    result = []
    for row in rows:
        item = _question_row(row)
        item["choice"] = row["choice"]
        result.append(item)
    return result


# 答题统计：总题数 / 正确数 / 正确率 / 分场景表现（供成绩评估与实训报告使用）
def get_exercise_stats(user_id: str) -> dict:
    with get_connection() as conn:
        summary = conn.execute(
            "SELECT COUNT(*) AS total, COALESCE(SUM(correct), 0) AS correct "
            "FROM attempts WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        scene_rows = conn.execute(
            "SELECT q.scene AS scene, COUNT(*) AS total, COALESCE(SUM(a.correct), 0) AS correct "
            "FROM attempts a JOIN questions q ON q.id = a.question_id "
            "WHERE a.user_id = ? GROUP BY q.scene",
            (user_id,),
        ).fetchall()
        difficulty_rows = conn.execute(
            "SELECT q.difficulty AS difficulty, COUNT(*) AS total, COALESCE(SUM(a.correct), 0) AS correct "
            "FROM attempts a JOIN questions q ON q.id = a.question_id "
            "WHERE a.user_id = ? GROUP BY q.difficulty",
            (user_id,),
        ).fetchall()
        scene_count = conn.execute(
            "SELECT COUNT(DISTINCT q.scene) AS scenes "
            "FROM attempts a JOIN questions q ON q.id = a.question_id "
            "WHERE a.user_id = ?",
            (user_id,),
        ).fetchone()
    total = summary["total"]
    correct = summary["correct"]
    return {
        "total": total,
        "correct": correct,
        "accuracy": round(correct / total, 3) if total else 0.0,
        "scenes": scene_count["scenes"] if scene_count else 0,
        "by_scene": [
            {
                "scene": row["scene"],
                "total": row["total"],
                "correct": row["correct"],
                "accuracy": round(row["correct"] / row["total"], 3) if row["total"] else 0.0,
            }
            for row in scene_rows
        ],
        "by_difficulty": [
            {
                "difficulty": row["difficulty"] or "未标注",
                "total": row["total"],
                "correct": row["correct"],
                "accuracy": round(row["correct"] / row["total"], 3) if row["total"] else 0.0,
            }
            for row in difficulty_rows
        ],
    }


# ---------- 实训日志（操作审计） ----------


# 记一条操作日志：谁、做了什么、针对哪个目标、补充说明
def log_activity(user: dict, action: str, target: str = "", detail: str = "") -> None:
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO activity_logs (user_id, username, action, target, detail) "
            "VALUES (?, ?, ?, ?, ?)",
            (str(user["id"]), user.get("username", ""), action, target, detail),
        )


# 读取日志：不传 user_id 则返回全部（教师 / 管理员），否则只看某个用户
def get_logs(user_id: str | None = None, limit: int = 100) -> list[dict]:
    with get_connection() as conn:
        if user_id is None:
            rows = conn.execute(
                "SELECT * FROM activity_logs ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM activity_logs WHERE user_id = ? ORDER BY id DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
    return [
        {
            "id": row["id"],
            "user_id": row["user_id"],
            "username": row["username"],
            "action": row["action"],
            "target": row["target"],
            "detail": row["detail"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]
