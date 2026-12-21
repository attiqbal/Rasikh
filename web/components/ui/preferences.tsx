"use client";
// Applies display preferences and the current input mode to <html>, and runs the global
// keyboard shortcuts. Mounted once in the signed-in layout.
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import {
  DEFAULT_PREFERENCES, PREFERENCES_STORAGE_NAME, htmlAttributes, inputModeFrom, readPreferences,
  type InputMode, type Preferences,
} from "@/lib/preferences";
import { SHORTCUTS, displayCombo, isCharacterShortcut, isTypingTarget, matches, shortcut } from "@/lib/shortcuts";
import { useT } from "@/components/i18n-provider";
import { Kbd, Segmented, Sheet } from "@/components/ui/primitives";

type Ctx = {
  prefs: Preferences;
  setPrefs: (p: Partial<Preferences>) => void;
  mode: InputMode | null;
  apple: boolean;
  openHelp: () => void;
  /** Pages that know the pupil's grade call this, so KG to Grade 2 get large type by default. */
  setGrade: (grade: number | undefined) => void;
  /** The school's large-type limit (experience.large_type_max_grade), from /schools/me. */
  setLargeTypeMaxGrade: (grade: number | undefined) => void;
};

const PrefsContext = createContext<Ctx>({
  prefs: DEFAULT_PREFERENCES, setPrefs: () => {}, mode: null, apple: false, openHelp: () => {}, setGrade: () => {},
  setLargeTypeMaxGrade: () => {},
});

export const usePreferences = () => useContext(PrefsContext);

export function PreferencesProvider({ children }: { children: ReactNode }) {
  const [grade, setGrade] = useState<number | undefined>(undefined);
  const [largeTypeMaxGrade, setLargeTypeMaxGrade] = useState<number | undefined>(undefined);
  const [prefs, setState] = useState<Preferences>(DEFAULT_PREFERENCES);
  const [sizeChosen, setSizeChosen] = useState(false);
  const [mode, setMode] = useState<InputMode | null>(null);
  const [apple, setApple] = useState(false);
  const [help, setHelp] = useState(false);

  useEffect(() => {
    const raw = localStorage.getItem(PREFERENCES_STORAGE_NAME);
    setState(readPreferences(raw));
    setSizeChosen(Boolean(raw && /"size"/.test(raw)));
    setApple(/Mac|iPhone|iPad/.test(navigator.platform) || /Mac OS X/.test(navigator.userAgent));
  }, []);

  useEffect(() => {
    const attrs = htmlAttributes(prefs, { grade, sizeChosen, largeTypeMaxGrade });
    for (const [k, v] of Object.entries(attrs)) document.documentElement.setAttribute(k, v);
  }, [prefs, grade, sizeChosen, largeTypeMaxGrade]);

  useEffect(() => {
    const on = (e: Event) => {
      const m = inputModeFrom(e as PointerEvent & KeyboardEvent);
      if (m) {
        setMode(m);
        document.documentElement.dataset.input = m;
      }
    };
    window.addEventListener("pointerdown", on, { passive: true, capture: true });
    window.addEventListener("keydown", on, { capture: true });
    return () => {
      window.removeEventListener("pointerdown", on, { capture: true });
      window.removeEventListener("keydown", on, { capture: true });
    };
  }, []);

  const setPrefs = useCallback((p: Partial<Preferences>) => {
    setState((cur) => {
      const next = { ...cur, ...p };
      localStorage.setItem(PREFERENCES_STORAGE_NAME, JSON.stringify(next));
      return next;
    });
    if (p.size) setSizeChosen(true);
  }, []);

  useShortcut("help", () => setHelp(true), prefs.shortcuts, apple);
  useShortcut("today", () => { window.location.href = "/app/today"; }, prefs.shortcuts, apple);

  const value = useMemo(() => ({ prefs, setPrefs, mode, apple, openHelp: () => setHelp(true), setGrade, setLargeTypeMaxGrade }), [prefs, setPrefs, mode, apple]);
  return (
    <PrefsContext.Provider value={value}>
      {children}
      <ShortcutHelp open={help} onClose={() => setHelp(false)} />
    </PrefsContext.Provider>
  );
}

/**
 * Run `fn` when the shortcut is pressed. Letter shortcuts never fire while typing and can be
 * switched off (WCAG 2.1.4); modifier shortcuts always work.
 */
export function useShortcut(id: string, fn: () => void, enabled = true, appleHint?: boolean) {
  const ctx = useContext(PrefsContext);
  const apple = appleHint ?? ctx.apple;
  const allowLetters = ctx.prefs.shortcuts;
  useEffect(() => {
    if (!enabled) return;
    const s = shortcut(id);
    const onKey = (e: KeyboardEvent) => {
      if (!matches(e, s.combo, apple)) return;
      if (isCharacterShortcut(s.combo) && (!allowLetters || isTypingTarget(e.target as HTMLElement))) return;
      e.preventDefault();
      fn();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [id, fn, enabled, apple, allowLetters]);
}

function ShortcutHelp({ open, onClose }: { open: boolean; onClose: () => void }) {
  const t = useT();
  const { apple, prefs, setPrefs } = usePreferences();
  const groups = ["global", "ink"] as const;
  return (
    <Sheet open={open} onClose={onClose} title={t("b12.keys.title")} wide>
      <div className="grid gap-6 sm:grid-cols-2">
        {groups.map((g) => (
          <section key={g}>
            <h3 className="eyebrow mb-2 text-muted-foreground">{t(`b12.keys.group.${g}`)}</h3>
            <ul className="flex flex-col gap-2">
              {SHORTCUTS.filter((s) => s.group === g).map((s) => (
                <li key={s.id} className="flex items-center justify-between gap-3">
                  <span>{t(s.label)}</span>
                  <Kbd keys={displayCombo(s.combo, apple)} />
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
      <div className="mt-6 border-t border-hairline pt-4">
        <PreferencesPanel />
        <label className="mt-4 flex items-center gap-3">
          <input type="checkbox" className="size-5" checked={prefs.shortcuts} onChange={(e) => setPrefs({ shortcuts: e.target.checked })} />
          {t("b12.keys.letters")}
        </label>
      </div>
    </Sheet>
  );
}

/** Theme, type size and contrast. Used in the shortcut sheet and on the account page. */
export function PreferencesPanel() {
  const t = useT();
  const { prefs, setPrefs } = usePreferences();
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-3">
        <span className="min-w-28 text-sm font-medium text-heading">{t("b12.prefs.theme")}</span>
        <Segmented label={t("b12.prefs.theme")} value={prefs.theme} onChange={(theme) => setPrefs({ theme })}
          options={[{ value: "dark", label: t("b12.prefs.dark") }, { value: "light", label: t("b12.prefs.light") }, { value: "system", label: t("b12.prefs.system") }]} />
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <span className="min-w-28 text-sm font-medium text-heading">{t("b12.prefs.size")}</span>
        <Segmented label={t("b12.prefs.size")} value={prefs.size} onChange={(size) => setPrefs({ size })}
          options={[{ value: "normal", label: t("b12.prefs.normal") }, { value: "large", label: t("b12.prefs.large") }]} />
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <span className="min-w-28 text-sm font-medium text-heading">{t("b12.prefs.contrast")}</span>
        <Segmented label={t("b12.prefs.contrast")} value={prefs.contrast} onChange={(contrast) => setPrefs({ contrast })}
          options={[{ value: "normal", label: t("b12.prefs.normal") }, { value: "more", label: t("b12.prefs.more") }]} />
      </div>
    </div>
  );
}
