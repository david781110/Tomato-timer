"""像素風格渲染:大型方塊數字、ANSI 256 色、復古邊框與進度條。

所有字串可能含 ANSI 色彩碼;計算顯示寬度時會先把色彩碼濾掉,並把
中日韓全形字元算成 2 欄,確保右邊框能精準對齊。
"""

import re
import unicodedata

# --- ANSI 色彩(256 色,Windows Terminal 支援) ---
RESET = "\x1b[0m"
TOMATO = "\x1b[38;5;203m"   # 番茄紅
GREEN = "\x1b[38;5;114m"    # 短休綠
CYAN = "\x1b[38;5;80m"      # 長休青
GRAY = "\x1b[38;5;240m"     # 邊框、未填滿
DIM = "\x1b[38;5;245m"      # 暫停時的數字
YELLOW = "\x1b[38;5;221m"   # 百分比

PHASE_LABELS = {
    "work": "專注中",
    "short_break": "短休息",
    "long_break": "長休息",
}

PHASE_COLORS = {
    "work": TOMATO,
    "short_break": GREEN,
    "long_break": CYAN,
}

# --- 3x5 像素字型('#' 為實心像素,空白為空) ---
FONT = {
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
}

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_GLYPH_SEP = "  "  # 數字之間留一個空像素的間隔


def _char_width(ch: str) -> int:
    if ord(ch) >= 0x1F000:  # emoji / 符號通常佔 2 欄
        return 2
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


def vis_len(s: str) -> int:
    """計算字串的終端顯示寬度(忽略 ANSI 色碼,全形字算 2)。"""
    clean = _ANSI_RE.sub("", s)
    return sum(_char_width(c) for c in clean)


def format_time(seconds: int) -> str:
    m, s = divmod(max(0, int(seconds)), 60)
    return f"{m:02d}:{s:02d}"


def _expand(pattern_row: str) -> str:
    """把字型的一列('#'/' ')放大成像素方塊('##'/'  ')。"""
    return "".join("██" if c == "#" else "  " for c in pattern_row)


def big_time(text: str, color: str) -> list:
    """把 'MM:SS' 渲染成 5 列大型像素數字(已上色)。"""
    rows = ["", "", "", "", ""]
    for i, ch in enumerate(text):
        glyph = FONT.get(ch, FONT["0"])
        for r in range(5):
            rows[r] += _expand(glyph[r])
            if i != len(text) - 1:
                rows[r] += _GLYPH_SEP
    return [f"{color}{row}{RESET}" for row in rows]


def _pad_center(s: str, width: int) -> str:
    pad = width - vis_len(s)
    left = pad // 2
    return " " * left + s + " " * (pad - left)


def _pad_split(left: str, right: str, width: int) -> str:
    mid = width - vis_len(left) - vis_len(right)
    return left + " " * max(1, mid) + right


def _frame(rows: list) -> list:
    """把內容列包進復古邊框。rows 為 ('center', text) 或 ('split', l, r)。"""
    needed = []
    for row in rows:
        if row[0] == "center":
            needed.append(vis_len(row[1]))
        else:
            needed.append(vis_len(row[1]) + vis_len(row[2]) + 1)
    cw = max(needed)
    pad = 2  # 邊框內左右留白

    bar = "━" * (cw + 2 * pad)
    out = [f"{GRAY}┏{bar}┓{RESET}"]
    for row in rows:
        if row[0] == "center":
            content = _pad_center(row[1], cw)
        else:
            content = _pad_split(row[1], row[2], cw)
        out.append(f"{GRAY}┃{RESET}{' ' * pad}{content}{' ' * pad}{GRAY}┃{RESET}")
    out.append(f"{GRAY}┗{bar}┛{RESET}")
    return out


def build_frame(phase, remaining, total, round_no, rounds_per_long,
                paused) -> list:
    """組出整個像素番茄鐘畫面,回傳多行字串清單。"""
    label = PHASE_LABELS.get(phase, phase)
    color = DIM if paused else PHASE_COLORS.get(phase, TOMATO)

    big = big_time(format_time(remaining), color)

    frac = 0.0 if total <= 0 else (total - remaining) / total
    frac = min(1.0, max(0.0, frac))
    bar_w = 24
    fill = int(round(frac * bar_w))
    bar = f"{color}{'█' * fill}{GRAY}{'░' * (bar_w - fill)}{RESET}"
    pct = f"{YELLOW}{int(frac * 100):3d}%{RESET}"

    right = "⏸ 已暫停" if paused else f"輪次 {round_no}/{rounds_per_long}"

    rows = [("split", f"{color}🍅 {label}{RESET}", f"{GRAY}{right}{RESET}"),
            ("center", "")]
    rows += [("center", line) for line in big]
    rows += [("center", ""),
             ("split", bar, pct),
             ("center", ""),
             ("center", f"{GRAY}[p]暫停  [s]跳過  [q]離開{RESET}")]
    return _frame(rows)
