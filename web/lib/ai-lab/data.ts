// AI lab, data studio (B11): tables, averages and outliers for the class's own data, on the
// device. Pupils type or paste a table (comma, Arabic comma, semicolon or tab between columns;
// Arabic-Indic digits are fine), pick a column and see the mean, the median, the range and the
// values that sit far from the rest. Leaving the outliers out shows why the mean moves and the
// median barely does. Nothing is sent or stored.

export type Table = { headers: string[]; rows: string[][] };
export type Summary = {
  n: number; mean: number; median: number; min: number; max: number;
  q1: number; q3: number; low: number; high: number; outliers: number[];
};

const DIGITS: Record<string, string> = {
  "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4", "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
  "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4", "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
  "٫": ".", "٬": "",
};

/** A number from a cell, or null: Arabic-Indic digits and the Arabic decimal mark are read. */
export function toNumber(cell: string): number | null {
  const s = cell.trim().replace(/[٠-٩۰-۹٫٬]/g, (c) => DIGITS[c]).replace(/^\+/, "");
  if (!/^-?(\d+\.?\d*|\.\d+)$/.test(s)) return null;
  return Number(s);
}

function splitter(line: string): RegExp {
  if (line.includes("\t")) return /\t/;
  if (line.includes("،")) return /،/;
  if (line.includes(";")) return /;/;
  return /,/;
}

/** The first non-empty line is the headers; short rows are padded, long ones cut. */
export function parseTable(text: string): Table {
  const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  if (lines.length === 0) return { headers: [], rows: [] };
  const sep = splitter(lines[0]);
  const headers = lines[0].split(sep).map((h, i) => h.trim() || `#${i + 1}`);
  const rows = lines.slice(1).map((l) => {
    const cells = l.split(sep).map((c) => c.trim());
    return headers.map((_, i) => cells[i] ?? "");
  });
  return { headers, rows };
}

/** The numbers in a column, skipping cells that are not numbers. */
export function column(t: Table, index: number): number[] {
  return t.rows.map((r) => toNumber(r[index] ?? "")).filter((v): v is number => v !== null);
}

/** Columns where most filled cells are numbers. */
export function numericColumns(t: Table): number[] {
  return t.headers.map((_, i) => i).filter((i) => {
    const filled = t.rows.filter((r) => (r[i] ?? "").trim() !== "");
    return filled.length > 0 && column(t, i).length * 2 > filled.length;
  });
}

function quantile(sorted: number[], p: number): number {
  const pos = (sorted.length - 1) * p;
  const lo = Math.floor(pos), hi = Math.ceil(pos);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
}

/** Mean, median, quartiles and outliers (Tukey's fences: beyond 1.5 times the IQR). */
export function summarise(values: number[]): Summary | null {
  if (values.length === 0) return null;
  const s = [...values].sort((a, b) => a - b);
  const q1 = quantile(s, 0.25), q3 = quantile(s, 0.75), iqr = q3 - q1;
  const low = q1 - 1.5 * iqr, high = q3 + 1.5 * iqr;
  return {
    n: s.length,
    mean: s.reduce((a, b) => a + b, 0) / s.length,
    median: quantile(s, 0.5),
    min: s[0], max: s[s.length - 1], q1, q3, low, high,
    outliers: s.filter((v) => v < low || v > high),
  };
}

/** The values with the outliers taken out (needs at least four values to judge). */
export function withoutOutliers(values: number[]): number[] {
  const sum = summarise(values);
  if (!sum || values.length < 4) return values;
  return values.filter((v) => v >= sum.low && v <= sum.high);
}

/** How many rows have each value in a column (for a bar chart of a word column). */
export function counts(t: Table, index: number): { value: string; n: number }[] {
  const m = new Map<string, number>();
  for (const r of t.rows) {
    const v = (r[index] ?? "").trim();
    if (v) m.set(v, (m.get(v) ?? 0) + 1);
  }
  return [...m].map(([value, n]) => ({ value, n })).sort((a, b) => b.n - a.n || a.value.localeCompare(b.value));
}

/** Rounded for display: at most two decimals, no trailing zeros. */
export function round2(v: number): number {
  return Math.round(v * 100) / 100;
}

// Practice tables, made up for learning and labelled so on screen. Each has one value far from
// the rest, so the class can find it and argue whether it is a mistake or real.
export const PRACTICE: Record<"en" | "ar", { key: string; text: string }[]> = {
  en: [
    { key: "sleep", text: "Name,Hours of sleep,Favourite fruit\nA,9,Dates\nB,8.5,Mango\nC,10,Dates\nD,9,Banana\nE,3,Mango\nF,9.5,Dates\nG,8,Apple\nH,9,Mango" },
    { key: "plants", text: "Pot,Water (ml a day),Height after 2 weeks (cm)\n1,0,2\n2,50,6\n3,100,9\n4,150,11\n5,200,12\n6,250,95" },
  ],
  ar: [
    { key: "sleep", text: "الاسم،ساعات النوم،الفاكهة المفضلة\nأ،٩،تمر\nب،٨٫٥،مانجو\nج،١٠،تمر\nد،٩،موز\nه،٣،مانجو\nو،٩٫٥،تمر\nز،٨،تفاح\nح،٩،مانجو" },
    { key: "plants", text: "الأصيص،الماء (مل يوميًا)،الطول بعد أسبوعين (سم)\n١،٠،٢\n٢،٥٠،٦\n٣،١٠٠،٩\n٤،١٥٠،١١\n٥،٢٠٠،١٢\n٦،٢٥٠،٩٥" },
  ],
};
