// The translated HTML owns every label and example, including the CSV headers.
(() => {
  "use strict";
  const root = document.querySelector("[data-creator]");
  if (!root) return;
  const find = (sel, node = root) => node.querySelector(sel);
  const all = (sel, node = root) => Array.from(node.querySelectorAll(sel));
  const field = (name, node) => find('[name="' + name + '"]', node);
  const show = (key, value) => { find('[data-result="' + key + '"]').textContent = value; };
  const label = node => find("span", node.parentElement).textContent.trim();
  const language = document.documentElement.lang || "en";
  const number = new Intl.NumberFormat(language, {maximumFractionDigits: 2});
  const money = new Intl.NumberFormat(language, {minimumFractionDigits: 2, maximumFractionDigits: 2});
  const pad = n => String(n).padStart(2, "0");
  const clock = ticks => pad(Math.floor(ticks / 6000)) + ":" + pad(Math.floor(ticks / 100) % 60) + "." + pad(ticks % 100);
  const format = n => number.format(n);

  function models() {
    const cards = all(".ct-model");
    const mode = field("way");
    const query = field("query");
    function filter() {
      const term = query.value.normalize("NFKC").trim().toLowerCase();
      let count = 0;
      for (const card of cards) {
        const name = find("h2", card).textContent + " " + card.dataset.alias;
        card.hidden = (!name.normalize("NFKC").toLowerCase().includes(term) ||
          (mode.value && !card.dataset.ways.split(" ").includes(mode.value)));
        if (!card.hidden) count++;
      }
      show("matches", count);
      find("[data-empty]").hidden = count > 0;
    }
    query.addEventListener("input", filter);
    mode.addEventListener("change", filter);
    find("[data-reset]").addEventListener("click", () => {
      query.value = "";
      mode.value = "";
      filter();
      mode.focus();
    });
    filter();
  }

  if (root.dataset.creator === "video-models") return models();
  const download = find("[data-export]");
  const undo = find("[data-undo]");
  const back = find("[data-back]");
  const list = find(".ct-list");
  const rowTemplate = list && list.firstElementChild.cloneNode(true);
  const next = find("[data-next]");
  const add = find("[data-add]");
  let previous = null;
  let sheet = [];

  function valid() {
    let ok = true;
    let error = false;
    for (const input of all('input[type="number"]:enabled')) {
      const bad = !input.validity.valid || !Number.isFinite(input.valueAsNumber);
      const invalid = bad && (!input.validity.valueMissing || input.validity.badInput);
      input.setAttribute("aria-invalid", String(invalid));
      if (invalid) error = true;
      if (bad) ok = false;
    }
    find(".ct-error").hidden = !error;
    if (!ok) all("[data-result]").forEach(node => { node.textContent = "—"; });
    return ok;
  }

  function budget() {
    const option = field("basis").selectedOptions[0];
    const perClip = option.value === "clip";
    const duration = field("seconds");
    duration.disabled = perClip;
    duration.closest("label").hidden = perClip;
    find("span", field("rate").parentElement).textContent = option.dataset.i18nRate;
    find("span", find('[data-result="billed"]').parentElement).textContent = option.dataset.i18nBilled;
    if (!valid()) return [];

    const n = name => field(name).valueAsNumber;
    const cents = name => Math.round(n(name) * 100);
    const unit = field("unit").value;
    // Hundredths of the billing unit, times a rate in hundred-millionths.
    // The product can exceed Number.MAX_SAFE_INTEGER. Round only the total
    // to cents, so a fractional-cent rate is preserved across all clips.
    const ticks = n("count") * n("takes") * (perClip ? 100 : cents("seconds"));
    const scaledRate = BigInt(Math.round(n("rate") * 100000000));
    const video = Number((BigInt(ticks) * scaledRate + 50000000n) / 100000000n);
    const extra = cents("art") + cents("audio") + cents("edit");
    const amount = value => unit + " " + money.format(value / 100);
    show("total", amount(video + extra));
    show("billed", format(ticks / 100));
    show("generation", amount(video));
    show("extra", amount(extra));
    return [
      ...all("input:enabled,select").map(el =>
        [label(el), el.name === "basis" ? option.textContent : el.value]),
      ...[["billed", ticks / 100], ["generation", video / 100], ["extra", extra / 100],
        ["total", (video + extra) / 100]].map(([key, value]) => [label(find('[data-result="' + key + '"]')), value]),
    ];
  }

  function timeShots() {
    const rows = all(".ct-shot");
    const bar = find(".ct-strip");
    const ok = valid();
    const sheetRows = [[find("[data-id]").textContent, label(field("shot")), label(field("duration")),
      find("[data-start]").textContent, find("[data-end]").textContent]];
    add.disabled = rows.length >= 200;
    bar.replaceChildren();
    let ticks = 0;
    rows.forEach((row, i) => {
      find(".ct-number", row).textContent = pad(i + 1);
      find("[data-remove]", row).disabled = rows.length === 1;
      const range = find("output", row);
      if (!ok) { range.textContent = "—"; return; }
      const length = Math.round(field("duration", row).valueAsNumber * 100);
      range.textContent = clock(ticks) + " – " + clock(ticks + length);
      const piece = document.createElement("span");
      piece.style.flexGrow = length;
      piece.textContent = pad(i + 1);
      bar.append(piece);
      sheetRows.push([i + 1, field("shot", row).value, length / 100, ticks / 100, (ticks + length) / 100]);
      ticks += length;
    });
    if (!ok) return [];
    show("time", clock(ticks));
    show("shots", rows.length);
    show("average", format(ticks / 100 / rows.length));
    return sheetRows;
  }

  function compare() {
    const counts = {same: 0, change: 0, missing: 0};
    const headings = all("label span", find(".ct-pair")).map(n => n.textContent);
    const results = [[find("[data-item]").textContent, ...headings, find("[data-status]").textContent]];
    for (const pair of all("fieldset")) {
      const [a, b] = all("input", pair).map(el => el.value.trim());
      const status = !a || !b ? "missing" : a === b ? "same" : "change";
      counts[status]++;
      pair.dataset.state = status;
      const out = find("output", pair);
      out.textContent = out.getAttribute("data-i18n-" + status);
      results.push([find("legend", pair).textContent.trim(), a, b, out.textContent]);
    }
    for (const key in counts) show(key, counts[key]);
    next.disabled = counts.missing === results.length - 1 && !all(".ct-pair label:last-of-type input").some(n => n.value.trim());
    return results;
  }

  function update() {
    sheet = list ? timeShots() : next ? compare() : budget();
    download.disabled = !sheet.length;
  }

  function csvCell(value) {
    // Quote delimiters and disarm spreadsheet formulas, including pasted
    // values starting with control characters or fullwidth punctuation.
    let text = String(value);
    if (/^[\s\p{Cf}\p{Cc}]*[=+@-]/u.test(text.normalize("NFKC"))) text = "'" + text;
    return '"' + text.replaceAll('"', '""') + '"';
  }
  download.addEventListener("click", () => {
    update();
    if (!sheet.length) return;
    const csv = sheet.map(row => row.map(csvCell).join(",")).join("\r\n");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob(["\ufeff", csv, "\r\n"], {type: "text/csv;charset=utf-8"}));
    link.download = root.dataset.creator + "-" + language + ".csv";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
  });

  function edited() {
    undo.hidden = true;
    if (back) back.hidden = true;
    update();
  }
  root.addEventListener("input", edited);
  root.addEventListener("change", edited);

  if (list) {
    add.addEventListener("click", () => {
      if (list.children.length >= 200) return;
      const row = rowTemplate.cloneNode(true);
      const name = field("shot", row);
      name.placeholder = label(name);
      name.value = "";
      list.append(row);
      edited();
      name.focus();
    });
    list.addEventListener("click", event => {
      const button = event.target.closest("[data-remove]");
      if (!button || list.children.length <= 1) return;
      const row = button.closest(".ct-shot");
      const neighbor = row.nextElementSibling || row.previousElementSibling;
      row.remove();
      edited();
      field("shot", neighbor).focus();
    });
  }

  function snapshot() {
    return all("input,select").map(input => [input.value, input.placeholder]);
  }
  function restore(values) {
    if (list) {
      list.replaceChildren();
      for (let i = 0; i < values.length; i += 2) list.append(rowTemplate.cloneNode(true));
    }
    all("input,select").forEach((input, i) => {
      input.value = values[i][0];
      if (values[i][1] !== undefined) input.placeholder = values[i][1];
    });
    edited();
  }
  if (list && new URLSearchParams(location.search).get("example") === "episode") {
    const rows = all("[data-seconds]", find("#ct-episode").content);
    const shots = rows.map(data => {
      const row = rowTemplate.cloneNode(true);
      const name = field("shot", row);
      name.placeholder = label(name);
      name.value = data.textContent.trim();
      field("duration", row).value = data.dataset.seconds;
      return row;
    });
    list.replaceChildren(...shots);
    find("[data-timing]").hidden = true;
    find("[data-episode]").hidden = false;
  }
  const initial = snapshot();
  find("[data-restore]").addEventListener("click", () => {
    if (!undo.hidden) return;
    previous = snapshot();
    restore(initial);
    undo.hidden = false;
  });
  undo.addEventListener("click", () => restore(previous));
  if (next) {
    next.addEventListener("click", () => {
      previous = snapshot();
      for (const pair of all(".ct-pair")) {
        const [left, right] = all("input", pair);
        left.value = right.value;
        right.value = "";
        left.placeholder = label(left);
        right.placeholder = label(right);
      }
      edited();
      back.hidden = false;
    });
    back.addEventListener("click", () => restore(previous));
  }
  update();
})();
