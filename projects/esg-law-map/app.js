(function () {
  const VISIT_KEY = "esg-law-map:lastVisit";
  const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

  const mapSlot = document.getElementById("map-slot");
  const panel = document.getElementById("panel");
  const detail = document.getElementById("detail");
  const listEl = document.getElementById("jurisdiction-list");
  const searchEl = document.getElementById("jurisdiction-search");
  const visitEl = document.getElementById("visit-banner");
  const layerNote = document.getElementById("layer-note");
  const hoverName = document.getElementById("hover-name");

  let data = null;
  let svg = null;
  let selectedId = null;
  let query = "";
  let previousVisit = null;

  function esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[ch]));
  }

  function parseDay(iso) {
    const ms = Date.parse(iso);
    return Number.isNaN(ms) ? null : ms;
  }

  function formatDay(iso) {
    const parts = String(iso).slice(0, 10).split("-");
    if (parts.length !== 3) return iso;
    const month = MONTHS[Number(parts[1]) - 1];
    if (!month) return iso;
    return Number(parts[2]) + " " + month + " " + parts[0];
  }

  function laws() {
    return data.items.filter((item) => item.layer === "laws");
  }

  function jurisdiction(id) {
    return data.jurisdictions.find((item) => item.id === id);
  }

  function itemsFor(id) {
    return laws()
      .filter((item) => item.jurisdictionId === id)
      .slice()
      .sort((a, b) => String(b.updatedAt).localeCompare(String(a.updatedAt)));
  }

  function isRecent(item) {
    return String(item.updatedAt) >= data.recentSince;
  }

  function isNew(item) {
    if (!previousVisit) return false;
    const updated = parseDay(item.updatedAt);
    return updated !== null && updated > previousVisit;
  }

  function coveredIso() {
    const map = new Map();
    data.jurisdictions.forEach((entry) => {
      if (entry.kind !== "country") return;
      if (!itemsFor(entry.id).length) return;
      entry.mapIds.forEach((iso) => map.set(iso, entry.id));
    });
    return map;
  }

  function recentIso() {
    const set = new Set();
    data.jurisdictions.forEach((entry) => {
      if (!itemsFor(entry.id).some(isRecent)) return;
      entry.mapIds.forEach((iso) => set.add(iso));
    });
    return set;
  }

  function newIso() {
    const set = new Set();
    data.jurisdictions.forEach((entry) => {
      if (!itemsFor(entry.id).some(isNew)) return;
      entry.mapIds.forEach((iso) => set.add(iso));
    });
    return set;
  }

  function entryForShape(iso) {
    const own = data.jurisdictions.find((entry) => entry.kind === "country" && entry.mapIds.includes(iso) && itemsFor(entry.id).length);
    if (own) return own;
    const eu = jurisdiction("eu");
    if (eu && eu.mapIds.includes(iso)) return eu;
    return null;
  }

  function paintMap() {
    if (!svg) return;
    const covered = coveredIso();
    const recent = recentIso();
    const fresh = newIso();
    const current = selectedId ? jurisdiction(selectedId) : null;
    svg.querySelectorAll("[data-iso3]").forEach((shape) => {
      const iso = shape.getAttribute("data-iso3");
      shape.classList.toggle("has-entry", covered.has(iso) || (jurisdiction("eu") || { mapIds: [] }).mapIds.includes(iso));
      shape.classList.toggle("recent", recent.has(iso));
      shape.classList.toggle("is-new", fresh.has(iso));
      const inSelection = current ? current.mapIds.includes(iso) : false;
      shape.classList.toggle("active", Boolean(current && current.kind === "country" && inSelection));
      shape.classList.toggle("eu-on", Boolean(current && current.id === "eu" && inSelection));
      shape.setAttribute("tabindex", "-1");
      const entry = entryForShape(iso);
      const name = shape.getAttribute("data-name");
      shape.setAttribute("role", "button");
      shape.setAttribute("aria-label", entry ? name + ". Open " + entry.name : name + ". No curated laws in this edition");
    });
  }

  function renderVisit() {
    const fresh = laws().filter(isNew);
    const places = new Set(fresh.map((item) => item.jurisdictionId));
    visitEl.classList.toggle("new", fresh.length > 0);
    if (!previousVisit) {
      visitEl.innerHTML = "<span class=\"dot\"></span><p><strong>First visit on this browser.</strong> Laws that change after today will be marked as new the next time you open the map. Countries in dark green already have a recent update in this edition.</p>";
      return;
    }
    const when = formatDay(new Date(previousVisit).toISOString());
    if (!fresh.length) {
      visitEl.innerHTML = "<span class=\"dot\"></span><p><strong>No new laws</strong> since your last visit on " + esc(when) + ".</p>";
      return;
    }
    visitEl.innerHTML = "<span class=\"dot\"></span><p><strong>" + fresh.length + " " + (fresh.length === 1 ? "law" : "laws") + " new</strong> since your last visit on " + esc(when) + ", across " + places.size + " " + (places.size === 1 ? "jurisdiction" : "jurisdictions") + ".</p>";
  }

  function renderList() {
    const needle = query.trim().toLowerCase();
    const rows = data.jurisdictions.filter((entry) => {
      if (!itemsFor(entry.id).length) return false;
      if (!needle) return true;
      return (entry.name + " " + (entry.iso2 || "")).toLowerCase().includes(needle);
    });
    if (!rows.length) {
      listEl.innerHTML = "<p class=\"empty\">No jurisdiction matches that search.</p>";
      return;
    }
    listEl.innerHTML = rows.map((entry) => {
      const count = itemsFor(entry.id).length;
      const fresh = itemsFor(entry.id).filter(isNew).length;
      const tag = fresh ? "<span class=\"badge\">" + fresh + " new</span>" : "<small>" + count + "</small>";
      return "<button type=\"button\" class=\"jurisdiction\" data-id=\"" + esc(entry.id) + "\" aria-pressed=\"" + (selectedId === entry.id) + "\"><span>" + esc(entry.name) + "</span>" + tag + "</button>";
    }).join("");
  }

  function sourceLinks(item) {
    return item.sources.map((source) => "<a href=\"" + esc(source.url) + "\" rel=\"noopener noreferrer\">" + esc(source.label) + "</a>").join(" · ");
  }

  function proBlock(item) {
    const obligations = item.detail.obligations.map((line) => "<li>" + esc(line) + "</li>").join("");
    const history = item.detail.history.map((line) => "<li><strong>" + esc(formatDay(line.date)) + ".</strong> " + esc(line.event) + "</li>").join("");
    return "<section class=\"pro\">" +
      "<div class=\"pro-label\"><span>Deeper detail</span><span class=\"pro-badge\">Pro</span></div>" +
      "<div class=\"pro-body\" aria-hidden=\"true\"><p>" + esc(item.detail.breakdown) + "</p><ul>" + obligations + "</ul><ul>" + history + "</ul></div>" +
      "<div class=\"pro-lock\"><p>The full breakdown, obligations and history are the Pro brief.</p><button type=\"button\" class=\"pro-cta\">Preview only — Pro is not for sale</button><p class=\"fine\">No account and no payment. The free summary above is the whole of the open record.</p></div>" +
      "</section>";
  }

  function renderPanel() {
    const entry = selectedId ? jurisdiction(selectedId) : null;
    if (!entry) {
      detail.innerHTML = "<p class=\"panel-kicker\">Laws and regulations</p><h2>Choose a jurisdiction</h2><p class=\"empty\">Select a highlighted country, the Singapore dot, or the European Union. The open record is the headline, a short summary, the date, the status, and the official source.</p>";
      return;
    }
    const items = itemsFor(entry.id);
    const freshCount = items.filter(isNew).length;
    const also = (entry.alsoSee || []).map((id) => {
      const other = jurisdiction(id);
      return other ? "<button type=\"button\" data-id=\"" + esc(other.id) + "\">Also read " + esc(other.name) + "</button>" : "";
    }).join("");
    const cards = items.map((item) => {
      const fresh = isNew(item) ? "<span class=\"badge\">New since your last visit</span>" : "";
      return "<article class=\"law\" id=\"" + esc(item.id) + "\">" +
        "<div class=\"meta\"><span class=\"status " + esc(item.status) + "\">" + esc(item.statusLabel) + "</span>" + fresh + "<span>" + esc(item.dateLabel) + " · " + esc(formatDay(item.date)) + "</span></div>" +
        "<h3>" + esc(item.name) + "</h3>" +
        "<p class=\"headline\">" + esc(item.headline) + "</p>" +
        "<p class=\"summary\">" + esc(item.summary) + "</p>" +
        "<p class=\"meta\">" + esc(item.citation) + "</p>" +
        "<p class=\"meta\">" + sourceLinks(item) + "</p>" +
        proBlock(item) +
        "</article>";
    }).join("");
    detail.innerHTML = "<p class=\"panel-kicker\">" + esc(entry.kind === "supranational" ? "Union law" : "Country") + (freshCount ? " · " + freshCount + " new" : "") + "</p>" +
      "<h2>" + esc(entry.name) + "</h2>" +
      "<p class=\"summary\">" + esc(entry.blurb) + "</p>" +
      (also ? "<p class=\"also\">" + also + "</p>" : "") +
      cards;
    if (window.matchMedia("(max-width: 860px)").matches) {
      detail.scrollIntoView({ behavior: "auto", block: "start" });
    }
  }

  function select(id) {
    selectedId = id;
    if (location.hash !== "#" + id) history.replaceState(null, "", "#" + encodeURIComponent(id));
    paintMap();
    renderList();
    renderPanel();
  }

  function bind() {
    listEl.addEventListener("click", (event) => {
      const button = event.target.closest("[data-id]");
      if (!button) return;
      select(button.getAttribute("data-id"));
    });
    panel.addEventListener("click", (event) => {
      const jump = event.target.closest("[data-id]");
      if (jump) {
        select(jump.getAttribute("data-id"));
        return;
      }
      if (event.target.classList.contains("pro-cta")) {
        const fine = event.target.parentElement.querySelector(".fine");
        if (fine) fine.textContent = "This edition does not take payment. The locked brief stays closed.";
      }
    });
    searchEl.addEventListener("input", () => {
      query = searchEl.value;
      renderList();
    });
    document.querySelectorAll(".layer").forEach((button) => {
      button.addEventListener("click", () => {
        const status = button.getAttribute("data-status");
        if (status === "coming_soon") {
          layerNote.textContent = button.getAttribute("data-label") + " is not in this edition. Each record already has a layer field, so a later edition can add it without changing the map.";
          layerNote.classList.add("show");
          return;
        }
        layerNote.classList.remove("show");
      });
    });
    svg.addEventListener("click", (event) => {
      const shape = event.target.closest("[data-iso3]");
      if (!shape) return;
      const entry = entryForShape(shape.getAttribute("data-iso3"));
      if (entry) {
        select(entry.id);
        return;
      }
      selectedId = null;
      paintMap();
      renderList();
      hoverName.textContent = shape.getAttribute("data-name");
      detail.innerHTML = "<p class=\"panel-kicker\">Not in this edition</p><h2>" + esc(shape.getAttribute("data-name")) + "</h2><p class=\"empty\">There is no curated environmental or ESG law for this country yet. The European Union, and the countries drawn in green, are the v1 set.</p>";
    });
    svg.addEventListener("mousemove", (event) => {
      const shape = event.target.closest("[data-iso3]");
      hoverName.textContent = shape ? shape.getAttribute("data-name") : "Hover or tap a country";
    });
    svg.addEventListener("mouseleave", () => {
      hoverName.textContent = "Hover or tap a country";
    });
  }

  function rememberVisit() {
    try {
      const stored = localStorage.getItem(VISIT_KEY);
      previousVisit = stored ? parseDay(stored) : null;
      localStorage.setItem(VISIT_KEY, new Date().toISOString());
    } catch (error) {
      previousVisit = null;
    }
  }

  Promise.all([
    fetch("data/laws.json").then((response) => {
      if (!response.ok) throw new Error("laws");
      return response.json();
    }),
    fetch("world.svg").then((response) => {
      if (!response.ok) throw new Error("map");
      return response.text();
    }),
  ]).then(([lawsData, svgText]) => {
    data = lawsData;
    rememberVisit();
    mapSlot.innerHTML = svgText;
    svg = mapSlot.querySelector("svg");
    bind();
    renderVisit();
    paintMap();
    renderList();
    const initial = decodeURIComponent(location.hash.replace(/^#/, ""));
    if (initial && jurisdiction(initial)) select(initial);
    else renderPanel();
  }).catch(() => {
    detail.innerHTML = "<h2>The map data did not load</h2><p class=\"empty\">Open this page from a local server, not as a file. From the repository root run python3 -m http.server and visit /projects/esg-law-map/.</p>";
  });
})();
