// Links and all lessons are present in the HTML. Never send or store the reader's text.
(() => {
  const root = document.querySelector(".learning");
  if (!root) return;
  root.classList.add("learn-ready");
  const one = (selector) => root.querySelector(selector);
  const all = (selector) => Array.from(root.querySelectorAll(selector));
  const id = (name) => document.getElementById(name);

  const desk = one(".learn-desk");
  const modes = all('[name="mode"]');
  const warning = one(".learn-too-long");
  const activeBox = () => id(modes.find((r) => r.checked).value);
  const hasDraft = () => modes.some((r) => id(r.value).value);
  function protectDraft(event) {
    event.preventDefault();
    event.returnValue = true;
  }
  function syncProtection() {
    // Switching modes can leave a draft in the hidden box.
    if (hasDraft()) window.addEventListener("beforeunload", protectDraft);
    else window.removeEventListener("beforeunload", protectDraft);
  }
  function openDetails(target) {
    for (let node = target?.parentElement; node; node = node.parentElement) {
      if (node.matches(".guide-notes, .guide-editor")) node.open = true;
    }
  }
  function followFragment() {
    const target = id(location.hash.slice(1));
    if (!target || !target.closest(".guide-editor, .guide-notes")) return;
    openDetails(target);
    if (target.closest("details") === target) target.open = true;
    target.scrollIntoView();
  }
  window.addEventListener("hashchange", followFragment);
  followFragment();
  function focusDesk(box) {
    openDetails(box);
    const focus = () => {
      desk.scrollIntoView();
      box.focus({preventScroll: true});
    };
    // In the film course the editor lives in the screenplay step.
    if (desk.closest(".film-step[hidden]")) {
      window.addEventListener("hashchange", focus, {once: true});
      location.hash = "write";
    } else focus();
  }
  function leave(url) {
    // Explicit transfer or confirmed language switch: avoid a second, generic prompt.
    // Re-arm on pageshow (back/forward) or if this navigation is interrupted.
    window.removeEventListener("beforeunload", protectDraft);
    setTimeout(syncProtection, 0);
    location.assign(url);
  }
  document.querySelector(".lang-switch")?.addEventListener("click", (event) => {
    const link = event.target.closest("a[hreflang]");
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || !hasDraft()) return;
    event.preventDefault();
    link.closest("details").open = false;
    if (link.hasAttribute("aria-current")) return;
    if (window.confirm(desk.dataset.i18nLeave)) leave(link.href);
    else {
      if (!activeBox().value) modes.find((r) => id(r.value).value).checked = true;
      updateDesk();
      if (desk.closest(".film-step[hidden]")) focusDesk(activeBox());
      else activeBox().focus();
    }
  });
  // Keep the receiving app's contract/material.ts (looksWritten) in sync. Short
  // drafts in any language can opt in to the existing action-line convention.
  function draftForWriter(text) {
    const t = text.trim();
    if (!t || t.length > 300) return text;
    const lines = t.split("\n").filter((line) => line.trim());
    if (/^\s*△/m.test(t)) {
      // A single action line needs two non-empty lines on the receiving end.
      return lines.length === 1 && t.length > 1 ? text.replace(/^(\s*△)/, "$1\n") : text;
    }
    if (lines.length >= 2) {
      if (/【场景|^\s*(?:第\s*[0-9一二三四五六七八九十百]+\s*场|场\s*[0-9一二三四五六七八九十]+[：:]|\d+\s*-\s*\d+\s*[日夜晨昏]|INT\.|EXT\.|内景|外景)/m.test(t)) return text;
      if (/^\s*(?:镜头\s*\d+|分镜\s*\d+|Shot\s+\d+)/im.test(t)) return text;
      if ((t.match(/^\s*#*\s*(?:第\s*[0-9一二三四五六七八九十百]+\s*集|Episode\s+\d+)/gim) ?? []).length >= 2) return text;
      const spoken = lines.filter((line) =>
        /^\s*[\p{Script=Han}A-Za-z·]{1,8}(?:[（(][^）)]{0,12}[）)])?\s*[：:]\s*\S/u.test(line) &&
        !/^\s*(?:要求|备注|注意|标题|片名|人物|时长|集数|场景|类型|题材|风格)\s*[：:]/.test(line));
      if (spoken.length >= 2) return text;
    }
    return "△\n" + text;
  }
  function updateDesk() {
    syncProtection();
    const box = activeBox();
    for (const panel of all("[data-mode]")) panel.hidden = panel.dataset.mode !== box.id;
    const text = box.value.trim();
    // The destination takes #idea= for both a sentence and material. Attach it only
    // to an explicit navigation, never to the current URL or the page's DOM.
    // The receiver slices the decoded fragment at 30,000 UTF-16 code units.
    // Include original whitespace and any added line in the count for a draft.
    warning.hidden = (box.id === "draft" ? draftForWriter(box.value) : text).length <= 30000;
    box.setAttribute("aria-invalid", String(!warning.hidden));
    one('[data-copy="work"]').disabled = !text;
  }
  for (const radio of modes) radio.addEventListener("change", updateDesk);
  one(".learn-mode").hidden = false;
  desk.addEventListener("input", updateDesk);
  for (const panel of all("[data-mode]")) {
    const link = panel.querySelector("a");
    link.addEventListener("click", (event) => {
      event.preventDefault();
      const box = panel.querySelector("textarea");
      if (!box.value.trim() || !warning.hidden) {
        box.focus();
        return;
      }
      const url = new URL(link.href);
      const source = new URLSearchParams(location.search).get("from");
      if (box.id === "draft" && !root.dataset.lesson && /^(sds-home-material|sds-video-[a-z0-9-]{1,30})$/.test(source)) {
        url.searchParams.set("from", source);
      }
      if (root.querySelector(".learn-heading .case-share") &&
          new URLSearchParams(location.search).get("utm_source") === "case-share") {
        url.searchParams.set("from", url.searchParams.get("from") + "-share");
      }
      const text = box.id === "draft" ? draftForWriter(box.value) : box.value.trim();
      url.hash = "idea=" + encodeURIComponent(text);
      if (event.ctrlKey || event.metaKey || event.shiftKey) window.open(url, "_blank", "noopener");
      else leave(url);
    });
  }
  function pointToDesk(event) {
    const mode = (event?.currentTarget?.hash || location.hash).slice(1);
    if (mode !== "idea" && mode !== "draft") return;
    openDetails(desk);
    modes.find((r) => r.value === mode).checked = true;
    updateDesk();
    desk.scrollIntoView();
    id(mode).focus({preventScroll: true});
  }
  pointToDesk();
  for (const link of all('a[href="#draft"], a[href="#idea"]')) {
    link.addEventListener("click", pointToDesk);
  }
  window.addEventListener("hashchange", pointToDesk);
  window.addEventListener("pageshow", updateDesk);
  updateDesk();

  for (const button of all("[data-edit]")) {
    button.hidden = false;
    button.addEventListener("click", () => {
      const text = id(button.dataset.edit).innerText;
      // Editing an example must not replace even a selection in a reader's own draft.
      if (button.dataset.edit !== "example") modes.find((r) => r.value === "draft").checked = true;
      const box = activeBox();
      const end = box.value.length;
      box.setRangeText((end ? "\n\n" : "") + text, end, end, "end");
      updateDesk();
      focusDesk(box);
    });
  }
  for (const button of all("[data-copy]")) {
    const label = button.textContent;
    button.setAttribute("aria-live", "polite");
    let timer;
    button.hidden = false;
    button.addEventListener("click", async () => {
      const boxes = button.dataset.copy === "work" ? [activeBox()] : button.dataset.copy.split(" ").map(id);
      const text = boxes.map((box) => box instanceof HTMLTextAreaElement ? box.value : box.innerText).join("\n\n");
      try {
        await navigator.clipboard.writeText(text);
        button.textContent = button.dataset.i18nOk;
      } catch {
        // A non-secure preview or a blocked clipboard still allows normal selection.
        if (boxes.length > 1) {
          // Non-adjacent prompt blocks cannot form a single browser selection.
          const selection = document.createElement("textarea");
          selection.readOnly = true;
          selection.value = text;
          selection.rows = 5;
          selection.setAttribute("aria-label", label);
          button.closest(".learn-excerpt").append(selection);
          selection.focus();
          selection.select();
          selection.addEventListener("blur", () => selection.remove(), {once: true});
        } else if (boxes[0] instanceof HTMLTextAreaElement) boxes[0].select();
        else window.getSelection().selectAllChildren(boxes[0]);
        button.textContent = button.dataset.i18nFailed;
      }
      clearTimeout(timer);
      timer = setTimeout(() => { button.textContent = label; }, 2200);
    });
  }

  // Progressive enhancement of the course's native disclosures and fragment links.
  function filmCourse(toc, mobile) {
    const steps = all(".film-step");
    const landing = steps.find((step) => step.dataset.chapter === "texture") || steps[0];
    const groups = all(".film-tree [data-step-id]");
    const search = toc.querySelector('input[type="search"]');
    const empty = toc.querySelector("[data-tree-empty]");
    const label = document.createElement("span");
    toc.querySelector("summary").append(label);
    const fold = (s) => s.normalize("NFKD").replace(/\p{Diacritic}/gu, "").toLowerCase();
    // A reader may know a symptom, but not the name of the technique.
    const terms = {
      casting: "角色设计 角色形象设计 人物形象 试镜 选角 定妆 造型 人设 马尔芙 character design casting wardrobe",
      models: "模型 图生视频 即梦 seedance 可灵 kling 万相 wan 海螺 hailuo minimax grok veo runway 选模型",
      texture: "画质 电影感 电影质感 画面质感 cinematic Filmlook",
      skin: "蜡像 蜡脸 磨皮 毛孔 塑料感 塑料皮肤 waxy Hautstruktur 蝋人形 밀랍 cera",
      light: "打光 布光 光线 光影 光比 lighting 照明 조명 Beleuchtung iluminação",
      "image-prompt": "生图 文生图 图片提示词 photorealistic",
      motion: "图生视频 动作提示词 image-to-video",
      "quality-check": "换脸 变脸 崩脸 脸崩 模糊 发糊 画面糊 闪烁 blur flicker ぼやけ 흐릿 unscharf desfocado",
      "shot-lab": "分镜 故事板 storyboard 絵コンテ 콘티 decupagem",
      "camera-move": "运镜 镜头运动 推镜头 拉远 Kamerabewegung",
      performance: "僵硬 眼神 微表情 acting",
      editing: "剪辑 剪片 音效 音频 声音",
      grade: "调色 色差 色温 grading",
    };
    const topics = groups.map((group) => {
      const links = Array.from(group.querySelectorAll("a"));
      const headings = links.map((link) => id(link.hash.slice(1)));
      const title = Array.from(group.querySelector("summary").children, (el) => el.textContent.trim()).join(" ");
      // Index each heading up to the next one. A match in the article should
      // land at its own section, not the chapter intro or the adjacent pager.
      const items = links.map((link, index) => {
        const heading = headings[index];
        const range = document.createRange();
        const step = heading.closest(".film-step");
        range.selectNodeContents(step);
        range.setStartBefore(heading);
        const end = headings[index + 1] || step.querySelector(".step-pager");
        if (end) range.setEndBefore(end);
        const aliases = terms[heading.id]?.split(" ").map(fold) || [];
        const name = fold([index ? "" : title, link.textContent, heading.id.replaceAll("-", " ")].join(" "));
        const text = fold([title, range].join(" "));
        return {link, heading, name, text, aliases};
      });
      return {group, items, title};
    });
    let active, previous, opened;
    function filter() {
      const query = fold(search.value).trim();
      const words = query.split(/\s+/);
      if (query && !opened) opened = new Set(groups.filter((g) => g.open));
      // Prefer the lesson about the term to passing mentions in other steps.
      const matches = (item, body) => words.every((word) => item.name.includes(word) ||
        item.aliases.some((alias) => word.includes(alias)) || (body && item.text.includes(word)));
      const useBody = !topics.some(({items}) => items.some((item) => matches(item, false)));
      for (const {group, items} of topics) {
        for (const item of items) item.link.closest("li").hidden = !matches(item, useBody);
        group.hidden = !group.querySelector("li:not([hidden])");
        group.open = query ? !group.hidden : opened?.has(group) ?? group.open;
      }
      if (!query) opened = null;
      empty.hidden = groups.some((group) => !group.hidden);
    }
    search.hidden = false;
    search.addEventListener("input", filter);
    search.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.isComposing && search.value.trim()) {
        toc.querySelector("details:not([hidden]) li:not([hidden]) a")?.click();
      }
    });
    toc.addEventListener("keydown", (event) => {
      if (event.key !== "Escape" || event.isComposing) return;
      event.preventDefault();
      if (search.value) {
        search.value = "";
        filter();
        search.focus();
      } else if (mobile.matches) {
        toc.open = false;
        toc.querySelector("summary").focus();
      }
    });

    // On a phone, opening the index should reveal the whole route first.
    toc.addEventListener("toggle", () => {
      if (mobile.matches && toc.open) toc.scrollIntoView();
    });
    for (const group of groups) {
      group.addEventListener("toggle", () => {
        if (mobile.matches && toc.open && group.open && !opened) {
          group.querySelector("a").scrollIntoView({block: "nearest"});
        }
      });
    }
    function layoutGroups() {
      for (const group of groups) group.open = !mobile.matches && group === active.group;
    }
    function mark() {
      // A short final section cannot always scroll all the way up.
      const end = Math.ceil(scrollY + innerHeight) >= document.documentElement.scrollHeight;
      const item = active.items.filter(({heading}) => heading.getBoundingClientRect().top < (end ? innerHeight : 100)).at(-1);
      const selected = (item || active.items[0]).link;
      if (previous === selected) return;
      previous?.removeAttribute("aria-current");
      selected.setAttribute("aria-current", "location");
      previous = selected;
      // Store the heading ID only. Never collect searches, URL parameters or text.
      try {
        const shot = id(location.hash.slice(1))?.closest(".case-shot");
        localStorage.setItem(position(lesson), shot ? "#" + shot.id : selected.hash);
      } catch {}
    }
    function reveal(event) {
      const target = id(location.hash.slice(1));
      const step = target?.closest(".film-step") || (target?.closest("#practice") ? steps.at(-1) : landing);
      for (const section of steps) section.hidden = section !== step;
      active = topics.find(({group}) => group.dataset.stepId === step.dataset.chapter);
      label.textContent = active.title;
      if (opened) {
        search.value = "";
        filter();
      }
      for (const group of groups) group.classList.toggle("is-active", group === active.group);
      layoutGroups();
      if (mobile.matches) toc.open = false;
      // A new shot can have the same default reading chapter as the last one.
      previous?.removeAttribute("aria-current");
      previous = undefined;
      // The browser cannot follow a fragment while its chapter is hidden.
      if (target && !target.hidden && root.contains(target)) {
        if (event && target.matches("h2, h3")) {
          target.tabIndex = -1;
          target.focus({preventScroll: true});
        }
        if (target.closest(".case-shot")) target.closest(".case-shot").open = true;
        target.scrollIntoView();
      }
      mark();
    }
    toc.addEventListener("click", (event) => {
      const link = event.target.closest("a");
      if (link && link.hash === location.hash && !event.ctrlKey && !event.metaKey && !event.shiftKey) reveal(event);
    });
    reveal();
    mobile.addEventListener("change", () => { if (!opened) layoutGroups(); });
    window.addEventListener("hashchange", reveal);
    window.addEventListener("scroll", mark, {passive: true});
  }

  const lesson = root.dataset.lesson;
  const prefix = "sds.guides.";
  const last = prefix + "last";
  const position = (slug) => prefix + "topic." + slug;
  const library = all("[data-guide]");
  function recentPage() {
    try {
      if (lesson) {
        localStorage.setItem(last, lesson);
        return;
      }
      const saved = one(".case-saved");
      if (saved) saved.hidden = localStorage.getItem("sds.bookmark.foyege") !== "1";
      const recent = localStorage.getItem(last);
      const item = library.find(row => row.dataset.guide === recent);
      if (!item) return;
      const resume = one(".learn-return a");
      resume.href = item.querySelector("a").href;
      const topic = localStorage.getItem(position(recent));
      if (topic && /^#[a-z0-9-]+$/.test(topic)) resume.hash = topic;
      resume.textContent = item.querySelector(".learn-item-title").textContent;
      one(".learn-return").hidden = false;
    } catch { /* Private browsing can disable local storage. */ }
  }
  window.addEventListener("pageshow", recentPage);
  if (lesson) {
    const toc = one(".learn-toc details");
    const mobile = matchMedia("(max-width: 900px)");
    const layout = () => { toc.open = !mobile.matches; };
    layout();
    mobile.addEventListener("change", layout);
    if (one(".film-tree")) return filmCourse(toc, mobile);
    const entries = all('.learn-toc a[href^="#"]').filter((link) => id(link.hash.slice(1)));
    toc.addEventListener("click", (event) => {
      if (mobile.matches && event.target.closest("a")) toc.open = false;
    });
    let waiting = false;
    const updateSection = () => {
      const current = entries.filter((a) => id(a.hash.slice(1)).getClientRects().length && id(a.hash.slice(1)).getBoundingClientRect().top < 120).at(-1);
      for (const a of entries) {
        if (a === current) a.setAttribute("aria-current", "location");
        else a.removeAttribute("aria-current");
      }
      waiting = false;
    };
    updateSection();
    window.addEventListener("scroll", () => {
      if (!waiting) requestAnimationFrame(updateSection);
      waiting = true;
    }, { passive: true });
    return;
  }

  const controls = one(".learn-filter");
  const query = controls.querySelector("input");
  const { stage, kind } = controls.elements;
  const normalize = (s) => s.normalize("NFKC").toLowerCase();
  // Search terms, not display labels. A term typed in another language also works.
  const aliases = {
    video: "图生视频 视频生成 image-to-video image to video",
    casting: "角色设计 人物形象 选角 casting character design wardrobe",
    storyboard: "storyboard storyboards storyboarding shot list shotlist decupagem roteiro visual " +
      "分镜 分鏡 分镜脚本 分鏡腳本 故事板 絵コンテ ストーリーボード 스토리보드 스토리 보드 콘티",
  };
  const goals = new Map(Array.from(stage.options, (option) => {
    const key = option.value;
    const prompt = key && id(key)?.querySelector("summary b")?.textContent;
    return [key, [option.text, prompt, aliases[key]].join(" ")];
  }));
  const items = library.map((row) => ({
    row, text: normalize([
      row.querySelector(".learn-item-title").textContent, row.querySelector(".learn-outcome").textContent,
      row.dataset.guide.replaceAll("-", " "), goals.get(row.dataset.route), row.dataset.sections, row.dataset.terms,
    ].join(" ")),
    kind: row.closest("section").id,
  }));
  function filter() {
    const words = normalize(query.value).trim().split(/\s+/);
    let count = 0;
    for (const item of items) {
      item.row.hidden = !!((stage.value && item.row.dataset.route !== stage.value) ||
        (kind.value && item.kind !== kind.value) || !words.every((part) => item.text.includes(part)));
      if (!item.row.hidden) count++;
    }
    for (const section of all("[data-category]")) section.hidden = !section.querySelector("li:not([hidden])");
    one("[data-count]").textContent = count;
    one(".learn-empty").hidden = count !== 0;
    history.replaceState({ ...history.state, learn: [query.value, stage.value, kind.value] }, "");
  }
  controls.hidden = false;
  controls.addEventListener("input", filter);
  controls.addEventListener("submit", (event) => event.preventDefault());
  controls.addEventListener("reset", (event) => {
    event.preventDefault();
    query.value = stage.value = kind.value = "";
    query.focus();
    filter();
  });
  window.addEventListener("pageshow", () => {
    if (history.state?.learn) [query.value, stage.value, kind.value] = history.state.learn;
    filter();
  });
  function openRoute() {
    const target = id(location.hash.slice(1));
    if (target?.matches(".learn-route")) target.open = true;
  }
  openRoute();
  window.addEventListener("hashchange", openRoute);
})();
