# Faster Whisper 批量翻譯工具 (GUI 無人值守外掛版)

本專案是針對 [Faster-Whisper-TransWithAI-ChickenRice](https://github.com/TransWithAI/Faster-Whisper-TransWithAI-ChickenRice) 語音辨識與翻譯工具所開發的圖形化介面 (GUI) 外掛程式。

它提供了一個現代化、美觀的暗色風格介面，支援遞迴資料夾掃描、無人值守批量處理，以及靈活的現有字幕備份/跳過/覆蓋策略，讓您能輕鬆且有效率地進行整批影片與音訊的日文轉中文翻譯。

---

## 🛠️ 安裝說明

1. 下載本專案的以下檔案：
   - `批量翻譯GUI.exe` (已封裝好的執行檔，內置 3D 質感圖示)
   - `gui_batch_translate.py` (Python 原始碼，供二次開發或除錯)
   - `app_icon.ico` (應用程式圖示)
2. 將這些檔案複製並貼上到您的 **Faster Whisper 發行版套件根目錄** 下（即與 `infer.exe` 放置在同一個資料夾中）。
3. **(僅若您使用 Python 執行源碼)**：請在終端機安裝簡繁轉換相依套件：
   ```powershell
   pip install opencc-python-reimplemented
   ```

---

## 🚀 執行與使用

您可以使用以下兩種方式之一來啟動介面：

### 方式一：直接執行 (推薦)
在根目錄中，直接雙擊 **`批量翻譯GUI.exe`**。這將直接啟動圖形介面，不需手動開啟終端機或輸入任何指令。

### 方式二：使用 Python 執行源碼
在終端機中切換至本程式目錄，並輸入：
```powershell
python gui_batch_translate.py
```
*(若原始碼中需要處理圖示轉換，可能需要安裝 Pillow 庫：`pip install Pillow`)*

---

## ✨ 主要功能特點

* **多模型自動切換與完整性檢查**：
  * **任務自動對應模型**：當任務選取 **Translate (翻譯)** 時，自動對應並載入 `models/whisper-large-v2-translate-zh-v0.2-st-ct2` 模型；選取 **Transcribe (轉錄)** 時，自動對應並載入 `models/whisper-ja-1.5B-ct2` 模型。
  * **檔案缺失彈窗提醒**：啟動前自動檢測模型目錄下 `model.bin` 以及 `config.json`, `vocabulary.json`, `tokenizer.json`, `preprocessor_config.json` 等必要的設定與分詞檔案。如果有任何檔案遺失，程式會在日誌中輸出紅色警告，並**彈出警告對話視窗**列出所有缺失檔案與對應的 Hugging Face 模型下載網址。
  * **安全降級機制**：若檢測到對應的 `model.bin` 檔案不存在，則會安全降級回退到預設 `models/` 目錄下的模型，防止程式閃退。
* **自動簡繁轉換 (OpenCC)**：支援整合本地端 OpenCC 簡繁體中文轉換設定與執行管道，提供多種模式（如 `簡體 ➔ 台灣正體`、`簡體 ➔ 繁體字對字`、`簡體 ➔ 香港繁體` 等）切換，預設支援台灣正體慣用詞彙轉換（例如自動將「软件」轉為「軟體」，「程序」轉為「程式」）。
* **歷史進度與資料夾記憶**：
  * 自動載入/保存 `translation_progress.json`。中途手動中斷或關閉後，下次再次啟動時會從先前未完成的檔案開始。
  * **自動記住上一次翻譯所選取的資料夾路徑**，重啟程式後自動填入，不需重複尋找路徑，實現無縫中斷重啟。
* **無人值守佇列**：自動遞迴掃描所選資料夾中所有的音視頻檔案，並依序進行翻譯。即使中間有單一檔案因為格式不支援或硬體限制而翻譯失敗，系統也會自動記錄並跳過，**繼續處理下一個檔案**，絕不停頓。
* **背景多執行緒運作**：翻譯運算全部在背景執行緒運作，GUI 介面在執行時依然反應靈敏，不會出現凍結或「未回應」的情況。
* **字幕處理策略**：
  * **備份並翻譯 (預設)**：若同名 `.srt` 檔案已存在，會自動移入新建的 `SRT` 子目錄備份（檔名重複時會自動附帶時間戳記），避免不小心覆蓋了原有的手動校對字幕。
  * **跳過**：若偵測到影片已存在對應的字幕檔，則直接跳過，加速佇列進度。
  * **覆蓋**：強制重新翻譯並直接覆蓋舊字幕。
* **即時日誌與狀態回饋**：
  * 清晰的整體進度條與「已完成: X / Y」數字顯示。
  * 捲動式控制台，即時輸出核心日誌，並以不同顏色標記狀態（成功為綠色、出錯為紅色、處理中為青色）。
  * 設有「取消任務」按鈕，可隨時終止當前正在處理的 `infer.exe` 進程並清空佇列。

---

## 📄 開源致謝

* 本外掛調用的翻譯核心基於 [AI汉化组](https://t.me/transWithAI) 開源的 [Faster-Whisper-TransWithAI-ChickenRice](https://github.com/TransWithAI/Faster-Whisper-TransWithAI-ChickenRice) 專案。
* 基於 [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper)。
