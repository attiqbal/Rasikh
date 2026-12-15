"use client";

// B4 part 2: the twelve sign-in pictures. Ids match the server (identity.class_sign_in.PICTURES);
// each is drawn as a large emoji and named in Arabic and English for screen readers.

import { useT } from "@/components/i18n-provider";

export const PICTURE_IDS = ["cat", "fish", "moon", "sun", "tree", "flower", "car", "ball", "apple", "star", "camel", "house"] as const;
const GLYPH: Record<(typeof PICTURE_IDS)[number], string> = {
  cat: "🐱", fish: "🐟", moon: "🌙", sun: "☀️", tree: "🌳", flower: "🌸",
  car: "🚗", ball: "⚽", apple: "🍎", star: "⭐", camel: "🐪", house: "🏠",
};

export function Picture({ index, className = "" }: { index: number; className?: string }) {
  const t = useT();
  const id = PICTURE_IDS[index];
  return (
    <span role="img" aria-label={t(`b4.pic.${id}`)} className={`leading-none ${className}`}>
      {GLYPH[id]}
    </span>
  );
}
