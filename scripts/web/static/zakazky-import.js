// Drag & drop podkladov zákaziek. Bez knižníc.
// 1) Stránka Zákazky: priečinky a súbory → náhľad → POST /zakazky/import (každý priečinok = jedna zákazka).
// 2) Ostatné formuláre s <input type="file">: pretiahnuté súbory sa vložia do poľa formulára.
(() => {
  "use strict";

  const skip = (name) => !name || name.startsWith(".") || name.startsWith("~$");

  // Súbory z pretiahnutých položiek aj s cestou v priečinku: [{file, path}].
  async function collect(dataTransfer) {
    const entries = [...dataTransfer.items].map((item) => item.webkitGetAsEntry && item.webkitGetAsEntry()).filter(Boolean);
    if (!entries.length) return [...dataTransfer.files].map((file) => ({file, path: file.name}));
    const out = [];
    const readAll = (reader) => new Promise((resolve, reject) => {
      const all = [];
      const next = () => reader.readEntries((batch) => (batch.length ? (all.push(...batch), next()) : resolve(all)), reject);
      next();
    });
    async function walk(entry, prefix) {
      if (skip(entry.name)) return;
      if (entry.isFile) {
        const file = await new Promise((resolve, reject) => entry.file(resolve, reject));
        out.push({file, path: prefix + entry.name});
      } else if (entry.isDirectory) {
        for (const child of await readAll(entry.createReader())) await walk(child, prefix + entry.name + "/");
      }
    }
    for (const entry of entries) await walk(entry, "");
    return out;
  }

  function dropTarget(element, onFiles) {
    let depth = 0;
    element.addEventListener("dragenter", (event) => { event.preventDefault(); depth++; element.classList.add("is-dragover"); });
    element.addEventListener("dragover", (event) => { event.preventDefault(); event.dataTransfer.dropEffect = "copy"; });
    element.addEventListener("dragleave", () => { if (--depth <= 0) { depth = 0; element.classList.remove("is-dragover"); } });
    element.addEventListener("drop", async (event) => {
      event.preventDefault();
      depth = 0;
      element.classList.remove("is-dragover");
      onFiles(await collect(event.dataTransfer));
    });
  }

  // --- 1) Import zákaziek na stránke Zákazky ------------------------------------
  const zone = document.getElementById("import-zakaziek");
  if (zone) {
    const categories = JSON.parse(zone.dataset.priecinky || "{}");
    const existing = new Set(JSON.parse(zone.dataset.nazvy || "[]"));
    const form = zone.querySelector("form");
    const groupsBox = zone.querySelector("[data-import-groups]");
    const error = zone.querySelector("[data-import-error]");
    const submit = zone.querySelector("[data-import-submit]");
    let groups = []; // [{title, files: [{file, path, category}]}]

    const categoryFromPath = (path) => {
      const parts = path.split("/").slice(1, -1); // priečinky medzi zákazkou a súborom
      return parts.map((p) => p.toLowerCase()).find((p) => p in categories) || "";
    };

    function add(items) {
      const loose = [];
      const byFolder = new Map();
      for (const item of items) {
        if (skip(item.file.name)) continue;
        const slash = item.path.indexOf("/");
        if (slash < 0) { loose.push(item); continue; }
        const folder = item.path.slice(0, slash);
        if (!byFolder.has(folder)) byFolder.set(folder, []);
        byFolder.get(folder).push(item);
      }
      for (const [folder, list] of byFolder) {
        // Priečinok so zákazkami v podpriečinkoch (napr. „Zákazky/V795/…“, „Zákazky/V868/…“):
        // ak je každý súbor v podpriečinku, ktorý nie je druh podkladu, každý podpriečinok je zákazka.
        const second = list.map((item) => item.path.split("/"));
        const nested = second.every((parts) => parts.length >= 3 && !(parts[1].toLowerCase() in categories));
        if (!nested) { groups.push({title: folder, files: list}); continue; }
        const bySub = new Map();
        list.forEach((item, i) => {
          const sub = second[i][1];
          if (!bySub.has(sub)) bySub.set(sub, []);
          bySub.get(sub).push({...item, path: second[i].slice(1).join("/")});
        });
        for (const [sub, items] of bySub) groups.push({title: sub, files: items});
      }
      if (loose.length) groups.push({title: loose[0].file.name.replace(/\.[^.]+$/, ""), files: loose});
      for (const group of groups) for (const f of group.files) f.category ??= categoryFromPath(f.path) || "vykresy";
      render();
    }

    function option(value, label, selected) {
      const o = document.createElement("option");
      o.value = value; o.textContent = label; o.selected = value === selected;
      return o;
    }

    function categorySelect(selected, onChange, label) {
      const select = document.createElement("select");
      select.setAttribute("aria-label", label);
      for (const [key, name] of Object.entries(categories)) select.append(option(key, name, selected));
      select.addEventListener("change", () => onChange(select.value));
      return select;
    }

    const size = (bytes) => bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} kB` : `${(bytes / 1024 / 1024).toFixed(1).replace(".", ",")} MB`;

    function render() {
      groupsBox.replaceChildren();
      groups = groups.filter((g) => g.files.length);
      form.hidden = !groups.length;
      error.hidden = true;
      const n = groups.length;
      submit.textContent = `Založiť ${n} ${n === 1 ? "zákazku" : n <= 4 ? "zákazky" : "zákaziek"}`;
      groups.forEach((group, gi) => {
        const card = document.createElement("fieldset");
        card.className = "import-group";
        const legend = document.createElement("legend");
        legend.textContent = `Nová zákazka ${gi + 1}`;
        const title = document.createElement("input");
        title.value = group.title; title.maxLength = 300; title.required = true;
        title.setAttribute("aria-label", `Názov zákazky ${gi + 1}`);
        const warn = document.createElement("p");
        warn.className = "small import-warn";
        const check = () => {
          group.title = title.value;
          warn.textContent = existing.has(title.value.trim().toLowerCase()) ? "Zákazka s týmto názvom už v EOS je. Ak ide o tú istú, zrušte ju tu a podklady pridajte v jej detaile." : "";
        };
        title.addEventListener("input", check); check();
        const all = categorySelect("", (v) => { group.files.forEach((f) => (f.category = v)); render(); }, `Druh pre všetky súbory zákazky ${gi + 1}`);
        all.prepend(option("", "Nastaviť druh všetkým…", ""));
        const remove = document.createElement("button");
        remove.type = "button"; remove.textContent = "Vynechať zákazku";
        remove.addEventListener("click", () => { groups.splice(gi, 1); render(); });
        const head = document.createElement("div");
        head.className = "import-head";
        head.append(title, all, remove);
        const list = document.createElement("ul");
        list.className = "import-files";
        group.files.forEach((f, fi) => {
          const li = document.createElement("li");
          const name = document.createElement("span");
          name.textContent = f.path.includes("/") ? f.path.slice(f.path.indexOf("/") + 1) : f.path;
          const meta = document.createElement("span");
          meta.className = "muted small"; meta.textContent = size(f.file.size);
          const x = document.createElement("button");
          x.type = "button"; x.className = "import-x"; x.textContent = "×";
          x.setAttribute("aria-label", `Vynechať ${f.file.name}`);
          x.addEventListener("click", () => { group.files.splice(fi, 1); render(); });
          li.append(name, meta, categorySelect(f.category, (v) => (f.category = v), `Druh podkladu ${f.file.name}`), x);
          list.append(li);
        });
        card.append(legend, head, warn, list);
        groupsBox.append(card);
      });
    }

    dropTarget(zone, add);
    zone.querySelector("[data-import-folder]").addEventListener("change", (e) => {
      add([...e.target.files].map((file) => ({file, path: file.webkitRelativePath || file.name})));
      e.target.value = "";
    });
    zone.querySelector("[data-import-files]").addEventListener("change", (e) => {
      add([...e.target.files].map((file) => ({file, path: file.name})));
      e.target.value = "";
    });
    zone.querySelector("[data-import-cancel]").addEventListener("click", () => { groups = []; render(); });

    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (groups.some((g) => !g.title.trim())) { error.textContent = "Každá zákazka musí mať názov."; error.hidden = false; return; }
      const data = new FormData();
      data.append("kto", form.querySelector("[name=kto]").value);
      for (const group of groups) for (const f of group.files) {
        data.append("nazov", group.title.trim());
        data.append("priecinok", f.category);
        data.append("subory", f.file, f.file.name);
      }
      submit.disabled = true; submit.textContent = "Ukladám…";
      try {
        const response = await fetch(form.action, {method: "POST", body: data});
        if (!response.ok) throw new Error((await response.json().catch(() => ({}))).detail || `Chyba ${response.status}`);
        location.assign(response.url);
      } catch (e) {
        error.textContent = `Zákazky sa nepodarilo založiť: ${e.message}`;
        error.hidden = false;
        submit.disabled = false; render();
      }
    });
  }

  // --- 2) Ostatné formuláre so súbormi (Nová zákazka, detail zákazky) ------------------
  for (const input of document.querySelectorAll('form input[type="file"]:not([data-import-folder]):not([data-import-files])')) {
    const target = input.form;
    target.classList.add("drop-form");
    dropTarget(target, (items) => {
      const files = new DataTransfer();
      for (const {file} of items) if (!skip(file.name)) files.items.add(file);
      if (!input.multiple && files.files.length > 1) return;
      input.files = files.files;
      input.dispatchEvent(new Event("change", {bubbles: true}));
    });
  }
})();
