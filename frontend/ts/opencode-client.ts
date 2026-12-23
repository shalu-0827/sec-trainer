import { createOpencodeClient } from "@opencode-ai/sdk/client";
import type { Part } from "@opencode-ai/sdk/client";
import type { DetailData, GraphData, LabKbEntry } from "./api-client";
import { getAiConfig } from "./ai-config";

// 把 AI 返回的多个内容块拼成一段纯文本
function partsText(parts: Part[]): string {
  let text = "";
  for (const part of parts) {
    if (part.type === "text") text += part.text;
  }
  return text;
}

// 创建 OpenCode 客户端：地址与凭据从后端配置接口读取，源码里不出现口令。
// 浏览器直连 AI 服务（不经过后端），这就是创新点②的"前端直连"。
async function createClient() {
  const config = await getAiConfig();
  if (!config.password) {
    throw new Error("AI 服务未配置口令，请检查 .env 后重启后端");
  }
  const auth = "Basic " + btoa(`${config.username}:${config.password}`);
  const client = createOpencodeClient({
    baseUrl: config.baseUrl,
    throwOnError: true,
    fetch: (request) => {
      const headers = new Headers(request.headers);
      headers.set("Authorization", auth);
      return fetch(new Request(request, { headers }));
    },
  });
  return { client, model: config.model };
}

// 生成类提示词一律禁用工具：否则模型可能去读文件、跑命令，既慢又偏离"直接输出 JSON"
const NO_TOOLS: Record<string, boolean> = {
  bash: false,
  edit: false,
  write: false,
  read: false,
  grep: false,
  glob: false,
  list: false,
  webfetch: false,
  patch: false,
  task: false,
  todowrite: false,
  todoread: false,
};

// 同一目标/场景的答疑复用同一个会话；换目标或手动"新对话"时才重建
const tutorSessions = new Map<string, string>();

// 给可能卡住的请求加超时，避免模型额度用尽时页面一直停在"思考中"
function withTimeout<T>(promise: Promise<T>, ms: number, message: string): Promise<T> {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(message)), ms);
    promise.then(
      (value) => {
        clearTimeout(timer);
        resolve(value);
      },
      (err) => {
        clearTimeout(timer);
        reject(err);
      },
    );
  });
}

// 把提示词发给 AI 并拿回文本。传入 sessionId 时会接着旧会话继续聊。
// AI 可能异步生成，session.prompt 没直接返回文本时最多再轮询约 120 秒。
async function runPromptInSession(
  prompt: string,
  sessionId?: string,
): Promise<{ text: string; sessionId: string }> {
  const { client, model } = await createClient();
  let id = sessionId;
  if (!id) {
    const session = await client.session.create<true>({
      body: { title: prompt.slice(0, 40) },
    });
    id = session.data.id;
  }

  // 记录发送前的消息数，轮询时只认"新出现的助手消息"，避免拿到上一轮回答
  const before = (await client.session.messages<true>({ path: { id } })).data.length;
  const result = await withTimeout(
    client.session.prompt<true>({
      path: { id },
      body: {
        parts: [{ type: "text", text: prompt }],
        model,
        tools: NO_TOOLS,
      },
    }),
    150_000,
    "AI 服务响应超时，请检查模型额度或稍后重试",
  );
  const direct = partsText(result.data.parts ?? []);
  if (direct) return { text: direct, sessionId: id };

  for (let i = 0; i < 240; i++) {
    await new Promise((resolve) => setTimeout(resolve, 500));
    const messages = await client.session.messages<true>({ path: { id } });
    if (messages.data.length <= before) continue;
    const last = messages.data[messages.data.length - 1];
    if (last && last.info.role === "assistant") {
      const text = partsText(last.parts ?? []);
      if (text) return { text, sessionId: id };
    }
  }
  throw new Error("AI 服务响应超时");
}

async function runPrompt(prompt: string): Promise<string> {
  return (await runPromptInSession(prompt)).text;
}

// 从 AI 返回的文本里抠出干净的 JSON（去掉 ```json 等标记，只留 {} 包裹的内容）
function parseJson<T>(raw: string): T {
  const cleaned = raw.replace(/```json/gi, "").replace(/```/g, "").trim();
  const start = cleaned.indexOf("{");
  const end = cleaned.lastIndexOf("}");
  if (start === -1 || end === -1) {
    throw new Error("AI 返回内容不是合法 JSON");
  }
  return JSON.parse(cleaned.slice(start, end + 1)) as T;
}

// 生成"前置技能图谱"的提示词：告诉 AI 要返回什么格式的知识点列表 + 依赖关系
const GRAPH_PROMPT = (target: string, sceneName: string) =>
  `你是一名网络攻防实训导师。当前实训场景是「${sceneName}」。请为学员生成掌握「${target}」所需的完整前置技能依赖图。

要求：
- 每个知识点是攻防领域的最小可学习单元（1-2小时可掌握），如"SQL语法""端口扫描""PE文件结构"，不用"网络安全"这种粗粒度名称
- 依赖关系准确，学B之前必须先学A
- 难度分级 1-5
- 不要调用任何工具、不要读取文件，直接根据你的知识回答
- 仅输出合法 JSON，格式：{"target": "...", "nodes": [...], "edges": [...]}
- 节点：{"id": "唯一标识", "name": "显示名称", "difficulty": 1-5, "category": "所属子领域"}
- 边：{"from": "前置id", "to": "后续id"}`;

// 生成"知识点导教材料"的提示词：让 AI 返回通俗解释 + 几条实训资料链接
const DETAIL_PROMPT = (name: string) =>
  `请为网络攻防实训知识点「${name}」生成导教材料。

要求：
- 解释：100-150字，面向实训学员，说明是什么、为什么重要、在什么攻防场景中使用
- 资料：3-5个，优先中文，含可访问URL，覆盖不同类型（视频/博客/靶场/工具文档/论文）
- 不要调用任何工具、不要读取文件，直接根据你的知识回答
- 仅输出合法 JSON

格式：
{
  "explanation": "通俗解释...",
  "resources": [
    {"title": "标题", "type": "视频/博客/靶场/工具文档/论文", "url": "https://...", "difficulty": "入门/进阶/深入", "reason": "推荐理由"}
  ]
}`;

// 对外：生成图谱（拼提示词 → 发 AI → 解析成 GraphData）
export async function generateGraph(target: string, sceneName: string): Promise<GraphData> {
  const raw = await runPrompt(GRAPH_PROMPT(target, sceneName));
  const graph = parseJson<GraphData>(raw);
  if (!graph.nodes || !graph.edges) {
    throw new Error("AI 返回内容缺少 nodes 或 edges");
  }
  return graph;
}

// 对外：生成某个知识点的学习资料（通俗解释 + 资源链接）
export async function generateDetail(name: string): Promise<DetailData> {
  const raw = await runPrompt(DETAIL_PROMPT(name));
  const detail = parseJson<Partial<DetailData>>(raw);
  if (!detail.explanation || !detail.resources) {
    throw new Error("AI 返回内容缺少 explanation 或 resources");
  }
  return {
    knowledge_name: name,
    explanation: detail.explanation,
    resources: detail.resources,
  };
}

export interface ExerciseQuestion {
  stem: string;
  options: string[];
  answer: number;
  explanation: string;
  difficulty: string;
}

// 生成"单选题"的提示词：大模型出题，前端回传后端缓存、由后端批改
const EXERCISE_PROMPT = (name: string, sceneName: string, count: number) =>
  `你是网络攻防实训的出题老师。当前实训场景是「${sceneName}」。请围绕知识点「${name}」出 ${count} 道单选题。

要求：
- 每题 4 个选项，只有一个正确答案
- 紧扣攻防原理、利用手法与防御措施，题干准确无歧义
- answer 为正确选项的下标（从 0 开始）
- explanation 说明为什么正确、以及其余选项错在哪里
- 不要调用任何工具、不要读取文件，直接根据你的知识回答
- 仅输出合法 JSON，格式：
{"questions": [{"stem": "...", "options": ["A...", "B...", "C...", "D..."], "answer": 0, "explanation": "...", "difficulty": "入门/进阶/深入"}]}`;

// 学员画像：由前端从现成接口拼出来，不新增后端表
export interface TutorProfile {
  mastered: string[];
  wrongKnowledge: string[];
  wrongStems: string[];
  currentStep: {
    index: number;
    title: string;
    goal: string;
    total: number;
  } | null;
}

// 现场情况：学员在外部靶场练习时填写的可选信息
export interface TutorSite {
  lab: string;
  step: string;
  point: string;
  action: string;
  expected: string;
  actual: string;
  error: string;
}

function listOrNone(items: string[], limit = 8): string {
  return items.length > 0 ? items.slice(0, limit).join("、") : "暂无记录";
}

// AI 答疑的提示词：限定在攻防学习范围，同时结合学员画像与现场情况
const TUTOR_PROMPT = (
  question: string,
  target: string,
  sceneName: string,
  profile?: TutorProfile,
  site?: TutorSite,
  labKb?: LabKbEntry,
) => {
  const mastered = listOrNone(profile?.mastered ?? []);
  const wrongKnowledge = listOrNone(profile?.wrongKnowledge ?? []);
  const wrongStems =
    profile?.wrongStems.length
      ? profile.wrongStems.map((stem) => `“${stem}”`).join("；")
      : "暂无记录";
  const currentStep = profile?.currentStep
    ? `第 ${profile.currentStep.index} 步「${profile.currentStep.title}」（共 ${profile.currentStep.total} 步），该步目标：${profile.currentStep.goal}`
    : "暂无记录";
  const siteText =
    [
      site?.lab ? `- 靶场：${site.lab}` : "",
      site?.point ? `- 关卡标识：${site.point}` : "",
      site?.step ? `- 关卡/步骤：${site.step}` : "",
      site?.action ? `- 学员输入/操作：${site.action}` : "",
      site?.expected ? `- 期望结果：${site.expected}` : "",
      site?.actual ? `- 实际结果：${site.actual}` : "",
      site?.error ? `- 报错/补充：${site.error}` : "",
    ]
      .filter(Boolean)
      .join("\n") || "暂无（学员未填写）";
  const labKbText = labKb
    ? `皮卡丘关卡知识（只用于引导，不要直接给答案）：
- 关卡：${labKb.category} / ${labKb.title}
- 源码位置：${labKb.source}
- 漏洞原理：${labKb.principle}
- 引导方向：${labKb.entry_hint}
- 自检标准：${labKb.check}`
    : "暂无（未指定皮卡丘关卡）";

  return `你是网络攻防实训的答疑导师。当前实训场景是「${sceneName || "网络攻防"}」，学员正在学习「${target || "攻防基础"}」。

学员画像（系统自动提供，可能不完整）：
- 已掌握：${mastered}
- 错题集中在：${wrongKnowledge}
- 错题示例：${wrongStems}
- 当前任务卡步骤：${currentStep}

现场情况（学员填写，可能不完整）：
${siteText}

${labKbText}

学员的问题：${question}

回答要求：
- 用中文，面向初学者；先给结论，再解释原因，最后给一个学习建议
- 只回答与网络攻防学习、实训方法、概念解释相关的问题
- 先判断学员的问题是否由缺少前置知识导致：如果缺，明确指出先补哪个知识点，再回答当前问题
- 结合“当前任务卡步骤”：如果学员卡在这一步，围绕该步骤给出排查顺序，不要跳到后面的内容
- 结合“现场情况”定位问题；信息不足时先问一个最关键的问题，不要编造学员没有提供的现象
- 如果提供了皮卡丘关卡知识，优先结合其中的源码位置、原理和自检标准来引导
- 只引导学员自己找出答案：指出看哪段源码、测哪个参数、从回显推断什么，不要直接给出完整可用 payload 或最终答案
- 学员在同一关卡反复卡住时，才逐步给“最小提示”，一次只多提示一步
- 学员已经掌握的内容不要重复讲入门概念，可以直接进入问题
- 不提供可直接用于未授权攻击的武器化步骤、完整攻击载荷或绕过授权的方法
- 如果问题超出范围或涉及未授权攻击，礼貌拒绝，并引导回课程学习内容
- 控制在 400 字以内，不要输出 Markdown 表格`;
};

// 对外：AI 答疑导师。同一目标/场景复用同一个会话，支持连续追问。
export async function askTutor(
  question: string,
  target: string,
  sceneName: string,
  profile?: TutorProfile,
  site?: TutorSite,
  labKb?: LabKbEntry,
): Promise<string> {
  const key = `${sceneName || "网络攻防"}::${target || "通用"}`;
  try {
    const result = await runPromptInSession(
      TUTOR_PROMPT(question, target, sceneName, profile, site, labKb),
      tutorSessions.get(key),
    );
    tutorSessions.set(key, result.sessionId);
    const text = result.text.trim();
    if (!text) throw new Error("AI 未返回内容，请重试");
    return text;
  } catch (err) {
    // 会话失效或请求失败时丢掉旧会话，下次重新建，避免一直卡在坏会话
    tutorSessions.delete(key);
    throw err;
  }
}

// 手动"新对话"：只清掉当前目标/场景的连续对话
export function resetTutorSession(target: string, sceneName: string): void {
  tutorSessions.delete(`${sceneName || "网络攻防"}::${target || "通用"}`);
}

// 对外：针对某知识点生成单选题
export async function generateExercises(
  name: string,
  sceneName: string,
  count = 3,
): Promise<ExerciseQuestion[]> {
  const raw = await runPrompt(EXERCISE_PROMPT(name, sceneName, count));
  const parsed = parseJson<{ questions: ExerciseQuestion[] }>(raw);
  if (!parsed.questions || parsed.questions.length === 0) {
    throw new Error("AI 未返回有效题目");
  }
  return parsed.questions;
}
