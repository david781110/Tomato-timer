# 🍅 番茄鐘 (Pomodoro Timer)

一個純 Python、零安裝的**像素風格**終端機番茄鐘。專注計時、聲音提醒、每日統計,全部用 Python 標準函式庫實作,免裝任何套件。

> 📦 **GitHub**:<https://github.com/david781110/Tomato-timer>

```
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃  🍅 專注中                 輪次 1/4  ┃
┃                                      ┃
┃  ██████  ██████      ██████  ██████  ┃
┃  ██  ██      ██  ██  ██  ██  ██      ┃
┃  ██  ██  ██████      ██  ██  ██████  ┃
┃  ██  ██  ██      ██  ██  ██      ██  ┃
┃  ██████  ██████      ██████  ██████  ┃
┃                                      ┃
┃  ██████████████░░░░░░░░░░       58%  ┃
┃                                      ┃
┃      [p]暫停  [s]跳過  [q]離開       ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
```

> 實際畫面有 ANSI 色彩:工作為番茄紅、短休綠、長休青,並會在原地不閃爍地更新。

> 番茄工作法:專注工作 25 分鐘 → 休息 5 分鐘為一個循環,每完成 4 輪後改成 15 分鐘的長休息,幫助你維持專注並適時放鬆。

## ✨ 功能

- **基本計時** — 標準番茄循環(預設 25 分工作 / 5 分短休 / 每 4 輪 15 分長休),可開始、暫停、繼續、跳過、離開。
- **聲音提醒** — 每個階段結束時發出聲音 + 終端機醒目橫幅,並自動進入下一階段。
- **統計記錄** — 自動記錄每天完成幾顆番茄、累積專注時間,隨時查詢。
- **可自訂時間** — 工作、休息、長休息分鐘數與輪數都能自己設定。

## 🚀 快速開始

需求:**Windows** + **Python 3**(用 `python --version` 確認)。**無需** `pip install`——全程只用 Python 標準函式庫。

### 1. 取得專案

用 git 從 GitHub 複製:

```powershell
git clone https://github.com/david781110/Tomato-timer.git
cd Tomato-timer
```

> 沒有 git 也可以:到 <https://github.com/david781110/Tomato-timer> 按 **Code → Download ZIP**,下載後解壓縮即可。

### 2. 啟動

最簡單的方式 — 直接雙擊 **`番茄鐘.bat`**,即以預設值開始。

或在 PowerShell / 終端機執行:

```powershell
python pomodoro.py
```

## 📖 使用方式

```powershell
python pomodoro.py                      # 以預設值開始(25 / 5 / 15,每 4 輪長休)
python pomodoro.py start --work 50 --short 10 --long 20 --rounds 3
python pomodoro.py start --no-sound     # 關閉聲音提醒
python pomodoro.py stats                # 查看統計(今日 + 累積 + 近 7 天)
python pomodoro.py stats --all          # 顯示完整歷史
```

### 計時中的鍵盤控制

| 按鍵 | 作用 |
| :--: | ---- |
| `p`  | 暫停 / 繼續(暫停期間時間凍結) |
| `s`  | 跳過目前階段,直接進入下一個 |
| `q`  | 離開番茄鐘 |

> 也可以隨時按 `Ctrl + C` 離開,已完成的番茄不會遺失。

### 參數說明

| 參數 | 縮寫 | 預設 | 說明 |
| ---- | :--: | :--: | ---- |
| `--work`   | `-w` | 25 | 工作分鐘數 |
| `--short`  | `-s` | 5  | 短休息分鐘數 |
| `--long`   | `-l` | 15 | 長休息分鐘數 |
| `--rounds` | `-r` | 4  | 每幾輪工作後進入長休息 |
| `--no-sound` | | 關閉 | 關閉聲音提醒 |
| `--test` | | 關閉 | 測試模式:把「分鐘」當「秒」跑,快速體驗整個流程 |

例如想快速看完整循環長什麼樣子:

```powershell
python pomodoro.py start --test --rounds 2
```

## 📊 統計資料

統計會自動存到腳本旁的 `data\stats.json`,格式如下:

```json
{
  "version": 1,
  "daily": {
    "2026-06-04": { "count": 6, "focus_minutes": 150 }
  }
}
```

只有**完整完成**的工作番茄才會計入;跳過或中途離開的不算。即使檔案損毀,程式也能照常啟動(自動回到空統計)。

## 🧩 Chrome 擴充功能版

除了終端機版,本專案另含一個 **Chrome 擴充功能**(`extension/` 資料夾),把同樣的像素番茄鐘搬到瀏覽器工具列,點圖示就能用,且**背景持續計時**——關掉視窗、切換分頁都繼續跑,時間到自動跳系統通知並響鈴。

> 跨平台:擴充功能版在 Windows / macOS / Linux 的 Chrome 都能用(不像終端機版依賴 Windows 專屬模組)。

**安裝(個人自用,免上架):**

1. 開啟 Chrome,網址列輸入 `chrome://extensions/`
2. 開啟右上角的 **開發者模式**
3. 點 **載入未封裝項目**,選擇本專案的 `extension/` 資料夾
4. 工具列出現 🍅 番茄圖示,點它即可開始

技術重點:Manifest V3、用 `chrome.alarms` + 截止時間做背景計時、`chrome.storage.local` 存統計與設定、offscreen document 以 Web Audio 響鈴、canvas 重現像素方塊數字。設定與統計都在 popup 內的「⚙ 設定 / 統計」展開。

> 圖示由 `extension/icons/gen_icons.py` 以純標準函式庫產生,想換樣式可改該腳本重跑。

## 🗂️ 專案結構

```
First_CC\
├── pomodoro.py     # 進入點:命令列參數、設定、啟動、啟用 ANSI 色彩
├── timer.py        # 核心:計時迴圈、鍵盤控制、原地不閃爍重繪
├── pixel.py        # 像素渲染:大型方塊數字、ANSI 色彩、復古邊框
├── stats.py        # 統計讀寫
├── notify.py       # 聲音與橫幅提醒
├── test_smoke.py   # 冒煙測試
├── 番茄鐘.bat       # 一鍵啟動捷徑(Windows)
├── data\
│   └── stats.json  # 統計資料(首次完成番茄時自動建立)
└── extension\      # Chrome 擴充功能版(Manifest V3,瀏覽器內使用)
    ├── manifest.json
    ├── background.js   # service worker:狀態機、alarms、通知、響鈴
    ├── offscreen.html / offscreen.js  # Web Audio 響鈴
    ├── popup.html / popup.css / popup.js  # 介面與控制
    ├── pixel.js        # canvas 像素數字
    ├── stats.js        # chrome.storage 統計
    └── icons\          # 圖示與產生腳本
```

## 🧪 測試

```powershell
python test_smoke.py
```

驗證統計讀寫、容錯、參數解析、階段循環邏輯等,全部通過即代表核心功能正常。

---

純標準函式庫實作,無第三方相依。盡情專注吧!🍅
