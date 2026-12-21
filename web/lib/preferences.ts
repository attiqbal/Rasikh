// Display preferences (B12): theme, contrast, type size, keyboard shortcuts, and the input mode
// the device is being used with. Kept on the device (localStorage), not in the account, so a
// shared classroom tablet does not carry one pupil's choices to the next. Applied as data
// attributes on <html>, which styles/tokens.css reads.

export type Theme = "dark" | "light" | "system";
export type Size = "normal" | "large";
export type Contrast = "normal" | "more";
export type InputMode = "pen" | "touch" | "mouse" | "keyboard";

export type Preferences = { theme: Theme; size: Size; contrast: Contrast; shortcuts: boolean };

export const DEFAULT_PREFERENCES: Preferences = { theme: "dark", size: "normal", contrast: "normal", shortcuts: true };
export const PREFERENCES_STORAGE_NAME = "rasikh.prefs.v1";

export function readPreferences(raw: string | null): Preferences {
  if (!raw) return { ...DEFAULT_PREFERENCES };
  try {
    const v = JSON.parse(raw) as Partial<Preferences>;
    return {
      theme: v.theme === "light" || v.theme === "system" || v.theme === "dark" ? v.theme : DEFAULT_PREFERENCES.theme,
      size: v.size === "large" ? "large" : "normal",
      contrast: v.contrast === "more" ? "more" : "normal",
      shortcuts: v.shortcuts !== false,
    };
  } catch {
    return { ...DEFAULT_PREFERENCES };
  }
}

/** Attributes for <html>. Large type is on by default up to the school's
 * `experience.large_type_max_grade` (Grade 2 unless the school says otherwise), unless chosen. */
export function htmlAttributes(
  p: Preferences, opts: { grade?: number; sizeChosen?: boolean; largeTypeMaxGrade?: number } = {},
): Record<string, string> {
  const young = opts.grade !== undefined && opts.grade <= (opts.largeTypeMaxGrade ?? 2);
  const size = opts.sizeChosen ? p.size : young ? "large" : p.size;
  return { "data-theme": p.theme, "data-size": size, "data-contrast": p.contrast };
}

/** Which input mode a pointer or key event means. Keys only count when they move focus. */
export function inputModeFrom(e: { type: string; pointerType?: string; key?: string }): InputMode | null {
  if (e.type.startsWith("pointer")) {
    if (e.pointerType === "pen") return "pen";
    if (e.pointerType === "touch") return "touch";
    if (e.pointerType === "mouse") return "mouse";
    return null;
  }
  if (e.type === "keydown" && (e.key === "Tab" || e.key?.startsWith("Arrow"))) return "keyboard";
  return null;
}

/** Layout class for the screen: phone, tablet portrait, tablet landscape or laptop. */
export type Layout = "phone" | "tabletPortrait" | "tabletLandscape" | "laptop";

export function layoutFor(width: number, height: number, mode: InputMode | null): Layout {
  if (width < 640) return "phone";
  const landscape = width > height;
  if (width >= 1180 && (mode === "mouse" || mode === "keyboard")) return "laptop";
  if (!landscape) return "tabletPortrait";
  return width >= 1366 && mode !== "pen" && mode !== "touch" ? "laptop" : "tabletLandscape";
}
