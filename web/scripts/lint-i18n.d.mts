export const PHYSICAL: RegExp;
export const RAW_TEXT: RegExp;
export function lintSource(src: string, opts?: { physical?: boolean; text?: boolean }): string[];
