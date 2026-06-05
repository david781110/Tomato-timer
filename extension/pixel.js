// 像素渲染:把 "MM:SS" 用 3x5 點陣字型畫成像素方塊(canvas)。
// 字型資料與配色由 Python 版 pixel.py 移植而來。

// ANSI 256 色 → hex
export const COLORS = {
  work: "#ff5f5f", // 番茄紅(203)
  short_break: "#87d787", // 短休綠(114)
  long_break: "#5fd7d7", // 長休青(80)
  gray: "#585858", // 邊框、未填滿(240)
  dim: "#8a8a8a", // 暫停時(245)
  yellow: "#ffd75f", // 百分比(221)
};

export const PHASE_LABELS = {
  work: "專注中",
  short_break: "短休息",
  long_break: "長休息",
};

// 3x5 像素字型('#' 為實心像素)
const FONT = {
  "0": ["###", "# #", "# #", "# #", "###"],
  "1": [" # ", "## ", " # ", " # ", "###"],
  "2": ["###", "  #", "###", "#  ", "###"],
  "3": ["###", "  #", "###", "  #", "###"],
  "4": ["# #", "# #", "###", "  #", "  #"],
  "5": ["###", "#  ", "###", "  #", "###"],
  "6": ["###", "#  ", "###", "# #", "###"],
  "7": ["###", "  #", "  #", "  #", "  #"],
  "8": ["###", "# #", "###", "# #", "###"],
  "9": ["###", "# #", "###", "  #", "###"],
  ":": [" ", "#", " ", "#", " "],
};

const FONT_H = 5;
const GLYPH_GAP = 1; // 數字之間留一欄空像素

export function formatTime(totalSeconds) {
  const s = Math.max(0, Math.floor(totalSeconds));
  const m = Math.floor(s / 60);
  const ss = s % 60;
  return String(m).padStart(2, "0") + ":" + String(ss).padStart(2, "0");
}

// 把 "MM:SS" 畫到 canvas;cell 為每個像素方塊邊長。
export function drawPixelTime(canvas, text, color, cell = 10) {
  const glyphs = [...text].map((ch) => FONT[ch] || FONT["0"]);
  let cols = 0;
  for (const g of glyphs) cols += g[0].length;
  cols += GLYPH_GAP * (glyphs.length - 1);

  const w = cols * cell;
  const h = FONT_H * cell;
  if (canvas.width !== w) canvas.width = w;
  if (canvas.height !== h) canvas.height = h;

  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, w, h);
  ctx.fillStyle = color;

  let xCol = 0;
  for (const g of glyphs) {
    const gw = g[0].length;
    for (let r = 0; r < FONT_H; r++) {
      for (let c = 0; c < gw; c++) {
        if (g[r][c] === "#") {
          // 留 1px 縫隙呈現像素格感
          ctx.fillRect((xCol + c) * cell, r * cell, cell - 1, cell - 1);
        }
      }
    }
    xCol += gw + GLYPH_GAP;
  }
}
