"""冒煙測試:驗證各模組元件,不進入互動式無限迴圈。"""

import sys
import tempfile
from pathlib import Path

# 像素框含方框字元,確保 stdout 用 UTF-8 以免測試環境主控台編碼報錯
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import pixel
import stats
import timer
from pomodoro import Settings, build_parser, positive_int

failures = []


def check(name, cond):
    print(f"[{'PASS' if cond else 'FAIL'}] {name}")
    if not cond:
        failures.append(name)


# --- stats:讀寫 round-trip 與容錯 ---
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / "data" / "stats.json"

    # 空檔案 -> 空結構
    empty = stats.load_stats(p)
    check("load_stats 不存在回傳空結構", empty == {"version": 1, "daily": {}})

    # 記錄兩顆番茄
    stats.record_pomodoro(p, 25)
    stats.record_pomodoro(p, 25)
    data = stats.load_stats(p)
    from datetime import date
    today = date.today().isoformat()
    check("record_pomodoro 累加 count", data["daily"][today]["count"] == 2)
    check("record_pomodoro 累加 focus_minutes",
          data["daily"][today]["focus_minutes"] == 50)
    check("stats.json 已建立", p.exists())

    # 損毀檔案 -> 仍回傳空結構,不崩潰
    p.write_text("{ this is not valid json", encoding="utf-8")
    check("load_stats 損毀檔容錯", stats.load_stats(p) == {"version": 1, "daily": {}})

    # show_stats 不應拋例外
    stats.record_pomodoro(p, 25)  # 重新寫入有效資料
    print("--- show_stats 輸出 ---")
    stats.show_stats(p)
    print("--- show_stats(all) 輸出 ---")
    stats.show_stats(p, show_all=True)
    check("show_stats 正常執行", True)

# --- positive_int 驗證 ---
import argparse
check("positive_int 接受正整數", positive_int("25") == 25)
for bad in ("0", "-3", "abc"):
    try:
        positive_int(bad)
        check(f"positive_int 拒絕 '{bad}'", False)
    except argparse.ArgumentTypeError:
        check(f"positive_int 拒絕 '{bad}'", True)

# --- argparse 解析 ---
parser = build_parser()
a = parser.parse_args(["start", "--work", "30", "--short", "10", "--rounds", "3",
                       "--no-sound"])
check("parser 解析 --work", a.work == 30)
check("parser 解析 --short", a.short == 10)
check("parser 解析 --rounds", a.rounds == 3)
check("parser 解析 --no-sound", a.no_sound is True)
b = parser.parse_args(["stats", "--all"])
check("parser 解析 stats --all", b.command == "stats" and b.all is True)

# --- phase_sequence 規則 ---
s = Settings(work_min=25, short_break_min=5, long_break_min=15, rounds_per_long=4)
sess = timer.PomodoroSession(s)
seq = sess.phase_sequence()
got = [next(seq) for _ in range(8)]
expected_phases = ["work", "short_break", "work", "short_break",
                   "work", "short_break", "work", "long_break"]
check("phase_sequence 階段順序正確", [g[0] for g in got] == expected_phases)
check("phase_sequence 第 4 輪後為長休息", got[7] == ("long_break", 15, 4))

# --- 格式化工具 ---
check("format_time 25:00", pixel.format_time(1500) == "25:00")
check("format_time 補零", pixel.format_time(65) == "01:05")

# --- 像素渲染:寬度對齊(右邊框是否對齊) ---
check("vis_len 忽略 ANSI 色碼", pixel.vis_len(pixel.TOMATO + "ab" + pixel.RESET) == 2)
check("vis_len 全形字算 2", pixel.vis_len("專注") == 4)
big = pixel.big_time("24:59", pixel.TOMATO)
check("big_time 產生 5 列", len(big) == 5)
check("big_time 各列等寬", len({pixel.vis_len(r) for r in big}) == 1)

frame = pixel.build_frame("work", 1500, 1500, 1, 4, paused=False)
widths = {pixel.vis_len(line) for line in frame}
check("build_frame 每行等寬(邊框對齊)", len(widths) == 1)
check("build_frame 頂底為邊框", frame[0].startswith(pixel.GRAY) and "┏" in frame[0]
      and "┛" in frame[-1])
# 暫停狀態也要能正常產生且對齊
pframe = pixel.build_frame("work", 1500, 1500, 1, 4, paused=True)
check("build_frame 暫停狀態等寬", len({pixel.vis_len(l) for l in pframe}) == 1)

# --- run_phase 在測試模式可正常倒數結束(無按鍵 -> 'done') ---
s_test = Settings(work_min=1, test_mode=True)  # 1 "分鐘" = 1 秒
sess_test = timer.PomodoroSession(s_test)
print("\n--- run_phase 倒數測試(約 1 秒)---")
result = sess_test.run_phase("work", 1, 1)
check("run_phase 自然結束回傳 'done'", result == "done")

print()
if failures:
    print(f"!!! {len(failures)} 項失敗:{failures}")
    raise SystemExit(1)
print("全部通過!")
