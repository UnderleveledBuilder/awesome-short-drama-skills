// Local export only. Commit the six PNGs so a normal build needs no browser.
// After build_site.py, run NODE_PATH=... node scripts/render_case_covers.cjs.
const { chromium } = require("playwright");
const path = require("node:path");
const web = path.resolve(__dirname, "../web");
const languages = ["zh","en","ja","ko","de","pt-br"];

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({viewport:{width:1200,height:630}});
    await page.route("**/*", async route => {
      const {pathname} = new URL(route.request().url());
      if (pathname.startsWith("/static/")) return route.fulfill({path:path.join(web,pathname)});
      return route.fulfill({path:path.join(web,"dist",pathname,"index.html")});
    });
    for (const lang of languages) {
      await page.goto("https://case.test/" + (lang === "zh" ? "" : lang + "/") + "guides/foyege-ai-film/");
      await page.evaluate(async () => {
        const heading = document.querySelector(".case-head h1");
        const diagram = document.querySelector("#scene-turn svg");
        const sections = Array.from(document.querySelectorAll(".case-fast > a")).slice(0,3);
        document.body.innerHTML = '<main class="poster"><div class="name">shortdramaskills.com</div><div class="frame"></div><div class="labels"></div></main>';
        const frame = document.querySelector(".frame");
        frame.append(heading, diagram);
        document.querySelector(".labels").textContent = sections.map(x=>x.textContent).join("   /   ");
        const style = document.createElement("style");
        style.textContent = `
          body {display:block}
          .poster {max-width:none;width:1200px;height:630px;background:var(--ink);color:var(--on-ink);display:flex;flex-direction:column;justify-content:space-between;padding:62px 74px}
          .poster .name,.poster .labels {font-size:32px;letter-spacing:.01em}
          .poster .name {color:var(--subtitle)}
          .poster .labels {white-space:pre;border-top:2px solid var(--on-ink-line);padding-top:30px}
          .frame {display:flex;justify-content:space-between;align-items:center}
          .frame h1.display {font-size:86px;line-height:1.1;max-width:710px;color:var(--paper);margin:0;text-wrap:balance}
          .poster .frame svg {width:280px;flex-shrink:0;color:var(--on-ink)}
          .poster .accent {stroke:var(--subtitle)}
        `;
        document.head.append(style);
        await document.fonts.ready;
        while (heading.clientHeight > 294 && parseFloat(getComputedStyle(heading).fontSize)>58)
          heading.style.fontSize = parseFloat(getComputedStyle(heading).fontSize)-2 + "px";
        const labels = document.querySelector(".labels");
        while (labels.scrollWidth > labels.clientWidth && parseFloat(getComputedStyle(labels).fontSize)>20)
          labels.style.fontSize = parseFloat(getComputedStyle(labels).fontSize)-1 + "px";
        if (heading.clientHeight > 294 || labels.scrollWidth > labels.clientWidth) throw Error("Cover text overflow");
      });
      await page.screenshot({path:path.join(web,"static","foyege-"+lang+".png")});
    }
  } finally {await browser.close();}
})();
