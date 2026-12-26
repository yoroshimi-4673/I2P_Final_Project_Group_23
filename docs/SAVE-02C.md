# SAVE-02C｜第四章、水世界及自動存檔通知

## A. Git 狀態及基準測試

test_main，HEAD ab82f953c17160684d6a94c33e204185ff63ee9c「完成序章至第三章自動存檔檢查點」，與本機 origin/test_main 一致。前五筆 ab82f95、e2678e2、cdc409a、d355ffa、8796605。開發前 git status 乾淨，git diff --stat 與 git diff --check 無輸出。Python 3.14.7、pygame-ce 2.5.8。隔離基準 534 項，531 通過、0 失敗、0 錯誤、3 跳過，265.782 秒。

## B. SAVE-02A、SAVE-02B 成果確認

兩批均已提交。對照 [SAVE-02A](SAVE-02A.md)、[SAVE-02B](SAVE-02B.md)、[UI-01C](UI-01C.md) 及實際程式。保留預設關閉的全域設定、手動改綁、三欄隔離、事件身分、共用存檔入口、驗證及原子替換、讀檔還原與固定視窗。新增十四處全部沿用 SaveController.autosave_active_slot。原十一處未改動觸發規則。

## C. 修改及新增檔案

|檔案|用途|
|---|---|
|story/chapter4_story.py|定義第四章新檢查點來源、落點、狀態與各玩法的驗證|
|managers/story_manager.py|完成對話轉場後發送事件，過濾器確認後、演出前發送水世界事件|
|controllers/save_controller.py|擴充共用檢查及探索畫布判定，記錄實際結果與通知時間|
|game_home.py|連接水世界、壓印及 UI，清除工作階段通知|
|ui/game_ui.py|非互動的兩行成功及失敗提示|
|test/test_egg_integration.py|test_water_exit_load_and_archive 改以 W01 寫入後的原檔比較，增加結局後回選單、讀回 D2 及再次啟動|
|test/test_chapter4_autosave.py|六項主迴圈測試，方法與驗證目的見 I 節|
|docs/SAVE-02C.md|本報告|
|docs/SAVE-02C/|N 節列出的 20 張 PNG|

## D. 第四章 A 路線

開場結束後驗證三道記憶門均未完成。三段回憶與聯動結算後，在下一次 parkour.update 之前立即保存第一段初始狀態。跑酷只存既有區段資料。讀檔檢查 section 0、空完成清單、無殘留跳躍與按鍵，跌落重試不改檔。三次實際跑完區段後分別讀回錨點，最後達成《明天見》。

## E. 第四章 B 路線

病房初始化為新 DayCycle。第一輪讀書、用餐、畫畫及日記完成，再播完醒來對話才進入 loop 1。蠟筆重試進入 loop 2 時監看沒有寫入。木框刻痕正式驗證、聯動播完後才存空壓印面板。先試錯誤圖案，再以三次正確按鈕完成壓印。B04 保存 B_IMPRINTED 首句，此時謎題已解、white_door 尚未設定。讀回後按原劇情前往白門並達成《第一天》。

## F. 第四章 C／D 路線

實驗室探索、調查與掌心證據、時間聯動、校準開場、確認、傳輸及領取各自核對正式階段。C03、C04 共用介面，前者是未操作的新校準，後者已確認且可傳輸。C05 核對最後紀錄與未來回覆各一件，仍可自由決定是否進回聲門。C06 由 Scene 23 C 結算觸發，離開再回輸入面板不重存。先走 101 並確認原檔不變，再從同一份隔離 C06 讀回走 000。醒來後移除掌心證據並建立零號病房才覆寫為 C07。原照片、門把及靜默流程不變。

## G. 水世界安全檢查點

StoryManager.start_water 先核對視窗、物件、角色、距離、D2、試玩及既有鎖定。確認後透過 before_water 同步呼叫共用入口，位置仍是 D2，尚未關閉過濾器、建立 WaterSequence、切場或上鎖。失敗仍進入演出，舊檔保留。結局只走永久解鎖及原有手存流程。驗證完整 15 句、回選單、讀檔、再次啟動，另以已排水前置測試讀回後取把手。

## H. 自動存檔通知及生命週期

只在實際 saved 或 failed 產生新通知。成功顯示「自動存檔完成」與實際「存檔 N」，失敗顯示「自動存檔失敗」與「請手動存檔」。後到結果替換前一則，inactive、blocked、duplicate 不建立或重設通知。pygame.time.get_ticks 經過 2000 ms 即清除，不暫停迴圈，不建立輸入區，不送音訊事件。一般畫面放在設定鍵下方，探索與謎題使用音效鍵左側的頂欄空位。選單覆蓋或物品、成就提示優先顯示，計時仍持續。重設遊戲 UI 時清除通知及未完成地圖請求。

## I. 正式存讀檔及後續操作驗證

下列代號用於 J、K 節，均由 unittest discover 收錄。

|代號|測試|驗證範圍|
|---|---|---|
|P|test_autosave_checkpoints.Checkpoints.test_checkpoint_restore|前八處實際存讀、輸入與續玩|
|A|test_memories_and_runs|記憶門、起跑、跌落、三個錨點與結局|
|B|test_first_day|活動、兩種刻痕、壓印、白門與結局|
|C|test_both_coordinates|七處存讀、傳輸、回覆、101 與 000|
|W|test_water_and_notices|取消、D2、主線取把手及寫入失敗|
|OFF|test_disabled|關閉後重走 A、B、C 至 000 及水世界入口|
|N|test_notice_clock_and_session|欄一與欄三文案、可控時鐘、替換、輸入、無音效、清理|
|E|test_egg_integration.MainLoopTests.test_water_exit_load_and_archive|完整水世界及重返|

A、B、C、W、OFF、N 位於新增的 ChapterFourSaves。以既有測試工具建立第三章完成或 D2 前置，實際執行 game_home.py，使用正式結算、互動與存讀入口。每次檢查存檔 DATA、session.checkpoint_id、重送去重、讀檔期間無寫入、讀後狀態與後續操作。含角色時比對 524×393、座標及面向，其他場景不帶探索畫布或角色座標。部分互動直接呼叫正式控制器。跑酷由 traverse 實際執行物理，再讓主迴圈收到該次 complete 結果。未以實際鍵盤逐幀遊玩。

另在隔離副本執行兩組補充檢查，均跑 P、A、B、C、W 五項，未重複計入總數。

- HUD 組記錄通知與當幀記憶門、日常、時間聯動、校準、座標、對話、結局、互動及探索按鈕矩形。25 個 ID 皆有記錄，未發現相交。
- 防護組在 25 個實際觸發位置複製控制器，分別套用關閉、Demo、chapter3_trial、彩蛋鎖、GAME_OVER、非正式模式及欄位 None、0、4。確認未成功寫入、無通知，之後原事件仍正常完成。

## J. 全部 25 個檢查點

每列另有共用正式模式、試玩、彩蛋、開關、欄位及事件去重防護。探索點在出生配置後消耗請求，W01 使用確認當下的 D2 位置。

|ID|完成事件|保存 Scene|game_state|讀回位置及額外防護|驗證|
|---|---|---|---|---|---|
|AS-01|序章|scene_04_choice|choice|第一章三選項完整|P PASS|
|AS-02|第一章出口|scene_09_corridor|space|CH2_CORRIDOR 字幕及 T+0|P PASS|
|AS-03|碎片拼合後說明|scene_13_anchor_terminal|password|三槽齊全、年齡驗證未作答|P PASS|
|AS-04|Scene 14|chapter_2_end|success|第二章已完成，可進第三章|P PASS|
|AS-05|Scene 16|exploration|space|D1、掌心及倒數|P PASS|
|AS-06|Scene 18|scene_18_choice|choice|白門已開、重試快照|P PASS|
|AS-07|Scene 19|scene_19_choice|choice|數數結束、路線未選|P PASS|
|AS-08|第三章各分支結尾|chapter_3_end|success|保留已選 A/B/C|P PASS|
|AS-A01|Scene 20 A|scene_21_a|memory_doors|全新記憶門|A PASS|
|AS-A02|三門聯動|chapter_4_a_run|parkour|第一段起點、尚未操作|A PASS|
|AS-A03|第一段完成|scene_21_a_echo_birthday|dialogue|第一錨點後接第二段|A PASS|
|AS-A04|第二段完成|scene_21_a_echo_hospital|dialogue|第二錨點後接第三段|A PASS|
|AS-A05|第三段完成|scene_21_a_echo_page|dialogue|第三錨點後接實驗室|A PASS|
|AS-B01|Scene 20 B|scene_21_b|space|C4_WARD 全新日常|B PASS|
|AS-B02|第一次醒來|scene_21_b_board|day_board|僅 loop 1，活動重設|B PASS|
|AS-B03|刻痕聯動|scene_21_b_board|day_board|已驗證、尚無壓印|B PASS|
|AS-B04|正確壓印完成|scene_21_b_imprinted|dialogue|已解題、白門前首句|B PASS|
|AS-C01|Scene 21 C|scene_22_c|space|C4_LAB 尚未調查|C PASS|
|AS-C02|人物合流|chapter_4_c_time_link|time_link|調查齊全、全新聯動|C PASS|
|AS-C03|校準開場|chapter_4_c_timing|timing_calibration|已排回覆、校準未開始|C PASS|
|AS-C04|校準確認|chapter_4_c_timing|timing_calibration|已確認、未傳輸|C PASS|
|AS-C05|接收對話|chapter_4_c_crossroads|space|C4_LAB 分岔、兩道具齊全|C PASS|
|AS-C06|Scene 23 C|chapter_4_c_coordinates|coordinates|初次輸入、未提交|C PASS|
|AS-C07|Scene 25 D|scene_26_d|space|C4_ZERO，000 已鎖定、未翻照片|C PASS|
|AS-W01|正式確認過濾器|exploration|space|D2 在範圍內、未上鎖、無結局旗標|W、E PASS|

## K. C-T01～C-T74 驗收結果

|編號|結果|實際依據|
|---|---|---|
|C-T01|PASS|隔離基準 534 項，見 A|
|C-T02|PASS|P 與 SAVE-02A 設定測試|
|C-T03|PASS|A 開場完成才存|
|C-T04|PASS|A 讀回後開三門|
|C-T05|PASS|A 聯動完成才起跑|
|C-T06|PASS|A 讀回第一段|
|C-T07|PASS|A 時間零、無跳躍及按鍵|
|C-T08|PASS|A 跌落重試原檔一致|
|C-T09|PASS|A 三段錨點讀回並達成明天見|
|C-T10|PASS|B 首輪探索|
|C-T11|PASS|B 讀回活動 0，逐項操作|
|C-T12|PASS|B 首次醒來|
|C-T13|PASS|B 讀回 loop 1|
|C-T14|PASS|B 首輪結束限定|
|C-T15|PASS|B 蠟筆重試後 loop 2 無寫入|
|C-T16|PASS|B 木框刻痕聯動|
|C-T17|PASS|B 讀回空壓印|
|C-T18|PASS|B 錯誤 meal 保留空前綴|
|C-T19|PASS|B 正確三鍵結算|
|C-T20|PASS|B 讀回完成狀態及白門前對話|
|C-T21|PASS|B 第一天永久解鎖|
|C-T22|PASS|C 開場兩段結束|
|C-T23|PASS|C 未調查的實驗室|
|C-T24|PASS|C 正式物件及掌心互動|
|C-T25|PASS|C 合流後建立聯動|
|C-T26|PASS|C 讀回聯動初始介面|
|C-T27|PASS|C 刻痕、拓印、回覆|
|C-T28|PASS|C 校準開場後存|
|C-T29|PASS|C 讀回未確認、未播放|
|C-T30|PASS|C 拍點 6、1、4 與八次推進|
|C-T31|PASS|C 確認劇情結束|
|C-T32|PASS|C 讀回可傳輸且未拿紀錄|
|C-T33|PASS|C 正式傳輸與接收|
|C-T34|PASS|C 接收後回分岔|
|C-T35|PASS|C 實驗室讀回可調查終端機|
|C-T36|PASS|C 兩種道具各一|
|C-T37|PASS|C 初次開座標，返回再開無寫入|
|C-T38|PASS|C 讀回可調數字|
|C-T39|PASS|C 101 解鎖且原檔一致|
|C-T40|PASS|C 同份原檔輸入 000|
|C-T41|PASS|C 醒來進零號病房|
|C-T42|PASS|C 讀回鎖定 000、掌心已移除|
|C-T43|PASS|C 三線索、翻照片、門把與靜默|
|C-T44|PASS|C 第零個世界永久解鎖|
|C-T45|PASS|W、E 在鎖定前確認|
|C-T46|PASS|W D2 座標、方向與畫布|
|C-T47|PASS|W 返回鍵取消無檔|
|C-T48|PASS|W 關閉視窗後拒絕，WaterTests.test_guards_and_demo|
|C-T49|PASS|E 演出上鎖、test_abort_and_save_protection|
|C-T50|PASS|E 完整結局後原始位元組一致|
|C-T51|PASS|W、E 正式重讀 D2|
|C-T52|PASS|W 已排水，可取金屬把手|
|C-T53|PASS|E 回選單讀檔再啟動|
|C-T54|PASS|W 注入 OSError，僅嘗試一次且原檔一致|
|C-T55|PASS|N 成功欄一與欄三|
|C-T56|PASS|N 0、1999、2000 ms|
|C-T57|PASS|W 與 N 失敗兩行及覆蓋舊通知|
|C-T58|PASS|防護組 25 點無提示|
|C-T59|PASS|N 重送不重啟時間|
|C-T60|PASS|N 期間按 A 推進，A 跑酷正常|
|C-T61|PASS|N play_sfx 監看及 test_save_only_after_success|
|C-T62|PASS|HUD 組 25 點與 N 邊界|
|C-T63|PASS|N 新局、GM、F8、Demo，W 回選單，逐點讀檔|
|C-T64|PASS|P、A、B、C 共 24 處正式讀回|
|C-T65|PASS|P、test_disabled_route、OFF、防護組與 W|
|C-T66|PASS|P 三欄、test_manual_binding、W 寫入失敗|
|C-T67|PASS|防護組、test_trial_presets、test_guards_and_demo|
|C-T68|PASS|A、B、C、E 全部五種結局及既有開關測試|
|C-T69|PASS|FullGameRoutes R01～R07|
|C-T70|PASS|五彩蛋整合與正式音訊解碼播放回歸|
|C-T71|PASS|固定視窗、存檔 UI 及整合測試|
|C-T72|PASS|前後清單見 R|
|C-T73|PASS|完整 discover 見 L|
|C-T74|PASS|git diff --check 與暫存區檢查|

## L. 完整回歸

各輪使用不同的暫存專案，排除 .git、saves、save.json 及快取。確認目錄後將 HOME、USERPROFILE、LOCALAPPDATA、APPDATA、TEMP、TMP 指向隔離資料夾。在副本執行測試，回工作區檢查差異。

```powershell
$env:SDL_VIDEODRIVER = "dummy"
$env:SDL_AUDIODRIVER = "dummy"
python -X utf8 -m unittest discover -s test -p "test_*.py" -v
git diff --check
```

基準 534 項，新增 6 項。最終 540 項，537 通過、0 失敗、0 錯誤、3 跳過，156.380 秒。只有原本 test_keyboard、test_mouse、test_wasd 三項互動測試跳過。另跑專項六項及水世界、路線、SAVE-02A 共十七項，均通過。補充檢查未重複計入。

## M. 發現及修復

- 新舊規格的水世界比較起點不同。保留原本完整演出與解鎖斷言，改為比較合法入口存檔後與結局後的位元組。
- B02 與 B03 共用面板，C03 與 C04 也共用介面。用來源對話、迴圈、刻痕或確認狀態區別，避免重繪與返回觸發。
- 探索提示改用頂欄空間，避免壓住地圖或錨點輸入。另檢查控制項矩形。
- 額外防護檢查第一次在五條路線都誤用了複製前已綁定的監測函式，提前消耗原事件。修正隔離檢查工具，明確以副本執行控制器方法後，五條路線及 25 點全部通過。此問題僅發生在補充檢查工具，沒有修改正式斷言。

## N. 離屏驗收截圖

正式 game_home.py 主迴圈、SDL dummy、800×600。檢查點圖由實際自存後載入並繪製兩幀擷取。隔離截圖程序隱藏 DEBUG_COLLISION，未修改專案預設。通知圖分別記錄成功、模擬寫入失敗及 2000 ms 到期。

- [AS-A01.png](SAVE-02C/AS-A01.png)
- [AS-A02.png](SAVE-02C/AS-A02.png)
- [AS-A03.png](SAVE-02C/AS-A03.png)
- [AS-A04.png](SAVE-02C/AS-A04.png)
- [AS-A05.png](SAVE-02C/AS-A05.png)
- [AS-B01.png](SAVE-02C/AS-B01.png)
- [AS-B02.png](SAVE-02C/AS-B02.png)
- [AS-B03.png](SAVE-02C/AS-B03.png)
- [AS-B04.png](SAVE-02C/AS-B04.png)
- [AS-C01.png](SAVE-02C/AS-C01.png)
- [AS-C02.png](SAVE-02C/AS-C02.png)
- [AS-C03.png](SAVE-02C/AS-C03.png)
- [AS-C04.png](SAVE-02C/AS-C04.png)
- [AS-C05.png](SAVE-02C/AS-C05.png)
- [AS-C06.png](SAVE-02C/AS-C06.png)
- [AS-C07.png](SAVE-02C/AS-C07.png)
- [AS-W01.png](SAVE-02C/AS-W01.png)
- [notice-success.png](SAVE-02C/notice-success.png)
- [notice-failure.png](SAVE-02C/notice-failure.png)
- [notice-expired.png](SAVE-02C/notice-expired.png)

## O. 集中人工驗收待辦

SAVE-02D 後再進行 Windows 實機操作。建議檢查通知字體、位置與切換焦點、實際鍵鼠操作跑酷、日常壓印順序、校準節奏、世界座標來回、過濾器入口與讀檔重試、結局音訊及靜默長度。以上仍屬 MANUAL。

## P. 尚未完成事項及已知限制

本批止於 SAVE-02C。未執行 Windows 人工驗收，未新增歷史版本、獨立圖鑑、結局回流設計或通知音效。主選單數數語音、zero_door_count、zero_handle 維持 BLOCKED。原有 icon_gm.png 缺圖提示仍存在。未建立替代素材。

## Q. Git diff 摘要

六個已追蹤檔案增加 163 行、刪除 8 行。另新增一份測試、一份報告、20 張 PNG，未列入一般 diff 統計。git diff --check 回傳 0，僅 LF 轉 CRLF 提示。暫存區無變更，沒有修改 .gitignore、提交或推送。七個 Python 檔案與最終測試副本 SHA-256 相同，截圖亦與隔離輸出一致。

## R. 正式資料安全

測試前後核對 assets、managers/data、data、ui_photo、archive 及 LOCALAPPDATA/CountTo100。各 619 份檔案的完整路徑、大小、UTC 修改時間與 SHA-256 全部一致。正式存檔目錄仍空，舊版 managers/data/save.json 仍不存在，audio.json、endings.json、布局、原始圖片與 100 份 MP3 均未改動。
