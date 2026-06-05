"""通知:階段結束時的聲音提醒與終端機橫幅訊息。"""

try:
    import winsound
    _HAS_WINSOUND = True
except ImportError:  # 非 Windows 平台時優雅降級
    _HAS_WINSOUND = False


def play_alert(sound_on: bool = True) -> None:
    """發出聲音提醒(連續嗶三聲)。

    用 try/except 包住:遠端桌面、無音效裝置或非 Windows 環境時靜默,
    絕不讓提醒功能造成程式崩潰。sound_on=False 時不發聲。
    """
    if not sound_on or not _HAS_WINSOUND:
        return
    try:
        for _ in range(3):
            winsound.Beep(1000, 250)  # 1000 Hz,250 毫秒
    except Exception:
        # 部分環境 Beep 會丟出 RuntimeError,忽略即可
        pass


def banner(text: str) -> None:
    """印出醒目的框線橫幅訊息(用純 ASCII 以策終端相容)。"""
    width = 36
    print()  # 與上方倒數行留白
    print("=" * width)
    print(f" [!] {text}")
    print("=" * width)
