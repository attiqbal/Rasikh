// B4: WebAuthn options travel as JSON with base64url bytes; these conversions must round-trip.
import { test } from "node:test";
import assert from "node:assert/strict";
import { creationOptions, fromB64u, requestOptions, toB64u } from "./passkeys.ts";

test("base64url round-trips without padding", () => {
  for (const n of [0, 1, 2, 3, 31, 32, 33]) {
    const bytes = new Uint8Array(n).map((_, i) => (i * 37 + 250) % 256);
    const s = toB64u(bytes);
    assert.ok(!/[+/=]/.test(s));
    assert.deepEqual(new Uint8Array(fromB64u(s)), bytes);
  }
});

test("options from the server become browser options", () => {
  const c = creationOptions({
    challenge: "AAEC", rp: { id: "localhost", name: "Rasikh" },
    user: { id: "BAUG", name: "t@a.qa", displayName: "t@a.qa" },
    pubKeyCredParams: [{ type: "public-key", alg: -7 }],
    excludeCredentials: [{ id: "BwgJ", type: "public-key" }],
    authenticatorSelection: { residentKey: "required", userVerification: "required" },
  });
  assert.deepEqual(new Uint8Array(c.challenge as ArrayBuffer), new Uint8Array([0, 1, 2]));
  assert.deepEqual(new Uint8Array(c.user.id as ArrayBuffer), new Uint8Array([4, 5, 6]));
  assert.deepEqual(new Uint8Array(c.excludeCredentials![0].id as ArrayBuffer), new Uint8Array([7, 8, 9]));
  const r = requestOptions({ challenge: "AAEC", rpId: "localhost", userVerification: "required" });
  assert.equal(r.allowCredentials, undefined);
  assert.equal(r.userVerification, "required");
});
