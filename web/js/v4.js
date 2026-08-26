(function () {
  document.body.insertAdjacentHTML("afterbegin", navHTML("v4-editorial.html"));
  document.body.insertAdjacentHTML(
    "beforeend",
    `<p class="hint">Drag stickers like Canva · click to read · scatter / regroup</p>`
  );

  const board = document.getElementById("artboard");
  const w = () => board.clientWidth;
  const h = () => board.clientHeight;

  const featured = [
    "dbt", "snowflake", "databricks", "bigquery", "aws", "azure", "gcp",
    "fivetran", "airbyte", "informatica", "kafka", "looker", "tableau",
    "powerbi", "openai", "anthropic", "cortex", "mosaic", "lightdash",
    "omni", "hex", "dagster", "airflow", "elementary", "montecarlo",
    "iceberg", "duckdb", "motherduck", "fabric", "github", "python"
  ].map((id) => STACK.byId[id]).filter(Boolean);

  function place(el, x, y) {
    el.style.left = x + "px";
    el.style.top = y + "px";
  }

  function scatter() {
    featured.forEach((tool, i) => {
      const el = board.querySelector(`[data-id="${tool.id}"]`);
      if (!el) return;
      if (tool.id === "dbt") {
        place(el, w() / 2 - 48, h() / 2 - 70);
        return;
      }
      const x = 24 + Math.random() * (w() - 120);
      const y = 24 + Math.random() * (h() - 120);
      place(el, x, y);
      el.style.transform = `rotate(${(i % 2 ? 1 : -1) * (4 + (i % 7))}deg)`;
    });
  }

  function regroup() {
    const cx = w() / 2 - 40;
    const cy = h() / 2 - 40;
    featured.forEach((tool, i) => {
      const el = board.querySelector(`[data-id="${tool.id}"]`);
      if (!el) return;
      if (tool.id === "dbt") {
        place(el, cx, cy);
        el.style.transform = "none";
        return;
      }
      const a = (i / (featured.length - 1)) * Math.PI * 2;
      const r = 150 + (i % 3) * 70;
      place(el, cx + Math.cos(a) * r, cy + Math.sin(a) * r * 0.72);
      el.style.transform = "none";
    });
  }

  featured.forEach((tool) => {
    const el = document.createElement("div");
    el.className = "float-sticker" + (tool.id === "dbt" ? " queen" : "");
    el.dataset.id = tool.id;
    el.innerHTML = `<i class="tape"></i>`;
    el.appendChild(makeBadge(tool, tool.id === "dbt" ? 96 : 56));
    const lab = document.createElement("span");
    lab.textContent = tool.id === "dbt" ? "♛  Queen  ·  dbt" : tool.name;
    el.appendChild(lab);
    bindTooltip(el, tool);
    let ox = 0, oy = 0, sx = 0, sy = 0, dragging = false;
    el.addEventListener("pointerdown", (e) => {
      if (e.button) return;
      dragging = true;
      el.setPointerCapture(e.pointerId);
      ox = parseFloat(el.style.left) || 0;
      oy = parseFloat(el.style.top) || 0;
      sx = e.clientX;
      sy = e.clientY;
      el.style.zIndex = 20;
    });
    el.addEventListener("pointermove", (e) => {
      if (!dragging) return;
      place(el, ox + e.clientX - sx, oy + e.clientY - sy);
    });
    el.addEventListener("pointerup", () => {
      dragging = false;
      el.style.zIndex = "";
    });
    board.appendChild(el);
  });

  document.getElementById("scatter").onclick = scatter;
  document.getElementById("regroup").onclick = regroup;
  addEventListener("resize", regroup);
  setTimeout(regroup, 60);

  const tabs = document.getElementById("tabs");
  STACK.layers.forEach((l) => {
    const b = document.createElement("button");
    b.className = "chip";
    b.textContent = `${l.emoji} ${l.short}`;
    b.onclick = () => {
      const tools = STACK.tools.filter((t) => t.layer === l.id);
      openDrawer({
        ...tools[0],
        name: l.name,
        blurb: l.tagline + " — " + tools.map((t) => t.name).join(", ") + ".",
        layer: l.id
      });
    };
    tabs.appendChild(b);
  });
  wireSearch((hit) => openDrawer(hit));
})();
