// The server writes its error messages in English. This turns one into the reader's language: an
// exact match, then a match with the numbers and names the server filled in, then a plain sentence
// for that kind of error, so an Arabic page never shows English. The list is kept complete by
// backend/tests/test_error_messages.py.
import table from "../messages/server-errors.ar.json" with { type: "json" };

const AR: Record<string, string> = table;
const BY_STATUS: Record<number, string> = {
  401: "سجّل الدخول أولًا.",
  403: "هذا غير متاح لك.",
  404: "هذه الصفحة أو هذا العنصر غير موجود، أو غير متاح لك.",
  409: "تغيّر هذا منذ أن فتحته. حدّث الصفحة وحاول مرة أخرى.",
  413: "الملف كبير جدًا.",
  422: "لا يمكن حفظ ذلك كما هو. راجع ما أدخلته وحاول مرة أخرى.",
  429: "محاولات كثيرة في وقت قصير. انتظر قليلًا ثم حاول مرة أخرى.",
};
const OTHER = "حدث خطأ ما. حاول مرة أخرى.";

let patterns: { re: RegExp; ar: string }[] | null = null;
/** Longest first, so "{0} is too long" never catches a message a longer pattern names. */
function compiled() {
  patterns ??= Object.keys(AR).filter((k) => /\{\d\}/.test(k)).sort((a, b) => b.length - a.length).map((k) => ({
    re: new RegExp(`^${k.replace(/[.*+?^$()|[\]\\]/g, "\\$&").replace(/\{(\d)\}/g, "(?<v$1>.*?)")}$`, "s"),
    ar: AR[k],
  }));
  return patterns;
}

export function arabicError(message: string, status: number): string {
  if (AR[message]) return AR[message];
  if (/[\u0600-\u06ff]/.test(message)) return message; // already put in Arabic once
  for (const { re, ar } of compiled()) {
    const m = re.exec(message);
    if (m) return ar.replace(/\{(\d)\}/g, (_, n: string) => m.groups?.[`v${n}`] ?? "");
  }
  return BY_STATUS[status] ?? OTHER;
}

/** Many server messages start in lower case and end without a stop. Codes are left alone. */
export function englishError(message: string): string {
  if (!/^[a-z][a-z']* \S/.test(message)) return message;
  const s = message[0].toUpperCase() + message.slice(1);
  return /[.!?)]$/.test(s) ? s : `${s}.`;
}

export function readable(message: string, status: number, arabic: boolean): string {
  return arabic ? arabicError(message, status) : englishError(message);
}
