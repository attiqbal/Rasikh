import assert from "node:assert/strict";
import { test } from "node:test";
// @ts-expect-error plain JavaScript config without types
import config from "../next.config.mjs";

test("our own pages may use the camera and microphone, and nobody else's may", async () => {
  const [all] = await config.headers();
  const policy = all.headers.find((h: { key: string }) => h.key === "Permissions-Policy").value;
  assert.match(policy, /camera=\(self\)/); // QR class sign-in
  assert.match(policy, /microphone=\(self\)/); // voice notes and reading aloud
  assert.match(policy, /geolocation=\(\)/);
});
