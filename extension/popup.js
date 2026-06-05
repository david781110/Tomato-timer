// popup:開啟時即時重繪倒數,按鈕送訊息給 background,並顯示設定與統計。
// 倒數畫面由 timer.endTime 在本地用 Date.now() 算出,不需背景每秒 tick。

import { drawPixelTime, formatTime, COLORS, PHASE_LABELS } from "./pixel.js";
import { getSummary } from "./stats.js";

const $ = (id) => document.getElementById(id);
const canvas = $("time");

let state = null; // { timer, settings }

function send(type, extra = {}) {
  return chrome.runtime.sendMessage({ type, ...extra });
}

function phaseColor(timer) {
  if (!timer.phase) return COLORS.gray;
  if (timer.paused) return COLORS.dim;
  return COLORS[timer.phase] || COLORS.work;
}

function remainingMs(timer) {
  if (!timer.running) return 0;
  if (timer.paused) return timer.remainingMs;
  return Math.max(0, timer.endTime - Date.now());
}

function idleRemainingMs(settings) {
  const unitMs = settings.test_mode ? 1000 : 60000;
  return settings.work_min * unitMs;
}

function render() {
  if (!state) return;
  const { timer, settings } = state;
  const color = phaseColor(timer);

  const remMs = timer.running ? remainingMs(timer) : idleRemainingMs(settings);
  drawPixelTime(canvas, formatTime(Math.ceil(remMs / 1000)), color);

  const labelEl = $("label");
  labelEl.textContent = timer.running ? `🍅 ${PHASE_LABELS[timer.phase] || ""}` : "🍅 番茄鐘";
  labelEl.style.color = color;

  $("round").textContent = !timer.running
    ? ""
    : timer.paused
    ? "⏸ 已暫停"
    : `輪次 ${timer.round}/${settings.rounds_per_long}`;

  const total = timer.totalMs || 1;
  let frac = timer.running ? (total - remMs) / total : 0;
  frac = Math.min(1, Math.max(0, frac));
  $("fill").style.width = frac * 100 + "%";
  $("fill").style.background = color;
  $("pct").textContent = String(Math.round(frac * 100)).padStart(3, " ") + "%";

  $("startBtn").disabled = timer.running;
  $("pauseBtn").disabled = !timer.running;
  $("pauseBtn").textContent = timer.paused ? "繼續" : "暫停";
  $("skipBtn").disabled = !timer.running;
  $("stopBtn").disabled = !timer.running;
}

function tick() {
  if (!state) return;
  const { timer } = state;
  // 偵測到時:請 background 推進並抓回新狀態(完成後 storage.onChanged 也會同步)
  if (timer.running && !timer.paused && remainingMs(timer) <= 0) {
    send("RECONCILE").then((s) => {
      if (s) state = s;
      render();
    });
    return;
  }
  render();
}

function syncSettingsInputs() {
  const s = state.settings;
  $("work").value = s.work_min;
  $("short").value = s.short_break_min;
  $("long").value = s.long_break_min;
  $("rounds").value = s.rounds_per_long;
  $("sound").checked = s.sound_on;
  $("test").checked = s.test_mode;
}

function clampInt(value, fallback) {
  const n = parseInt(value, 10);
  return Number.isFinite(n) && n > 0 ? n : fallback;
}

async function loadStatsView() {
  const sum = await getSummary();
  const fmt = (m) => {
    const h = Math.floor(m / 60);
    const mm = m % 60;
    return h ? `${h} 小時 ${mm} 分` : `${mm} 分`;
  };
  let html = `<div>今日 ${sum.today.date}:${sum.today.count} 顆,${fmt(sum.today.focus_minutes)}</div>`;
  html += `<div>累積:${sum.totalCount} 顆,${fmt(sum.totalMinutes)}(${sum.days} 天)</div>`;
  html += `<div class="recent-title">近 7 天:</div>`;
  if (sum.recent.length) {
    for (const r of sum.recent) {
      html += `<div class="recent">${r.date} — ${r.count} 顆 ${fmt(r.focus_minutes)}</div>`;
    }
  } else {
    html += `<div class="recent">(近 7 天無紀錄)</div>`;
  }
  $("stats").innerHTML = html;
}

// --- 事件 ---
$("startBtn").addEventListener("click", async () => {
  state = (await send("START")) || state;
  render();
});
$("pauseBtn").addEventListener("click", async () => {
  state = (await send(state.timer.paused ? "RESUME" : "PAUSE")) || state;
  render();
});
$("skipBtn").addEventListener("click", async () => {
  state = (await send("SKIP")) || state;
  render();
});
$("stopBtn").addEventListener("click", async () => {
  state = (await send("STOP")) || state;
  render();
});

$("saveBtn").addEventListener("click", async () => {
  const settings = {
    work_min: clampInt($("work").value, 25),
    short_break_min: clampInt($("short").value, 5),
    long_break_min: clampInt($("long").value, 15),
    rounds_per_long: clampInt($("rounds").value, 4),
    sound_on: $("sound").checked,
    test_mode: $("test").checked,
  };
  state = (await send("SAVE_SETTINGS", { settings })) || state;
  syncSettingsInputs();
  render();
});

$("toggleSettings").addEventListener("click", () => {
  const panel = $("panel");
  panel.classList.toggle("hidden");
  if (!panel.classList.contains("hidden")) loadStatsView();
});

// 背景改動 timer / settings 時即時同步畫面
chrome.storage.onChanged.addListener((changes, area) => {
  if (area !== "local" || !state) return;
  if (changes.timer) state.timer = changes.timer.newValue;
  if (changes.settings) state.settings = { ...state.settings, ...changes.settings.newValue };
  render();
});

async function init() {
  state = await send("RECONCILE");
  syncSettingsInputs();
  render();
  setInterval(tick, 250);
}

init();
