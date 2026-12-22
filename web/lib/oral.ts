// B7 oral-check transcripts: small helpers for the recording screen (no imports, so they test alone).

/** Audio formats to ask the browser for, best first: Opus in WebM or Ogg, then MP4 (Safari). */
export const RECORDING_TYPES = ["audio/webm;codecs=opus", "audio/ogg;codecs=opus", "audio/webm", "audio/mp4"] as const;

export function pickRecordingType(supported: (type: string) => boolean): string | null {
  return RECORDING_TYPES.find((m) => supported(m)) ?? null;
}

/** Whether the confirmed text differs from the draft (trimmed): stored as "edited". */
export function transcriptEdited(draft: string, text: string): boolean {
  return draft.trim() !== text.trim();
}

/** m:ss for the recording timer. */
export function clock(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}
