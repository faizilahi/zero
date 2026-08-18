(function () {
  document.body.insertAdjacentHTML("afterbegin", navHTML("v5-kingdom.html"));
  document.body.insertAdjacentHTML("beforeend", legendHTML());
  document.body.insertAdjacentHTML(
    "beforeend",
    `<p class="hint">Nine realms. All roads to the castle. Click a crest.</p>`
  );

  const map = document.getElementById("map");
  const castle = document.createElement("button");
  castle.className = "castle";
  castle.innerHTML = `<div><div style="font-size:28px">♛</div><img alt="dbt"><strong>dbt</strong><small>the Queen</small></div>`;
  const img = castle.querySelector("img");
  img.src = iconSources(STACK.dbt)[0];
  img.onerror = () => (img.src = iconSources(STACK.dbt)[1] || "");
  castle.addEventListener("click", () => openDrawer(STACK.dbt));
  map.appendChild(castle);

  const slots = [
    { id: "api", t: "6%", l: "6%", w: "28%", h: "28%" },
    { id: "ingest", t: "4%", l: "37%", w: "26%", h: "24%" },
    { id: "cloud", t: "6%", l: "66%", w: "28%", h: "28%" },
    { id: "dw", t: "34%", l: "2%", w: "24%", h: "36%" },
    { id: "orchestrate", t: "34%", l: "74%", w: "24%", h: "32%" },
    { id: "quality", t: "68%", l: "6%", w: "26%", h: "28%" },
    { id: "bi", t: "70%", l: "36%", w: "28%", h: "26%" },
    { id: "ai", t: "66%", l: "68%", w: "28%", h: "30%" },
    { id: "platform", t: "38%", l: "38%", w: "0", h: "0", hidden: true },
    { id: "transform", t: "38%", l: "38%", w: "0", h: "0", hidden: true }
  ];

  /* platform + extra transform tools sit as a ring just outside castle */
  const inner = document.createElement("div");
  inner.className = "realm";
  inner.style.cssText = "left:50%;top:46%;width:340px;height:340px;margin:-170px 0 0 -170px;border-radius:50%;background:rgba(255,255,255,.35);z-index:5;pointer-events:none;display:grid;place-items:center";
  inner.innerHTML = `<div style="width:250px;height:250px"></div>`;
  map.appendChild(inner);

  slots.filter((s) => !s.hidden).forEach((s, idx) => {
    const layer = STACK.layers.find((l) => l.id === s.id);
    const realm = document.createElement("section");
    realm.className = "realm";
    realm.dataset.layer = s.id;
    realm.style.top = s.t;
    realm.style.left = s.l;
    realm.style.width = s.w;
    realm.style.height = s.h;
    realm.innerHTML = `<h3>${layer.emoji} ${layer.name}</h3>`;
    const icons = document.createElement("div");
    icons.className = "icons";
    STACK.tools
      .filter((t) => t.layer === s.id && !t.royal)
      .forEach((tool) => {
        const b = makeBadge(tool, 36);
        bindTooltip(b, tool);
        icons.appendChild(b);
      });
    realm.appendChild(icons);
    map.appendChild(realm);

    const road = document.createElement("div");
    road.className = "road";
    road.style.transform = `rotate(${idx * 40}deg)`;
    map.appendChild(road);
  });

  /* transform family (except dbt) as jewels around castle */
  const jewels = STACK.tools.filter((t) => t.layer === "transform" && t.id !== "dbt" || t.layer === "platform");
  jewels.forEach((tool, i) => {
    const el = document.createElement("div");
    el.style.cssText = "position:absolute;z-index:7;transform:translate(-50%,-50%)";
    const a = (i / jewels.length) * Math.PI * 2 - Math.PI / 2;
    el.style.left = 50 + Math.cos(a) * 16 + "%";
    el.style.top = 46 + Math.sin(a) * 22 + "%";
    const b = makeBadge(tool, 40);
    bindTooltip(b, tool);
    el.appendChild(b);
    map.appendChild(el);
  });

  let filterLayer = null;
  document.getElementById("legend").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-layer]");
    if (!btn) return;
    document.querySelectorAll(".legend .chip").forEach((c) => c.classList.remove("on"));
    filterLayer = filterLayer === btn.dataset.layer ? null : btn.dataset.layer;
    if (filterLayer) btn.classList.add("on");
    document.querySelectorAll(".realm").forEach((r) => {
      r.style.opacity = !filterLayer || r.dataset.layer === filterLayer ? "1" : "0.22";
    });
  });
  wireSearch((hit) => openDrawer(hit));
})();
