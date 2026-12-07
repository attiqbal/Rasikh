"use client";

import { useT } from "@/components/i18n-provider";

// A reference of standard formulas, written for Examutor in our own layout. Students may look
// at one on the real exam's math sections; this is for practice and mock screens only.
// Words come from messages (formulas.*); each formula itself stays left-to-right.
type Line = { k?: string; f?: string };
const SHEET: { title: string; lines: Line[] }[] = [
  { title: "area", lines: [{ k: "rectangle", f: "A = ℓw" }, { k: "triangle", f: "A = ½bh" }, { k: "circle", f: "A = πr²" }] },
  { title: "circle", lines: [{ k: "circumference", f: "C = 2πr" }, { k: "degreesAround" }] },
  { title: "rightTriangles", lines: [{ k: "pythagoras", f: "a² + b² = c²" }, { k: "t306090", f: "x, x√3, 2x" }, { k: "t454590", f: "s, s, s√2" }] },
  { title: "volume", lines: [{ k: "box", f: "V = ℓwh" }, { k: "cylinder", f: "V = πr²h" }, { k: "sphere", f: "V = (4/3)πr³" }, { k: "cone", f: "V = (1/3)πr²h" }, { k: "pyramid", f: "V = (1/3)ℓwh" }] },
  { title: "angles", lines: [{ k: "triangleAngles" }, { f: "π radians = 180°" }] },
];

export function MathReference() {
  const t = useT();
  return (
    <section aria-label={t("formulas.title")} tabIndex={0} className="flex max-h-[38dvh] flex-col gap-3 overflow-y-auto rounded-md border border-border bg-card p-4 md:max-h-none">
      <h2 className="font-semibold">{t("formulas.title")}</h2>
      {SHEET.map((s) => (
        <div key={s.title}>
          <h3 className="text-sm font-semibold text-muted-foreground">{t(`formulas.${s.title}`)}</h3>
          <ul className="text-base leading-relaxed">
            {s.lines.map((l) => (
              <li key={`${l.k}-${l.f}`}>
                {l.k && t(`formulas.${l.k}`)}
                {l.k && l.f && ": "}
                {l.f && <span dir="ltr" className="inline-block">{l.f}</span>}
              </li>
            ))}
          </ul>
        </div>
      ))}
    </section>
  );
}
