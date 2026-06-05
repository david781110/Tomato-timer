"""統計持久化:以 JSON 檔記錄每天完成的番茄鐘數量與累積專注時間。

資料結構:
{
    "version": 1,
    "daily": {
        "2026-06-04": {"count": 6, "focus_minutes": 150}
    }
}
"""

import json
import os
from datetime import date, timedelta
from pathlib import Path

VERSION = 1
WIDTH = 36  # 統計輸出的框線寬度


def _empty_stats() -> dict:
    return {"version": VERSION, "daily": {}}


def load_stats(path: Path) -> dict:
    """讀取統計檔。檔案不存在或內容損毀時回傳空結構,絕不讓壞檔中斷程式。"""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return _empty_stats()

    # 基本結構防護:缺欄位時補上,避免後續存取出錯
    if not isinstance(data, dict):
        return _empty_stats()
    data.setdefault("version", VERSION)
    if not isinstance(data.get("daily"), dict):
        data["daily"] = {}
    return data


def _save_stats(path: Path, data: dict) -> None:
    """原子寫入:先寫暫存檔再 os.replace,避免中途中斷造成損毀。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def record_pomodoro(path: Path, focus_minutes: int) -> None:
    """記錄一顆「完整完成」的工作番茄,累加當天的 count 與 focus_minutes。"""
    data = load_stats(path)
    today = date.today().isoformat()
    day = data["daily"].setdefault(today, {"count": 0, "focus_minutes": 0})
    day["count"] += 1
    day["focus_minutes"] += focus_minutes
    _save_stats(path, data)


def _format_minutes(total_minutes: int) -> str:
    """把分鐘數轉成易讀的「X 小時 Y 分」。"""
    hours, minutes = divmod(total_minutes, 60)
    if hours:
        return f"{hours} 小時 {minutes} 分"
    return f"{minutes} 分"


def show_stats(path: Path, show_all: bool = False) -> None:
    """顯示今日與彙總統計;show_all=True 時列出所有歷史日期。"""
    data = load_stats(path)
    daily = data["daily"]

    print("=" * WIDTH)
    print(" 番茄鐘統計")
    print("=" * WIDTH)

    if not daily:
        print(" 目前還沒有任何紀錄,開始你的第一顆番茄吧!")
        print("=" * WIDTH)
        return

    today = date.today().isoformat()
    today_data = daily.get(today, {"count": 0, "focus_minutes": 0})
    print(f" 今日 ({today}):")
    print(f"   完成 {today_data['count']} 顆,專注 "
          f"{_format_minutes(today_data['focus_minutes'])}")

    total_count = sum(d["count"] for d in daily.values())
    total_minutes = sum(d["focus_minutes"] for d in daily.values())
    print("-" * WIDTH)
    print(f" 累積:完成 {total_count} 顆,專注 {_format_minutes(total_minutes)}")
    print(f" 共記錄 {len(daily)} 天")

    # 近 7 天(或全部)逐日明細
    print("-" * WIDTH)
    if show_all:
        print(" 完整歷史:")
        days = sorted(daily.keys(), reverse=True)
    else:
        print(" 近 7 天:")
        recent = [(date.today() - timedelta(days=i)).isoformat() for i in range(7)]
        days = [d for d in recent if d in daily]

    if days:
        for d in days:
            info = daily[d]
            print(f"   {d}  {info['count']:>2} 顆  "
                  f"{_format_minutes(info['focus_minutes'])}")
    else:
        print("   (近 7 天無紀錄)")
    print("=" * WIDTH)
