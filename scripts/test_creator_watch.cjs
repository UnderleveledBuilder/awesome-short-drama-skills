// Offline Chromium acceptance for the watch route. Run after scripts/build_site.py.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const { chromium } = require("playwright");
const dist = process.env.WATCH_DIST || path.resolve(__dirname, "../web/dist");
const origin = "https://watch.test";
const slug = "/watch/rehearsal/";
const film = "#film video";

test("play a film cut, copy its actual prompt and download its timeline", async t => {
  const browser = await chromium.launch();
  t.after(() => browser.close());
  const page = await browser.newPage({viewport: {width: 390, height: 844}});
  page.setDefaultTimeout(6500);
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "clipboard", {
      configurable: true, value: {writeText: async value => { window.copiedText = value; }}
    });
  });
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.route("**/*", route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) return route.abort();
    const file = url.pathname + (url.pathname.endsWith("/") ? "index.html" : "");
    return route.fulfill({path: path.join(dist, file)});
  });

  for (const locale of ["", "/en", "/ja", "/ko", "/pt-br", "/de"]) {
    await page.goto(origin + locale + slug);
    await page.evaluate(() => document.fonts.ready);
    const box = await page.locator(film).boundingBox();
    assert.ok(box.height > 150 && box.y + box.height <= 844, locale);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), locale);
    const ld = await page.locator('script[type="application/ld+json"]').evaluateAll(nodes =>
      nodes.map(node => JSON.parse(node.textContent)).find(data => data["@type"] === "VideoObject"));
    assert.equal(ld.duration, "PT15S");
    assert.equal(ld.inLanguage, "zh-CN");
    assert.equal(ld.thumbnailUrl, await page.locator('meta[property="og:image"]').getAttribute("content"));
    assert.equal(new URL(ld.url).pathname, locale + slug);
    assert.equal(new URL(ld.contentUrl).pathname, await page.locator(film).getAttribute("src"));
    assert.equal(new URL(ld.thumbnailUrl).pathname, await page.locator(film).getAttribute("poster"));
    assert.equal(ld.hasPart, undefined);
    assert.equal(await page.locator(film + " track").count(), 5);
    assert.deepEqual(await page.locator("#cuts a").evaluateAll(as => as.map(a => a.getAttribute("href"))),
      [0, 3, 5, 9, 12].map(s => locale + slug + "?t=" + s));
    assert.equal(await page.locator(".cut-row a[download]").count(), 15);
  }
  await page.goto(origin + slug + "?t=999");
  assert.equal(await page.locator(film).evaluate(v => v.currentTime), 0);
  await page.goto(origin + slug + "?t=9");
  await page.waitForFunction(() => {
    const v = document.querySelector("#film video");
    return Math.abs(v.currentTime - 9) < .05 && v.readyState >= 2;
  });
  await page.locator('#cuts a[data-seek="5"]').click();
  await page.waitForFunction(() => {
    const v = document.querySelector("#film video");
    return v.currentTime >= 5 && v.currentTime < 7 && !v.paused;
  });
  assert.equal(new URL(page.url()).search, "?t=5");

  await page.locator("#shot-3 summary").click();
  await page.locator("#shot-3 [data-copy-shot]").click();
  const actual = await fs.readFile(path.join(dist, "static/rehearsal-3.txt"), "utf8");
  assert.equal(await page.evaluate(() => window.copiedText), actual.split("\nVIDEO\n")[1].split("\n\n")[1].trim());
  const pending = page.waitForEvent("download");
  await page.locator("[data-cut-sheet]").click();
  const file = await pending;
  assert.ok(file.suggestedFilename().endsWith(".csv"));
  const csv = (await fs.readFile(await file.path(), "utf8")).trim().split(/\r?\n/);
  assert.equal(csv.length, 6);
  assert.ok(csv[5].endsWith(",12,15,rehearsal-5.mp4,1.5,5.5,24"));
  await page.locator('#compare [data-at="1.5"]').click();
  await page.waitForFunction(() => [...document.querySelectorAll("#compare video")].every(v =>
    Math.abs(v.currentTime - 1.5) < .05 && v.paused));
  assert.deepEqual(errors, []);
});
