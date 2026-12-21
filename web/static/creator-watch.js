// Each timestamp also has a direct source link for readers without the embed.
const shelf = document.querySelector(".watch-index");
if (shelf) {
  const frame = shelf.querySelector("iframe");
  const label = shelf.querySelector('[role="status"]');
  const rows = [...shelf.querySelectorAll("[data-video]")];
  function select(row, play = false) {
    for (const item of rows) {
      const selected = row === item;
      item.querySelector("button").setAttribute("aria-pressed", String(selected));
      item.classList.toggle("selected", selected);
    }
    const { video, start } = row.dataset;
    const url = new URL("https://www.youtube-nocookie.com/embed/" + video);
    url.searchParams.set("start", start);
    url.searchParams.set("playsinline", "1");
    if (play) url.searchParams.set("autoplay", "1");
    if (url.href !== frame.src || play) frame.src = url.href;
    label.textContent = row.querySelector("span").textContent + " · " + row.querySelector("h3").textContent;
    if (play || row !== rows[0]) frame.scrollIntoView({block: "center"});
  }
  function jump() {
    const selected = rows.find(row => "#" + row.id === location.hash);
    if (selected || !location.hash) select(selected || rows[0]);
  }
  for (const row of rows) {
    const button = row.querySelector("button");
    button.hidden = false;
    button.addEventListener("click", () => {
      history.replaceState(null, "", "#" + row.id);
      select(row, true);
    });
  }
  window.addEventListener("hashchange", jump);
  window.addEventListener("load", jump, {once: true});
  jump();
}
