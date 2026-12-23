# sec-trainer · 大模型驱动的网络攻防实训智能导教系统

> 对应《信息安全综合课程设计》指导书 **第 79 题**。本文是系统的设计定稿，记录已实现的功能、关键决策、接口、数据结构与安全边界，可直接作为课程设计说明书"系统分析与设计"章节的素材。

## 一句话描述

学员选定一个攻防知识点（如「SQL注入」「域渗透」「加壳与脱壳」），系统用大模型生成它的前置技能图谱，并给出能力诊断、实训步骤、个性化计划、习题与成绩报告；教师/管理员可查看学员进度与日志。

## 需求对照（指导书第 79 题）

| 题目要求 | 实现位置 | 状态 |
|---|---|---|
| 攻防实训知识库与多场景体系 | `corpus/scenes.json` + `corpus/{web,intranet,malware}/*.txt`，`backend/scenes.py` | 已实现 |
| 模拟真实攻防环境 | 场景语料 + 引导任务卡 + 免费靶场入口；**不内置靶机**，需在授权环境练习 | 部分实现（有明确边界） |
| 大模型个性化教学指导、知识点讲解 | `frontend/ts/opencode-client.ts` 的 GRAPH/DETAIL 提示词，`backend/app.py` 详情缓存 | 已实现 |
| 解答实训过程中遇到的问题 | AI 答疑抽屉 + 学员画像 + 可选现场情况 + 皮卡丘关卡知识；同一目标复用会话，日志记录到 `activity_logs` | 已实现 |
| 实训步骤指引、关键操作与注意事项 | `backend/tasks.py` 任务卡（人工卡片 + 图谱自动回退），前端任务卡抽屉 | 已实现 |
| 自动生成习题、批改、错题解析 | 出题提示词 + `backend/grading.py` + `questions/attempts` 表 | 已实现 |
| 注册、登录、实训进度管理 | `users/sessions/user_progress` 表，`backend/app.py` 鉴权 | 已实现 |
| 成绩评估（完成度/准确性/漏洞挖掘能力） | `backend/grading.py`：完成度 30% + 准确率 40% + 漏洞挖掘 30% | 已实现 |
| 实训报告（优势、不足、提升建议） | `GET /api/grade/report`，前端可导出/朗读 | 已实现 |
| 场景动态更新、新增攻击手法与案例 | 新增 json 条目 + 同名语料目录即生效，无需改代码 | 已实现（数据层，无教师 UI） |
| 学员/教师/管理员权限分级 | 角色守卫 `require_role`，教师看全班、管理员建用户/改角色 | 已实现 |
| 实训日志、教师指导与评估 | `activity_logs` 表，教师可查指定学员日志 | 已实现 |

## 关键设计决策

| # | 决策 | 结论 |
|---|---|---|
| 1 | AI 生成位置 | 浏览器直连 OpenCode 服务；后端只做缓存、进度、算法（ADR-0001） |
| 2 | 知识点身份 | 名称即身份，进度/详情按去空格后的名称精确匹配（ADR-0002） |
| 3 | 掌握模型 | 二元"已掌握"，不做等级 |
| 4 | 路径排序 | 从目标反向 BFS 得深度，深层在前；同层按难度升序、被依赖次数降序 |
| 5 | 关键缺失 | 只在"未掌握集合"内统计被依赖次数，阈值 ≥2 |
| 6 | 坏图校验 | 缺目标/无节点/自环/悬空边/有环 → 422 拒绝入库 |
| 7 | 人工纠错 | 增删边写入 `graph_corrections`，重新生成时自动叠加 |
| 8 | 检索增强验证 | 按段落做词法匹配，命中位置越近置信度越高，返回证据来源 |
| 9 | 主动学习 | 以"检索置信度低"为不确定性信号，挑边请用户标注；wrong 同时删边并持久化 |
| 10 | 实训计划 | 掌握度剪枝 + 每天难度和上限（认知负荷）+ 第 1/3/7 天复习（遗忘曲线）；接口层为计划项叠加任务卡步骤关联 |
| 11 | 场景扩展 | `scenes.json` + 语料目录，运行时读取，不改代码 |
| 12 | 凭据管理 | OpenCode 账号口令只存 `.env`，登录后由 `GET /api/ai/config` 下发，源码不含密钥 |
| 13 | AI 答疑边界 | 带场景/目标 + 学员画像 + 现场情况；同一目标复用会话；只答攻防学习；拒绝未授权攻击细节；只记录问题摘要，不落库完整回答 |
| 14 | 任务卡来源 | 三个演示目标人工编写；其他目标按前置路径自动生成通用步骤，保证任意图谱都有可执行入口 |
| 15 | 漏洞挖掘口径 | 深度（进阶/深入题正确率）60% + 广度（覆盖场景数）40%；样本不足按 3 题计，避免 1/1 虚高 |
| 16 | 演示可靠性 | 预置 `demo/demo123` 账号与进度/答题/报告；`?demo=1` 离线模式不调 AI，保证答辩兜底 |
| 17 | 交互与便携 | 语音输入/朗读、自动补全、深链接、快捷键、Toast、危险操作确认、手机二维码、一键启动自检 |
| 18 | 侧栏布局 | 左右侧栏可拖动调整宽度并持久化，双击恢复默认；右栏按「实训 / 练习与评估 / 高级工具」分组折叠，结果默认收起；顶栏低频按钮收进「更多」菜单；教学管理表格在卡片内横向滚动，窄屏自动堆叠 |

## 技术栈与目录

- 后端：FastAPI + Python 3.11+，uv 管理依赖，SQLite
- 前端：TypeScript + 原生 HTML/CSS，esbuild 打包，D3.js 力导向图
- AI：`@opencode-ai/sdk/client`，浏览器直连 OpenCode 服务

```
sec-trainer/
├── backend/
│   ├── app.py          # FastAPI 路由、鉴权、角色守卫
│   ├── algorithm.py    # 图谱去重/校验、路径、诊断
│   ├── retrieval.py    # 语料核验、主动学习队列、实训计划
│   ├── tasks.py        # 引导式任务卡（人工卡片 + 图谱回退）
│   ├── lab_kb.py       # 皮卡丘关卡知识库读取与检索
│   ├── grading.py      # 成绩评估与报告（含漏洞挖掘维度）
│   ├── database.py     # SQLite 建表与全部数据操作
│   ├── models.py       # Pydantic 请求/响应模型 + 输入长度约束
│   ├── scenes.py       # 实训场景注册表
│   ├── seed.py         # 演示图谱/题目/资料 + demo 账号
│   └── config.py       # 读取 .env
├── frontend/
│   ├── index.html
│   ├── css/style.css
│   ├── ts/             # main / graph / api-client / auth / ai-config / speech / ui / opencode-client
│   └── dist/main.js    # esbuild 产物
├── corpus/             # 场景清单、攻防语料、pikachu/kb.json
├── benchmark/          # 人工 gold 集与 P/R/F1 评测
├── tests/              # 86 个 pytest 用例
├── docs/               # 设计文档与 ADR
├── .env                # 本地凭据，不入库
└── start.ps1 / start-demo.bat / stop.ps1
```

## 接口清单

```
GET    /api/health                       健康检查
POST   /api/auth/register                注册（默认学员）
POST   /api/auth/login                   登录，签发会话令牌
POST   /api/auth/logout                  登出
GET    /api/auth/me                      当前用户
GET    /api/ai/config                    登录后下发 AI 直连配置
GET    /api/network                      手机/平板可访问的局域网地址
GET    /api/targets                      已缓存目标（输入框自动补全）

GET    /api/teaching/overview            教师/管理员：学员进度概览
POST   /api/admin/users                  管理员：创建用户
POST   /api/admin/users/{id}/role        管理员：修改角色

POST   /api/graph/cache                  存入图谱（去重 → 叠加纠错 → 校验）
GET    /api/graph/{target}               读取缓存图谱
POST   /api/graph/{target}/edge          增加依赖边（记入人工修正）
DELETE /api/graph/{target}/edge          删除依赖边（记入人工修正）
GET    /api/graph/{target}/corrections   查看人工修正
DELETE /api/graph/{target}/corrections   清空人工修正
GET    /api/graph/{target}/verify        语料核验（置信度 + 证据来源）
GET    /api/graph/{target}/review        主动学习：待确认边队列
POST   /api/graph/{target}/review        提交 correct / wrong 标注
DELETE /api/graph/{target}/review        清空标注

POST   /api/detail/cache                 缓存知识点讲解与资料
GET    /api/detail/{name}                读取详情
GET    /api/progress                     已掌握列表
POST   /api/progress/toggle              切换掌握状态
DELETE /api/progress/reset               重置进度
GET    /api/path/{target}                分层实训步骤
GET    /api/tasks/{target}               引导式实训任务卡（步骤/注意事项/自检/靶场）
GET    /api/lab/kb                       皮卡丘关卡知识库（lab/point；公开只读）
GET    /api/diagnose/{target}            能力诊断
GET    /api/plan/{target}                按天实训计划
POST   /api/tutor/log                    AI 答疑操作日志（只记摘要）

GET    /api/scenes                       场景列表
GET    /api/exercise/{knowledge_name}    取题目（隐藏答案）
POST   /api/exercise/cache               缓存大模型生成的题目
POST   /api/exercise/submit              提交作答，后端判分
GET    /api/exercise/wrong               错题本
GET    /api/exercise/stats               答题统计
GET    /api/grade/report                 我的实训报告
GET    /api/grade/report/{user_id}       教师查看指定学员报告
GET    /api/logs                         我的操作日志
GET    /api/logs/{user_id}               教师查看指定学员日志
```

## 数据库

| 表 | 用途 |
|---|---|
| `graph_cache` | 目标 → 图谱 JSON |
| `detail_cache` | 知识点 → 讲解与资料 |
| `user_progress` | 用户 → 已掌握知识点 |
| `graph_corrections` | 人工增删边，重新生成时叠加 |
| `edge_labels` | 主动学习的人工判定 |
| `users` / `sessions` | 账号（PBKDF2 加盐哈希）与会话令牌 |
| `questions` / `attempts` | 题库、作答记录 |
| `activity_logs` | 操作审计 |

## 核心算法

- **图谱校验**：DFS 三色标记检测环；自环、悬空边、缺目标分别报错。
- **学习路径**：从目标沿反向边 BFS 得到深度；过滤已掌握；按深度倒序分层。
- **盲区诊断**：在未掌握集合内统计被依赖次数，≥2 记为关键缺失。
- **检索核验**：语料按段落切分，对每条边找"同时出现前后两个概念且距离最近"的段落，`confidence = 1 - distance/300`，阈值 0.3。
- **主动学习**：`uncertainty = 1 - confidence`，从未标注边中取最小的前 8 条。
- **实训计划**：按路径顺序贪心分天，每天难度和不超过 8；学习后第 1/3/7 天生成复习项。接口层再用宽松文本匹配给计划项附加 `task_step`（不改变排程纯函数）。
- **漏洞挖掘能力**：深度 = 进阶/深入题正确率（样本不足 3 题按 3 题计）60%，广度 = 覆盖场景数 / 3 的 40%；避免 1/1 虚高。
- **成绩评估**：准确率 40% + 完成度 30% + 漏洞挖掘 30%，映射为优秀/良好/合格/待加强。
- **任务卡**：三个演示目标用人工卡片；其他目标按学习路径逐节点生成"目标—操作—注意事项—自检"，并追加综合自检。

## 安全设计（"安全+"）

1. 口令不存明文：PBKDF2-HMAC-SHA256、随机盐、10 万次迭代。
2. 会话令牌随机生成，服务端可注销；前端 401 自动清理并回登录页。
3. 三级角色守卫，接口级别校验；学生无法访问教学管理与他人报告/日志。
4. 图谱入库前强校验，阻断环、自环、悬空边等坏数据。
5. AI 服务凭据只存 `.env`，前端源码、仓库与文档中均不出现真实口令；`/api/ai/config` 需要登录。
6. 操作日志覆盖登录、生成、掌握、答题、纠错、报告查看、AI 答疑，便于审计；答疑只记问题摘要，不落库完整回答。
7. 前后端双重输入约束：目标/知识点长度 1–80（前端更严格为 2–40），场景/模型字段限长；AI 返回的坏图仍走 422 校验。
8. AI 答疑提示词限定攻防学习，拒绝未授权攻击的武器化步骤；离线演示模式不调用 AI。
9. 局限：浏览器直连 OpenCode 决定凭据必须到达客户端，登录用户可获取该共享凭据；彻底消除需改为后端代理或为每个用户签发独立凭据，列为后续工作。
10. 局限：语音输入调用浏览器 Web Speech API，音频可能由浏览器厂商的识别服务处理，不在本系统后端落盘；敏感环境应改用本地识别。

## 配置与启动

`.env`（不入库）：

```
OPECODE_BASE_URL=http://localhost:54321
OPENCODE_SERVER_USERNAME=opencode
OPENCODE_SERVER_PASSWORD=<本机 OpenCode 口令，勿提交>
OPENCODE_MODEL=deepseek/deepseek-flash
```

启动方式见根目录 `README.md`：`start.ps1` 会自动读取 `.env`、拉起 OpenCode 与后端，并打开 `http://localhost:8000`。

## 已知局限与后续工作

- 检索核验是词法匹配，不懂同义词；换成语义向量可提升召回，但会增加依赖与成本。
- 场景更新目前是数据层（加目录 + json），尚无教师端可视化编辑器。
- 课程要求的口令应通过 HTTPS 传输，本地演示为 HTTP，部署到公网需加反向代理与 TLS。
- 生成的图谱质量依赖模型；`benchmark/` 提供人工 gold 集，可量化 P/R/F1 并跟踪迭代效果。
- 尚未实现：用户自助改密码、会话过期、登录失败限流（已列入后续"安全加固"）。
- 演示账号 `demo/demo123` 与默认管理员 `admin/admin123` 仅用于本地验收，部署前必须更换。
- 任务卡对非演示目标只生成通用步骤，具体操作细节需结合 AI 答疑和推荐靶场。
