// B7 oral-check transcript helpers. Run with `npm test`.
import assert from "node:assert/strict";
import { test } from "node:test";
import { clock, pickRecordingType, transcriptEdited } from "./oral.ts";

test("asks the browser for Opus first and falls back to MP4", () => {
  assert.equal(pickRecordingType(() => true), "audio/webm;codecs=opus");
  assert.equal(pickRecordingType((m) => m === "audio/mp4"), "audio/mp4");
  assert.equal(pickRecordingType(() => false), null);
});

test("marks a transcript edited only when the words changed", () => {
  assert.equal(transcriptEdited(" the writer means patience ", "the writer means patience"), false);
  assert.equal(transcriptEdited("the writer means patience", "the writer means patience pays"), true);
});

test("shows the recording time as m:ss", () => {
  assert.equal(clock(0), "0:00");
  assert.equal(clock(75.9), "1:15");
});
