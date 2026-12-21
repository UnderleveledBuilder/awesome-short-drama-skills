// The article and every cited URL work offline from the player. Only an
// explicit request to check a source connects to the video host.
const shelf = document.querySelector(".watch-index");
if (shelf) {
  const viewer = shelf.querySelector(".watch-view");
  const frame = viewer.querySelector("iframe");
  const rows = [...shelf.querySelectorAll("#sources [data-video]")];
  for (const row of rows) {
    const button = row.querySelector("button");
    button.hidden = false;
    button.setAttribute("aria-pressed", "false");
    button.addEventListener("click", () => {
      for (const item of rows) {
        item.querySelector("button").setAttribute("aria-pressed", String(row === item));
        item.classList.toggle("selected", row === item);
      }
      const url = new URL("https://www.youtube-nocookie.com/embed/" + row.dataset.video);
      url.search = new URLSearchParams({start: row.dataset.start, playsinline: "1", autoplay: "1"});
      viewer.hidden = false;
      frame.src = url.href;
      viewer.querySelector('[role="status"]').textContent = row.querySelector("span").textContent +
        " · " + row.querySelector("h4").textContent;
      history.replaceState(null, "", "#" + row.id);
      frame.scrollIntoView({block: "center"});
    });
  }
}
