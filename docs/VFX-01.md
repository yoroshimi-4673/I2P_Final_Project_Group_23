# VFX-01 共用轉場與第四章 CG

## 基準與變更

`yoroshimi-4673/I2P_Final_Project_Group_23` 的 `test_main` 起始 HEAD 為 `478495a7cecebe4eef0afec363bce23cd442991b`，工作樹乾淨。本機追蹤分支一致。SSH 金鑰驗證失敗，改由 GitHub 比對遠端，領先與落後均為 0。

- `ui/scene_effects.py` 新增序列播放、快照淡化與 CG 句次表。`game_home.py` 以主迴圈 dt 更新，沿用 GameUI 圖片快取。
- `controllers/interaction_controller.py`、`managers/story_manager.py` 在遮罩中點執行換房。`managers/audio_events.py` 依實際狀態變化派發特效與既有 AudioManager 音效。
- `data/endings.json`、`ui/game_ui.py` 更新四張結局圖及解鎖後的圖鑑縮圖。結局與適用的存檔預覽共用 ENDINGS。
- 新增 `test/test_vfx.py`。更新 `test/` 下的 `test_chapter2_flow.py`、`test_autosave_checkpoints.py`、`test_hud_frame_integration.py`、`test_t3_room.py`。

## 驗收

| 項目 | 自動驗證與範圍 |
| --- | --- |
| 正式素材 | 4 組 92 張 800×600 RGBA，逐張解碼，驗證首尾透明及各幀時間邊界。8 個同步音檔與既有音檔內容一致。 |
| 過場 | 換房 420 ms 於 210 ms 切換，白門 640 ms 於 320 ms 切換。驗證取消、跨幀、重複輸入與出生房間。 |
| 回饋 | 解謎 960 ms、取得 640 ms。成功與同時取得合併，保留通知。驗證還原一天、世界線合併及重設後不重播。 |
| 淡化 | 對話 250 ms、CG 440 ms、互動提示 160 ms。同圖延續，快速跳句只保留一次混合。跑酷、倒數、即時小遊戲及限時沉默維持直接操作。 |
| 第四章 | 依對照表逐句比對 10 張圖、14 組起訖及範圍外背景。四條路線結局依序採 A3、B2、C2、D1，BAD END 與水世界不變。 |
| 回歸 | R01～R07、五彩蛋、FLOWER、終端機、25 個自動存檔點、Demo、GM/F8 與音訊沿用既有測試。 |

## 測試與資料安全

在獨立專案副本執行 `python -X utf8 -m unittest discover -s test -p "test_*.py" -v`，重導使用者目錄，使用 SDL 離屏顯示與虛擬音訊。

- 開發前 574 項，3 個測試方法產生 6 筆失敗紀錄，0 錯誤，3 略過。舊預期仍指向先前的水龍頭把手素材、家具、窗台和 NPC 位置。本批依已提交的素材和 FLOWER 配置修正精確斷言，尋路測試加入矮櫃多邊形。未改原地圖或終端機。
- 首輪整合測試的兩條存檔路線在同一幀連續換房，已讓腳本推進每次轉場的完整時長，保留所有存檔斷言。
- 最終 581 項，578 通過、0 失敗、0 錯誤、3 略過，耗時 261.142 秒。略過仍為 keyboard、mouse、wasd 三個互動程式。git diff --check 通過。
- 另在隔離主迴圈執行 16 次讀檔，逐次檢查動畫與快照清除、下一幀沒有成功或取得特效。另比對四條路線的結局畫面、已解鎖與未解鎖圖鑑、存檔預覽引用的路徑。
- 比對 886 個檔案的 SHA-256、長度及修改時間，僅結局配置 `data/endings.json` 有預期差異。正式存檔、永久結局、原始素材及 `.gitignore` 未變更。未加入特效存檔欄位。

## 離屏截圖

使用主迴圈及隔離測試資料。換房與白門透過按鈕觸發，解謎畫面用測試事件觸發，CG 直接定位至指定句次。

[換房暗場](VFX-01/room.png) · [白門暖光](VFX-01/door.png) · [解謎完成](VFX-01/clear.png)

[A 路線第 4 句](VFX-01/A1.png) · [B 結局第 2 句](VFX-01/B2.png) · [C 結局第 10 句](VFX-01/C2.png) · [D 路線第 5 句](VFX-01/D1.png)

[結局圖鑑](VFX-01/codex.png) 使用記憶體內的六結局解鎖狀態，未寫入永久紀錄。

## 保留事項

第八拍回音已可載入及播放 1440 ms。正式光波觸發與傳輸音效時序留至 VFX-02。既有主選單缺少 `icon_gm.png` 的警告仍在，未替換素材。待 VFX-02 完成後集中確認實機轉場流暢度、連續操作、實際音量及同步。
