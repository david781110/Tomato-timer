"""核心計時:番茄鐘狀態機、倒數迴圈、非阻塞鍵盤控制與像素畫面渲染。

關鍵設計:用 time.monotonic() 算 deadline(避免 sleep 累積漂移),
搭配約 10Hz 的單執行緒輪詢迴圈,同時處理「精準計時 + 非阻塞鍵盤 + 暫停凍結」。
畫面用 ANSI 游標上移在原地重繪整個像素框,達到不閃爍的效果。
"""

import sys
import time

try:
    import msvcrt
    _HAS_MSVCRT = True
except ImportError:  # 非 Windows 平台時的保護
    _HAS_MSVCRT = False

import notify
import pixel
import stats

# 階段結束時的提醒文字
PHASE_END_MESSAGE = {
    "work": "工作結束,休息一下!",
    "short_break": "休息結束,繼續專注!",
    "long_break": "長休息結束,開始新的循環!",
}

POLL_INTERVAL = 0.1   # 輪詢間隔(秒)


def _read_keys() -> list:
    """非阻塞讀取目前緩衝區內所有按鍵,回傳小寫字母清單。

    方向鍵/功能鍵會回傳前導碼 '\\x00' 或 '\\xe0' 加上第二個位元組,
    本程式只用字母鍵,因此遇到前導碼就把後續位元組讀掉並忽略。
    """
    keys = []
    if not _HAS_MSVCRT:
        return keys
    while msvcrt.kbhit():
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            if msvcrt.kbhit():
                msvcrt.getwch()  # 丟棄功能鍵的第二個位元組
            continue
        keys.append(ch.lower())
    return keys


class PomodoroSession:
    """番茄鐘工作階段:依設定產生階段序列並逐一執行。"""

    def __init__(self, settings):
        self.settings = settings
        # 測試模式時把「分鐘」當「秒」算,方便快速驗證整個流程
        self.unit = 1 if getattr(settings, "test_mode", False) else 60

    def phase_sequence(self):
        """無限產生 (階段類型, 分鐘數, 第幾輪) 直到使用者離開。"""
        s = self.settings
        round_no = 0
        while True:
            round_no += 1
            yield ("work", s.work_min, round_no)
            if round_no % s.rounds_per_long == 0:
                yield ("long_break", s.long_break_min, round_no)
            else:
                yield ("short_break", s.short_break_min, round_no)

    def run_phase(self, phase: str, minutes: int, round_no: int) -> str:
        """執行單一階段的倒數,回傳 'done' | 'skipped' | 'quit'。

        畫面用 ANSI 在原地重繪:每次重繪先用 ESC[nF 把游標移回像素框頂端,
        再逐行清除並重印,因此整個框看起來像在原地更新而不會往下捲動。
        """
        total = minutes * self.unit
        deadline = time.monotonic() + total
        paused = False
        frozen_remaining = 0.0
        last_drawn = None        # 上次繪製的剩餘整數秒,變化時才重繪
        height = [None]          # 已繪製的框高度(用 list 讓內層函式可改寫)

        def draw(remaining_int):
            lines = pixel.build_frame(phase, remaining_int, total, round_no,
                                      self.settings.rounds_per_long, paused)
            buf = ""
            if height[0] is not None:
                buf += f"\x1b[{height[0]}F"   # 游標上移 n 行並回到第一欄
            for ln in lines:
                buf += "\x1b[2K" + ln + "\n"   # 清整行後重印
            height[0] = len(lines)
            sys.stdout.write(buf)
            sys.stdout.flush()

        while True:
            if paused:
                remaining = frozen_remaining
            else:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    draw(0)
                    return "done"

            for key in _read_keys():
                if key == "q":
                    return "quit"
                if key == "s":
                    return "skipped"
                if key == "p":
                    if paused:
                        # 恢復:用凍結時的剩餘秒數重設 deadline
                        deadline = time.monotonic() + frozen_remaining
                        paused = False
                    else:
                        # 暫停:記下當下剩餘秒數
                        frozen_remaining = deadline - time.monotonic()
                        paused = True
                    last_drawn = None  # 強制立刻重繪暫停狀態

            remaining_int = int(remaining + 0.999)  # 無條件進位顯示
            if remaining_int != last_drawn:
                draw(remaining_int)
                last_drawn = remaining_int

            time.sleep(POLL_INTERVAL)

    def run(self) -> None:
        """主迴圈:逐階段執行,完成工作番茄時寫入統計並發出提醒。"""
        s = self.settings
        print("🍅 番茄鐘開始!按 [p] 暫停、[s] 跳過、[q] 離開。\n")
        try:
            print("\x1b[?25l", end="", flush=True)  # 隱藏游標
            for phase, minutes, round_no in self.phase_sequence():
                result = self.run_phase(phase, minutes, round_no)

                if result == "quit":
                    return
                if result == "skipped":
                    print(f"  (已跳過{pixel.PHASE_LABELS.get(phase, phase)})\n")
                    continue

                # result == "done"
                if phase == "work":
                    stats.record_pomodoro(s.stats_path, s.work_min)
                notify.banner(PHASE_END_MESSAGE.get(phase, "時間到!"))
                notify.play_alert(s.sound_on)
                print()
        finally:
            print("\x1b[?25h", end="", flush=True)  # 還原游標
