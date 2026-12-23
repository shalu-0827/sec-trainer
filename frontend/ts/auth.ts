import { api, getToken, setToken } from "./api-client";
import type { UserInfo } from "./api-client";

// 当前登录用户；未登录时为 null
let currentUser: UserInfo | null = null;

export function getCurrentUser(): UserInfo | null {
  return currentUser;
}

export function roleLabel(role: string): string {
  if (role === "admin") return "管理员";
  if (role === "teacher") return "教师";
  return "学员";
}

function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : String(err);
}

// 启动鉴权：有令牌就向 /api/auth/me 校验并进入主界面，否则显示登录 / 注册页
export function initAuth(onReady: (user: UserInfo) => void | Promise<void>): void {
  const gate = document.getElementById("auth-gate") as HTMLDivElement;
  const errorEl = document.getElementById("auth-error") as HTMLParagraphElement;
  const loginForm = document.getElementById("login-form") as HTMLFormElement;
  const registerForm = document.getElementById("register-form") as HTMLFormElement;
  const tabLogin = document.getElementById("tab-login") as HTMLButtonElement;
  const tabRegister = document.getElementById("tab-register") as HTMLButtonElement;

  const showError = (msg: string) => {
    errorEl.textContent = msg;
  };

  function switchTab(register: boolean) {
    loginForm.classList.toggle("hidden", register);
    registerForm.classList.toggle("hidden", !register);
    tabLogin.classList.toggle("active", !register);
    tabRegister.classList.toggle("active", register);
    showError("");
  }

  async function enter(user: UserInfo) {
    currentUser = user;
    gate.classList.add("hidden");
    await onReady(user);
  }

  tabLogin.addEventListener("click", () => switchTab(false));
  tabRegister.addEventListener("click", () => switchTab(true));

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = (document.getElementById("login-username") as HTMLInputElement).value.trim();
    const password = (document.getElementById("login-password") as HTMLInputElement).value;
    try {
      const res = await api.login(username, password);
      setToken(res.token);
      await enter(res.user);
    } catch (err) {
      showError(errorMessage(err));
    }
  });

  registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = (document.getElementById("register-username") as HTMLInputElement).value.trim();
    const password = (document.getElementById("register-password") as HTMLInputElement).value;
    try {
      const res = await api.register(username, password);
      setToken(res.token);
      await enter(res.user);
    } catch (err) {
      showError(errorMessage(err));
    }
  });

  void (async () => {
    if (!getToken()) {
      gate.classList.remove("hidden");
      return;
    }
    try {
      const { user } = await api.me();
      await enter(user);
    } catch {
      setToken(null);
      gate.classList.remove("hidden");
    }
  })();
}

// 登出：清除令牌并刷新页面（回到登录页）
export async function logout(): Promise<void> {
  try {
    await api.logout();
  } catch {
    // 忽略网络错误
  }
  setToken(null);
  currentUser = null;
  location.reload();
}
