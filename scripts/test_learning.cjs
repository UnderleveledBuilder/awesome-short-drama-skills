// Offline UI regression. Requires Playwright Chromium and a previously rendered web/dist.
// Run from the project root with node --test scripts/test_learning.cjs.
const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const { chromium } = require("playwright");

const home = "https://learning.test";
const dist = path.resolve(__dirname, "../web/dist");
const locales = [
  ["zh", "分镜"], ["en", "storyboard"], ["ja", "絵コンテ"],
  ["ko", "스토리보드"], ["de", "Storyboard"], ["pt-BR", "storyboard"],
];
const prefix = (lang) => home + (lang === "zh" ? "" : "/" + lang.toLowerCase());
let browser;
test.before(async () => { browser = await chromium.launch(); });
test.after(async () => { await browser.close(); });

async function open(t) {
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  t.after(() => page.close());
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  t.after(() => assert.deepEqual(errors, []));
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.hostname === "write.shortdramaskills.com") return route.fulfill({body: "Preview"});
    if (url.origin !== home) return route.abort();
    const file = url.pathname + (url.pathname.endsWith("/") ? "index.html" : "");
    return route.fulfill({path: path.join(dist, file)});
  });
  page.setDefaultTimeout(5000);
  return page;
}

test("each locale finds the storyboard route, excerpt and model-specific tools", async (t) => {
  const p = await open(t);
  for (const [lang, word] of locales) {
    await p.goto(prefix(lang) + "/guides/");
    const search = p.locator(".learn-filter input");
    const slugs = await p.locator("#storyboard [data-step]").evaluateAll((links) => links.map((a) => a.dataset.step));
    assert.ok(slugs.length >= 3);
    for (const term of [word, "StoRyBoArD", "分鏡", "decupagem"]) {
      await search.fill(term);
      for (const slug of slugs) assert.ok(await p.locator('[data-guide="' + slug + '"]').isVisible(), lang + " " + term);
    }
    await p.locator('[name="stage"]').selectOption("storyboard");
    assert.equal(await p.locator("[data-guide]:visible").count(), slugs.length);
    await search.fill("this-cannot-match-any-lesson");
    assert.equal(await p.locator(".learn-empty a:visible").count(), 2);
    const excerpt = p.locator('.learn-resources [href*="sample/storyboard"]');
    assert.equal(new URL(await excerpt.getAttribute("href")).searchParams.get("lang"), lang);
    if (lang === "en") assert.match(await excerpt.innerText(), /excerpt/i);
    await p.goto(prefix(lang) + "/model/kling/");
    assert.doesNotMatch(await p.locator(".door").innerHTML(), /seedance/i);
    await p.locator(".door .primary").click();
    assert.equal(new URL(p.url()).hash, "#model-skills");
    assert.ok(await p.locator("#model-skills .entry-name").first().isVisible());
    await p.locator(".door .door-alt").first().click();
    assert.equal(new URL(p.url()).pathname, new URL(prefix(lang) + "/guides/").pathname);
    assert.equal(new URL(p.url()).hash, "#draft");
    assert.equal(new URL(p.url()).searchParams.get("lang"), lang);
    const links = await p.locator('.lang-switch a').evaluateAll(aa => aa.map(a => [a.hreflang, a.href]));
    for (const [key, href] of links) assert.equal(new URL(href).searchParams.get("lang"), key === "zh-CN" ? "zh" : key);
    await p.locator("#draft").fill("Cafe · Day\nShe looks up.");
    await p.evaluate(() => { window.open = (url) => { window.sent = String(url); }; });
    await p.locator('[data-mode="draft"] a').dispatchEvent("click", {ctrlKey: true});
    const sent = new URL(await p.evaluate(() => window.sent));
    assert.equal(sent.searchParams.get("from"), "sds-video-kling");
    assert.equal(sent.searchParams.get("lang"), lang);
    assert.equal(decodeURIComponent(sent.hash), "#idea=△\nCafe · Day\nShe looks up.");
    await p.locator("#draft").fill("");
  }
  await p.goto(home + "/en/guides/");
  await p.locator(".learn-filter input").fill("manual install");
  assert.ok(await p.locator('[data-guide="install"]').isVisible());
});

test("switching languages asks once, even for a hidden draft, and cancel preserves it", async (t) => {
  const p = await open(t);
  const dialogs = [];
  let accept = false;
  p.on("dialog", (d) => {
    dialogs.push([d.type(), d.message()]);
    return accept ? d.accept() : d.dismiss();
  });
  await p.goto(home + "/en/guides/#draft");
  const prompt = await p.locator(".learn-desk").getAttribute("data-i18n-leave");
  const switchLanguage = async () => {
    await p.locator(".lang-switch summary").click();
    await p.locator('.lang-switch a[hreflang="de"]').click();
  };
  await p.locator("#draft").fill("My private draft");
  await p.locator('[name="mode"][value="idea"]').click();
  await switchLanguage();
  assert.deepEqual(dialogs, [["confirm", prompt]]);
  assert.equal(await p.locator("#draft").inputValue(), "My private draft");
  assert.ok(await p.locator("#draft").isVisible());
  accept = true;
  await switchLanguage();
  assert.equal(p.url(), home + "/de/guides/#draft");
  assert.deepEqual(dialogs, [["confirm", prompt], ["confirm", prompt]]);
  assert.ok(!await p.evaluate(() => JSON.stringify([localStorage, sessionStorage, history.state]).includes("My private draft")));
});

test("draft handoff preserves text, adds a marker only when necessary and never truncates", async (t) => {
  const p = await open(t);
  await p.goto(home + "/de/guides/#draft");
  await p.evaluate(() => { window.open = (url) => { window.sent = String(url); }; });
  const transfer = async (mode, text) => {
    await p.locator('[name="mode"][value="' + mode + '"]').check();
    await p.locator("#" + mode).fill(text);
    await p.evaluate(() => { window.sent = null; });
    await p.locator('[data-mode="' + mode + '"] a').dispatchEvent("click", {ctrlKey: true});
    assert.equal(await p.locator("#" + mode).inputValue(), text);
    const sent = await p.evaluate(() => window.sent);
    if (!sent) return null;
    const dest = new URL(sent);
    assert.equal(dest.searchParams.get("lang"), "de");
    assert.equal(dest.searchParams.get("from"), "sds-guide-" + mode + "-index");
    return decodeURIComponent(dest.hash.slice("#idea=".length));
  };
  for (const text of ["INNEN. CAFÉ — TAG\nMax hebt einen Zettel auf.\nMAX: Bleib.",
    "喫茶店・昼\nマックスがメモを拾う。", "카페 안 — 낮\n맥스: 가지 마.", "a & # + ?", "🙂".repeat(150)]) {
    assert.equal(await transfer("draft", text), "△\n" + text);
    assert.equal(await transfer("idea", text), text);
  }
  assert.equal(await transfer("draft", "  one\n\ntwo  "), "△\n  one\n\ntwo  ");
  assert.equal(await transfer("draft", "△她把伞推出去。"), "△\n她把伞推出去。");
  assert.equal(await transfer("draft", "  △ A quiet beat.  "), "  △\n A quiet beat.  ");
  assert.equal(await transfer("idea", "△A quiet beat."), "△A quiet beat.");
  for (const text of ["△\nAction", "第 1 场\n动作", "INT. CAFE\nA beat.", "EXT. ROAD\nA beat.",
    "内景\n动作", "外景\n动作", "张：好\n李：走", "Shot 1\nTrack left", "Episode 1\nEpisode 2",
    "🙂".repeat(150) + "x", "x".repeat(30000)]) assert.equal(await transfer("draft", text), text);
  assert.equal(await transfer("draft", " " + "x".repeat(30000)), null);
  assert.ok(await p.locator(".learn-too-long").isVisible());
  await p.locator("#draft").fill("INNEN. CAFÉ\nBleib.");
  await p.locator('[data-mode="draft"] a').click();
  assert.equal(decodeURIComponent(new URL(p.url()).hash), "#idea=△\nINNEN. CAFÉ\nBleib.");
});
