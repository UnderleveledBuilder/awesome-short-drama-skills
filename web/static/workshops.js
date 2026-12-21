// Native controls still work when JS is off or the device only allows one video.
for (const lab of document.querySelectorAll(".take-lab")) {
  const videos = [...lab.querySelectorAll("video")];
  const actions = lab.querySelector(".take-actions");
  const help = lab.querySelector(".take-help");
  let run = 0;
  let together = false;
  let tick;
  const mark = (time) => {
    for (const button of actions.querySelectorAll("[data-at]")) {
      button.setAttribute("aria-pressed", String(+button.dataset.at === time));
    }
  };
  const pause = () => {
    run++;
    together = false;
    cancelAnimationFrame(tick);
    for (const video of videos) video.pause();
  };
  // Some servers return the whole MP4 even for a range request. Such a
  // stream plays in Chromium but seeks back to zero. Both local clips are
  // under 2 MB, so make a seekable copy on demand if the server can't seek.
  const buffered = new Map();
  async function seekable(video) {
    await loaded(video);
    if (video.seekable.length && video.seekable.end(0) >= 5) return;
    if (!buffered.has(video)) {
      const load = fetch(video.src).then(async response => {
        if (!response.ok) throw new Error("Sample unavailable");
        video.src = URL.createObjectURL(await response.blob());
        await loaded(video);
      });
      buffered.set(video, load);
    }
    await buffered.get(video);
  }
  async function stopAt(time) {
    pause();
    const token = run;
    help.hidden = true;
    try {
      await Promise.all(videos.map(seekable));
      if (token !== run) return;
      for (const video of videos) video.currentTime = time;
      mark(time);
    } catch {
      if (token === run) help.hidden = false;
    }
  }
  // Wait for both files before starting the shared five-second preview.
  function loaded(video) {
    if (video.readyState >= 2) return Promise.resolve();
    return new Promise((resolve, reject) => {
      const finish = (event) => {
        video.removeEventListener("loadeddata", finish);
        video.removeEventListener("error", finish);
        if (event.type === "error") reject(new Error("Video unavailable"));
        else resolve();
      };
      video.addEventListener("loadeddata", finish);
      video.addEventListener("error", finish);
      video.preload = "auto";
      if (video.networkState === 0) video.load();
    });
  }
  async function preview() {
    pause();
    const token = run;
    help.hidden = true;
    mark(null);
    try {
      await Promise.all(videos.map(seekable));
      if (token !== run) return;
      together = true;
      await Promise.all(videos.map(video => {
        video.muted = true;
        video.currentTime = 0;
        return video.play();
      }));
      function follow() {
        if (token !== run) return;
        const [a,b] = videos;
        if (a.currentTime >= 5 || b.currentTime >= 5) return stopAt(5);
        if (Math.abs(a.currentTime - b.currentTime) > .1 && !b.seeking) b.currentTime = a.currentTime;
        tick = requestAnimationFrame(follow);
      }
      follow();
    } catch {
      if (token === run) {
        pause();
        help.hidden = false;
      }
    }
  }
  actions.querySelector("[data-both]").addEventListener("click", preview);
  for (const button of actions.querySelectorAll("[data-at]")) {
    button.addEventListener("click", () => stopAt(+button.dataset.at));
  }
  for (const video of videos) {
    video.addEventListener("play", () => mark(null));
    video.addEventListener("pause", () => {
      if (together && video.paused) {
        if (video.currentTime >= 5) stopAt(5);
        else pause();
      }
    });
    video.addEventListener("error", () => { help.hidden = false; });
  }
  window.addEventListener("hashchange", pause);
  window.addEventListener("pagehide", pause);
  actions.hidden = false;
}

// Keep the film understandable without JS via the video's native subtitle menu.
for (const player of document.querySelectorAll(".rehearsal video")) {
  const language = document.documentElement.lang;
  const caption = [...player.textTracks].find(track => track.language === language);
  if (caption) caption.mode = "showing";
  const pause = () => player.pause();
  window.addEventListener("hashchange", pause);
  window.addEventListener("pagehide", pause);
}
