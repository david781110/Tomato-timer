// 用 Web Audio 發出 3 聲 1000Hz / 250ms 的嗶聲,對應 Python 版 winsound.Beep(1000, 250)。
// 播完後關閉此 offscreen 文件以釋放資源(下次再由 background 重新建立)。

chrome.runtime.onMessage.addListener((msg) => {
  if (!msg || msg.target !== "offscreen" || msg.type !== "beep") return;
  beepThreeTimes();
});

function beepThreeTimes() {
  try {
    const ctx = new (self.AudioContext || self.webkitAudioContext)();
    const freq = 1000;
    const durMs = 250;
    const gapMs = 80;
    for (let i = 0; i < 3; i++) {
      const start = ctx.currentTime + (i * (durMs + gapMs)) / 1000;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = "square";
      osc.frequency.value = freq;
      gain.gain.value = 0.15; // 音量別太大
      osc.connect(gain).connect(ctx.destination);
      osc.start(start);
      osc.stop(start + durMs / 1000);
    }
    const totalMs = 3 * (durMs + gapMs) + 250;
    setTimeout(() => {
      try { window.close(); } catch (e) {}
    }, totalMs);
  } catch (e) {
    try { window.close(); } catch (_) {}
  }
}
