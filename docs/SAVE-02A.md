# SAVE-02A｜自動存檔設定與共用架構

## A. 開發前 Git 狀態

test_main 與本機 origin/test_main 一致。HEAD 為 cdc409ac6952a3aa1da692bbf6a72db48ae11726「存檔介面與固定視窗最終整合驗收」。git status 乾淨，工作區及暫存區 diff 均空。前五筆依序為 cdc409a、d355ffa、8796605、05fdbfb、2f2045c。從版本、文件及測試確認 UI-01A～C、AUDIO-01～03、五個彩蛋與 R01～R07 均已整合。

## B. 開發前基準

Windows、Python 3.14.7、pygame-ce 2.5.8。基準 522 項，519 通過，失敗及錯誤各 0，跳過 3，266.640 秒。基準、專項、離屏截圖與最終測試各用不同暫存專案。複製排除 .git、快取、存檔目錄與 save.json，確認工作目錄，重新指定 HOME、USERPROFILE、APPDATA、LOCALAPPDATA、TEMP、TMP。兩個 SDL 驅動均使用 dummy。正式路徑只做檔案盤點。

## C. 既有自動存檔呼叫盤點

全文搜尋 Python 的 autosave_active_slot、_save、save_game 及實際 JSON 寫入路徑。以下行號以開發前版本為準。

|入口|原本行為|本次處理|
|---|---|---|
|game_home.py 973，finish_dialogue_and_open_ready_puzzle|第二、三章末共用一處呼叫|沿用完成事件，由控制器驗證|
|game_home.py 2261，跑酷更新|三段各在 complete 且 finish_parkour_section 成功後呼叫|保留順序，驗證錨點及對話|
|managers/story_manager.py 99，register_water_ending|首次結局登錄後覆寫目前欄位|移除寫檔|
|controllers/save_controller.py 34、69、94|手動、章末經 _save 匯入 save_manager.save_game|手動仍獨立於開關，僅自動路徑啟用暫存檔回讀驗證|
|managers/save_manager.py 386、511|_write_slot 暫存及替換 JSON，手動另處理截圖|沿用相同路徑與格式|

其餘直接存檔呼叫位於測試。使用者設定、永久圖鑑、刪除欄位不屬於進度自動存檔。

## D. 每個檔案及變更原因

|檔案|目的|
|---|---|
|controllers/settings_controller.py|布林載入、點擊、保存及失敗清理|
|controllers/save_controller.py|權限、事件去重、結果、非探索位置、欄位切換|
|game_home.py|注入同一設定、正式遊戲判斷與 UI 狀態|
|managers/save_manager.py|原子替換前用 _read_slot 檢查自動存檔|
|managers/story_manager.py|事件生命週期、第二章完成、防止重複結算、解除水世界覆寫|
|story/chapter3_story.py|路線確定後標記 AS-08|
|story/chapter4_story.py|三段 ID 與區段結算事件|
|ui/game_ui.py|共用設定框、切換標籤及說明|
|test/test_audio_sfx.py|test_save_only_after_success 加入關閉與成功自存，確認不播手動成功音|
|test/test_chapter3_flow.py|test_chapter_end_and_d1_save_round_trip 分別驗證無欄位、關、開。test_restore_bridge_restarts_instead_of_loading_a_partial_cutscene 補上進入 Scene 14 的前置步驟|
|test/test_egg_integration.py|test_e04_terminal_route 明確手存兩欄並禁止結局呼叫自存。test_water_exit_load_and_archive 開啟開關核對 D2 原檔。主迴圈測試工具擷取實際設定按鈕|
|test/test_fixed_window.py|test_game_home、test_settings 加入按鈕集合與動作，保留舊解析度區域、重疊與原按鈕檢查|
|test/test_full_game_routes.py|R01～R07 明確開啟開關，增加章二存檔及 AS-08 檢查，關閉時驗證兩章都沒有存檔|
|test/test_save_slots.py|test_settings_and_slot_ui_render_missing_or_corrupt_thumbnail 更新完整按鈕集合|
|test/test_water_ending.py|test_archive_slots_reload_and_legacy 驗證欄一保留 D2、欄二手存結局。原 test_save_failure_and_unbound_slot 改為 test_water_unlock_without_any_slot_write，禁止呼叫自存或磁碟寫入|
|test/test_autosave_settings.py|新增下表九項|
|docs/SAVE-02A.md|本報告|
|docs/SAVE-02A/|新增 O 節列出的五個 PNG|

|新增測試|驗證原因|
|---|---|
|test_defaults_and_old_settings|首次、舊設定、非布林與損壞 JSON|
|test_persistence_and_write_failure|跨重啟、靜音音量、未知鍵、替換失敗與後續保存|
|test_guards|無效欄位、模式、演出、地圖及錯誤狀態|
|test_attempt_lifetime_and_atomic_failure|事件重送、關閉後開啟、驗證或替換失敗、新局與離場|
|test_manual_binding|手動取消、覆寫失敗、成功改綁、三欄隔離|
|test_five_checkpoints|兩種開關狀態、真實區段物理、讀檔後續推進、無殘留座標|
|test_hint_and_hover|文案、懸停、邊界及空間|
|test_route_without_autosave|關閉後從頭完成 R01，驗證永久結局解鎖且沒有存檔|
|test_main_loop_toggle_load_and_trial|實際按鈕、設定不穿透、正式章末、讀檔與 F8|

## E. 全域設定

SettingsController 沿用 %LOCALAPPDATA%/CountTo100/audio.json。只有 JSON true 開啟。缺鍵、解析失敗、數字與字串均關閉。沿用 volume、muted 和未知鍵。切換先改記憶體，再以同目錄暫存檔替換。失敗記錄警告、清理暫存檔，保留待保存旗標，可由既有保存流程重試。未成功落盤前重啟仍讀取原值。

## F. 設定 UI

固定 800×600。沿用控制台框及按鍵框，無存讀列高 340，有存讀列或試玩提示高 414，寬 490。音量下方顯示「自動存檔：開啟」或「自動存檔：關閉」，下一行為「開啟自動存檔後，將在特定章節事件自動存檔」。繪製與點擊共用矩形。點擊後下一幀反映狀態，保留 Escape、教學、圖鑑及返回流程。

## G. 共用控制

autosave_active_slot 維持布林回傳。last_autosave_result 含 status、checkpoint_id、slot。inactive 表示無事件或未開啟，blocked 表示權限或狀態不符，duplicate 表示已處理，failed 表示驗證或寫入失敗。只有原子替換成功才回傳 True 並記為 saved。沒有排程、每幀補寫、額外音效或通知。

## H. 欄位及資料隔離

只接受綁定整數 1～3，排除布林。手存與讀檔成功後按實際操作欄位綁定，新局依選擇綁定，返回選單及 Demo 清除。沿用 F8 既有保留欄號的行為，主迴圈正式遊戲判斷與 chapter3_trial 會禁止試玩寫入。另在隔離主迴圈分別切入 GM、F8、Demo，指定開啟設定面板後用實際按鈕切換並按 Escape。強制送入 AS-04 皆為 blocked，沒有寫入，離場均清除綁定。手動取消、失敗及切換開關均不改綁。沿用進度、背包、發現、圖鑑、事件、章節、分支、遊戲時間、對話與跑酷序列化。五處都沒有探索角色，player 各欄為 null，沒有虛構 player_viewport_size。手動探索存檔仍用 UI-01B 畫布。

## I. 事件及讀檔防護

劇情完成時建立 ID 與一次性物件。控制器只記住最近嘗試的物件，重送不重寫，失敗也不冒充成功。新局及正式讀檔重設劇情暫態。還原場景不發事件，重新推進可為相同 ID 產生新物件。章末限 SUCCESS，跑酷限已完成區段的指定 DIALOGUE，另檢查路線、錨點、場景及後續動作。Demo、試玩、彩蛋鎖、水世界演出或待登錄、GAME_OVER 與即時跑酷均不能通過。

## J. 五個主線檢查點

|ID|穩定位置|讀檔後|
|---|---|---|
|AS-04|chapter_2_end|進入 Scene 15|
|AS-08|chapter_3_end|保留 A、B、C 選擇|
|AS-A03|scene_21_a_echo_birthday|接第二段|
|AS-A04|scene_21_a_echo_hospital|接第三段|
|AS-A05|scene_21_a_echo_page|接實驗室|

另在隔離主迴圈以開、關各走一輪，第三章分別選 B、C、A。跑酷用測試移動序列完成實際物理，再將該次 complete 結果交給主迴圈。關閉皆 inactive，開啟皆 saved。讀入後模擬最小化及恢復，未再寫入。此補充檢查不計入 unittest 項數。

## K. 水世界

結局仍解鎖、解除演出鎖並允許手存，原 D2 檔案不變。SAVE-02A 到 SAVE-02C 之間沒有水世界專用自動存檔點。AS-W01 尚未實作。

## L. 全域永久結局圖鑑

EndingManager、永久檔格式、五個 ID 與回流場景不變。開關兩種狀態均驗證明天見只呼叫一次 unlock，沒有進度寫入。水世界保留原解鎖及跨欄永久紀錄。不建立分欄圖鑑。

## M. S-A01～S-A45 自動驗收

下表「通過」限隔離自動測試、程式盤點與離屏檢查，人工項目見 P 節。

|編號|結果|驗證內容|
|---|---|---|
|S-A01|通過|Git 基準、522 項開發前回歸|
|S-A02|通過|首次啟動預設關|
|S-A03|通過|舊設定缺鍵為關|
|S-A04|通過|無效值及損壞 JSON 回退|
|S-A05|通過|主選單實際點擊|
|S-A06|通過|探索房間實際點擊|
|S-A07|通過|下一幀顯示開關狀態|
|S-A08|通過|重建 SettingsController 後保留|
|S-A09|通過|讀檔沿用設定|
|S-A10|通過|新局沿用設定|
|S-A11|通過|靜音、37% 及未知鍵保留|
|S-A12|通過|指定說明逐字渲染及寬度檢查|
|S-A13|通過|六種配置矩形兩兩不交疊且在 800×600 內|
|S-A14|通過|中心懸停及外緣命中|
|S-A15|通過|滑桿、教學、圖鑑、返回、Escape、存讀按鈕|
|S-A16|通過|開啟不建立 JSON|
|S-A17|通過|五處關閉皆不寫入|
|S-A18|通過|五處開啟皆存檔|
|S-A19|通過|無欄位、越界、布林及字串均禁止|
|S-A20|通過|只寫綁定欄位|
|S-A21|通過|改存第三欄後另兩欄逐位元組一致|
|S-A22|通過|手存成功改綁|
|S-A23|通過|取消及覆寫失敗不改綁|
|S-A24|通過|讀檔、最小化及恢復無寫入|
|S-A25|通過|重送同一事件與重複結算|
|S-A26|通過|重新進入 Scene 14 再結算可寫入|
|S-A27|通過|新遊戲可重用 ID|
|S-A28|通過|暫存檔驗證及替換失敗保留原檔|
|S-A29|通過|設定替換失敗保留原檔並記錄警告|
|S-A30|通過|Demo 直接呼叫仍禁止|
|S-A31|通過|GM、F8 及 chapter3_trial 防護|
|S-A32|通過|GAME_OVER 不符合穩定狀態|
|S-A33|通過|彩蛋鎖、水世界待登錄與演出、即時競賽回歸|
|S-A34|通過|AS-04 對話完成|
|S-A35|通過|AS-08 三路線選擇|
|S-A36|通過|AS-A03 生日窗台|
|S-A37|通過|AS-A04 病房|
|S-A38|通過|AS-A05 空白頁|
|S-A39|通過|五處讀入後接續章節或下一段|
|S-A40|通過|水世界不呼叫自存且 D2 原檔一致|
|S-A41|通過|開關兩態均可解鎖，沒有額外結局存檔|
|S-A42|通過|全域共用五個 ID、跨欄、刪檔保留|
|S-A43|通過|R01～R07、五彩蛋及交叉路線|
|S-A44|通過|100 個正式音訊與 UI-01 全套回歸|
|S-A45|內容通過，時間戳有差異，見 S 節|正式資料、diff 與暫存區核對|

## N. 完整回歸

在暫存專案以隔離使用者目錄執行下列命令，diff 在工作區執行。

```powershell
$env:SDL_VIDEODRIVER = "dummy"
$env:SDL_AUDIODRIVER = "dummy"
python -X utf8 -m unittest discover -s test -p "test_*.py" -v
git diff --check
```

- 專項初跑遇到三個測試錯誤。主迴圈案例在序章按 Escape，無設定按鈕，改在探索房間操作。該案例結束關閉 Pygame，後兩項未初始化字型，改為每項重建顯示與字型。修正後含視窗、水世界的 21 項通過。再加入說明與懸停、章末重複結算檢查後，專項 10 項通過。
- 中間版本完整回歸的失敗原因見下。修正後另跑開啟及關閉的 R01 和水世界跨欄整合，共三項通過。
- 第一次整套 530 項中 23 項失敗。test_b60_routes、R01～R07、E01×R01～R07、E03×R01～R07 共 22 項共用同一路線測試，沒有注入設定卻期待 DATA，已顯式開啟並增加關閉案例。test_execute_action_handles_new_overwrite_and_backend_errors 嚴格比對手動呼叫，發現額外 validate=False，恢復手動呼叫原參數。只包含路線修正的第二份副本共 531 項，僅餘上述手動呼叫差異。最終副本含兩項修正，保留原手動斷言。
- 最終 531 項，528 通過，0 失敗，0 錯誤，3 跳過，268.440 秒。已核對測試副本與工作區 16 個程式及測試檔 SHA-256 一致。
- 三項跳過均為原本的互動式 test_keyboard、test_mouse、test_wasd。未新增跳過。正式音訊涵蓋 22 首 BGM、43 個共用與主線短音效、30 個彩蛋短音效、5 個環境音。

## O. 正式主迴圈離屏截圖

使用 SDL dummy 與主迴圈實際繪製的按鈕矩形注入點擊，檢查字體、標籤、說明、提示及邊界。五張均為 800×600。

- [01-main-settings-off.png](SAVE-02A/01-main-settings-off.png) 主選單關閉
- [02-main-settings-on.png](SAVE-02A/02-main-settings-on.png) 主選單開啟
- [03-game-settings-off.png](SAVE-02A/03-game-settings-off.png) 病房關閉
- [04-game-settings-on.png](SAVE-02A/04-game-settings-on.png) 病房開啟
- [05-trial-settings.png](SAVE-02A/05-trial-settings.png) F8 試玩開啟、保留禁存提示

## P. 待人工驗收

1. Windows 實機確認字型、實體滑鼠懸停、音量拖曳、Escape 與切換焦點。自動存檔應安靜完成。
2. 使用測試欄位，從主選單切換後重啟，確認遊戲內沿用。交替使用手動覆寫、取消與讀檔，核對下一次章末綁定。
3. 逐段完成跑酷後重開讀檔。確認只接續安全對話，水世界結局後仍能手存且原檔不被自動覆寫。

## Q. 未完成事項及已知限制

本次為離屏驗證，未執行 Windows 人工遊玩。未做後續主線點、AS-W01、右上通知、新音效、分欄結局、回流規則或新手動介面。沿用原本自存無截圖的行為。主選單數數語音、zero_door_count、zero_handle 維持 BLOCKED。原有 icon_gm.png 缺圖提示仍在。未補替代素材。

## R. Git diff 摘要

已追蹤 15 個檔案變動，新增 181 行、刪除 41 行。另有未追蹤的專項測試、報告及五張截圖，未列入一般 diff 統計。git diff --check 通過，暫存區無差異。未執行版本提交或遠端操作。

## S. 正式資料安全

測試前後盤點 assets、managers/data、data、ui_photo、archive 及 LOCALAPPDATA/CountTo100，各 619 檔。完整路徑、大小、SHA-256 全數一致。正式存檔目錄仍空，舊版 managers/data/save.json 前後皆不存在。音量設定 audio.json、永久紀錄 endings.json 與 100 個 MP3 內容及時間均一致。

唯一修改時間差異為 data/ui_layout.json，驗收後時間為本機 2026-12-22 12:07:15。前後皆 149927 位元組，SHA-256 均為 DE3642288724B8346E7CE977B9FB151B6EADD6EDA0178E5E8FF21D1A3C7C3849，Git 無差異。未對正式檔案執行時間還原，變動原因無法確認。
