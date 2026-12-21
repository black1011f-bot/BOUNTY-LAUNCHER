import test from "node:test";
import assert from "node:assert/strict";
import { resolveJavaRuntimeTarget } from "../src/java-runtime-target.js";

test("uses Mojang component metadata", () => {
  assert.equal(resolveJavaRuntimeTarget({majorVersion:25,component:"java-runtime-epsilon"},"26.4.1"),"java-runtime-epsilon");
});
test("maps legacy runtime generations", () => {
  assert.equal(resolveJavaRuntimeTarget({majorVersion:8},"1.16.5"),"jre-legacy");
  assert.equal(resolveJavaRuntimeTarget({majorVersion:16},"1.17.1"),"java-runtime-alpha");
  assert.equal(resolveJavaRuntimeTarget({majorVersion:17},"1.18.2"),"java-runtime-beta");
  assert.equal(resolveJavaRuntimeTarget({majorVersion:17},"1.20.4"),"java-runtime-gamma");
  assert.equal(resolveJavaRuntimeTarget({majorVersion:21},"1.21.11"),"java-runtime-delta");
  assert.equal(resolveJavaRuntimeTarget({majorVersion:25},"26.4.1"),"java-runtime-epsilon");
});
test("rejects unknown component names", () => {
  assert.throws(()=>resolveJavaRuntimeTarget({majorVersion:25,component:"java-runtime-unknown"}),/неизвестный компонент Java/);
});
test("rejects unsupported incomplete metadata", () => {
  assert.throws(()=>resolveJavaRuntimeTarget({majorVersion:19},"1.19-custom"),/не удалось определить подходящую Java/);
});
