// A real URL for every edit point. Keep the original MP4 as the native player
// source, and only request the file when the visitor plays or asks for a cut.
for (const watch of document.querySelectorAll(".watch-film")) {
  const film = watch.querySelector(".rehearsal video");
  const error = watch.querySelector("[data-watch-error]");
  const links = [...watch.querySelectorAll("#cuts [data-seek]")];
  const rows = [...watch.querySelectorAll(".cut-row")];
  const samples = watch.querySelectorAll(".take-lab video");
  const mark = seconds => {
    const selected = links.filter(link => +link.dataset.seek <= seconds).pop();
    for (const link of links) {
      if (selected === link) link.setAttribute("aria-current", "time");
      else link.removeAttribute("aria-current");
    }
  };
  film.addEventListener("timeupdate", () => mark(film.currentTime));
  film.addEventListener("error", () => { error.hidden = false; });
  film.addEventListener("play", () => {
    for (const sample of samples) sample.pause();
  });
  for (const sample of samples) sample.addEventListener("play", () => film.pause());

  function ready() {
    if (film.readyState >= 2) return Promise.resolve();
    return new Promise((resolve, reject) => {
      function done(event) {
        film.removeEventListener("loadeddata", done);
        film.removeEventListener("error", done);
        if (event.type === "error") reject(new Error("Film unavailable"));
        else resolve();
      }
      film.addEventListener("loadeddata", done);
      film.addEventListener("error", done);
      film.preload = "auto";
      if (film.error || film.networkState === 0) film.load();
    });
  }
  // Some static hosts ignore Range. A completed local copy is seekable there too.
  let buffered;
  async function seekable() {
    await ready();
    if (film.seekable.length && film.seekable.end(0) >= 15) return;
    if (!buffered) {
      buffered = fetch(film.src).then(async response => {
        if (!response.ok) throw new Error("Film unavailable");
        film.src = URL.createObjectURL(await response.blob());
        await ready();
      }).catch(reason => { buffered = null; throw reason; });
    }
    await buffered;
  }
  let request = 0;
  async function jump(seconds, play) {
    const id = ++request;
    film.pause();
    error.hidden = true;
    mark(seconds);
    try {
      await seekable();
      if (id !== request) return;
      film.currentTime = seconds;
      if (play) await film.play();
    } catch {
      if (id === request) error.hidden = false;
    }
  }
  const start = new URLSearchParams(location.search).get("t");
  if (start && /^\d+$/.test(start) && Number(start) < 15) jump(Number(start), false);
  else mark(0);

  for (const link of watch.querySelectorAll("[data-seek]")) {
    link.addEventListener("click", event => {
      if (event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const target = new URL(location.href);
      target.hash = "";
      target.searchParams.set("t", link.dataset.seek);
      history.replaceState(history.state, "", target);
      if (link.closest(".cut-row")) {
        film.scrollIntoView({block: "center"});
        film.focus({preventScroll: true});
      }
      jump(+link.dataset.seek, true);
    });
  }

  for (const button of watch.querySelectorAll("[data-copy-shot]")) {
    button.hidden = false;
    const label = button.textContent;
    let restore;
    button.addEventListener("click", async () => {
      const pre = button.parentElement.querySelector("pre");
      clearTimeout(restore);
      try {
        await navigator.clipboard.writeText(pre.textContent);
        button.textContent = button.dataset.i18nOk;
      } catch {
        const selection = window.getSelection();
        selection.selectAllChildren(pre);
        button.textContent = button.dataset.i18nFailed;
      }
      restore = setTimeout(() => { button.textContent = label; }, 2200);
    });
  }

  const download = watch.querySelector("[data-cut-sheet]");
  download.hidden = false;
  download.addEventListener("click", () => {
    // Stable field names and numeric seconds for import, shot names in the page language.
    const csv = [["shot", "name", "timeline_in_s", "timeline_out_s", "file", "source_in_s", "source_out_s", "fps"]];
    rows.forEach((row, index) => {
      const d = row.dataset;
      const name = row.querySelector("h3 b").textContent.trim();
      const safe = /^[=+@-]/.test(name) ? "'" + name : name;
      csv.push([index + 1, '"' + safe.replaceAll('"', '""') + '"', d.start, d.end,
        "rehearsal-" + (index + 1) + ".mp4", d.in, d.out, 24]);
    });
    const data = "\uFEFF" + csv.map(row => row.join(",")).join("\r\n") + "\r\n";
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([data], {type: "text/csv;charset=utf-8"}));
    link.download = "rehearsal-" + document.documentElement.lang + ".csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  });
}
