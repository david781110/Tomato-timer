// Service worker:番茄鐘狀態機。
//
// MV3 的 worker 會在閒置後被終止,不能靠 setInterval 持續倒數,因此採用
// 「存截止時間(endTime)+ chrome.alarms」模式:倒數由 endTime - now 算出,
// 階段結束由 alarm(或 popup 偵測到 0 時送來的 RECONCILE)觸發推進。

import { recordPomodoro } from "./stats.js";

const DEFAULT_SETTINGS = {
  work_min: 25,
  short_break_min: 5,
  long_break_min: 15,
  rounds_per_long: 4,
  sound_on: true,
  test_mode: false, // 開啟時把「分鐘」當「秒」跑,方便快速驗證
};

const PHASE_LABELS = { work: "專注中", short_break: "短休息", long_break: "長休息" };
const PHASE_END_MESSAGE = {
  work: "工作結束,休息一下!",
  short_break: "休息結束,繼續專注!",
  long_break: "長休息結束,開始新的循環!",
};
const ALARM_NAME = "pomodoro-phase-end";

const EMPTY_TIMER = {
  running: false,
  paused: false,
  phase: null,
  round: 0,
  endTime: null,
  remainingMs: 0,
  totalMs: 0,
};

async function getSettings() {
  const { settings } = await chrome.storage.local.get("settings");
  return { ...DEFAULT_SETTINGS, ...(settings || {}) };
}

async function getTimer() {
  const { timer } = await chrome.storage.local.get("timer");
  return timer || { ...EMPTY_TIMER };
}

async function setTimer(timer) {
  await chrome.storage.local.set({ timer });
}

function phaseMinutes(phase, s) {
  if (phase === "work") return s.work_min;
  if (phase === "short_break") return s.short_break_min;
  return s.long_break_min;
}

function phaseDurationMs(phase, s) {
  const unitSec = s.test_mode ? 1 : 60;
  return phaseMinutes(phase, s) * unitSec * 1000;
}

// 階段推進規則(對應 Python 的 phase_sequence):
//   起始/休息結束 → 下一輪 work;work 結束 → 第 N 輪整除 rounds_per_long 走長休,否則短休。
function nextPhase(phase, round, s) {
  if (phase === "work") {
    const type = round % s.rounds_per_long === 0 ? "long_break" : "short_break";
    return { phase: type, round };
  }
  return { phase: "work", round: round + 1 };
}

async function startPhase(phase, round, s) {
  const totalMs = phaseDurationMs(phase, s);
  const endTime = Date.now() + totalMs;
  await setTimer({ running: true, paused: false, phase, round, endTime, remainingMs: totalMs, totalMs });
  await chrome.alarms.clear(ALARM_NAME);
  await chrome.alarms.create(ALARM_NAME, { when: endTime });
}

async function start() {
  const s = await getSettings();
  const next = nextPhase(null, 0, s); // → work, round 1
  await startPhase(next.phase, next.round, s);
}

async function pause() {
  const t = await getTimer();
  if (!t.running || t.paused) return;
  const remainingMs = Math.max(0, t.endTime - Date.now());
  await setTimer({ ...t, paused: true, remainingMs, endTime: null });
  await chrome.alarms.clear(ALARM_NAME);
}

async function resume() {
  const t = await getTimer();
  if (!t.running || !t.paused) return;
  const endTime = Date.now() + t.remainingMs;
  await setTimer({ ...t, paused: false, endTime });
  await chrome.alarms.clear(ALARM_NAME);
  await chrome.alarms.create(ALARM_NAME, { when: endTime });
}

async function skip() {
  const t = await getTimer();
  if (!t.running) return;
  const s = await getSettings();
  const next = nextPhase(t.phase, t.round, s);
  await startPhase(next.phase, next.round, s);
}

async function stop() {
  await chrome.alarms.clear(ALARM_NAME);
  await setTimer({ ...EMPTY_TIMER });
}

let advancing = false; // 避免 alarm 與 popup 同時觸發造成重複推進

async function completePhase() {
  if (advancing) return;
  advancing = true;
  try {
    const t = await getTimer();
    if (!t.running || t.paused || !t.endTime || Date.now() < t.endTime) return;
    const s = await getSettings();
    const finished = t.phase;
    if (finished === "work") {
      await recordPomodoro(s.work_min);
    }
    notify(PHASE_END_MESSAGE[finished] || "時間到!", finished);
    if (s.sound_on) playBeep();
    const next = nextPhase(finished, t.round, s);
    await startPhase(next.phase, next.round, s);
  } finally {
    advancing = false;
  }
}

// 對外的「對齊」:時間到就推進,否則不動。popup 偵測到 0 或 alarm 觸發時呼叫。
async function reconcile() {
  await completePhase();
}

function notify(message, phase) {
  const label = PHASE_LABELS[phase] || "";
  chrome.notifications.create({
    type: "basic",
    iconUrl: "icons/icon128.png",
    title: `🍅 番茄鐘 — ${label}`,
    message,
    priority: 2,
  });
}

// --- offscreen 響鈴(service worker 沒有 AudioContext) ---
async function ensureOffscreen() {
  if (await chrome.offscreen.hasDocument()) return;
  await chrome.offscreen.createDocument({
    url: "offscreen.html",
    reasons: ["AUDIO_PLAYBACK"],
    justification: "播放番茄鐘階段結束的提示音",
  });
}

async function playBeep() {
  try {
    await ensureOffscreen();
    await chrome.runtime.sendMessage({ target: "offscreen", type: "beep" });
  } catch (e) {
    // 無音訊環境時靜默,不影響計時
  }
}

// --- 事件接線 ---
chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === ALARM_NAME) reconcile();
});

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (!msg || msg.target === "offscreen") return; // 給 offscreen 的訊息不在此處理
  (async () => {
    switch (msg.type) {
      case "START": await start(); break;
      case "PAUSE": await pause(); break;
      case "RESUME": await resume(); break;
      case "SKIP": await skip(); break;
      case "STOP": await stop(); break;
      case "RECONCILE": await reconcile(); break;
      case "SAVE_SETTINGS": {
        const merged = { ...(await getSettings()), ...(msg.settings || {}) };
        await chrome.storage.local.set({ settings: merged });
        break;
      }
    }
    sendResponse({ timer: await getTimer(), settings: await getSettings() });
  })();
  return true; // 非同步回覆
});
