// Run from the project root after building with: node --test scripts/test_creator_tools.cjs
const t = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const {chromium} = require("playwright");
const dist = path.resolve(process.env.CREATOR_TEST_DIST || "web/dist");
const origin = "https://creator.test";
let browser;
t.before(async () => { browser = await chromium.launch(); });
t.after(() => browser.close());

async function open(test) {
  const page = await browser.newPage({viewport: {width: 390, height: 844}});
  const errors = [];
  page.on("pageerror", e => errors.push(e.message));
  await page.route("**/*", route => {
    const req = route.request();
    const url = new URL(req.url());
    if (url.origin !== origin || req.method() !== "GET") {
      errors.push(url.pathname);
      return route.abort();
    }
    const file = url.pathname + (url.pathname.endsWith("/") ? "index.html" : "");
    return route.fulfill({path: path.join(dist, file)});
  });
  test.after(async () => {
    await page.close();
    assert.deepEqual(errors, []);
  });
  return page;
}

const go = (p, slug, lang = "") => p.goto(origin + lang + "/tools/" + slug + "/");
const result = (p, key) => p.locator('[data-result="' + key + '"]').innerText();
const set = (p, name, value) => p.locator('[name="' + name + '"]').first().fill(String(value));
async function csv(p) {
  const [file] = await Promise.all([p.waitForEvent("download"), p.locator("[data-export]").click()]);
  assert.match(file.suggestedFilename(), /\.csv$/);
  const text = await fs.readFile(await file.path(), "utf-8");
  assert.equal(text.charCodeAt(0), 0xfeff);
  return text.slice(1).trimEnd().split("\r\n");
}

t("generation budget handles cents, repeated takes, zero fees and invalid bounds", async test => {
  const p = await open(test);
  await go(p, "production-cost");
  assert.equal(await result(p, "total"), "—");
  assert.ok(await p.locator("[data-export]").isDisabled());
  for (const key of ["count", "seconds", "rate"]) assert.equal(await p.locator("[name=" + key + "]").inputValue(), "");
  for (const [key, value] of Object.entries({count: 5, takes: 2, seconds: 5, rate: 0.8, art: 20, audio: 15, edit: 25}))
    await set(p, key, value);
  assert.equal(await result(p, "total"), "CNY 100.00");
  await set(p, "takes", 3);
  assert.equal(await result(p, "total"), "CNY 120.00");
  await set(p, "rate", 0.1);
  await set(p, "seconds", 0.2);
  await p.locator("[name=unit]").selectOption("USD");
  assert.equal(await result(p, "total"), "USD 60.30");
  assert.match((await csv(p)).at(-1), /,"60\.3"$/);
  for (const invalid of ["", "-1", "1001", "0", "1.5"]) {
    await set(p, "count", invalid);
    assert.equal(await result(p, "total"), "—");
    assert.ok(await p.locator("[data-export]").isDisabled());
  }
  await set(p, "count", 1000);
  await set(p, "rate", 0);
  assert.equal(await result(p, "total"), "USD 60.00");
  await p.locator("[data-restore]").click();
  assert.equal(await result(p, "total"), "—");
  assert.equal(await p.locator("[name=rate]").inputValue(), "");
  await p.locator("[data-undo]").click();
  assert.equal(await result(p, "total"), "USD 60.00");
});

t("edit shots, roll over one minute, export CSV safely and recover bad input", async test => {
  const p = await open(test);
  await go(p, "shot-duration");
  assert.equal(await result(p, "time"), "—");
  assert.ok(await p.locator("[data-export]").isDisabled());
  assert.equal(await p.locator("[name=shot]").inputValue(), "");
  assert.equal(await p.locator("[name=duration]").inputValue(), "");
  for (const [i, duration] of [3, 2, 4, 3, 3].entries()) {
    if (i) await p.locator("[data-add]").click();
    await p.locator("[name=duration]").nth(i).fill(String(duration));
  }
  assert.equal(await result(p, "time"), "00:15.00");
  assert.equal(await p.locator(".ct-shot output").nth(2).innerText(), "00:05.00 – 00:09.00");
  await set(p, "duration", 48.01);
  assert.equal(await result(p, "time"), "01:00.01");
  await p.locator("[data-add]").click();
  assert.equal(await result(p, "time"), "—");
  await p.locator("[name=duration]").last().fill("3");
  assert.equal(await result(p, "time"), "01:03.01");
  await p.locator("[data-remove]").first().click();
  assert.equal(await result(p, "time"), "00:15.00");
  await set(p, "duration", 0);
  assert.ok(await p.locator("[data-export]").isDisabled());
  assert.equal(await result(p, "time"), "—");
  await set(p, "duration", 0.1);
  await set(p, "shot", '  =1+1,"quoted"');
  const rows = await csv(p);
  assert.equal(rows.length, 6);
  assert.ok(rows[1].includes("'  =1+1," + '""quoted""'));
  assert.ok(rows[1].endsWith(',"0.1","0","0.1"'));
  await p.locator("[data-restore]").click();
  await p.locator("[data-undo]").click();
  assert.equal(await result(p, "time"), "00:13.10");
  for (let i = 4; i; i--) await p.locator("[data-remove]").first().click();
  assert.ok(await p.locator("[data-remove]").isDisabled());
});

t("continuity flags omissions and changes and preserves the prior pair on undo", async test => {
  const p = await open(test);
  await go(p, "character-continuity");
  assert.equal(await result(p, "change"), "0");
  assert.equal(await result(p, "missing"), "6");
  const pair = p.locator(".ct-pair input");
  assert.ok(await pair.evaluateAll(inputs => inputs.every(input => !input.value && !input.placeholder)));
  for (let i = 0; i < 12; i++) await pair.nth(i).fill(i === 5 || i === 11 ? "B" : "A");
  assert.equal(await result(p, "change"), "2");
  await pair.nth(1).fill("");
  assert.equal(await result(p, "missing"), "1");
  await pair.first().fill("<img src=x>");
  await pair.nth(1).fill(" <img src=x> ");
  assert.equal(await result(p, "change"), "2");
  assert.equal(await p.locator(".ct-pair img").count(), 0);
  await p.locator("[data-next]").click();
  assert.equal(await result(p, "missing"), "6");
  assert.ok(await p.locator("[data-next]").isDisabled());
  await p.locator("[data-back]").click();
  assert.equal(await result(p, "missing"), "0");
  assert.equal((await csv(p)).length, 7);
});

t("the selector shows only documented workflows and each card has its own source", async test => {
  const p = await open(test);
  await go(p, "video-models");
  const visible = p.locator(".ct-model:visible");
  assert.equal(await visible.count(), 7);
  for (const item of await visible.all()) {
    const key = await item.getAttribute("data-alias");
    const expected = "/guides/" + key + "-image-to-video/";
    assert.deepEqual(await item.locator("a").evaluateAll(links => links.map(a => a.getAttribute("href"))),
      [expected + "#start", expected + "#sources"]);
  }
  await p.locator("[name=way]").selectOption("extend");
  assert.equal(await visible.count(), 1);
  assert.equal(await visible.getAttribute("data-alias"), "wan");
  await set(p, "query", "Grok");
  assert.ok(await p.locator("[data-empty]").isVisible());
  await p.locator("[data-reset]").click();
  await set(p, "query", "KLING");
  assert.equal(await visible.count(), 1);
  await p.locator("[data-reset]").click();
  assert.equal(await p.locator("[name=way] option[value=test]").count(), 0);
  await p.locator("[name=way]").selectOption("end");
  await set(p, "query", "Grok");
  assert.equal(await visible.count(), 1);
  assert.equal(await visible.getAttribute("data-alias"), "grok");
});

t("six-language page links stay localized and fit a narrow screen", async test => {
  const p = await open(test);
  await p.setViewportSize({width: 345, height: 780});
  for (const lang of ["", "/en", "/ja", "/ko", "/de", "/pt-br"]) {
    for (const slug of ["production-cost", "shot-duration", "video-models", "character-continuity"]) {
      await go(p, slug, lang);
      await p.evaluate(() => document.fonts.ready);
      assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), lang + slug);
      assert.equal(await p.locator("main h1").count(), 1);
      const links = await p.locator(".creator-tool a").evaluateAll(list => list.map(a => a.pathname));
      assert.ok(links.length > 1);
      const expected = {
        "production-cost": ["guides/can-ai-short-drama-make-money/"],
        "shot-duration": ["templates/vertical-drama-script/", "templates/vertical-drama-script/"],
        "video-models": [...["seedance", "kling", "wan", "hailuo", "veo", "runway", "grok"]
          .flatMap(key => Array(2).fill("guides/" + key + "-image-to-video/")), "guides/image-to-video/"],
        "character-continuity": ["guides/character-design/"],
      };
      assert.deepEqual(links, [...expected[slug], "tools/"].map(url => lang + "/" + url));
      if (slug === "character-continuity") {
        assert.equal(await result(p, "change"), "0");
        assert.equal(await result(p, "missing"), "6");
      }
    }
  }
});

t("per-clip fees bypass duration and subcent rates round only after aggregation", async test => {
  const p = await open(test);
  await go(p, "production-cost");
  for (const [key, value] of Object.entries({count: 100, takes: 1, seconds: 10, art: 0, audio: 0, edit: 0, rate: 0.005}))
    await set(p, key, value);
  assert.equal(await result(p, "total"), "CNY 5.00");
  await p.locator("[name=basis]").selectOption("clip");
  await set(p, "rate", 0.05);
  assert.equal(await result(p, "billed"), "100");
  assert.equal(await result(p, "total"), "CNY 5.00");
  const rows = await csv(p);
  assert.ok(rows.includes('"每条生成费","0.05"'));
  assert.ok(rows.includes('"生成条数","100"'));
  assert.ok(rows.at(-1).endsWith(',"5"'));
  await set(p, "rate", 1);
  assert.equal(await result(p, "total"), "CNY 100.00");
  await p.locator("[name=basis]").selectOption("second");
  await set(p, "seconds", 6);
  await set(p, "rate", "0.1667");
  assert.equal(await result(p, "total"), "CNY 100.02");
  await set(p, "rate", "0.000025");
  assert.equal(await result(p, "total"), "CNY 0.02");
  await p.locator("[name=basis]").selectOption("clip");
  await set(p, "rate", 1);
  assert.equal(await result(p, "total"), "CNY 100.00");
});

t("episode link starts with the localized viewing windows and preserves their timing on reset", async test => {
  const p = await open(test);
  for (const lang of ["", "/en", "/ja", "/ko", "/de", "/pt-br"]) {
    await p.goto(origin + lang + "/tools/shot-duration/?example=episode");
    assert.equal(await result(p, "time"), "00:48.00");
    assert.equal(await result(p, "shots"), "2");
    const names = await p.locator('[name="shot"]').evaluateAll(nodes => nodes.map(n => n.value));
    const seconds = await p.locator('[name="duration"]').evaluateAll(nodes => nodes.map(n => n.value));
    assert.ok(names.every(v => v.trim()));
    assert.equal((await csv(p)).length, 3);
    assert.deepEqual(seconds, ["30", "18"]);
    assert.equal(await p.locator(".ct-shot output").last().innerText(), "00:30.00 – 00:48.00");
    await set(p, "duration", 2);
    assert.equal(await result(p, "time"), "00:20.00");
    await p.locator("[data-restore]").click();
    assert.equal(await result(p, "time"), "00:48.00");
    const board = p.locator("[data-episode] a");
    assert.equal(await board.getAttribute("href"), lang + "/templates/vertical-drama-script/#storyboard");
    await board.click();
    const rows = await p.locator("#storyboard tbody tr").evaluateAll(rows =>
      rows.map(row => [row.cells[6].lastChild.textContent.trim(), row.cells[4].lastChild.textContent.trim()]));
    assert.deepEqual(names, rows.map(row => row[0]));
    assert.deepEqual(seconds, rows.map(row => row[1]));
  }
});
