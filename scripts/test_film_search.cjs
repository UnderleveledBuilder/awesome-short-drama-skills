// Run with node --test scripts/test_film_search.cjs after building web/dist.
const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const { createHash } = require("node:crypto");
const { readFile } = require("node:fs/promises");
const { chromium } = require("playwright");
const terms = require("../web/learn/search-terms.json");
const origin = "https://case.test";
const dist = path.resolve(__dirname, "../web/dist");
const hub = "foyege-ai-film";
const cases = [hub, "air-head-ai-film", "ancestra-ai-film"];
const names = {zh:"马尔芙大小姐", en:"Malfoid", ja:"女体化マルフォイ", ko:"TS 말포이",
  de:"Malfoy als Mädchen", "pt-BR":"versão feminina de Draco Malfoy"};

test("Readers can find films by local names, follow a shot and share the full case", async t => {
  const browser = await chromium.launch();
  t.after(() => browser.close());
  for (const [lang, name] of Object.entries(names)) {
    const prefix = lang === "zh" ? "" : "/" + lang.toLowerCase();
    const url = origin + prefix + "/guides/";
    const page = await browser.newPage({viewport:{width:390,height:844}});
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    page.setDefaultTimeout(5000);
    await page.addInitScript(() => {
      Object.defineProperty(navigator,"share",{value: undefined});
      Object.defineProperty(navigator,"clipboard",{value:{writeText:async text => {window.shared=text;}}});
    });
    await page.route("**/*", route => {
      const u = new URL(route.request().url());
      if (u.origin !== origin) return route.abort();
      return route.fulfill({path:path.join(dist,u.pathname,u.pathname.endsWith("/") ? "index.html" : "")});
    });
    await page.goto(origin + prefix + "/");
    const entry = page.locator(".learn-feature[href$='/guides/foyege-ai-film/']");
    assert.ok(await entry.isVisible(), lang);
    assert.equal(await entry.getAttribute("href"), prefix + "/guides/" + hub + "/");
    await page.goto(url);
    await page.locator("details.article-list > summary").click();
    for (const [slug, profiles] of Object.entries(terms)) {
      const query = slug === hub ? name : profiles[lang].at(-1);
      for (const [form,attr] of [[".pt-search","search-slug"],[".learn-filter","guide"]]) {
        const input = page.locator(form + " input");
        await input.fill(query);
        assert.ok(await page.locator("li[data-"+attr+"='"+slug+"']").first().isVisible(), lang+" "+form+" "+query);
        await input.fill("");
      }
    }
    for (const slug of Object.keys(terms)) {
      await page.goto(url + slug + "/");
      await page.evaluate(() => document.fonts.ready);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), lang+" "+slug);
      assert.ok(await page.locator(".guide-sources cite").count());
      if (!cases.includes(slug)) continue;
      const cover = await page.locator('meta[property="og:image"]').getAttribute("content");
      const filename = slug.replace("-ai-film","")+"-"+lang.toLowerCase()+".png";
      const png = await readFile(path.join(dist,"static",filename));
      const version = createHash("sha1").update(png).digest("hex").slice(0,8);
      assert.equal(cover, "https://shortdramaskills.com/static/"+filename+"?v="+version);
      assert.equal(await page.locator('meta[name="twitter:image"]').getAttribute("content"),cover);
      const schema = await page.locator('script[type="application/ld+json"]').evaluateAll(
        nodes => nodes.map(node => JSON.parse(node.textContent)).find(data => data["@type"] === "Article"));
      assert.equal(schema.image,cover);
      await page.locator(".learn-heading [data-share='']").click();
      assert.equal(await page.evaluate(() => window.shared), "https://shortdramaskills.com"+prefix+"/guides/"+slug+"/?utm_source=case-share");
      if (slug !== hub) continue;
      assert.deepEqual(await page.locator(".case-shot").evaluateAll(nodes => nodes.slice(0,3).map(n=>n.id)),
        ["scene-ball","scene-snow","scene-casting"]);
      assert.match(await page.locator(".case-facts").innerText(),/Seedance 2\.5/);
      await page.locator(".case-fast [href='#ball-board']").click();
      await page.locator(".ball-cues").waitFor();
      assert.equal(await page.locator(".ball-cues tbody tr").count(),7);
      assert.ok(await page.locator("a[download][href='ball-cues.csv']").isVisible());
    }
    assert.deepEqual(errors, []);
    await page.close();
  }
});
