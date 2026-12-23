# 皮卡丘靶场关卡级知识库：只存教学引导，不存可直接提交的完整 payload。
# 知识库文件放在 corpus/pikachu/kb.json，按关卡 point 检索。
import json
from pathlib import Path

from backend.config import BASE_DIR

KB_FILE = BASE_DIR / "corpus" / "pikachu" / "kb.json"
_cache: list[dict] | None = None
_cache_mtime: float | None = None


def load_kb() -> list[dict]:
    """读取知识库；文件变化时自动重新加载，便于边改边验证。"""
    global _cache, _cache_mtime
    if not KB_FILE.exists():
        _cache = []
        _cache_mtime = None
        return _cache

    mtime = KB_FILE.stat().st_mtime
    if _cache is None or mtime != _cache_mtime:
        data = json.loads(KB_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("pikachu/kb.json 顶层必须是数组")
        _cache = data
        _cache_mtime = mtime
    return _cache


def _entries_for_lab(lab: str) -> list[dict]:
    key = (lab or "").strip().lower()
    return [entry for entry in load_kb() if entry.get("lab", "").lower() == key]


def get_lab_entry(lab: str, point: str) -> dict | None:
    """按 lab + point 精确取一条关卡知识；找不到返回 None。"""
    key = (point or "").strip()
    for entry in _entries_for_lab(lab):
        if entry.get("point") == key:
            return entry
    return None


def list_lab_points(lab: str) -> list[dict]:
    """列出某个靶场的全部关卡，供前端下拉框/调试使用。"""
    return [
        {
            "point": entry.get("point", ""),
            "title": entry.get("title", ""),
            "category": entry.get("category", ""),
        }
        for entry in _entries_for_lab(lab)
    ]
