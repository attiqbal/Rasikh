// A reference of standard formulas, written for Examutor in our own layout. Students may look
// at one on the real exam's math sections; this is for practice and mock screens only.
const SHEET: { title: string; lines: string[] }[] = [
  { title: "Area", lines: ["Rectangle: A = ℓw", "Triangle: A = ½bh", "Circle: A = πr²"] },
  { title: "Circle", lines: ["Circumference: C = 2πr", "There are 360 degrees, or 2π radians, around a circle."] },
  { title: "Right triangles", lines: ["a² + b² = c², where c is the longest side", "30-60-90: sides x, x√3, 2x", "45-45-90: sides s, s, s√2"] },
  { title: "Volume", lines: ["Box: V = ℓwh", "Cylinder: V = πr²h", "Sphere: V = (4/3)πr³", "Cone: V = (1/3)πr²h", "Pyramid: V = (1/3)ℓwh"] },
  { title: "Angles", lines: ["The angles in a triangle add up to 180 degrees.", "π radians = 180 degrees"] },
];

export function MathReference() {
  return (
    <section aria-label="Formula reference" tabIndex={0} className="flex max-h-[38dvh] flex-col gap-3 overflow-y-auto rounded-md border border-border bg-card p-4 md:max-h-none">
      <h2 className="font-semibold">Formula reference</h2>
      {SHEET.map((s) => (
        <div key={s.title}>
          <h3 className="text-sm font-semibold text-muted-foreground">{s.title}</h3>
          <ul className="text-base leading-relaxed">
            {s.lines.map((l) => <li key={l}>{l}</li>)}
          </ul>
        </div>
      ))}
    </section>
  );
}
