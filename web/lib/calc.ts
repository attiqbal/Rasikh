// Examutor's own calculator engine: the backup used when the Desmos calculator is not available
// (no key set, the script will not load, or Desmos is down). It runs fully in the browser with no
// outside service. It reads the kind of lines a student types into Desmos on the SAT:
//   2^10/4        -> a number
//   y = 2x + 3    -> a line to graph (also "2x + 3" on its own, or f(x) = ...)
//   x^2 + y^2 = 25, y < 2x + 1  -> any equation or inequality in x and y
//   f(x) = x^2 - 4, then f(3)   -> your own functions and numbers (a = 5)
// Pure code with no DOM, so node's test runner can check it (calc.test.ts).

export type AngleMode = "rad" | "deg";

type Node =
  | { k: "num"; v: number }
  | { k: "id"; name: string }
  | { k: "call"; name: string; args: Node[] }
  | { k: "neg"; a: Node }
  | { k: "bin"; op: "+" | "-" | "*" | "/" | "^"; a: Node; b: Node }
  | { k: "fact"; a: Node };

export type Rel = "=" | "<" | ">" | "<=" | ">=";

const BUILTIN: Record<string, number> = {
  sin: 1, cos: 1, tan: 1, sec: 1, csc: 1, cot: 1, arcsin: 1, arccos: 1, arctan: 1,
  sqrt: 1, cbrt: 1, abs: 1, ln: 1, log: 1, exp: 1, floor: 1, ceil: 1, round: 1, sign: 1,
  min: 2, max: 2, nroot: 2,
};
const ALIASES: Record<string, string> = { asin: "arcsin", acos: "arccos", atan: "arctan" };
const CONSTS: Record<string, number> = { pi: Math.PI, e: Math.E };
// Longest first, so "arcsin" wins over "sin" and "pi" over "p".
const NAMES = [...Object.keys(BUILTIN), ...Object.keys(ALIASES), "pi"].sort((a, b) => b.length - a.length);

export class CalcError extends Error {
  constructor(message: string) { super(message); this.name = "CalcError"; }
}

/** Typed symbols a phone keyboard or the keypad may give us, turned into plain ones. */
export function normalise(src: string): string {
  return src
    .replace(/[−–—]/g, "-")
    .replace(/[×·⋅]/g, "*")
    .replace(/÷/g, "/")
    .replace(/π/g, "pi")
    .replace(/θ/g, "x")
    .replace(/√/g, "sqrt")
    .replace(/∛/g, "cbrt")
    .replace(/≤/g, "<=")
    .replace(/≥/g, ">=")
    .replace(/[²]/g, "^2")
    .replace(/[³]/g, "^3")
    .replace(/\*\*/g, "^");
}

type Tok = { t: "num"; v: number } | { t: "id"; v: string } | { t: "op"; v: string };

export function tokenize(src: string): Tok[] {
  const s = normalise(src);
  const out: Tok[] = [];
  let i = 0;
  while (i < s.length) {
    const c = s[i];
    if (/\s/.test(c)) { i++; continue; }
    if (/[0-9.]/.test(c)) {
      const m = /^(\d+\.?\d*|\.\d+)/.exec(s.slice(i));
      if (!m) throw new CalcError("Check the number");
      out.push({ t: "num", v: Number(m[0]) });
      i += m[0].length;
      continue;
    }
    if (/[a-zA-Z]/.test(c)) {
      // Split a run of letters into known names, else single letters: "2xsinx" -> 2 x sin x.
      let run = /^[a-zA-Z]+/.exec(s.slice(i))![0];
      i += run.length;
      while (run) {
        const name = NAMES.find((n) => run.toLowerCase().startsWith(n));
        const take = name ? name.length : 1;
        const word = name ? (ALIASES[name] ?? name) : run[0];
        out.push({ t: "id", v: word });
        run = run.slice(take);
      }
      continue;
    }
    const two = s.slice(i, i + 2);
    if (two === "<=" || two === ">=") { out.push({ t: "op", v: two }); i += 2; continue; }
    if ("+-*/^()|,!=<>[]".includes(c)) {
      out.push({ t: "op", v: c === "[" ? "(" : c === "]" ? ")" : c });
      i++;
      continue;
    }
    throw new CalcError(`"${c}" is not something the calculator knows`);
  }
  return out;
}

class Parser {
  private i = 0;
  private absDepth = 0;
  private toks: Tok[];
  constructor(toks: Tok[]) { this.toks = toks; }
  peek(): Tok | undefined { return this.toks[this.i]; }
  isOp(v: string): boolean { const t = this.peek(); return !!t && t.t === "op" && t.v === v; }
  eat(v: string) {
    if (!this.isOp(v)) throw new CalcError(v === ")" ? "A bracket is not closed" : `Expected ${v}`);
    this.i++;
  }
  done(): boolean { return this.i >= this.toks.length; }

  expr(): Node {
    let a = this.term();
    while (this.isOp("+") || this.isOp("-")) {
      const op = (this.toks[this.i++] as Tok).v as "+" | "-";
      a = { k: "bin", op, a, b: this.term() };
    }
    return a;
  }
  // Starts a factor without an operator in between: 2x, 3(x+1), (x-1)(x+1), 2pi, x sin x.
  private startsFactor(): boolean {
    const t = this.peek();
    if (!t) return false;
    if (t.t !== "op") return true;
    if (t.v === "(") return true;
    if (t.v === "|") return this.absDepth === 0;
    return false;
  }
  term(): Node {
    let a = this.unary();
    for (;;) {
      if (this.isOp("*") || this.isOp("/")) {
        const op = (this.toks[this.i++] as Tok).v as "*" | "/";
        a = { k: "bin", op, a, b: this.unary() };
      } else if (this.startsFactor()) {
        a = { k: "bin", op: "*", a, b: this.power() };
      } else return a;
    }
  }
  unary(): Node {
    if (this.isOp("-")) { this.i++; return { k: "neg", a: this.unary() }; }
    if (this.isOp("+")) { this.i++; return this.unary(); }
    return this.power();
  }
  power(): Node {
    const base = this.postfix();
    if (this.isOp("^")) { this.i++; return { k: "bin", op: "^", a: base, b: this.unary() }; }
    return base;
  }
  postfix(): Node {
    let a = this.primary();
    while (this.isOp("!")) { this.i++; a = { k: "fact", a }; }
    return a;
  }
  primary(): Node {
    const t = this.peek();
    if (!t) throw new CalcError("Something is missing at the end");
    if (t.t === "num") { this.i++; return { k: "num", v: t.v }; }
    if (t.t === "id") {
      this.i++;
      const name = t.v;
      if (name in BUILTIN) {
        if (this.isOp("(")) return { k: "call", name, args: this.args() };
        // "sin x", "sqrt 2x", "ln 5": the argument runs to the next + or -.
        if (this.isOp("^")) throw new CalcError(`Write ${name}(x)^2 rather than ${name}^2(x)`);
        return { k: "call", name, args: [this.implicitRun()] };
      }
      if (/^[a-zA-Z]$/.test(name) && this.isOp("(")) {
        // f(3) if f is your function, otherwise a times (3); decided once we know the definitions.
        const save = this.i;
        const args = this.args();
        if (args.length === 1) return { k: "call", name, args };
        this.i = save;
      }
      return { k: "id", name };
    }
    if (t.v === "(") {
      this.i++;
      const e = this.expr();
      this.eat(")");
      return e;
    }
    if (t.v === "|") {
      this.i++;
      this.absDepth++;
      const e = this.expr();
      this.absDepth--;
      this.eat("|");
      return { k: "call", name: "abs", args: [e] };
    }
    throw new CalcError(t.v === ")" ? "There is a ) without a (" : `Something is missing before ${t.v}`);
  }
  private implicitRun(): Node {
    let a = this.power();
    while (this.startsFactor() && !(this.peek()?.t === "id" && (this.peek() as Tok).v in BUILTIN)) {
      a = { k: "bin", op: "*", a, b: this.power() };
    }
    return a;
  }
  private args(): Node[] {
    this.eat("(");
    const saved = this.absDepth;
    this.absDepth = 0;
    const out = [this.expr()];
    while (this.isOp(",")) { this.i++; out.push(this.expr()); }
    this.absDepth = saved;
    this.eat(")");
    return out;
  }
}

function parseExpr(toks: Tok[]): Node {
  if (!toks.length) throw new CalcError("Empty");
  const p = new Parser(toks);
  const n = p.expr();
  if (!p.done()) {
    const t = p.peek()!;
    throw new CalcError(t.t === "op" && t.v === ")" ? "There is a ) without a (" : "Check this line");
  }
  return n;
}

export type Line =
  | { kind: "empty" }
  | { kind: "error"; message: string }
  | { kind: "funcdef"; name: string; param: string; body: Node }
  | { kind: "constdef"; name: string; body: Node }
  | { kind: "expr"; body: Node }
  | { kind: "relation"; rel: Rel; lhs: Node; rhs: Node };

/** Reads one typed line into its parts (no numbers worked out yet). */
export function parseLine(src: string): Line {
  try {
    const toks = tokenize(src);
    if (!toks.length) return { kind: "empty" };
    const relAt = toks.findIndex((t) => t.t === "op" && ["=", "<", ">", "<=", ">="].includes(t.v));
    if (relAt < 0) return { kind: "expr", body: parseExpr(toks) };
    const rel = toks[relAt].v as Rel;
    const left = toks.slice(0, relAt);
    const right = toks.slice(relAt + 1);
    if (right.some((t) => t.t === "op" && ["=", "<", ">", "<=", ">="].includes(t.v))) {
      throw new CalcError("Use one = or < per line");
    }
    if (!left.length) throw new CalcError("Something is missing before " + rel);
    if (!right.length) throw new CalcError("Something is missing after " + rel);
    const rhs = parseExpr(right);
    if (rel === "=") {
      // f(x) = ...   (any one letter for the name and the input, except y)
      if (left.length === 4 && left[0].t === "id" && left[2].t === "id" &&
          left[1].t === "op" && left[1].v === "(" && left[3].t === "op" && left[3].v === ")" &&
          /^[a-wzA-Z]$/.test(left[0].v) && /^[a-zA-Z]$/.test(left[2].v) && left[2].v !== "y") {
        return { kind: "funcdef", name: left[0].v, param: left[2].v, body: rhs };
      }
      // a = ...      (one letter that is not x or y)
      if (left.length === 1 && left[0].t === "id" && /^[a-wzA-Z]$/.test(left[0].v) && !(left[0].v in CONSTS)) {
        return { kind: "constdef", name: left[0].v, body: rhs };
      }
    }
    return { kind: "relation", rel, lhs: parseExpr(left), rhs };
  } catch (e) {
    return { kind: "error", message: e instanceof CalcError ? e.message : "Check this line" };
  }
}

type Vars = Record<string, number>;
export type Fn = (v: Vars) => number;

export type Scope = {
  angle: AngleMode;
  consts: Map<string, Node>;
  funcs: Map<string, { param: string; body: Node }>;
};

function factorial(n: number): number {
  if (n < 0 || !Number.isInteger(n)) return NaN;
  if (n > 170) return Infinity;
  let r = 1;
  for (let i = 2; i <= n; i++) r *= i;
  return r;
}

const EPS = 1e-12;
function trig(name: string, x: number): number {
  switch (name) {
    case "sin": return Math.sin(x);
    case "cos": return Math.cos(x);
    case "tan": return Math.abs(Math.cos(x)) < EPS ? NaN : Math.tan(x);
    case "sec": return 1 / Math.cos(x);
    case "csc": return 1 / Math.sin(x);
    default: return Math.cos(x) / Math.sin(x);
  }
}
function clean(v: number): number {
  // sin(pi) should read 0, not 1.2e-16.
  return Math.abs(v) < 1e-14 ? 0 : v;
}

class Compiler {
  private constCache = new Map<string, number>();
  private constStack = new Set<string>();
  private scope: Scope;
  private bound: Set<string>;
  constructor(scope: Scope, bound: Set<string>) { this.scope = scope; this.bound = bound; }

  constValue(name: string): number {
    if (this.constCache.has(name)) return this.constCache.get(name)!;
    if (this.constStack.has(name)) throw new CalcError(`${name} is defined using itself`);
    const body = this.scope.consts.get(name)!;
    this.constStack.add(name);
    const fn = new Compiler(this.scope, new Set()).withShared(this).compile(body, 0);
    this.constStack.delete(name);
    const v = fn({});
    this.constCache.set(name, v);
    return v;
  }
  withShared(other: Compiler): Compiler {
    this.constCache = other.constCache;
    this.constStack = other.constStack;
    return this;
  }

  compile(n: Node, depth: number): Fn {
    if (depth > 30) throw new CalcError("A function calls itself");
    switch (n.k) {
      case "num": { const v = n.v; return () => v; }
      case "neg": { const a = this.compile(n.a, depth); return (v) => -a(v); }
      case "fact": { const a = this.compile(n.a, depth); return (v) => factorial(a(v)); }
      case "bin": {
        const a = this.compile(n.a, depth);
        const b = this.compile(n.b, depth);
        switch (n.op) {
          case "+": return (v) => a(v) + b(v);
          case "-": return (v) => a(v) - b(v);
          case "*": return (v) => a(v) * b(v);
          case "/": return (v) => a(v) / b(v);
          case "^": return (v) => pow(a(v), b(v));
        }
      }
      // falls through: every operator returns above
      case "id": {
        const name = n.name;
        if (this.bound.has(name)) return (v) => v[name];
        if (this.scope.consts.has(name)) { const c = this.constValue(name); return () => c; }
        if (name in CONSTS) { const c = CONSTS[name]; return () => c; }
        if (name in BUILTIN) throw new CalcError(`${name} needs brackets, like ${name}(x)`);
        throw new CalcError(`Define ${name} first, for example ${name} = 2`);
      }
      case "call": {
        const user = this.scope.funcs.get(n.name);
        if (user) {
          const arg = this.compile(n.args[0], depth);
          const inner = new Compiler(this.scope, new Set([...this.bound, user.param])).withShared(this);
          const body = inner.compile(user.body, depth + 1);
          const p = user.param;
          return (v) => body({ ...v, [p]: arg(v) });
        }
        if (n.name in BUILTIN) return this.builtin(n.name, n.args.map((a) => this.compile(a, depth)));
        // A single letter that is not a function: k(x + 1) means k times (x + 1).
        return this.compile({ k: "bin", op: "*", a: { k: "id", name: n.name }, b: n.args[0] }, depth);
      }
    }
  }

  private builtin(name: string, args: Fn[]): Fn {
    const need = BUILTIN[name];
    if (name === "log" && args.length === 2) {
      // log(x, b): log of x in base b
      const [x, b] = args;
      return (v) => Math.log(x(v)) / Math.log(b(v));
    }
    if (args.length !== need) throw new CalcError(`${name} takes ${need} input${need > 1 ? "s" : ""}`);
    const [a, b] = args;
    const deg = this.scope.angle === "deg";
    const toRad = deg ? Math.PI / 180 : 1;
    const fromRad = deg ? 180 / Math.PI : 1;
    switch (name) {
      case "sin": case "cos": case "tan": case "sec": case "csc": case "cot":
        return (v) => clean(trig(name, a(v) * toRad));
      case "arcsin": return (v) => Math.asin(a(v)) * fromRad;
      case "arccos": return (v) => Math.acos(a(v)) * fromRad;
      case "arctan": return (v) => Math.atan(a(v)) * fromRad;
      case "sqrt": return (v) => Math.sqrt(a(v));
      case "cbrt": return (v) => Math.cbrt(a(v));
      case "nroot": return (v) => nthRoot(a(v), b(v));
      case "abs": return (v) => Math.abs(a(v));
      case "ln": return (v) => Math.log(a(v));
      case "log": return (v) => Math.log10(a(v));
      case "exp": return (v) => Math.exp(a(v));
      case "floor": return (v) => Math.floor(a(v));
      case "ceil": return (v) => Math.ceil(a(v));
      case "round": return (v) => Math.round(a(v));
      case "sign": return (v) => Math.sign(a(v));
      case "min": return (v) => Math.min(a(v), b(v));
      default: return (v) => Math.max(a(v), b(v));
    }
  }
}

function nthRoot(x: number, n: number): number {
  if (x < 0 && Number.isInteger(n) && Math.abs(n) % 2 === 1) return -Math.pow(-x, 1 / n);
  return Math.pow(x, 1 / n);
}
// (-8)^(1/3) is -2 on a calculator, not NaN.
function pow(a: number, b: number): number {
  if (a >= 0 || Number.isInteger(b)) return Math.pow(a, b);
  const r = toFraction(b, 99);
  if (r && r.d % 2 === 1) {
    const m = Math.pow(-a, b);
    return r.n % 2 === 0 ? m : -m;
  }
  return NaN;
}

function uses(n: Node, name: string, scope: Scope, seen = new Set<string>()): boolean {
  switch (n.k) {
    case "num": return false;
    case "id":
      if (n.name === name) return true;
      if (scope.consts.has(n.name) && !seen.has(n.name)) {
        seen.add(n.name);
        return uses(scope.consts.get(n.name)!, name, scope, seen);
      }
      return false;
    case "neg": case "fact": return uses(n.a, name, scope, seen);
    case "bin": return uses(n.a, name, scope, seen) || uses(n.b, name, scope, seen);
    case "call": {
      if (n.args.some((a) => uses(a, name, scope, seen))) return true;
      const f = scope.funcs.get(n.name);
      if (f && f.param !== name && !seen.has("f:" + n.name)) {
        seen.add("f:" + n.name);
        return uses(f.body, name, scope, seen);
      }
      // k(x) where k is a number: the letter k counts as used.
      return !f && !(n.name in BUILTIN) && n.name === name;
    }
  }
}

const isY = (n: Node) => n.k === "id" && n.name === "y";

export type Result =
  | { kind: "empty" }
  | { kind: "error"; message: string }
  | { kind: "value"; value: number; name?: string }
  | { kind: "truth"; value: boolean }
  // y = f(x), or y < f(x) etc. `shade` says which side of the curve is filled.
  | { kind: "graph"; f: (x: number) => number; rel: Rel; label: string }
  // Any other equation/inequality in x and y: F(x, y) compared with 0.
  | { kind: "implicit"; F: (x: number, y: number) => number; rel: Rel };

/** Works out every line together, so later lines can use names defined anywhere in the list. */
export function evaluateAll(sources: string[], angle: AngleMode = "rad"): Result[] {
  const lines = sources.map(parseLine);
  const scope: Scope = { angle, consts: new Map(), funcs: new Map() };
  const seen = new Set<string>();
  const dupes = new Set<string>();
  lines.forEach((l) => {
    if (l.kind !== "funcdef" && l.kind !== "constdef") return;
    if (seen.has(l.name)) dupes.add(l.name);
    seen.add(l.name);
    if (l.kind === "funcdef") scope.funcs.set(l.name, { param: l.param, body: l.body });
    else scope.consts.set(l.name, l.body);
  });
  const shared = new Compiler(scope, new Set());

  return lines.map((l): Result => {
    try {
      if (l.kind === "empty" || l.kind === "error") return l;
      if ((l.kind === "funcdef" || l.kind === "constdef") && dupes.has(l.name)) {
        return { kind: "error", message: `${l.name} is defined more than once` };
      }
      const xy = new Compiler(scope, new Set(["x", "y"])).withShared(shared);
      if (l.kind === "funcdef") {
        const body = new Compiler(scope, new Set([l.param])).withShared(shared).compile(l.body, 0);
        const p = l.param;
        if (uses(l.body, "y", scope)) return { kind: "error", message: "Use only " + p + " on the right" };
        return { kind: "graph", f: (x) => body({ [p]: x }), rel: "=", label: `${l.name}(${p})` };
      }
      if (l.kind === "constdef") {
        if (uses(l.body, "x", scope) || uses(l.body, "y", scope)) {
          // "a = x + 1" is a graph of a vertical/other relation, as on Desmos.
          return { kind: "error", message: `${l.name} must be a number here` };
        }
        return { kind: "value", value: shared.constValue(l.name), name: l.name };
      }
      if (l.kind === "expr") {
        const f = xy.compile(l.body, 0);
        if (uses(l.body, "y", scope)) return { kind: "error", message: "Add y = or = 0 to graph this" };
        if (uses(l.body, "x", scope)) return { kind: "graph", f: (x) => f({ x, y: 0 }), rel: "=", label: "y" };
        return { kind: "value", value: f({}) };
      }
      // relation
      const L = xy.compile(l.lhs, 0);
      const R = xy.compile(l.rhs, 0);
      const anyX = uses(l.lhs, "x", scope) || uses(l.rhs, "x", scope);
      const anyY = uses(l.lhs, "y", scope) || uses(l.rhs, "y", scope);
      if (!anyX && !anyY) {
        const a = L({}), b = R({});
        const eq = Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(a), Math.abs(b));
        const truth = l.rel === "=" ? eq : l.rel === "<" ? a < b && !eq : l.rel === ">" ? a > b && !eq
          : l.rel === "<=" ? a < b || eq : a > b || eq;
        return { kind: "truth", value: truth };
      }
      if (isY(l.lhs) && !uses(l.rhs, "y", scope)) {
        return { kind: "graph", f: (x) => R({ x, y: 0 }), rel: l.rel, label: "y" };
      }
      if (isY(l.rhs) && !uses(l.lhs, "y", scope)) {
        const flip: Record<Rel, Rel> = { "=": "=", "<": ">", ">": "<", "<=": ">=", ">=": "<=" };
        return { kind: "graph", f: (x) => L({ x, y: 0 }), rel: flip[l.rel], label: "y" };
      }
      return { kind: "implicit", F: (x, y) => L({ x, y }) - R({ x, y }), rel: l.rel };
    } catch (e) {
      return { kind: "error", message: e instanceof CalcError ? e.message : "Check this line" };
    }
  });
}

/** A single answer, for quick checks: calculate("2^10") === 1024. */
export function calculate(src: string, angle: AngleMode = "rad"): number {
  const [r] = evaluateAll([src], angle);
  if (r.kind === "value") return r.value;
  if (r.kind === "error") throw new CalcError(r.message);
  throw new CalcError("Not a single number");
}

/** Up to 10 significant figures, no trailing zeros, no "1e-16" noise. */
export function formatNumber(v: number, sig = 10): string {
  if (Number.isNaN(v)) return "undefined";
  if (!Number.isFinite(v)) return "undefined"; // 1/0 and overflow: an SAT calculator says so, not "infinity"
  if (Math.abs(v) < 1e-12) return "0";
  const a = Math.abs(v);
  let s: string;
  if (a >= 1e12 || a < 1e-6) {
    const [m, ex] = v.toExponential(sig - 1).split("e");
    s = `${m.replace(/\.?0+$/, "")}×10^${Number(ex)}`;
  } else {
    s = Number(v.toPrecision(sig)).toString();
  }
  return s.replace(/^-/, "−");
}

/** The fraction a decimal stands for, when it is a tidy one: 0.375 -> 3/8. */
export function toFraction(v: number, maxDen = 10000): { n: number; d: number } | null {
  if (!Number.isFinite(v) || Number.isInteger(v)) return null;
  let h1 = 1, h0 = 0, k1 = 0, k0 = 1, x = v;
  for (let i = 0; i < 40; i++) {
    const a = Math.floor(x);
    const h2 = a * h1 + h0, k2 = a * k1 + k0;
    if (k2 > maxDen) break;
    [h0, h1, k0, k1] = [h1, h2, k1, k2];
    if (Math.abs(h1 / k1 - v) < 1e-12 * Math.max(1, Math.abs(v))) return k1 === 1 ? null : { n: h1, d: k1 };
    const frac = x - a;
    if (frac < 1e-15) break;
    x = 1 / frac;
  }
  return null;
}

export type Point = { x: number; y: number; kind: "zero" | "max" | "min" | "y-intercept" | "intersection" };

const finite = (v: number) => Number.isFinite(v);

function bisect(g: (x: number) => number, a: number, b: number): number | null {
  let fa = g(a);
  let fb = g(b);
  if (fa === 0) return a;
  if (fb === 0) return b;
  if (!finite(fa) || !finite(fb) || fa * fb > 0) return null;
  for (let i = 0; i < 80; i++) {
    const m = (a + b) / 2;
    const fm = g(m);
    if (!finite(fm)) return null;
    if (fm === 0) return m;
    if (fa * fm < 0) { b = m; fb = fm; } else { a = m; fa = fm; }
  }
  return (a + b) / 2;
}

function snap(v: number, span: number): number {
  // 2.9999999997 -> 3 when we are drawing at this zoom.
  const r = Math.round(v);
  if (Math.abs(v - r) < 1e-7 * Math.max(1, span)) return r;
  const r2 = Math.round(v * 1e6) / 1e6;
  return Math.abs(v - r2) < 1e-9 ? r2 : v;
}

/** x-values in [a, b] where g changes sign and is continuous (no jump across an asymptote). */
export function zerosOf(g: (x: number) => number, a: number, b: number, steps = 600): number[] {
  const out: number[] = [];
  const h = (b - a) / steps;
  let x0 = a, y0 = g(a);
  for (let i = 1; i <= steps; i++) {
    const x1 = a + i * h;
    const y1 = g(x1);
    if (finite(y0) && finite(y1)) {
      if (y0 === 0) out.push(x0);
      else if (y0 * y1 < 0) {
        const r = bisect(g, x0, x1);
        // A real zero, not a jump from +big to -big (like tan or 1/x).
        if (r !== null && Math.abs(g(r)) < 1e-6 * Math.max(1, Math.abs(y0), Math.abs(y1))) out.push(r);
      } else if (i > 1) {
        // Touching zero without crossing (like (x-2)^2): find the smallest |g| nearby.
        const xm = x0 - h;
        const ym = g(xm);
        if (finite(ym) && Math.abs(y0) < Math.abs(ym) && Math.abs(y0) < Math.abs(y1) && Math.sign(ym) === Math.sign(y1)) {
          const t = golden((x) => Math.abs(g(x)), xm, x1);
          if (Math.abs(g(t)) < 1e-9 * Math.max(1, Math.abs(ym))) out.push(t);
        }
      }
    }
    x0 = x1;
    y0 = y1;
  }
  return dedupe(out.map((x) => snap(x, b - a)), (b - a) / steps);
}

function golden(g: (x: number) => number, a: number, b: number): number {
  const r = (Math.sqrt(5) - 1) / 2;
  let c = b - r * (b - a), d = a + r * (b - a);
  for (let i = 0; i < 100; i++) {
    if (g(c) < g(d)) b = d; else a = c;
    c = b - r * (b - a);
    d = a + r * (b - a);
  }
  return (a + b) / 2;
}

function dedupe(xs: number[], tol: number): number[] {
  const out: number[] = [];
  for (const x of xs.sort((p, q) => p - q)) if (!out.length || Math.abs(x - out[out.length - 1]) > tol) out.push(x);
  return out;
}

/** Highest and lowest turning points of f in [a, b]. */
export function extremaOf(f: (x: number) => number, a: number, b: number, steps = 600): Point[] {
  const out: Point[] = [];
  const h = (b - a) / steps;
  const ys: number[] = [];
  for (let i = 0; i <= steps; i++) ys.push(f(a + i * h));
  for (let i = 1; i < steps; i++) {
    const [p, c, n] = [ys[i - 1], ys[i], ys[i + 1]];
    if (![p, c, n].every(finite)) continue;
    const isMax = c > p && c >= n;
    const isMin = c < p && c <= n;
    if (!isMax && !isMin) continue;
    const lo = a + (i - 1) * h, hi = a + (i + 1) * h;
    const x = snap(golden(isMax ? (t) => -f(t) : f, lo, hi), b - a);
    const y = f(x);
    // Skip flat stretches and the spike next to an asymptote.
    if (!finite(y) || Math.abs(y - p) < 1e-12) continue;
    if (Math.abs(y) > 1e6 * Math.max(1, Math.abs(p), Math.abs(n))) continue;
    out.push({ x, y, kind: isMax ? "max" : "min" });
  }
  return out;
}

/** The labelled points for one curve: where it crosses the axes and where it turns. */
export function keyPoints(f: (x: number) => number, a: number, b: number): Point[] {
  const pts: Point[] = zerosOf(f, a, b).map((x) => ({ x, y: 0, kind: "zero" as const }));
  const y0 = f(0);
  if (a <= 0 && b >= 0 && finite(y0)) pts.push({ x: 0, y: snapY(y0), kind: "y-intercept" });
  for (const p of extremaOf(f, a, b)) {
    const at = pts.findIndex((q) => Math.abs(q.x - p.x) < (b - a) / 1000 && Math.abs(q.y - p.y) < 1e-9);
    if (at < 0) pts.push({ ...p, y: snapY(p.y) });
    else if (pts[at].kind === "y-intercept") pts[at] = { ...p, y: snapY(p.y) }; // a turning point is the better label
  }
  return pts.slice(0, 40);
}

/** Where two curves meet. */
export function intersections(f: (x: number) => number, g: (x: number) => number, a: number, b: number): Point[] {
  return zerosOf((x) => f(x) - g(x), a, b)
    .map((x) => ({ x, y: snapY(f(x)), kind: "intersection" as const }))
    .filter((p) => finite(p.y))
    .slice(0, 20);
}

function snapY(y: number): number {
  const r = Math.round(y * 1e9) / 1e9;
  return Math.abs(r) < 1e-12 ? 0 : r;
}

/** "(2, −3)" with up to 4 decimals. */
export function formatPoint(p: { x: number; y: number }): string {
  const f = (v: number) => formatNumber(Number(v.toFixed(4)), 8);
  return `(${f(p.x)}, ${f(p.y)})`;
}

/** Tidy grid spacing for a span: 1, 2 or 5 times a power of ten, about 8 lines across. */
export function gridStep(span: number, lines = 8): number {
  const raw = span / lines;
  const p = Math.pow(10, Math.floor(Math.log10(raw)));
  const m = raw / p;
  return (m < 1.5 ? 1 : m < 3.5 ? 2 : m < 7.5 ? 5 : 10) * p;
}
