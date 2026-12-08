/* Korea as a system: the people layer.
 * Reads data/people/migration-od.json (written by pipeline/fetch_kosis.py).
 * With ?demo=1 it reads the synthetic test fixture instead and says so on screen. */
(async function () {
  const params = new URLSearchParams(location.search);
  const demo = params.get("demo") === "1";
  const DATA_URL = demo ? "tests/fixtures/synthetic-migration-od.json" : "data/people/migration-od.json";
  const fmt = d3.format(",.0f");
  const fmtSigned = (v) => (v > 0 ? "+" : v < 0 ? "−" : "") + fmt(Math.abs(v));
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

  const [topo, regions, publishers] = await Promise.all([
    d3.json("data/geo/provinces-2018.topo.json"),
    d3.json("data/geo/regions.json"),
    d3.json("data/catalog/publishers.json"),
  ]);
  renderPublishers(publishers);

  let data = null;
  try { data = await d3.json(DATA_URL); } catch (e) { data = null; }
  if (!data) { document.getElementById("empty").hidden = false; return; }

  if (demo || data.meta.synthetic) {
    const b = document.getElementById("banner");
    b.hidden = false;
    b.textContent = "Synthetic test data. These numbers are made up to check the layout. They say nothing about Korea.";
  }
  renderMeta(data.meta);
  document.getElementById("period").textContent = data.meta.period;

  // name -> key, from the one lookup the pipeline also uses
  const nameToKey = new Map();
  for (const [k, r] of Object.entries(regions)) r.names.forEach((n) => nameToKey.set(n, k));
  // Regions the data actually reports. A merged region replaces its former parts.
  const active = new Set(data.flows.flatMap((f) => [f.from, f.to]));
  const label = (k) => regions[k].en;

  // Totals per region. Moves within a province are counted apart from flows between provinces.
  const stats = new Map([...active].map((k) => [k, { key: k, in: 0, out: 0, within: 0 }]));
  for (const f of data.flows) {
    if (f.from === f.to) { stats.get(f.from).within += f.count; continue; }
    stats.get(f.from).out += f.count;
    stats.get(f.to).in += f.count;
  }
  for (const s of stats.values()) s.net = s.in - s.out;
  const between = data.flows.filter((f) => f.from !== f.to);

  // ---- map ----
  const topoObj = Object.values(topo.objects)[0];
  const geo = topojson.feature(topo, topoObj);
  geo.features.forEach((f) => (f.properties.key = nameToKey.get(f.properties.name)));
  for (const [k, r] of Object.entries(regions)) {
    if (!r.parts || !active.has(k)) continue;
    const parts = topoObj.geometries.filter((g) => r.parts.includes(nameToKey.get(g.properties.name)));
    geo.features.push({ type: "Feature", properties: { key: k }, geometry: topojson.merge(topo, parts) });
  }
  geo.features = geo.features.filter((f) => active.has(f.properties.key));
  const W = 640, H = 720;
  const svg = d3.select("#map").attr("viewBox", `0 0 ${W} ${H}`);
  const projection = d3.geoMercator().fitExtent([[10, 10], [W - 10, H - 10]], geo);
  const path = d3.geoPath(projection);
  const centroid = new Map(geo.features.map((f) => [f.properties.key, path.centroid(f)]));
  // Gyeonggi wraps around Seoul and Chungnam sits beside Sejong, so their centroids
  // collide with their neighbours. These points (lon, lat) lie inside each province.
  const ANCHORS = { gyeonggi: [127.45, 37.78], chungnam: [126.75, 36.4] };
  for (const [k, lonlat] of Object.entries(ANCHORS)) centroid.set(k, projection(lonlat));

  const maxAbs = d3.max(stats.values(), (s) => Math.abs(s.net)) || 1;
  const color = d3.scaleDiverging()
    .domain([-maxAbs, 0, maxAbs])
    .interpolator(d3.interpolateRgbBasis([css("--loss"), css("--neutral"), css("--gain")]));

  const regionSel = svg.append("g").selectAll("path").data(geo.features).join("path")
    .attr("class", "region")
    .attr("d", path)
    .attr("fill", (f) => color(stats.get(f.properties.key).net))
    .on("mousemove", (ev, f) => showTip(ev, f.properties.key))
    .on("mouseleave", hideTip)
    .on("click", (ev, f) => select(f.properties.key));

  const arcLayer = svg.append("g");
  svg.append("g").selectAll("text").data(geo.features).join("text")
    .attr("class", "label")
    .attr("x", (f) => centroid.get(f.properties.key)[0])
    .attr("y", (f) => centroid.get(f.properties.key)[1])
    .attr("text-anchor", "middle")
    .text((f) => label(f.properties.key));

  document.getElementById("legend").innerHTML = `
    <div>Net migration between provinces (${data.meta.unit === "명" ? "people" : data.meta.unit || "people"}, ${data.meta.period})</div>
    <div class="bar" style="background:linear-gradient(90deg,${css("--loss")},${css("--neutral")},${css("--gain")})"></div>
    <div class="ends"><span>${fmtSigned(-maxAbs)} lost</span><span>0</span><span>${fmtSigned(maxAbs)} gained</span></div>`;

  // ---- bars: net migration, sorted ----
  const rows = [...stats.values()].sort((a, b) => b.net - a.net);
  const rowH = 24, BW = 460, left = 140, right = 84;
  const bars = d3.select("#bars").attr("viewBox", `0 0 ${BW} ${rows.length * rowH + 8}`);
  const x = d3.scaleLinear().domain([-maxAbs, maxAbs]).range([left, BW - right]);
  const g = bars.selectAll("g.row").data(rows, (d) => d.key).join("g")
    .attr("class", "row").attr("transform", (d, i) => `translate(0,${i * rowH + 4})`)
    .on("mousemove", (ev, d) => showTip(ev, d.key)).on("mouseleave", hideTip)
    .on("click", (ev, d) => select(d.key));
  g.append("rect").attr("class", "hit").attr("x", 0).attr("width", BW).attr("height", rowH).attr("fill", "transparent");
  g.append("text").attr("class", "name").attr("x", left - 8).attr("y", rowH / 2 + 4).attr("text-anchor", "end").text((d) => label(d.key));
  g.append("rect")
    .attr("x", (d) => Math.min(x(0), x(d.net))).attr("y", 5)
    .attr("width", (d) => Math.max(1, Math.abs(x(d.net) - x(0)))).attr("height", rowH - 10).attr("rx", 2)
    .attr("fill", (d) => color(d.net));
  g.append("text").attr("class", "val").attr("y", rowH / 2 + 4)
    .attr("x", BW - 4).attr("text-anchor", "end").text((d) => fmtSigned(d.net));
  bars.append("line").attr("class", "zero").attr("x1", x(0)).attr("x2", x(0)).attr("y1", 0).attr("y2", rows.length * rowH + 8);

  // ---- table view ----
  document.getElementById("table-wrap").hidden = false;
  document.getElementById("table").innerHTML =
    "<tr><th>Province</th><th>Moved in</th><th>Moved out</th><th>Net</th><th>Moved within</th></tr>" +
    rows.map((s) => `<tr><td>${label(s.key)} (${regions[s.key].ko})</td><td>${fmt(s.in)}</td><td>${fmt(s.out)}</td><td>${fmtSigned(s.net)}</td><td>${fmt(s.within)}</td></tr>`).join("");

  // ---- selection ----
  let selected = null, dir = "out";
  document.querySelectorAll(".controls button").forEach((btn) =>
    btn.addEventListener("click", () => {
      dir = btn.dataset.dir;
      document.querySelectorAll(".controls button").forEach((b) => b.setAttribute("aria-pressed", b === btn));
      draw();
    }));
  document.getElementById("main").hidden = false;

  function select(key) { selected = selected === key ? null : key; draw(); }

  function draw() {
    regionSel.classed("selected", (f) => f.properties.key === selected);
    g.classed("selected", (d) => d.key === selected);
    arcLayer.selectAll("*").remove();
    const detail = document.getElementById("detail");
    if (!selected) { detail.innerHTML = ""; return; }
    const top = between.filter((f) => (dir === "out" ? f.from : f.to) === selected)
      .sort((a, b) => b.count - a.count).slice(0, 5);
    const w = d3.scaleLinear().domain([0, d3.max(top, (f) => f.count) || 1]).range([1.5, 9]);
    for (const f of top) {
      const [x0, y0] = centroid.get(f.from), [x1, y1] = centroid.get(f.to);
      const mx = (x0 + x1) / 2 - (y1 - y0) * 0.25, my = (y0 + y1) / 2 + (x1 - x0) * 0.25;
      arcLayer.append("path").attr("class", "arc").attr("stroke-width", w(f.count))
        .attr("d", `M${x0},${y0} Q${mx},${my} ${x1},${y1}`);
      const end = dir === "out" ? [x1, y1] : [x0, y0];
      arcLayer.append("circle").attr("class", "arc-end").attr("r", 4.5).attr("cx", end[0]).attr("cy", end[1]);
    }
    const s = stats.get(selected);
    const other = (f) => label(dir === "out" ? f.to : f.from);
    detail.innerHTML = `
      <h2>${label(selected)} <span class="hint">${regions[selected].ko}</span></h2>
      <p class="hint">${fmt(s.in)} moved in, ${fmt(s.out)} moved out, net ${fmtSigned(s.net)}. ${fmt(s.within)} moved within the province.</p>
      <table>${top.map((f) => `<tr><td>${dir === "out" ? "to" : "from"} ${other(f)}</td><td class="n">${fmt(f.count)}</td></tr>`).join("")}</table>
      <button type="button">Clear selection</button>`;
    detail.querySelector("button").onclick = () => select(selected);
  }

  // ---- tooltip ----
  const tip = document.getElementById("tooltip");
  function showTip(ev, key) {
    const s = stats.get(key);
    tip.hidden = false;
    tip.innerHTML = `<b>${label(key)} · ${regions[key].ko}</b>In ${fmt(s.in)}<br>Out ${fmt(s.out)}<br>Net ${fmtSigned(s.net)}`;
    const pad = 14, r = tip.getBoundingClientRect();
    tip.style.left = Math.min(ev.clientX + pad, innerWidth - r.width - 4) + "px";
    tip.style.top = Math.min(ev.clientY + pad, innerHeight - r.height - 4) + "px";
  }
  function hideTip() { tip.hidden = true; }

  function renderMeta(m) {
    document.getElementById("dataset-meta").innerHTML = `
      <p><b>${esc(m.title)}</b><br>
      Publisher: ${esc(m.publisher)}. Measure: ${esc(m.item)}. Period: ${esc(m.period)}. Retrieved: ${esc(m.retrieved_at)}.<br>
      ${m.totals_check ? esc(m.totals_check) + "<br>" : ""}
      ${Object.entries(m.regions_merged || {}).map(([k, v]) => `${esc(regions[k].en)} (${esc(regions[k].ko)}): ${esc(v)}.<br>`).join("")}
      <span class="muted">${m.how ? esc(m.how) + " Table page" : "Request (key removed)"}: <code>${esc(m.request)}</code></span></p>`;
  }
  function renderPublishers(list) {
    document.getElementById("publishers").innerHTML = list.map((p) => `
      <li><a href="${esc(p.url)}">${esc(p.name)}</a>. Flows: ${p.flows.length ? p.flows.join(", ") : "none (reference data)"}.
      <br><span class="muted">${esc(p.access)} Terms: ${esc(p.terms)} Checked: ${esc(p.checked)}</span></li>`).join("");
  }
  function esc(s) { return String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]); }
})();
