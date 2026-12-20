// Keep the article's anchor and query when switching language, including after an in-page jump.
const menu = document.querySelector(".lang-switch");
if (menu) {
  const sync = () => {
    for (const link of menu.querySelectorAll("a[hreflang]")) {
      const language = link.hreflang === "zh-CN" ? "zh" : link.hreflang;
      link.search = location.search.replace(/([?&]lang=)[^&]*/, (_, name) => name + language);
      link.hash = location.hash;
    }
  };
  sync();
  menu.addEventListener("toggle", sync);
  window.addEventListener("hashchange", sync);
  document.addEventListener("click", (event) => {
    if (!menu.contains(event.target)) menu.open = false;
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && menu.open) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
}
