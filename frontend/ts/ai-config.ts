import { api } from "./api-client";
import type { AiConfig } from "./api-client";

// AI 直连配置只在内存里缓存：刷新页面后重新向后端申请，不在 localStorage 留痕
let cached: AiConfig | null = null;
let pending: Promise<AiConfig> | null = null;

// 从后端 /api/ai/config 读取 OpenCode 地址、账号、口令和模型（登录后可用）
export async function getAiConfig(): Promise<AiConfig> {
  if (cached) return cached;
  if (!pending) {
    pending = api
      .getAiConfig()
      .then((config) => {
        cached = config;
        return config;
      })
      .finally(() => {
        pending = null;
      });
  }
  return pending;
}

// 账号切换或配置更新后清空缓存
export function clearAiConfig(): void {
  cached = null;
}
