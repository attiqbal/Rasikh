"use client";
// Command bar (B12). Cmd/Ctrl+K, the search button in the header, or the microphone: say or type
// what you want in Arabic or English. Rasikh shows exactly what will happen; nothing runs until
// the person presses the button (lib/commands.ts runConfirmed).
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ArrowRight, CalendarDays, CornerDownLeft, Search, Sparkles, Users } from "lucide-react";
import { canRun, interpret, places, runConfirmed, type ClassOption, type Draft } from "@/lib/commands";
import { displayCombo } from "@/lib/shortcuts";
import { schoolsApi, staffSchools } from "@/lib/schools";
import { appendTranscript } from "@/lib/voice";
import { useLocale, useT } from "@/components/i18n-provider";
import { Btn, Kbd, Sheet } from "@/components/ui/primitives";
import { usePreferences, useShortcut } from "@/components/ui/preferences";
import { VoiceButton } from "@/components/voice-input";
import "@/lib/b3-commands"; // b2031 B3: places and runners

type Audience = "staff" | "pupil" | "parent";

function useAudience(open: boolean) {
  const [state, setState] = useState<{ audience: Audience; classes: ClassOption[] } | null>(null);
  useEffect(() => {
    if (!open || state) return;
    let live = true;
    (async () => {
      try {
        const me = await schoolsApi.me();
        const orgs = [...staffSchools(me).keys()];
        if (orgs.length) {
          const lists = await Promise.allSettled(orgs.map((o) => schoolsApi.classes(o)));
          const classes = lists.flatMap((r) => (r.status === "fulfilled" ? r.value.classes.map((c) => ({ id: c.id, name: c.name })) : []));
          if (live) setState({ audience: "staff", classes });
        } else if (live) {
          setState({ audience: me.pupil ? "pupil" : "parent", classes: me.pupil?.classes.map((c) => ({ id: c.id, name: c.name })) ?? [] });
        }
      } catch {
        if (live) setState({ audience: "parent", classes: [] });
      }
    })();
    return () => { live = false; };
  }, [open, state]);
  return state;
}

export function CommandBar() {
  const t = useT();
  const locale = useLocale();
  const { apple } = usePreferences();
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [interim, setInterim] = useState("");
  const [active, setActive] = useState(0);
  const [chosen, setChosen] = useState<Draft | null>(null);
  const [error, setError] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const who = useAudience(open);

  const show = useCallback(() => { setOpen(true); setChosen(null); setError(""); }, []);
  useShortcut("commandBar", show);
  useEffect(() => { if (open) setTimeout(() => input.current?.focus(), 30); }, [open]);

  const drafts = useMemo(
    () => (who ? interpret(text, { now: new Date(), classes: who.classes, audience: who.audience }) : []),
    [text, who],
  );
  const suggestions = who && !text.trim() ? places(who.audience) : [];

  const run = async (d: Draft) => {
    setError("");
    try {
      const { href } = await runConfirmed(d, true);
      setOpen(false);
      setText("");
      if (href) window.location.href = href;
    } catch {
      setError(t("b12.command.failed"));
    }
  };

  const pick = (d: Draft) => (d.command === "go" ? void run(d) : setChosen(d));

  const onKey = (e: React.KeyboardEvent) => {
    if (chosen) return;
    if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, Math.max(drafts.length - 1, 0))); }
    if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
    if (e.key === "Enter" && drafts[active]) { e.preventDefault(); pick(drafts[active]); }
  };

  return (
    <>
      <button
        type="button"
        onClick={show}
        aria-label={t("b12.command.open")}
        className="glass target fixed bottom-[calc(5.5rem+env(safe-area-inset-bottom))] start-4 z-30 inline-flex items-center gap-2 rounded-full px-4 text-sm text-heading shadow-[var(--glow)] md:bottom-6"
      >
        <Sparkles aria-hidden className="size-4" />
        <span className="hidden sm:inline">{t("b12.command.ask")}</span>
        <span className="hidden md:inline"><Kbd keys={displayCombo("mod+k", apple)} /></span>
      </button>
      <Sheet open={open} onClose={() => setOpen(false)} title={t("b12.command.title")} wide>
        <div className="flex flex-col gap-4" onKeyDown={onKey}>
          <div className="flex items-center gap-2 rounded-full border border-border bg-background px-3 focus-within:border-ring">
            <Search aria-hidden className="size-5 shrink-0 text-muted-foreground" />
            <input
              ref={input}
              role="combobox"
              aria-expanded={drafts.length > 0}
              aria-controls="b12-command-results"
              aria-activedescendant={drafts[active] ? `b12-cmd-${active}` : undefined}
              aria-label={t("b12.command.title")}
              placeholder={who?.audience === "staff" ? t("b12.command.placeholderStaff") : t("b12.command.placeholder")}
              value={interim ? appendTranscript(text, interim) : text}
              onChange={(e) => { setText(e.target.value); setActive(0); setChosen(null); }}
              className="target min-w-0 flex-1 bg-transparent text-lg text-heading outline-none placeholder:text-muted-foreground"
            />
            <VoiceButton
              audience={who?.audience ?? "parent"}
              staffCloudAllowed={false}
              onInterim={setInterim}
              onText={(heard) => { setText((cur) => appendTranscript(cur, heard)); setChosen(null); }}
            />
          </div>

          {chosen ? (
            <Preview draft={chosen} onBack={() => setChosen(null)} onRun={() => run(chosen)} locale={locale} />
          ) : (
            <ul id="b12-command-results" role="listbox" aria-label={t("b12.command.results")} className="flex flex-col gap-1">
              {drafts.map((d, i) => (
                <li key={`${d.command}-${i}`} id={`b12-cmd-${i}`} role="option" aria-selected={i === active}>
                  <button type="button" onClick={() => pick(d)} onMouseEnter={() => setActive(i)}
                    className={`target flex w-full items-center justify-between gap-3 rounded-[var(--radius-md)] px-4 text-start ${i === active ? "bg-surface-3" : ""}`}>
                    <span className="flex items-center gap-3">
                      {d.command === "go" ? <ArrowRight aria-hidden className="size-5" /> : <Sparkles aria-hidden className="size-5 text-pulse" />}
                      {d.command === "go" ? t(places(who?.audience ?? "parent").find((p) => p.id === d.fields.place)?.label ?? "b12.places.today") : t(`b12.command.label.${d.command}`)}
                    </span>
                    {i === active && <CornerDownLeft aria-hidden className="size-4 text-muted-foreground" />}
                  </button>
                </li>
              ))}
              {text.trim() && drafts.length === 0 && <li className="px-4 py-3 text-muted-foreground">{t("b12.command.nothing")}</li>}
              {suggestions.map((p) => (
                <li key={p.id}>
                  <a href={p.href} className="target flex items-center gap-3 rounded-[var(--radius-md)] px-4 hover:bg-surface-3">
                    <ArrowRight aria-hidden className="size-5" />{t(p.label)}
                  </a>
                </li>
              ))}
            </ul>
          )}
          {who?.audience === "staff" && !text && <p className="text-sm text-muted-foreground">{t("b12.command.example")}</p>}
          {error && <p role="alert" className="text-danger">{error}</p>}
        </div>
      </Sheet>
    </>
  );
}

function Preview({ draft, onBack, onRun, locale }: { draft: Draft; onBack: () => void; onRun: () => void; locale: string }) {
  const t = useT();
  const ready = canRun(draft);
  const day = draft.fields.date
    ? new Intl.DateTimeFormat(locale === "ar" ? "ar-QA" : "en-GB", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" }).format(new Date(`${draft.fields.date}T00:00:00Z`))
    : null;
  const rows = [
    { icon: Sparkles, label: t("b12.command.field.topic"), value: draft.fields.topic, missing: draft.missing.includes("topic") },
    { icon: Users, label: t("b12.command.field.class"), value: draft.fields.className, missing: draft.missing.includes("classId") },
    { icon: CalendarDays, label: t("b12.command.field.date"), value: day, missing: draft.missing.includes("date") },
  ];
  return (
    <section aria-label={t("b12.command.preview")} className="aurora-edge b12-enter flex flex-col gap-4 rounded-[var(--radius-lg)] p-5">
      <h3 className="text-lg font-semibold text-heading">{t(`b12.command.label.${draft.command}`)}</h3>
      <dl className="grid gap-3 sm:grid-cols-3">
        {rows.map((r) => (
          <div key={r.label} className="flex flex-col gap-1">
            <dt className="flex items-center gap-2 text-sm text-muted-foreground"><r.icon aria-hidden className="size-4" />{r.label}</dt>
            <dd className={r.missing ? "text-warning" : "text-heading"}>{r.value ?? t("b12.command.missing")}</dd>
          </div>
        ))}
      </dl>
      <p className="text-sm text-muted-foreground">{ready ? t("b12.command.nothingYet") : draft.missing.length ? t("b12.command.addMissing") : t("b12.command.comingSoon")}</p>
      <div className="flex flex-wrap gap-2">
        <Btn onClick={onRun} disabled={!ready} autoFocus>{t("b12.command.doIt")}</Btn>
        <Btn tone="quiet" onClick={onBack}>{t("b12.command.edit")}</Btn>
      </div>
    </section>
  );
}
