# SAVE-02D 自動存檔最終整合驗收

2026-12-22 · test_main · 9244455 · Windows / Python 3.14.7 / pygame-ce 2.5.8

**87 項自動驗收通過。** 完整回歸 544 項，541 通過、0 失敗、0 錯誤、3 原有跳過。Windows 人工簽收仍為 MANUAL。未改遊戲程式。

## A. Git 狀態及測試基準

開工時 git status 顯示與 origin/test_main 同步，工作區乾淨。git branch --show-current 為 test_main。git log -5 --oneline 依序為 9244455 第四章、水世界及通知、ab82f95 序章至第三章、e2678e2 全域設定與控制、cdc409a UI 整合、d355ffa 固定視窗。git diff --stat 與 git diff --check 均無輸出。python --version 及 python -m pip show pygame-ce 版本見頁首。基準在獨立副本執行 171.970 秒，540 項中 537 通過、3 跳過、失敗與錯誤均為 0。

## B. 前三批成果

核對 SAVE-02A～C、UI-01A～C 六份文件及現行程式。A 的 SettingsController、SaveController 與 5 點，B 的 6 個追加點，C 的 14 個追加點及通知都在 HEAD。git grep 核對正式 save_game 呼叫只有 controllers/save_controller.py 的自存與手存兩處。對話、延後地圖、跑酷、壓印與水世界共用 autosave_active_slot。事件聯集與下表相同。

## C. AS-Q01～AS-Q10

|規格|核對結果|驗收|
|---|---|---|
|01|預設關閉，無效設定亦關閉|42、45|
|02|全域持久化，讀檔不載入設定|43、47、73|
|03|只覆寫目前有效欄|37～41|
|04|8＋5＋4＋7 個主線事件|04～27|
|05|確認過濾器後先存安全 D2|28、59|
|06|永久圖鑑共用，正式結局不自存|62～65|
|07|立即切換，取消待存且不補寫|44、46|
|08|右上兩秒，不暫停或發聲|66～72|
|09|讀取不寫入，同事件一次，新事件可再存|47～50|
|10|試玩、失敗、即時演出及無效欄均受防護|41、51～55、78～80|

未發現規格差異。設定寫入失敗時，本次記憶體開關仍切換，磁碟保留先前有效設定。通知在覆蓋介面隱藏時仍計時。

## D. 25 個檢查點

P 為 test_autosave_checkpoints.Checkpoints.test_checkpoint_restore，使用欄 2。A、B、C、W 為 test_chapter4_autosave.ChapterFourSaves 的 test_memories_and_runs、test_first_day、test_both_coordinates、test_water_and_notices，使用欄 1。各點均經正式控制器、磁碟 DATA 驗證、handle_save_action、restore_loaded_session 及後續操作。讀取及後續兩幀監控 _write_slot，原檔不變。核對 800×600 畫面、空間、介面、道具、解謎以及探索時 524×393 視埠的角色座標與朝向，非地圖點不攜帶玩家位置。

P 從新遊戲開始。A～C 以開發用前置資料準備第三章結尾，W 準備已排水 D2，均未以 F8 試玩冒充正式保存。跑酷先用物理操作跑到終點，再將完成結果交主迴圈處理。各點讀回後的操作見 O 表。

|事件|時機|場景|介面|讀回結果|
|---|---|---|---|---|
|AS-01|序章|scene_04_choice|choice|第一章三選項完整|
|AS-02|第一章出口|scene_09_corridor|space|CH2_CORRIDOR 字幕及 T+0|
|AS-03|碎片拼合後說明|scene_13_anchor_terminal|password|三槽齊全、年齡驗證未作答|
|AS-04|Scene 14|chapter_2_end|success|第二章已完成，可進第三章|
|AS-05|Scene 16|exploration|space|D1、掌心及倒數|
|AS-06|Scene 18|scene_18_choice|choice|白門已開、重試快照|
|AS-07|Scene 19|scene_19_choice|choice|數數結束、路線未選|
|AS-08|第三章各分支結尾|chapter_3_end|success|保留已選 A/B/C|
|AS-A01|Scene 20 A|scene_21_a|memory_doors|全新記憶門|
|AS-A02|三門聯動|chapter_4_a_run|parkour|第一段起點、尚未操作|
|AS-A03|第一段完成|scene_21_a_echo_birthday|dialogue|第一錨點後接第二段|
|AS-A04|第二段完成|scene_21_a_echo_hospital|dialogue|第二錨點後接第三段|
|AS-A05|第三段完成|scene_21_a_echo_page|dialogue|第三錨點後接實驗室|
|AS-B01|Scene 20 B|scene_21_b|space|C4_WARD 全新日常|
|AS-B02|第一次醒來|scene_21_b_board|day_board|僅 loop 1，活動重設|
|AS-B03|刻痕聯動|scene_21_b_board|day_board|已驗證、尚無壓印|
|AS-B04|正確壓印完成|scene_21_b_imprinted|dialogue|已解題、白門前首句|
|AS-C01|Scene 21 C|scene_22_c|space|C4_LAB 尚未調查|
|AS-C02|人物合流|chapter_4_c_time_link|time_link|調查齊全、全新聯動|
|AS-C03|校準開場|chapter_4_c_timing|timing_calibration|已排回覆、校準未開始|
|AS-C04|校準確認|chapter_4_c_timing|timing_calibration|已確認、未傳輸|
|AS-C05|接收對話|chapter_4_c_crossroads|space|C4_LAB 分岔、兩道具齊全|
|AS-C06|Scene 23 C|chapter_4_c_coordinates|coordinates|初次輸入、未提交|
|AS-C07|Scene 25 D|scene_26_d|space|C4_ZERO，000 已鎖定、未翻照片|
|AS-W01|正式確認過濾器|exploration|space|D2 在範圍內、未上鎖、無結局旗標|

## E. R01～R07 連續路線

新增 test_autosave_final.FinalAutosave.test_routes。每輪由正式新遊戲入口連續推進，不靠讀檔接段。沿用 FullGameRoutes 和 IntegrationTests，插入四個一般彩蛋。以測試驅動器模擬主迴圈在地圖放置、跑酷完成、壓印完成的派發，實際通過劇情、解謎、跑酷物理與存檔驗證。與 D 節正式主迴圈個別點測互補。每次 _write_slot 返回都讀回欄 1 並比對完整事件前綴。順序均為 01～08，再沿該字母 01 遞增至末點。開關兩輪都驗證正式結局，101 為《一百零一》，000 為《第零個世界》。

|路線|操作與結局|開啟寫入|關閉寫入|開啟末點|
|---|---|---:|---:|---|
|R01|明天見|13|0|AS-A05|
|R02|第一天|12|0|AS-B04|
|R03|略過回聲 101|14|0|AS-C06|
|R04|完成回聲 101|14|0|AS-C06|
|R05|略過回聲 000|15|0|AS-C07|
|R06|完成回聲 000|15|0|AS-C07|
|R07|返回後完成回聲 101|14|0|AS-C06|

R07 返回實驗室並完成回聲後保留 199，未重寫 C06。08、C04、C07 分別取代 07、C03、C06。W01 取代原 D2 檔。無額外版本。

## F. 開關整合

test_autosave_settings 驗證主選單與遊戲內按鈕、重建設定物件、錯誤資料與音量。test_switch_slots_and_settings 關閉通過 01，開啟後空轉一幀不寫，以 Scene 14 準備下一次合法完成，04 才更新。反向關閉亦保持原檔。test_pending_cancellation 涵蓋關閉、離場、試玩、換欄、讀檔及選單。

## G. 手動存檔及三欄

以序章、選擇、Scene 14 建立三份進度和三張縮圖。依序讀 1、讀 2、另存 3，各自完成 04。每輪逐檔比較 bytes 和 mtime_ns，只有目標 JSON 改變。取消、失敗、刪除、空欄及損毀檔見 39～41。自存沿用不另拍縮圖的設計。

## H. 去重及工作階段

依事件 token 消耗一次嘗試，非永久封鎖 ID。重複輸入、重繪、覆蓋介面、失焦恢復、最小化、重讀與失敗均無補寫。重走分支、新遊戲、重新確認 D2 能再存。試玩離場清鎖後重新開局可保存。

## I. GAME_OVER 與重試

主迴圈補測 C 三次錯答進 GAME_OVER 後 01 原檔相同。03 三次錯答後讀回，4／7／14 通過至 Scene 14。Scene 18 選 C 後重試及選 B 數數均正常。跑酷局部重試、錯誤壓印、校準 1／2／3 拍無法傳輸、099 無效提交均未造成額外保存。

## J. 五個彩蛋

四個一般彩蛋插入連續路線，03 核對前四件獎勵、06 核對全部 inventory 和 discovered_items。W01 在鎖定前同步保存，演出 15 行後只解鎖圖鑑，讀回仍在 D2，可操作水箱或再進入。取消、入口不符、關閉、寫入失敗及試玩均另測。失敗仍演出，保留上次存檔。

## K. 全域永久結局圖鑑

tomorrow、first_day、one_hundred_one、world_zero、water_world 在開關兩種狀態均解鎖。讀早期進度及刪欄不清圖鑑。試玩不寫正式結局。保留零號世界選單事件及手動結局存檔。

## L. 通知 UI

成功為「自動存檔完成／存檔 N」，失敗為「自動存檔失敗／請手動存檔」。控制 get_ticks，0、1000、1999 ms 可見，2000 ms 清除。探索及密碼畫面位於頂欄音效鍵左側，其餘在設定鍵下方。另以隔離探針檢查 25 點實際成功通知和自存同步區間，play_sfx、_start_target 均未呼叫。D1 在通知中解除倒數暫停並推進 0.5 秒、向右移動。A02 對當下跑酷狀態副本輸入方向並推進 0.05 秒，計時增加。這些為離屏事件與程式層測試。

[設定](SAVE-02D/settings.png) · [成功](SAVE-02D/notice-success.png) · [失敗](SAVE-02D/notice-failure.png) · [三欄](SAVE-02D/slots.png) · [年齡驗證讀回](SAVE-02D/3.png) · [D2 讀回](SAVE-02D/AS-W01.png) · [圖鑑](SAVE-02D/archive.png)

三欄與圖鑑使用正式繪製器及隔離的三份歷史檔、五筆預置解鎖。實際解鎖另以 E、J 驗證。探索截圖沿用目前碰撞框顯示設定。

## M. 舊版相容

以 git archive 匯出 cdc409a、e2678e2、ab82f95、9244455 的 Python 程式至隔離副本，共用目前素材。各版從新遊戲保存 Scene 04，另以 cdc409a 完成明天見及水世界後手存。現版六檔均 DATA，正式載入兩幀無寫入，設定仍開、五筆永久紀錄保留。四份普通檔選 A、走裂縫、解 C 出口，至 AS-02 才覆寫。舊結局分別為 chapter_4_a_complete、water_world_end。解析度與欄位缺失另用合成歷史資料測試，見 75～76。

## N. 寫入失敗

test_atomic_faults 分別對 Path.write_text、Path.replace、NamedTemporaryFile、json.dumps、_read_slot 注入磁碟寫入、權限、暫存建立、序列化及驗證例外。每次僅觸發一次，顯示失敗，保留三份 JSON 及三張縮圖的內容與時間，無殘留暫存檔。下一個新事件可成功。沒有降低驗證強度。

## O. D-T01～D-T87 驗收結果

測試以 test/ 下的方法名或 D 節代號標示。補測為本批隔離環境一次性操作，沒有計入 unittest 項數。PASS 的範圍為自動化與離屏驗證。

|編號|結果|項目|測試及實測證據|
|---|---|---|---|
|D-T01|PASS|Git 狀態及 540 項測試基準|A 節 git status 乾淨，基準 537 通過、3 跳過|
|D-T02|PASS|AS-Q01～AS-Q10 完整規格核對|C 表逐條對應行為與測試|
|D-T03|PASS|25 個檢查點定義完整|D 表及 L 監測 25 種 ID，無額外入口|
|D-T04|PASS|AS-01 序章|P 寫入、讀回 choice，第一章三選項完整，選 A，經衣櫃與天花板裂縫進 C|
|D-T05|PASS|AS-02 第一章出口|P 寫入、讀回 space，CH2_CORRIDOR 字幕及 T+0，讀完入口字幕，前往 T+0|
|D-T06|PASS|AS-03 碎片拼合後說明|P 寫入、讀回 password，三槽齊全、年齡驗證未作答，輸入過去 4、現在 7、未來 14，再進 D 門|
|D-T07|PASS|AS-04 Scene 14|P 寫入、讀回 success，第二章已完成，可進第三章，按繼續進第三章|
|D-T08|PASS|AS-05 Scene 16|P 寫入、讀回 space，D1、掌心及倒數，由床進 D3，操作閥門後經裂縫進 D2|
|D-T09|PASS|AS-06 Scene 18|P 寫入、讀回 choice，白門已開、重試快照，選 A，完成數數|
|D-T10|PASS|AS-07 Scene 19|P 寫入、讀回 choice，數數結束、路線未選，先保留此欄，再分別選 A、B、C|
|D-T11|PASS|AS-08 第三章各分支結尾|P 寫入、讀回 success，保留已選 A/B/C，確認路線字母，按繼續|
|D-T12|PASS|AS-A01 Scene 20 A|A 寫入、讀回 memory_doors，全新記憶門，依序看 T−3、T+0、T+7|
|D-T13|PASS|AS-A02 三門聯動|A 寫入、讀回 parkour，第一段起點、尚未操作，開始第一段，通過終點|
|D-T14|PASS|AS-A03 第一段完成|A 寫入、讀回 dialogue，第一錨點後接第二段，讀完生日回憶，跑第二段|
|D-T15|PASS|AS-A04 第二段完成|A 寫入、讀回 dialogue，第二錨點後接第三段，讀完病房回憶，跑第三段|
|D-T16|PASS|AS-A05 第三段完成|A 寫入、讀回 dialogue，第三錨點後接實驗室，讀完書頁回憶，進實驗室至《明天見》|
|D-T17|PASS|AS-B01 Scene 20 B|B 寫入、讀回 space，C4_WARD 全新日常，讀書、用餐、畫畫、寫日記|
|D-T18|PASS|AS-B02 第一次醒來|B 寫入、讀回 day_board，僅 loop 1，活動重設，選蠟、等待，再選木、等待|
|D-T19|PASS|AS-B03 刻痕聯動|B 寫入、讀回 day_board，已驗證、尚無壓印，依書、餐、畫順序壓印|
|D-T20|PASS|AS-B04 正確壓印完成|B 寫入、讀回 dialogue，已解題、白門前首句，讀完白門劇情至《第一天》|
|D-T21|PASS|AS-C01 Scene 21 C|C 寫入、讀回 space，C4_LAB 尚未調查，調查實驗室各點，再看掌心|
|D-T22|PASS|AS-C02 人物合流|C 寫入、讀回 time_link，調查齊全、全新聯動，刻痕、現在、拓印、未來、回覆|
|D-T23|PASS|AS-C03 校準開場|C 寫入、讀回 timing_calibration，已排回覆、校準未開始，排 1、4、6 拍，切藍側步進到確認|
|D-T24|PASS|AS-C04 校準確認|C 寫入、讀回 timing_calibration，已確認、未傳輸，傳輸後執行接收|
|D-T25|PASS|AS-C05 接收對話|C 寫入、讀回 space，C4_LAB 分岔、兩道具齊全，從分岔略過或完成回聲，再進終端|
|D-T26|PASS|AS-C06 Scene 23 C|C 寫入、讀回 coordinates，初次輸入、未提交，先測返回重入，再提交 101 或 000|
|D-T27|PASS|AS-C07 Scene 25 D|C 寫入、讀回 space，C4_ZERO，000 已鎖定、未翻照片，查日記、鏡子、時鐘，翻照片、開門並等靜默結束|
|D-T28|PASS|AS-W01 正式確認過濾器|W 寫入、讀回 space，D2 在範圍內、未上鎖、無結局旗標，演出結束後讀回 D2，操作水箱繼續主線|
|D-T29|PASS|R01 完整連續自動存檔|test_routes R01／明天見／13／0／AS-A05（開／關次數及末點）|
|D-T30|PASS|R02 完整連續自動存檔|test_routes R02／第一天／12／0／AS-B04（開／關次數及末點）|
|D-T31|PASS|R03 完整連續自動存檔|test_routes R03／略過回聲 101／14／0／AS-C06（開／關次數及末點）|
|D-T32|PASS|R04 完整連續自動存檔|test_routes R04／完成回聲 101／14／0／AS-C06（開／關次數及末點）|
|D-T33|PASS|R05 完整連續自動存檔|test_routes R05／略過回聲 000／15／0／AS-C07（開／關次數及末點）|
|D-T34|PASS|R06 完整連續自動存檔|test_routes R06／完成回聲 000／15／0／AS-C07（開／關次數及末點）|
|D-T35|PASS|R07 返回及座標恢復|test_routes R07／返回後完成回聲 101／14／0／AS-C06（開／關次數及末點）|
|D-T36|PASS|全部路線關閉時無自動存檔|test_routes 關閉七輪，均無欄 1 檔案|
|D-T37|PASS|連續檢查點正確覆寫|test_routes 每寫讀回，08、C04、C07 取代前點，water_exit_load_and_archive 驗 W01|
|D-T38|PASS|三欄資料隔離|test_switch_slots_and_settings 六檔僅目標 JSON 改變|
|D-T39|PASS|手動另存及目前欄位更新|test_manual_binding 另存成功綁 3，失敗留 2|
|D-T40|PASS|取消手動存檔不改變欄位|test_three_files_confirm_and_cancel、test_manual_binding 取消不換欄|
|D-T41|PASS|刪除及損毀欄位容錯|test_switch_slots_and_settings 空檔及壞檔不換欄，刪當前解除綁定|
|D-T42|PASS|自動存檔預設關閉|test_defaults_and_old_settings 無檔為關|
|D-T43|PASS|全域設定持久化|test_persistence_and_write_failure、test_main_loop_toggle_load_and_trial 重建設定仍開|
|D-T44|PASS|遊戲途中開關切換|test_switch_slots_and_settings 開啟不補寫，關閉不再更新|
|D-T45|PASS|舊設定與無效設定容錯|test_defaults_and_old_settings 舊檔、非法型別、破損皆關|
|D-T46|PASS|延後請求取消|test_pending_cancellation 取消後重開無補存|
|D-T47|PASS|讀檔不回寫|P、A～W 讀取兩幀無寫入|
|D-T48|PASS|同事件防重複|P、test_attempt_lifetime_and_atomic_failure 重複事件為 duplicate|
|D-T49|PASS|工作階段清理|test_notice_clock_and_session、test_trial_exit_clears_locks 清除跨局狀態|
|D-T50|PASS|合法重新推進可再次保存|P 三路重做 08、test_water_exit_load_and_archive 可重入|
|D-T51|PASS|第一章 GAME_OVER 防護|test_three_failures_permanently_lock_until_new_game、I 節 C 實測保留 01|
|D-T52|PASS|AS-03 年齡驗證失敗重試|P 錯三次讀 03，正解至 14|
|D-T53|PASS|第三章分支選擇及重試|P 重試回 18，19 可重選三線|
|D-T54|PASS|第四章跑酷失敗重試|A、test_fall_and_hazard_retry_keep_prior_checkpoint 失敗保留起點|
|D-T55|PASS|第四章其他謎題重試|B、C、test_only_one_of_all_three_beat_schedules_confirms、I 補測錯拍與無效座標|
|D-T56|PASS|奶龍彩蛋回歸|test_routes wardrobe、test_nailong_notifications 奶龍獎勵保留|
|D-T57|PASS|第一顆彩蛋回歸|test_routes retro、test_retro 復古門返回保留徽章|
|D-T58|PASS|67王彩蛋回歸|test_routes race、test_race_repeat_result_and_exit 完成 67 次|
|D-T59|PASS|水世界 AS-W01 完整流程|W、test_water_exit_load_and_archive、test_water_without_autosave 鎖定與永久解鎖正常|
|D-T60|PASS|籃球彩蛋回歸|test_routes basketball、test_court_champion 三場冠軍離場|
|D-T61|PASS|已取得徽章隨主線存檔保存|test_routes 03、06 從磁碟核對物品及發現清單|
|D-T62|PASS|五個正式結局解鎖|test_routes、test_water_without_autosave、test_water_exit_load_and_archive 五結局雙模式|
|D-T63|PASS|全域永久結局圖鑑保留|test_archive_union、test_ordinary_slot_deletion_and_old_load_keep_ending_archive 五筆跨欄|
|D-T64|PASS|正式結局不自動覆寫|test_routes 最後場景不同於存檔，水世界完成後 W01 原檔相同|
|D-T65|PASS|第零個世界主選單效果|test_once_and_reentry、test_cancel_and_unavailable 選單效果及缺音容錯|
|D-T66|PASS|成功通知內容|test_switch_slots_and_settings 三欄文字正確|
|D-T67|PASS|失敗通知內容|test_atomic_faults 五種例外均提示手存|
|D-T68|PASS|兩秒顯示及消失|test_switch_slots_and_settings、test_atomic_faults 兩種通知四個時間點|
|D-T69|PASS|通知不阻擋操作|test_notice_clock_and_session、L 補測按鍵、移動、倒數與計時，W 演出可推進|
|D-T70|PASS|通知不播放音效|L 同步區間監測 25 點，test_notice_clock_and_session 繪製無音效|
|D-T71|PASS|通知與 HUD 相容|P、A～W 離屏畫面及 test_notice_clock_and_session 頂欄、設定、側欄矩形檢查|
|D-T72|PASS|通知生命週期及工作階段清理|test_notice_clock_and_session、W、P 離場、試玩、Demo 及讀取清除|
|D-T73|PASS|舊版存檔相容|M 六份實際歷史檔及 test_legacy_slot_one_reuses_migration_and_never_supersedes_a_new_save|
|D-T74|PASS|舊水世界結局存檔相容|M 舊 water_world_end 正常恢復，test_water_ending_manual_save 保留手存|
|D-T75|PASS|舊解析度座標換算|test_legacy_files、test_two_resaves_without_drift 四種舊尺寸及缺尺寸欄位|
|D-T76|PASS|連續存讀檔無座標偏移|test_two_resaves_without_drift、test_room_navigation_after_conversion 連存兩輪及導航正常|
|D-T77|PASS|寫入失敗保留原有效存檔|test_atomic_faults 原檔仍為 DATA，無暫存殘留|
|D-T78|PASS|Demo 隔離|test_demo_blocks_every_preset、test_guards、test_demo_hidden_items_and_interactions 無正式寫入|
|D-T79|PASS|GM/F8 隔離|test_gm_presets_and_chapter_end_autosave_guard、test_main_loop_toggle_load_and_trial、D2 試玩補測|
|D-T80|PASS|即時彩蛋存檔防護|test_guards、test_focus_and_transfer、W 即時鎖期間阻擋|
|D-T81|PASS|全部正式音訊回歸|test_catalog_and_play_all、test_real_decode_and_unicode、test_loaded_d1 共 22＋73＋5|
|D-T82|PASS|音量及設定持久化|test_persistence_and_write_failure、test_focus_and_volume 保留音量及靜音|
|D-T83|PASS|固定視窗|test_fixed_window.test_game_home、test_slot_audio_and_external_resize 固定 800×600|
|D-T84|PASS|三欄存檔及 12 種 UI|test_layout_all_modes、test_rooms_endings_and_variants 三欄、12 模式、23 空間及 5 結局|
|D-T85|PASS|完整自動化回歸|P 節獨立副本 544 項無失敗或錯誤|
|D-T86|PASS|正式資料安全|U 節兩份清單逐行一致|
|D-T87|PASS|Git diff 完整性|T 節 git diff --check 及新增檔核對|

## P. 完整回歸

基準與最終分別複製到不同的暫存專案，排除 .git、saves、save.json、.venv、__pycache__。各輪 HOME、USERPROFILE、APPDATA、LOCALAPPDATA、TEMP、TMP 指向各自隔離資料夾。於副本執行以下命令。

```powershell
$env:SDL_VIDEODRIVER = "dummy"
$env:SDL_AUDIODRIVER = "dummy"
python -X utf8 -m unittest discover -s test -p "test_*.py" -v
```

|執行|總數|通過|失敗|錯誤|跳過|秒|
|---|---:|---:|---:|---:|---:|---:|
|基準|540|537|0|0|3|171.970|
|最終|544|541|0|0|3|210.907|

僅 test_keyboard、test_mouse、test_wasd 原有互動測試跳過。新增四個測試的方法名為 test_routes、test_atomic_faults、test_switch_slots_and_settings、test_water_without_autosave。執行副本與工作區測試檔 SHA-256 相同。

## Q. 發現及修復

未重現須修復的遊戲回歸。沒有修改正式程式、既有斷言或跳過條件。正常單欄覆寫符合規格。

## R. 集中人工驗收

見 [精簡及完整路線](SAVE-02-MANUAL.md)。所有 Windows 實機項目為 MANUAL。

## S. 限制與 BLOCKED

SDL dummy 無法驗證實際喇叭、視窗管理器及人眼閱讀效果。硬體輸入、原生視窗、實際 BGM 銜接及通知遮擋感受待人工。連續路線採正式控制器與測試驅動，非真人逐步操作。主選單數數語音、zero_door_count、zero_handle 因缺素材維持 BLOCKED。既有 icon_gm.png 缺圖提示仍在，未加入替代檔。

## T. Git diff 摘要

新增 test/test_autosave_final.py、docs/SAVE-02D.md、docs/SAVE-02-MANUAL.md 及 docs/SAVE-02D/ 七張 PNG。均為未追蹤的新檔，未被忽略。git diff --stat 無既有檔案修改，git diff --check 通過，另檢查新文字檔行尾及圖檔。未暫存、提交、推送或修改歷史。

## U. 正式資料安全

重新掃描 assets、managers/data、data、ui_photo、archive 和 LOCALAPPDATA/CountTo100。測試前後各 619 檔，完整路徑、大小、UTC 修改時間 ticks、SHA-256 全部一致。正式存檔未新增，managers/data/save.json 仍不存在，永久結局、使用者設定、布局、圖片及 100 個 MP3 無變動。暫存驗證目錄為 %TEMP%/save02d_9244455，含 before.csv、after2.csv、base/log、final/log，不屬於專案交付檔。
