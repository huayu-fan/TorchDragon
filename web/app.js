const SVG_NS = "http://www.w3.org/2000/svg";
let currentSymbol = null;

function num(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "--";
  return Number(value).toFixed(digits);
}

function signed(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "--";
  const n = Number(value);
  return `${n > 0 ? "+" : ""}${n.toFixed(digits)}`;
}

function directionClass(value) {
  const n = Number(value);
  return n > 0 ? "up" : n < 0 ? "down" : "flat";
}

function el(tag, attrs = {}, text = "") {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  if (text) node.textContent = text;
  return node;
}

async function fetchJson(url) {
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
  return response.json();
}

function renderIndices(overview) {
  const root = document.getElementById("indices");
  root.innerHTML = "";
  (overview.indices || []).forEach((item) => {
    const card = document.createElement("div");
    card.className = "index-card";
    card.innerHTML = `
      <div class="name">${item.name || item.code}</div>
      <div class="price ${directionClass(item.pct_change)}">${num(item.price)}</div>
      <div class="change ${directionClass(item.pct_change)}">
        ${signed(item.change)} &nbsp; ${signed(item.pct_change)}%
      </div>`;
    root.appendChild(card);
  });
}

function renderBreadth(breadth) {
  const root = document.getElementById("breadth");
  const up = breadth.up || 0;
  const down = breadth.down || 0;
  const flat = breadth.flat || 0;
  const total = Math.max(1, up + down + flat);
  root.innerHTML = `
    <div class="breadth-bar">
      <span class="up" style="width:${(up / total) * 100}%;background:var(--up)"></span>
      <span class="flat" style="width:${(flat / total) * 100}%;background:#c8ced8"></span>
      <span class="down" style="width:${(down / total) * 100}%;background:var(--down)"></span>
    </div>
    <div class="breadth-labels">
      <span class="up">上涨 ${up}</span>
      <span class="flat">平盘 ${flat}</span>
      <span class="down">下跌 ${down}</span>
    </div>`;
}

function renderAlerts(alerts) {
  const root = document.getElementById("alerts");
  document.getElementById("alertCount").textContent = String(alerts.length);
  root.innerHTML = "";
  if (!alerts.length) {
    root.innerHTML = '<div class="empty">当前没有触发的告警。</div>';
    return;
  }
  alerts.forEach((alert) => {
    const row = document.createElement("div");
    row.className = "alert-item";
    row.innerHTML = `
      <div>
        <div class="label">${alert.name} · ${alert.label}</div>
        <div class="detail">${alert.detail || ""}</div>
      </div>
      <div class="detail">${alert.code}</div>`;
    root.appendChild(row);
  });
}

const SIGNAL_TEXT = {
  golden_cross: "MA金叉",
  death_cross: "MA死叉",
};

function renderWatchlist(items) {
  const body = document.getElementById("watchlistBody");
  body.innerHTML = "";
  items.forEach((item) => {
    const tr = document.createElement("tr");
    const tag = SIGNAL_TEXT[item.signal] || "--";
    const tagClass = item.signal || "";
    tr.innerHTML = `
      <td>${item.code}</td>
      <td>${item.name || "--"}</td>
      <td class="${directionClass(item.pct_change)}">${num(item.price)}</td>
      <td class="${directionClass(item.pct_change)}">${signed(item.change)}</td>
      <td class="${directionClass(item.pct_change)}">${signed(item.pct_change)}%</td>
      <td>${num(item.rsi, 1)}</td>
      <td><span class="tag ${tagClass}">${tag}</span></td>`;
    body.appendChild(tr);
  });
}

function populateSelect(items) {
  const select = document.getElementById("symbolSelect");
  const previous = currentSymbol || select.value;
  select.innerHTML = "";
  items.forEach((item) => {
    const option = document.createElement("option");
    option.value = item.code;
    option.textContent = `${item.code} ${item.name || ""}`.trim();
    select.appendChild(option);
  });
  if (previous && items.some((item) => item.code === previous)) select.value = previous;
  currentSymbol = select.value;
}

function drawChart(payload) {
  const svg = document.getElementById("chart");
  svg.innerHTML = "";
  const chart = payload.chart || {};
  const names = chart.date || [];
  const n = names.length;
  if (!n) {
    svg.appendChild(el("text", { x: 20, y: 40, fill: "#6b7280" }, "暂无历史数据"));
    return;
  }

  const width = 900;
  const height = 320;
  const pad = { left: 58, right: 16, top: 16, bottom: 30 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const lines = [
    { key: "close", color: "#1f2937", width: 2 },
    { key: "ma_fast", color: "#d9001b", width: 1.8 },
    { key: "ma_slow", color: "#2f5fe0", width: 1.8 },
  ];
  const values = [];
  lines.forEach((line) => (chart[line.key] || []).forEach((v) => {
    if (v !== null && v !== undefined) values.push(Number(v));
  }));
  if (!values.length) {
    svg.appendChild(el("text", { x: 20, y: 40, fill: "#6b7280" }, "暂无有效价格"));
    return;
  }
  let min = Math.min(...values);
  let max = Math.max(...values);
  const span = max - min || 1;
  min -= span * 0.08;
  max += span * 0.08;

  const x = (i) => pad.left + (n === 1 ? plotW / 2 : (i / (n - 1)) * plotW);
  const y = (v) => pad.top + plotH - ((Number(v) - min) / (max - min)) * plotH;

  for (let i = 0; i <= 4; i++) {
    const gy = pad.top + (plotH / 4) * i;
    svg.appendChild(el("line", { x1: pad.left, y1: gy, x2: width - pad.right, y2: gy, stroke: "#e8ecf2" }));
    const label = max - ((max - min) / 4) * i;
    svg.appendChild(el("text", { x: pad.left - 8, y: gy + 4, "text-anchor": "end", fill: "#6b7280", "font-size": 11 }, label.toFixed(2)));
  }

  const labelStep = Math.max(1, Math.floor(n / 6));
  for (let i = 0; i < n; i += labelStep) {
    svg.appendChild(el("text", { x: x(i), y: height - 8, "text-anchor": "middle", fill: "#9ca3af", "font-size": 10 }, names[i]));
  }

  lines.forEach((line) => {
    const points = (chart[line.key] || [])
      .map((v, i) => (v === null || v === undefined ? null : `${x(i)},${y(v)}`))
      .filter(Boolean)
      .join(" ");
    if (points) {
      svg.appendChild(el("polyline", { points, fill: "none", stroke: line.color, "stroke-width": line.width, "stroke-linejoin": "round" }));
    }
  });
}

async function loadChart(code) {
  try {
    const payload = await fetchJson(`/api/signals/${encodeURIComponent(code)}`);
    drawChart(payload);
  } catch (error) {
    console.error(error);
    document.getElementById("chart").innerHTML = "";
    document.getElementById("chart").appendChild(el("text", { x: 20, y: 40, fill: "#d9001b" }, "走势数据加载失败"));
  }
}

async function refresh() {
  const statusDot = document.getElementById("statusDot");
  const statusText = document.getElementById("statusText");
  try {
    const data = await fetchJson("/api/dashboard");
    statusDot.className = "dot";
    statusText.textContent = `数据源：${data.source || "unknown"}`;
    document.getElementById("updatedAt").textContent = data.updated_at ? `更新于 ${data.updated_at}` : "";
    renderIndices(data.overview || {});
    renderBreadth((data.overview || {}).breadth || {});
    renderAlerts(data.alerts || []);
    renderWatchlist(data.watchlist || []);
    populateSelect(data.watchlist || []);
    if (currentSymbol) await loadChart(currentSymbol);
  } catch (error) {
    statusDot.className = "dot error";
    statusText.textContent = "连接失败";
    console.error(error);
  }
}

document.getElementById("symbolSelect").addEventListener("change", (event) => {
  currentSymbol = event.target.value;
  loadChart(currentSymbol);
});

refresh();
setInterval(refresh, 30000);
