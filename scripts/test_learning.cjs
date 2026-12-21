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

async function verifyStill(img, width) {
  const decoded = await img.evaluate(async el => {
    await el.decode();
    const original = new Image();
    original.src = el.src;
    await original.decode();
    return {src: el.src, selected: el.currentSrc, originalWidth: original.naturalWidth, rendered: el.naturalWidth};
  });
  assert.equal(decoded.originalWidth, 1672);
  assert.equal(decoded.selected, decoded.src.replace("/static/", "/static/previews/").replace(".png", "-" + width + ".webp"));
  assert.ok(decoded.rendered > 0);
}

test("each locale finds the storyboard route, excerpt and model-specific tools", async (t) => {
  const p = await open(t);
  for (const [lang, word] of locales) {
    await p.goto(prefix(lang) + "/guides/");
    await p.locator(".article-list > summary").click();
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
  await p.locator('.learn-mast a[href="#library"]').click();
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

test("the production tree links directly to a useful step in each language", async (t) => {
  const p = await open(t);
  const queries = ["皮肤像蜡像", "waxy", "肌の質感", "밀랍", "Wachshaut", "pele de cera"];
  for (const [index, [lang]] of locales.entries()) {
    const start = prefix(lang) + "/guides/";
    await p.goto(start);
    assert.equal(await p.locator(".pt-work details").count(), 8);
    assert.equal(await p.locator('.pt-work a[href$="/vertical-drama-script-format/#quick-prompt"]').count(), 1);
    assert.equal(await p.locator(".process-tree details[open]").count(), 0);
    assert.equal(await p.locator(".pt-work li small").count(), 8);
    await p.locator(".pt-search input").fill(queries[index]);
    const skin = p.locator('.pt-work a[href$="#skin"]');
    assert.ok(await skin.isVisible(), lang);
    await skin.click();
    assert.equal(p.url(), start + "foyege-ai-film/#skin");
    await p.locator('#skin:visible').waitFor();
    assert.equal(await p.locator(".film-step:visible").count(), 1);
    assert.ok(await p.locator("#texture").isVisible());
    assert.equal(await p.locator(".film-tree details").count(), 9);
    assert.equal(await p.locator("pre[data-render]").count(), 2);
    assert.equal(await p.locator(".learn-excerpt:has(pre[data-render]) .learn-edit").count(), 0);
    await p.locator(".learn-toc > details > summary").click();
    await p.locator('.film-tree [data-step-id="generate"] > summary').click();
    await p.locator('.film-tree a[href="#first-take"]').click();
    await p.locator("#first-take:visible").waitFor();
    assert.equal(await p.locator('[data-copy*=" "]').count(), 5);
    await p.goBack();
    await p.locator("#skin:visible").waitFor();
    assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), lang);
  }
});

test("guided mode keeps a continuous route, with optional close reading at the end", async (t) => {
  const p = await open(t);
  await p.setViewportSize({width: 1280, height: 900});
  const course = home + "/guides/foyege-ai-film/";
  await p.goto(course);
  await p.locator('.film-step:visible #texture').waitFor();
  await verifyStill(p.locator(".finish-frame img"), 960);
  await p.locator(".frame-before input").check();
  assert.ok(await p.locator(".window-light").isVisible());
  assert.ok(!await p.locator(".flat-light").isVisible());
  await p.locator('.learn-heading a[href="#story"]').click();
  for (const key of ["story", "practice", "blocking", "texture", "assets", "generate", "editing", "delivery", "analysis"]) {
    const step = p.locator('.film-step[data-chapter="' + key + '"]:visible');
    await step.waitFor();
    assert.equal(await p.locator(".film-step:visible").count(), 1);
    if (key === "practice") assert.ok(await p.locator("#example").isVisible());
    if (key === "blocking") assert.ok(await p.locator("#shot-lab").isVisible());
    if (key === "delivery") assert.ok(await p.locator("#export").isVisible());
    if (key !== "analysis") await step.locator(".step-pager a").last().click();
  }
  await p.goto(home + "/guides/#cases");
  assert.ok(await p.locator("#cases").isVisible());
  await p.goto(home + "/guides/#library");
  assert.ok(await p.locator(".learn-filter input").isVisible());
});

test("check a local video by comparing the start, middle and end without uploading it", async (t) => {
  const p = await open(t);
  await p.goto(home + "/guides/foyege-ai-film/#quality-check");
  const requests = [];
  p.on("request", req => { if (req.method() !== "GET") requests.push(req.url()); });
  const file = await p.evaluate(async () => {
    const canvas = document.createElement("canvas");
    canvas.width = 120;
    canvas.height = 80;
    const context = canvas.getContext("2d");
    const stream = canvas.captureStream(24);
    const media = new MediaRecorder(stream, {mimeType:"video/webm"});
    const parts = [];
    media.ondataavailable = e => parts.push(e.data);
    const done = new Promise(resolve => { media.onstop = resolve; });
    media.start();
    for (const color of ["red", "lime", "blue"]) {
      for (let i = 0; i < 6; ++i) {
        context.fillStyle = color;
        context.fillRect(0, 0, 120, 80);
        await new Promise(r => setTimeout(r, 50));
      }
    }
    media.stop();
    await done;
    stream.getTracks().forEach(track => track.stop());
    return Array.from(new Uint8Array(await new Blob(parts).arrayBuffer()));
  });
  const field = p.locator(".frame-check input");
  await field.setInputFiles({name: "sample.webm", mimeType: "video/webm", buffer: Buffer.from(file)});
  await p.locator(".frame-results:visible").waitFor();
  const colors = await p.locator(".frame-results canvas").evaluateAll(frames => frames.map(canvas => {
    const values = [...canvas.getContext("2d").getImageData(0, 0, 1, 1).data].slice(0, 3);
    return values.indexOf(Math.max(...values));
  }));
  assert.deepEqual(colors, [0, 1, 2]);
  assert.deepEqual(requests, []);
});

test("localized casting and model branches open the requested prompt or settings", async (t) => {
  const p = await open(t);
  const names = ["seedance", "kling", "wan", "hailuo", "veo", "runway", "grok"];
  for (const [lang] of locales) {
    const base = prefix(lang) + "/guides/";
    await p.goto(base);
    const search = p.locator(".pt-search input");
    await search.fill("casting");
    await p.locator('.pt-work a[href$="/character-design/#audition"]').click();
    await p.locator(".audition summary").nth(1).click();
    assert.ok(await p.locator(".audition details[open] p").isVisible(), lang);
    assert.equal(await p.locator(".audition details").count(), 3);
    await verifyStill(p.locator(".casting-board img"), 480);
    assert.equal(new URL(p.url()).pathname, new URL(base + "character-design/").pathname);
    await p.goto(base);
    for (const name of names) {
      await search.fill(name);
      const target = base + name + "-image-to-video/";
      const link = p.locator('.pt-work a[href*="/' + name + '-image-to-video/"]');
      assert.ok(await link.isVisible(), lang + " " + name);
      assert.ok((await link.evaluate(a => a.href)).startsWith(target));
    }
    await p.goto(base + "image-to-video/#choose");
    assert.equal(await p.locator(".workshop-models a").count(), names.length);
    await p.locator('.workshop-models a[href*="hailuo-"]').click();
    await p.locator(".frame-kit").waitFor();
    assert.match(await p.locator("pre[data-render]").first().textContent(), /\[Static shot\]/);
    assert.equal(await p.locator(".frame-kit [download]").count(), 2);
    assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  }
});

test("two genuine motion samples play, stop on matching timestamps and pause on navigation", async (t) => {
  const p = await open(t);
  await p.goto(home + "/guides/foyege-ai-film/#motion");
  await p.locator(".take-actions [data-both]").click();
  await p.waitForFunction(() => [...document.querySelectorAll(".take-lab video")].every(
    v => !v.paused && v.currentTime > 0), null, {timeout:5000});
  for (const time of [1.5, 3, 5]) {
    await p.locator('.take-actions [data-at="' + time + '"]').click();
    await p.waitForFunction(target => [...document.querySelectorAll(".take-lab video")].every(
      v => v.paused && !v.seeking && Math.abs(v.currentTime - target) < 0.06), time, {timeout:5000});
  }
  const dimensions = await p.locator(".take-lab video").evaluateAll(
    list => list.map(v => [v.videoWidth, v.videoHeight, Math.round(v.duration)]));
  assert.deepEqual(dimensions, [[1264,720,6], [1280,720,5]]);
  await p.locator(".take-actions [data-both]").click();
  await p.waitForFunction(() => [...document.querySelectorAll(".take-lab video")].every(
    v => !v.paused), null, {timeout:5000});
  await p.locator('.learn-heading a[href="#casting"]').click();
  await p.locator("#casting:visible").waitFor();
  assert.ok(await p.locator(".take-lab video").evaluateAll(vs => vs.every(v => v.paused)));
  assert.equal(await p.locator(".film-step:visible").count(), 1);
});

test("each locale connects the correct reaction frame to the cut and source footage", async (t) => {
  const p = await open(t);
  for (const [lang] of locales) {
    const base = prefix(lang) + "/guides/";
    await p.goto(base + "seedance-image-to-video/#start");
    await p.locator('.learn-heading a[href="#shoot"]').click();
    await p.locator('#shoot:visible').waitFor();
    const frame = p.locator(".take-choice a").last();
    assert.match(await frame.getAttribute("href"), /rehearsal-3\.png/);
    await p.locator('.prose a[href$="/foyege-ai-film/#rushes"]').last().click();
    await p.locator("#rushes:visible").waitFor();
    assert.equal(await p.locator(".rushes article").count(), 5);
    assert.equal(await p.locator(".rushes [download]").count(), 15);
    await p.locator('.learn-heading a[href="#film"]').click();
    const film = p.locator(".rehearsal video");
    await film.waitFor();
    await film.evaluate(async v => {v.muted = true; await v.play();});
    await p.waitForFunction(() => document.querySelector(".rehearsal video").currentTime > 0);
    assert.equal(await film.evaluate(v => v.duration), 15);
    if (lang !== "zh") {
      await p.waitForFunction(() => [...document.querySelector(".rehearsal video").textTracks]
        .some(t => t.language === document.documentElement.lang && t.mode === "showing" && t.cues?.length === 2));
    }
    assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await p.locator('.learn-heading a[href="#motion"]').click();
    await p.locator("#motion:visible").waitFor();
    assert.ok(await film.evaluate(v => v.paused));
  }
});

test("phone readers can copy the first answer and open older deep links in every language", async (t) => {
  const p = await open(t);
  await p.addInitScript(() => {
    Object.defineProperty(navigator, "clipboard", {
      configurable: true,
      value: {writeText: async (text) => { window.copied = text; }},
    });
  });
  for (const [lang] of locales) {
    const base = prefix(lang) + "/guides/";
    for (const [slug, target] of [
      ["foyege-ai-film", "excerpt-2"], ["character-design", "excerpt-1"],
      ...["seedance", "kling", "wan", "hailuo", "veo", "runway", "grok"].map((name) => [name + "-image-to-video", "excerpt-1"]),
      ["write-script-with-ai", "quick-text"],
    ]) {
      await p.goto(base + slug + "/");
      assert.equal(await p.locator(".learn-complete, [data-progress], .learn-done").count(), 0);
      const prompt = p.locator("#" + target);
      const copy = p.locator('[data-copy="' + target + '"]');
      assert.ok(await prompt.isVisible(), lang + " " + slug);
      await p.evaluate(() => document.fonts.ready);
      const bounds = await copy.boundingBox();
      assert.ok(bounds.y >= 0 && bounds.y + bounds.height <= p.viewportSize().height,
        lang + " " + slug + " copy must fit the first screen, bottom " + (bounds.y + bounds.height));
      await copy.click();
      assert.equal(await p.evaluate(() => window.copied), await prompt.innerText());
    }
    assert.ok(await p.locator("#example").isVisible());
    assert.equal(await p.locator(".guide-notes").evaluate((el) => el.open), false);
    await p.goto(base + "write-script-with-ai/#part-2");
    await p.locator("#part-2:visible").waitFor();
    assert.ok(await p.locator(".guide-notes").evaluate((el) => el.open));
  }
});

test("every language shows the evidence outside hidden notes and film steps", async (t) => {
  const p = await open(t);
  for (const [lang] of locales) {
    for (const slug of ["foyege-ai-film", "write-script-with-ai", "seedance-image-to-video"]) {
      await p.goto(prefix(lang) + "/guides/" + slug + "/#sources");
      const refs = p.locator(".guide-sources");
      assert.equal(await p.locator("#sources").count(), 1);
      assert.ok(await refs.isVisible());
      assert.ok(await refs.locator("cite").count() > 0);
      assert.ok(await refs.locator("li p").first().innerText());
      assert.equal(await p.locator("details .guide-sources, .film-step .guide-sources").count(), 0);
      assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
  }
});

test("localized production and skill pages link directly to the matching guide", async (t) => {
  const page = await open(t);
  for (const [lang] of locales) {
    for (const [source, target] of [
      ["stage/storyboard", "seedance-multi-shot-tested"],
      ["stage/prompt", "seedance-prompt-guide"],
      ["model", "grok-image-to-video"],
      ["model/seedance", "what-is-seedance"],
      ["type", "what-is-an-agent-skill"],
      ["evals", "does-a-skill-help"],
      ["skills/zenstory-ai/drama-skills", "write-script-with-ai"],
    ]) {
      await page.goto(prefix(lang) + "/" + source + "/");
      const link = page.locator('.related-guides a[href$="/guides/' + target + '/"]');
      assert.equal(await link.count(), 1);
      assert.equal(await link.evaluate(a => a.href), prefix(lang) + "/guides/" + target + "/");
      assert.ok((await link.innerText()).trim());
    }
    await page.goto(prefix(lang) + "/guides/character-design/");
    const article = await page.locator('script[type="application/ld+json"]').evaluateAll(nodes =>
      nodes.map(n => JSON.parse(n.textContent)).find(obj => obj["@type"] === "Article"));
    assert.equal(article.image, await page.locator('meta[property="og:image"]').getAttribute("content"));
    assert.ok(article.image.endsWith("/drummer-cast.png"));
    assert.ok(await page.locator('main img[src="/static/drummer-cast.png"]').count());
    assert.equal(article.dateModified, await page.locator(".learn-heading time").getAttribute("datetime"));
    assert.equal(await page.locator('.learn-reading a[rel="author"]').evaluate(a => a.href),
      prefix(lang) + "/about/");
  }
});

test("search by a tool heading or common comparison terms and continue the episode", async t => {
  const p = await open(t);
  for (const [lang] of locales) {
    const base = prefix(lang);
    await p.goto(base + "/tools/");
    const tools = await p.locator(".creator-shelf ol a").evaluateAll(as =>
      as.map(a => [a.href, a.querySelector("strong").textContent]));
    assert.equal(tools.length, 4);
    await p.goto(base + "/guides/");
    const search = p.locator(".pt-search input");
    for (const [url, heading] of tools) {
      await search.fill(heading);
      const hrefs = await p.locator(".pt-reference a:visible").evaluateAll(as => as.map(a => a.href));
      assert.ok(hrefs.includes(url), heading);
    }
    if (lang === "zh" || lang === "en") {
      await search.fill(lang === "zh" ? "对比" : "comparison");
      assert.ok(await p.locator('.pt-reference a[href$="/watch/rehearsal/#compare"]').isVisible());
      await search.fill(lang === "zh" ? "计算器" : "calculator");
      assert.ok(await p.locator('.pt-reference a[href$="/tools/production-cost/"]').isVisible());
    }
    await p.goto(base + "/guides/grok-image-to-video/#start");
    const single = await p.locator("#start + p").innerText();
    assert.match(single, /\bimage_to_video\b/);
    assert.match(single, /\bimage\b/);
    assert.doesNotMatch(single, /Pause once at both|Halte bei|다음 두 장면|Pause uma vez em cada trecho/);
    const pair = await p.locator("#start + p + p").innerText();
    for (const field of ["reference_to_video", "first_frame", "last_frame"]) {
      assert.ok(pair.includes(field) && !pair.includes(field + "and"), lang + " " + field);
    }
    await p.goto(base + "/templates/vertical-drama-script/");
    await p.locator('#storyboard a[href*="shot-duration"]').click();
    assert.equal(p.url(), base + "/tools/shot-duration/?example=episode");
    assert.equal(await p.locator('input[name="duration"]').count(), 12);
  }
});

test("a phone reader can get the template, model filter or measured CSV from the lesson header", async t => {
  const p = await open(t);
  for (const [lang] of locales) {
    const base = prefix(lang);
    for (const [lesson, target] of [
      ["vertical-drama-script-format", "/templates/vertical-drama-script/"],
      ["image-to-video", "/tools/video-models/"],
      ["seedance-multi-shot-tested", "/guides/seedance-multi-shot-tested/cut-times.csv"],
    ]) {
      await p.goto(base + "/guides/" + lesson + "/");
      await p.evaluate(() => document.fonts.ready);
      const action = p.locator(".learn-heading nav a").first();
      assert.equal(await action.evaluate(a => a.href), base + target);
      const box = await action.boundingBox();
      assert.ok(box.y > 0 && box.y + box.height <= 844, lang + " " + lesson);
      if (target.endsWith("csv")) assert.ok(await action.evaluate(a => a.hasAttribute("download")));
    }
    await p.goto(base + "/tools/");
    const numbers = p.locator(".creator-shelf li span");
    assert.equal(await numbers.count(), 4);
    assert.ok(await numbers.evaluateAll(ns => ns.every(n => getComputedStyle(n).whiteSpace === "nowrap")));
  }
});
