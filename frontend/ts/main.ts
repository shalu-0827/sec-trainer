import QRCode from "qrcode";
import { api } from "./api-client";
import type { DiagnoseResponse, ExerciseQuestionData, GradeReport, GraphData, ComplianceNotice, LabKbEntry, LabKbPoint, LogEntry, PathResponse, PlanResponse, Role, TaskCard, UserInfo } from "./api-client";
import { getCurrentUser, initAuth, logout, roleLabel } from "./auth";
import { createGraphRenderer } from "./graph";
import type { ViewLink, ViewNode } from "./graph";
import { askTutor, generateDetail, generateExercises, generateGraph, resetTutorSession } from "./opencode-client";
import type { TutorProfile, TutorSite } from "./opencode-client";
import { speak, speechInputSupported, speechOutputSupported, startSpeechInput, stopSpeaking } from "./speech";
import { confirmDialog, showModal, toast } from "./ui";

const input = document.getElementById("target-input") as HTMLInputElement;
const generateBtn = document.getElementById("generate-btn") as HTMLButtonElement;
const regenerateBtn = document.getElementById("regenerate-btn") as HTMLButtonElement;
const colorblindBtn = document.getElementById("colorblind-btn") as HTMLButtonElement;
const resetBtn = document.getElementById("reset-btn") as HTMLButtonElement;
const svg = document.querySelector<SVGSVGElement>("#graph")!;
const tooltip = document.getElementById("tooltip") as HTMLDivElement;
const banner = document.getElementById("banner") as HTMLDivElement;
const detailView = document.getElementById("detail-drawer") as HTMLDivElement;
const detailClose = document.getElementById("detail-close") as HTMLButtonElement;
const detailTitle = document.getElementById("detail-title") as HTMLHeadingElement;
const detailExplanation = document.getElementById("detail-explanation") as HTMLParagraphElement;
const detailResources = document.getElementById("detail-resources") as HTMLUListElement;
const masterBtn = document.getElementById("master-btn") as HTMLButtonElement;
const diagnoseBox = document.getElementById("diagnose-box") as HTMLDivElement;
const pathList = document.getElementById("path-list") as HTMLDivElement;
const railTarget = document.getElementById("rail-target") as HTMLElement;
const railMastered = document.getElementById("rail-mastered") as HTMLElement;
const railMissing = document.getElementById("rail-missing") as HTMLElement;
const railCritical = document.getElementById("rail-critical") as HTMLDivElement;
const graphEmpty = document.getElementById("graph-empty") as HTMLDivElement;
const planBtn = document.getElementById("plan-btn") as HTMLButtonElement;
const planBox = document.getElementById("plan-box") as HTMLDivElement;
const edgeFrom = document.getElementById("edge-from") as HTMLSelectElement;
const edgeTo = document.getElementById("edge-to") as HTMLSelectElement;
const edgeAddBtn = document.getElementById("edge-add-btn") as HTMLButtonElement;
const edgeList = document.getElementById("edge-list") as HTMLDivElement;
const verifyBtn = document.getElementById("verify-btn") as HTMLButtonElement;
const verifyBox = document.getElementById("verify-box") as HTMLDivElement;
const correctionInfo = document.getElementById("correction-info") as HTMLDivElement;
const correctionClearBtn = document.getElementById(
  "correction-clear-btn",
) as HTMLButtonElement;
const reviewBtn = document.getElementById("review-btn") as HTMLButtonElement;
const reviewBox = document.getElementById("review-box") as HTMLDivElement;
const sceneSelect = document.getElementById("scene-select") as HTMLSelectElement;
const leftRail = document.getElementById("left-rail") as HTMLElement;
const rightPanel = document.getElementById("right-panel") as HTMLElement;
const leftResizer = document.getElementById("left-resizer") as HTMLElement;
const rightResizer = document.getElementById("right-resizer") as HTMLElement;

// 教学管理 / 用户区相关元素
const userArea = document.getElementById("user-area") as HTMLDivElement;
const teachingCard = document.getElementById("teaching-card") as HTMLDivElement;
const teachingRole = document.getElementById("teaching-role") as HTMLSpanElement;
const teachingBox = document.getElementById("teaching-box") as HTMLDivElement;
const adminBox = document.getElementById("admin-box") as HTMLDivElement;
const newUserName = document.getElementById("new-user-name") as HTMLInputElement;
const newUserPass = document.getElementById("new-user-pass") as HTMLInputElement;
const newUserRole = document.getElementById("new-user-role") as HTMLSelectElement;
const createUserBtn = document.getElementById("create-user-btn") as HTMLButtonElement;

// 习题练习相关元素
const exerciseBtn = document.getElementById("exercise-btn") as HTMLButtonElement;
const wrongBtn = document.getElementById("wrong-btn") as HTMLButtonElement;
const statsBtn = document.getElementById("stats-btn") as HTMLButtonElement;
const exerciseBox = document.getElementById("exercise-box") as HTMLDivElement;

// 实训报告相关元素
const reportBtn = document.getElementById("report-btn") as HTMLButtonElement;
const reportExportBtn = document.getElementById("report-export-btn") as HTMLButtonElement;
const reportBox = document.getElementById("report-box") as HTMLDivElement;
let lastReport: GradeReport | null = null;

// 实训日志相关元素
const logsBtn = document.getElementById("logs-btn") as HTMLButtonElement;
const logsBox = document.getElementById("logs-box") as HTMLDivElement;

// 语音 / 分享 / 帮助 / 加载态
const micBtn = document.getElementById("mic-btn") as HTMLButtonElement;
const shareBtn = document.getElementById("share-btn") as HTMLButtonElement;
const helpBtn = document.getElementById("help-btn") as HTMLButtonElement;
const complianceNotice = document.getElementById("compliance-notice") as HTMLDivElement;
const demoBanner = document.getElementById("demo-banner") as HTMLDivElement;
const demoExit = document.getElementById("demo-exit") as HTMLButtonElement;
const graphLoading = document.getElementById("graph-loading") as HTMLDivElement;
const graphLoadingText = document.getElementById("graph-loading-text") as HTMLParagraphElement;
const quickTargets = document.getElementById("quick-targets") as HTMLDivElement;
const targetSuggestions = document.getElementById("target-suggestions") as HTMLDataListElement;

// 引导式任务卡
const taskBtn = document.getElementById("task-btn") as HTMLButtonElement;
const taskSummary = document.getElementById("task-summary") as HTMLDivElement;
const taskDrawer = document.getElementById("task-drawer") as HTMLElement;
const taskClose = document.getElementById("task-close") as HTMLButtonElement;
const taskTitle = document.getElementById("task-title") as HTMLHeadingElement;
const taskCardSummary = document.getElementById("task-card-summary") as HTMLParagraphElement;
const taskProgress = document.getElementById("task-progress") as HTMLDivElement;
const taskSteps = document.getElementById("task-steps") as HTMLDivElement;
const taskLabs = document.getElementById("task-labs") as HTMLUListElement;
const taskDisclaimer = document.getElementById("task-disclaimer") as HTMLParagraphElement;

// AI 答疑
const tutorToggle = document.getElementById("tutor-toggle") as HTMLButtonElement;
const tutorDrawer = document.getElementById("tutor-drawer") as HTMLElement;
const tutorClose = document.getElementById("tutor-close") as HTMLButtonElement;
const tutorMessages = document.getElementById("tutor-messages") as HTMLDivElement;
const tutorInput = document.getElementById("tutor-input") as HTMLTextAreaElement;
const tutorSendBtn = document.getElementById("tutor-send-btn") as HTMLButtonElement;
const tutorMicBtn = document.getElementById("tutor-mic-btn") as HTMLButtonElement;
const tutorStatus = document.getElementById("tutor-status") as HTMLParagraphElement;
const tutorContext = document.getElementById("tutor-context") as HTMLParagraphElement;
const tutorProfile = document.getElementById("tutor-profile") as HTMLParagraphElement;
const tutorResetBtn = document.getElementById("tutor-reset-btn") as HTMLButtonElement;
const tutorSiteLab = document.getElementById("tutor-site-lab") as HTMLInputElement;
const tutorSiteStep = document.getElementById("tutor-site-step") as HTMLInputElement;
const tutorSitePoint = document.getElementById("tutor-site-point") as HTMLSelectElement;
const tutorSiteAction = document.getElementById("tutor-site-action") as HTMLTextAreaElement;
const tutorSiteExpected = document.getElementById("tutor-site-expected") as HTMLInputElement;
const tutorSiteActual = document.getElementById("tutor-site-actual") as HTMLInputElement;
const tutorSiteError = document.getElementById("tutor-site-error") as HTMLTextAreaElement;

// 朗读
const detailSpeakBtn = document.getElementById("detail-speak-btn") as HTMLButtonElement;
const detailStopBtn = document.getElementById("detail-stop-btn") as HTMLButtonElement;
const reportSpeakBtn = document.getElementById("report-speak-btn") as HTMLButtonElement;

// 当前实训场景：id 用于接口参数，name 用于生成提示词
let currentScene = "";
let currentSceneName = "";

// 演示模式：URL 带 ?demo=1 时不连接 AI，只使用预置数据
const demoMode = new URLSearchParams(location.search).get("demo") === "1";
const DEMO_TARGETS = ["SQL注入", "域渗透", "加壳与脱壳"];
const HISTORY_KEY = "sec-trainer-target-history";
const TASK_KEY_PREFIX = "sec-trainer-task";
let currentTask: TaskCard | null = null;
let taskChecks = new Set<string>();
let lastDetailText = "";
let tutorBusy = false;
let tutorContextKey = "";
let labKbPoints: LabKbPoint[] = [];

// 没选具体关卡时，用当前学习目标猜一个皮卡丘默认关卡；用户选了关卡则以选择为准
const PIKACHU_TARGET_POINTS: { match: RegExp; point: string }[] = [
  { match: /sql|注入/i, point: "sqli-numeric" },
  { match: /xss|跨站脚本/i, point: "xss-reflected-get" },
  { match: /csrf|跨站请求/i, point: "csrf-get" },
  { match: /暴力|brute/i, point: "bf-form" },
  { match: /rce|命令执行|代码执行/i, point: "rce-eval" },
  { match: /上传/i, point: "upload-client" },
  { match: /包含/i, point: "fi-local" },
  { match: /越权|权限/i, point: "over-horizontal" },
  { match: /ssrf|服务端请求/i, point: "ssrf-curl" },
  { match: /xxe|外部实体/i, point: "xxe-basic" },
  { match: /反序列化/i, point: "unserialize-basic" },
  { match: /目录遍历/i, point: "dir-traversal" },
  { match: /下载/i, point: "unsafe-download" },
  { match: /跳转/i, point: "url-redirect" },
];
let stopSpeechInput: (() => void) | null = null;
let remoteTargets: string[] = [];

// 整个页面的运行状态：当前图谱、目标、已掌握集合、关键缺失集合
interface AppState {
  graph: GraphData | null;
  target: string;
  mastered: Set<string>;
  critical: Set<string>;
  lowConfidence: Set<string>;
}

const state: AppState = {
  graph: null,
  target: "",
  mastered: new Set(),
  critical: new Set(),
  lowConfidence: new Set(),
};

let currentDetailNode: string | null = null;

// 创建图谱渲染器，并约定"点节点 / 双击节点"分别触发什么
const renderer = createGraphRenderer(svg, tooltip, {
  onNodeClick: (id) => showDetail(id),
  onNodeDblClick: (id) => {
    const node = state.graph?.nodes.find((n) => n.id === id);
    if (node) loadTarget(node.name, false);
  },
});

// ===== 可拖动侧栏：宽度持久化，拖动后让 D3 图重新居中 =====

const LEFT_WIDTH_KEY = "sec-trainer-left-width";
const RIGHT_WIDTH_KEY = "sec-trainer-right-width";
let resizeFrame = 0;

function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, value));
}

function scheduleGraphResize() {
  if (resizeFrame) return;
  resizeFrame = requestAnimationFrame(() => {
    resizeFrame = 0;
    renderer.resize();
  });
}

function applyPanelWidths() {
  const left = Number(localStorage.getItem(LEFT_WIDTH_KEY));
  const right = Number(localStorage.getItem(RIGHT_WIDTH_KEY));
  if (window.innerWidth <= 860) {
    leftRail.style.removeProperty("width");
  } else if (Number.isFinite(left) && left > 0) {
    const maxLeft = Math.min(420, Math.max(190, window.innerWidth - 620));
    leftRail.style.width = `${clamp(left, 190, maxLeft)}px`;
  } else {
    leftRail.style.removeProperty("width");
  }
  if (window.innerWidth <= 640) {
    rightPanel.style.removeProperty("width");
  } else if (Number.isFinite(right) && right > 0) {
    const maxRight = Math.min(680, Math.max(300, window.innerWidth - 480));
    rightPanel.style.width = `${clamp(right, 300, maxRight)}px`;
  } else {
    rightPanel.style.removeProperty("width");
  }
}

function setupResizer(
  handle: HTMLElement,
  panel: HTMLElement,
  storageKey: string,
  min: number,
  max: number,
  defaultWidth: number,
  invert: boolean,
  minViewport: number,
) {
  let startX = 0;
  let startWidth = 0;
  let dragging = false;
  let lastPointerDown = 0;

  const resetWidth = () => {
    panel.style.removeProperty("width");
    localStorage.removeItem(storageKey);
    handle.setAttribute("aria-valuenow", String(defaultWidth));
    scheduleGraphResize();
  };

  const maxForViewport = () =>
    invert
      ? Math.min(max, Math.max(min, window.innerWidth - 480))
      : Math.min(max, Math.max(min, window.innerWidth - 620));

  const onMove = (event: PointerEvent) => {
    if (!dragging) return;
    const dx = event.clientX - startX;
    const next = clamp(startWidth + (invert ? -dx : dx), min, maxForViewport());
    panel.style.width = `${next}px`;
    handle.setAttribute("aria-valuenow", String(Math.round(next)));
    scheduleGraphResize();
  };

  const stop = () => {
    if (!dragging) return;
    dragging = false;
    document.body.classList.remove("resizing");
    window.removeEventListener("pointermove", onMove);
    window.removeEventListener("pointerup", stop);
    window.removeEventListener("pointercancel", stop);
    localStorage.setItem(storageKey, String(panel.offsetWidth));
    scheduleGraphResize();
  };

  handle.setAttribute("aria-valuemin", String(min));
  handle.setAttribute("aria-valuemax", String(max));
  handle.setAttribute("aria-valuenow", String(panel.offsetWidth || defaultWidth));

  handle.addEventListener("pointerdown", (event) => {
    if (window.innerWidth <= minViewport) return;
    const now = Date.now();
    // pointerdown 里 preventDefault 会吞掉 dblclick，所以自己判断双击
    if (now - lastPointerDown < 300) {
      lastPointerDown = 0;
      resetWidth();
      return;
    }
    lastPointerDown = now;
    event.preventDefault();
    dragging = true;
    startX = event.clientX;
    startWidth = panel.offsetWidth;
    document.body.classList.add("resizing");
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", stop);
    window.addEventListener("pointercancel", stop);
  });

  // 某些浏览器在 preventDefault 后仍会派发 dblclick，保留一份兜底
  handle.addEventListener("dblclick", resetWidth);

  handle.addEventListener("keydown", (event) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    const delta = event.key === "ArrowRight" ? 16 : -16;
    const next = clamp(panel.offsetWidth + (invert ? -delta : delta), min, maxForViewport());
    panel.style.width = `${next}px`;
    localStorage.setItem(storageKey, String(next));
    handle.setAttribute("aria-valuenow", String(next));
    scheduleGraphResize();
  });
}

function initResizers() {
  setupResizer(leftResizer, leftRail, LEFT_WIDTH_KEY, 190, 420, 250, false, 860);
  setupResizer(rightResizer, rightPanel, RIGHT_WIDTH_KEY, 300, 680, 350, true, 640);
  applyPanelWidths();
  window.addEventListener("resize", () => {
    applyPanelWidths();
    scheduleGraphResize();
  });
}

// 结果容器保留原 id；有数据写入时自动展开父级 details，避免“有数据但看不到”
function initResultAutoOpen() {
  const ids = [
    "diagnose-box",
    "path-list",
    "plan-box",
    "exercise-box",
    "report-box",
    "logs-box",
  ];
  for (const id of ids) {
    const el = document.getElementById(id);
    if (!el) continue;
    const details = el.closest("details.result-details") as HTMLDetailsElement | null;
    if (!details) continue;
    const sync = () => {
      const hasContent =
        (el.textContent ?? "").trim().length > 0 || el.childElementCount > 0;
      details.open = hasContent;
    };
    new MutationObserver(sync).observe(el, {
      childList: true,
      subtree: true,
      characterData: true,
    });
  }
}

// 顶栏“更多”菜单：低频按钮放这里，菜单用 fixed 定位避免窄屏溢出
function initMoreMenu() {
  const moreBtn = document.getElementById("more-btn") as HTMLButtonElement | null;
  const panel = document.getElementById("more-menu-panel") as HTMLDivElement | null;
  if (!moreBtn || !panel) return;

  const close = () => {
    panel.classList.add("hidden");
    moreBtn.setAttribute("aria-expanded", "false");
  };

  const open = () => {
    const rect = moreBtn.getBoundingClientRect();
    const width = 180;
    const left = Math.max(
      12,
      Math.min(rect.right - width, window.innerWidth - width - 12),
    );
    panel.style.top = `${rect.bottom + 6}px`;
    panel.style.left = `${left}px`;
    panel.classList.remove("hidden");
    moreBtn.setAttribute("aria-expanded", "true");
  };

  moreBtn.addEventListener("click", (event) => {
    event.stopPropagation();
    if (panel.classList.contains("hidden")) open();
    else close();
  });

  panel.addEventListener("click", (event) => {
    if ((event.target as HTMLElement).closest("button")) close();
  });

  document.addEventListener("click", (event) => {
    if (
      !panel.classList.contains("hidden") &&
      !panel.contains(event.target as Node) &&
      event.target !== moreBtn
    ) {
      close();
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") close();
  });

  window.addEventListener("resize", close);
}

// 把错误转成可显示的文本
function errorMessage(err: unknown): string {
  if (err instanceof Error) return err.message;
  return String(err);
}

// AI 调用失败的常见原因是服务没启动；把浏览器的 "Failed to fetch" 翻译成人话
function aiErrorMessage(err: unknown): string {
  const message = errorMessage(err);
  if (/free usage limit|opencode go/i.test(message)) {
    return "免费模型额度已用完：请在 OpenCode 中订阅或充值，或在 .env 换用有额度的模型";
  }
  if (/failed to fetch|networkerror|fetch failed|econnrefused|connection/i.test(message)) {
    return "AI 服务连接失败，请确认 OpenCode 已启动（默认 54321 端口），或检查 .env 配置";
  }
  return message;
}

// 生成 / 计划进行时禁用按钮并显示加载态，防止重复点击
function setBusy(busy: boolean, label?: string) {
  generateBtn.disabled = busy;
  regenerateBtn.disabled = busy || demoMode;
  graphLoading.classList.toggle("hidden", !busy);
  if (label) graphLoadingText.textContent = label;
  document.body.classList.toggle("is-busy", busy);
}

// 显示顶部提示条（isError=true 时显示成红色）
function showBanner(text: string, isError: boolean) {
  banner.textContent = text;
  banner.classList.toggle("error", isError);
  banner.classList.remove("hidden");
}

// 隐藏顶部提示条
function hideBanner() {
  banner.classList.add("hidden");
}

// 演示用：输入"演示422"时故意造一个非法图，用来展示后端的 422 校验
function demoInvalidGraph(name: string, graph: GraphData): void {
  if (!name.includes("演示422")) return;
  graph.edges.push({ from: name, to: name });
  graph.edges.push({ from: "不存在的前置知识", to: "另一个不存在的知识点" });
}

// 把后端图数据 + 前端进度，转换成渲染器要的"视图节点"（带 mastered/isTarget/isCritical 标记）
function buildViewNodes(): ViewNode[] {
  const g = state.graph!;
  return g.nodes.map((n) => ({
    id: n.id,
    name: n.name,
    difficulty: n.difficulty,
    category: n.category,
    mastered: state.mastered.has(n.name),
    isTarget: n.name === state.target,
    isCritical: state.critical.has(n.name),
  }));
}

// 重画图谱并刷新右侧面板（核心刷新入口）
function render() {
  if (!state.graph) {
    graphEmpty.classList.remove("hidden");
    return;
  }
  graphEmpty.classList.add("hidden");
  const nodes = buildViewNodes();
  const links: ViewLink[] = state.graph.edges.map((e) => ({
    source: e.from,
    target: e.to,
    low: state.lowConfidence.has(`${e.from}->${e.to}`),
  }));
  renderer.setData(nodes, links);
  populateEdgeSelects();
  renderEdgeList();
  refreshCorrections();
  refreshSide();
}

// 显示/刷新"人工修正"信息：这是 HITL 反馈驱动迭代的可见入口
async function refreshCorrections() {
  if (!state.target) {
    correctionInfo.textContent = "人工修正会在「重新生成」后自动保留";
    return;
  }
  try {
    const { corrections } = await api.getCorrections(state.target);
    if (corrections.length === 0) {
      correctionInfo.textContent = "暂无人工修正（修改依赖边后会自动记录）";
      return;
    }
    const adds = corrections.filter((c) => c.action === "add").length;
    const removes = corrections.length - adds;
    correctionInfo.textContent = `已保留 ${corrections.length} 处人工修正（新增 ${adds} / 删除 ${removes}），重新生成后仍生效`;
  } catch {
    correctionInfo.textContent = "读取人工修正失败";
  }
}

function edgeKey(e: { from: string; to: string }): string {
  return `${e.from}->${e.to}`;
}

function populateEdgeSelects() {
  const nodes = state.graph?.nodes ?? [];
  edgeFrom.innerHTML = "";
  edgeTo.innerHTML = "";
  for (const n of nodes) {
    const o1 = document.createElement("option");
    o1.value = n.id;
    o1.textContent = n.name;
    edgeFrom.appendChild(o1);
    const o2 = document.createElement("option");
    o2.value = n.id;
    o2.textContent = n.name;
    edgeTo.appendChild(o2);
  }
}

function renderEdgeList() {
  edgeList.innerHTML = "";
  const edges = state.graph?.edges ?? [];
  if (edges.length === 0) {
    edgeList.textContent = "暂无依赖边";
    return;
  }
  const byId = new Map((state.graph?.nodes ?? []).map((n) => [n.id, n.name]));
  for (const e of edges) {
    const row = document.createElement("div");
    row.className = "edge-row";
    const label = document.createElement("b");
    label.textContent = `${byId.get(e.from) ?? e.from} → ${byId.get(e.to) ?? e.to}`;
    row.appendChild(label);
    const del = document.createElement("button");
    del.textContent = "删除";
    del.addEventListener("click", () => removeEdge(e.from, e.to));
    row.appendChild(del);
    edgeList.appendChild(row);
  }
}

async function addEdge(from: string, to: string) {
  if (!state.target) return;
  if (from === to) {
    toast("不能添加自环", "error");
    return;
  }
  try {
    await api.addEdge(state.target, { from, to });
    state.graph = await api.getGraph(state.target);
    populateEdgeSelects();
    renderEdgeList();
    render();
    toast("依赖边已添加，修正已记录", "success");
  } catch (err) {
    const e = err as Error & { status?: number };
    toast(e.status === 422 ? `不合法：${errorMessage(err)}` : errorMessage(err), "error");
  }
}

async function removeEdge(from: string, to: string) {
  if (!state.target) return;
  try {
    await api.removeEdge(state.target, { from, to });
    state.graph = await api.getGraph(state.target);
    populateEdgeSelects();
    renderEdgeList();
    render();
    toast("依赖边已删除，修正已记录", "success");
  } catch (err) {
    toast(errorMessage(err), "error");
  }
}

async function runVerify() {
  if (!state.target) {
    toast("请先生成图谱", "info");
    return;
  }
  verifyBox.innerHTML = '<p class="muted">正在对照实训语料核验…</p>';
  try {
    const v = await api.verifyGraph(state.target, state.graph?.scene || currentScene);
    verifyBox.innerHTML = "";
    if (v.edges.length === 0) {
      verifyBox.textContent = "无依赖边";
      return;
    }
    for (const e of v.edges) {
      const byId = new Map((state.graph?.nodes ?? []).map((n) => [n.id, n.name]));
      const row = document.createElement("div");
      row.className = `v-row ${e.corroborated ? "conf" : "low"}`;
      const label = document.createElement("b");
      label.textContent = `${byId.get(e.from) ?? e.from} → ${byId.get(e.to) ?? e.to}`;
      const badge = document.createElement("span");
      badge.className = "badge";
      badge.textContent = e.corroborated ? "一致" : "低置信";
      row.appendChild(label);
      row.appendChild(badge);
      row.appendChild(document.createTextNode(` ${(e.confidence * 100).toFixed(0)}%`));
      if (e.source) {
        const src = document.createElement("span");
        src.className = "v-source";
        src.textContent = `来源：${e.source}`;
        row.appendChild(src);
      }
      verifyBox.appendChild(row);
    }
    const meta = document.createElement("p");
    meta.className = "plan-meta";
    meta.textContent = `共 ${v.edges.length} 条边 · 低置信 ${v.low_confidence.length} 条 · 语料 ${v.corpus_chars} 字 / ${v.segments} 段`;
    verifyBox.appendChild(meta);

    // 把低置信边在图上标成虚线，直观看到"哪里可能有幻觉"
    state.lowConfidence = new Set(
      v.low_confidence.map((x) => `${x.from}->${x.to}`),
    );
    render();
  } catch (err) {
    verifyBox.innerHTML = `<p class="muted">核验失败：${errorMessage(err)}</p>`;
  }
}

// 主动学习：让系统挑出最不确定的边，请用户确认/纠错
async function runReview() {
  if (!state.target) {
    toast("请先生成图谱", "info");
    return;
  }
  reviewBox.innerHTML = '<p class="muted">正在挑选最不确定的边…</p>';
  try {
    const result = await api.getReviewQueue(state.target, state.graph?.scene || currentScene);
    reviewBox.innerHTML = "";
    if (result.queue.length === 0) {
      reviewBox.textContent = `没有待确认的边（共 ${result.total_edges} 条，已标注 ${result.labeled} 条）`;
      return;
    }
    const byId = new Map((state.graph?.nodes ?? []).map((n) => [n.id, n.name]));
    for (const edge of result.queue) {
      const row = document.createElement("div");
      row.className = `v-row ${edge.corroborated ? "conf" : "low"}`;
      const label = document.createElement("b");
      label.textContent = `${byId.get(edge.from) ?? edge.from} → ${byId.get(edge.to) ?? edge.to}`;
      row.appendChild(label);
      const pct = document.createElement("span");
      pct.textContent = `不确定 ${(edge.uncertainty * 100).toFixed(0)}%`;
      row.appendChild(pct);
      const okBtn = document.createElement("button");
      okBtn.textContent = "确认正确";
      okBtn.addEventListener("click", () => labelEdge(edge.from, edge.to, "correct"));
      const noBtn = document.createElement("button");
      noBtn.textContent = "标记错误";
      noBtn.addEventListener("click", () => labelEdge(edge.from, edge.to, "wrong"));
      row.appendChild(okBtn);
      row.appendChild(noBtn);
      reviewBox.appendChild(row);
    }
    const meta = document.createElement("p");
    meta.className = "plan-meta";
    meta.textContent = `共 ${result.total_edges} 条边 · 已人工标注 ${result.labeled} 条 · 本次挑出最不确定的 ${result.queue.length} 条`;
    reviewBox.appendChild(meta);
  } catch (err) {
    reviewBox.innerHTML = `<p class="muted">挑选失败：${errorMessage(err)}</p>`;
  }
}

// 提交一条人工判定；标记错误会同时删边，然后刷新图谱与队列
async function labelEdge(from: string, to: string, label: "correct" | "wrong") {
  if (!state.target) return;
  try {
    await api.submitEdgeLabel(state.target, { from, to, label });
    if (label === "wrong") {
      state.graph = await api.getGraph(state.target);
      render();
    }
    toast(label === "correct" ? "已确认这条依赖边" : "已标记错误并删除该边", "success");
    await runReview();
  } catch (err) {
    toast(errorMessage(err), "error");
  }
}

// 刷新左侧"学习进度"栏
function renderRail() {
  const g = state.graph;
  railTarget.textContent = state.target || "—";
  railMastered.textContent = String(state.mastered.size);
  railMissing.textContent = g
    ? String(g.nodes.filter((n) => !state.mastered.has(n.name)).length)
    : "—";
  railCritical.innerHTML = "";
  if (state.critical.size === 0) {
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = "暂无关键缺失";
    railCritical.appendChild(p);
  } else {
    [...state.critical].sort().forEach((name) => {
      const chip = document.createElement("span");
      chip.className = "critical-chip";
      chip.textContent = name;
      railCritical.appendChild(chip);
    });
  }
}

// 把学习路径按层渲染成右侧列表
function renderPath(layers: PathResponse["layers"]) {
  pathList.innerHTML = "";
  layers.forEach((layer, index) => {
    const wrap = document.createElement("div");
    wrap.className = "path-layer";

    const header = document.createElement("div");
    header.className = "path-layer-title";
    header.textContent = `第 ${index + 1} 层`;
    wrap.appendChild(header);

    const sub = document.createElement("ol");
    sub.className = "path-items";
    layer.forEach((name) => {
      const item = document.createElement("li");
      item.className = "path-item";
      const dot = document.createElement("span");
      dot.className = `path-dot ${state.critical.has(name) ? "dot-critical" : "dot-normal"}`;
      item.appendChild(dot);
      const label = document.createElement("span");
      label.textContent = name;
      item.appendChild(label);
      sub.appendChild(item);
    });
    wrap.appendChild(sub);
    pathList.appendChild(wrap);
  });
}

// 把诊断结果（缺失数 / 关键缺失 / 推荐顺序）渲染到右侧
function renderDiagnose(diag: DiagnoseResponse) {
  diagnoseBox.innerHTML = "";
  const stat = document.createElement("div");
  stat.className = "diag-stat";
  const num = document.createElement("span");
  num.className = "diag-num";
  num.textContent = String(diag.missing_count);
  const label = document.createElement("span");
  label.textContent = "个缺失知识";
  stat.appendChild(num);
  stat.appendChild(label);
  diagnoseBox.appendChild(stat);

  if (diag.critical.length > 0) {
    const block = document.createElement("div");
    block.className = "diag-block";
    const title = document.createElement("div");
    title.className = "diag-block-title";
    title.textContent = "关键缺失";
    block.appendChild(title);
    const chips = document.createElement("div");
    chips.className = "chip-row";
    diag.critical.forEach((name) => {
      const chip = document.createElement("span");
      chip.className = "critical-chip";
      chip.textContent = name;
      chips.appendChild(chip);
    });
    block.appendChild(chips);
    diagnoseBox.appendChild(block);
  }

  if (diag.recommended.length > 0) {
    const block = document.createElement("div");
    block.className = "diag-block";
    const title = document.createElement("div");
    title.className = "diag-block-title";
    title.textContent = "推荐顺序";
    block.appendChild(title);
    const chain = document.createElement("div");
    chain.className = "rec-chain";
    diag.recommended.forEach((name, i) => {
      const step = document.createElement("span");
      step.className = "rec-step";
      step.textContent = name;
      chain.appendChild(step);
      if (i < diag.recommended.length - 1) {
        const arrow = document.createElement("span");
        arrow.className = "rec-arrow";
        arrow.textContent = "→";
        chain.appendChild(arrow);
      }
    });
    block.appendChild(chain);
    diagnoseBox.appendChild(block);
  }
}

// 画完图后，并行向后端要"路径 + 诊断"并刷新右侧面板
async function refreshSide() {
  if (!state.graph) return;
  try {
    const [path, diag] = await Promise.all([
      api.getPath(state.target),
      api.diagnose(state.target),
    ]);
    state.critical = new Set(diag.critical);
    renderer.update(buildViewNodes());
    renderPath(path.layers);
    renderDiagnose(diag);
    renderRail();
    const done = state.mastered.has(state.target) && diag.missing_count === 0;
    if (done) showBanner("目标已达成！", false);
    else hideBanner();
  } catch {
    diagnoseBox.innerHTML = "";
    pathList.innerHTML = "";
    renderRail();
    hideBanner();
  }
}

// 核心入口：用户输入目标后，先查缓存；没有就让 AI 生成并入库（对应汇报里的数据流）
async function loadTarget(target: string, force: boolean) {
  const normalized = normalizeTarget(target);
  if (!normalized.ok) {
    markInvalid(normalized.error ?? "输入不合法");
    return;
  }
  const name = normalized.value;
  closeDrawers();
  setBusy(true, "正在读取图谱…");
  try {
    let graph: GraphData | null = null;
    if (!force) {
      try {
        graph = await api.getGraph(name);
      } catch {
        graph = null;
      }
    }
    if (!graph) {
      if (demoMode) {
        toast(`离线演示模式只支持预置目标：${DEMO_TARGETS.join("、")}`, "info");
        return;
      }
      setBusy(true, "AI 正在生成图谱，可能需要 1–2 分钟…");
      const fresh = await generateGraph(name, currentSceneName || "网络攻防");
      fresh.target = name;
      fresh.scene = currentScene;
      demoInvalidGraph(name, fresh);
      await api.cacheGraph(fresh);
      // 取回后端归一化后的图：节点 id = 名称，这样 HITL 改边才能对上
      graph = await api.getGraph(name);
    }
    state.target = name;
    state.graph = graph;
    state.lowConfidence = new Set();
    state.mastered = new Set((await api.getProgress()).mastered);
    currentTask = null;
    taskSummary.textContent = "把学习路径变成可执行步骤，含关键操作、注意事项、自检点和推荐靶场";
    rememberTarget(name);
    updateUrl(name);
    render();
  } catch (err) {
    const e = err as Error & { status?: number };
    if (e.status === 422) {
      showBanner(`图谱数据异常，请重新生成（${errorMessage(err)}）`, true);
    } else {
      toast(aiErrorMessage(err), "error");
    }
  } finally {
    setBusy(false);
  }
}

// 刷新"标记已掌握"按钮上的文字
function updateMasterBtn() {
  if (!currentDetailNode) return;
  masterBtn.textContent = state.mastered.has(currentDetailNode)
    ? "取消已掌握"
    : "标记已掌握";
}

// 点节点弹出详情：先查缓存资料，没有就让 AI 生成
async function showDetail(id: string) {
  const node = state.graph?.nodes.find((n) => n.id === id);
  if (!node) return;
  stopSpeaking();
  currentDetailNode = node.name;
  detailTitle.textContent = node.name;
  detailExplanation.textContent = "加载中...";
  detailResources.innerHTML = "";
  lastDetailText = "";
  openDrawer(detailView);
  updateMasterBtn();
  try {
    let detail;
    try {
      detail = await api.getDetail(node.name);
    } catch {
      if (demoMode) {
        detailExplanation.textContent = "离线演示模式下，该知识点暂无缓存资料。";
        return;
      }
      detail = await generateDetail(node.name);
      await api.cacheDetail(detail);
    }
    detailExplanation.textContent = detail.explanation;
    lastDetailText = detail.explanation;
    detailResources.innerHTML = "";
    for (const resource of detail.resources) {
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = resource.url;
      a.target = "_blank";
      a.rel = "noopener";
      a.textContent = `[${resource.type}] ${resource.title}`;
      li.appendChild(a);
      const meta = document.createElement("div");
      meta.className = "difficulty";
      meta.textContent = `${resource.difficulty} · ${resource.reason}`;
      li.appendChild(meta);
      detailResources.appendChild(li);
    }
  } catch (err) {
    detailExplanation.textContent = aiErrorMessage(err);
  }
}

// 一次计划最多展开的节点数（避免资料太多太慢）
const PLAN_CAP = 8;

// 一键生成学习计划：先向后端要分层方案，再逐个补资料（已生成的走缓存）
async function runPlan() {
  if (!state.graph || !state.target) {
    toast("请先生成图谱", "info");
    return;
  }
  planBtn.disabled = true;
  planBtn.textContent = "生成中…";
  planBox.innerHTML = '<p class="muted">正在编排计划…</p>';
  try {
    const plan = await api.getPlan(state.target);
    const order: string[] = plan.days.flatMap((d) => d.items.map((it) => it.name));
    const pick = [...new Set(order)].slice(0, PLAN_CAP);
    const details: Record<string, string> = {};
    let aiCalls = 0;
    const t0 = performance.now();
    let doneCount = 0;
    for (const name of pick) {
      doneCount++;
      planBox.innerHTML = `<p class="muted">正在生成资料（${doneCount}/${pick.length}）：${name}…</p>`;
      try {
        const detail = await api.getDetail(name);
        details[name] = detail.explanation;
      } catch {
        if (demoMode) {
          details[name] = "（离线演示模式：该知识点暂无缓存资料）";
          continue;
        }
        const detail = await generateDetail(name);
        details[name] = detail.explanation;
        await api.cacheDetail(detail);
        aiCalls++;
      }
    }
    const seconds = ((performance.now() - t0) / 1000).toFixed(1);
    renderPlan(plan, details, aiCalls, seconds);
  } catch (err) {
    planBox.innerHTML = `<p class="muted">生成失败：${aiErrorMessage(err)}</p>`;
  } finally {
    planBtn.disabled = false;
    planBtn.textContent = "一键生成实训计划";
  }
}

// 把计划渲染成"按天"的卡片
function renderPlan(
  plan: PlanResponse,
  details: Record<string, string>,
  aiCalls: number,
  seconds: string,
) {
  planBox.innerHTML = "";
  for (const day of plan.days) {
    const dayEl = document.createElement("div");
    dayEl.className = "plan-day";
    const title = document.createElement("div");
    title.className = "plan-day-title";
    title.textContent = `第 ${day.day} 天 · ${day.items.length} 个知识点`;
    dayEl.appendChild(title);
    for (const it of day.items) {
      const name = it.name;
      const item = document.createElement("div");
      item.className = "plan-item";
      if (it.type === "review") item.classList.add("plan-item-review");
      if (state.critical.has(name)) item.classList.add("plan-item-critical");
      const label = document.createElement("div");
      label.className = "plan-item-name";
      const nameText = document.createElement("span");
      nameText.textContent = name;
      label.appendChild(nameText);
      if (it.type === "review") {
        const chip = document.createElement("span");
        chip.className = "review-chip";
        chip.textContent = "复习";
        label.appendChild(chip);
      }
      if (state.critical.has(name)) {
        const chip = document.createElement("span");
        chip.className = "critical-chip";
        chip.textContent = "关键缺失";
        label.appendChild(chip);
      }
      item.appendChild(label);
      if (it.task_step) {
        const link = document.createElement("button");
        link.type = "button";
        link.className = "task-step-link";
        link.textContent = `↳ 任务卡第 ${it.task_step.index} 步：${it.task_step.title}`;
        link.addEventListener("click", () => void jumpToTaskStep(it.task_step!.index));
        item.appendChild(link);
      }
      const exp = details[name];
      if (exp) {
        const p = document.createElement("p");
        p.className = "plan-expl";
        p.textContent = exp.length > 80 ? exp.slice(0, 80) + "…" : exp;
        item.appendChild(p);
      }
      dayEl.appendChild(item);
    }
    planBox.appendChild(dayEl);
  }
  const meta = document.createElement("p");
  meta.className = "plan-meta";
  meta.textContent = `基于你的已掌握进度自适应生成 · 本次 AI 生成资料 ${aiCalls} 次 · 耗时 ${seconds} 秒 · 资料已缓存，再次生成秒开`;
  planBox.appendChild(meta);
}

planBtn.addEventListener("click", runPlan);

// 依赖边编辑（HITL 纠错）与检索增强验证
edgeAddBtn.addEventListener("click", () => addEdge(edgeFrom.value, edgeTo.value));
verifyBtn.addEventListener("click", runVerify);
reviewBtn.addEventListener("click", runReview);

// 清空人工修正：之后重新生成不再叠加这些修改
correctionClearBtn.addEventListener("click", async () => {
  if (!state.target) {
    toast("请先生成图谱", "info");
    return;
  }
  const ok = await confirmDialog(
    "清空该目标下所有人工修正？重新生成后将不再保留这些修改。",
    "清空人工修正",
  );
  if (!ok) return;
  try {
    await api.clearCorrections(state.target);
    await refreshCorrections();
    toast("已清空人工修正", "success");
  } catch (err) {
    toast(errorMessage(err), "error");
  }
});

// 色盲模拟开关：切 body 的 colorblind 样式 + 通知渲染器
colorblindBtn.addEventListener("click", () => {
  const on = colorblindBtn.classList.toggle("active");
  document.body.classList.toggle("colorblind", on);
  renderer.setColorBlindMode(on);
});

// 点"标记已掌握"：调后端切换进度并刷新页面
masterBtn.addEventListener("click", async () => {
  if (!currentDetailNode) return;
  try {
    const mastered = await api.toggleProgress(currentDetailNode);
    state.mastered = new Set((await api.getProgress()).mastered);
    renderer.update(buildViewNodes());
    updateMasterBtn();
    toast(mastered.mastered ? "已标记为掌握" : "已取消掌握", "success");
    await refreshSide();
  } catch (err) {
    toast(errorMessage(err), "error");
  }
});

// 重置所有学习进度
resetBtn.addEventListener("click", async () => {
  const ok = await confirmDialog("确定要重置所有进度吗？此操作不可撤销。", "重置进度");
  if (!ok) return;
  try {
    await api.resetProgress();
    state.mastered = new Set();
    currentDetailNode = null;
    closeDrawers();
    renderer.update(buildViewNodes());
    await refreshSide();
    toast("进度已重置", "success");
  } catch (err) {
    toast(errorMessage(err), "error");
  }
});

detailClose.addEventListener("click", () => closeDrawers());
svg.addEventListener("click", () => closeDrawers());

// 绑定"生成 / 重新生成 / 回车"三种触发方式
generateBtn.addEventListener("click", () => void loadTarget(input.value, false));
regenerateBtn.addEventListener("click", () => void loadTarget(input.value, true));
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    event.preventDefault();
    void loadTarget(input.value, false);
  }
});
input.addEventListener("input", () => {
  input.classList.remove("invalid");
  input.removeAttribute("aria-invalid");
});

// 初始化实训场景选择器：拉取后端场景清单并默认选中 default
async function initScenes() {
  try {
    const { scenes, default: def } = await api.getScenes();
    sceneSelect.innerHTML = "";
    for (const s of scenes) {
      const option = document.createElement("option");
      option.value = s.id;
      option.textContent = s.name;
      option.title = s.description;
      sceneSelect.appendChild(option);
    }
    setScene(def || scenes[0]?.id || "");
  } catch {
    // 场景加载失败不阻塞页面
  }
}

// 切换场景：后续生成 / 核验都以新场景为准
sceneSelect.addEventListener("change", () => setScene(sceneSelect.value));

// 拉取当前用户的已掌握进度
async function refreshProgress() {
  try {
    state.mastered = new Set((await api.getProgress()).mastered);
  } catch (err) {
    showBanner(errorMessage(err), true);
  }
}

// 顶部用户区：用户名 + 角色徽标 + 退出
function renderUserArea(user: UserInfo) {
  userArea.innerHTML = "";
  const name = document.createElement("span");
  name.className = "user-name";
  name.textContent = user.username;
  const badge = document.createElement("span");
  badge.className = `role-badge role-${user.role}`;
  badge.textContent = roleLabel(user.role);
  const out = document.createElement("button");
  out.className = "logout-btn";
  out.textContent = "退出";
  out.addEventListener("click", () => logout());
  userArea.appendChild(name);
  userArea.appendChild(badge);
  userArea.appendChild(out);
}

// 教学管理：教师 / 管理员查看学员进度；管理员额外可创建用户 / 改角色
async function initTeaching(user: UserInfo) {
  // 高级工具（图谱纠错 / 语料核验 / 主动学习）只对教师 / 管理员开放，学员不显示
  const advTools = document.getElementById("advanced-tools-group");
  if (advTools) advTools.hidden = user.role !== "teacher" && user.role !== "admin";
  if (user.role !== "teacher" && user.role !== "admin") return;
  teachingCard.classList.remove("hidden");
  teachingRole.textContent = roleLabel(user.role);
  if (user.role === "admin") adminBox.classList.remove("hidden");
  await refreshTeaching();
}

async function refreshTeaching() {
  try {
    const { users } = await api.teachingOverview();
    const isAdmin = getCurrentUser()?.role === "admin";
    teachingBox.innerHTML = "";
    const table = document.createElement("table");
    table.className = "teaching-table";
    const thead = document.createElement("thead");
    thead.innerHTML = `<tr><th>用户</th><th>角色</th><th>已掌握</th><th>答题</th><th>正确率</th><th>报告</th><th>日志</th>${isAdmin ? "<th>改角色</th>" : ""}</tr>`;
    table.appendChild(thead);
    const tbody = document.createElement("tbody");
    for (const u of users) {
      const tr = document.createElement("tr");
      const nameCell = document.createElement("td");
      nameCell.textContent = u.username;
      const roleCell = document.createElement("td");
      roleCell.textContent = roleLabel(u.role);
      const masteredCell = document.createElement("td");
      masteredCell.textContent = String(u.mastered);
      const attemptsCell = document.createElement("td");
      attemptsCell.textContent = String(u.attempts);
      const accuracyCell = document.createElement("td");
      accuracyCell.textContent = `${u.accuracy}%`;
      tr.appendChild(nameCell);
      tr.appendChild(roleCell);
      tr.appendChild(masteredCell);
      tr.appendChild(attemptsCell);
      tr.appendChild(accuracyCell);

      // 查看该学员的实训报告（渲染到右下角"实训报告"卡片）
      const reportCell = document.createElement("td");
      const reportBtn = document.createElement("button");
      reportBtn.className = "mini-btn";
      reportBtn.textContent = "查看";
      reportBtn.addEventListener("click", async () => {
        try {
          renderReport(await api.getUserReport(u.id), reportBox);
          reportBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
        } catch (err) {
          toast(errorMessage(err), "error");
        }
      });
      reportCell.appendChild(reportBtn);
      tr.appendChild(reportCell);

      // 查看该学员的操作日志
      const logsCell = document.createElement("td");
      const logsViewBtn = document.createElement("button");
      logsViewBtn.className = "mini-btn";
      logsViewBtn.textContent = "查看";
      logsViewBtn.addEventListener("click", async () => {
        try {
          const { logs } = await api.getUserLogs(u.id);
          renderLogs(logs, logsBox);
          logsBox.scrollIntoView({ behavior: "smooth", block: "nearest" });
        } catch (err) {
          toast(errorMessage(err), "error");
        }
      });
      logsCell.appendChild(logsViewBtn);
      tr.appendChild(logsCell);

      if (isAdmin) {
        const actionCell = document.createElement("td");
        const select = document.createElement("select");
        for (const role of ["student", "teacher", "admin"] as Role[]) {
          const opt = document.createElement("option");
          opt.value = role;
          opt.textContent = roleLabel(role);
          if (role === u.role) opt.selected = true;
          select.appendChild(opt);
        }
        select.addEventListener("change", async () => {
          try {
            await api.setUserRole(u.id, select.value as Role);
            await refreshTeaching();
          } catch (err) {
            toast(errorMessage(err), "error");
          }
        });
        actionCell.appendChild(select);
        tr.appendChild(actionCell);
      }
      tbody.appendChild(tr);
    }
    table.appendChild(tbody);
    teachingBox.appendChild(table);
  } catch (err) {
    teachingBox.textContent = `读取失败：${errorMessage(err)}`;
  }
}

createUserBtn.addEventListener("click", async () => {
  const username = newUserName.value.trim();
  const password = newUserPass.value;
  const role = newUserRole.value as Role;
  try {
    await api.createUser(username, password, role);
    newUserName.value = "";
    newUserPass.value = "";
    showBanner(`已创建 ${roleLabel(role)}：${username}`, false);
    await refreshTeaching();
  } catch (err) {
    toast(errorMessage(err), "error");
  }
});

// ===== 习题练习：大模型出题 → 后端批改 → 错题本 / 统计 =====

// 生成（或读取缓存的）目标知识点习题
async function runExercise() {
  if (!state.target) {
    toast("请先生成图谱并确定目标知识点", "info");
    return;
  }
  exerciseBtn.disabled = true;
  exerciseBox.innerHTML = '<p class="muted">正在准备习题…</p>';
  try {
    let questions: ExerciseQuestionData[];
    try {
      questions = (await api.getExercise(state.target)).questions;
    } catch {
      if (demoMode) {
        exerciseBox.innerHTML = `<p class="muted">离线演示模式只支持已缓存习题：${DEMO_TARGETS.join("、")}。</p>`;
        return;
      }
      // 未缓存 → 让大模型出题，再回传后端缓存
      const generated = await generateExercises(state.target, currentSceneName || "网络攻防", 3);
      await api.cacheExercise({
        knowledge_name: state.target,
        scene: state.graph?.scene || currentScene,
        questions: generated,
      });
      questions = (await api.getExercise(state.target)).questions;
    }
    renderQuestions(questions);
  } catch (err) {
    exerciseBox.innerHTML = `<p class="muted">出题失败：${aiErrorMessage(err)}</p>`;
    toast(aiErrorMessage(err), "error");
  } finally {
    exerciseBtn.disabled = false;
  }
}

// 渲染单选题：点选项即时提交批改
function renderQuestions(questions: ExerciseQuestionData[]) {
  exerciseBox.innerHTML = "";
  questions.forEach((q, index) => {
    const block = document.createElement("div");
    block.className = "exercise-q";
    const stem = document.createElement("div");
    stem.className = "exercise-stem";
    stem.textContent = `${index + 1}. ${q.stem}`;
    block.appendChild(stem);
    q.options.forEach((opt, i) => {
      const btn = document.createElement("button");
      btn.className = "exercise-option";
      btn.textContent = `${String.fromCharCode(65 + i)}. ${opt}`;
      btn.addEventListener("click", () => submitAnswer(q.id, i, block));
      block.appendChild(btn);
    });
    const feedback = document.createElement("div");
    feedback.className = "exercise-feedback";
    block.appendChild(feedback);
    exerciseBox.appendChild(block);
  });
}

async function submitAnswer(questionId: number, choice: number, block: HTMLDivElement) {
  const buttons = block.querySelectorAll<HTMLButtonElement>(".exercise-option");
  const feedback = block.querySelector<HTMLDivElement>(".exercise-feedback")!;
  try {
    const result = await api.submitExercise(questionId, choice);
    buttons.forEach((b) => (b.disabled = true));
    buttons[result.answer]?.classList.add("correct");
    if (result.correct) {
      feedback.textContent = `回答正确！${result.explanation}`;
      feedback.classList.add("ok");
    } else {
      buttons[choice]?.classList.add("wrong");
      feedback.textContent = `答错了。正确答案：${String.fromCharCode(65 + result.answer)}。${result.explanation}`;
      feedback.classList.add("bad");
    }
  } catch (err) {
    feedback.textContent = `提交失败：${errorMessage(err)}`;
  }
}

// 错题本：展示最近一次做错的题目与解析
async function runWrongBook() {
  exerciseBox.innerHTML = '<p class="muted">正在读取错题本…</p>';
  try {
    const { wrong } = await api.getWrongBook();
    exerciseBox.innerHTML = "";
    if (wrong.length === 0) {
      exerciseBox.innerHTML = '<p class="muted">暂无错题，继续保持！</p>';
      return;
    }
    wrong.forEach((q, index) => {
      const block = document.createElement("div");
      block.className = "exercise-q";
      const stem = document.createElement("div");
      stem.className = "exercise-stem";
      stem.textContent = `${index + 1}. ${q.stem}`;
      block.appendChild(stem);
      const answer = document.createElement("div");
      answer.className = "exercise-feedback ok";
      answer.textContent = `正确答案：${String.fromCharCode(65 + q.answer)}。${q.explanation}`;
      block.appendChild(answer);
      exerciseBox.appendChild(block);
    });
  } catch (err) {
    exerciseBox.innerHTML = `<p class="muted">读取失败：${errorMessage(err)}</p>`;
  }
}

// 答题统计：正确率与分场景表现
async function runExerciseStats() {
  exerciseBox.innerHTML = '<p class="muted">正在统计…</p>';
  try {
    const stats = await api.getExerciseStats();
    exerciseBox.innerHTML = "";
    const summary = document.createElement("p");
    summary.className = "plan-meta";
    summary.textContent =
      stats.total === 0
        ? "还没有作答记录，先生成习题练一练"
        : `共作答 ${stats.total} 题 · 正确 ${stats.correct} 题 · 正确率 ${(stats.accuracy * 100).toFixed(0)}% · 覆盖 ${stats.scenes ?? 0} 个场景`;
    exerciseBox.appendChild(summary);
    for (const row of stats.by_scene) {
      const line = document.createElement("div");
      line.className = "stats-row";
      line.textContent = `${row.scene}：${row.correct}/${row.total}（${(row.accuracy * 100).toFixed(0)}%）`;
      exerciseBox.appendChild(line);
    }
    for (const row of stats.by_difficulty ?? []) {
      const line = document.createElement("div");
      line.className = "stats-row";
      line.textContent = `难度 ${row.difficulty}：${row.correct}/${row.total}（${(row.accuracy * 100).toFixed(0)}%）`;
      exerciseBox.appendChild(line);
    }
  } catch (err) {
    exerciseBox.innerHTML = `<p class="muted">统计失败：${errorMessage(err)}</p>`;
  }
}

exerciseBtn.addEventListener("click", runExercise);
wrongBtn.addEventListener("click", runWrongBook);
statsBtn.addEventListener("click", runExerciseStats);

// ===== 实训报告：综合成绩 + 优势 / 不足 / 提升建议 =====

async function runReport() {
  reportBox.innerHTML = '<p class="muted">正在生成实训报告…</p>';
  try {
    renderReport(await api.getMyReport(), reportBox);
  } catch (err) {
    reportBox.innerHTML = `<p class="muted">生成失败：${errorMessage(err)}</p>`;
  }
}

// 追加一个带标题的列表块（优势 / 不足 / 建议）
function appendReportList(
  container: HTMLElement,
  title: string,
  items: string[],
  cls: string,
) {
  if (items.length === 0) return;
  const block = document.createElement("div");
  block.className = "report-block";
  const heading = document.createElement("div");
  heading.className = "report-block-title";
  heading.textContent = title;
  block.appendChild(heading);
  const list = document.createElement("ul");
  list.className = `report-list ${cls}`;
  for (const item of items) {
    const li = document.createElement("li");
    li.textContent = item;
    list.appendChild(li);
  }
  block.appendChild(list);
  container.appendChild(block);
}

// 把报告渲染到指定容器（自己 / 教师查看学员共用）
function renderReport(report: GradeReport, container: HTMLElement) {
  lastReport = report;
  container.innerHTML = "";

  const head = document.createElement("div");
  head.className = "report-head";
  const score = document.createElement("span");
  score.className = "report-score";
  score.textContent = String(report.scores.total);
  const level = document.createElement("span");
  level.className = "role-badge";
  level.textContent = report.scores.level;
  const who = document.createElement("span");
  who.className = "report-who";
  who.textContent = report.user.username;
  head.appendChild(who);
  head.appendChild(score);
  head.appendChild(level);
  container.appendChild(head);

  const metrics: [string, number][] = [
    ["实训完成度", report.scores.completion],
    ["操作准确性", report.scores.accuracy],
    ["漏洞挖掘能力", report.scores.discovery],
  ];
  for (const [label, value] of metrics) {
    const wrap = document.createElement("div");
    wrap.className = "report-metric-wrap";
    const row = document.createElement("div");
    row.className = "report-metric";
    row.innerHTML = `<span>${label}</span><span>${value}%</span>`;
    const bar = document.createElement("div");
    bar.className = "report-bar";
    const fill = document.createElement("div");
    fill.className = "report-bar-fill";
    fill.style.width = `${value}%`;
    bar.appendChild(fill);
    wrap.appendChild(row);
    wrap.appendChild(bar);
    container.appendChild(wrap);
  }

  const meta = document.createElement("p");
  meta.className = "plan-meta";
  meta.textContent =
    `已掌握 ${report.mastered.count} 个知识点 · 作答 ${report.exercise.total} 题` +
    `（正确率 ${report.exercise.accuracy}%，错题 ${report.exercise.wrong}）` +
    ` · 覆盖 ${report.exercise.scenes} 个场景 · 进阶题 ${report.exercise.advanced.correct}/${report.exercise.advanced.total}`;
  container.appendChild(meta);

  appendReportList(container, "优势", report.strengths, "ok");
  appendReportList(container, "不足", report.weaknesses, "bad");
  appendReportList(container, "提升建议", report.suggestions, "tip");

  const stamp = document.createElement("p");
  stamp.className = "plan-meta";
  stamp.textContent = `生成时间：${report.generated_at}`;
  container.appendChild(stamp);
}

// 把报告拼成纯文本（导出用）
function buildReportText(report: GradeReport): string {
  const lines: string[] = [];
  lines.push("网络攻防实训智能导教系统 · 实训报告");
  lines.push("========================================");
  lines.push(`学员：${report.user.username}`);
  lines.push(`生成时间：${report.generated_at}`);
  lines.push("");
  lines.push(`综合成绩：${report.scores.total}（${report.scores.level}）`);
  lines.push(`实训完成度：${report.scores.completion}%`);
  lines.push(`操作准确性：${report.scores.accuracy}%`);
  lines.push(`漏洞挖掘能力：${report.scores.discovery}%（进阶题 ${report.exercise.advanced.correct}/${report.exercise.advanced.total}，覆盖 ${report.exercise.scenes} 个场景）`);
  lines.push("");
  lines.push(`已掌握知识点（${report.mastered.count}）：${report.mastered.items.join("、") || "无"}`);
  lines.push(
    `答题情况：共 ${report.exercise.total} 题，正确 ${report.exercise.correct} 题，` +
      `正确率 ${report.exercise.accuracy}%，错题 ${report.exercise.wrong} 题`,
  );
  if (report.exercise.by_scene.length > 0) {
    lines.push("分场景表现：");
    for (const s of report.exercise.by_scene) {
      lines.push(`  - ${s.scene}：${s.correct}/${s.total}（${(s.accuracy * 100).toFixed(0)}%）`);
    }
  }
  const section = (title: string, items: string[], mark: string) => {
    lines.push("");
    lines.push(`${title}：`);
    if (items.length === 0) lines.push("  无");
    else items.forEach((item) => lines.push(`  ${mark} ${item}`));
  };
  section("优势", report.strengths, "+");
  section("不足", report.weaknesses, "-");
  section("提升建议", report.suggestions, "*");
  return lines.join("\n");
}

function exportReport() {
  if (!lastReport) {
    toast("请先生成实训报告", "info");
    return;
  }
  const blob = new Blob([buildReportText(lastReport)], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `实训报告_${lastReport.user.username}_${lastReport.generated_at.replace(/[: ]/g, "-")}.txt`;
  a.click();
  URL.revokeObjectURL(url);
}

reportBtn.addEventListener("click", runReport);
reportExportBtn.addEventListener("click", exportReport);

// ===== 实训日志：操作审计 =====

async function runLogs() {
  logsBox.innerHTML = '<p class="muted">正在读取日志…</p>';
  try {
    const { logs } = await api.getLogs();
    renderLogs(logs, logsBox);
  } catch (err) {
    logsBox.innerHTML = `<p class="muted">读取失败：${errorMessage(err)}</p>`;
  }
}

// 把日志渲染成列表（教师查看学员日志时复用）
function renderLogs(logs: LogEntry[], container: HTMLElement) {
  container.innerHTML = "";
  if (logs.length === 0) {
    container.innerHTML = '<p class="muted">暂无操作记录</p>';
    return;
  }
  const list = document.createElement("div");
  list.className = "log-list";
  for (const entry of logs) {
    const row = document.createElement("div");
    row.className = "log-row";
    const time = document.createElement("span");
    time.className = "log-time";
    time.textContent = entry.created_at;
    const who = document.createElement("span");
    who.className = "log-user";
    who.textContent = entry.username;
    const action = document.createElement("span");
    action.className = "log-action";
    action.textContent = entry.action;
    const detail = document.createElement("span");
    detail.className = "log-target";
    detail.textContent = [entry.target, entry.detail].filter(Boolean).join(" · ");
    row.appendChild(time);
    row.appendChild(who);
    row.appendChild(action);
    row.appendChild(detail);
    list.appendChild(row);
  }
  container.appendChild(list);
}

logsBtn.addEventListener("click", runLogs);

// 拉取并展示合法使用与合规声明（公开接口，未登录也可见；拉取失败用内置兜底文案）
function initComplianceNotice() {
  if (!complianceNotice) return;
  api.getDisclaimer()
    .then((data) => {
      complianceNotice.innerHTML = [
        `<p class="compliance-title">${data.title}</p>`,
        `<p>${data.scope}</p>`,
        `<p>${data.law}</p>`,
        `<p>${data.privacy}</p>`,
        `<p>${data.security}</p>`,
        `<p>${data.boundary}</p>`,
      ].join("");
    })
    .catch(() => {
      complianceNotice.innerHTML =
        "<p class='compliance-title'>合法使用与合规声明</p>" +
        "<p>本系统仅限信息安全教学与授权实训环境；不得用于未授权系统的测试或攻击。学习者应遵守网络安全相关法律法规。</p>";
    });
}

initComplianceNotice();

// 启动：先鉴权，登录成功后初始化场景 / 进度，并按角色展示教学管理
initAuth(async (user) => {
  renderUserArea(user);
  initDemoMode();
  initVoice();
  initTutor();
  initShortcuts();
  initQuickTargets();
  initResizers();
  initResultAutoOpen();
  initMoreMenu();
  taskBtn.addEventListener("click", () => void openTaskCard());
  taskClose.addEventListener("click", () => closeDrawers());
  shareBtn.addEventListener("click", () => void openShare());
  helpBtn.addEventListener("click", () => openHelp());
  await initScenes();
  await initLabKbOptions();
  await refreshProgress();
  await initTeaching(user);
  await loadTargetSuggestions();
  await applyDeepLink();
});

// ===== 交互增强：输入校验 / 抽屉 / 语音 / 任务卡 / AI 答疑 / 分享 =====

// 切换场景，并同步 id / 显示名
function setScene(sceneId: string) {
  const option = [...sceneSelect.options].find((item) => item.value === sceneId);
  currentScene = sceneId;
  currentSceneName = option?.textContent ?? "";
  if (option) sceneSelect.value = sceneId;
}

// 输入规范化：全角空格、连续空白、长度、非法字符
function normalizeTarget(raw: string): { ok: boolean; value: string; error?: string } {
  const value = raw.replace(/\u3000/g, " ").replace(/\s+/g, " ").trim();
  if (!value) return { ok: false, value, error: "请输入知识点名称" };
  if (value.length < 2) return { ok: false, value, error: "知识点名称至少 2 个字符" };
  if (value.length > 40) return { ok: false, value, error: "知识点名称不要超过 40 个字符" };
  const cleaned = value.replace(/[^\u4e00-\u9fa5A-Za-z0-9\s+#._\-\/（）()]/g, "");
  if (!cleaned) return { ok: false, value, error: "知识点名称包含不支持的字符" };
  return { ok: true, value: cleaned };
}

function markInvalid(message: string) {
  input.classList.add("invalid");
  input.setAttribute("aria-invalid", "true");
  input.focus();
  toast(message, "error");
}

function readHistory(): string[] {
  try {
    const raw = localStorage.getItem(HISTORY_KEY);
    const list = raw ? (JSON.parse(raw) as unknown) : [];
    return Array.isArray(list) ? list.filter((item): item is string => typeof item === "string") : [];
  } catch {
    return [];
  }
}

function rememberTarget(name: string) {
  const next = [name, ...readHistory().filter((item) => item !== name)].slice(0, 8);
  localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
  refreshTargetSuggestions();
}

function refreshTargetSuggestions() {
  const names = [...new Set([...DEMO_TARGETS, ...remoteTargets, ...readHistory()])];
  targetSuggestions.innerHTML = "";
  for (const name of names) {
    const option = document.createElement("option");
    option.value = name;
    targetSuggestions.appendChild(option);
  }
}

async function loadTargetSuggestions() {
  try {
    remoteTargets = (await api.getTargets()).targets;
  } catch {
    remoteTargets = [];
  }
  refreshTargetSuggestions();
}

function updateUrl(name: string) {
  try {
    const url = new URL(location.href);
    url.searchParams.set("target", name);
    if (currentScene) url.searchParams.set("scene", currentScene);
    if (demoMode) url.searchParams.set("demo", "1");
    history.replaceState(null, "", url.toString());
  } catch {
    // 个别嵌入式浏览器不允许改地址栏，忽略即可
  }
}

function resetWorkspaceScroll() {
  const workspace = document.getElementById("workspace");
  if (workspace) workspace.scrollLeft = 0;
}

function closeDrawers() {
  [detailView, taskDrawer, tutorDrawer].forEach((drawer) => drawer.classList.remove("open"));
  tutorToggle.classList.remove("active");
  document.body.classList.remove("drawer-open");
  resetWorkspaceScroll();
}

function openDrawer(drawer: HTMLElement) {
  closeDrawers();
  drawer.classList.add("open");
  document.body.classList.add("drawer-open");
  if (drawer === tutorDrawer) tutorToggle.classList.add("active");
  resetWorkspaceScroll();
}

function initDemoMode() {
  if (!demoMode) return;
  demoBanner.classList.remove("hidden");
  tutorSendBtn.disabled = true;
  tutorInput.disabled = true;
  tutorMicBtn.disabled = true;
  tutorStatus.textContent = "离线演示模式：不连接 AI。可使用预置目标、任务卡、计划、习题和报告。";
  tutorToggle.title = "离线演示模式不连接 AI";
  generateBtn.title = "离线演示模式下只能加载已缓存图谱";
  regenerateBtn.disabled = true;
  demoExit.addEventListener("click", () => {
    const url = new URL(location.href);
    url.searchParams.delete("demo");
    location.href = url.toString();
  });
}

// 语音输入：同一个按钮再点一次会停止
function startDictation(target: HTMLInputElement | HTMLTextAreaElement) {
  if (stopSpeechInput) {
    stopSpeechInput();
    stopSpeechInput = null;
    return;
  }
  const stop = startSpeechInput({
    onResult: (text) => {
      target.value = text;
      target.dispatchEvent(new Event("input", { bubbles: true }));
      toast("语音已识别，可继续修改", "success");
    },
    onError: (message) => toast(message, "error"),
    onEnd: () => {
      stopSpeechInput = null;
      micBtn.classList.remove("active");
      tutorMicBtn.classList.remove("active");
    },
  });
  if (!stop) {
    toast("当前浏览器不支持语音输入，请使用 Chrome 或 Edge", "error");
    return;
  }
  stopSpeechInput = stop;
  micBtn.classList.toggle("active", target === input);
  tutorMicBtn.classList.toggle("active", target === tutorInput);
}

function initVoice() {
  const inputSupported = speechInputSupported();
  const outputSupported = speechOutputSupported();
  if (!inputSupported) {
    micBtn.disabled = true;
    tutorMicBtn.disabled = true;
    micBtn.title = "当前浏览器不支持语音输入，请使用 Chrome 或 Edge";
    tutorMicBtn.title = micBtn.title;
  }
  if (!outputSupported) {
    detailSpeakBtn.disabled = true;
    reportSpeakBtn.disabled = true;
    detailSpeakBtn.title = "当前浏览器不支持语音朗读";
    reportSpeakBtn.title = detailSpeakBtn.title;
  }
  micBtn.addEventListener("click", () => startDictation(input));
  tutorMicBtn.addEventListener("click", () => startDictation(tutorInput));
  detailSpeakBtn.addEventListener("click", () => {
    if (!lastDetailText) {
      toast("还没有可朗读的讲解", "info");
      return;
    }
    if (!speak(lastDetailText)) toast("当前浏览器不支持语音朗读", "error");
  });
  detailStopBtn.addEventListener("click", () => stopSpeaking());
  reportSpeakBtn.addEventListener("click", () => {
    if (!lastReport) {
      toast("请先生成实训报告", "info");
      return;
    }
    if (!speak(buildReportText(lastReport))) toast("当前浏览器不支持语音朗读", "error");
  });
}

// ---- 引导式任务卡 ----

function taskStorageKey(): string {
  return `${TASK_KEY_PREFIX}:${getCurrentUser()?.username ?? "anon"}:${state.target}`;
}

function loadTaskChecks() {
  try {
    const raw = localStorage.getItem(taskStorageKey());
    taskChecks = new Set(raw ? (JSON.parse(raw) as string[]) : []);
  } catch {
    taskChecks = new Set();
  }
}

function saveTaskChecks() {
  localStorage.setItem(taskStorageKey(), JSON.stringify([...taskChecks]));
}

function updateTaskProgress() {
  const total = currentTask?.steps.length ?? 0;
  const done = currentTask?.steps.filter((step, index) =>
    taskChecks.has(String(step.index ?? index + 1)),
  ).length ?? 0;
  taskProgress.textContent = `已完成 ${done}/${total} 步`;
}

function renderTaskCard(card: TaskCard) {
  currentTask = card;
  loadTaskChecks();
  taskCardSummary.textContent =
    card.summary + (card.source === "generated" ? "（通用任务卡，由图谱自动生成）" : "");
  taskSteps.innerHTML = "";
  taskLabs.innerHTML = "";
  taskDisclaimer.textContent = card.disclaimer;

  card.steps.forEach((step, index) => {
    const key = String(step.index ?? index + 1);
    const stepEl = document.createElement("div");
    stepEl.className = "task-step";
    stepEl.dataset.stepIndex = key;
    if (taskChecks.has(key)) stepEl.classList.add("done");

    const head = document.createElement("div");
    head.className = "task-step-head";
    const badge = document.createElement("span");
    badge.className = "task-step-index";
    badge.textContent = String(step.index ?? index + 1);
    const title = document.createElement("div");
    title.className = "task-step-title";
    title.textContent = step.title;
    head.appendChild(badge);
    head.appendChild(title);
    stepEl.appendChild(head);

    const goal = document.createElement("p");
    goal.className = "task-step-goal";
    goal.textContent = step.goal;
    stepEl.appendChild(goal);

    const actionList = document.createElement("ul");
    actionList.className = "task-list";
    for (const action of step.actions) {
      const li = document.createElement("li");
      li.textContent = action;
      actionList.appendChild(li);
    }
    stepEl.appendChild(actionList);

    const cautionList = document.createElement("ul");
    cautionList.className = "task-list caution";
    for (const caution of step.cautions) {
      const li = document.createElement("li");
      li.textContent = caution;
      cautionList.appendChild(li);
    }
    stepEl.appendChild(cautionList);

    const check = document.createElement("div");
    check.className = "task-check";
    check.textContent = `自检：${step.check}`;
    stepEl.appendChild(check);

    const label = document.createElement("label");
    label.className = "task-check-label";
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.checked = taskChecks.has(key);
    checkbox.addEventListener("change", () => {
      if (checkbox.checked) taskChecks.add(key);
      else taskChecks.delete(key);
      stepEl.classList.toggle("done", checkbox.checked);
      saveTaskChecks();
      updateTaskProgress();
    });
    label.appendChild(checkbox);
    label.appendChild(document.createTextNode("我已完成这一步"));
    stepEl.appendChild(label);

    taskSteps.appendChild(stepEl);
  });

  for (const lab of card.labs) {
    const li = document.createElement("li");
    const link = document.createElement("a");
    link.href = lab.url;
    link.target = "_blank";
    link.rel = "noopener";
    link.textContent = lab.title;
    const note = document.createElement("span");
    note.className = "muted";
    note.textContent = ` — ${lab.note}`;
    li.appendChild(link);
    li.appendChild(note);
    taskLabs.appendChild(li);
  }

  updateTaskProgress();
}

// 从计划里的「任务卡第 N 步」跳到任务卡对应步骤：打开抽屉 + 滚动 + 短暂高亮
async function jumpToTaskStep(index: number) {
  await openTaskCard();
  requestAnimationFrame(() => {
    const stepEl = taskSteps.querySelector<HTMLElement>(
      `[data-step-index="${index}"]`,
    );
    if (!stepEl) return;
    stepEl.scrollIntoView({ block: "center", behavior: "smooth" });
    stepEl.classList.add("task-step-highlight");
    window.setTimeout(() => stepEl.classList.remove("task-step-highlight"), 1600);
  });
}
async function openTaskCard() {
  if (!state.target) {
    toast("请先生成图谱，再查看任务卡", "info");
    return;
  }
  openDrawer(taskDrawer);
  taskTitle.textContent = `实训任务卡 · ${state.target}`;
  taskCardSummary.textContent = "正在读取任务卡…";
  taskSteps.innerHTML = "";
  taskLabs.innerHTML = "";
  taskProgress.textContent = "";
  taskDisclaimer.textContent = "";
  try {
    renderTaskCard(await api.getTasks(state.target));
    taskSummary.textContent = currentTask?.summary ?? "";
  } catch (err) {
    taskCardSummary.textContent = `读取失败：${errorMessage(err)}`;
  }
}

// ---- AI 答疑 ----

function appendTutorMessage(
  role: "user" | "assistant" | "error",
  text: string,
  pending = false,
): HTMLDivElement {
  const item = document.createElement("div");
  item.className = `tutor-msg ${role}`;
  if (pending) item.classList.add("pending");
  item.textContent = text;
  tutorMessages.appendChild(item);
  tutorMessages.scrollTop = tutorMessages.scrollHeight;
  return item;
}

function updateTutorContext() {
  const key = `${currentSceneName || "网络攻防"}::${state.target || "通用"}`;
  if (key !== tutorContextKey) {
    tutorContextKey = key;
    tutorMessages.innerHTML = "";
    tutorProfile.textContent = "画像：提问时自动读取已掌握 / 错题 / 当前步骤";
  }
  tutorContext.textContent = `当前目标：${state.target || "未选择"} · 场景：${currentSceneName || "未选择"}`;
}

// 从现成接口拼学员画像：已掌握 + 错题知识点 + 任务卡当前步骤
async function buildTutorProfile(): Promise<TutorProfile> {
  const [progress, wrong, tasks] = await Promise.all([
    api.getProgress().catch(() => ({ mastered: [] as string[] })),
    api.getWrongBook().catch(() => ({ wrong: [] })),
    state.target ? api.getTasks(state.target).catch(() => null) : Promise.resolve(null),
  ]);
  const wrongKnowledge = [...new Set(wrong.wrong.map((item) => item.knowledge_name))].slice(0, 5);
  const wrongStems = wrong.wrong.slice(0, 3).map((item) => item.stem);
  let currentStep: TutorProfile["currentStep"] = null;

  if (tasks && state.target) {
    loadTaskChecks();
    const total = tasks.steps.length;
    const firstUnchecked = tasks.steps.findIndex(
      (step, index) => !taskChecks.has(String(step.index ?? index + 1)),
    );
    const index = firstUnchecked >= 0 ? firstUnchecked : total - 1;
    const step = tasks.steps[index];
    if (step) {
      currentStep = {
        index: step.index ?? index + 1,
        title: step.title,
        goal: step.goal,
        total,
      };
    }
  }

  return {
    mastered: progress.mastered,
    wrongKnowledge,
    wrongStems,
    currentStep,
  };
}

function readTutorSite(): TutorSite {
  return {
    lab: tutorSiteLab.value.trim(),
    step: tutorSiteStep.value.trim(),
    point: tutorSitePoint.value,
    action: tutorSiteAction.value.trim(),
    expected: tutorSiteExpected.value.trim(),
    actual: tutorSiteActual.value.trim(),
    error: tutorSiteError.value.trim(),
  };
}

function updateTutorProfile(profile: TutorProfile, labKb?: LabKbEntry) {
  const step = profile.currentStep
    ? `第 ${profile.currentStep.index}/${profile.currentStep.total} 步`
    : "暂无任务卡";
  const kb = labKb ? ` · 皮卡丘：${labKb.title}` : "";
  tutorProfile.textContent =
    `画像：已掌握 ${profile.mastered.length} 个 · 错题 ${profile.wrongKnowledge.length} 个知识点 · ${step}${kb}`;
}

// 载入皮卡丘关卡下拉框；失败时降级为“不指定”，不影响通用答疑
async function initLabKbOptions() {
  try {
    const list = await api.getLabKbPoints("pikachu");
    labKbPoints = list.points;
    const current = tutorSitePoint.value;
    tutorSitePoint.innerHTML = '<option value="">不指定（按现场/目标自动匹配）</option>';
    for (const item of list.points) {
      const option = document.createElement("option");
      option.value = item.point;
      option.textContent = `${item.category} · ${item.title}`;
      tutorSitePoint.appendChild(option);
    }
    if (current) tutorSitePoint.value = current;
  } catch {
    labKbPoints = [];
    tutorSitePoint.innerHTML = '<option value="">知识库未加载（可继续通用答疑）</option>';
    tutorSitePoint.disabled = true;
  }
}

// 优先用学员明确选择的关卡；没选时再按现场步骤/任务卡当前步骤/学习目标做一次轻量匹配
async function resolveLabKb(
  site: TutorSite,
  profile: TutorProfile,
): Promise<LabKbEntry | undefined> {
  const isPikachu =
    site.lab.toLowerCase().includes("pikachu") || site.lab.includes("皮卡丘");
  let point = site.point;

  if (!point && isPikachu) {
    const step = site.step.trim().toLowerCase();
    if (step && labKbPoints.some((item) => item.point === step)) point = step;
  }

  if (!point && isPikachu && profile.currentStep) {
    const title = profile.currentStep.title;
    const match = labKbPoints.find(
      (item) =>
        title.includes(item.title) ||
        item.title.includes(title) ||
        title.includes(item.category),
    );
    if (match) point = match.point;
  }

  if (!point && isPikachu && state.target) {
    const rule = PIKACHU_TARGET_POINTS.find((item) => item.match.test(state.target));
    if (rule) point = rule.point;
  }

  if (!point) return undefined;
  try {
    return await api.getLabKbEntry("pikachu", point);
  } catch {
    // 检索失败就降级为通用答疑，不阻塞提问
    return undefined;
  }
}
async function sendTutorMessage() {
  if (demoMode) {
    toast("离线演示模式不连接 AI", "info");
    return;
  }
  if (tutorBusy) return;
  const question = tutorInput.value.trim();
  if (question.length < 2) {
    toast("请输入至少 2 个字的问题", "info");
    tutorInput.focus();
    return;
  }
  if (question.length > 500) {
    toast("问题不要超过 500 字", "info");
    return;
  }
  tutorBusy = true;
  tutorSendBtn.disabled = true;
  tutorInput.disabled = true;
  appendTutorMessage("user", question);
  tutorInput.value = "";
  tutorStatus.textContent = "正在读取学员画像…";

  const profile = await buildTutorProfile();
  const site = readTutorSite();
  tutorStatus.textContent = "正在检索皮卡丘关卡知识…";
  const labKb = await resolveLabKb(site, profile);
  updateTutorProfile(profile, labKb);
  tutorStatus.textContent = "AI 正在思考…";
  const pending = appendTutorMessage("assistant", "思考中…", true);

  try {
    const answer = await askTutor(question, state.target, currentSceneName, profile, site, labKb);
    pending.classList.remove("pending");
    pending.textContent = answer;
    void api
      .logTutor({ question, answer, target: state.target, scene: currentScene })
      .catch(() => {});
    tutorStatus.textContent = labKb
      ? `已结合你的进度、现场情况和皮卡丘「${labKb.title}」回答；请结合课程资料核实。`
      : "已结合你的进度和现场情况回答；请结合课程资料核实。";
  } catch (err) {
    const message = aiErrorMessage(err);
    pending.classList.remove("pending");
    pending.classList.add("error");
    pending.textContent = `回答失败：${message}`;
    tutorStatus.textContent = message.includes("额度")
      ? "免费模型额度可能已用完，请检查 OpenCode 账号或换一个模型。"
      : "请检查 AI 服务是否启动，或稍后重试。";
  } finally {
    tutorBusy = false;
    tutorSendBtn.disabled = false;
    tutorInput.disabled = false;
    tutorInput.focus();
    tutorMessages.scrollTop = tutorMessages.scrollHeight;
  }
}

function initTutor() {
  tutorToggle.addEventListener("click", () => {
    if (tutorDrawer.classList.contains("open")) {
      closeDrawers();
    } else {
      openDrawer(tutorDrawer);
      updateTutorContext();
      tutorInput.focus();
    }
  });
  tutorClose.addEventListener("click", () => closeDrawers());
  tutorResetBtn.addEventListener("click", () => {
    resetTutorSession(state.target, currentSceneName);
    tutorMessages.innerHTML = "";
    tutorProfile.textContent = "画像：已重置，下次提问会重新读取";
    appendTutorMessage("assistant", "已开始新对话。可以接着问当前目标的问题。");
    tutorStatus.textContent = "已重置当前目标的连续对话。";
  });
  tutorSitePoint.addEventListener("change", () => {
    if (tutorSitePoint.value) {
      tutorSiteLab.value = "pikachu";
    }
  });
  tutorSendBtn.addEventListener("click", () => void sendTutorMessage());
  tutorInput.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      void sendTutorMessage();
    }
  });
}

// ---- 手机访问 / 帮助 / 快捷键 ----

async function openShare() {
  const body = document.createElement("div");
  body.className = "share-body";
  body.textContent = "正在获取局域网地址…";
  showModal({ title: "手机 / 平板访问", body, confirmText: "知道了", showCancel: false });
  try {
    const { urls } = await api.getNetwork();
    const list = urls.length > 0 ? urls : [location.origin];
    body.textContent = "";
    const tip = document.createElement("p");
    tip.className = "muted";
    tip.textContent = "手机与电脑连接同一 Wi-Fi，扫描二维码或输入地址即可。";
    body.appendChild(tip);

    list.forEach((url, index) => {
      const row = document.createElement("div");
      row.className = "share-url-row";
      const field = document.createElement("input");
      field.readOnly = true;
      field.value = url;
      const copy = document.createElement("button");
      copy.type = "button";
      copy.className = "ghost-btn";
      copy.textContent = "复制";
      copy.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(url);
          toast("地址已复制", "success");
        } catch {
          field.select();
          document.execCommand("copy");
          toast("地址已复制", "success");
        }
      });
      row.appendChild(field);
      row.appendChild(copy);
      body.appendChild(row);

      if (index === 0) {
        const qr = document.createElement("div");
        qr.className = "share-qr";
        const canvas = document.createElement("canvas");
        qr.appendChild(canvas);
        body.appendChild(qr);
        void QRCode.toCanvas(canvas, url, { width: 200, margin: 1 }).catch(() => {
          qr.textContent = "二维码生成失败，请直接输入上方地址";
        });
      }
    });

    const note = document.createElement("p");
    note.className = "muted";
    note.textContent = "如果手机打不开，请检查 Windows 防火墙是否放行 8000 端口。";
    body.appendChild(note);
  } catch (err) {
    body.textContent = `获取失败：${errorMessage(err)}`;
  }
}

function openHelp() {
  const body = document.createElement("div");
  body.innerHTML = `
    <p class="muted">三步上手：选场景 → 输入目标 → 生成图谱；点节点看讲解，点「标记已掌握」推进进度。</p>
    <ol class="help-list">
      <li>「引导式实训任务卡」给出步骤、关键操作、注意事项、自检点和推荐靶场。</li>
      <li>「问 AI」可随时提问，回答仅限攻防学习，不提供未授权攻击细节。</li>
      <li>「语音」按钮可用麦克风输入；讲解和报告支持朗读。</li>
      <li>「手机访问」可生成局域网地址和二维码，手机与电脑需在同一 Wi-Fi。</li>
    </ol>
    <p class="muted">快捷键：<b>/</b> 聚焦输入框 · <b>Esc</b> 关闭抽屉/停止朗读 · <b>Ctrl+Enter</b> 发送答疑 · <b>?</b> 打开帮助</p>
  `;
  showModal({ title: "使用说明", body, confirmText: "开始使用", showCancel: false });
}

function initShortcuts() {
  document.addEventListener("keydown", (event) => {
    const target = event.target as HTMLElement | null;
    const typing = !!target && ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName);
    if (event.key === "Escape") {
      closeDrawers();
      stopSpeaking();
    }
    if (event.key === "/" && !typing) {
      event.preventDefault();
      input.focus();
    }
    if (event.key === "?" && !typing) {
      event.preventDefault();
      openHelp();
    }
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter" && target === tutorInput) {
      event.preventDefault();
      void sendTutorMessage();
    }
  });
}

function initQuickTargets() {
  quickTargets.addEventListener("click", (event) => {
    const button = (event.target as HTMLElement).closest("button[data-target]") as HTMLButtonElement | null;
    if (!button) return;
    const target = button.dataset.target ?? "";
    const scene = button.dataset.scene ?? "";
    if (scene) setScene(scene);
    input.value = target;
    void loadTarget(target, false);
  });
}

async function applyDeepLink() {
  const params = new URLSearchParams(location.search);
  const scene = params.get("scene");
  if (scene && [...sceneSelect.options].some((option) => option.value === scene)) {
    setScene(scene);
  }
  const target = params.get("target");
  if (target) {
    input.value = target;
    await loadTarget(target, false);
  }
}
