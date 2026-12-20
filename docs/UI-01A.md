# UI-01A 存檔管理介面

[混合狀態](UI-01A/03-mixed-slots.png) · [結局縮圖](UI-01A/05-ending-thumbnail.png) · [全部截圖](UI-01A/)

## A. Git 與測試基準

test_main 與 origin/test_main 同步，HEAD 為 `05fdbfb909aafecea25c60abc9aedcb5d39a1c75`，符合指定版本。起始工作區及暫存區乾淨。最近五筆依序為 05fdbfb AUDIO-03、2f2045c AUDIO-02、13f08f2 AUDIO-01、1a189e7 彩蛋測試、c304f52 結局圖鑑及字體。

獨立副本重新執行基準共 506 項，503 通過、0 失敗、0 錯誤、3 跳過，耗時 156.992 秒。

## B. 正式素材

依 data/ui_layout.json 的 shared_ui_assets 解析。Pygame 實際解碼後檢查透明區，六張圖左上角 alpha 均為 0，中央保有美術。

|網站用途|設定鍵|本機檔名|像素|中心 alpha|
|---|---|---|---|---|
|frame-console|frames.console|控制台框.png|435×415|253|
|frame-key|frames.button|按鍵框.png|465×213|253|
|frame-slot|frames.save_slot|存檔欄框.png|417×417|253|
|frame-alert|frames.warning|警告框.png|465×213|252|
|cassette|icons.save|存讀檔.png|112×103|253|
|警告提示|icons.warning|警告.png|111×112|252|

## C. 九宮格

使用現有 FrameRenderer 的快取與九宮格。控制台、整列、縮圖、按鈕分別按來源長寬的 22%、36%、25%、38% 切片。800×600 時目的邊高為 22、10、7、9 像素，寬依原角比例換算。四角等比縮小，中央使用原素材紋理。控制台另保留邊中央 40% 的燈條比例，延伸兩側金屬。這項處理只套用於存檔視窗。

## D. 三欄布局

深色遮罩覆蓋原主選單或遊戲畫面，置中 660×500 控制台。三列均為 578×86，列距 12 像素。左方縮圖框 90×60，中段文字可用寬 277，右方時間保留 129。列底提供返回，讀取頁另有刪除存檔。開始選單採 440×364，確認及提示採 610×292。

## E. 縮圖來源

- 五個結局先依正式場景 ID 辨認。「一百零一」「第零個世界」「瘋狂水世界」使用 data/endings.json 的 art。「明天見」及「第一天」沒有獨立 art，分別沿用 good_end_01 的 C4_WARD 探索圖與 normal_end_first_day 的三〇七病房白天過場圖。
- 逐一驗證 23 個空間，包括 A、B、C、CH2_CORRIDOR、T0、T7、T3、CH2_RETRO、CH2_RETRO_CREDITS、D1～D3、C4_LAB、C4_WARD、C4_ZERO、E2_HALL、E2_PAST、E2_NOW、E2_FUTURE、E3_WARD、E3_MACHINE、E3_HALL、E4_LAB。沿用 GameUI 的場景背景選擇，第三章依存檔中的機關、道具與事件選擇版本。
- 序章採正式第 2 張圖，數字橋及回聲過場沿用既有背景設定。前三章完成時分別以 C、T3、D3 代表。其餘依空間、路線與章節選圖，舊檔可由地點文字回推。無對應時記錄警告並用存讀檔圖示。
- 原圖由 GameUI 快取，取中央等比例裁切後縮至內框，縮圖以路徑與目標尺寸快取，最多 48 筆。換欄及重存不依賴舊截圖。

## F. 中文及時間

副標題為「存檔管理」，操作為「開始新遊戲」「讀取進度」「儲存進度」「刪除存檔」。顯示存檔 1～3、地點及 MM/DD HH:MM。使用 saved_at，缺值才取檔案修改時間，格式錯誤不顯示時間。長地點按字寬截斷並加省略號。

## G. 欄位狀態

空白存檔顯示磁帶，損毀顯示警告，兩者均不填章節或日期。有效存檔使用正式背景。遊玩時間與目前欄位資料仍保留，不在列內顯示。

## H. 視窗及入口

涵蓋 start、slots、confirm、overwrite、return、saved、error、delete_select、delete_confirm_1、delete_confirm_2、deleted、delete_error。主選單「開始遊戲」原會直接進入序章，現開啟既有 start 選單，確認新遊戲後由 SaveController 綁定所選欄。主選單讀取仍直達讀取頁。遊戲內、章末與結局沿用原入口。覆寫、刪除、不存檔離開及新遊戲使用已有資料的欄位均以警告框區分。

## I. 滑鼠及鍵盤

懸停提亮，金色外框表示鍵盤焦點。方向鍵移動、Enter 確認、Esc 逐層返回。點刪除與 R 共用入口，滑鼠在刪除頁先選列再點一次，兩次確認預設均為取消。空欄讀取仍可確認開始新遊戲。

## J. 音效

主迴圈測得開啟及選取有 ui_select，返回有 ui_back，同一首 BGM 未重新呼叫播放。補齊存檔內頁返回與錯誤提示。水世界結局原會攔截存檔回饋，已限縮去重範圍。從「另行存檔」模擬寫入失敗時播放 ui_invalid，重試成功僅一次 ui_save，讀回摘要仍為水世界。未調整音量、曲目、音訊設定、試聽頁或彩蛋劇情觸發。

## K. 舊檔與隔離

get_save_slot_info 由原先的讀檔驗證結果提供唯讀摘要，不呼叫 load_game，不回寫。保留 thumbnail_path、原截圖、metadata、存檔版本、手動覆寫與刪除防護。Demo、GM／F8、即時彩蛋和第四章存檔限制仍由原入口與控制器管理。

## L. 檔案及斷言

|檔案|變更|
|---|---|
|ui/save_ui.py|全部視窗、背景解析、裁切與快取|
|controllers/save_controller.py|中文文案及刪除按鈕轉交 R 鍵流程|
|game_home.py|主選單開始按鈕接回欄位選擇|
|managers/save_manager.py|唯讀摘要與舊時間相容|
|managers/audio_events.py|返回、錯誤及水世界結局存檔回饋|
|test/test_save_slots.py|下列兩個顯示斷言|
|test/test_save_ui.py|新增七項測試|
|docs/UI-01A.md、docs/UI-01A/|報告與十二張截圖|

1. 刪除成功原斷言 `SLOT 1 已刪除。` 改為 `存檔 1 已刪除。`，配合中文化。實際刪除、綁定及其他欄位隔離的斷言保留。
2. 讀取頁命中鍵集合由 `{1, 2, 3, "back"}` 改為 `{1, 2, 3, "back", "reset"}`，涵蓋新增刪除按鈕。仍精確比對全部控制項。

## M. 驗收結果

40 PASS、0 FAIL、0 BLOCKED、0 NOT IMPLEMENTED。

|編號|驗收項目|結果|驗證依據|
|---|---|---|---|
|U-A01|三個正式存檔欄位。|PASS|四尺寸列數及等高|
|U-A02|網站版深色彈窗。|PASS|截圖 01～12|
|U-A03|控制台框正確套用。|PASS|框圖呼叫與截圖|
|U-A04|三個存檔列使用按鍵框。|PASS|框圖呼叫順序|
|U-A05|縮圖使用存檔欄框。|PASS|框圖呼叫與裁切|
|U-A06|普通按鈕使用按鍵框。|PASS|框圖呼叫與截圖|
|U-A07|危險操作使用警告框。|PASS|截圖 07～10|
|U-A08|九宮格框線無變形。|PASS|原圖與邊角、燈條檢視|
|U-A09|中文存檔名稱。|PASS|截圖 02～06|
|U-A10|空白存檔正式圖示。|PASS|截圖 02|
|U-A11|正式探索背景縮圖。|PASS|23 個空間逐一解碼|
|U-A12|劇情及章節代表圖。|PASS|序章、數字橋與章末測試|
|U-A13|五個正式結局縮圖。|PASS|逐一核對正式場景及可載入圖像|
|U-A14|舊存檔縮圖相容。|PASS|舊檔唯讀測試|
|U-A15|正式日期及時間顯示。|PASS|固定時間與 mtime|
|U-A16|損毀存檔提示。|PASS|截圖 03 及損毀測試|
|U-A17|長文字無重疊。|PASS|四尺寸像素寬度|
|U-A18|不顯示 PLAY TIME、CURRENT 等舊欄位。|PASS|文字攔截及截圖|
|U-A19|存檔資料本身完整保留。|PASS|完整存檔往返|
|U-A20|滑鼠滑過及點擊判定。|PASS|懸停像素及實際點擊|
|U-A21|鍵盤焦點及 Enter。|PASS|焦點循環與主迴圈|
|U-A22|Esc 返回。|PASS|逐層取消|
|U-A23|新遊戲選擇欄位。|PASS|主迴圈確認並綁定|
|U-A24|讀取已有存檔。|PASS|既有讀取測試|
|U-A25|讀取空白欄位的既有規則。|PASS|空欄確認回傳 new|
|U-A26|遊戲中手動存檔。|PASS|主迴圈及手動寫入|
|U-A27|覆寫確認。|PASS|覆寫防護測試|
|U-A28|刪除存檔按鈕及 R 鍵。|PASS|點擊及鍵盤兩條路徑|
|U-A29|二次刪除確認。|PASS|刪除測試及截圖 08～09|
|U-A30|取消操作不修改資料。|PASS|取消後檔案逐位元組比對|
|U-A31|存檔成功及錯誤提示。|PASS|結局失敗後重試|
|U-A32|返回主選單前的存檔詢問。|PASS|三選項及 Esc|
|U-A33|結局存檔既有流程。|PASS|水世界另行存檔|
|U-A34|圖片快取及縮圖更新。|PASS|禁止再次解碼並換房重存|
|U-A35|存檔音效正確。|PASS|主迴圈與音效測試|
|U-A36|存檔介面不重啟 BGM。|PASS|監測 music.play|
|U-A37|GM／F8 及 Demo 資料隔離。|PASS|Demo、試玩與存檔測試|
|U-A38|四種既有解析度驗證。|PASS|12 模式及四尺寸|
|U-A39|AUDIO-01～03 完整回歸。|PASS|音訊回歸|
|U-A40|R01～R07、五個彩蛋及存讀檔回歸。|PASS|全套回歸|

## N. 代表性截圖

使用正式 SaveUI 及離屏 800×600 畫面，以模擬欄位資料呈現各種狀態。圖中日期為測試值。

- [01-start.png　開始選單](UI-01A/01-start.png)
- [02-empty-slots.png　三個空欄](UI-01A/02-empty-slots.png)
- [03-mixed-slots.png　混合狀態](UI-01A/03-mixed-slots.png)
- [04-room-thumbnail.png　探索縮圖](UI-01A/04-room-thumbnail.png)
- [05-ending-thumbnail.png　結局縮圖](UI-01A/05-ending-thumbnail.png)
- [06-save.png　手動存檔](UI-01A/06-save.png)
- [07-overwrite.png　覆寫](UI-01A/07-overwrite.png)
- [08-delete-1.png　第一次刪除確認](UI-01A/08-delete-1.png)
- [09-delete-2.png　第二次刪除確認](UI-01A/09-delete-2.png)
- [10-return.png　返回前詢問](UI-01A/10-return.png)
- [11-saved.png　儲存成功](UI-01A/11-saved.png)
- [12-error.png　存讀檔失敗](UI-01A/12-error.png)

## O. 完整回歸

Python 3.14.7、pygame-ce 2.5.8、SDL 2.32.10。每次先確認工作目錄為獨立暫存專案，排除正式 saves 目錄，隔離 LOCALAPPDATA、APPDATA、TEMP、TMP、HOME、USERPROFILE。音訊及影像均設 SDL dummy。

`python -X utf8 -m unittest discover -s test -p "test_*.py" -v`

最終共 513 項，510 通過、0 失敗、0 錯誤、3 跳過，耗時 214.440 秒。既有互動測試 test_keyboard、test_mouse、test_wasd 維持跳過，未新增 skip。涵蓋 AUDIO-01～03、GM／F8 試聽、Demo、五個彩蛋、主線謎題、存讀檔與 R01～R07。

另在獨立副本完成 R01、R02、R03、R05，實際寫入並重新查詢四個結局摘要及解碼圖像。水世界以主迴圈測試建立有效結局狀態，隔離永久登錄後點擊另行存檔，驗證寫入錯誤、重試、成功及縮圖。SDL dummy 可驗證音訊呼叫，未評估實體裝置聽感。既有主選單 icon_gm.png 缺圖提示仍存在，與本批共用 UI 圖示無關。

## P. 與網站版的差異

專案內沒有網站版 CSS 或 frame-console.png 等網站原檔，依提供的 CSS 分層與比例適配，未逐像素比對。為保留銅扣、燈條及文字辨識度，目的框厚度如 C 節，縮圖由 72×48 等比放大至 90×60，內縮 8 像素保留框線。懸停以加亮色模擬，另保留 Pygame 鍵盤焦點及操作提示。空欄仍可進入新遊戲確認。四種解析度都保留，未進入 UI-01B。

## Q. Git 差異

git diff --check 通過。Git 提示 LF 後續可能轉為 CRLF。已追蹤六個檔案增加 301 行、刪除 213 行。另有新測試、報告和 12 張 PNG，未計入上述統計。暫存區無變更，未提交或推送。

## R. 資料安全

開發前後核對 assets、managers/data、data、ui_photo、archive 及使用者 LOCALAPPDATA 下 CountTo100。兩次清單均為 619 筆，檔案路徑、大小、UTC 修改時間、SHA-256 無差異。正式存檔目錄前後均無檔案。永久結局紀錄、音量設定、100 個正式音訊與原始圖片未變更。驗收圖片只從暫存專案輸出複製到文件目錄。
