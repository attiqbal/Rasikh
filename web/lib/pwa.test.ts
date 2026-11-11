// Run with `npm test`.
import assert from "node:assert/strict";
import { test } from "node:test";
import { platformOf } from "./pwa.ts";

const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1";
const IPAD_AS_MAC = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15";
const INSTAGRAM = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 Instagram 350.0.0";
const ANDROID = "Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36";
const WINDOWS = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36";

test("install steps follow the device", () => {
  assert.equal(platformOf(IPHONE), "ios");
  assert.equal(platformOf(IPAD_AS_MAC, 5), "ios"); // iPadOS says Mac but has touch
  assert.equal(platformOf(IPAD_AS_MAC, 0), "desktop"); // a real Mac
  assert.equal(platformOf(INSTAGRAM), "ios-inapp");
  assert.equal(platformOf(ANDROID), "android");
  assert.equal(platformOf(WINDOWS), "desktop");
});
