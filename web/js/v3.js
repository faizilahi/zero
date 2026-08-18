(function () {
  document.body.insertAdjacentHTML("afterbegin", navHTML("v3-constellation.html"));
  document.body.insertAdjacentHTML("beforeend", legendHTML());
  document.body.insertAdjacentHTML(
    "beforeend",
    `<p class="hint">Drag nodes · scroll to zoom · every spoke leads to dbt</p>`
  );

  const layerColor = {
    api: "#3B82F6",
    ingest: "#7C3AED",
    cloud: "#F59E0B",
    dw: "#06B6D4",
    transform: "#FF694B",
    orchestrate: "#2563EB",
    quality: "#059669",
    bi: "#E11D48",
    ai: "#8B5CF6",
    platform: "#57534E"
  };

  const width = innerWidth;
  const height = innerHeight;
  const svg = d3.select("#graph").attr("viewBox", [0, 0, width, height]);
  const g = svg.append("g");

  svg.call(
    d3.zoom().scaleExtent([0.35, 2.4]).on("zoom", (e) => g.attr("transform", e.transform))
  );

  const nodes = STACK.tools.map((t) => ({
    id: t.id,
    tool: t,
    r: t.royal && t.id === "dbt" ? 38 : t.royal ? 16 : 11
  }));
  const links = STACK.tools
    .filter((t) => t.id !== "dbt")
    .map((t) => ({ source: "dbt", target: t.id, layer: t.layer }));

  const sim = d3
    .forceSimulation(nodes)
    .force(
      "link",
      d3
        .forceLink(links)
        .id((d) => d.id)
        .distance((d) => (d.layer === "transform" ? 110 : 190))
        .strength(0.28)
    )
    .force("charge", d3.forceManyBody().strength((d) => (d.id === "dbt" ? -640 : -52)))
    .force("center", d3.forceCenter(width / 2, height * 0.52))
    .force("collide", d3.forceCollide().radius((d) => d.r + 14))
    .force(
      "radial",
      d3
        .forceRadial(
          (d) => (d.id === "dbt" ? 0 : d.tool.royal ? 140 : 250 + (d.r % 3) * 36),
          width / 2,
          height * 0.52
        )
        .strength(0.28)
    );

  const link = g
    .append("g")
    .attr("stroke-linecap", "round")
    .selectAll("line")
    .data(links)
    .join("line")
    .attr("stroke", (d) => layerColor[d.layer] || "#c4b5fd")
    .attr("stroke-opacity", 0.28)
    .attr("stroke-width", (d) => (d.layer === "transform" ? 2.2 : 1.1));

  const node = g
    .append("g")
    .selectAll("g")
    .data(nodes)
    .join("g")
    .attr("class", "node")
    .call(
      d3
        .drag()
        .on("start", (e, d) => {
          if (!e.active) sim.alphaTarget(0.2).restart();
          d.fx = d.x;
          d.fy = d.y;
        })
        .on("drag", (e, d) => {
          d.fx = e.x;
          d.fy = e.y;
        })
        .on("end", (e, d) => {
          if (!e.active) sim.alphaTarget(0);
          if (d.id !== "dbt") {
            d.fx = null;
            d.fy = null;
          }
        })
    );

  node
    .append("circle")
    .attr("r", (d) => d.r + (d.id === "dbt" ? 10 : 5))
    .attr("fill", "#fff")
    .attr("stroke", (d) => (d.id === "dbt" ? "#FF694B" : layerColor[d.tool.layer]))
    .attr("stroke-width", (d) => (d.id === "dbt" ? 4 : 1.6))
    .attr("filter", (d) => (d.id === "dbt" ? "url(#glow)" : null));

  const defs = svg.append("defs");
  const glow = defs.append("filter").attr("id", "glow");
  glow.append("feGaussianBlur").attr("stdDeviation", "6").attr("result", "b");
  const merge = glow.append("feMerge");
  merge.append("feMergeNode").attr("in", "b");
  merge.append("feMergeNode").attr("in", "SourceGraphic");

  node.each(function (d) {
    const gNode = d3.select(this);
    const fo = gNode
      .append("foreignObject")
      .attr("x", -d.r)
      .attr("y", -d.r)
      .attr("width", d.r * 2)
      .attr("height", d.r * 2);
    const badge = makeBadge(d.tool, d.r * 2 - 2);
    badge.style.borderRadius = "50%";
    badge.style.width = badge.style.height = d.r * 2 - 2 + "px";
    if (d.id === "dbt") {
      badge.style.background = "#FF694B";
      badge.querySelector("img").style.filter = "brightness(0) invert(1)";
    }
    fo.node().appendChild(badge);
  });

  node
    .filter((d) => d.id === "dbt")
    .append("text")
    .text("♛  dbt  ·  Queen")
    .attr("y", (d) => d.r + 18)
    .attr("text-anchor", "middle")
    .attr("fill", "#22183a")
    .attr("font-size", 14)
    .attr("font-weight", 700)
    .attr("pointer-events", "none");

  node.on("click", (e, d) => openDrawer(d.tool));
  node.on("mouseenter", (e, d) => {
    link.attr("stroke-opacity", (l) => (l.source.id === d.id || l.target.id === d.id ? 0.9 : 0.05));
    node.attr("opacity", (n) => (n.id === d.id || n.id === "dbt" || d.id === "dbt" ? 1 : 0.25));
  });
  node.on("mouseleave", () => {
    link.attr("stroke-opacity", 0.28);
    node.attr("opacity", 1);
  });

  const dbtNode = nodes.find((n) => n.id === "dbt");
  dbtNode.fx = width / 2;
  dbtNode.fy = height * 0.52;

  sim.on("tick", () => {
    link
      .attr("x1", (d) => d.source.x)
      .attr("y1", (d) => d.source.y)
      .attr("x2", (d) => d.target.x)
      .attr("y2", (d) => d.target.y);
    node.attr("transform", (d) => `translate(${d.x},${d.y})`);
  });

  let filterLayer = null;
  document.getElementById("legend").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-layer]");
    if (!btn) return;
    document.querySelectorAll(".legend .chip").forEach((c) => c.classList.remove("on"));
    filterLayer = filterLayer === btn.dataset.layer ? null : btn.dataset.layer;
    if (filterLayer) btn.classList.add("on");
    node.attr("opacity", (n) => (!filterLayer || n.tool.layer === filterLayer || n.id === "dbt" ? 1 : 0.12));
    link.attr("stroke-opacity", (l) => (!filterLayer || l.layer === filterLayer ? 0.35 : 0.04));
  });
  wireSearch((hit) => openDrawer(hit));
})();
