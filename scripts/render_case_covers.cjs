// Run after build_site.py. Commit the exports so normal builds need no browser.
const { chromium } = require("playwright");
const path = require("node:path");
const web = path.resolve(__dirname, "../web");
const languages = ["zh", "en", "ja", "ko", "de", "pt-br"];
const films = [
  ["foyege", "Foyege", "Seedance 2.5", "#ffcf55"],
  ["ancestra", "ANCESTRA", "Primordial Soup", "#99e1d6"],
  ["air-head", "Air Head", "shy kids", "#ffa68d"],
];

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({viewport:{width:1200,height:630}});
    await page.route("**/*", async route => {
      const {origin,pathname} = new URL(route.request().url());
      if (origin !== "https://case.test") return route.abort();
      if (pathname.startsWith("/static/")) return route.fulfill({path:path.join(web,pathname)});
      return route.fulfill({path:path.join(web,"dist",pathname,"index.html")});
    });
    for (const [slug, name, credit, accent] of films) for (const lang of languages) {
      const prefix = lang === "zh" ? "" : lang + "/";
      await page.goto("https://case.test/" + prefix + "guides/" + slug + "-ai-film/");
      await page.evaluate(async ({name,credit,accent,slug}) => {
        const times = document.querySelectorAll(".ball-cues tbody th");
        const heading = document.querySelector(".learn-heading h1");
        const labels = slug === "foyege"
          ? Array.from(document.querySelectorAll(".case-fast > a")).slice(0,3).map(x => x.textContent)
          : [document.querySelector(".learn-heading .learn-row a").textContent, credit];
        const caption = slug === "foyege" ? "01:40 – 01:55" : "shortdramaskills.com";
        document.body.innerHTML = '<main class="poster"><div class="mast"><b></b><span>shortdramaskills.com</span></div><div class="frame"></div><div class="foot"><div class="timeline"></div><div class="meta"><span></span><b></b></div></div></main>';
        document.querySelector(".mast b").textContent = name;
        document.querySelector(".frame").append(heading);
        document.querySelector(".meta span").textContent = labels.join("    /    ");
        document.querySelector(".meta b").textContent = caption;
        if (slug !== "foyege") document.querySelector(".mast span").textContent = "AI Film";
        else document.querySelector(".mast b").textContent += "    /    " + credit;
        const timeline = document.querySelector(".timeline");
        const cues = Array.from(times, node => {
          const [a,b] = node.textContent.match(/\d+:\d+/g);
          const seconds = t => Number(t.split(":")[0])*60 + Number(t.split(":")[1]);
          return seconds(b) - seconds(a);
        });
        if (slug === "foyege" && !cues.length) throw Error("Missing timing data");
        if (slug === "foyege") {
          const title = heading.textContent;
          const split = title.match(/^(.*(?:马尔福，|말포이,))\s*(.+)$/);
          if (split) heading.replaceChildren(split[1].replace(/，$/, ""), document.createElement("br"), split[2]);
          // Keep the name of the work intact and break before the question.
          const ja = title.match(/^(『[^』]+』)(.+AI映像は)(なぜ.+)$/);
          if (ja) {
            heading.style.fontSize = "76px";
            heading.replaceChildren(ja[1],document.createElement("br"),ja[2],document.createElement("br"),ja[3]);
          }
          if (title.includes("Female Draco Malfoy")) heading.textContent = title
            .replace("Harry Potter", "Harry\u00a0Potter")
            .replace("Female Draco Malfoy", "Female\u00a0Draco\u00a0Malfoy");
        }
        for (const duration of cues.length ? cues : [4,2,6,3,2]) {
          const bar = document.createElement("i");
          bar.style.flexGrow = duration;
          timeline.append(bar);
        }
        const style = document.createElement("style");
        style.textContent = `
          body {display:block;margin:0}
          .poster {--tint:${accent};box-sizing:border-box;max-width:none;width:1200px;height:630px;background:#101e2b;color:#f7f6ef;display:flex;flex-direction:column;justify-content:space-between;padding:58px 74px}
          .mast,.meta {display:flex;align-items:center;justify-content:space-between;white-space:pre;gap:36px;line-height:1.2}
          .mast {font-size:32px}
          .mast b,.meta b {color:var(--tint);font-variant-numeric:tabular-nums}
          .meta {font-size:30px}
          .meta span {min-width:max-content}
          .poster .frame h1 {font-size:94px;line-height:1.12;max-width:none;color:inherit;margin:0;text-wrap:balance;overflow-wrap:normal;word-break:normal}
          .poster .frame h1:lang(zh) {font-size:84px}
          .poster .frame h1:lang(ko) {word-break:keep-all}
          .timeline {display:flex;gap:8px;height:14px;margin-bottom:32px}
          .timeline i {background:var(--tint)}
          .timeline i:nth-child(even) {opacity:.48}
          .timeline i:nth-child(3) {background:transparent;outline:2px solid var(--tint);outline-offset:-2px}
        `;
        document.head.append(style);
        await document.fonts.ready;
        const fit = (node,limit,floor) => {
          const tooBig = () => node.scrollWidth > node.clientWidth || node.scrollHeight > limit;
          while (tooBig() && parseFloat(getComputedStyle(node).fontSize) > floor)
            node.style.fontSize = parseFloat(getComputedStyle(node).fontSize)-2+"px";
          if (tooBig()) throw Error("Cover text overflow: "+slug);
        };
        fit(heading,312,52);
        fit(document.querySelector(".meta"),56,20);
      }, {name,credit,accent,slug});
      await page.screenshot({path:path.join(web,"static",slug+"-"+lang+".png")});
    }
  } finally {await browser.close();}
})();
