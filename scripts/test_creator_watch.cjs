// Offline Chromium checks. Stub the external player, never the chapter navigation.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const { chromium } = require("playwright");
const dist = process.env.WATCH_DIST || path.resolve(__dirname, "../web/dist");
const origin = "https://watch.test";
const slug = "/watch/foyege/";
const locales = ["", "/en", "/ja", "/ko", "/pt-br", "/de"];

test("legacy film bookmarks redirect permanently in their original language", async () => {
  const source = await fs.readFile(path.resolve(__dirname, "../functions/_middleware.js"), "utf8");
  const { onRequest } = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
  for (const lang of locales) {
    for (const suffix of ["", "/", "/index.html", "/?t=9"]) {
      const request = new Request(origin + lang + "/watch/rehearsal" + suffix);
      const response = await onRequest({ request, env: {} });
      assert.equal(response.status, 301);
      assert.equal(response.headers.get("Location"), origin + lang + slug);
    }
  }
});

test("article first, then eight optional sources matching creator, timestamp and localized guide", async t => {
  const browser = await chromium.launch();
  t.after(() => browser.close());
  const page = await browser.newPage({viewport: {width: 390, height: 844}});
  page.setDefaultTimeout(6500);
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  await page.route("**/*", route => {
    const url = new URL(route.request().url());
    if (url.hostname === "www.youtube-nocookie.com") return route.fulfill({body: "", contentType: "text/html"});
    if (url.origin !== origin) return route.abort();
    const file = url.pathname + (url.pathname.endsWith("/") ? "index.html" : "");
    return route.fulfill({path: path.join(dist, file)});
  });
  for (const locale of locales) {
    await page.goto(origin + locale + slug);
    await page.evaluate(() => document.fonts.ready);
    const frame = page.locator(".watch-view iframe");
    assert.equal(await frame.getAttribute("src"), null);
    assert.ok(await frame.isHidden());
    assert.equal(await page.locator(".method-body section").count(), 8);
    assert.equal(await page.locator('.method-body a[href^="http"], .method-body iframe').count(), 0);
    assert.equal(await page.locator(".method-body #skin dt").count(), 6);
    assert.equal(await page.locator(".method-body #panel dt").count(), 5);
    assert.equal(await page.locator(".method-body #turn .beats li").count(), 3);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), locale);
    const ld = await page.locator('script[type="application/ld+json"]').evaluateAll(nodes =>
      nodes.map(n => JSON.parse(n.textContent)));
    assert.ok(!ld.some(n => n["@type"] === "VideoObject"));
    const collection = ld.find(n => n["@type"] === "Article");
    assert.equal(collection.inLanguage, await page.locator("html").getAttribute("lang"));
    assert.equal(new URL(collection.url).pathname, locale + slug);
    assert.equal(collection.citation.length, 4);
    const rows = page.locator(".watch-list li");
    assert.equal(await rows.count(), 8);
    for (const [index, start] of [173, 184, 228, 290, 105, 118, 265, 100].entries()) {
      const row = rows.nth(index);
      const href = new URL(await row.locator('a[href*="youtube.com"]').getAttribute("href"));
      assert.equal(href.searchParams.get("t"), start + "s");
      assert.ok(collection.citation.some(part => new URL(part.url).searchParams.get("v") === href.searchParams.get("v")));
      assert.ok((await row.locator('a[href*="/guides/"]').getAttribute("href")).startsWith(locale + "/guides/foyege-ai-film/#"));
      await row.locator("button").click();
      const box = await frame.boundingBox();
      assert.ok(box.height > 150 && box.y + box.height <= 844, locale);
      const active = new URL(await frame.getAttribute("src"));
      assert.equal(active.origin, "https://www.youtube-nocookie.com");
      assert.equal(active.pathname, "/embed/" + href.searchParams.get("v"));
      assert.equal(active.searchParams.get("start"), String(start));
      assert.equal(active.searchParams.get("autoplay"), "1");
      assert.equal(await row.locator("button").getAttribute("aria-pressed"), "true");
      assert.equal(new URL(page.url()).hash, "#" + await row.getAttribute("id"));
    }
    await page.goto("about:blank");
    await page.goto(origin + locale + slug + "#turn");
    await page.locator("#turn").waitFor();
    assert.equal(await frame.getAttribute("src"), null);
    assert.ok(await frame.isHidden(), "a bookmarked lesson must never start a player");
    assert.ok(await page.locator(".method-body #turn blockquote").isVisible());
    await page.locator("#source-turn button").click();
    assert.ok((await frame.getAttribute("src")).includes("start=290"));
    assert.equal(await page.locator(".watch-list li.selected").getAttribute("id"), "source-turn");
    assert.equal(await page.locator(".watch-list [download], main video").count(), 0);
  }
  assert.deepEqual(errors, []);
});

test("retired downloads stop before cache lookup and live assets stay outside Functions", async () => {
  const source = await fs.readFile(path.resolve(__dirname, "../functions/_middleware.js"), "utf8");
  const { onRequest } = await import("data:text/javascript;base64," + Buffer.from(source).toString("base64"));
  const routes = JSON.parse(await fs.readFile(path.join(dist, "_routes.json"), "utf8"));
  assert.deepEqual(routes.include, ["/*"]);
  const excluded = url => routes.exclude.some(rule => {
    if (!rule.includes("*")) return rule === url;
    const [prefix, suffix] = rule.split("*");
    return url.startsWith(prefix) && url.endsWith(suffix);
  });
  const live = await fs.readdir(path.join(dist, "static"), { recursive: true, withFileTypes: true });
  const published = new Set(live.filter(f => f.isFile()).map(f =>
    "/static/" + path.relative(path.join(dist, "static"), path.join(f.parentPath, f.name)).split(path.sep).join("/")));
  assert.ok(published.has("/static/og.png") && published.has("/static/learning.js"));
  for (const url of published) assert.ok(excluded(url), url);
  const media = path.resolve(__dirname, "../web/static");
  const originals = await fs.readdir(media, { recursive: true, withFileTypes: true });
  let removed = 0, logged = 0;
  const env = { CRAWL_LOG: { writeDataPoint() { ++logged; } } };
  for (const entry of originals.filter(f => f.isFile())) {
    const file = "/static/" + path.relative(media, path.join(entry.parentPath, entry.name)).split(path.sep).join("/");
    if (published.has(file) || file.endsWith(".js")) continue;
    ++removed;
    assert.ok(!excluded(file), file);
    for (const method of ["GET", "HEAD"]) {
      const request = new Request(origin + file + "?v=old", { method, headers: { Range: "bytes=0-120" } });
      const response = await onRequest({ request, env });
      assert.equal(response.status, 410, file);
      assert.equal(response.headers.get("Cache-Control"), "no-store");
    }
  }
  assert.ok(removed >= 60);
  for (const file of ["/static/unknown.png", "/static/rehearsal-guide.pdf", "/static/og.png"]) {
    const response = await onRequest({request: new Request(origin + file), env, next: () => new Response("asset")});
    assert.equal(await response.text(), "asset");
  }
  assert.equal(logged, 0);
});

test("standalone directions and cited film sources survive script and player blocking", async t => {
  const browser = await chromium.launch();
  t.after(() => browser.close());
  const page = await browser.newPage({javaScriptEnabled: false, viewport: {width: 360, height: 820}});
  const thirdParty = [];
  await page.route("**/*", route => {
    const url = new URL(route.request().url());
    if (url.origin !== origin) {
      thirdParty.push(url.hostname);
      return route.abort();
    }
    return route.fulfill({path: path.join(dist, url.pathname, url.pathname.endsWith("/") ? "index.html" : "")});
  });
  for (const locale of locales) {
    await page.goto(origin + locale + slug + "#turn");
    const article = page.locator(".method-body");
    for (const id of ["skin","panel","faces","turn","blocking","film","compare","ball"]) {
      assert.ok(await article.locator("#" + id + " p").first().isVisible(), locale + id);
      assert.ok(await page.locator('.method-index a[href="#' + id + '"]').isVisible());
    }
    assert.equal(await article.locator("blockquote").count(), 2);
    assert.match(await article.locator("#panel").innerText(), /Seedream 5[.,]0 Pro/);
    assert.match(await article.locator("#turn").innerText(), /Seedance 2[.,]5/);
    assert.equal(await page.locator("#sources [data-video]").count(), 8);
    assert.equal(await page.locator("#sources button:visible").count(), 0);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    for (const guide of ["character-design","image-to-video","seedance-image-to-video",
      "short-drama-hooks","seedance-multi-shot-tested","foyege-ai-film"]) {
      await page.goto(origin + locale + "/guides/" + guide + "/");
      const links = 'a[href*="youtube.com/watch"],a[href*="bilibili.com/video/"],a[href*="x.com/Foyege"]';
      assert.equal(await page.locator(".prose").locator(links).count(), 0, guide);
      assert.ok(await page.locator(".guide-sources").locator(links).count() > 0, guide);
      assert.ok(await page.locator(".prose pre").first().isVisible(), guide);
    }
  }
  assert.deepEqual(thirdParty, []);
});
