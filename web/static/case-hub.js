// A shared link never inherits a search, a reader's place, or a text fragment.
(() => {
  const root = document.querySelector(".learn-lesson");
  if (!root) return;
  const canonical = document.querySelector('link[rel="canonical"]').href;
  const heading = root.querySelector("h1").textContent;
  const valid = id => id && /^[a-z0-9-]+$/.test(id) && document.getElementById(id);

  const bookmark = root.querySelector(".case-save");
  const key = "sds.bookmark.foyege";
  function saved() {
    const on = localStorage.getItem(key) === "1";
    bookmark.setAttribute("aria-pressed", String(on));
    bookmark.textContent = on ? bookmark.dataset.i18nSaved : bookmark.dataset.i18nSave;
  }
  if (bookmark) try {
    saved();
    bookmark.hidden = false;
    bookmark.onclick = () => {
      try {
        if (localStorage.getItem(key)) localStorage.removeItem(key);
        else localStorage.setItem(key, "1");
        saved();
      } catch { bookmark.hidden = true; }
    };
  } catch { /* Readers can still copy the permalink. */ }

  function openShot() {
    const target = valid(location.hash.slice(1));
    const shot = target && target.closest(".case-shot");
    if (!shot) return;
    shot.open = true;
    target.scrollIntoView();
  }
  // The existing film reader reveals and scrolls to a new fragment. Support
  // reopening the same shot after a manual collapse without another hashchange.
  root.addEventListener("click", event => {
    const a = event.target.closest("a");
    if (a && a.pathname === location.pathname && a.hash === location.hash &&
        !event.ctrlKey && !event.metaKey && !event.shiftKey) openShot();
  });

  const proto = root.querySelector(".case-actions [data-share=story]");
  for (const topic of root.querySelectorAll(".film-step h3[id]")) {
    const control = proto.cloneNode(true);
    control.dataset.share = topic.id;
    control.classList.add("case-topic");
    control.setAttribute("aria-label", control.textContent + " · " + topic.textContent);
    topic.append(control);
  }
  for (const button of root.querySelectorAll("[data-share]")) {
    const label = button.textContent;
    const id = button.dataset.share;
    const link = new URL(canonical);
    link.searchParams.set("utm_source", "case-share");
    if (id && valid(id)) link.hash = id;
    let timer;
    button.hidden = false;
    button.onclick = async () => {
      const target = valid(id);
      const name = target && (target.querySelector("summary b") || target).firstChild.textContent;
      if (navigator.share) {
        try {
          await navigator.share({title:name ? heading + " · " + name : heading, url:link.href});
          return;
        } catch (err) {
          if (err.name === "AbortError") return;
        }
      }
      try {
        await navigator.clipboard.writeText(link.href);
        button.textContent = button.dataset.i18nOk;
      } catch {
        // A manual fallback for embedded browsers and denied clipboard access.
        window.prompt(button.dataset.i18nFailed, link.href);
        return;
      }
      clearTimeout(timer);
      timer = setTimeout(() => {button.textContent = label;}, 2200);
    };
  }
})();
