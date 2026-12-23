# sec-trainer · 网络攻防实训智能导教系统

《信息安全综合课程设计》第 79 题：**大模型驱动的网络攻防实训智能导教系统**。

学员输入一个攻防知识点（如「SQL注入」「域渗透」「加壳与脱壳」），系统调用大模型生成前置技能图谱，并提供能力诊断、实训步骤、个性化计划、习题练习、成绩评估与实训报告；教师/管理员可查看学员进度与操作日志。

## 功能一览

- 大模型生成前置技能图谱、知识点讲解与学习资料
- **AI 答疑导师**：带当前场景/目标、已掌握/错题/任务卡步骤画像，可选填写靶场现场情况；支持皮卡丘关卡级知识检索与防泄题引导；同一目标连续追问复用会话，操作留痕
- **皮卡丘关卡导教**：38 个关卡的结构化知识库，答疑时按关卡注入源码位置、原理、排查方向和自检标准
- **引导式实训任务卡**：步骤、关键操作、注意事项、自检点、免费靶场链接
- D3 力导向图，支持双击下钻、悬停提示、色盲模拟
- 能力诊断：缺失知识、关键缺失知识、推荐顺序
- 实训步骤指引：按依赖深度分层
- 个性化实训计划：掌握度剪枝 + 认知负荷均衡 + 遗忘曲线复习；每个知识点显示对应任务卡步骤，可点击跳转并高亮
- 依赖边人工纠错，重新生成后自动保留
- 语料检索增强核验 + 主动学习（挑最不确定的边请人确认）
- 大模型出题、后端判分、错题本、答题统计
- 综合成绩报告（完成度/准确率/**漏洞挖掘能力**）与文本导出
- **语音交互**：语音输入目标与问题，朗读知识点讲解和报告
- **手机访问**：局域网地址 + 二维码，移动端自适应
- **离线演示模式**：AI 不可用也能完整演示预置目标
- **输入增强**：自动补全、历史记录、深链接、快捷键、Toast 提示、危险操作确认
- **布局可调**：左右侧栏可拖动改变宽度（双击恢复默认）；右栏按「实训 / 练习与评估 / 高级工具」分组折叠，结果默认收起；顶栏低频按钮收进「更多」菜单；教学管理表格在窄侧栏内横向滚动，移动端自动堆叠
- 学员 / 教师 / 管理员三级权限，操作日志审计
- 三个预置实训场景：Web 漏洞、内网渗透、恶意代码分析

> 不启动 AI 服务也能演示：首次启动会预置 3 套演示图谱、9 道题和 14 个知识点资料。

## 环境要求

- Windows 10/11（启动脚本为 PowerShell）
- Python 3.11+
- Node.js 18+（用于前端打包与 `npx opencode-ai`）
- 可访问 OpenCode 服务（默认 `http://localhost:54321`）

## 快速开始

### 1. 配置 AI 服务

复制 `.env.example` 为 `.env`，填入本机 OpenCode 服务的账号口令：

```
OPECODE_BASE_URL=http://localhost:54321
OPENCODE_SERVER_USERNAME=opencode
OPENCODE_SERVER_PASSWORD=你的口令
OPENCODE_MODEL=deepseek/deepseek-flash
```

`.env` 已在 `.gitignore` 中，**不要提交或打包进公开仓库**。前端源码不再硬编码任何口令，登录后由后端 `GET /api/ai/config` 下发。

### 2. 安装依赖

```powershell
# 后端（任选其一）
uv sync
# 或
python -m venv .venv
.venv\Scripts\python.exe -m pip install fastapi "uvicorn[standard]" pydantic python-dotenv pytest httpx

# 前端
npm install
npm run build
```

### 3. 启动

```powershell
# 一键启动（自动检查依赖、装依赖、构建前端、拉起服务）
.\start.ps1

# 或者双击 start.bat
# 离线演示（不启动 AI，适合答辩兜底）
.\start.ps1 -Demo
# 或者双击 start-demo.bat
```

脚本会依次：检查 Python/Node → 创建 `.venv` → 安装依赖 → 构建前端 → 读取 `.env` → 启动 OpenCode（54321）→ 启动后端（8000）→ 打开浏览器。
停止服务：`.\stop.ps1`。

也可以手动分别启动：

```powershell
scripts\start_opencode.bat
.venv\Scripts\python.exe -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
```

### 4. 登录

- 默认管理员：`admin` / `admin123`
- 演示学员：`demo` / `demo123`（预置进度、答题、报告，答辩演示用）
- 学员可自助注册（默认学员角色）
- 首次登录后建议修改默认管理员口令

## 皮卡丘关卡导教

- 知识库：`corpus/pikachu/kb.json`（38 条，覆盖 SQL 注入、XSS、CSRF、暴力破解、RCE、文件上传、文件包含、越权、SSRF、XXE、反序列化等）
- 接口：`GET /api/lab/kb?lab=pikachu` 返回关卡列表；`GET /api/lab/kb?lab=pikachu&point=sqli-numeric` 返回单个关卡
- 用法：右下角「问 AI」→ 展开「现场情况」→ 在「皮卡丘关卡」下拉框选关卡（也可以把靶场填 `pikachu`，系统会按当前目标自动匹配一个默认关卡）
- 防泄题：知识库只写排查方向，不存完整 payload；提示词要求 AI 只引导“看哪段源码、测哪个参数、从回显推断什么”，不直接给最终答案
- 靶场只走本机 `127.0.0.1`，不暴露公网

## 验收演示流程（建议 10 分钟）

1. 选择场景「Web漏洞实训」，输入 `SQL注入`，点「生成图谱」；也可以点空页面上的快捷目标。
2. 单击节点看讲解与资料；点「朗读」听讲解；点「标记已掌握」，观察颜色、诊断与路径刷新。
3. 打开「引导式实训任务卡」，展示步骤、关键操作、注意事项、自检点与靶场链接，勾选完成。
4. 点「问 AI」，问一个攻防问题，展示上下文、回答与日志记录。
5. 点输入框旁的「语音」用麦克风输入目标（Chrome/Edge），展示输入校验。
6. 点「一键生成实训计划」，展示按天安排与复习项。
7. 点「生成习题」做题，再点「错题本」「答题统计」。
8. 用「依赖边纠错」加/删一条边，点「重新生成」验证修正被保留；再演示「核验依赖边真伪」「找出最不确定的边」。
9. 点「生成我的实训报告」并「导出报告」，展示「漏洞挖掘能力」维度。
10. 点「手机访问」展示局域网二维码；用 admin 登录，展示教学管理、创建用户、改角色、查看学员报告与日志。

> 答辩兜底：AI 服务不可用时，双击 `start-demo.bat` 进入离线演示模式，用 `demo / demo123` 或 `admin / admin123` 登录，预置目标仍可完整演示图谱、诊断、任务卡、计划、习题和报告。

## 开发与测试

```powershell
# 后端测试（86 项）
.venv\Scripts\python.exe -m pytest -q

# 前端类型检查与打包
npm run typecheck
npm run build

# 图谱质量评测（人工 gold 集，严格 + 宽松 P/R/F1）
.venv\Scripts\python.exe benchmark\eval_graph.py
.venv\Scripts\python.exe benchmark\eval_graph.py --selftest
```

评测前请先在系统中用 AI 生成对应目标（`SQL注入` / `域渗透` / `加壳与脱壳`），否则读到的是预置演示图。

## 目录说明

```
backend/       FastAPI、算法、数据库、评分、检索、实训任务卡
frontend/      HTML/CSS/TypeScript，dist 为打包产物（含语音、Toast、二维码）
corpus/        场景清单与攻防语料
benchmark/     人工 gold 集与评测脚本
tests/         pytest 用例
docs/          设计文档、ADR、AI 使用交底、说明书提纲
```

## 常见问题

**页面提示"AI 服务连接失败"**
确认 OpenCode 已启动在 `.env` 的端口，且启动时带了 `--cors http://localhost:8000`。

**提示 401 / 认证失败**
`.env` 的 `OPENCODE_SERVER_USERNAME/PASSWORD` 必须与启动 OpenCode 时的环境变量一致；修改后重启后端与 OpenCode。

**AI 响应超时或 upstream unavailable**
免费模型上游可能不稳定。换一个可用模型：修改 `.env` 的 `OPENCODE_MODEL`（形如 `provider/model`）并重启后端；可先用 `opencode models` 或服务端 `/api/model` 查看可用模型。

**端口被占用**
`54321` 或 `8000` 已有进程时脚本会跳过启动；用 `.\stop.ps1` 或 `Get-NetTCPConnection -LocalPort 8000` 排查。

**数据库损坏或想重置演示数据**
停止服务后删除 `data.db`，再次启动会自动建表并预置演示数据（会丢失已有账号与进度）。演示账号 `demo/demo123` 会自动恢复进度与答题记录。

**提示"免费模型额度已用完"**
OpenCode 的免费模型额度用完了。可以在 OpenCode 中订阅/充值，或在 `.env` 里换一个你有额度的模型（`OPENCODE_MODEL`，形如 `provider/model`）后重启后端。预置数据和离线演示模式不受影响。

**语音按钮是灰的 / 没反应**
语音输入需要 Chrome 或 Edge，并在地址栏允许麦克风权限；`http://localhost` 属于安全上下文，可以直接使用。语音朗读使用系统语音合成，若系统没有中文语音包会读不出来。

**手机扫码打不开**
手机与电脑必须在同一 Wi-Fi；检查 Windows 防火墙是否放行 8000 端口。也可以直接用手机浏览器输入「手机访问」弹窗里的地址。

## 安全说明

- 本项目按课程要求实现"安全+"：PBKDF2 口令哈希、随机会话令牌、三级权限、图谱入库校验、操作审计、AI 凭据不落源码。
- 登录页展示"合法使用与合规声明"（公开接口 `GET /api/disclaimer`）：仅限教学与授权实训环境，列明法律法规、隐私与日志、安全措施与使用边界，不提供武器化内容。
- 面向本机演示使用 HTTP；部署到公网必须加 TLS 反向代理，并更换默认管理员口令。
- 浏览器直连 AI 服务意味着共享凭据会下发到已登录客户端，这是当前架构的已知边界；如需彻底隔离，应改为后端代理或按用户签发独立凭据。

## 文档

- [`docs/design.md`](docs/design.md) — 系统设计定稿（需求对照、接口、算法、安全边界）
- [`docs/adr/`](docs/adr/) — 架构决策记录
- [`docs/ai-usage.md`](docs/ai-usage.md) — AI 使用交底（待本人核实补全）
- [`docs/report-outline.md`](docs/report-outline.md) — 课程设计说明书提纲与素材索引
