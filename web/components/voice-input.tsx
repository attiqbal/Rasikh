"use client";
// Voice input shell (B12): a microphone button that turns speech into text for the field next to
// it. Pupils get it only where recognition runs on the device (lib/voice.ts). No audio is kept.
import { useEffect, useRef, useState } from "react";
import { Mic, MicOff } from "lucide-react";
import { detectVoice, speechLang, voiceAllowed, type VoiceAudience } from "@/lib/voice";
import { useLocale, useT } from "@/components/i18n-provider";
import { IconBtn, LiveStatus } from "@/components/ui/primitives";

type Recognition = {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  processLocally?: boolean;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }> & { isFinal: boolean }> ; resultIndex: number }) => void) | null;
  onend: (() => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  start(): void;
  stop(): void;
};
type Ctor = { new (): Recognition; available?: (o: { langs: string[]; processLocally: boolean }) => Promise<string> };

function speechCtor(): Ctor | undefined {
  if (typeof window === "undefined") return undefined;
  const w = window as unknown as { SpeechRecognition?: Ctor; webkitSpeechRecognition?: Ctor };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition;
}

export function VoiceButton({ onText, onInterim, audience, staffCloudAllowed = false, lang }: {
  /** Called with each final phrase. */
  onText: (text: string) => void;
  onInterim?: (text: string) => void;
  audience: VoiceAudience;
  staffCloudAllowed?: boolean;
  /** Override the page language, for example an English task on an Arabic page. */
  lang?: "ar" | "en";
}) {
  const t = useT();
  const locale = useLocale();
  const tag = speechLang(lang ?? locale);
  const [support, setSupport] = useState<{ available: boolean; onDevice: boolean } | null>(null);
  const [listening, setListening] = useState(false);
  const [status, setStatus] = useState("");
  const rec = useRef<Recognition | null>(null);

  useEffect(() => {
    let live = true;
    void detectVoice(speechCtor(), tag).then((s) => { if (live) setSupport(s); });
    return () => { live = false; rec.current?.stop(); };
  }, [tag]);

  if (!support || !voiceAllowed(support, audience, staffCloudAllowed)) return null;

  const toggle = () => {
    if (listening) { rec.current?.stop(); return; }
    const C = speechCtor();
    if (!C) return;
    const r = new C();
    r.lang = tag;
    r.interimResults = true;
    r.continuous = false;
    if (support.onDevice) r.processLocally = true;
    r.onresult = (e) => {
      let interim = "";
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const res = e.results[i];
        if (res.isFinal) onText(res[0].transcript);
        else interim += res[0].transcript;
      }
      onInterim?.(interim);
    };
    r.onend = () => { setListening(false); onInterim?.(""); setStatus(t("b12.voice.stopped")); };
    r.onerror = (e) => { setListening(false); setStatus(e.error === "not-allowed" ? t("b12.voice.denied") : t("b12.voice.failed")); };
    rec.current = r;
    r.start();
    setListening(true);
    setStatus(t("b12.voice.listening"));
  };

  return (
    <span className="relative inline-flex">
      <IconBtn
        label={listening ? t("b12.voice.stop") : t("b12.voice.start")}
        pressed={listening}
        onClick={toggle}
        className={listening ? "b12-listening relative" : ""}
      >
        {listening ? <MicOff aria-hidden className="size-5" /> : <Mic aria-hidden className="size-5" />}
      </IconBtn>
      <LiveStatus>{status}</LiveStatus>
    </span>
  );
}
