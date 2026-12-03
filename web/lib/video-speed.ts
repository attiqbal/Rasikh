// Video playback speed, remembered on this device. Review sites often say prep videos are too long;
// the picker lets a student watch at their own pace. Browser storage can be blocked, so every
// read and write is guarded and the default is normal speed.
export const SPEEDS = [0.75, 1, 1.25, 1.5, 2] as const;
const KEY = "examutor.video-speed";

export function parseSpeed(raw: string | null | undefined): number {
  const n = Number(raw);
  return (SPEEDS as readonly number[]).includes(n) ? n : 1;
}

export function readSpeed(): number {
  try {
    return parseSpeed(window.localStorage.getItem(KEY));
  } catch {
    return 1;
  }
}

export function saveSpeed(speed: number): void {
  try {
    window.localStorage.setItem(KEY, String(speed));
  } catch {
    /* a blocked store only means the choice is not remembered */
  }
}
