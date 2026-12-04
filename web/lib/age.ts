/** "13-15" as people read it: "13 to 15" ("18+" becomes "18 or older"). */
export function ageText(band: string): string {
  if (band === "18+") return "18 or older";
  return band.replace("-", " to ");
}
