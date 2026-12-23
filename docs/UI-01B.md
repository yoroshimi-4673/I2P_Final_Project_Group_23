# UI-01B 固定視窗與舊存檔相容

[主選單設定](UI-01B/02-settings-menu.png) · [遊戲設定](UI-01B/03-settings-game.png) · [舊檔讀取](UI-01B/05-legacy-load.png)

## A. Git 狀態及基準

test_main 與 origin/test_main 同步。起始 HEAD `87966050dd95802c3fc41a42bb277612ec9a39b4` 符合指定版本。工作區與暫存區原先乾淨。最近五筆為 8796605 UI-01A、05fdbfb AUDIO-03、2f2045c AUDIO-02、13f08f2 AUDIO-01、1a189e7 彩蛋測試。

獨立副本基準共 513 項，510 通過、0 失敗、0 錯誤、3 跳過，耗時 225.374 秒。

## B. 視窗入口盤點

|原入口|處理|
|---|---|
|game_home.py 初始化|移除 RESIZABLE|
|VIDEORESIZE → resize_game_window|不採用事件攜帶的尺寸|
|設定按鈕 → resolution_800／resolution_1024|移除繪製、命中區、回傳值及分派|
|restore_loaded_session|讀取尺寸只用於座標系判斷|
|get_4_3_window_size|移除舊視窗比例修正器|
|scale_player_for_window、Player.resize_for_surface|保留浮點幾何換算|
|diary_drag.py、mouse_test.py、move/character_move.py、ui_code 下五個腳本|獨立程式，正式主迴圈不呼叫，未變更|

搜尋正式程式未發現其他全螢幕切換或遊戲內重設 display 的入口。測試用的多尺寸 Surface 與獨立顯示測試仍保留。

## C. 固定尺寸架構

唯一設定來源為 data/ui_layout.json 的 base_resolution。啟動以 FIXED_WINDOW_SIZE 建立 800×600、4:3、標題「數到100」的普通視窗。未加入全螢幕、無邊框、Windows 專用依賴或 DPI 設定。

ensure_fixed_window 僅在收到尺寸、最大化或還原事件時檢查實際視窗與 Surface，最小化期間延後檢查。若都符合設定則不呼叫 set_mode。額外實驗在 SDL dummy 中從外部將顯示改為 1024×768，連續三個 WINDOWSIZECHANGED 只觸發一次修復，標題與 800×600 均恢復。

## D. 事件與解析度功能

VIDEORESIZE、WINDOWRESIZED、WINDOWSIZECHANGED 在開發者工具、試聽和競賽前統一處理。WINDOWMAXIMIZED、WINDOWRESTORED 同時保留焦點與音訊分流。重複尺寸事件不清除導航、不重新放置角色、不重播背景音樂。主選單、籃球、67 王、跑酷、試聽及 F8 均另行注入 QUIT，六次皆正常關閉 display 並退出。

## E. 設定布局

移除視窗文字和兩個解析度按鈕。主選單彈窗 490×262，有存讀檔或試玩提示時為 490×320。頂部保留音量，下一列為新手教學與結局圖鑑，底部為回到主選單和繼續遊戲。只有一個存讀操作時置中，兩者並存時左右排列。GM 與 Demo 保留原有提示和權限。六組權限均檢查按鈕集合、命中、邊界、重疊及音量兩端。舊按鈕中心點不觸發操作。

## F. 舊存檔相容

1. 沿用 save_manager 的欄位驗證。合法 player_viewport_size 優先。
2. 只有 screen_size 時，由 get_legacy_space_viewport_size 依舊 HUD 邊距推導。非標準比例也直接使用舊尺寸。
3. 兩者均缺時使用早期基準全畫面 800×600。即使視窗數字相同，舊 HUD 畫布與新版畫布仍會區分。
4. 僅有角色位置、已知地圖角色配置且處於探索、地圖對話或密碼狀態時才還原地圖幾何。其他狀態保留原劇情還原。讀檔重設暫時導航，未呼叫 set_mode 或回寫檔案。

正式入口讀入 1200×900 舊檔後，原檔內容不變。後續手動覆寫才記錄 screen_size [800, 600] 與 player_viewport_size [524, 393]。章二、章三結束、跑酷檢查點及水世界結局的既有自動存檔使用當下固定視窗，這些節點沒有可可靠綁定的探索角色位置，因此不補虛構的畫布資訊。未更改自動存檔時機、存檔版本、刪除或解鎖規則。

## G. 探索畫布及座標紀錄

在空間 A 實際建立及讀取 11 組測試存檔。下表目標皆為 800×600 視窗、524×393 畫布，位置是角色矩形中心，大小為角色矩形寬高。面向 3 為左。所有測試都檢查檔案內容與修改時間，無回寫。

|來源視窗|依據|來源畫布|來源中心|來源大小|目標中心|目標大小|腳底及面向|
|---|---|---|---|---|---|---|---|
| (640, 480) | 明載 | (380, 285) | (185, 165) | (28, 35) | (255, 228) | (39, 48) |合法，3|
| (640, 480) | 推導 | (380, 370) | (185, 215) | (28, 45) | (255, 228) | (39, 48) |合法，3|
| (800, 600) | 明載 | (524, 393) | (255, 228) | (39, 48) | (255, 228) | (39, 48) |合法，3|
| (800, 600) | 推導 | (524, 478) | (255, 278) | (39, 59) | (255, 229) | (39, 49) |合法，3|
| (1024, 768) | 明載 | (672, 504) | (327, 294) | (50, 63) | (255, 229) | (39, 49) |合法，3|
| (1024, 768) | 推導 | (672, 613) | (327, 357) | (50, 76) | (255, 229) | (39, 49) |合法，3|
| (1200, 900) | 明載 | (784, 588) | (382, 343) | (58, 73) | (255, 229) | (39, 49) |合法，3|
| (1200, 900) | 推導 | (786, 717) | (382, 417) | (58, 89) | (255, 229) | (39, 49) |合法，3|
| (1000, 600) | 明載 | (628, 471) | (305, 274) | (46, 58) | (254, 229) | (38, 48) |合法，3|
| (1000, 600) | 推導 | (655, 472) | (318, 275) | (48, 58) | (254, 229) | (38, 48) |合法，3|
| 無 | 全畫面 | (800, 600) | (390, 350) | (60, 75) | (255, 229) | (39, 49) |合法，3|

先用存檔矩形重設精度，再依兩軸的目標畫布長度除以來源畫布長度換算中心和寬高。保留浮點位置，畫布相同時矩形完全一致。步速取 base_speed 乘探索比例，固定視窗的比例為 1。

## H. 碰撞、尋路及角色樣式

使用矩形與多邊形障礙物及腳底三個取樣點。位置合法時直接保留。像素取整造成碰撞時，依距離從近到遠尋找合法位置。搜尋半徑沿用原比例並限制在 12 像素內，防止極小的歷史尺寸造成過量搜尋。附近無解才用正式出生點並還原面向。

CH2_RETRO、CH2_RETRO_CREDITS 及 C4_、E2_、E3_、E4_ 特殊空間依正式配置恢復尺寸與樣式，調整尺寸時保留腳底。23 個空間從 672×504 來源畫布的正式出生位置還原後均可行走，無需退回出生點。方向、WASD、滑鼠尋路、動作及碰撞沿用既有回歸。

另測舊測試 T7 矩形 (120, 200, 40, 40)，其中心 (140, 220) 在三個來源畫布上均不合法。672×613 來源由 (109, 141) 修正一像素至 (109, 142)。672×504 及 655×472 來源鄰近皆無解，使用正式出生中心 (255, 261)，兩次均保留面向 3。

## I. UI-01A 與音訊

未修改 SaveUI、三欄布局、九宮格、五個結局及 23 個空間縮圖規則。保留 12 種存讀狀態及二次刪除確認。音量、靜音、持久化、焦點、GM／F8 試聽與 22 首 BGM、73 個短音效、5 個環境音沿用既有測試。三項缺失音訊仍未處理。SDL dummy 驗證事件及播放呼叫，未驗證實際聽感。

## J. 既有測試調整

|檔案與測試|舊預期|新預期及保留斷言|依據|
|---|---|---|---|
|test_chapter2_flow.py · test_resize_quantizes_to_four_by_three → test_fixed_window_ignores_requested_sizes|要求尺寸量化為不同 4:3 視窗|沿用八組尺寸，實際偏離只恢復固定尺寸，相符時不重建|C、D|
|test_egg_integration.py · test_all_cards|假事件將視窗改為 640×480|保持 800×600，保留 24 個 GM 與 F8 彩蛋入口、狀態及資料隔離|D-2|
|test_save_slots.py · test_execute_action_round_trips_runtime_dialogue_and_window|恢復 1024×768 或改為 1000×750，同尺寸對話矩形不變|一律 800×600。使用真實 T7 地圖及合法來源矩形 (300, 300, 40, 40)，對話矩形精確為 (235, 235, 31, 31)。保留逐軸中心、尺寸、浮點、面向、房間、狀態、句序、字數、後續動作與目的房間。原不合法矩形另測，見 H|F、J|
|test_save_slots.py · test_settings_and_slot_ui_render_missing_or_corrupt_thumbnail|含 800、1024 按鈕|精確集合移除兩鍵，保留其餘按鈕、權限與損毀縮圖測試|E|
|test_viewport_coordinates.py · test_repeated_resize_preserves_center_size_facing_and_map_collision_basis|多次改視窗並取消導航|改用離屏 Surface，保持視窗及導航，仍檢查來回精度、速度、面向與碰撞|D、J-1|
|同檔 · test_wasd_uses_same_map_distance_at_each_resolution|在不同視窗行走|相同尺寸離屏畫布，保留行走距離與面向|J-1|
|同檔 · test_resize_keeps_edge_position_walkable_and_restores_original_center|縮放視窗四次往返|離屏往返四次，邊界腳底合法且回到原中心|J-1|
|同檔 · test_resize_in_exploration_dialogue_and_password_and_without_map|視窗縮放影響地圖角色|離屏驗證對話、密碼與無地圖狀態，保留原矩形斷言|F、J-1|

同檔共用初始化改用固定 display，其他座標、畫布外點擊與早期存檔斷言原樣保留。新增 test/test_fixed_window.py 四項測試。未停用既有測試。

## K. W-T01～W-T42

40 PASS、2 BLOCKED、0 FAIL、0 NOT IMPLEMENTED。W-T03、04 等待 Windows 人工操作。W-T08～10 的 PASS 限 SDL 事件層。

|編號|驗收|結果|證據或限制|
|---|---|---|---|
|W-T01|正式初始視窗 800×600。|PASS|啟動尺寸與標題|
|W-T02|不使用 RESIZABLE flags。|PASS|flags 及 set_mode 參數|
|W-T03|禁止拖曳改變視窗尺寸。|BLOCKED|程式已鎖定，待 Windows 實機拖曳|
|W-T04|最大化不改變正式解析度。|BLOCKED|最大化事件通過，待 Windows 實機操作|
|W-T05|VIDEORESIZE 不改變尺寸。|PASS|連續模擬通知|
|W-T06|WINDOWSIZECHANGED 尺寸防護。|PASS|偏離後只重建一次|
|W-T07|非必要情況不重新建立 display。|PASS|正常主迴圈只在啟動建窗|
|W-T08|最小化正常。|PASS|最小化事件暫停音訊|
|W-T09|最小化後恢復正常。|PASS|還原事件恢復音訊|
|W-T10|Alt+Tab 不造成尺寸變化。|PASS|失焦及取得焦點事件|
|W-T11|移除解析度文字。|PASS|原始碼及截圖|
|W-T12|移除 800 按鈕。|PASS|按鈕集合|
|W-T13|移除 1024 按鈕。|PASS|按鈕集合|
|W-T14|移除舊解析度點擊事件。|PASS|控制器及主迴圈搜尋|
|W-T15|無隱藏的解析度命中區。|PASS|原中心點測試|
|W-T16|設定介面重新排列正常。|PASS|截圖及六組按鈕布局|
|W-T17|音量滑桿及靜音正常。|PASS|滑桿端點與音訊回歸|
|W-T18|結局圖鑑及新手教學正常。|PASS|正式主迴圈點擊|
|W-T19|各設定狀態保留原有開放條件。|PASS|六組權限與截圖|
|W-T20|640×480 舊存檔相容。|PASS|G 表|
|W-T21|800×600 存檔無重複縮放。|PASS|同尺寸矩形完全一致|
|W-T22|1024×768 舊存檔相容。|PASS|G 表及 T7 對話|
|W-T23|1200×900 舊存檔相容。|PASS|正式載入、G 表|
|W-T24|非標準尺寸舊存檔相容。|PASS|1000×600 兩種來源|
|W-T25|缺少 player_viewport_size 的舊存檔。|PASS|舊 HUD 尺寸|
|W-T26|缺少 screen_size 的早期存檔。|PASS|基準全畫面|
|W-T27|玩家座標及碰撞尺寸換算。|PASS|中心、浮點、大小與腳底|
|W-T28|角色面向及樣式保留。|PASS|特殊房及面向|
|W-T29|正常角色速度及尋路。|PASS|WASD、尋路與導航取消監測|
|W-T30|特殊空間腳底合法性。|PASS|23 房腳底檢查|
|W-T31|像素角色樣式及碰撞。|PASS|像素房及署名房|
|W-T32|劇情存檔進度保留。|PASS|句序、顯示字數及後續動作|
|W-T33|非探索場景讀檔安全。|PASS|序章、數字橋與結局回歸|
|W-T34|新存檔記錄固定尺寸。|PASS|正式手動重存|
|W-T35|讀取舊存檔不擅自改寫資料。|PASS|位元組與修改時間|
|W-T36|UI-01A 存檔介面完整回歸。|PASS|UI-01A 七項及存檔測試|
|W-T37|67 王及籃球競賽不受影響。|PASS|比賽中注入尺寸事件及規則回歸|
|W-T38|五個彩蛋及所有主線謎題。|PASS|主線及彩蛋整合測試|
|W-T39|AUDIO-01～03 回歸。|PASS|音訊測試及播放次數監測|
|W-T40|GM／F8、Demo 及音訊試聽。|PASS|試玩、Demo、開發及試聽入口|
|W-T41|R01～R07 完整遊戲路線。|PASS|完整路線測試|
|W-T42|正式資料安全及完整回歸。|PASS|基準與最終清單|

## L. 正式入口截圖

使用 game_home.py 主迴圈與測試事件產生，逐張確認 Surface 及 SDL 視窗均為 800×600。探索畫面保留原專案 DEBUG_COLLISION 開啟時的校正圖層。第 12 張以測試狀態指定水世界結局與設定遮罩。

- [01-menu.png　主選單](UI-01B/01-menu.png)
- [02-settings-menu.png　主選單設定](UI-01B/02-settings-menu.png)
- [03-settings-game.png　探索設定](UI-01B/03-settings-game.png)
- [04-save-slots.png　三欄存檔](UI-01B/04-save-slots.png)
- [05-legacy-load.png　1200×900 舊檔載入](UI-01B/05-legacy-load.png)
- [06-demo.png　Demo 設定](UI-01B/06-demo.png)
- [07-gm.png　GM 跳關](UI-01B/07-gm.png)
- [08-basketball.png　籃球](UI-01B/08-basketball.png)
- [09-67-race.png　67 王倒數](UI-01B/09-67-race.png)
- [10-parkour.png　回聲跑酷](UI-01B/10-parkour.png)
- [11-trial.png　GM 試玩設定](UI-01B/11-trial.png)
- [12-ending.png　結局設定](UI-01B/12-ending.png)

## M. 完整回歸

Python 3.14.7、pygame-ce 2.5.8、SDL 2.32.10。每次先確認切換至獨立暫存專案，排除正式 saves，隔離 LOCALAPPDATA、APPDATA、TEMP、TMP、HOME、USERPROFILE。SDL_VIDEODRIVER 與 SDL_AUDIODRIVER 均設 dummy。

`python -X utf8 -m unittest discover -s test -p "test_*.py" -v`

最終 517 項，514 通過、0 失敗、0 錯誤、3 跳過，耗時 178.623 秒。僅 test_keyboard、test_mouse、test_wasd 三個既有互動測試跳過。UI-01A、AUDIO-01～03、R01～R07、五個彩蛋、主線謎題、存讀檔、尋路、碰撞、GM／F8 和 Demo 回歸均通過。

## N. 待人工驗收

1. 在 Windows 啟動 game_home.py，拖曳四邊及四角，確認無法變更尺寸，仍可移動視窗。
2. 雙擊標題列、嘗試最大化及視窗排列快捷鍵，確認遊戲維持 800×600。
3. 在探索及試聽中最小化、還原與 Alt+Tab，確認焦點、聲音、輸入及尺寸。這些事件已模擬通過，原生桌面行為仍待實測。

既有 icon_gm.png 缺圖日誌仍可見。本批未修改原始圖片、碰撞圖層設定及三項缺失音訊。

## O. Git diff

git diff --check 通過。僅見 Git 的 LF 轉 CRLF 提示。已追蹤 8 檔增加 129 行、刪除 255 行。正式檔案為 game_home.py、ui/game_ui.py、controllers/settings_controller.py、managers/map_manager.py，另四個既有測試詳見 J。新增 test/test_fixed_window.py、本報告與 docs/UI-01B/ 下十二張圖片。暫存區無變更，未提交或推送。

## P. 正式資料及素材

開發前後核對 assets、managers/data、data、ui_photo、archive 與 LOCALAPPDATA 下 CountTo100。兩次各 619 筆，完整路徑、大小、UTC 修改時間及 SHA-256 均一致。正式存檔目錄仍為空，永久結局紀錄、設定、原始圖片與 100 個音訊素材均未改動。
