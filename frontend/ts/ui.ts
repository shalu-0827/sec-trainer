// 通用 UI：轻提示（Toast）与模态框（Modal / Confirm）。

export type ToastType = "info" | "success" | "error";

export function toast(message: string, type: ToastType = "info", timeout = 4200): void {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    container.className = "toast-container";
    container.setAttribute("aria-live", "polite");
    document.body.appendChild(container);
  }
  const item = document.createElement("div");
  item.className = `toast ${type}`;
  item.textContent = message;
  item.addEventListener("click", () => item.remove());
  container.appendChild(item);
  window.setTimeout(() => item.remove(), timeout);
}

export interface ModalOptions {
  title: string;
  body?: HTMLElement | string;
  confirmText?: string;
  cancelText?: string;
  showCancel?: boolean;
  onConfirm?: () => void;
  onCancel?: () => void;
}

export interface ModalHandle {
  close: () => void;
  body: HTMLElement;
}

// 打开一个模态框；body 可以是元素或纯文本
export function showModal(options: ModalOptions): ModalHandle {
  const overlay = document.createElement("div");
  overlay.className = "modal-overlay";

  const card = document.createElement("div");
  card.className = "modal-card";
  card.setAttribute("role", "dialog");
  card.setAttribute("aria-modal", "true");

  const header = document.createElement("div");
  header.className = "modal-header";
  const title = document.createElement("h3");
  title.textContent = options.title;
  const closeBtn = document.createElement("button");
  closeBtn.className = "modal-close";
  closeBtn.type = "button";
  closeBtn.setAttribute("aria-label", "关闭");
  closeBtn.textContent = "×";
  header.appendChild(title);
  header.appendChild(closeBtn);
  card.appendChild(header);

  const body = document.createElement("div");
  body.className = "modal-body";
  if (typeof options.body === "string") body.textContent = options.body;
  else if (options.body) body.appendChild(options.body);
  card.appendChild(body);

  const actions = document.createElement("div");
  actions.className = "modal-actions";
  let closed = false;

  const close = (confirmed: boolean) => {
    if (closed) return;
    closed = true;
    overlay.remove();
    document.removeEventListener("keydown", onKey);
    if (confirmed) options.onConfirm?.();
    else options.onCancel?.();
  };

  if (options.showCancel !== false) {
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.className = "ghost-btn";
    cancel.textContent = options.cancelText ?? "取消";
    cancel.addEventListener("click", () => close(false));
    actions.appendChild(cancel);
  }

  const confirm = document.createElement("button");
  confirm.type = "button";
  confirm.textContent = options.confirmText ?? "确定";
  confirm.addEventListener("click", () => close(true));
  actions.appendChild(confirm);
  card.appendChild(actions);

  closeBtn.addEventListener("click", () => close(false));
  overlay.addEventListener("click", (event) => {
    if (event.target === overlay) close(false);
  });

  const onKey = (event: KeyboardEvent) => {
    if (event.key === "Escape") close(false);
  };
  document.addEventListener("keydown", onKey);

  overlay.appendChild(card);
  document.body.appendChild(overlay);
  confirm.focus();
  return { close: () => close(false), body };
}

// 二次确认；返回 Promise<boolean>
export function confirmDialog(message: string, title = "请确认"): Promise<boolean> {
  return new Promise((resolve) => {
    showModal({
      title,
      body: message,
      confirmText: "确定",
      cancelText: "取消",
      onConfirm: () => resolve(true),
      onCancel: () => resolve(false),
    });
  });
}
