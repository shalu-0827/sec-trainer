# AI 生成放在前端：浏览器直连 OpenCode 服务

AI 图谱生成完全在前端完成：浏览器通过 `@opencode-ai/sdk/client` 直连 OpenCode 服务（`.env` 里的 `OPECODE_BASE_URL`），后端（FastAPI）只负责缓存、进度和算法，不做任何 AI 调用。选这条路是因为 SDK 的 `/client` 入口只依赖浏览器原生 API（fetch、SSE），且能把 6–8 秒的生成耗时从后端拿掉；代价是前端需要知道服务地址、服务必须开启 CORS（`opencode serve --cors <前端地址>`）。被否掉的替代方案：把生成挪到后端做 HTTP 转发——会让前端更"傻"、SDK 调用集中，但增加后端复杂度，且首屏生成仍需等待同一个服务。