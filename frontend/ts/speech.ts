// 浏览器语音能力封装：语音输入（Web Speech API）与语音朗读（SpeechSynthesis）。
// 兼容性：Chrome / Edge 支持最好；不支持时按钮会被禁用并给出提示。

interface SpeechRecognitionResultLike {
  transcript: string;
}

interface SpeechRecognitionEventLike {
  results: {
    length: number;
    [index: number]: {
      length: number;
      [index: number]: SpeechRecognitionResultLike;
    };
  };
}

interface SpeechRecognitionLike {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
  start(): void;
  stop(): void;
  onresult: ((event: SpeechRecognitionEventLike) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
}

type SpeechRecognitionCtor = new () => SpeechRecognitionLike;

type SpeechWindow = Window & {
  SpeechRecognition?: SpeechRecognitionCtor;
  webkitSpeechRecognition?: SpeechRecognitionCtor;
};

function recognitionCtor(): SpeechRecognitionCtor | null {
  const win = window as SpeechWindow;
  return win.SpeechRecognition ?? win.webkitSpeechRecognition ?? null;
}

export function speechInputSupported(): boolean {
  return recognitionCtor() !== null;
}

export interface SpeechInputHandlers {
  onResult: (text: string) => void;
  onError?: (message: string) => void;
  onEnd?: () => void;
}

// 开始一次语音输入；返回停止函数。浏览器不支持时返回 null。
export function startSpeechInput(handlers: SpeechInputHandlers): (() => void) | null {
  const Ctor = recognitionCtor();
  if (!Ctor) return null;
  const recognition = new Ctor();
  recognition.lang = "zh-CN";
  recognition.continuous = false;
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;
  recognition.onresult = (event) => {
    const result = event.results?.[0]?.[0];
    if (result?.transcript) handlers.onResult(result.transcript.trim());
  };
  recognition.onerror = (event) => {
    const messages: Record<string, string> = {
      "not-allowed": "麦克风权限被拒绝，请在浏览器地址栏允许后重试",
      "no-speech": "没有听到声音，请靠近麦克风再试一次",
      network: "语音识别网络异常，请检查网络",
    };
    handlers.onError?.(messages[event.error] ?? `语音输入失败：${event.error}`);
  };
  recognition.onend = () => handlers.onEnd?.();
  try {
    recognition.start();
  } catch {
    handlers.onError?.("语音输入启动失败，请稍后重试");
    return null;
  }
  return () => recognition.stop();
}

export function speechOutputSupported(): boolean {
  return "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;
}

// 朗读一段中文文本；正在朗读时会先停止上一段
export function speak(text: string, onEnd?: () => void): boolean {
  if (!speechOutputSupported() || !text.trim()) return false;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "zh-CN";
  utterance.rate = 1;
  utterance.onend = () => onEnd?.();
  window.speechSynthesis.speak(utterance);
  return true;
}

export function stopSpeaking(): void {
  if (speechOutputSupported()) window.speechSynthesis.cancel();
}
