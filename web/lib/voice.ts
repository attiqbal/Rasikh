// Voice input (B12). A microphone button next to any text field and in the command bar.
//
// Privacy: in many browsers speech recognition sends audio to the browser maker's servers.
// Pupils' voices are children's personal data (PDPPL Art. 16-17), so for pupils voice is offered
// only where recognition runs on the device (the Web Speech API's on-device mode). Staff may use
// the browser's service when the school allows it (setting `b12.voice.staff_cloud`, default off).
// No audio is ever recorded or stored by Rasikh; only the text the person keeps.

export type VoiceAudience = "pupil" | "staff" | "parent";

/** BCP 47 tag for recognition: Gulf Arabic first for Arabic, British English for English. */
export function speechLang(locale: "ar" | "en"): string {
  return locale === "ar" ? "ar-QA" : "en-GB";
}

export type VoiceSupport = { available: boolean; onDevice: boolean };

/** Whether to show the microphone at all. */
export function voiceAllowed(support: VoiceSupport, audience: VoiceAudience, schoolAllowsStaffCloud = false): boolean {
  if (!support.available) return false;
  if (support.onDevice) return true;
  return audience === "staff" && schoolAllowsStaffCloud;
}

type SpeechCtor = {
  new (): unknown;
  available?: (o: { langs: string[]; processLocally: boolean }) => Promise<string>;
};

/** Detect support for a language. Uses the newer on-device check where the browser has it. */
export async function detectVoice(ctor: SpeechCtor | undefined, lang: string): Promise<VoiceSupport> {
  if (!ctor) return { available: false, onDevice: false };
  if (typeof ctor.available === "function") {
    try {
      const local = await ctor.available({ langs: [lang], processLocally: true });
      if (local === "available") return { available: true, onDevice: true };
    } catch {
      // fall through: no on-device recognition
    }
  }
  return { available: true, onDevice: false };
}

/** Merge a new transcript into existing field text: one space between, no doubled spaces. */
export function appendTranscript(existing: string, heard: string): string {
  const h = heard.trim();
  if (!h) return existing;
  if (!existing.trim()) return h;
  return `${existing.replace(/\s+$/, "")} ${h}`;
}
