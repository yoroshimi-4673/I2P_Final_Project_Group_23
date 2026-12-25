# SAVE-03｜各欄自動存檔

## 受測版本

`test_main` 與 GitHub 的 `test_main` 均為 `8879d9823147ef6cf42089ec2509ff642f947dd4`。以本機工作區執行，包含未提交的 ANIM-01、花盆與 Demo 教學。開始時 Git 已列出三份存檔和兩張縮圖刪除，本批保留該狀態。參考基準後已新增一項 Demo 教學測試。

## 存檔與遷移

- 主選單只變更新遊戲預設，初裝關閉。舊版沿用原有設定。首次更動預設時若仍有未遷移舊檔，在原設定檔保留當時的 `legacy_autosave`，不批次改寫進度。
- 已存檔時，遊戲內切換立即生效，使用原 `CountTo100/audio.json` 的 `autosave_slot_N` 與該欄 `saved_at` 配對。下次成功存檔把值一併寫入 `save_metadata.autosave_enabled`，移除該欄暫存設定。新存檔時間戳保留微秒，畫面仍顯示月日、時分。
- 尚未第一次寫入的新遊戲只在該次遊玩保留開關，首次成功儲存時落檔。即使選到既有欄位，也不會先改掉原進度或原設定。搬移尚未再次存檔的進度時，最新開關仍位於使用者設定中。
- 手動另存及覆寫複製目前設定，原欄不變。取消、寫入失敗和刪除失敗不轉移設定。成功刪除一併清理。無有效欄位、Demo、GM/F8、GAME OVER 等受限狀態不提供欄位開關。

## 修改與驗證

- `controllers/settings_controller.py`、`controllers/save_controller.py`、`managers/save_manager.py` 處理預設、欄位、遷移及成功寫入後的切換。
- `game_home.py`、`ui/game_ui.py`、`ui/save_ui.py`、`data/locales/en.json` 區分設定範圍，使用原時間圖示，日期移至右下。欄位尺寸、選取與點擊區沿用舊版。
- `test/test_save03.py` 新增四項測試。`test/test_autosave_final.py` 原先假設讀取第二欄沿用第一欄開關，現先驗證第二欄關閉、再切換開啟，保留原有寫入、通知與失敗斷言。
- 首輪整合發現第四章時間聯動的五個預設案例遭誤擋。由遊戲入口提供正式試玩判定後，時間聯動和設定相關 18 項均通過，未改動時間聯動測試。

| 完整回歸 | 項目 | PASS | FAIL / ERROR | SKIP |
|---|---:|---:|---:|---:|
| 開發前中文、英文各 | 618 | 615 | 0 / 0 | 3 |
| 最終中文 | 622 | 619 | 0 / 0 | 3 |
| 最終英文 | 622 | 619 | 0 / 0 | 3 |

中英文各自使用隔離專案、使用者目錄及虛擬 SDL。以 unittest discover 探索 test/test_*.py，英文於每個案例開始時指定 en。跳過項目為既有 test_keyboard、test_mouse、test_wasd。涵蓋 R01～R07、25 個檢查點、2 秒通知、去重、結局、彩蛋、試玩及舊版回流。

另用三個 Python 程序驗證重啟、跨欄覆寫，切換開關前後三份 JSON 及三張縮圖內容與修改時間一致。實際主迴圈驗證 GM/F8 和 Demo 無正式開關命中區，欄位及設定未被寫入。

git diff --check 通過。953 筆資料、素材及使用者檔案比對中，只有預定修改的 data/locales/en.json 有差異，其餘 952 筆大小、時間及 SHA-256 均一致。兩份最終回歸副本與工作區的九個本批程式、語系及測試檔案雜湊相符。

## 800×600 離屏畫面

| 情境 | 中文 | 英文 |
|---|---|---|
| 三欄開關混合 | [中文](SAVE-03/mixed-zh.png) | [English](SAVE-03/mixed-en.png) |
| 正常、空白與損毀 | [中文](SAVE-03/invalid-zh.png) | [English](SAVE-03/invalid-en.png) |
| 主選單預設值 | [中文](SAVE-03/default-zh.png) | [English](SAVE-03/default-en.png) |
| 遊戲內目前欄位 | [中文](SAVE-03/slot-zh.png) | [English](SAVE-03/slot-en.png) |

## 待人工驗收

- [ ] 用測試資料在兩欄設定不同值，重啟、切換主選單預設並分別讀檔，確認舊欄不受影響。
- [ ] 在指定事件確認只有開啟的目前欄位更新，通知約兩秒消失。另存後核對來源與目的欄。
- [ ] 中英文各用方向鍵、Enter 和滑鼠檢查三欄、刪除確認及返回；試玩確認無法變更正式設定。
