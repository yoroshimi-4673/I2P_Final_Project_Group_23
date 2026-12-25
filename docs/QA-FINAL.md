# QA-FINAL｜《數到100》整合驗收

**交付前須排除存檔。** 在全新使用者目錄下，帶入 Git 已追蹤的 `managers/data/saves/` 後，三欄均為 DATA。排除該資料夾與舊版 `managers/data/save.json` 的副本，啟動前及正常關閉後均為三欄 NO DATA、永久結局 0/6。這是交付內容問題，未改讀檔規則或刪除紀錄。

## 受測版本

- Windows、Git 2.55.0.windows.5、Python 3.14.7、pygame-ce 2.5.8、SDL 2.32.10。
- `test_main` 與本機追蹤的 `origin/test_main` 同指 `8879d9823147ef6cf42089ec2509ff642f947dd4`（EN-02）。未查詢遠端伺服器。
- **基準不符**。工作樹含未提交 ANIM-01 的 `game_home.py`、`ui/game_ui.py`、`test/test_d2_wheel.py`、`docs/ANIM-01/`。以下測試包含這些變更。單獨匯出 HEAD 會缺水車動畫、測試及截圖。
- 使用四份獨立副本、獨立使用者與暫存目錄，SDL 虛擬顯示及音訊。中文使用預設值，英文在設定檔及每個測試開始時指定 en。測試內仍可主動切換語言。兩輪使用相同遊戲程式，未修改玩法、測試或素材。

## 結果

| 輪次 | 項目 | PASS | FAIL / ERROR | SKIP | 秒 |
|---|---:|---:|---:|---:|---:|
| 基準中文 |617|614|0 / 0|3|414.350|
| 基準英文 |617|614|0 / 0|3|397.544|
| 最終中文 |617|614|0 / 0|3|323.379|
| 最終英文 |617|614|0 / 0|3|310.070|

最終雙語合計 1,228 次 PASS，0 次 FAIL，6 次 SKIP（相同三項）。另計交付檢查 FAIL 2、音訊 BLOCKED 3、MANUAL 8 組。

測試入口為 `python -X utf8 -m unittest discover -s test -p "test_*.py" -v`。英文由 unittest 使用相同探索條件。三項跳過為 test_keyboard、test_mouse、test_wasd，列入下方人工項目。測試結果只涵蓋程式斷言，未把離屏測試當作實機操作。

| 自動檢查範圍 | 主要依據 |
|---|---|
| R01～R07、六結局、Scene 18 回流及水世界 | full_game_routes、bad_end、water_ending、chapter4_route 系列 |
| 五彩蛋、籃球、67 王三輪、回聲跑酷、相差兩拍 | egg_integration、basketball、final_polish03、parkour、vfx |
| 永恆之花、時間因果、碎片消耗、圖鑑及舊檔 | flower、flower_story、final_polish02、save_slots |
| 三欄、25 個自動存檔點、GAME OVER 安全回流、Demo 與 GM/F8 | autosave 系列、final_polish03、demo_chapter2、egg_integration |
| 800×600、焦點與點擊、尋路碰撞、語言切換及字幕 | polish、pathfinding、navigation_controller、bilingual_ui |
| 92 幀特效、10 張 CG 與 14 段映射、音訊去重、D2 供電及斷電 | vfx、audio 系列、d2_wheel |

精簡副本實際啟動 `game_home.py`，繪製 800×600 主選單後送出 QUIT 正常退出。12 份執行用 JSON 可解析，另含校訂來源的副本共 13 份。assets 中 805 張常見格式圖片及 data/audio.json 的 100 個不同音檔均可解碼。Python 匯入掃描只見 pygame 為外部依賴。未見遊戲程式寫死本機路徑，Git 追蹤清單未見 pyc、tmp、bak、log 或 zip。

## 交付差異與缺件

- **FAIL 2**。上述 Git 基準不符及原樣交付帶入三欄存檔。未重現需修補的遊戲程式錯誤。本批僅新增報告與啟動畫面。
- **BLOCKED 3**。缺 `VOICE_world_zero_count`、`zero_door_count`、`zero_handle`。這三項未計入已解碼的 100 個音檔。見 [AUDIO-03](AUDIO-03.md)。
- **MANUAL 圖片 2 項**。已查看 [探病許可證](../assets/序章/20.jpg)，右側效期被裁切。已查看 [T+0 日曆](../assets/素材庫/第二章/T+0/T+0_calendar_ui.png)，圖中文字為先關窗再澆水，現行提示為先澆水再關窗。未找到可核實的修正版，未補寫效期或替換圖片。

## 安裝與交付

在可寫入的遊戲目錄，以已驗證的 Python 3.14.7 執行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install pygame-ce==2.5.8
.\.venv\Scripts\python.exe -X utf8 game_home.py
```

本次使用已安裝環境，未重新連網安裝。依啟動驗證副本保留根目錄 Python 檔、assets、controllers、data（含 locales）、geometry、managers、mechanisms、move、story、ui、ui_code、ui_photo，維持相對路徑。附 README.md。不要夾帶存檔、縮圖、使用者設定、永久結局、data/english_localization_review.json、.git、.vscode、快取與虛擬環境。archive、tools、docs、test 可另供開發驗收，原庫追蹤維持不變。

安全比對涵蓋 958 份素材、資料、設定及存檔等檔案，SHA-256、大小及修改時間無差異。兩份最終副本的 ANIM-01 程式與測試雜湊均一致。git diff --check 通過，僅有兩份既有工作區檔案的 LF/CRLF 提醒。

## MANUAL｜集中驗收（含上列兩張圖片，共 8 項）

- [ ] 在乾淨電腦安裝正式交付包，確認首次啟動三空欄、零結局，切換中英文後重啟。
- [ ] 執行 test/test_keyboard.py、test/test_mouse.py、test/test_wasd.py，逐頁核對方向鍵、Enter、靜止滑鼠、點擊及探索碰撞。
- [ ] 雙語走 R01～R07、六結局及回流，檢查長台詞、圖鑑、終端機、白牆、CG、GAME OVER 存讀檔。
- [ ] 以 GM/F8 巡查五彩蛋、67 王、籃球、種花、回聲跑酷、相差兩拍，確認退出與 Demo 隔離。
- [ ] 實機聽音效與環境音，確認 D2 通電、調查、斷電、跨房、讀檔與 VFX 同步。
- [ ] 確認探病許可證裁切是否符合美術原意。
- [ ] 核對 T+0 日曆與目前照顧提示，待正式素材修訂。
- [ ] 以測試存檔驗證三欄、舊檔、自動存檔及永久結局跨重啟保留。

[本次首次啟動](QA-FINAL-start.png) · [EN-02 英文對話](EN-02/dialogue.png) · [六結局](EN-02/gallery.png) · [ANIM-01 水車](ANIM-01/D2_12.png)
