(function () {
  document.body.insertAdjacentHTML("afterbegin", navHTML("v1-coronation.html"));
  document.body.insertAdjacentHTML("beforeend", legendHTML());
  document.body.insertAdjacentHTML(
    "beforeend",
    `<p class="hint">Drag to rotate · hover a ring · click any crest</p>`
  );

  const stage = document.getElementById("stage");
  const cx = () => innerWidth / 2;
  const cy = () => innerHeight * 0.48;

  const ringMap = {
    transform: { r: 155, speed: 0.18, size: 46 },
    dw: { r: 230, speed: -0.12, size: 44 },
    ingest: { r: 300, speed: 0.1, size: 40 },
    cloud: { r: 300, speed: 0.1, size: 40 },
    bi: { r: 370, speed: -0.08, size: 38 },
    ai: { r: 440, speed: 0.07, size: 38 },
    orchestrate: { r: 500, speed: -0.05, size: 34 },
    quality: { r: 500, speed: -0.05, size: 34 },
    api: { r: 560, speed: 0.045, size: 32 },
    platform: { r: 560, speed: 0.045, size: 32 }
  };

  const sun = document.createElement("div");
  sun.className = "sun";
  sun.innerHTML = `<span class="crown-float">♛</span><img alt="dbt"><span class="halo-title">dbt — the Queen</span>`;
  const dbt = STACK.dbt;
  const img = sun.querySelector("img");
  img.src = iconSources(dbt)[0];
  img.onerror = () => {
    img.src = iconSources(dbt)[1] || "";
  };
  sun.addEventListener("click", () => openDrawer(dbt));
  stage.appendChild(sun);

  const uniqueR = [...new Set(Object.values(ringMap).map((x) => x.r))];
  uniqueR.forEach((r) => {
    const ring = document.createElement("div");
    ring.className = "ring";
    ring.style.width = ring.style.height = r * 2 + "px";
    stage.appendChild(ring);
  });

  const nodes = STACK.tools
    .filter((t) => t.id !== "dbt")
    .map((tool, i) => {
      const meta = ringMap[tool.layer] || ringMap.platform;
      const el = document.createElement("div");
      el.className = "node";
      el.dataset.layer = tool.layer;
      const badge = makeBadge(tool, meta.size);
      const lab = document.createElement("div");
      lab.className = "label";
      lab.textContent = tool.name;
      el.appendChild(badge);
      el.appendChild(lab);
      bindTooltip(el, tool);
      stage.appendChild(el);
      const siblings = STACK.tools.filter((t) => (ringMap[t.layer] || {}).r === meta.r && t.id !== "dbt");
      const idx = siblings.findIndex((t) => t.id === tool.id);
      return { el, tool, meta, idx, n: siblings.length, phase: (idx / siblings.length) * Math.PI * 2 };
    });

  let t = 0;
  let paused = false;
  let rot = 0;
  let dragging = false;
  let lastX = 0;

  stage.addEventListener("pointerdown", (e) => {
    if (e.target.closest(".node, .sun, .nav, .drawer, .legend")) return;
    dragging = true;
    lastX = e.clientX;
  });
  addEventListener("pointerup", () => (dragging = false));
  addEventListener("pointermove", (e) => {
    if (!dragging) return;
    rot += (e.clientX - lastX) * 0.004;
    lastX = e.clientX;
  });
  stage.addEventListener("pointerenter", () => (paused = false));

  let filterLayer = null;
  document.getElementById("legend").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-layer]");
    if (!btn) return;
    document.querySelectorAll(".legend .chip").forEach((c) => c.classList.remove("on"));
    filterLayer = filterLayer === btn.dataset.layer ? null : btn.dataset.layer;
    if (filterLayer) btn.classList.add("on");
    nodes.forEach((n) => n.el.classList.toggle("dim", filterLayer && n.tool.layer !== filterLayer));
  });

  wireSearch((hit) => {
    filterLayer = hit.layer;
    nodes.forEach((n) => n.el.classList.toggle("dim", n.tool.layer !== hit.layer && hit.id !== "dbt"));
    openDrawer(hit);
  });

  function frame(ts) {
    t = ts / 1000;
    const x0 = cx();
    const y0 = cy();
    const scale = Math.min(innerWidth / 1400, innerHeight / 900, 1);
    nodes.forEach((n) => {
      const speed = paused ? 0 : n.meta.speed;
      const a = n.phase + rot + t * speed;
      const r = n.meta.r * scale;
      const x = x0 + Math.cos(a) * r;
      const y = y0 + Math.sin(a) * r * 0.92;
      n.el.style.left = x + "px";
      n.el.style.top = y + "px";
    });
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
})();
