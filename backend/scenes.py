# 实训场景注册表：场景定义放在 corpus/scenes.json，每个场景对应 corpus/<id>/ 下的语料。
# 场景可动态扩展（新增 json 条目 + 新建同名语料目录即可），对应课设要求的"实训场景动态更新"。
import json
from pathlib import Path

from backend.config import BASE_DIR

CORPUS_DIR = BASE_DIR / "corpus"
SCENES_FILE = CORPUS_DIR / "scenes.json"


# 读取场景清单；文件缺失时返回空结构，保证服务不崩
def load_scenes() -> dict:
    if not SCENES_FILE.exists():
        return {"scenes": [], "default": ""}
    data = json.loads(SCENES_FILE.read_text(encoding="utf-8"))
    scenes = data.get("scenes", [])
    default = data.get("default") or (scenes[0]["id"] if scenes else "")
    return {"scenes": scenes, "default": default}


# 返回所有场景（供前端渲染场景选择器）
def list_scenes() -> list[dict]:
    return load_scenes()["scenes"]


# 默认场景 id
def default_scene() -> str:
    return load_scenes()["default"]


# 判断场景是否存在
def scene_exists(scene_id: str) -> bool:
    return any(scene["id"] == scene_id for scene in list_scenes())


# 场景对应的语料目录
def scene_corpus_dir(scene_id: str) -> Path:
    return CORPUS_DIR / scene_id


# 把请求传入的场景名归一化：空 / 不存在时回落到默认场景
def resolve_scene(scene_id: str | None) -> str:
    if scene_id and scene_exists(scene_id):
        return scene_id
    return default_scene()
