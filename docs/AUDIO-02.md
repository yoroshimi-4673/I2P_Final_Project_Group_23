# AUDIO-02 共用音效、環境音與劇情音效

本批接入 **47 個音訊 ID**，包含 43 個短音效與 4 個環境循環。保留 22 首 BGM 及 31 個 AUDIO-03 素材。第零個世界的 6 個劇情 cue 已對應 4 個，另 2 個缺少明確素材。下列結果為自動化及離屏驗證，不含真人試聽。

## A. Git 狀態及開發前基準

```text
git status --short --branch
## test_main...origin/test_main
git branch --show-current
test_main
git rev-parse HEAD
13f08f23c7200dc9ff9beaa1b7db2ad6ce70da74
git log -5 --oneline
13f08f2 AUDIO-01 建立共用音訊管理架構、整合22首BGM及音量設定
1a189e7 彩蛋自動化檢測測試檔
c304f52 新增結局圖鑑內容及更改對話框字體大小
ad18afb 三場籃球小遊戲彩蛋實作
82f43f4 瘋狂水世界結局程式實作
git diff --stat
git diff --cached --stat
```

兩份 diff 起初均無輸出。確認 AUDIO-01 的 AudioManager、選曲、音量與焦點管理、300 ms 淡出淡入、設定、測試、兩份文件及 100 個 MP3 已提交。環境為 Python 3.14.7、pygame-ce 2.5.8、SDL 2.32.10。基準測試 469 項，465 通過、1 失敗、0 錯誤、3 跳過。

## B. BASELINE-FIX-01

只調整 test_sixty_seven.py 的 test_frames_rules_and_save_guard，確認畫面有「按錯不計次，每次加罰 0.67 秒。」且排除含「電腦 15 秒完成」的舊句。獨立執行該檔 7 項全通過。保留所有計時、勝負邊界、動畫、按鍵與存檔防護斷言，正式文案不變。

## C. 正式素材與批次

|用途|數量|批次|
|---|---:|---|
|BGM|22|01 保留|
|共用 UI、場景|8 + 7|02|
|第一、二、三、四章|2 + 3 + 11 + 16|02|
|奶龍、像素房、67 王、水世界、籃球|1 + 3 + 8 + 5 + 14|03 預留|
|獨立語音、不明用途|0|未找到|

[100 筆音訊 ID、路徑、條件、播放方式與批次](AUDIO-02-cues.md)。正式檔案解碼由 test_real_decode_and_unicode 逐檔以 pygame.mixer.Sound 驗證長度，另以 music 載入播放 22 首 BGM。test_real_channels 以 SDL dummy 實際同播 BGM、水聲、呼吸器與短音效，檢查通道音量和靜音。模擬 mixer 測試另行驗證播放指令、重複觸發、失焦、快取與缺檔警告。

## D. 缺失及待確認

庫內 100 個檔案均可解碼。未找到 zero_door_count 的正式數數語音與 zero_handle 的對應門把聲。未改動 cue 或填入替代檔案。主選單數數語音及水世界海洋聲不屬於本批。

## E. 檔案變更

|檔案|理由|
|---|---|
|game_home.py|接入主迴圈，取樣有效輸入、實際位移和遊戲更新，重設事件基準|
|managers/audio_events.py|新增唯讀事件判斷、操作優先順序、腳步與環境條件|
|managers/audio_manager.py|沿用既有 mixer，依集合管理環境通道，警告附上 ID、檔案和所在場景|
|data/audio.json|將 tap_water 及 d2_machine 設為循環環境音|
|test/test_sixty_seven.py|使用者指定的唯一既有測試修正|
|test/test_audio_sfx.py|新增 21 項測試，涵蓋正式入口、實際機關、音量、容錯、模擬後端及真實混音通道|
|docs/AUDIO-02.md、docs/AUDIO-02-cues.md|本報告與素材對照表|

## F. 事件架構

主迴圈在事件處理、更新、角色移動及點擊前後取樣。AudioEvents 比對前後狀態，收集本幀操作與模擬事件。AudioManager 完成場景、音量、焦點同步後播放並清空待播清單。未建立第二個播放器或計時器，也未將比較狀態寫入遊戲或存檔。

## G. UI 與場景

|條件|音效（省略 SFX_）|
|---|---|
|有效選項、普通物件調查、返回或關閉|ui_select、ui_back|
|手動存檔成功進入 saved|ui_save|
|下一句、日記換頁、照片翻面|ui_dialogue_next、ui_book_page|
|提交錯誤、首次解謎、新普通道具|ui_invalid、ui_puzzle_clear、ui_item_get|
|有效移動累積 320 ms|world_step_a、world_step_b 交替|
|通過房門、調查鎖門、開容器|world_door_open、world_door_locked、world_cabinet_open|
|裂縫確認換房、正式換章|world_rift、world_chapter_bridge|

腳步使用 NavigationController 更新前後的 player.position，排除出生與讀檔定位。沒有實際位移、無焦點或探索受阻時重設累計時間。沒有加入新的方向鍵控制。

## H. 環境音

A 探索及房內謎題使用 ch1_room_tone。D1 依 tap_open 和 powered 分別啟用 ch3_tap_water、ch3_ventilator。D2 通電使用 ch3_d2_machine。環境通道 1～3 只移除失效的聲音，短音效使用 4～7。普通介面維持需要的循環。環境與短音效分別乘以總音量的 0.27 與 0.58，總音量 50 時為 0.135 與 0.29。

## I. 章節整合

- 第一章調查 mirror，第四章調查 d_mirror，皆可再次合法觸發鏡子異常。
- 第二章依 t7_circuit、t7_rubbing_completed、t3_time_capsule 等正式完成狀態播放。謎題成功台詞和後續獎勵延遲入帳時避免重複。
- 第三章追蹤把手、排水輪、排空及通電。排水輪和排空可在同一步依序發生。數數由 waiting 進入 player，倒數顯示下降時依 3 秒門檻互斥提示。scene_18_c 播放失敗音效且沿用 BGM 靜音。
- 第四章 B 線使用 scene_21_b_wake、scene_21_b_wax、scene_21_b_wood。校準依實際游標跨拍，發送後一拍為中點，兩拍抵達。接收窗為第 3、6、8 拍。離場、暫停及還原不使用額外延遲排程。
- 跑酷依失敗數、離地與垂直速度、著地、滑行、紙頁 flat、推車矩形出現及完成區段判定。回聲支線依 echo_flow_ward、echo_trace、c4_echo_door 分別播放反向流水、拓印、敲門。

## J. 第零個世界劇情 cue

|正式 cue|本批處理|
|---|---|
|zero_photo_knock_1|SFX_c4_zero_knock|
|zero_photo_knock_2|SFX_c4_zero_knock，另一句獨立播放|
|zero_footsteps|SFX_world_step_a，句首單次|
|zero_door_count|BLOCKED，未找到對應語音|
|zero_handle|BLOCKED，未找到明確門把聲|
|zero_door_open|SFX_world_door_open|

以對話 ID 和句序變更觸發，讀檔及重繪不補播。共用腳步及開門依台詞動作對應，待人工核對聽感。

## K. 音效去重

每次操作優先選專屬事件，接著判斷通用謎題、道具、翻頁、推進或介面音。多個普通道具合併一次。不同有效操作分開取樣。獨立的物理與節拍事件允許並存，例如接收窗與訊號抵達。靜音及失焦時不保留待播短音效。

## L. GM、F8、Demo 及存讀檔

reset_gameplay_ui 清空比較基準。讀取 D1 通電資料時恢復環境音，未補播已取得的把手。Demo 保留第二章操作及原有限制。正式入口額外巡查 148 個 DEV_PRESETS，每點兩幀，沒有補播歷史道具或謎題。chapter4_a_shutter 預設位於 x=811，首幀實際撞捲簾後失敗次數由 0 變 1，故播放一次重置音。未變更測試點或碰撞。

## M. S-T01～S-T60

PASS 表示本機自動化或離屏驗證範圍通過。音量與真人聽感仍需在實體裝置確認。

|編號|結果|項目|
|---|---|---|
|S-T01|PASS|67 王正式文案測試修正。|
|S-T02|PASS|音效素材盤點及解碼。|
|S-T03|PASS|有效按鈕選擇音效。|
|S-T04|PASS|無效按鈕及空白區不觸發。|
|S-T05|PASS|返回及 Esc 音效。|
|S-T06|PASS|手動存檔成功才播放。|
|S-T07|PASS|對話推進音效。|
|S-T08|PASS|日記及照片翻頁音效。|
|S-T09|PASS|錯誤謎題音效。|
|S-T10|PASS|正確謎題音效。|
|S-T11|PASS|普通道具取得音效。|
|S-T12|PASS|已取得道具不重播。|
|S-T13|PASS|同次操作音效去重。|
|S-T14|PASS|WASD 腳步音效。|
|S-T15|PASS|滑鼠尋路腳步音效。|
|S-T16|PASS|腳步 A／B 交替及 320 ms 間隔。|
|S-T17|PASS|停止、撞牆及介面開啟不觸發腳步。|
|S-T18|PASS|GM、讀檔及出生點切換不觸發腳步。|
|S-T19|PASS|合法開門音效。|
|S-T20|PASS|上鎖房門音效。|
|S-T21|PASS|容器音效。|
|S-T22|PASS|空間裂縫音效。|
|S-T23|PASS|正式章節切換音效。|
|S-T24|PASS|第一章 A 病房環境音。|
|S-T25|PASS|鏡子異常音效。|
|S-T26|PASS|T+7 電路完成音效。|
|S-T27|PASS|拓印音效及事件去重。|
|S-T28|PASS|時間膠囊音效。|
|S-T29|PASS|D1 水龍頭環境音。|
|S-T30|PASS|D1 呼吸器環境音。|
|S-T31|PASS|D2 機械環境音。|
|S-T32|PASS|第三章多環境音同時播放。|
|S-T33|PASS|離開房間清理環境音。|
|S-T34|PASS|金屬把手安裝音效。|
|S-T35|PASS|排水輪及排水完成音效。|
|S-T36|PASS|第三章通電音效。|
|S-T37|PASS|數數操作音效。|
|S-T38|PASS|普通倒數提示。|
|S-T39|PASS|最後三秒倒數提示。|
|S-T40|PASS|BAD END 專屬音效。|
|S-T41|PASS|B 線循環重置音效。|
|S-T42|PASS|第四章訊號發射音效。|
|S-T43|PASS|訊號飛行中段節拍。|
|S-T44|PASS|訊號接收及各項結果音效。|
|S-T45|PASS|校準成功及判定窗口音效。|
|S-T46|PASS|延遲訊號音效取消防護。|
|S-T47|PASS|跑酷跳躍及落地音效。|
|S-T48|PASS|跑酷滑行及重置音效。|
|S-T49|PASS|跑酷紙頁、推車及錨點音效。|
|S-T50|PASS|回聲時空反向流水及拓印音效。|
|S-T51|PASS|回聲門敲門音效。|
|S-T52|BLOCKED|第零個世界正式劇情 cue。已接入 4/6，缺數數和門把聲。|
|S-T53|PASS|多音訊 channel 同時播放。|
|S-T54|PASS|音量及靜音即時生效。|
|S-T55|PASS|失焦暫停及恢復。|
|S-T56|PASS|讀檔環境音恢復及歷史事件隔離。|
|S-T57|PASS|GM／F8 正式資料隔離。|
|S-T58|PASS|Demo 正常音效及原有限制。|
|S-T59|PASS|四種解析度及不同幀率。|
|S-T60|PASS|AUDIO-01、五個彩蛋及 R01～R07 完整回歸。|

## N. 完整回歸

基準、67 王單檔、音訊單檔與最終回歸各自複製專案至不同暫存目錄，排除 Git、快取及 saves，並隔離 LOCALAPPDATA、APPDATA、TEMP、TMP、HOME 與 USERPROFILE。

```powershell
$env:SDL_VIDEODRIVER = "dummy"
$env:SDL_AUDIODRIVER = "dummy"
python -X utf8 -m unittest discover -s test -p "test_*.py" -v
```

|執行|總數|通過|失敗|錯誤|跳過|
|---|---:|---:|---:|---:|---:|
|基準 229.791 秒|469|465|1|0|3|
|修正後單獨執行 67 王|7|7|0|0|0|
|完整回歸 132.089 秒|490|487|0|0|3|
|其中 AUDIO-01|13|13|0|0|0|
|其中 AUDIO-02|21|21|0|0|0|

三項既有互動式測試為 test_keyboard、test_mouse、test_wasd，無新增跳過。R01 明天見、R02 第一天、R03 略過回聲 101、R04 完整回聲 101、R05 略過回聲 000、R06 完整回聲 000、R07 返回及還原座標，在原主線及彩蛋整合版本皆通過。奶龍、像素房、67 王、水世界、籃球、存讀檔、Demo 與開發模式回歸無失敗。

正式 game_home.py 測試沿用 MainLoopTests，注入滑鼠、Esc、WASD 及場景操作，監看正式 AudioManager。另以真實尋路在 640×480、800×600、1024×768、1200×900 執行。步頻獨立覆蓋 30、60、120 FPS。完整回歸另見既有 icon_gm.png 提示，未修改圖示。

## O. 待人工驗收

- 在實體裝置比較 50、0、恢復後的聲音，並試聽 BGM 與 D1 雙環境音混音、D2 機械循環及失焦續播。
- 檢查開門、裂縫、日記翻頁、手動存檔、數數及最後三秒提示的節奏。確認撞牆、停步及滑鼠抵達後安靜。
- 試聽訊號命中時同時播放的接收與窗口聲、跑酷紙頁和推車時機，以及照片兩次敲門、劇情腳步和開門。

## P. 網站版差異及未完成事項

依附件規格與專案實際節點對照，沒有直接取得網站 app.js 或 audio.js。TimingCalibration 沒有逐次回傳網站的 result 字串，因此依 SIGNAL_DELAY 與 RECEIVE_WINDOWS 判斷 receive 或 miss。另以正式入口執行 1、4、6 拍計畫，確認抵達三個接收窗及最後一次 link_delivered。跑酷推車使用實際 cart_rect 出現，紙頁以攤平為準。保留兩個缺少對應素材的劇情 cue。沒有新增 AUDIO-03 專屬事件、主選單語音或試聽介面。

## Q. Git diff

git diff --stat 涵蓋 4 個已追蹤檔案，新增 61 行、刪除 12 行。另有 4 個未追蹤檔案，包含事件模組、測試與兩份文件。git diff --check 通過，Git 提示部分 LF 日後可能轉換成 CRLF。暫存區無差異。沒有執行提交或推送。

## R. 正式資料安全

開發前後清單各 619 筆，逐筆比對路徑、大小、UTC 修改時間 ticks 與 SHA-256。唯一差異為專案 data/audio.json 的兩個環境音設定。其餘 618 筆一致，包含 100 個正式 MP3、CountTo100 下的 audio.json（30 bytes）與 endings.json（26 bytes）。managers/data 下無正式或舊版存檔，未新增槽位。清單與測試紀錄位於本機暫存目錄 `%TEMP%/audio02_13f08f2`。

一次額外的捲簾與訊號檢查因 PowerShell 路徑變數未設定，切換目錄失敗後仍由工作區載入遊戲，未符合該次檢查的專案副本隔離要求。該次沿用 MainLoopTests 的暫存存檔和 LOCALAPPDATA 替換。之後已在確認路徑的獨立副本重跑，結果一致。上述資料比對在重跑後執行。
