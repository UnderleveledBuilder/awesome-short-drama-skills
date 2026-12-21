// The two texts and all download links also work without JavaScript.
for (const button of document.querySelectorAll(".episode-kit [data-script-copy]")) {
  const text = document.getElementById(button.dataset.scriptCopy);
  if (!text) continue;
  const label = button.textContent;
  let timer;
  button.hidden = false;
  button.setAttribute("aria-live", "polite");
  button.addEventListener("click", async () => {
    clearTimeout(timer);
    try {
      await navigator.clipboard.writeText(text.textContent);
      button.textContent = button.dataset.i18nDone;
    } catch {
      const selection = window.getSelection();
      const range = document.createRange();
      range.selectNodeContents(text);
      selection.removeAllRanges();
      selection.addRange(range);
      button.textContent = button.dataset.i18nManual;
    }
    timer = setTimeout(() => { button.textContent = label; }, 3500);
  });
}
