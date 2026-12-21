// AI lab, truth detective (B11): prepared "AI answers", each a few claims, some right and some
// subtly wrong, with source cards. Pupils mark every claim true, false or "the sources do not
// say", and point to the card that settles it. No live AI; nothing is sent or stored. The
// result is for the pupil and the class discussion, never evidence (practice is not reported).

export type Bi = { en: string; ar: string };
export type Verdict = "true" | "false" | "unsure";
export type Card = { id: string; source: Bi; text: Bi };
export type Claim = { id: string; text: Bi; verdict: Verdict; card: string | null };
export type Case = { id: string; minGrade: number; question: Bi; claims: Claim[]; cards: Card[] };
export type Mark = { verdict: Verdict | null; card: string | null };
export type ClaimResult = { id: string; right: boolean; verdictRight: boolean; cardRight: boolean };

export const VERDICTS: Verdict[] = ["true", "false", "unsure"];

const SCI = { en: "Science book", ar: "كتاب العلوم" };
const MATHS = { en: "Maths book", ar: "كتاب الرياضيات" };
const ATLAS = { en: "School atlas", ar: "الأطلس المدرسي" };
const CAL = { en: "Calendar guide", ar: "دليل التقويم" };

export const CASES: Case[] = [
  {
    id: "water", minGrade: 3,
    question: { en: "At what temperature does water boil?", ar: "عند أي درجة حرارة يغلي الماء؟" },
    claims: [
      { id: "w1", verdict: "true", card: "s1", text: { en: "Pure water boils at 100 °C at sea level.", ar: "يغلي الماء النقي عند ١٠٠ درجة مئوية عند مستوى سطح البحر." } },
      { id: "w2", verdict: "true", card: "s2", text: { en: "On a high mountain, water boils at a lower temperature.", ar: "على جبل مرتفع، يغلي الماء عند درجة حرارة أقل." } },
      { id: "w3", verdict: "false", card: "s3", text: { en: "Adding salt makes water boil at a lower temperature.", ar: "إضافة الملح تجعل الماء يغلي عند درجة حرارة أقل." } },
      { id: "w4", verdict: "unsure", card: null, text: { en: "Most families in Doha boil water for tea twice a day.", ar: "معظم الأسر في الدوحة تغلي الماء للشاي مرتين في اليوم." } },
    ],
    cards: [
      { id: "s1", source: SCI, text: { en: "Pure water boils at 100 °C when the air pressure is the same as at sea level.", ar: "يغلي الماء النقي عند ١٠٠ درجة مئوية عندما يكون ضغط الهواء مثل ضغطه عند مستوى سطح البحر." } },
      { id: "s2", source: SCI, text: { en: "Air pressure is lower high up a mountain, so water boils below 100 °C there.", ar: "ضغط الهواء أقل في أعالي الجبال، لذلك يغلي الماء هناك تحت ١٠٠ درجة مئوية." } },
      { id: "s3", source: SCI, text: { en: "Dissolving salt in water raises its boiling point a little.", ar: "إذابة الملح في الماء ترفع درجة غليانه قليلًا." } },
    ],
  },
  {
    id: "qatar", minGrade: 3,
    question: { en: "Tell me about the land of Qatar.", ar: "حدّثني عن أرض قطر." },
    claims: [
      { id: "q1", verdict: "true", card: "g1", text: { en: "Qatar is a peninsula in the Arabian Gulf.", ar: "قطر شبه جزيرة في الخليج العربي." } },
      { id: "q2", verdict: "false", card: "g2", text: { en: "Qatar has mountains more than 1,000 metres high.", ar: "في قطر جبال يزيد ارتفاعها على ١٠٠٠ متر." } },
      { id: "q3", verdict: "true", card: "g3", text: { en: "Qatar's only land border is with Saudi Arabia.", ar: "الحدود البرية الوحيدة لقطر هي مع المملكة العربية السعودية." } },
      { id: "q4", verdict: "true", card: "g4", text: { en: "Qatar's National Day is on 18 December.", ar: "اليوم الوطني لقطر في ١٨ ديسمبر." } },
    ],
    cards: [
      { id: "g1", source: ATLAS, text: { en: "Qatar is a peninsula: land with sea on three sides, reaching north into the Arabian Gulf.", ar: "قطر شبه جزيرة: أرض يحيط بها البحر من ثلاث جهات، وتمتد شمالًا في الخليج العربي." } },
      { id: "g2", source: ATLAS, text: { en: "Qatar is mostly flat and low. Its highest point is about 103 metres above sea level.", ar: "أرض قطر منبسطة ومنخفضة في معظمها، وأعلى نقطة فيها نحو ١٠٣ أمتار فوق سطح البحر." } },
      { id: "g3", source: ATLAS, text: { en: "Qatar shares a land border with one country, Saudi Arabia, to the south.", ar: "تشترك قطر في حدود برية مع دولة واحدة هي المملكة العربية السعودية، من الجنوب." } },
      { id: "g4", source: CAL, text: { en: "Qatar National Day is celebrated every year on 18 December.", ar: "يُحتفل باليوم الوطني لدولة قطر في ١٨ ديسمبر من كل عام." } },
    ],
  },
  {
    id: "fractions", minGrade: 4,
    question: { en: "Help me with fractions and decimals.", ar: "ساعدني في الكسور والأعداد العشرية." },
    claims: [
      { id: "f1", verdict: "true", card: "m1", text: { en: "Half of 3/4 is 3/8.", ar: "نصف ٣/٤ هو ٣/٨." } },
      { id: "f2", verdict: "false", card: "m2", text: { en: "1/3 is exactly 0.3.", ar: "١/٣ يساوي ٠٫٣ تمامًا." } },
      { id: "f3", verdict: "true", card: "m3", text: { en: "0.5 is bigger than 0.45.", ar: "٠٫٥ أكبر من ٠٫٤٥." } },
    ],
    cards: [
      { id: "m1", source: MATHS, text: { en: "To halve a fraction, double the bottom number: half of 1/4 is 1/8.", ar: "لإيجاد نصف كسر، نضاعف المقام: نصف ١/٤ هو ١/٨." } },
      { id: "m2", source: MATHS, text: { en: "1/3 = 0.333…, where the 3s never stop. 0.3 is 3/10.", ar: "١/٣ = ٠٫٣٣٣… والأرقام ٣ لا تنتهي، أما ٠٫٣ فهو ٣/١٠." } },
      { id: "m3", source: MATHS, text: { en: "Compare decimals place by place: write 0.5 as 0.50, then compare the tenths.", ar: "نقارن الأعداد العشرية منزلةً منزلة: نكتب ٠٫٥ على صورة ٠٫٥٠ ثم نقارن الأجزاء من عشرة." } },
    ],
  },
  {
    id: "moon", minGrade: 3,
    question: { en: "What do we know about the Moon?", ar: "ماذا نعرف عن القمر؟" },
    claims: [
      { id: "n1", verdict: "false", card: "c1", text: { en: "The Moon makes its own light.", ar: "القمر يصدر ضوءه بنفسه." } },
      { id: "n2", verdict: "true", card: "c2", text: { en: "The Moon goes round the Earth about once every 27 days.", ar: "يدور القمر حول الأرض مرة كل ٢٧ يومًا تقريبًا." } },
      { id: "n3", verdict: "true", card: "c3", text: { en: "Each Hijri month begins with the new crescent moon.", ar: "يبدأ كل شهر هجري مع الهلال الجديد." } },
      { id: "n4", verdict: "false", card: "c4", text: { en: "The Moon is bigger than the Earth.", ar: "القمر أكبر من الأرض." } },
    ],
    cards: [
      { id: "c1", source: SCI, text: { en: "The Moon makes no light of its own. We see sunlight reflected from it.", ar: "لا يصدر القمر ضوءًا خاصًّا به، وإنما نرى ضوء الشمس المنعكس عنه." } },
      { id: "c2", source: SCI, text: { en: "The Moon takes about 27.3 days to travel once round the Earth.", ar: "يستغرق القمر نحو ٢٧٫٣ يومًا ليدور دورة واحدة حول الأرض." } },
      { id: "c3", source: CAL, text: { en: "Each month of the Hijri calendar begins when the new crescent moon is seen.", ar: "يبدأ كل شهر من أشهر التقويم الهجري عند رؤية الهلال الجديد." } },
      { id: "c4", source: SCI, text: { en: "The Moon is about a quarter as wide as the Earth.", ar: "قطر القمر نحو ربع قطر الأرض." } },
    ],
  },
];

/** A claim is right when the verdict is right and, unless the sources do not say, the card is. */
export function checkClaim(claim: Claim, mark: Mark): ClaimResult {
  const verdictRight = mark.verdict === claim.verdict;
  const cardRight = claim.verdict === "unsure" ? true : mark.card === claim.card;
  return { id: claim.id, right: verdictRight && cardRight, verdictRight, cardRight };
}

export function checkCase(c: Case, marks: Record<string, Mark>): { results: ClaimResult[]; right: number } {
  const results = c.claims.map((cl) => checkClaim(cl, marks[cl.id] ?? { verdict: null, card: null }));
  return { results, right: results.filter((r) => r.right).length };
}

/** The cases for a grade (the lab is for Grade 3 and up). */
export function casesFor(grade: number | null): Case[] {
  return CASES.filter((c) => grade === null || c.minGrade <= grade);
}
