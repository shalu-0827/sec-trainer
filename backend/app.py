import socket
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.algorithm import (
    dedupe_nodes,
    diagnose,
    find_target_id,
    learning_path,
    node_index,
    validate_graph,
)
from backend.config import (
    BASE_DIR,
    OPECODE_BASE_URL,
    OPECODE_MODEL,
    OPECODE_PASSWORD,
    OPECODE_USERNAME,
)
from backend.database import (
    apply_corrections,
    authenticate,
    clear_corrections,
    clear_edge_labels,
    create_session,
    create_user,
    delete_session,
    get_corrections,
    get_detail,
    get_edge_labels,
    get_exercise_stats,
    get_graph,
    get_logs,
    get_progress,
    get_question,
    get_questions,
    get_user_by_id,
    get_user_by_token,
    get_wrong_questions,
    init_db,
    list_graph_targets,
    list_users,
    log_activity,
    record_attempt,
    reset_progress,
    save_correction,
    save_detail,
    save_edge_label,
    save_graph,
    save_questions,
    set_user_role,
    toggle_progress,
    update_graph_edge,
)
from backend.models import (
    CreateUserPayload,
    DetailCachePayload,
    EdgeLabelPayload,
    EdgePayload,
    ExerciseCachePayload,
    ExerciseSubmit,
    GraphData,
    LoginPayload,
    ProgressToggle,
    RegisterPayload,
    RoleUpdatePayload,
    TutorLogPayload,
)
from backend.grading import build_report
from backend.lab_kb import get_lab_entry, list_lab_points
from backend.tasks import attach_task_steps, build_task_card
from backend.retrieval import (
    build_learning_schedule,
    build_review_queue,
    load_segments,
    verify_edges,
)
from backend.scenes import default_scene, list_scenes, resolve_scene, scene_corpus_dir
from backend.seed import seed_demo
from backend.compliance import compliance_notice


@asynccontextmanager
# 应用启动时初始化数据库（建表 + 首次创建默认管理员 + 预置演示数据）
async def lifespan(app: FastAPI):
    init_db()
    seed_demo()
    yield


app = FastAPI(title="sec-trainer 网络攻防实训智能导教系统", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# 从 Authorization: Bearer <token> 解析当前登录用户；无效则 401
def current_user(authorization: str = Header(default="")) -> dict:
    token = authorization[7:].strip() if authorization.startswith("Bearer ") else ""
    user = get_user_by_token(token)
    if user is None:
        raise HTTPException(status_code=401, detail="未登录或登录已过期")
    return user


# 角色守卫工厂：只有指定角色（学员 / 教师 / 管理员）可访问
def require_role(*roles: str):
    def dependency(user: dict = Depends(current_user)) -> dict:
        if user["role"] not in roles:
            raise HTTPException(status_code=403, detail="权限不足")
        return user

    return dependency


def _token_of(authorization: str) -> str:
    return authorization[7:].strip() if authorization.startswith("Bearer ") else ""


# ---------- 健康检查（无需登录） ----------


@app.get("/api/health")
# 供启动脚本 / 监控判断后端是否就绪
def health() -> dict:
    return {"ok": True}


@app.get("/api/disclaimer")
# 合法使用与合规声明：无需登录，登录页与帮助弹窗统一展示；对应课程目标 2（法律伦理制约因素）
def read_disclaimer() -> dict:
    return compliance_notice()


# 收集本机局域网 IPv4 地址（用于"手机访问"二维码）
def _lan_ips() -> list[str]:
    ips: set[str] = set()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        ips.add(sock.getsockname()[0])
    except OSError:
        pass
    finally:
        sock.close()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127."):
                ips.add(ip)
    except OSError:
        pass
    return sorted(ips)


@app.get("/api/network")
# 返回手机/平板可访问的局域网地址；前端用它生成二维码
def read_network(request: Request, user: dict = Depends(current_user)) -> dict:
    port = request.url.port or 80
    return {"urls": [f"http://{ip}:{port}" for ip in _lan_ips()]}


# ---------- 账号与权限 ----------


@app.post("/api/auth/register")
# 注册：自助注册一律为"学员"角色
def register(payload: RegisterPayload) -> dict:
    try:
        user = create_user(payload.username, payload.password, "student")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    token = create_session(user["id"])
    log_activity(user, "注册账号")
    return {"token": token, "user": user}


@app.post("/api/auth/login")
# 登录：校验口令，成功签发会话令牌
def login(payload: LoginPayload) -> dict:
    user = authenticate(payload.username, payload.password)
    if user is None:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    token = create_session(user["id"])
    log_activity(user, "登录系统")
    return {"token": token, "user": user}


@app.post("/api/auth/logout")
# 登出：删除当前会话令牌
def logout(authorization: str = Header(default="")) -> dict:
    token = _token_of(authorization)
    user = get_user_by_token(token)
    if user is not None:
        log_activity(user, "退出登录")
    delete_session(token)
    return {"ok": True}


@app.get("/api/auth/me")
# 返回当前登录用户（前端刷新时用它校验令牌是否仍有效）
def me(user: dict = Depends(current_user)) -> dict:
    return {"user": user}


# ---------- AI 直连配置 ----------


@app.get("/api/ai/config")
# 下发前端直连 OpenCode 所需的配置：凭据只保存在 .env / 服务端，不进源码与仓库。
# 必须登录后才能获取，避免未授权访问；彻底隔离需要后端代理，已在设计文档中说明其局限。
def read_ai_config(user: dict = Depends(current_user)) -> dict:
    provider_id, _, model_id = OPECODE_MODEL.partition("/")
    if not model_id:
        provider_id, model_id = "opencode", OPECODE_MODEL
    return {
        "baseUrl": OPECODE_BASE_URL,
        "username": OPECODE_USERNAME,
        "password": OPECODE_PASSWORD,
        "model": {"providerID": provider_id, "modelID": model_id},
    }


# ---------- 教学管理与权限分级 ----------


@app.get("/api/teaching/overview")
# 教师 / 管理员：查看全部用户的角色、已掌握数、答题数与正确率（用于教学评估）
def teaching_overview(user: dict = Depends(require_role("teacher", "admin"))) -> dict:
    users = []
    for item in list_users():
        stats = get_exercise_stats(str(item["id"]))
        users.append(
            {
                **item,
                "mastered": len(get_progress(str(item["id"]))),
                "attempts": stats["total"],
                "accuracy": round(stats["accuracy"] * 100, 1),
            }
        )
    return {"users": users}


@app.post("/api/admin/users")
# 管理员：创建指定角色的用户
def admin_create_user(
    payload: CreateUserPayload, user: dict = Depends(require_role("admin"))
) -> dict:
    try:
        created = create_user(payload.username, payload.password, payload.role)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return {"user": created}


@app.post("/api/admin/users/{user_id}/role")
# 管理员：修改某用户角色
def admin_set_role(
    user_id: int,
    payload: RoleUpdatePayload,
    user: dict = Depends(require_role("admin")),
) -> dict:
    try:
        set_user_role(user_id, payload.role)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return {"ok": True}


# ---------- 习题练习与错题本 ----------


# 对外题目：隐藏正确答案，避免前端直接暴露
def _public_question(question: dict) -> dict:
    return {
        "id": question["id"],
        "knowledge_name": question["knowledge_name"],
        "scene": question["scene"],
        "stem": question["stem"],
        "options": question["options"],
        "difficulty": question["difficulty"],
    }


@app.get("/api/exercise/wrong")
# 错题本：当前用户最近一次做错的题目（含正确答案与解析）
def read_wrong(user: dict = Depends(current_user)) -> dict:
    return {"wrong": get_wrong_questions(str(user["id"]))}


@app.get("/api/exercise/stats")
# 答题统计：总题数 / 正确率 / 分场景表现（供成绩评估与实训报告使用）
def read_exercise_stats(user: dict = Depends(current_user)) -> dict:
    return get_exercise_stats(str(user["id"]))


@app.get("/api/exercise/{knowledge_name}")
# 取某知识点已缓存的习题（隐藏答案）
def read_exercise(knowledge_name: str, user: dict = Depends(current_user)) -> dict:
    questions = get_questions(knowledge_name)
    if not questions:
        raise HTTPException(status_code=404, detail="该知识点暂无习题")
    return {"questions": [_public_question(q) for q in questions]}


@app.post("/api/exercise/cache")
# 缓存大模型生成的习题；该知识点已有题目则复用，避免重复入库
def cache_exercise(payload: ExerciseCachePayload, user: dict = Depends(current_user)) -> dict:
    existing = get_questions(payload.knowledge_name)
    if existing:
        return {"ok": True, "count": len(existing), "reused": True}
    stored = save_questions(
        payload.knowledge_name, payload.scene, [q.model_dump() for q in payload.questions]
    )
    log_activity(user, "生成习题", payload.knowledge_name, f"{len(stored)} 题 · 场景 {payload.scene}")
    return {"ok": True, "count": len(stored), "reused": False}


@app.post("/api/exercise/submit")
# 提交作答：后端判分并落库，返回对错、正确答案与解析
def submit_exercise(payload: ExerciseSubmit, user: dict = Depends(current_user)) -> dict:
    question = get_question(payload.question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="题目不存在")
    correct = payload.choice == question["answer"]
    record_attempt(str(user["id"]), payload.question_id, payload.choice, correct)
    log_activity(user, "习题作答", question["knowledge_name"], "正确" if correct else "错误")
    return {
        "correct": correct,
        "answer": question["answer"],
        "explanation": question["explanation"],
    }


# ---------- 成绩评估与实训报告 ----------


# 汇总某用户的掌握情况 / 答题统计 / 错题，生成综合报告
def _report_for(user: dict) -> dict:
    mastered = get_progress(str(user["id"]))
    stats = get_exercise_stats(str(user["id"]))
    wrong = get_wrong_questions(str(user["id"]))
    return build_report(user, mastered, stats, len(wrong))


@app.get("/api/grade/report")
# 当前用户的实训成绩与实训报告
def my_report(user: dict = Depends(current_user)) -> dict:
    log_activity(user, "查看实训报告")
    return _report_for(user)


@app.get("/api/grade/report/{user_id}")
# 教师 / 管理员：查看指定学员的实训报告
def user_report(user_id: int, user: dict = Depends(require_role("teacher", "admin"))) -> dict:
    target = get_user_by_id(user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    return _report_for(target)


# ---------- 实训日志（操作审计） ----------


@app.get("/api/logs")
# 当前用户自己的最近操作日志
def my_logs(user: dict = Depends(current_user)) -> dict:
    return {"logs": get_logs(str(user["id"]))}


@app.get("/api/logs/{user_id}")
# 教师 / 管理员：查看指定学员的操作日志（便于指导与评估）
def user_logs(user_id: int, user: dict = Depends(require_role("teacher", "admin"))) -> dict:
    target = get_user_by_id(user_id)
    if target is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    return {"user": target, "logs": get_logs(str(user_id))}


@app.post("/api/tutor/log")
# AI 答疑的操作审计：只记录问题摘要与回答长度，不落库完整回答
def log_tutor(payload: TutorLogPayload, user: dict = Depends(current_user)) -> dict:
    summary = " ".join(payload.question.split())[:80]
    log_activity(
        user,
        "AI答疑",
        payload.target,
        f"{summary}（回答 {len(payload.answer)} 字，场景 {payload.scene or '—'}）",
    )
    return {"ok": True}


# ---------- 实训场景与图谱 ----------


# 取缓存里的图；没有就报 404
def require_graph(target: str) -> dict:
    graph = get_graph(target)
    if graph is None:
        raise HTTPException(status_code=404, detail="目标不存在缓存")
    return graph


# 按场景加载语料段落；场景非法时回落到默认场景
def segments_for(scene_id: str) -> list[dict]:
    return load_segments(scene_corpus_dir(resolve_scene(scene_id)))


@app.get("/api/scenes")
# 返回全部实训场景与默认场景（供前端场景选择器渲染）
def read_scenes(user: dict = Depends(current_user)) -> dict:
    return {"scenes": list_scenes(), "default": default_scene()}


@app.get("/api/targets")
# 已缓存图谱的目标列表：前端输入框用它做自动补全
def read_targets(user: dict = Depends(current_user)) -> dict:
    return {"targets": list_graph_targets()}


@app.post("/api/graph/cache")
# 接收前端发来的图：先去重 → 叠加历史人工修正 → 校验，合格才入库；不合格返回 422（创新点①+③）
def cache_graph(payload: GraphData, user: dict = Depends(current_user)) -> dict:
    normalized = dedupe_nodes(payload)
    if not normalized.scene:
        normalized = normalized.model_copy(update={"scene": default_scene()})
    corrected = apply_corrections(normalized.target, normalized.model_dump(by_alias=True))
    candidate = GraphData.model_validate(corrected)
    errors = validate_graph(candidate)
    if errors:
        raise HTTPException(status_code=422, detail=errors)
    save_graph(normalized.target, corrected)
    log_activity(
        user,
        "生成知识图谱",
        normalized.target,
        f"节点 {len(corrected.get('nodes', []))} / 边 {len(corrected.get('edges', []))}",
    )
    return {
        "ok": True,
        "graph": corrected,
        "applied_corrections": len(get_corrections(normalized.target)),
    }


@app.get("/api/graph/{target}")
# 读取已缓存的图谱
def read_graph(target: str, user: dict = Depends(current_user)) -> dict:
    return require_graph(target)


@app.post("/api/detail/cache")
# 缓存某个知识点的学习资料
def cache_detail(payload: DetailCachePayload, user: dict = Depends(current_user)) -> dict:
    save_detail(payload.knowledge_name, payload.model_dump())
    return {"ok": True}


@app.get("/api/detail/{name}")
# 读取已缓存的知识点资料
def read_detail(name: str, user: dict = Depends(current_user)) -> dict:
    detail = get_detail(name)
    if detail is None:
        raise HTTPException(status_code=404, detail="详情未缓存")
    return detail


@app.get("/api/progress")
# 返回当前用户已掌握的知识点列表
def read_progress(user: dict = Depends(current_user)) -> dict:
    return {"mastered": get_progress(str(user["id"]))}


@app.post("/api/progress/toggle")
# 切换当前用户某个知识点的"已掌握"状态
def toggle(payload: ProgressToggle, user: dict = Depends(current_user)) -> dict:
    mastered = toggle_progress(payload.knowledge_id, str(user["id"]))
    log_activity(user, "标记已掌握" if mastered else "取消已掌握", payload.knowledge_id)
    return {"mastered": mastered}


@app.delete("/api/progress/reset")
# 清空当前用户的所有实训进度
def reset(user: dict = Depends(current_user)) -> dict:
    reset_progress(str(user["id"]))
    return {"ok": True}


@app.get("/api/path/{target}")
# 计算并返回实训步骤指引（分层）
def read_path(target: str, user: dict = Depends(current_user)) -> dict:
    graph = require_graph(target)
    graph_model = GraphData.model_validate(graph)
    target_id = find_target_id(graph_model, target)
    if target_id is None:
        raise HTTPException(status_code=422, detail="图中缺少目标知识点")
    mastered = set(get_progress(str(user["id"])))
    layers = learning_path(graph_model, target_id, mastered)
    names = node_index(graph_model)
    return {"layers": [[names[nid].name for nid in layer] for layer in layers]}


@app.get("/api/lab/kb")
# 皮卡丘关卡级知识库：静态教学材料，不要求登录，方便直接 curl/浏览器验证。
# 传入 point 返回单个关卡；不传 point 返回该靶场的关卡列表。
def read_lab_kb(lab: str = "pikachu", point: str = "") -> dict:
    lab_key = (lab or "").strip().lower()
    point_key = (point or "").strip()
    points = list_lab_points(lab_key)
    if not points:
        raise HTTPException(status_code=404, detail=f"暂无靶场「{lab}」的关卡知识库")
    if not point_key:
        return {"lab": lab_key, "count": len(points), "points": points}
    entry = get_lab_entry(lab_key, point_key)
    if entry is None:
        examples = "、".join(item["point"] for item in points[:8])
        raise HTTPException(
            status_code=404,
            detail=f"未找到关卡「{point_key}」。可用关卡示例：{examples}",
        )
    return entry


@app.get("/api/tasks/{target}")
# 引导式实训任务卡：人工卡片优先，其他目标按前置路径自动生成
def read_tasks(target: str, user: dict = Depends(current_user)) -> dict:
    graph = require_graph(target)
    graph_model = GraphData.model_validate(graph)
    return build_task_card(graph_model, target)


@app.get("/api/diagnose/{target}")
# 计算并返回能力诊断结果（缺失数 / 关键缺失）
def read_diagnose(target: str, user: dict = Depends(current_user)) -> dict:
    graph = require_graph(target)
    graph_model = GraphData.model_validate(graph)
    target_id = find_target_id(graph_model, target)
    if target_id is None:
        raise HTTPException(status_code=422, detail="图中缺少目标知识点")
    mastered = set(get_progress(str(user["id"])))
    return diagnose(graph_model, target_id, mastered)


@app.get("/api/plan/{target}")
# 计算并返回"按天"的实训计划（掌握度剪枝 + 认知负荷均衡 + 遗忘曲线间隔复习）
def read_plan(target: str, user: dict = Depends(current_user)) -> dict:
    graph = require_graph(target)
    graph_model = GraphData.model_validate(graph)
    target_id = find_target_id(graph_model, target)
    if target_id is None:
        raise HTTPException(status_code=422, detail="图中缺少目标知识点")
    mastered = set(get_progress(str(user["id"])))
    plan = build_learning_schedule(graph_model, target_id, mastered)
    card = build_task_card(graph_model, target)
    return attach_task_steps(plan, card)


@app.post("/api/graph/{target}/edge")
# 添加一条依赖边（前端 HITL 纠错）；不合法则 422。同时记入"人工修正"，供重新生成时叠加
def add_edge(target: str, payload: EdgePayload, user: dict = Depends(require_role("teacher", "admin"))) -> dict:
    graph = require_graph(target)
    candidate = dict(graph)
    candidate["edges"] = candidate.get("edges", []) + [
        {"from": payload.from_, "to": payload.to}
    ]
    candidate_graph = GraphData.model_validate(candidate)
    errors = validate_graph(candidate_graph)
    if errors:
        raise HTTPException(status_code=422, detail=errors)
    update_graph_edge(target, payload.from_, payload.to, add=True)
    save_correction(target, payload.from_, payload.to, "add")
    log_activity(user, "纠错：新增依赖边", target, f"{payload.from_} → {payload.to}")
    return {"ok": True, "corrections": len(get_corrections(target))}


@app.delete("/api/graph/{target}/edge")
# 删除一条依赖边（前端 HITL 纠错）。同时记入"人工修正"，供重新生成时叠加
def remove_edge(target: str, payload: EdgePayload, user: dict = Depends(require_role("teacher", "admin"))) -> dict:
    require_graph(target)
    update_graph_edge(target, payload.from_, payload.to, add=False)
    save_correction(target, payload.from_, payload.to, "remove")
    log_activity(user, "纠错：删除依赖边", target, f"{payload.from_} → {payload.to}")
    return {"ok": True, "corrections": len(get_corrections(target))}


@app.get("/api/graph/{target}/corrections")
# 查看某个目标下用户做过的全部人工修正
def read_corrections(target: str, user: dict = Depends(require_role("teacher", "admin"))) -> dict:
    return {"corrections": get_corrections(target)}


@app.delete("/api/graph/{target}/corrections")
# 清空人工修正记录（之后重新生成将不再叠加这些修正）
def reset_corrections(target: str, user: dict = Depends(require_role("teacher", "admin"))) -> dict:
    clear_corrections(target)
    return {"ok": True}


@app.get("/api/graph/{target}/verify")
# 检索增强验证：用所选实训场景的语料核验每条依赖边的真伪，标出低置信边并给出证据来源
def read_verify(target: str, scene: str = "", user: dict = Depends(require_role("teacher", "admin"))) -> dict:
    graph = require_graph(target)
    graph_model = GraphData.model_validate(graph)
    active = resolve_scene(scene or graph_model.scene)
    return verify_edges(
        graph_model, segments_for(active), human_labels=get_edge_labels(target)
    )


@app.get("/api/graph/{target}/review")
# 主动学习（采样）：挑出语料证据最弱、尚未人工标注的依赖边，请用户确认或纠错
def read_review(target: str, scene: str = "", user: dict = Depends(require_role("teacher", "admin"))) -> dict:
    graph = require_graph(target)
    graph_model = GraphData.model_validate(graph)
    active = resolve_scene(scene or graph_model.scene)
    return build_review_queue(graph_model, segments_for(active), get_edge_labels(target))


@app.post("/api/graph/{target}/review")
# 主动学习（标注回流）：提交人工判定；wrong 会同时删除该边并记入纠错，correct 只记标注
def submit_review(target: str, payload: EdgeLabelPayload, user: dict = Depends(require_role("teacher", "admin"))) -> dict:
    require_graph(target)
    if payload.label not in ("correct", "wrong"):
        raise HTTPException(status_code=422, detail="label 必须是 correct 或 wrong")
    save_edge_label(target, payload.from_, payload.to, payload.label)
    log_activity(user, "主动学习标注", target, f"{payload.from_} → {payload.to}：{payload.label}")
    if payload.label == "wrong":
        update_graph_edge(target, payload.from_, payload.to, add=False)
        save_correction(target, payload.from_, payload.to, "remove")
    return {"ok": True, "labeled": len(get_edge_labels(target))}


@app.delete("/api/graph/{target}/review")
# 清空该目标下的人工判定
def reset_review(target: str, user: dict = Depends(require_role("teacher", "admin"))) -> dict:
    clear_edge_labels(target)
    return {"ok": True}


# 把前端静态页面挂到根路径，后端顺便托管网页（创新点②里的"托管"）
app.mount(
    "/",
    StaticFiles(directory=BASE_DIR / "frontend", html=True),
    name="frontend",
)
