(function () {
  document.body.insertAdjacentHTML("afterbegin", navHTML("v2-atelier.html"));
  document.body.insertAdjacentHTML("beforeend", legendHTML());
  document.body.insertAdjacentHTML(
    "beforeend",
    `<p class="hint">Drag the board · drag any sticker · dbt is the only lane everything must cross</p>`
  );

  const board = document.getElementById("board");
  const wrap = document.getElementById("board-wrap");

  STACK.byLayer.forEach((layer) => {
    const lane = document.createElement("section");
    lane.className = "lane" + (layer.id === "transform" ? " crown" : "");
    lane.dataset.layer = layer.id;
    lane.innerHTML = `<h3>${layer.emoji} ${layer.short}</h3><p>${layer.tagline}</p>`;
    if (layer.id === "transform") {
      const queen = document.createElement("div");
      queen.className = "queen-card";
      const badge = makeBadge(STACK.dbt, 72);
      queen.appendChild(badge);
      queen.insertAdjacentHTML(
        "beforeend",
        `<strong>dbt is the Queen</strong><small>SQL as software. Tests. Contracts. Mesh. Semantic layer.</small>`
      );
      queen.addEventListener("click", () => openDrawer(STACK.dbt));
      lane.appendChild(queen);
      lane.insertAdjacentHTML("beforeend", `<div class="flow-note">← ingest lands here · BI & AI drink from here →</div>`);
    }
    const stickers = document.createElement("div");
    stickers.className = "stickers";
    layer.tools.forEach((tool) => {
      if (layer.id === "transform" && tool.id === "dbt") return;
      const s = document.createElement("div");
      s.className = "sticker";
      s.draggable = true;
      const b = makeBadge(tool, 48);
      s.appendChild(b);
      const lab = document.createElement("span");
      lab.textContent = tool.name;
      s.appendChild(lab);
      bindTooltip(s, tool);
      s.addEventListener("dragstart", (e) => {
        s.classList.add("dragging");
        e.dataTransfer.setData("text/plain", tool.id);
      });
      s.addEventListener("dragend", () => s.classList.remove("dragging"));
      stickers.appendChild(s);
    });
    lane.appendChild(stickers);
    lane.addEventListener("dragover", (e) => e.preventDefault());
    lane.addEventListener("drop", (e) => {
      e.preventDefault();
      const dragging = document.querySelector(".sticker.dragging");
      if (dragging) stickers.appendChild(dragging);
    });
    board.appendChild(lane);
  });

  let pan = false, px = 0, sl = 0;
  wrap.addEventListener("pointerdown", (e) => {
    if (e.target.closest(".sticker, .queen-card, .nav")) return;
    pan = true;
    px = e.clientX;
    sl = wrap.scrollLeft;
  });
  addEventListener("pointerup", () => (pan = false));
  addEventListener("pointermove", (e) => {
    if (!pan) return;
    wrap.scrollLeft = sl - (e.clientX - px);
  });

  let filterLayer = null;
  document.getElementById("legend").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-layer]");
    if (!btn) return;
    document.querySelectorAll(".legend .chip").forEach((c) => c.classList.remove("on"));
    filterLayer = filterLayer === btn.dataset.layer ? null : btn.dataset.layer;
    if (filterLayer) btn.classList.add("on");
    document.querySelectorAll(".lane").forEach((lane) => {
      lane.style.opacity = !filterLayer || lane.dataset.layer === filterLayer ? "1" : "0.28";
    });
  });
  wireSearch((hit) => openDrawer(hit));
})();
