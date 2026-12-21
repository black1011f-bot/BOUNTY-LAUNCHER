import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const rendererPath = new URL("../src/renderer.js", import.meta.url);
const renderer = await readFile(rendererPath, "utf8");

test("version, loader and catalog filters iterate querySelectorAll results", () => {
  const requiredSelectors = [
    '$$("#version-filter button")',
    '$$("#version-loader-filter button")',
    '$$("#catalog-type-tabs button")',
  ];

  for (const selector of requiredSelectors) {
    assert.ok(
      renderer.includes("for (const item of " + selector + ")"),
      "Expected filter handler to iterate all buttons with " + selector,
    );
  }

  assert.doesNotMatch(
    renderer,
    /for\s*\(const item of \$\(["'][^"']+ button["']\)\)/,
    "A single-element querySelector helper must not be used as an iterable.",
  );
});
