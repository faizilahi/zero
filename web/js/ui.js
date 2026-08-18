(function () {
  const SIMPLE = (slug, hex) =>
    `https://cdn.simpleicons.org/${slug}/${String(hex).replace("#", "")}`;
  const FAV = (domain) =>
    `https://www.google.com/s2/favicons?sz=128&domain=${encodeURIComponent(domain)}`;
  const CLEARBIT = (domain) => `https://logo.clearbit.com/${domain}`;

  window.iconSources = function iconSources(tool) {
    const out = [];
    if (tool.icon) out.push(SIMPLE(tool.icon, tool.color || "1c1917"));
    if (tool.domain) {
      out.push(CLEARBIT(tool.domain));
      out.push(FAV(tool.domain));
    }
    return out;
  };

  window.mountIcon = function mountIcon(el, tool) {
    const img = el.querySelector("img");
    const mono = el.querySelector(".mono");
    const initials =
      tool.initials ||
      tool.name
        .split(/\s+/)
        .map((w) => w[0])
        .join("")
        .slice(0, 3)
        .toUpperCase();
    if (mono) mono.textContent = initials;
    el.style.setProperty("--c", tool.color || "#FF694B");
    const srcs = iconSources(tool);
    let i = 0;
    const next = () => {
      if (i >= srcs.length) {
        el.classList.add("fallback");
        return;
      }
      img.src = srcs[i++];
    };
    img.addEventListener("error", next);
    img.alt = tool.name;
    next();
  };

  window.makeBadge = function makeBadge(tool, size) {
    const el = document.createElement("div");
    el.className = "icon-badge" + (tool.royal ? " royal" : "");
    el.style.width = el.style.height = size + "px";
    el.dataset.id = tool.id;
    el.innerHTML = `<img alt=""><span class="mono"></span>`;
    mountIcon(el, tool);
    return el;
  };

  window.navHTML = function navHTML(active) {
    const links = [
      ["index.html", "Gallery"],
      ["v1-coronation.html", "V1 Coronation"],
      ["v2-atelier.html", "V2 Atelier"],
      ["v3-constellation.html", "V3 Constellation"],
      ["v4-editorial.html", "V4 Editorial"],
      ["v5-kingdom.html", "V5 Kingdom"]
    ]
      .map(
        ([href, label]) =>
          `<a href="${href}" class="${href === active ? "active" : ""}">${label}</a>`
      )
      .join("");
    return `<nav class="nav">
      <a class="nav-brand" href="index.html"><span class="crown-mark">♛</span> dbt Court</a>
      <div class="nav-links">${links}</div>
      <input class="search" id="stack-search" placeholder="Find a tool…" />
    </nav>
    <div class="grain"></div>
    <div class="tooltip" id="tip"></div>
    <aside class="drawer" id="drawer"></aside>`;
  };

  window.openDrawer = function openDrawer(tool) {
    const drawer = document.getElementById("drawer");
    const layer = STACK.layers.find((l) => l.id === tool.layer);
    const flags = [
      tool.royal ? "Crown" : null,
      tool.startup ? "Startup" : null,
      tool.latest ? "Latest" : null,
      tool.hyperscaler ? "Hyperscaler" : null
    ].filter(Boolean);
    drawer.innerHTML = `
      <button class="close-x" id="close-drawer">×</button>
      <div class="kicker">${layer ? layer.name : tool.layer}</div>
      <h2>${tool.name}</h2>
      <p>${tool.blurb}</p>
      <div class="pill-row">${flags.map((f) => `<span class="pill">${f}</span>`).join("")}
        ${
          tool.id === "dbt"
            ? `<span class="pill">Queen of the stack</span>`
            : `<span class="pill">Serves the Queen — dbt</span>`
        }
      </div>
      <p style="margin-top:16px;font-size:13px">
        ${
          tool.royal
            ? "Every other layer is plumbing, land, or a stage. dbt is where data becomes a product: Git, tests, contracts, docs, mesh, metrics."
            : "In this court, " +
              tool.name +
              " is powerful — and still orbits dbt. Ingest without transformation is a warehouse of raw files. BI without dbt is decoration. AI without dbt is confident fiction."
        }
      </p>`;
    drawer.classList.add("open");
    document.getElementById("close-drawer").onclick = () => drawer.classList.remove("open");
  };

  window.bindTooltip = function bindTooltip(el, tool) {
    const tip = document.getElementById("tip");
    el.addEventListener("pointerenter", (e) => {
      tip.innerHTML = `<b>${tool.name}</b><span>${STACK.layers.find((l) => l.id === tool.layer)?.short || ""} · click</span>`;
      tip.classList.add("show");
      move(e);
    });
    el.addEventListener("pointermove", move);
    el.addEventListener("pointerleave", () => tip.classList.remove("show"));
    el.addEventListener("click", (e) => {
      e.stopPropagation();
      openDrawer(tool);
    });
    function move(e) {
      tip.style.left = e.clientX + "px";
      tip.style.top = e.clientY - 18 + "px";
    }
  };

  window.wireSearch = function wireSearch(onPick) {
    const input = document.getElementById("stack-search");
    if (!input) return;
    input.addEventListener("input", () => {
      const q = input.value.trim().toLowerCase();
      if (!q) return;
      const hit = STACK.tools.find((t) => t.name.toLowerCase().includes(q));
      if (hit && onPick) onPick(hit);
    });
    input.addEventListener("keydown", (e) => {
      if (e.key !== "Enter") return;
      const q = input.value.trim().toLowerCase();
      const hit = STACK.tools.find((t) => t.name.toLowerCase().includes(q));
      if (hit) openDrawer(hit);
    });
  };

  window.legendHTML = function legendHTML() {
    return `<div class="legend" id="legend">${STACK.layers
      .map(
        (l) =>
          `<button class="chip" data-layer="${l.id}">${l.emoji} ${l.short}</button>`
      )
      .join("")}</div>`;
  };
})();
