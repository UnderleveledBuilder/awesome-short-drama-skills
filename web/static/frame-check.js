// Decode the selected video locally. Never read pixels from an external URL.
(() => {
  const form = document.querySelector("[data-frame-check]");
  if (!form || !URL.createObjectURL || !document.createElement("canvas").getContext("2d")) return;
  const field = form.querySelector("input");
  const frames = Array.from(form.querySelectorAll("canvas"));
  const strip = form.querySelector(".frame-results");
  const status = form.querySelector("[role=status]");
  let current;
  function clear() {
    if (current) {
      clearTimeout(current.timer);
      current.video.removeAttribute("src");
      current.video.load();
      URL.revokeObjectURL(current.url);
      current = null;
    }
  }
  field.addEventListener("change", () => {
    clear();
    strip.hidden = true;
    status.textContent = "";
    const file = field.files[0];
    if (!file) return;
    const video = document.createElement("video");
    video.preload = "auto";
    video.muted = true;
    video.playsInline = true;
    const url = URL.createObjectURL(file);
    function fail() {
      if (current?.video !== video) return;
      status.textContent = form.dataset.i18nError;
      clear();
    }
    current = {video, url, timer: setTimeout(fail, 25000)};
    status.textContent = form.dataset.i18nLoading;
    let index = 0;
    let marks;
    video.onerror = fail;
    video.onloadedmetadata = () => {
      if (current?.video !== video) return;
      if (!Number.isFinite(video.duration) || video.duration <= 0 || !video.videoWidth || !video.videoHeight) {
        fail();
        return;
      }
      marks = [0, video.duration / 2, Math.max(0, video.duration - 0.04)];
      video.currentTime = marks[index];
    };
    video.onseeked = () => {
      if (current?.video !== video) return;
      const canvas = frames[index];
      const scale = Math.min(1, 900 / Math.max(video.videoWidth, video.videoHeight));
      canvas.width = Math.max(1, Math.round(video.videoWidth * scale));
      canvas.height = Math.max(1, Math.round(video.videoHeight * scale));
      try {
        canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
      } catch {
        fail();
        return;
      }
      index++;
      if (index < marks.length) {
        video.currentTime = marks[index];
      } else {
        strip.hidden = false;
        status.textContent = "";
        clear();
      }
    };
    video.src = url;
  });
  window.addEventListener("pagehide", clear);
  form.hidden = false;
})();
