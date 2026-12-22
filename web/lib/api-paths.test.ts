import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

// The client adds /api/v1 to every path. A path that carries it too asks for /api/v1/api/v1/...,
// which is what kept the class AI switches, pupil hints and early warning from loading.
test("no address given to the API client repeats /api/v1", () => {
  const dir = import.meta.dirname;
  for (const f of readdirSync(dir).filter((n) => n.endsWith(".ts") && !n.endsWith(".test.ts"))) {
    const src = readFileSync(join(dir, f), "utf8");
    for (const [, name] of src.matchAll(/const (\w+) = "\/api\/v1[^"]*"/g)) {
      const used = new RegExp(`\\b(get|post|put|patch|del|api)(<[^(]*>)?\\([^)]*\\$\\{${name}\\}`).test(src);
      assert.ok(!used, `${f}: ${name} repeats /api/v1`);
    }
    assert.doesNotMatch(src, /\b(get|post|put|patch|del)(<[^(]*>)?\([`"]\/api\/v1/, f);
  }
});
