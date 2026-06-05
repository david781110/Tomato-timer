"""番茄鐘 (Pomodoro Timer) — 終端機版進入點。

用法:
    python pomodoro.py                 # 以預設值開始(25/5/15,每 4 輪長休)
    python pomodoro.py start --work 50 --short 10 --long 20 --rounds 3
    python pomodoro.py start --no-sound
    python pomodoro.py start --test     # 測試模式:把「分鐘」當「秒」跑
    python pomodoro.py stats            # 查看統計
    python pomodoro.py stats --all      # 顯示完整歷史
"""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import stats
from timer import PomodoroSession

# 統計檔放在腳本旁的 data\,避免受當前工作目錄影響
STATS_PATH = Path(__file__).parent / "data" / "stats.json"


@dataclass
class Settings:
    work_min: int = 25
    short_break_min: int = 5
    long_break_min: int = 15
    rounds_per_long: int = 4
    sound_on: bool = True
    test_mode: bool = False
    stats_path: Path = STATS_PATH


def positive_int(value: str) -> int:
    """argparse 用的型別:只接受正整數(拒絕 0 與負數)。"""
    try:
        ivalue = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{value}' 不是整數")
    if ivalue <= 0:
        raise argparse.ArgumentTypeError(f"必須是正整數,收到 {ivalue}")
    return ivalue


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pomodoro",
        description="終端機版番茄鐘:專注計時、聲音提醒、統計記錄。",
    )
    sub = parser.add_subparsers(dest="command")

    start = sub.add_parser("start", help="開始番茄鐘(預設)")
    start.add_argument("-w", "--work", type=positive_int, default=25,
                       help="工作分鐘數(預設 25)")
    start.add_argument("-s", "--short", type=positive_int, default=5,
                       help="短休息分鐘數(預設 5)")
    start.add_argument("-l", "--long", type=positive_int, default=15,
                       help="長休息分鐘數(預設 15)")
    start.add_argument("-r", "--rounds", type=positive_int, default=4,
                       help="每幾輪工作後進入長休息(預設 4)")
    start.add_argument("--no-sound", action="store_true",
                       help="關閉聲音提醒")
    start.add_argument("--test", action="store_true",
                       help="測試模式:把分鐘當秒跑,快速驗證流程")

    stats_p = sub.add_parser("stats", help="查看統計")
    stats_p.add_argument("--all", action="store_true",
                         help="顯示完整歷史(預設只顯示近 7 天)")

    return parser


def run_start(args) -> None:
    settings = Settings(
        work_min=args.work,
        short_break_min=args.short,
        long_break_min=args.long,
        rounds_per_long=args.rounds,
        sound_on=not args.no_sound,
        test_mode=args.test,
    )
    PomodoroSession(settings).run()


def enable_vt_mode() -> None:
    """在 Windows 主控台啟用 ANSI 虛擬終端處理,讓色彩與游標控制碼生效。

    Windows Terminal 預設已支援,但舊版 conhost.exe 需手動開啟。
    用 ctypes 設定 console mode;失敗時(如非 Windows 或無主控台)靜默略過。
    """
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        ENABLE_VT = 0x0004
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | ENABLE_VT)
    except Exception:
        pass


def main(argv=None) -> int:
    # 確保中文與符號在 Windows 終端正常輸出,並啟用 ANSI(VT)模式
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    enable_vt_mode()

    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "stats":
            stats.show_stats(STATS_PATH, show_all=args.all)
        else:
            # 無子命令時等同 start;但 start 專屬參數需要補預設值
            if args.command is None:
                args = parser.parse_args(["start"])
            run_start(args)
    except KeyboardInterrupt:
        # Ctrl+C:還原游標、印離開訊息,已完成的番茄已在當下寫入,不會遺失
        print("\x1b[?25h\n已退出,下次見!")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
