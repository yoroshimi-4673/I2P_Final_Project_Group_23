# SAVE-02B｜序章至第三章自動存檔檢查點

## A. 開發前 Git 狀態及基準

test_main，HEAD 為 e2678e2c9f7697e97750137cadabe5bb2821cd24「新增自動存檔設定及共用控制架構」，與本機 origin/test_main 一致。前五筆依序 e2678e2、cdc409a、d355ffa、8796605、05fdbfb。開發前 git status 乾淨，git diff --stat 及 git diff --check 無輸出。SAVE-02A 已提交，本批以該提交為起點。

Windows、Python 3.14.7、pygame-ce 2.5.8。獨立基準副本執行 531 項，528 通過、0 失敗、0 錯誤、3 跳過，249.195 秒。

## B. SAVE-02A 成果確認

對照 [SAVE-02A](SAVE-02A.md) 與 [UI-01C](UI-01C.md)。沿用 SettingsController.autosave_enabled、共用設定畫面、三欄綁定、StoryManager.mark_checkpoint 的事件身分，以及 SaveController.autosave_active_slot 的權限、去重、暫存檔驗證和原子替換。布林回傳與 last_autosave_result 的狀態、ID、欄號保持相容。AS-04、AS-08、三段跑酷及水世界原有規則仍在。保留五個全域永久結局與既有回流流程。

## C. 本批檔案

|路徑|內容|
|---|---|
|managers/story_manager.py|將六組完成動作及來源對話對應到新檢查點，完成原轉場後才發事件|
|controllers/save_controller.py|共用權限、選擇與地圖判定、一次性地圖請求、角色及畫布、會話檢查點 ID|
|game_home.py|接收對話事件，出生配置後結算地圖請求，取消及恢復年齡輸入介面|
|test/test_autosave_checkpoints.py|新增主迴圈讀回、關閉路線及延後取消三項測試，保留全部原測試|
|docs/SAVE-02B.md|本報告|
|docs/SAVE-02B/|Q 節八個 PNG|

## D. AS-01 序章

intro 結束，start_first_choice 建立 scene_04_choice 後，核對 CHOICE、章節初值 0、選項 A/B/C、選擇控制器及已清除的 dialogue_after_action。開局不寫檔。讀回同一欄後透過正式按鍵處理分別選 B、C、A，完成回應對話並確認各自探索空間。

## E. AS-02 第一章結束

正式出口使用 enter_door 完成章節 1，接續 chapter_1_end 對話。start_chapter2 將章節設為 2，開放 T+0 並讓 scene_09_entry 字幕與 CH2_CORRIDOR 探索共存。沒有額外發放跳關預設中的 chapter_1_completed 旗標。等待地圖出生配置後才取位置與面向。讀回保留字幕、SPACE、背包與進度。完成字幕後走原終端機規則及時間房間。

## F. AS-03 年齡驗證前

第三枚正確放置會經 complete_anchor_fragments 登記 anchor_fragments_placed，開啟 scene_13_terminal 對話。直到 open_anchor_age_verification 結算、三槽完整、謎題就緒、輸入框實際開啟、失敗階段仍為 far，才在 CH2_CORRIDOR 寫入。錯槽、拖曳中、終端機對話中、已嘗試、已驗證、已失敗或 GAME_OVER 都不符合條件。

既有讀檔會把 PASSWORD 暫態還原成 SPACE。自動存檔 session 新增 checkpoint_id，只有 AS-03 且遊戲狀態仍可驗證時，才用正式控制器重建空白輸入框。保留一般手動存檔還原行為。未變更題目、嘗試次數或判定。

讀回後依序提交三次 4、7、13，確認 middle、near、consumed，確認失敗後進入 GAME_OVER，原檔逐位元組一致。再讀回同一欄，驗證階段回到 far，透過介面輸入 4、7、14，完成驗證並經 D 門進入 Scene 14。

## G. AS-04 第二章完成

沿用原本 Scene 14 對話結算及 chapter_2_completed，讀回 SUCCESS 與 chapter_2_end，點擊正式繼續按鈕進入 Scene 15。進入 Scene 14 時仍保留 AS-03。Demo 維持獨立結尾。

## H. AS-05 D1 探索

Scene 16 已把 current_space 設為 D1，當時仍是劇情。等 scene_16 完成 enter_d1 後才在探索畫布取樣。讀回為 D1、SPACE，掌心證據 d_palm 已取得，倒數 36 且暫停。未提前給把手或供電。透過床、閥門、水槽、櫃子及洗手台完成三房間機關，再操作白門、出示照片與掌心證據。

## I. AS-06 Scene 18

兩次出示及後續對話完成，scene_18 結束才建立選擇事件。檢查白門、三選項、未指定第四章路線及非試玩 chapter3_retry。從讀檔選 C 抵達原有《數完了》待續，重試回選擇，B 可進數數，再讀檔以 A 完成數數。重試直接重建畫面，不發新的抵達事件。

## J. AS-07 Scene 19

依原數數機制提交 1、2、2、2，測試固定對手擲值 2。數數 phase 為 final，Scene 19 完成後建立選擇畫面。讀回仍未選定第四章路線。三個分支各從隔離環境中相同的原始 AS-07 位元組開始，沒有正式歷史檔。

## K. AS-08 第三章完成

A/B/C 分別完成結尾，原 AS-08 在同一欄覆寫 AS-07。讀回 chapter_3_end、SUCCESS 與已選路線，各按繼續進入對應第四章開場。沒有額外欄位。

## L. 正式讀檔與後續操作

test_checkpoint_restore 使用 MainLoopTests.run_loop 執行 game_home.py。以既有 Chapter2FlowTests 互動工具驅動正式控制器，用包裝監看對話及電路初始資料。第二章部分操作直接指定互動物件，在錨點測試用正式 MapManager 配置終端機入口，未模擬逐格步行。每個檢查點都先驗證欄位 DATA，再用 handle_save_action、SaveController、load_game 及 restore_loaded_session 讀回，等兩幀檢查 UI 並繼續操作。資料比較包含背包、發現、知識、謎題、章節、空間與插槽。三個地圖點比對 524×393 畫布、座標及面向。其餘五點不帶探索畫布，玩家欄位皆為 null。

## M. 欄位及去重

以第 2 欄進行主線，每次核對第 1、3 欄原始內容。選擇事件立即判定，地圖事件只在下一次出生配置後消耗一次。檢查原事件身分、欄號、開關、正式模式、彩蛋鎖及合法狀態。切換開關關閉、換房、進入試玩、改綁欄位、讀檔或返回主選單都不能補寫。設定、結局圖鑑、最小化與恢復、重複鍵、重送及讀檔都不形成新的完成事件。原有手動存讀及結局永久檔不使用這個排程。

## N. S-B01～S-B50

|編號|結果|驗證|
|---|---|---|
|S-B01|PASS|提交與隔離基準 531 項|
|S-B02|PASS|開局不存，序章完成後才存|
|S-B03|PASS|讀回 Scene 04 三選項|
|S-B04|PASS|A/B/C 進入對應房間|
|S-B05|PASS|第一章出口對話後完成出生配置|
|S-B06|PASS|讀回 Scene 09 與 SPACE|
|S-B07|PASS|座標、方向及畫布與讀回一致|
|S-B08|PASS|字幕、終端機規則及 T+0|
|S-B09|PASS|錯槽未結算，三槽及說明完成才保存|
|S-B10|PASS|讀回終端機 multi_input|
|S-B11|PASS|三枚碎片對位及插槽一致|
|S-B12|PASS|可提交年齡|
|S-B13|PASS|三次答錯進 GAME_OVER，原檔不變|
|S-B14|PASS|重新載入，正解可進 Scene 14|
|S-B15|PASS|Scene 14 結算與章末事件|
|S-B16|PASS|讀回第二章完成畫面，點繼續|
|S-B17|PASS|Scene 16 未完仍保留上一點|
|S-B18|PASS|讀回 D1 探索及角色位置|
|S-B19|PASS|d_palm、36 秒暫停、未取得把手|
|S-B20|PASS|三房間排水、把手、供電及白門|
|S-B21|PASS|出示兩項證據後完成 Scene 18|
|S-B22|PASS|讀回選項及重試快照|
|S-B23|PASS|三分支可選|
|S-B24|PASS|待續節點重試回 Scene 18|
|S-B25|PASS|數數結束及 Scene 19 完成|
|S-B26|PASS|讀回 final 且未選路線|
|S-B27|PASS|A 分支結算|
|S-B28|PASS|B 分支結算|
|S-B29|PASS|C 分支結算|
|S-B30|PASS|三路線分別覆寫目前欄|
|S-B31|PASS|讀回三種路線的第三章完成畫面|
|S-B32|PASS|點繼續進入 A/B/C 開場|
|S-B33|PASS|test_disabled_route 八處均無寫入|
|S-B34|PASS|test_checkpoint_restore 八處均有實檔|
|S-B35|PASS|監看讀檔與重繪無寫入，原檔一致|
|S-B36|PASS|相同事件重送回報 duplicate|
|S-B37|PASS|重讀 AS-07 後三次合法完成 AS-08|
|S-B38|PASS|test_pending_cancellation 六種失效情境|
|S-B39|PASS|第二欄綁定及其餘兩欄隔離|
|S-B40|PASS|既有手存、改綁與取消測試|
|S-B41|PASS|Demo 入口與底層權限|
|S-B42|PASS|GM、F8、試玩及彩蛋保護|
|S-B43|PASS|SAVE-02A 三段跑酷讀回測試|
|S-B44|PASS|水世界結局不寫回 D2|
|S-B45|PASS|跨欄永久紀錄與原解鎖流程|
|S-B46|PASS|七條主線及交叉路線|
|S-B47|PASS|五個彩蛋與 100 份正式音訊|
|S-B48|PASS|固定視窗、設定、手動存讀介面|
|S-B49|PASS|正式資料清單與雜湊見 T 節|
|S-B50|PASS|完整回歸及 git diff --check|

## O. 完整回歸

每輪建立獨立暫存專案，排除 .git、saves、save.json 及快取，確認測試工作目錄，隔離 HOME、USERPROFILE、APPDATA、LOCALAPPDATA、TEMP、TMP。以下測試在副本執行，Git 檢查在工作區執行。

```powershell
$env:SDL_VIDEODRIVER = "dummy"
$env:SDL_AUDIODRIVER = "dummy"
python -X utf8 -m unittest discover -s test -p "test_*.py" -v
git diff --check
```

最終 534 項，531 通過、0 失敗、0 錯誤、3 跳過，279.539 秒。 保留原本互動測試 test_keyboard、test_mouse、test_wasd 的跳過條件。沒有新增跳過、放寬既有斷言或變更 .gitignore。

## P. 發現及修復

- 專項初跑及診斷重跑在 AS-03 得到 blocked。實際畫布 524×393 正確，當下狀態為 PASSWORD，UI 為 multi_input。修正安全條件，並在讀檔後依 checkpoint_id 重開原謎題。修正後主迴圈三項專用測試均通過。
- Scene 16 先行指定 D1，若單靠房間字串會提前寫入。改以對話完成事件和出生配置共同判斷。
- 讀檔與重試會重建選擇畫面，故事件只從原始對話完成動作產生。
- ui_layout.json 由 game_home.py 載入，save_manager 會讀取布局。檢查過的多邊形編輯器只列印 JSON，未發現遊戲主流程有不必要的布局回寫。未推定上一批變動原因，也未修改時間戳。

## Q. 代表性離屏截圖

全部由主迴圈讀取合法自動存檔後繪製，800×600。截圖工具僅在隔離程序將 DEBUG_COLLISION 設為 False，未調整專案預設。AS-08 留下最後驗證的 C 路線。

- [01-as01-scene04.png](SAVE-02B/01-as01-scene04.png)
- [02-as02-corridor.png](SAVE-02B/02-as02-corridor.png)
- [03-as03-anchor.png](SAVE-02B/03-as03-anchor.png)
- [04-as04-chapter2-end.png](SAVE-02B/04-as04-chapter2-end.png)
- [05-as05-d1.png](SAVE-02B/05-as05-d1.png)
- [06-as06-scene18-choice.png](SAVE-02B/06-as06-scene18-choice.png)
- [07-as07-scene19-choice.png](SAVE-02B/07-as07-scene19-choice.png)
- [08-as08-chapter3-end.png](SAVE-02B/08-as08-chapter3-end.png)

## R. 人工驗收待辦

- MANUAL　Windows 實機確認視窗、選擇操作、按鍵連點、設定開關及焦點切換。
- MANUAL　以測試欄位實際步行抵達終端機，確認字幕、出生朝向、驗證失敗讀回與 D1 操作手感。
- MANUAL　確認數數、分支演出與實際聽感。離屏自動化未涵蓋實機人工遊玩。

## S. 尚未完成事項

依分批範圍保留第四章其他新點、AS-W01、通知 UI。未加入歷史版本、分欄結局、新結局或回流規則。水世界目前沒有專用自存點。原有主選單數數語音、zero_door_count、zero_handle 缺件維持 BLOCKED，未補替代檔。原有 icon_gm.png 缺圖提示仍存在。

## T. Git diff 與正式資料安全

既有三檔新增 135 行、刪除 11 行。另新增一份測試、一份報告與八張截圖，未追蹤檔案未計入一般 diff。暫存區無變更，未提交或推送。

git diff --check 回傳 0，僅有 Git 的 LF 轉 CRLF 提示。比對最終測試副本與工作區四個 Python 檔，以及八張截圖和原始輸出，SHA-256 一致。

測試前後盤點 assets、managers/data、data、ui_photo、archive 及 LOCALAPPDATA/CountTo100。各 619 檔，完整路徑、大小、UTC 修改時間及 SHA-256 均相同。正式欄位目錄仍空，舊版 managers/data/save.json 仍不存在，endings.json、audio.json、正式圖片、100 個 MP3 及資料 JSON 均未變動。

data/ui_layout.json 開發前與驗收後皆為 149927 位元組，UTC 修改時間 2026-12-22T04:07:15.5206601Z，SHA-256 為 DE3642288724B8346E7CE977B9FB151B6EADD6EDA0178E5E8FF21D1A3C7C3849。
