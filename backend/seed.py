# 首次初始化时预置的演示数据：三个实训场景各一份示例图谱与题库。
# 目的：即使 AI（OpenCode）服务未启动，系统也能完整演示"图谱 → 诊断 → 习题 → 报告 → 日志"全流程。
from backend.database import (
    create_user,
    get_detail,
    get_exercise_stats,
    get_graph,
    get_logs,
    get_progress,
    get_questions,
    list_users,
    log_activity,
    record_attempt,
    save_detail,
    save_graph,
    save_questions,
    toggle_progress,
)

DEMO_USER = "demo"
DEMO_PASSWORD = "demo123"


def _node(name: str, difficulty: int, category: str) -> dict:
    return {"id": name, "name": name, "difficulty": difficulty, "category": category}


DEMO_GRAPHS = [
    {
        "target": "SQL注入",
        "scene": "web",
        "nodes": [
            _node("数据库基础", 1, "数据库"),
            _node("SQL语法", 2, "数据库"),
            _node("HTTP协议", 2, "Web基础"),
            _node("Web服务器", 1, "Web基础"),
            _node("SQL注入", 4, "Web漏洞"),
        ],
        "edges": [
            {"from": "数据库基础", "to": "SQL语法"},
            {"from": "SQL语法", "to": "SQL注入"},
            {"from": "HTTP协议", "to": "SQL注入"},
            {"from": "Web服务器", "to": "SQL注入"},
        ],
    },
    {
        "target": "域渗透",
        "scene": "intranet",
        "nodes": [
            _node("计算机网络基础", 1, "网络基础"),
            _node("信息收集", 2, "渗透流程"),
            _node("权限提升", 3, "渗透流程"),
            _node("横向移动", 4, "内网渗透"),
            _node("域渗透", 5, "内网渗透"),
        ],
        "edges": [
            {"from": "计算机网络基础", "to": "信息收集"},
            {"from": "信息收集", "to": "权限提升"},
            {"from": "权限提升", "to": "横向移动"},
            {"from": "横向移动", "to": "域渗透"},
        ],
    },
    {
        "target": "加壳与脱壳",
        "scene": "malware",
        "nodes": [
            _node("操作系统原理", 2, "系统基础"),
            _node("汇编语言", 3, "逆向基础"),
            _node("PE文件结构", 3, "逆向基础"),
            _node("加壳与脱壳", 4, "恶意代码分析"),
        ],
        "edges": [
            {"from": "操作系统原理", "to": "PE文件结构"},
            {"from": "汇编语言", "to": "加壳与脱壳"},
            {"from": "PE文件结构", "to": "加壳与脱壳"},
        ],
    },
]


DEMO_QUESTIONS = [
    (
        "SQL注入",
        "web",
        [
            {
                "stem": "SQL 注入产生的根本原因是？",
                "options": [
                    "页面输出未做编码",
                    "用户输入被拼接进 SQL 且未参数化",
                    "没有使用 HTTPS",
                    "数据库没有定期备份",
                ],
                "answer": 1,
                "explanation": "注入的本质是用户输入拼接进 SQL 语句后改变了原有语义，参数化查询可从根本上阻断。",
                "difficulty": "入门",
            },
            {
                "stem": "防御 SQL 注入最有效、最根本的方式是？",
                "options": ["前端做输入校验", "使用参数化查询（预编译）", "隐藏数据库报错信息", "对请求做限速"],
                "answer": 1,
                "explanation": "参数化查询让数据与语句分离，是防御注入的根本手段；其余选项只能缓解或减少信息泄露。",
                "difficulty": "入门",
            },
            {
                "stem": "盲注与联合查询注入最主要的区别是？",
                "options": ["是否需要页面回显数据", "是否需要数据库", "是否需要网络连接", "是否需要登录账号"],
                "answer": 0,
                "explanation": "盲注不依赖页面回显，而是通过真假条件或响应时间推断数据；联合查询注入依赖回显。",
                "difficulty": "进阶",
            },
        ],
    ),
    (
        "域渗透",
        "intranet",
        [
            {
                "stem": "Kerberos 认证中，用于申请服务访问的票据是？",
                "options": ["TGT 与 服务票据（ST）", "Cookie", "JWT", "Session ID"],
                "answer": 0,
                "explanation": "先申请 TGT，再用 TGT 申请服务票据（ST）访问具体服务；伪造票据是域渗透的重要手法。",
                "difficulty": "进阶",
            },
            {
                "stem": "内网横向移动常用的协议/工具是？",
                "options": ["SMB / WMI / PsExec", "SMTP", "FTP", "POP3"],
                "answer": 0,
                "explanation": "横向移动常借助 SMB 共享、WMI 与 PsExec 等远程执行方式，前提是已获取凭据。",
                "difficulty": "进阶",
            },
            {
                "stem": "黄金票据（Golden Ticket）伪造的是？",
                "options": ["KRBTGT 签发的 TGT", "用户明文密码", "数据库账号", "Web 会话 Cookie"],
                "answer": 0,
                "explanation": "获得 KRBTGT 哈希后可伪造任意用户的 TGT，从而持久控制域，属于域渗透的高级手法。",
                "difficulty": "深入",
            },
        ],
    ),
    (
        "加壳与脱壳",
        "malware",
        [
            {
                "stem": "判断样本是否加壳，常见的依据是？",
                "options": ["节区名称、熵值或入口点异常", "文件名的后缀", "程序的图标", "文件大小是否超过 1MB"],
                "answer": 0,
                "explanation": "加壳样本的节区名、熵值与入口点常出现异常，可通过静态分析工具观察。",
                "difficulty": "进阶",
            },
            {
                "stem": "动态分析通常在什么环境中进行？",
                "options": ["隔离的虚拟机 / 沙箱", "生产服务器", "个人手机", "打印机固件"],
                "answer": 0,
                "explanation": "动态分析要运行样本，必须在隔离的虚拟机或沙箱中进行，避免真实环境被感染。",
                "difficulty": "入门",
            },
            {
                "stem": "C2 通信中「心跳」的主要作用是？",
                "options": ["定期向控制端报告存活", "加密本地文件", "删除系统日志", "提升进程权限"],
                "answer": 0,
                "explanation": "远控木马通过周期性心跳向 C2 报告在线状态并获取指令，是流量分析的重要特征。",
                "difficulty": "进阶",
            },
        ],
    ),
]


def _res(title: str, type_: str, url: str, difficulty: str, reason: str) -> dict:
    return {"title": title, "type": type_, "url": url, "difficulty": difficulty, "reason": reason}


# 预置知识点资料：即使 AI 服务未启动，点开知识点也能看到解释与学习资源
DEMO_DETAILS = [
    {
        "knowledge_name": "数据库基础",
        "explanation": "数据库用「表」来存数据，表由行和列组成，主键用于唯一标识一行。它是理解 SQL 语法、进而理解 SQL 注入的前提。",
        "resources": [
            _res("SQL 入门教程", "文章", "https://www.w3schools.com/sql/", "入门", "浅显易懂，适合建立数据库与 SQL 的直观认识"),
        ],
    },
    {
        "knowledge_name": "SQL语法",
        "explanation": "SQL 是操作关系型数据库的标准语言，重点掌握 SELECT、WHERE、UNION 等语句。看懂一条查询在做什么，是理解注入的基础。",
        "resources": [
            _res("SQL 入门教程", "文章", "https://www.w3schools.com/sql/", "入门", "覆盖查询与联合查询等常用语法"),
        ],
    },
    {
        "knowledge_name": "HTTP协议",
        "explanation": "HTTP 是浏览器与服务器通信的协议，请求包含方法、路径和参数。绝大多数 Web 漏洞的攻击面都来自请求参数，因此它是 Web 安全的基础。",
        "resources": [
            _res("MDN · HTTP", "文档", "https://developer.mozilla.org/zh-CN/docs/Web/HTTP", "入门", "权威且系统的 HTTP 参考"),
        ],
    },
    {
        "knowledge_name": "Web服务器",
        "explanation": "Web 服务器负责接收请求、运行脚本（如 PHP/JSP）并返回响应。理解它的解析规则，才能理解文件上传、命令执行等漏洞。",
        "resources": [
            _res("MDN · Web 工作机制", "文档", "https://developer.mozilla.org/zh-CN/docs/Web/HTTP", "入门", "了解请求—响应与服务器角色"),
        ],
    },
    {
        "knowledge_name": "SQL注入",
        "explanation": "SQL 注入是把用户输入拼接进 SQL 语句、改变了查询语义的攻击。它能读取甚至篡改数据库数据，长期位居 Web 安全头号风险。",
        "resources": [
            _res("OWASP Top 10", "标准", "https://owasp.org/www-project-top-ten/", "进阶", "Web 安全风险的权威清单"),
            _res("PortSwigger Web Security Academy", "靶场", "https://portswigger.net/web-security", "进阶", "免费在线靶场，可动手练习注入"),
        ],
    },
    {
        "knowledge_name": "计算机网络基础",
        "explanation": "理解 IP、子网、端口与常见服务的对应关系，是内网渗透信息收集的起点，也是端口扫描的基础。",
        "resources": [
            _res("Cloudflare Learning Center", "文章", "https://www.cloudflare.com/learning/", "入门", "网络与安全基础概念科普"),
        ],
    },
    {
        "knowledge_name": "信息收集",
        "explanation": "渗透的第一步。被动收集（搜索引擎、公开信息）与主动扫描（端口、服务识别）并用，确定目标资产与攻击面。",
        "resources": [
            _res("MITRE ATT&CK", "标准", "https://attack.mitre.org/", "进阶", "攻击战术与技术知识库，含信息收集"),
        ],
    },
    {
        "knowledge_name": "权限提升",
        "explanation": "拿到一个低权限账户后，利用系统配置缺陷或漏洞取得更高权限。Windows 与 Linux 的手法不同，前提是理解操作系统的权限模型。",
        "resources": [
            _res("MITRE ATT&CK · Privilege Escalation", "标准", "https://attack.mitre.org/", "进阶", "提权技术的系统梳理"),
        ],
    },
    {
        "knowledge_name": "横向移动",
        "explanation": "从一台主机转向内网中的另一台主机，通常依赖凭据窃取（哈希、票据），是内网渗透的关键环节。",
        "resources": [
            _res("MITRE ATT&CK · Lateral Movement", "标准", "https://attack.mitre.org/", "深入", "横向移动手法与检测思路"),
        ],
    },
    {
        "knowledge_name": "域渗透",
        "explanation": "内网渗透的高级形态：通过 Kerberos 票据伪造等手段控制域控制器。前提是理解活动目录（AD）结构与 Kerberos 认证流程。",
        "resources": [
            _res("MITRE ATT&CK", "标准", "https://attack.mitre.org/", "深入", "域内攻击战术参考"),
            _res("Microsoft Learn", "文档", "https://learn.microsoft.com/", "深入", "Windows / AD / Kerberos 官方文档"),
        ],
    },
    {
        "knowledge_name": "操作系统原理",
        "explanation": "进程、内存、注册表与文件系统——恶意代码的所有行为，最终都体现在对系统资源的操作上，因此它是恶意代码分析的基础。",
        "resources": [
            _res("Microsoft Learn", "文档", "https://learn.microsoft.com/", "入门", "Windows 系统机制官方文档"),
        ],
    },
    {
        "knowledge_name": "汇编语言",
        "explanation": "理解汇编并用反汇编工具（IDA、Ghidra）还原程序逻辑，是恶意代码静态分析的基础。",
        "resources": [
            _res("Ghidra", "工具", "https://ghidra-sre.org/", "进阶", "开源反汇编与逆向框架，NSA 出品"),
        ],
    },
    {
        "knowledge_name": "PE文件结构",
        "explanation": "PE 是 Windows 可执行文件的格式，掌握节区、导入表、导出表，是静态分析样本的第一步。",
        "resources": [
            _res("PE Format 官方说明", "文档", "https://learn.microsoft.com/en-us/windows/win32/debug/pe-format", "深入", "微软官方的 PE 格式规范"),
        ],
    },
    {
        "knowledge_name": "加壳与脱壳",
        "explanation": "加壳会压缩或加密原始代码以对抗分析。通过节区名、熵值与入口点异常判断是否加壳，脱壳后才能看到真实代码。",
        "resources": [
            _res("UPX", "工具", "https://upx.github.io/", "进阶", "常见可执行文件压缩壳，便于理解加壳原理"),
            _res("Ghidra", "工具", "https://ghidra-sre.org/", "深入", "脱壳后可用它继续静态分析"),
        ],
    },
]


# 预置演示账号：有进度、有答题、有日志，答辩时"实训报告"不会是空的
def _seed_demo_user() -> None:
    try:
        user = create_user(DEMO_USER, DEMO_PASSWORD, "student")
    except ValueError:
        user = next((item for item in list_users() if item["username"] == DEMO_USER), None)
    if user is None:
        return

    mastered = (
        "数据库基础",
        "SQL语法",
        "HTTP协议",
        "Web服务器",
        "计算机网络基础",
        "信息收集",
    )
    existing = set(get_progress(str(user["id"])))
    for name in mastered:
        if name not in existing:
            toggle_progress(name, str(user["id"]))

    # 只在演示账号还没有作答记录时写入，避免每次启动重复累加
    if get_exercise_stats(str(user["id"]))["total"] == 0:
        picks = [
            ("SQL注入", 0, True),
            ("SQL注入", 1, True),
            ("SQL注入", 2, False),
            ("域渗透", 0, True),
            ("域渗透", 1, False),
            ("加壳与脱壳", 0, True),
        ]
        for knowledge_name, index, correct in picks:
            questions = get_questions(knowledge_name)
            if len(questions) <= index:
                continue
            question = questions[index]
            choice = question["answer"] if correct else (question["answer"] + 1) % len(question["options"])
            record_attempt(str(user["id"]), question["id"], choice, correct)

    if not get_logs(str(user["id"]), limit=1):
        log_activity(user, "登录系统")
        log_activity(user, "查看实训报告")


# 幂等地预置演示数据：已有对应图谱 / 题目 / 资料则跳过，不会覆盖用户数据
def seed_demo() -> None:
    for graph in DEMO_GRAPHS:
        if get_graph(graph["target"]) is None:
            save_graph(graph["target"], graph)
    for target, scene, questions in DEMO_QUESTIONS:
        if not get_questions(target):
            save_questions(target, scene, questions)
    for detail in DEMO_DETAILS:
        if get_detail(detail["knowledge_name"]) is None:
            save_detail(detail["knowledge_name"], detail)
    _seed_demo_user()
