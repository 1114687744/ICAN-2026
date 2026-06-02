/* ============================================================
   AI 仓库环境管理看板 — 数据驱动逻辑
   - 30 秒拉取一次后端 /api/current + /api/latest
   - 数字补间动画（350ms）
   - 状态徽章 + 顶栏连接状态联动
   - 历史 min/avg/max 统计
   - 倒计时显示下次刷新
   - 失败时降级，不抛错；UI 标红"连接失败"
   ============================================================ */

const API = (window.API_BASE || "") + "/api";
const REFRESH_MS = 30_000;        // 30 秒
const COUNTDOWN_TICK_MS = 1_000;  // 倒计时 1 秒/格

/* -------- 阈值（与卡片徽章联动） --------
   默认普通仓储；用户在弹窗里配置仓库画像后，会按画像覆盖。 */
const DEFAULT_TEMP_TH  = { okMin: 10, okMax: 28, warnMax: 35 };
const DEFAULT_LIGHT_TH = { dim: 60, bright: 200 };
let TEMP_TH  = { ...DEFAULT_TEMP_TH };
let LIGHT_TH = { ...DEFAULT_LIGHT_TH };

/* 仓库画像（持久化在 localStorage，并同步给后端） */
const PROFILE_KEY = "ican.warehouse.profile";
let warehouseProfile = null;

function applyProfile(p) {
  warehouseProfile = p;
  // 阈值：温度按用户区间，向外各放 ~25% 作为预警边界
  if (p && typeof p.tempMin === "number" && typeof p.tempMax === "number") {
    const span = Math.max(1, p.tempMax - p.tempMin);
    TEMP_TH = {
      okMin: p.tempMin,
      okMax: p.tempMax,
      warnMax: p.tempMax + span * 0.25,
    };
  } else {
    TEMP_TH = { ...DEFAULT_TEMP_TH };
  }
  // 光照偏好：怕光仓 ADC 越低越好；喜光仓越高越好；不敏感用默认
  if (p && p.lightPref === "avoid") {
    LIGHT_TH = { dim: -Infinity, bright: 80 };   // 超过 80 即视为偏亮告警
  } else if (p && p.lightPref === "prefer") {
    LIGHT_TH = { dim: 120, bright: Infinity };   // 低于 120 即偏暗告警
  } else {
    LIGHT_TH = { ...DEFAULT_LIGHT_TH };
  }
  updateProfileSummary();
}

function updateProfileSummary() {
  const btn = document.getElementById("btn-config");
  const summary = document.getElementById("profile-summary");
  if (warehouseProfile && warehouseProfile.name) {
    btn.classList.add("is-set");
    const range = (warehouseProfile.tempMin != null && warehouseProfile.tempMax != null)
      ? ` · ${warehouseProfile.tempMin}~${warehouseProfile.tempMax}°C` : "";
    summary.textContent = warehouseProfile.name + range;
  } else {
    btn.classList.remove("is-set");
    summary.textContent = "未配置仓库";
  }
}

/* -------- 工具：数字补间（避免数字突变，280ms 内 ease 到目标） -------- */
function tween(el, to, decimals = 1, ms = 350) {
  const fromText = el.textContent;
  const from = parseFloat(fromText);
  if (isNaN(from) || from === to) {
    el.textContent = to.toFixed(decimals);
    return;
  }
  const start = performance.now();
  const ease = t => 1 - Math.pow(1 - t, 3); // easeOutCubic
  function step(now) {
    const p = Math.min(1, (now - start) / ms);
    el.textContent = (from + (to - from) * ease(p)).toFixed(decimals);
    if (p < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

function flash(el) {
  el.classList.remove("is-flash");
  void el.offsetWidth;             // 重置动画
  el.classList.add("is-flash");
}

/* -------- 状态徽章规则 -------- */
function tempBadge(t) {
  if (t == null) return ["待采集", "badge", "none"];
  if (t < TEMP_TH.okMin)  return ["过低", "badge badge-alert", "alert"];
  if (t < TEMP_TH.okMax)  return ["正常", "badge badge-ok", "ok"];
  if (t < TEMP_TH.warnMax) return ["偏高", "badge badge-warn", "warn"];
  return ["过高 预警", "badge badge-alert", "alert"];
}
function lightBadge(l) {
  if (l == null) return ["待采集", "badge", "none"];
  if (l < LIGHT_TH.dim)    return ["偏暗", "badge badge-warn", "warn"];
  if (l < LIGHT_TH.bright) return ["正常", "badge badge-ok", "ok"];
  return ["偏亮", "badge badge-warn", "warn"];
}
function setBadge(id, [text, cls /*, level*/]) {
  const el = document.getElementById(id);
  el.textContent = text;
  el.className = cls;
}
function setMetricLevel(card, level) {
  card.classList.remove("is-warn", "is-alert");
  if (level === "warn")  card.classList.add("is-warn");
  if (level === "alert") card.classList.add("is-alert");
}

function setStatus(state, text) {
  const el = document.getElementById("status");
  el.classList.remove("is-ok", "is-error", "is-pending");
  el.classList.add("is-" + state);
  el.querySelector(".status-text").textContent = text;
}

/* -------- AI 建议格式化：把【环境评估】【风险研判】【处置建议】拆三段 -------- */
function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[c]);
}
function formatAdvice(text) {
  const re = /【([^】]+)】/g;
  const parts = [];
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (parts.length) parts[parts.length - 1].body = text.slice(last, m.index);
    parts.push({ tag: m[1], body: "" });
    last = m.index + m[0].length;
  }
  if (parts.length) parts[parts.length - 1].body = text.slice(last);
  if (!parts.length) return `<p class="advice-section">${escapeHtml(text)}</p>`;
  const clean = s => s.replace(/^[\s｜|·•、,，.。:：;；\-—]+|[\s｜|·•、,，:：;；\-—]+$/g, "").trim();
  return parts.map(p =>
    `<p class="advice-section"><span class="advice-tag">${escapeHtml(p.tag)}</span>${escapeHtml(clean(p.body))}</p>`
  ).join("");
}

function fmtTime(iso) {
  if (!iso) return "--";
  return iso.replace("T", " ").slice(0, 19);
}

/* -------- 历史统计 -------- */
function stats(arr) {
  if (!arr.length) return { min: null, max: null, avg: null };
  const min = Math.min(...arr);
  const max = Math.max(...arr);
  const avg = arr.reduce((a, b) => a + b, 0) / arr.length;
  return { min, max, avg };
}
function setStat(id, v, decimals = 1) {
  document.getElementById(id).textContent = v == null ? "--" : v.toFixed(decimals);
}

/* ============================================================
   Chart.js 配置
   ============================================================ */
const ctx = document.getElementById("chart").getContext("2d");
const tempGrad = ctx.createLinearGradient(0, 0, 0, 320);
tempGrad.addColorStop(0, "rgba(249, 115, 22, 0.30)");
tempGrad.addColorStop(1, "rgba(249, 115, 22, 0.00)");
const lightGrad = ctx.createLinearGradient(0, 0, 0, 320);
lightGrad.addColorStop(0, "rgba(6, 182, 212, 0.30)");
lightGrad.addColorStop(1, "rgba(6, 182, 212, 0.00)");

const chart = new Chart(ctx, {
  type: "line",
  data: {
    labels: [],
    datasets: [
      {
        label: "温度 (°C)",
        data: [],
        borderColor: "#f97316",
        backgroundColor: tempGrad,
        borderWidth: 2,
        tension: 0.35,
        pointRadius: 0,
        pointHoverRadius: 5,
        pointHoverBackgroundColor: "#f97316",
        pointHoverBorderColor: "#0b1220",
        pointHoverBorderWidth: 2,
        yAxisID: "y",
        fill: true,
      },
      {
        label: "光照 (ADC)",
        data: [],
        borderColor: "#06b6d4",
        backgroundColor: lightGrad,
        borderWidth: 2,
        tension: 0.35,
        pointRadius: 0,
        pointHoverRadius: 5,
        pointHoverBackgroundColor: "#06b6d4",
        pointHoverBorderColor: "#0b1220",
        pointHoverBorderWidth: 2,
        yAxisID: "y1",
        fill: true,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 280, easing: "easeOutCubic" },
    interaction: { mode: "index", intersect: false },
    plugins: {
      legend: { display: false },
      tooltip: {
        backgroundColor: "rgba(11,18,32,0.96)",
        titleColor: "#f8fafc",
        bodyColor: "#cbd5e1",
        borderColor: "rgba(148,163,184,0.22)",
        borderWidth: 1,
        padding: 10,
        boxPadding: 6,
        titleFont: { family: "JetBrains Mono", size: 11 },
        bodyFont: { family: "Inter", size: 12 },
      },
    },
    scales: {
      x: {
        ticks: { color: "#64748b", font: { family: "JetBrains Mono", size: 10 }, maxTicksLimit: 8 },
        grid: { color: "rgba(148,163,184,0.06)", drawTicks: false },
      },
      y: {
        type: "linear",
        position: "left",
        title: { display: true, text: "温度 °C", color: "#f97316", font: { size: 11 } },
        ticks: { color: "#94a3b8", font: { family: "JetBrains Mono", size: 10 } },
        grid: { color: "rgba(148,163,184,0.06)" },
      },
      y1: {
        type: "linear",
        position: "right",
        title: { display: true, text: "光照 ADC", color: "#06b6d4", font: { size: 11 } },
        ticks: { color: "#94a3b8", font: { family: "JetBrains Mono", size: 10 } },
        grid: { drawOnChartArea: false },
        min: 0,
        max: 255,
      },
    },
  },
});

/* ============================================================
   主流程
   ============================================================ */
let lastTemp = null, lastLight = null;
let countdown = REFRESH_MS / 1000;

/* -------- 告警事件流 --------
   仅在状态切换时记录（ok→warn / warn→alert / alert→ok 等），
   避免每 30 秒重复刷屏。最多保留 8 条。 */
const EVENTS_MAX = 8;
const events = [];
const lastLevel = { temp: null, light: null };

function nowHHMM() {
  const d = new Date();
  return `${String(d.getHours()).padStart(2,"0")}:${String(d.getMinutes()).padStart(2,"0")}:${String(d.getSeconds()).padStart(2,"0")}`;
}

function pushEvent(source, level, msg, value) {
  events.unshift({ time: nowHHMM(), source, level, msg, value });
  if (events.length > EVENTS_MAX) events.length = EVENTS_MAX;
  renderEvents();
}

function renderEvents() {
  const list = document.getElementById("events-list");
  const counter = document.getElementById("events-count");
  counter.textContent = events.length;
  if (!events.length) {
    list.innerHTML = `<li class="events-empty">暂无告警，环境运行正常</li>`;
    return;
  }
  list.innerHTML = events.map(e => `
    <li class="event-row lvl-${e.level}">
      <span class="event-time mono">${e.time}</span>
      <span class="event-source">${escapeHtml(e.source)}</span>
      <span class="event-msg">${escapeHtml(e.msg)}</span>
      <span class="event-value mono">${escapeHtml(e.value)}</span>
    </li>
  `).join("");
}

function trackLevel(source, newLevel, label, value) {
  const prev = lastLevel[source];
  if (prev === newLevel) return;
  lastLevel[source] = newLevel;
  if (prev === null) return;            // 首次采集不算告警
  const sourceName = source === "temp" ? "温度" : "光照";
  if (newLevel === "ok") {
    pushEvent(sourceName, "info", `${label}已恢复正常`, value);
  } else if (newLevel === "warn" || newLevel === "alert") {
    pushEvent(sourceName, newLevel, label, value);
  }
}

async function refresh() {
  try {
    const [current, history] = await Promise.all([
      fetch(`${API}/current`).then(r => r.json()),
      fetch(`${API}/latest`).then(r => r.json()),
    ]);

    const t = current.temperature, l = current.light;
    const tempEl = document.getElementById("temp");
    const lightEl = document.getElementById("light");

    if (t != null) {
      tween(tempEl, t, 1);
      if (lastTemp !== null && Math.abs(t - lastTemp) >= 0.1) flash(tempEl.parentElement);
      lastTemp = t;
    } else {
      tempEl.textContent = "--";
    }
    if (l != null) {
      tween(lightEl, l, 0);
      if (lastLight !== null && l !== lastLight) flash(lightEl.parentElement);
      lastLight = l;
    } else {
      lightEl.textContent = "--";
    }

    const tInfo = tempBadge(t), lInfo = lightBadge(l);
    setBadge("temp-badge",  tInfo);
    setBadge("light-badge", lInfo);

    setMetricLevel(document.querySelector(".metric-temp"),  tInfo[2]);
    setMetricLevel(document.querySelector(".metric-light"), lInfo[2]);
    if (t != null) trackLevel("temp",  tInfo[2], tInfo[0], `${t.toFixed(1)} °C`);
    if (l != null) trackLevel("light", lInfo[2], lInfo[0], `${l} ADC`);

    const adviceEl = document.getElementById("advice");
    if (current.ai_advice) {
      adviceEl.innerHTML = formatAdvice(current.ai_advice);
      adviceEl.classList.remove("is-pending");
      const s = document.getElementById("advice-status");
      s.textContent = "已就绪";
      s.className = "badge badge-ok";
    }

    const temps  = history.map(r => r.temperature).filter(v => v != null);
    const lights = history.map(r => r.light).filter(v => v != null);
    const tStat = stats(temps), lStat = stats(lights);
    setStat("temp-min", tStat.min);  setStat("temp-avg", tStat.avg);  setStat("temp-max", tStat.max);
    setStat("light-min", lStat.min, 0); setStat("light-avg", lStat.avg, 0); setStat("light-max", lStat.max, 0);

    document.getElementById("last-update").textContent = fmtTime(current.timestamp);
    document.getElementById("record-count").textContent = history.length;

    chart.data.labels = history.map(r => (r.timestamp || "").slice(11, 19));
    chart.data.datasets[0].data = history.map(r => r.temperature);
    chart.data.datasets[1].data = history.map(r => r.light);
    chart.update("active");

    setStatus("ok", "已连接");
  } catch (e) {
    console.error("数据获取失败", e);
    setStatus("error", "连接失败");
    const s = document.getElementById("advice-status");
    s.textContent = "离线";
    s.className = "badge badge-alert";
  } finally {
    countdown = REFRESH_MS / 1000;
  }
}

/* -------- 倒计时 -------- */
setInterval(() => {
  countdown = Math.max(0, countdown - 1);
  document.getElementById("next-refresh").textContent = countdown;
}, COUNTDOWN_TICK_MS);

/* -------- 启动 -------- */
/* 仓库配置弹窗：localStorage 保存 + POST 到后端 */
function openModal() {
  const modal = document.getElementById("modal-config");
  const form = document.getElementById("form-config");
  if (warehouseProfile) {
    form.name.value = warehouseProfile.name || "";
    form.tempMin.value = warehouseProfile.tempMin ?? "";
    form.tempMax.value = warehouseProfile.tempMax ?? "";
    form.lightPref.value = warehouseProfile.lightPref || "indifferent";
    form.notes.value = warehouseProfile.notes || "";
  }
  modal.hidden = false;
  setTimeout(() => form.name.focus(), 30);
}
function closeModal() {
  document.getElementById("modal-config").hidden = true;
}

function syncProfile(profile) {
  return fetch(`${API}/profile`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(profile),
  }).catch((err) => console.warn("画像同步后端失败", err));
}

document.getElementById("btn-config").addEventListener("click", openModal);
document.getElementById("modal-config").addEventListener("click", (e) => {
  if (e.target.dataset.close !== undefined) closeModal();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") closeModal();
});
document.getElementById("form-config").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const tMin = parseFloat(fd.get("tempMin"));
  const tMax = parseFloat(fd.get("tempMax"));
  if (isNaN(tMin) || isNaN(tMax) || tMin >= tMax) {
    alert("温度区间无效：下限必须小于上限");
    return;
  }
  const profile = {
    name: String(fd.get("name") || "").trim(),
    tempMin: tMin,
    tempMax: tMax,
    lightPref: fd.get("lightPref") || "indifferent",
    notes: String(fd.get("notes") || "").trim(),
  };
  localStorage.setItem(PROFILE_KEY, JSON.stringify(profile));
  applyProfile(profile);
  closeModal();
  await syncProfile(profile);
  refresh();
});

try {
  const saved = JSON.parse(localStorage.getItem(PROFILE_KEY) || "null");
  applyProfile(saved);
} catch { applyProfile(null); }

if (warehouseProfile) syncProfile(warehouseProfile);

refresh();
setInterval(refresh, REFRESH_MS);
