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
  function focusDesk(box) {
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
      const text = box.id === "draft" ? draftForWriter(box.value) : box.value.trim();
      url.hash = "idea=" + encodeURIComponent(text);
      if (event.ctrlKey || event.metaKey || event.shiftKey) window.open(url, "_blank", "noopener");
      else leave(url);
    });
  }
  function pointToDraft(event) {
    if (event?.type === "click" || location.hash === "#draft") {
      modes.find((r) => r.value === "draft").checked = true;
      updateDesk();
      desk.scrollIntoView();
      id("draft").focus({preventScroll: true});
    }
  }
  pointToDraft();
  for (const link of all('a[href="#draft"]')) {
    link.addEventListener("click", pointToDraft);
  }
  window.addEventListener("hashchange", pointToDraft);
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
      try { localStorage.setItem(position(lesson), selected.hash); } catch {}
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
      // The browser cannot follow a fragment while its chapter is hidden.
      if (target && !target.hidden && root.contains(target)) {
        if (event && target.matches("h2, h3")) {
          target.tabIndex = -1;
          target.focus({preventScroll: true});
        }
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
  const completed = (slug) => prefix + "done." + slug;
  const done = one(".learn-complete input");
  const library = all("[data-guide]");
  function refreshProgress() {
    try {
      if (lesson) {
        localStorage.setItem(last, lesson);
        done.checked = localStorage.getItem(completed(lesson)) === "1";
        one(".learn-complete").hidden = false;
        return;
      }
      const recent = localStorage.getItem(last);
      for (const item of library) {
        const slug = item.dataset.guide;
        item.querySelector(".learn-done").hidden = !localStorage.getItem(completed(slug));
        if (slug === recent) {
          const resume = one(".learn-return a");
          resume.href = item.querySelector("a").href;
          const topic = localStorage.getItem(position(slug));
          if (topic && /^#[a-z0-9-]+$/.test(topic)) resume.hash = topic;
          resume.textContent = item.querySelector(".learn-item-title").textContent;
          one(".learn-return").hidden = false;
        }
      }
      for (const route of all(".learn-route")) {
        let count = 0;
        for (const link of route.querySelectorAll("[data-step]")) {
          const checked = !!localStorage.getItem(completed(link.dataset.step));
          link.classList.toggle("is-done", checked);
          if (checked) count++;
        }
        route.querySelector("[data-progress]").textContent = count;
      }
    } catch {
      if (done) one(".learn-complete").hidden = true;
    }
  }
  window.addEventListener("pageshow", refreshProgress);
  if (lesson) {
    done.addEventListener("change", () => {
      try {
        if (done.checked) localStorage.setItem(completed(lesson), "1");
        else localStorage.removeItem(completed(lesson));
      } catch {
        one(".learn-complete").hidden = true;
      }
    });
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
      const current = entries.filter((a) => id(a.hash.slice(1)).getBoundingClientRect().top < 120).at(-1);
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
      row.dataset.guide.replaceAll("-", " "), goals.get(row.dataset.route), row.dataset.sections,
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

// One reader-initiated pass at a time, including the two four-second acting takes.
(() => {
  const board = document.querySelector(".film-board");
  if (!board) return;
  const lab = board.closest(".film-lab");
  const tabs = board.querySelector(".film-tabs");
  const controls = board.querySelector(".film-controls");
  const buttons = Array.from(tabs.querySelectorAll("button"));
  const frames = buttons.map((b) => document.getElementById(b.getAttribute("aria-controls")));
  const marks = tabs.querySelector("input");
  const audio = controls.querySelector("[data-audio]");
  const bridge = controls.querySelector("[data-bridge]");
  const cues = board.querySelector(".film-cues");
  const track = cues.querySelector(".film-track");
  const word = cues.querySelector(".film-word");
  const impact = cues.querySelector(".film-impact");
  const pair = lab.querySelector(".reaction-view");
  const takes = Array.from(pair.querySelectorAll("[data-take]"));
  const scrub = pair.querySelector("input");
  const clock = pair.querySelector("time");
  const phases = Array.from(pair.querySelectorAll(".reaction-time span[hidden]"));
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let playing = null;
  let request, startAt, duration, sound;

  // The noise bed, falling cue and phone tap are locally synthesized effects.
  // No speech API, audio files, microphone or network. No audio context until opt-in.
  function mute() {
    if (sound) sound.close().catch(() => {});
    sound = null;
  }
  function unavailable() {
    mute();
    audio.checked = false;
    audio.disabled = true;
    lab.querySelector(".film-audio-error").hidden = false;
  }
  function phoneHit() {
    // The phone lands 950 ms into shot 4, in both cuts.
    return duration - 6 + .95;
  }
  function tailEnd() {
    return bridge.checked ? 3.4 : 3;
  }
  function syncSound() {
    mute();
    if (!audio.checked || !playing?.dataset.play) return;
    try {
      const ctx = sound = new AudioContext();
      ctx.resume().catch(() => { if (ctx === sound) unavailable(); });
      const rate = ctx.sampleRate;
      // Only three scheduled sources. Seeking or changing sound options drops elapsed samples.
      const epoch = ctx.currentTime - (performance.now() - startAt) / 1000;
      function schedule(at, seconds, sample, loop = false) {
        const end = at + seconds;
        if (epoch + end <= ctx.currentTime) return;
        const buffer = ctx.createBuffer(1, Math.ceil(rate * (loop ? 2.4 : seconds)), rate);
        const data = buffer.getChannelData(0);
        for (let i = 0; i < data.length; i++) data[i] = sample(i / rate);
        const src = ctx.createBufferSource();
        src.buffer = buffer;
        src.loop = loop;
        src.connect(ctx.destination);
        const offset = Math.max(0, ctx.currentTime - epoch - at);
        if (offset < seconds) src.start(epoch + at + offset, offset, seconds - offset);
      }
      const noise = () => Math.random() * 2 - 1;
      const wave = (frequency, t) => Math.sin(2 * Math.PI * frequency * t);
      let soft = 0, rumble = 0, drop = 0;
      schedule(0, duration, () => {
        soft += .22 * (noise() - soft);
        rumble += .014 * (soft - rumble);
        if (Math.random() < 28 / rate) drop = .13;
        drop *= .997;
        return (soft - rumble) * (.074 + drop);
      }, true);
      schedule(tailEnd() - .8, .8, (t) => {
        const env = Math.min(1, t * 28) * Math.min(1, (.8 - t) * 4);
        return env * (.105 * wave(320 - 83 * t, t) + .025 * wave(640 - 166 * t, t));
      });
      schedule(phoneHit(), .28, (t) => .32 * wave(142, t) * Math.exp(-27 * t) +
        .38 * noise() * Math.exp(-139 * t) + .17 * wave(523, t) * Math.exp(-52 * t));
    } catch {
      unavailable();
    }
  }

  function select(index) {
    board.classList.remove("film-ended");
    frames.forEach((frame, i) => {
      frame.hidden = i !== index;
      buttons[i].setAttribute("aria-pressed", String(i === index));
    });
  }
  function pose(frame, phase) {
    frame.querySelectorAll(".reaction-cel").forEach((cel, i) => {
      cel.classList.toggle("is-current", i === phase);
    });
  }
  function phaseAt(t) {
    return [0, .6, 1.2, 2, 2.5, 3].findLastIndex((start) => t >= start);
  }
  function compare(t, which) {
    const phase = phaseAt(t);
    for (const take of takes) {
      if (which === "both" || take.dataset.take === which) pose(take, phase);
    }
    phases.forEach((label, i) => { label.hidden = phase !== i; });
    scrub.value = Math.round(t * 10);
    const reading = t.toFixed(1) + "″ / 4″";
    clock.textContent = reading;
    scrub.setAttribute("aria-valuetext", reading + " · " + phases[phase].textContent);
  }
  function showCues(t) {
    const tapping = t >= phoneHit() && t < phoneHit() + .65;
    const tail = t >= tailEnd() - .8 && t < tailEnd();
    word.classList.toggle("is-on", tail);
    impact.classList.toggle("is-on", tapping);
    track.style.setProperty("--cursor", (t / duration * 100) + "%");
  }
  function setBridge() {
    track.classList.toggle("cross-cut", bridge.checked);
    word.querySelector("span").hidden = !bridge.checked;
    syncSound();
  }
  function stop() {
    if (!playing) return;
    cancelAnimationFrame(request);
    mute();
    playing.textContent = playing.dataset.label;
    playing.setAttribute("aria-pressed", "false");
    playing = null;
    delete board.dataset.cut;
    delete pair.dataset.running;
    showCues(0);
  }
  function start(button) {
    const toggleOff = playing === button;
    stop();
    if (toggleOff) return;
    playing = button;
    playing.textContent = playing.dataset.i18nStop;
    playing.setAttribute("aria-pressed", "true");
    const cut = button.dataset.play;
    const run = button.dataset.run;
    const order = cut === "short" ? [0, 1, 3, 4] : [0, 1, 2, 3, 4];
    const shots = order.map((i) => Number(frames[i].dataset.seconds));
    duration = run ? 4 : shots.reduce((sum, n) => sum + n, 0);
    let cursor = -1, elapsed = 0, lastTick = -1;
    if (run) pair.dataset.running = run;
    else board.dataset.cut = cut;
    startAt = performance.now();
    syncSound();
    function render() {
      const t = Math.min(duration, (performance.now() - startAt) / 1000);
      if (run) {
        const tick = Math.floor(10 * t);
        if (tick !== lastTick) compare(tick / 10, run);
        lastTick = tick;
      } else {
        while (cursor < order.length - 1 && t >= elapsed) {
          select(order[++cursor]);
          elapsed += shots[cursor];
        }
        if (order[cursor] === 2 && !reduced.matches) pose(frames[2], phaseAt(t - 5));
        showCues(t);
      }
      if (t < duration) request = requestAnimationFrame(render);
      else {
        stop();
        if (cut) board.classList.add("film-ended");
      }
    }
    render();
  }
  buttons.forEach((button, index) => {
    button.addEventListener("click", () => {
      stop();
      if (index === 2) pose(frames[2], 4);
      select(index);
    });
    button.addEventListener("keydown", (e) => {
      const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
      if (!step) return;
      e.preventDefault();
      const next = buttons[(index + step + buttons.length) % buttons.length];
      next.focus();
      next.click();
    });
  });
  for (const button of lab.querySelectorAll("[data-play], [data-run]")) {
    button.dataset.label = button.textContent;
    button.setAttribute("aria-pressed", "false");
    button.addEventListener("click", () => start(button));
  }
  function annotate() {
    board.classList.toggle("film-marked", marks.checked);
  }
  function seek() {
    const index = frames.findIndex((frame) => location.hash === "#" + frame.id);
    if (index < 0) return;
    stop();
    select(index);
    board.scrollIntoView();
  }
  board.classList.add("film-interactive");
  controls.hidden = tabs.hidden = cues.hidden = false;
  lab.querySelector(".film-audio-note").hidden = false;
  pair.querySelector(".reaction-controls").hidden = false;
  marks.addEventListener("change", annotate);
  audio.addEventListener("change", syncSound);
  bridge.addEventListener("change", setBridge);
  scrub.addEventListener("input", () => {
    stop();
    compare(Number(scrub.value) / 10, "both");
  });
  window.addEventListener("pageshow", () => {
    audio.checked = false;
    setBridge();
    annotate();
    compare(Number(scrub.value) / 10, "both");
  });
  window.addEventListener("hashchange", () => {
    if (lab.closest(".film-step[hidden]")) stop();
    else seek();
  });
  window.addEventListener("pagehide", stop);
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
  select(0);
  annotate();
  setBridge();
  compare(4, "both");
  seek();
})();
