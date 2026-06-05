// 統計持久化:以 chrome.storage.local 的 "stats" 鍵記錄每天完成的番茄數與專注時間。
// 資料結構沿用 Python 版:{ version, daily: { "YYYY-MM-DD": { count, focus_minutes } } }

const VERSION = 1;

function emptyStats() {
  return { version: VERSION, daily: {} };
}

// 本地日期 → "YYYY-MM-DD"
function dateKey(d = new Date()) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

export async function loadStats() {
  const { stats } = await chrome.storage.local.get("stats");
  if (!stats || typeof stats !== "object" || typeof stats.daily !== "object") {
    return emptyStats();
  }
  return stats;
}

// 記錄一顆「完整完成」的工作番茄,累加當天的 count 與 focus_minutes。
export async function recordPomodoro(focusMinutes) {
  const stats = await loadStats();
  const key = dateKey();
  const day = stats.daily[key] || { count: 0, focus_minutes: 0 };
  day.count += 1;
  day.focus_minutes += focusMinutes;
  stats.daily[key] = day;
  await chrome.storage.local.set({ stats });
}

// 彙總今日、累積與近 7 天明細,供 popup 顯示。
export async function getSummary() {
  const stats = await loadStats();
  const daily = stats.daily;
  const todayKey = dateKey();
  const today = daily[todayKey] || { count: 0, focus_minutes: 0 };

  let totalCount = 0;
  let totalMinutes = 0;
  for (const d of Object.values(daily)) {
    totalCount += d.count;
    totalMinutes += d.focus_minutes;
  }

  const recent = [];
  for (let i = 0; i < 7; i++) {
    const d = new Date();
    d.setDate(d.getDate() - i);
    const k = dateKey(d);
    if (daily[k]) recent.push({ date: k, ...daily[k] });
  }

  return {
    today: { date: todayKey, ...today },
    totalCount,
    totalMinutes,
    days: Object.keys(daily).length,
    recent,
  };
}
