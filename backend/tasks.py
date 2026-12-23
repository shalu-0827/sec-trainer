# 引导式实训任务卡：把"学习路径"翻译成可执行的步骤、关键操作、注意事项和自检点。
# 三个演示目标使用人工编写的任务卡；其他目标根据图谱自动生成通用任务卡。
import re

from backend.algorithm import learning_path, node_index
from backend.models import GraphData

# 每个场景推荐的免费/公开靶场。只写学习与授权练习入口，不提供攻击载荷。
SCENE_LABS = {
    "web": [
        {
            "title": "PortSwigger Web Security Academy",
            "url": "https://portswigger.net/web-security",
            "note": "免费在线靶场，按漏洞类型分实验，适合边学边练",
        },
        {
            "title": "DVWA",
            "url": "https://github.com/digininja/DVWA",
            "note": "本地搭建的经典 Web 漏洞靶场，可调难度",
        },
        {
            "title": "OWASP Juice Shop",
            "url": "https://owasp.org/www-project-juice-shop/",
            "note": "现代 Web 应用靶场，覆盖注入、XSS、越权等",
        },
    ],
    "intranet": [
        {
            "title": "TryHackMe",
            "url": "https://tryhackme.com/",
            "note": "提供引导式内网/AD 房间，适合按步骤练习",
        },
        {
            "title": "Hack The Box Academy",
            "url": "https://academy.hackthebox.com/",
            "note": "体系化渗透课程与实验环境，需注册",
        },
        {
            "title": "VulnHub",
            "url": "https://www.vulnhub.com/",
            "note": "可下载的靶机镜像，本地虚拟机练习",
        },
    ],
    "malware": [
        {
            "title": "ANY.RUN",
            "url": "https://any.run/",
            "note": "在线沙箱，可在隔离环境观察样本行为",
        },
        {
            "title": "REMnux",
            "url": "https://remnux.org/",
            "note": "恶意代码分析专用 Linux 发行版",
        },
        {
            "title": "VirusTotal",
            "url": "https://www.virustotal.com/",
            "note": "样本哈希/文件查询与多引擎检测结果",
        },
    ],
}

DISCLAIMER = "仅限课程授权靶场或你拥有明确授权的环境；不要对真实站点、内网或他人设备进行测试。"


def _step(title: str, goal: str, actions: list[str], cautions: list[str], check: str) -> dict:
    return {
        "title": title,
        "goal": goal,
        "actions": actions,
        "cautions": cautions,
        "check": check,
    }


# 人工编写的任务卡：内容更具体，答辩演示优先用这三个目标
TASK_CARDS = {
    "SQL注入": {
        "scene": "web",
        "summary": "从数据库与 SQL 语法出发，理解注入的本质，再在授权靶场完成识别、验证与防御闭环。",
        "steps": [
            _step(
                "认识数据库与 SQL 语法",
                "看懂 SELECT、WHERE、UNION，理解“数据”和“语句”的边界。",
                ["阅读「数据库基础」「SQL语法」节点", "在授权靶场完成基础查询练习"],
                ["不要对真实站点测试", "不要在查询中使用他人的真实数据"],
                "能解释参数化查询为什么能阻断注入。",
            ),
            _step(
                "理解 HTTP 请求与注入点",
                "知道参数从哪里进入后端，以及为什么 Web 表单是常见入口。",
                ["用浏览器开发者工具观察 GET/POST 参数", "在 DVWA 低难度环境定位一个输入点"],
                ["只观察自己有权访问的请求", "不要保存或传播他人的会话数据"],
                "能画出一条“表单参数 → 后端查询”的路径。",
            ),
            _step(
                "区分注入类型",
                "能区分联合查询、报错、布尔盲注、时间盲注的观察差异。",
                ["在 PortSwigger Academy 完成 SQLi 入门实验", "记录每种类型的判断依据"],
                ["实验只在靶场账号内进行", "不要构造破坏数据的语句"],
                "能说出三种注入在页面回显上的区别。",
            ),
            _step(
                "设计防御与验证",
                "把“会打”转成“会防”，理解参数化、最小权限、输入校验的边界。",
                ["把示例查询改成参数化查询", "给数据库账号最小权限", "对输入做类型与长度校验"],
                ["不能只靠前端校验", "错误信息不要暴露数据库细节"],
                "能写出参数化查询的伪代码，并解释每一层防御的作用。",
            ),
            _step(
                "综合自检",
                "用做题和复述检验自己是否真的理解。",
                ["完成 3 道进阶题", "写一段“如果我是开发/运维，怎么防”的笔记"],
                ["正确率低于 80% 时回到「SQL语法」补基础"],
                "能用自己的话讲清“注入的本质是数据与代码边界被打破”。",
            ),
        ],
    },
    "域渗透": {
        "scene": "intranet",
        "summary": "按“信息收集 → 漏洞利用 → 提权 → 横向 → 域控”的攻击链学习，同时理解每一步的检测与防御。",
        "steps": [
            _step(
                "网络基础与授权边界",
                "理解 IP、端口、服务与内网拓扑，明确什么环境可以练。",
                ["复习「计算机网络基础」", "画出实验环境的网段与主机角色"],
                ["只在自己的虚拟机或授权靶场练习", "不要扫描学校/公司真实内网"],
                "能说明本次实验的授权范围和隔离措施。",
            ),
            _step(
                "信息收集与端口扫描",
                "能根据端口与服务推断攻击面，而不是盲目尝试。",
                ["在 TryHackMe 引导房间完成信息收集任务", "记录端口、服务、版本与判断依据"],
                ["扫描前确认授权", "控制扫描强度，避免影响靶场以外的主机"],
                "能根据扫描结果列出 3 个优先排查方向。",
            ),
            _step(
                "漏洞利用与权限提升",
                "理解“拿到低权限”之后如何合法地验证提权路径。",
                ["完成一个靶机的低权限到高权限练习", "记录每一步的前置条件与失败原因"],
                ["不要使用未授权的真实目标", "提权后不要修改系统关键配置"],
                "能解释 Windows/Linux 权限模型与至少一种提权思路。",
            ),
            _step(
                "凭据窃取与横向移动",
                "理解凭据为什么是内网渗透的核心，以及如何检测异常登录。",
                ["在 AD 靶场完成一次横向移动演练", "对照日志找出可检测的行为特征"],
                ["演练结束立即销毁实验凭据", "不要复制真实环境的哈希/票据"],
                "能说出至少两种横向移动的检测信号。",
            ),
            _step(
                "域环境与 Kerberos",
                "理解 AD、TGT/ST 与票据伪造的原理和防御。",
                ["学习「活动目录基础」「Kerberos认证」", "在靶场完成票据相关实验"],
                ["只在隔离域环境操作", "不要对真实域控发起请求"],
                "能讲清 TGT 与 ST 的区别，以及票据伪造的前提。",
            ),
            _step(
                "检测与防御",
                "把攻击链映射到检测点，形成蓝队视角。",
                ["为每一步写出日志/流量检测点", "给出至少 3 条加固建议"],
                ["不要把攻击步骤写成可直接用于未授权目标的教程"],
                "能画一张“攻击链 ↔ 检测点”对照表。",
            ),
        ],
    },
    "加壳与脱壳": {
        "scene": "malware",
        "summary": "从 PE 结构与汇编基础出发，先判断是否加壳，再在隔离环境完成静态/动态分析与脱壳验证。",
        "steps": [
            _step(
                "操作系统与 PE 结构",
                "理解进程、内存、节区、导入表，能看懂一个 PE 文件的骨架。",
                ["复习「操作系统原理」「PE文件结构」", "用 PE-bear 打开一个无害样本观察节区"],
                ["样本只放在隔离虚拟机", "不要双击运行未知样本"],
                "能说出 .text/.data/.rsrc 和导入表的作用。",
            ),
            _step(
                "汇编与逆向基础",
                "能借助反汇编工具读懂函数调用与关键跳转。",
                ["复习「x86汇编语言」", "用 Ghidra 打开示例程序并定位 main"],
                ["不要在联网环境分析可疑样本", "不要执行未确认安全的代码"],
                "能解释一段简单汇编的输入、输出与跳转。",
            ),
            _step(
                "加壳原理与壳识别",
                "能通过节区名、熵值、入口点异常判断是否加壳。",
                ["学习「加壳原理」", "对比加壳前后样本的节区与熵值"],
                ["只使用课程提供的样本", "不要在分析机保存真实恶意样本"],
                "能给出“疑似加壳”的至少两条证据。",
            ),
            _step(
                "静态与动态分析",
                "先静态看结构，再动态看行为，避免一上来就运行。",
                ["用静态工具记录导入函数与字符串", "在沙箱/隔离虚拟机观察进程、文件、注册表行为"],
                ["动态分析必须断网或使用受控网络", "操作前打快照"],
                "能列出样本的 3 个可疑行为及其证据。",
            ),
            _step(
                "脱壳与验证",
                "理解脱壳的目标是恢复可分析的原始代码，而不是“跑起来”。",
                ["在隔离环境完成一次脱壳练习", "对比脱壳前后的入口点与节区"],
                ["只在授权样本上操作", "不要传播脱壳后的样本"],
                "能说明脱壳成功的判断依据。",
            ),
        ],
    },
}


# 通用任务卡：根据图谱的前置层级自动生成，保证任意目标都有可执行的步骤
def _generic_card(graph: GraphData, target: str) -> dict:
    target_id = next((n.id for n in graph.nodes if n.name == target), None)
    if target_id is None:
        return {
            "scene": graph.scene,
            "summary": f"图中没有找到目标「{target}」，请先重新生成图谱。",
            "steps": [],
        }
    layers = learning_path(graph, target_id, set())
    nodes = node_index(graph)
    ordered = [nodes[nid] for layer in layers for nid in layer]
    if not ordered:
        ordered = [nodes[target_id]]
    steps = []
    for node in ordered:
        caution = [DISCLAIMER]
        if node.difficulty >= 4:
            caution.append("该知识点难度较高，建议先在低难度靶场完成基础练习。")
        steps.append(
            _step(
                f"掌握「{node.name}」",
                f"理解 {node.name} 的核心概念，能说明它在攻防中的作用。",
                [
                    f"阅读「{node.name}」的讲解与资料",
                    "完成该知识点的习题，正确率争取达到 80%",
                    "用自己的话写 2-3 句笔记，并举一个场景例子",
                ],
                caution,
                f"不看资料也能解释「{node.name}」，并答对相关习题。",
            )
        )
    steps.append(
        _step(
            "综合自检",
            f"把前置知识串起来，回到目标「{target}」完成一次完整复述。",
            ["按顺序复述每个前置知识点", "完成目标知识点的进阶题", "记录仍然卡住的环节"],
            [DISCLAIMER],
            "能独立讲清“为什么学这些前置，才能学目标”。",
        )
    )
    return {
        "scene": graph.scene,
        "summary": f"按依赖顺序完成 {len(ordered)} 个前置知识点，再回到目标做综合自检。",
        "steps": steps,
    }


def build_task_card(graph: GraphData, target: str) -> dict:
    curated = TASK_CARDS.get(target)
    if curated:
        card = {
            "target": target,
            "source": "curated",
            "scene": curated["scene"],
            "summary": curated["summary"],
            "steps": curated["steps"],
        }
    else:
        generic = _generic_card(graph, target)
        card = {
            "target": target,
            "source": "generated",
            "scene": generic["scene"] or graph.scene,
            "summary": generic["summary"],
            "steps": generic["steps"],
        }
    scene = card["scene"] or "web"
    card["labs"] = SCENE_LABS.get(scene, SCENE_LABS["web"])
    card["disclaimer"] = DISCLAIMER
    for index, step in enumerate(card["steps"], start=1):
        step["index"] = index
    return card
# 计划项与任务卡步骤的宽松匹配：只按名称/标题/核心词做子串判断，宁缺勿误。
_COMMON_SUFFIXES = ("基础", "协议", "语法", "原理", "技术", "结构", "文件", "语言", "分析", "方法")


def _norm_text(value: str) -> str:
    return re.sub(r"\s+", "", value or "").lower()


def _core_name(name: str) -> str:
    core = _norm_text(name)
    changed = True
    while changed:
        changed = False
        for suffix in _COMMON_SUFFIXES:
            if core.endswith(suffix) and len(core) - len(suffix) >= 2:
                core = core[: -len(suffix)]
                changed = True
                break
    return core


def _match_step(name: str, steps: list[dict]) -> dict | None:
    normalized = _norm_text(name)
    if len(normalized) < 2:
        return None
    core = _core_name(name)
    for step in steps:
        hay = _norm_text(
            " ".join(
                [
                    str(step.get("title", "")),
                    str(step.get("goal", "")),
                    *[str(item) for item in step.get("actions", [])],
                    *[str(item) for item in step.get("cautions", [])],
                ]
            )
        )
        title = _norm_text(str(step.get("title", "")))
        if normalized in hay:
            return step
        if title and len(title) >= 2 and title in normalized:
            return step
        if len(core) >= 2 and core in hay:
            return step
    return None


# 只给计划项叠加 task_step；build_learning_schedule 本身保持纯函数不变。
def attach_task_steps(plan: dict, card: dict) -> dict:
    steps = card.get("steps", []) or []
    if not steps:
        return plan
    for day in plan.get("days", []) or []:
        for item in day.get("items", []) or []:
            step = _match_step(str(item.get("name", "")), steps)
            if step is not None and step.get("index") is not None:
                item["task_step"] = {
                    "index": step["index"],
                    "title": step.get("title", ""),
                }
    return plan