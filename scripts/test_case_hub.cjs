// Run after build_site.py. No production requests, real draft submission or player.
const {test} = require("node:test");
const {strict: assert} = require("node:assert");
const path = require("node:path");
const {chromium} = require("playwright");
const dist = process.env.CASE_DIST || path.resolve(__dirname, "../web/dist");
const origin = "https://shortdramaskills.com";
const prefixes = ["", "/en", "/de", "/pt-br", "/ko", "/ja"];
const url = l => origin + l + "/guides/foyege-ai-film/";
let browser;
test.before(async () => {browser = await chromium.launch();});
test.after(async () => browser.close());

async function open(t, width = 390, js = true) {
  const p = await browser.newPage({viewport:{width,height:844},javaScriptEnabled:js});
  const errors = [];
  p.setDefaultTimeout(4500);
  p.on("pageerror", e => errors.push(e.message));
  await p.route("**/*", route => {
    const u = new URL(route.request().url());
    if (u.hostname === "write.shortdramaskills.com") return route.fulfill({body:"Preview"});
    if (u.origin !== origin) {errors.push(u.origin);return route.abort();}
    return route.fulfill({path:path.join(dist,u.pathname,u.pathname.endsWith("/") ? "index.html" : "")});
  });
  await p.addInitScript(() => Object.defineProperty(navigator,"clipboard",
    {value:{writeText:async s => {window.clip = s;}}}));
  t.after(async () => {await p.close();assert.deepEqual(errors, []);});
  return p;
}
test("full case, five shots, ordered production stages and a clean whole-case link",async t=>{
  const p = await open(t);
  for(const lang of prefixes){
    await p.goto(url(lang) + "?private=dummy#texture");
    assert.equal(await p.locator(".case-shot").count(), 5);
    assert.equal(await p.locator("#workflow a").count(), 9);
    assert.match(await p.locator('meta[property="og:image"]').getAttribute("content"), /foyege-.+png/);
    await p.locator(".case-head [data-share='']").click();
    const shared = new URL(await p.evaluate(()=>window.clip));
    assert.equal(shared.origin+shared.pathname, url(lang));
    assert.equal(shared.hash,"");
    assert.equal(shared.search, "?utm_source=case-share");
    await p.locator("#texture + .case-actions [data-share=texture]").click();
    assert.equal(await p.evaluate(()=>window.clip),shared.href+"#texture");
    await p.goto(url(lang));
    assert.ok(await p.locator("#shots").isVisible());
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await p.locator("#workflow a[href='#story']").click();
    await p.locator(".film-step:visible #story").waitFor();
  }
});

test("follow an exact shot into a reference, continue, and return without losing context",async t=>{
  const p = await open(t);
  for (const lang of prefixes) {
    await p.goto(origin + lang + "/guides/");
    await p.locator("#cases a[href$='#scene-turn']").click();
    const shot = p.locator("#scene-turn");
    await shot.locator(".case-method").waitFor();
    await shot.locator("[data-copy]").click();
    const text = await p.evaluate(()=>window.clip);
    for(const beat of ["2.30", "3.70", "5.00"]) assert.ok(text.replaceAll(",",".").includes(beat),lang);
    await shot.locator("ol a").first().click();
    assert.equal(p.url(),origin+lang+"/watch/foyege/#skin");
    await p.locator(".case-trail[data-for=skin] .case-next").click();
    assert.equal(p.url(),origin+lang+"/guides/image-to-video/#samples");
    await p.locator(".case-trail[data-for=samples] a").first().click();
    assert.equal(p.url(),url(lang)+"#scene-turn");
    await shot.locator(".case-method").waitFor();
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
});

test("all 23 steps have static round trips and the shot prompts need no JavaScript", async t=>{
  const p = await open(t,360,false);
  for (const lang of prefixes) {
    await p.goto(url(lang));
    const rows = await p.locator(".case-shot ol a").evaluateAll(links=>links.map(a=>[a.closest(".case-shot").id,a.href]));
    assert.equal(rows.length,23);
    assert.equal(await p.locator(".film-step:visible").count(),9);
    await p.locator("#scene-snow summary").click();
    assert.ok(await p.locator("#directions-snow").isVisible());
    const byPage = new Set(rows.map(([,link])=>link.split("#")[0]));
    assert.equal(byPage.size,8);
    for(const dest of byPage) {
      assert.ok(dest.startsWith(origin+lang+"/"));
      await p.goto(dest);
      for(const [shot,link] of rows.filter(([,href])=>href.startsWith(dest+"#"))) {
        const anchor = link.split("#")[1];
        assert.equal(await p.locator("#"+anchor).count(),1,link);
        const back = await p.locator('.case-trail[data-for="'+anchor+'"] a').first().getAttribute("href");
        assert.equal(new URL(back,dest).href,url(lang)+"#"+shot);
      }
    }
  }
});

test("sharing a topic excludes private material and a saved case reopens from the index", async t=>{
  const p = await open(t,1280);
  await p.goto(url("")+"?utm_source=case-share#image-prompt");
  await p.evaluate(()=>Object.defineProperty(navigator,"share",{value:async x=>window.shared=x.url}));
  await p.locator(".case-save").click();
  await p.locator(".case-create a[href='#draft']").last().click();
  await p.locator("#draft").fill("My private draft");
  await p.locator(".case-head a[href='#image-prompt']").click();
  await p.locator("#image-prompt button").click();
  assert.equal(await p.evaluate(()=>window.shared),url("")+"?utm_source=case-share#image-prompt");
  await p.locator(".case-create a[href='#draft']").last().click();
  assert.equal(await p.locator("#draft").inputValue(),"My private draft");
  await p.locator('[data-mode=draft] a').click();
  assert.equal(new URL(p.url()).searchParams.get("from"),"sds-guide-draft-foyege-ai-film-share");
  assert.equal(decodeURIComponent(new URL(p.url()).hash),"#idea=△\nMy private draft");
  await p.goto(origin+"/guides/");
  await p.locator(".case-saved").click();
  await p.locator(".case-create a[href='#idea']").last().click();
  await p.locator("#idea").fill("A choice at midnight");
  await p.locator('[data-mode=idea] a').click();
  assert.equal(new URL(p.url()).searchParams.get("from"),"sds-guide-idea-foyege-ai-film");
});

test("each shot opens its own source, independent of citation order", async t=>{
  const p=await open(t);
  const expected={turn:"NZog-5vbTTA",casting:"newrank.cn",snow:"BV1bKnw6zEsV",
    blocking:"c1wWFrcy8wQ",ball:"2113944213499097218"};
  for(const lang of prefixes){
    await p.goto(url(lang));
    for(const [shot,work] of Object.entries(expected)){
      await p.locator("#scene-"+shot+" summary").click();
      await p.locator("#scene-"+shot+" .case-method a[href^='#evidence-']").click();
      const ref=p.locator(".guide-sources li:target cite a");
      assert.ok((await ref.getAttribute("href")).includes(work),lang+shot);
      assert.ok(await ref.isVisible());
    }
  }
});
