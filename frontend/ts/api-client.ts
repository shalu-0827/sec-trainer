import { API_BASE } from "./config";

// 登录令牌存 localStorage，刷新后仍保持登录
const TOKEN_KEY = "sec-trainer-token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export type Role = "student" | "teacher" | "admin";

export interface UserInfo {
  id: number;
  username: string;
  role: Role;
}

// 前端直连 OpenCode 所需的配置（由后端从 .env 读取后下发）
export interface AiConfig {
  baseUrl: string;
  username: string;
  password: string;
  model: { providerID: string; modelID: string };
}

// 合法使用与合规声明（由后端 /api/disclaimer 下发）
export interface ComplianceNotice {
  title: string;
  scope: string;
  law: string;
  privacy: string;
  security: string;
  boundary: string;
}

export interface AuthResponse {
  token: string;
  user: UserInfo;
}

export interface OverviewUser {
  id: number;
  username: string;
  role: Role;
  created_at?: string;
  mastered: number;
  attempts: number;
  accuracy: number;
}

export interface OverviewResponse {
  users: OverviewUser[];
}

export interface ExerciseQuestionData {
  id: number;
  knowledge_name: string;
  scene: string;
  stem: string;
  options: string[];
  difficulty: string;
}

export interface ExerciseListResponse {
  questions: ExerciseQuestionData[];
}

export interface ExerciseCacheQuestion {
  stem: string;
  options: string[];
  answer: number;
  explanation: string;
  difficulty: string;
}

export interface ExerciseCachePayload {
  knowledge_name: string;
  scene: string;
  questions: ExerciseCacheQuestion[];
}

export interface SubmitResult {
  correct: boolean;
  answer: number;
  explanation: string;
}

export interface WrongItem extends ExerciseQuestionData {
  answer: number;
  explanation: string;
  choice: number;
}

export interface SceneStat {
  scene: string;
  total: number;
  correct: number;
  accuracy: number;
}

export interface DifficultyStat {
  difficulty: string;
  total: number;
  correct: number;
  accuracy: number;
}

export interface ExerciseStats {
  total: number;
  correct: number;
  accuracy: number;
  scenes: number;
  by_scene: SceneStat[];
  by_difficulty: DifficultyStat[];
}

export interface GradeReport {
  user: { id: number; username: string; role: Role };
  generated_at: string;
  scores: {
    total: number;
    level: string;
    completion: number;
    accuracy: number;
    discovery: number;
    coverage: number;
  };
  mastered: { count: number; items: string[] };
  exercise: {
    total: number;
    correct: number;
    accuracy: number;
    wrong: number;
    scenes: number;
    advanced: { total: number; correct: number; accuracy: number };
    by_scene: SceneStat[];
    by_difficulty: DifficultyStat[];
  };
  strengths: string[];
  weaknesses: string[];
  suggestions: string[];
}

export interface LogEntry {
  id: number;
  user_id: string;
  username: string;
  action: string;
  target: string;
  detail: string;
  created_at: string;
}

export interface GraphNodeData {
  id: string;
  name: string;
  difficulty: number;
  category: string;
}

export interface GraphEdgeData {
  from: string;
  to: string;
}

export interface GraphData {
  target: string;
  nodes: GraphNodeData[];
  edges: GraphEdgeData[];
  scene?: string;
}

export interface SceneInfo {
  id: string;
  name: string;
  description: string;
}

export interface ScenesResponse {
  scenes: SceneInfo[];
  default: string;
}

export interface DetailResource {
  title: string;
  type: string;
  url: string;
  difficulty: string;
  reason: string;
}

export interface DetailData {
  knowledge_name: string;
  explanation: string;
  resources: DetailResource[];
}

export interface PathResponse {
  layers: string[][];
}

export interface DiagnoseResponse {
  missing_count: number;
  critical: string[];
  recommended: string[];
}

export interface PlanItem {
  name: string;
  type: "learn" | "review";
  task_step?: { index: number; title: string };
}

export interface PlanDay {
  day: number;
  items: PlanItem[];
}

export interface PlanResponse {
  days: PlanDay[];
  stats?: { learn_days: number; items: number; cap: number };
}

export interface EdgePayload {
  from: string;
  to: string;
}

export interface VerifyResponse {
  edges: {
    from: string;
    to: string;
    confidence: number;
    corroborated: boolean;
    source: string | null;
    human: string | null;
  }[];
  low_confidence: { from: string; to: string; confidence: number }[];
  corpus_chars: number;
  segments: number;
}

export interface Correction {
  from: string;
  to: string;
  action: "add" | "remove";
}

export interface ReviewEdge {
  from: string;
  to: string;
  confidence: number;
  corroborated: boolean;
  source: string | null;
  human: string | null;
  uncertainty: number;
}

export interface ReviewQueueResponse {
  queue: ReviewEdge[];
  total_edges: number;
  labeled: number;
}

export interface ProgressResponse {
  mastered: string[];
}

// 引导式实训任务卡
export interface TaskStep {
  index?: number;
  title: string;
  goal: string;
  actions: string[];
  cautions: string[];
  check: string;
}

export interface TaskLab {
  title: string;
  url: string;
  note: string;
}

export interface TaskCard {
  target: string;
  source: "curated" | "generated";
  scene: string;
  summary: string;
  steps: TaskStep[];
  labs: TaskLab[];
  disclaimer: string;
}

export interface TargetsResponse {
  targets: string[];
}

// 皮卡丘关卡级知识库
export interface LabKbPoint {
  point: string;
  title: string;
  category: string;
}

export interface LabKbList {
  lab: string;
  count: number;
  points: LabKbPoint[];
}

export interface LabKbEntry {
  point: string;
  lab: string;
  category: string;
  title: string;
  source: string;
  principle: string;
  entry_hint: string;
  check: string;
  difficulty: string;
}

export interface NetworkResponse {
  urls: string[];
}

// 通用请求封装：统一发 fetch、解析 JSON，并把后端返回的错误（如 422 校验失败）带出来
// 把后端错误 body.detail 解析成可读文本：兼容字符串 / 对象数组(Pydantic校验错误) / 单个对象
function formatDetail(detail: unknown, status: number): string {
  if (typeof detail === "string" && detail) return detail;
  if (Array.isArray(detail)) {
    const parts = detail.map((item) => {
      if (typeof item === "string") return item;
      if (item && typeof item === "object") {
        const msg = (item as { msg?: unknown }).msg;
        return typeof msg === "string" && msg ? msg : JSON.stringify(item);
      }
      return "";
    });
    const joined = parts.filter(Boolean).join("；");
    if (joined) return joined;
  } else if (detail && typeof detail === "object") {
    const msg = (detail as { msg?: unknown }).msg;
    if (typeof msg === "string" && msg) return msg;
  }
  return `请求失败(${status})`;
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = (body as { detail?: unknown }).detail;
    const err = new Error(formatDetail(detail, response.status)) as Error & { status?: number };
    err.status = response.status;
    // 令牌失效：清除本地令牌并回到登录页（登录 / 注册接口的 401 表示"密码错误"，不触发）
    if (response.status === 401 && !path.startsWith("/api/auth/")) {
      setToken(null);
      location.reload();
    }
    throw err;
  }
  return response.json() as Promise<T>;
}

// 所有后端接口的封装：前端通过这里调用后端（图谱的缓存/读取、学习进度、路径、诊断、计划）
export const api = {
  // 认证：注册 / 登录 / 登出 / 当前用户
  register: (username: string, password: string) =>
    request<AuthResponse>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),

  login: (username: string, password: string) =>
    request<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    }),

  logout: () => request<{ ok: boolean }>("/api/auth/logout", { method: "POST" }),

  me: () => request<{ user: UserInfo }>("/api/auth/me"),

  // AI 直连配置（登录后下发，避免把口令写进前端源码）
  getAiConfig: () => request<AiConfig>("/api/ai/config"),

  // 教学管理：教师 / 管理员查看学员进度概览
  teachingOverview: () => request<OverviewResponse>("/api/teaching/overview"),

  // 管理员：创建用户 / 修改角色
  createUser: (username: string, password: string, role: Role) =>
    request<{ user: UserInfo }>("/api/admin/users", {
      method: "POST",
      body: JSON.stringify({ username, password, role }),
    }),

  setUserRole: (id: number, role: Role) =>
    request<{ ok: boolean }>(`/api/admin/users/${id}/role`, {
      method: "POST",
      body: JSON.stringify({ role }),
    }),

  // 习题：获取 / 缓存 / 提交批改 / 错题本 / 统计
  getExercise: (name: string) =>
    request<ExerciseListResponse>(`/api/exercise/${encodeURIComponent(name)}`),

  cacheExercise: (payload: ExerciseCachePayload) =>
    request<{ ok: boolean; count: number; reused: boolean }>("/api/exercise/cache", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  submitExercise: (questionId: number, choice: number) =>
    request<SubmitResult>("/api/exercise/submit", {
      method: "POST",
      body: JSON.stringify({ question_id: questionId, choice }),
    }),

  getWrongBook: () => request<{ wrong: WrongItem[] }>("/api/exercise/wrong"),

  getExerciseStats: () => request<ExerciseStats>("/api/exercise/stats"),

  // 成绩评估与实训报告
  getMyReport: () => request<GradeReport>("/api/grade/report"),

  getUserReport: (id: number) => request<GradeReport>(`/api/grade/report/${id}`),

  // 实训日志（操作审计）
  getLogs: () => request<{ logs: LogEntry[] }>("/api/logs"),

  getUserLogs: (id: number) =>
    request<{ user: UserInfo; logs: LogEntry[] }>(`/api/logs/${id}`),

  getScenes: () => request<ScenesResponse>("/api/scenes"),

  getTargets: () => request<TargetsResponse>("/api/targets"),

  getNetwork: () => request<NetworkResponse>("/api/network"),

  getTasks: (target: string) =>
    request<TaskCard>(`/api/tasks/${encodeURIComponent(target)}`),

  // 皮卡丘关卡知识库（公开只读接口）
  getLabKbPoints: (lab: string) =>
    request<LabKbList>(`/api/lab/kb?lab=${encodeURIComponent(lab)}`),

  getLabKbEntry: (lab: string, point: string) =>
    request<LabKbEntry>(
      `/api/lab/kb?lab=${encodeURIComponent(lab)}&point=${encodeURIComponent(point)}`,
    ),

  // 合法使用与合规声明（公开只读接口，登录页 / 帮助弹窗展示）
  getDisclaimer: () => request<ComplianceNotice>("/api/disclaimer"),

  logTutor: (payload: { question: string; answer: string; target: string; scene: string }) =>
    request<{ ok: boolean }>("/api/tutor/log", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  cacheGraph: (graph: GraphData) =>
    request<{ ok: boolean }>("/api/graph/cache", {
      method: "POST",
      body: JSON.stringify(graph),
    }),

  getGraph: (target: string) =>
    request<GraphData>(`/api/graph/${encodeURIComponent(target)}`),

  cacheDetail: (detail: DetailData) =>
    request<{ ok: boolean }>("/api/detail/cache", {
      method: "POST",
      body: JSON.stringify(detail),
    }),

  getDetail: (name: string) =>
    request<DetailData>(`/api/detail/${encodeURIComponent(name)}`),

  getProgress: () => request<ProgressResponse>("/api/progress"),

  toggleProgress: (knowledgeId: string) =>
    request<{ mastered: boolean }>("/api/progress/toggle", {
      method: "POST",
      body: JSON.stringify({ knowledge_id: knowledgeId }),
    }),

  resetProgress: () =>
    request<{ ok: boolean }>("/api/progress/reset", { method: "DELETE" }),

  getPath: (target: string) =>
    request<PathResponse>(`/api/path/${encodeURIComponent(target)}`),

  diagnose: (target: string) =>
    request<DiagnoseResponse>(`/api/diagnose/${encodeURIComponent(target)}`),

  getPlan: (target: string) =>
    request<PlanResponse>(`/api/plan/${encodeURIComponent(target)}`),

  addEdge: (target: string, payload: EdgePayload) =>
    request<{ ok: boolean }>(`/api/graph/${encodeURIComponent(target)}/edge`, {
      method: "POST",
      body: JSON.stringify({ from: payload.from, to: payload.to }),
    }),

  removeEdge: (target: string, payload: EdgePayload) =>
    request<{ ok: boolean }>(`/api/graph/${encodeURIComponent(target)}/edge`, {
      method: "DELETE",
      body: JSON.stringify({ from: payload.from, to: payload.to }),
    }),

  verifyGraph: (target: string, scene?: string) =>
    request<VerifyResponse>(
      `/api/graph/${encodeURIComponent(target)}/verify${scene ? `?scene=${encodeURIComponent(scene)}` : ""}`,
    ),

  getCorrections: (target: string) =>
    request<{ corrections: Correction[] }>(
      `/api/graph/${encodeURIComponent(target)}/corrections`,
    ),

  clearCorrections: (target: string) =>
    request<{ ok: boolean }>(
      `/api/graph/${encodeURIComponent(target)}/corrections`,
      { method: "DELETE" },
    ),

  getReviewQueue: (target: string, scene?: string) =>
    request<ReviewQueueResponse>(
      `/api/graph/${encodeURIComponent(target)}/review${scene ? `?scene=${encodeURIComponent(scene)}` : ""}`,
    ),

  submitEdgeLabel: (
    target: string,
    payload: { from: string; to: string; label: "correct" | "wrong" },
  ) =>
    request<{ ok: boolean; labeled: number }>(
      `/api/graph/${encodeURIComponent(target)}/review`,
      { method: "POST", body: JSON.stringify(payload) },
    ),
};
