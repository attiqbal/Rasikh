import assert from "node:assert/strict";
import { test } from "node:test";
import { arabicError, englishError } from "./server-errors.ts";

test("a server message is shown in Arabic, with its numbers kept", () => {
  assert.equal(arabicError("the note is empty", 422), "الملاحظة فارغة.");
  assert.equal(arabicError("a next step is at most 300 characters", 422), "الخطوة التالية 300 حرفًا على الأكثر.");
  assert.equal(arabicError("time for a break: practice again in 7 minutes", 422), "حان وقت الاستراحة. تدرّب مرة أخرى بعد 7 دقيقة.");
});

test("an unknown message is never shown in English on an Arabic page", () => {
  for (const s of [400, 401, 403, 404, 409, 413, 422, 429, 500]) {
    assert.doesNotMatch(arabicError("something nobody has translated", s), /[a-z]/i);
  }
});

test("no Arabic message is left with a gap to fill", () => {
  assert.doesNotMatch(arabicError("title is longer than 40 characters", 422), /[{}]/);
});

test("English messages read as sentences and codes are left alone", () => {
  assert.equal(englishError("the note is empty"), "The note is empty.");
  assert.equal(englishError("Enter an answer."), "Enter an answer.");
  assert.equal(englishError("pdf_too_large: at most 20 MB"), "pdf_too_large: at most 20 MB");
  assert.equal(englishError("already"), "already");
});
