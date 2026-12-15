"use client";
// One answer, any input (B12). Every pupil task can be answered by pencil, keyboard or voice;
// the teacher chooses which are on per task. Handwriting can be read on the device and shown
// back for the pupil to confirm or correct; it never marks anything (lib/handwriting.ts).
import { useEffect, useState } from "react";
import { Keyboard, PenLine, ScanText } from "lucide-react";
import { browserHandwritingAdapter, chooseAdapter, confirmTranscript, recogniseInk, type ConfirmedTranscript, type HandwritingAdapter, type HandwritingHint, type Recognition } from "@/lib/handwriting";
import { visibleStrokes, type InkDocument } from "@/lib/ink";
import { appendTranscript } from "@/lib/voice";
import { useT } from "@/components/i18n-provider";
import { Btn, Segmented } from "@/components/ui/primitives";
import { InkCanvas } from "@/components/ui/ink-canvas";
import { VoiceButton } from "@/components/voice-input";

export type AnswerInputs = { ink: boolean; keyboard: boolean; voice: boolean };

export type InkAnswerValue = { ink: InkDocument; text: string; transcript: ConfirmedTranscript | null };

export function InkAnswer({ label, value, onChange, inputs = { ink: true, keyboard: true, voice: true }, hint = "text", lang, audience = "pupil", height }: {
  label: string;
  value: InkAnswerValue;
  onChange: (v: InkAnswerValue) => void;
  inputs?: AnswerInputs;
  hint?: HandwritingHint;
  lang: "ar" | "en";
  audience?: "pupil" | "staff";
  height?: number;
}) {
  const t = useT();
  const [mode, setMode] = useState<"ink" | "type">(inputs.ink ? "ink" : "type");
  const [adapter, setAdapter] = useState<HandwritingAdapter | null>(null);
  const [reading, setReading] = useState<Recognition | null>(null);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const nav = typeof navigator === "undefined" ? undefined : (navigator as never);
    const Stroke = typeof window === "undefined" ? undefined : (window as unknown as { HandwritingStroke?: never }).HandwritingStroke;
    const a = browserHandwritingAdapter(nav, Stroke);
    void chooseAdapter(a ? [a] : [], lang, hint, audience).then(setAdapter);
  }, [lang, hint, audience]);

  const read = async () => {
    if (!adapter) return;
    setBusy(true);
    try {
      const r = await recogniseInk(adapter, value.ink, { lang, hint, alternatives: 3 });
      setReading(r);
      setDraft(r.candidates[0]?.text ?? "");
    } finally {
      setBusy(false);
    }
  };

  const confirm = () => {
    if (!draft.trim()) return;
    const transcript = confirmTranscript({ inkId: value.ink.id, recognition: reading, finalText: draft, lang, confirmedBy: audience === "pupil" ? "pupil" : "teacher" });
    onChange({ ...value, text: transcript.text, transcript });
    setReading(null);
  };

  const modes = [
    ...(inputs.ink ? [{ value: "ink" as const, label: t("b12.answer.write"), icon: <PenLine aria-hidden className="size-4" /> }] : []),
    ...(inputs.keyboard ? [{ value: "type" as const, label: t("b12.answer.type"), icon: <Keyboard aria-hidden className="size-4" /> }] : []),
  ];

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        {modes.length > 1 && <Segmented label={t("b12.answer.how")} value={mode} options={modes} onChange={setMode} />}
        {inputs.voice && (
          <VoiceButton audience={audience} lang={lang} onText={(heard) => { setMode("type"); onChange({ ...value, text: appendTranscript(value.text, heard), transcript: null }); }} />
        )}
      </div>

      {mode === "ink" ? (
        <>
          <InkCanvas label={label} value={value.ink} onChange={(ink) => onChange({ ...value, ink })} height={height} />
          {adapter && visibleStrokes(value.ink).length > 0 && !reading && (
            <Btn tone="outline" className="self-start" onClick={read} disabled={busy}>
              <ScanText aria-hidden className="size-5" />
              {busy ? t("b12.answer.reading") : t("b12.answer.read")}
            </Btn>
          )}
          {reading && (
            <div className="glass b12-enter flex flex-col gap-3 rounded-[var(--radius-md)] p-4">
              <p className="text-sm text-muted-foreground">{reading.candidates.length ? t("b12.answer.checkReading") : t("b12.answer.couldNotRead")}</p>
              {reading.candidates.length > 1 && (
                <div className="flex flex-wrap gap-2">
                  {reading.candidates.map((c) => (
                    <Btn key={c.text} tone={draft === c.text ? "primary" : "outline"} onClick={() => setDraft(c.text)} dir={lang === "ar" ? "rtl" : "ltr"}>{c.text}</Btn>
                  ))}
                </div>
              )}
              <label className="flex flex-col gap-1">
                <span className="text-sm font-medium text-heading">{t("b12.answer.whatYouWrote")}</span>
                <input dir={lang === "ar" ? "rtl" : "ltr"} lang={lang} value={draft} onChange={(e) => setDraft(e.target.value)} className="target rounded-[var(--radius-md)] border border-border bg-background px-3 text-lg text-heading" />
              </label>
              <div className="flex gap-2">
                <Btn onClick={confirm} disabled={!draft.trim()}>{t("b12.answer.confirm")}</Btn>
                <Btn tone="quiet" onClick={() => setReading(null)}>{t("b12.common.cancel")}</Btn>
              </div>
            </div>
          )}
          {value.transcript && !reading && (
            <p className="text-sm text-muted-foreground">{t("b12.answer.confirmed")} <span lang={lang} dir={lang === "ar" ? "rtl" : "ltr"} className="font-semibold text-heading">{value.transcript.text}</span></p>
          )}
        </>
      ) : (
        <label className="flex flex-col gap-1">
          <span className="sr-only">{label}</span>
          <textarea
            dir={lang === "ar" ? "rtl" : "ltr"}
            lang={lang}
            value={value.text}
            onChange={(e) => onChange({ ...value, text: e.target.value, transcript: null })}
            rows={5}
            className="rounded-[var(--radius-md)] border border-border bg-background p-3 text-lg text-heading"
          />
        </label>
      )}
    </div>
  );
}
