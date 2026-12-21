import test from "node:test";
import assert from "node:assert/strict";
import {
  buildCurseForgeFileListUrl,
  buildCurseForgeSearchUrl,
  getCurseForgeClassId,
  getCurseForgeDownloadHeaders,
  getCurseForgeLoaderType,
  mapCurseForgeSearchResult,
} from "../src/curseforge-catalog.js";

test("maps Minecraft catalog categories to CurseForge class IDs", () => {
  assert.equal(getCurseForgeClassId("mod"), 6);
  assert.equal(getCurseForgeClassId("modpack"), 4471);
  assert.equal(getCurseForgeClassId("resourcepack"), 12);
  assert.equal(getCurseForgeClassId("shader"), 6552);
});

test("builds a correctly filtered CurseForge search URL", () => {
  const url = new URL(buildCurseForgeSearchUrl({
    query: "Sodium",
    projectType: "mod",
    gameVersion: "1.20.1",
    modLoaderType: 4,
    pageSize: 100,
  }));
  assert.equal(url.searchParams.get("gameId"), "432");
  assert.equal(url.searchParams.get("classId"), "6");
  assert.equal(url.searchParams.get("searchFilter"), "Sodium");
  assert.equal(url.searchParams.get("gameVersion"), "1.20.1");
  assert.equal(url.searchParams.get("modLoaderType"), "4");
  assert.equal(url.searchParams.get("pageSize"), "50");
});

test("builds file-list URLs and maps CurseForge search results", () => {
  const url = new URL(buildCurseForgeFileListUrl(12345, { gameVersion: "1.20.1", modLoaderType: 4 }));
  assert.equal(url.pathname, "/v1/mods/12345/files");
  assert.equal(url.searchParams.get("gameVersion"), "1.20.1");
  assert.equal(url.searchParams.get("modLoaderType"), "4");

  const item = mapCurseForgeSearchResult({
    id: 12345, name: "Example Mod", slug: "example-mod", summary: "Description",
    downloadCount: 123, logo: { url: "https://example.com/icon.png" },
    authors: [{ name: "Author" }], categories: [{ name: "Technology" }],
    links: { websiteUrl: "https://www.curseforge.com/minecraft/mc-mods/example-mod" },
  }, "mod");
  assert.equal(item.id, "12345");
  assert.equal(item.source, "curseforge");
  assert.equal(item.title, "Example Mod");
  assert.equal(item.author, "Author");
  assert.deepEqual(item.categories, ["Technology"]);
});

test("sends a CurseForge download key only to HTTPS forgecdn hosts", () => {
  assert.deepEqual(getCurseForgeDownloadHeaders("https://edge.forgecdn.net/files/a.jar", "secret"), { "x-api-key": "secret" });
  assert.deepEqual(getCurseForgeDownloadHeaders("https://example.com/file.jar", "secret"), {});
  assert.deepEqual(getCurseForgeDownloadHeaders("http://edge.forgecdn.net/files/a.jar", "secret"), {});
  assert.deepEqual(getCurseForgeDownloadHeaders("https://edge.forgecdn.net/files/a.jar", ""), {});
});

test("maps the current launcher loader to CurseForge's enum", () => {
  assert.equal(getCurseForgeLoaderType("fabric"), 4);
  assert.equal(getCurseForgeLoaderType("forge"), 1);
  assert.equal(getCurseForgeLoaderType("vanilla"), undefined);
});
