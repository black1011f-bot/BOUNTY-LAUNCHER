import test from "node:test";
import assert from "node:assert/strict";
import { getNetworkRetryDelay, isRetryableNetworkError } from "../src/network-retry.js";

test("retries temporary HTTP responses but not permanent client errors", () => {
  for (const status of [408, 425, 429, 500, 502, 503, 504]) {
    assert.equal(isRetryableNetworkError({ status }), true, "status " + status);
  }
  for (const status of [400, 401, 403, 404, 422]) {
    assert.equal(isRetryableNetworkError({ status }), false, "status " + status);
  }
});

test("retries common transient network failures", () => {
  for (const message of ["fetch failed", "ECONNRESET", "ETIMEDOUT", "EAI_AGAIN", "UND_ERR_CONNECT_TIMEOUT", "socket hang up"]) {
    assert.equal(isRetryableNetworkError(new Error(message)), true, message);
  }
  assert.equal(isRetryableNetworkError(new Error("invalid file format")), false);
});

test("uses a bounded exponential retry delay", () => {
  assert.equal(getNetworkRetryDelay(1), 1000);
  assert.equal(getNetworkRetryDelay(2), 2000);
  assert.equal(getNetworkRetryDelay(3), 4000);
  assert.equal(getNetworkRetryDelay(4), 8000);
  assert.equal(getNetworkRetryDelay(9), 8000);
});
