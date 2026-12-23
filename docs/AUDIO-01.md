# AUDIO-01 音訊整合與驗收

**22 首指定 BGM 全部找到、解碼並接入。** 新增 13 項自動化測試。音訊裝置使用 SDL dummy，尚待真人試聽。

## A. 開發前狀態與基準

```text
git status --short --branch
## test_main...origin/test_main
git branch --show-current
test_main
git rev-parse HEAD
1a189e7d59bbf73f8778f056deaf459645a6314d
git log -5 --oneline
1a189e7 彩蛋自動化檢測測試檔
c304f52 新增結局圖鑑內容及更改對話框字體大小
ad18afb 三場籃球小遊戲彩蛋實作
82f43f4 瘋狂水世界結局程式實作
b77658e 初次實作67王彩蛋
git diff --stat
git diff --cached --stat
```

兩個 diff 均無輸出。本機比指定的 c304f5268067611a1139f867e3b98c8792cfd7ed 多一筆彩蛋測試提交，保留原版本。Python 3.14.7、pygame-ce 2.5.8、SDL 2.32.10。基準執行 456 項，452 通過、1 失敗、0 錯誤、3 跳過。

## B. GitHub 正式音訊盤點

掃描全庫副檔名及中英文關鍵字。test_main 僅有兩個音訊目錄占位檔及兩張音效圖示。核對 GitHub main 與本機 origin/main 均為 7771884d1e0943b367a4ce2d6ca84fe04e89eeb1，從該提交逐檔讀取原始 blob，保留原始路徑和位元組。未引入 main 的其他程式碼。

[100 筆逐檔清單](AUDIO-01-assets.md) 共 19,954,689 bytes，包含 22 首 BGM、75 個一般音效和 3 個暫列環境音的 SFX。全數通過 Sound 解碼、非零長度和 Git 物件比對。原始 MP3 名稱及路徑是英文，另在隔離目錄以「音樂/選單.mp3」測試中文路徑。

## C. 22 首正式 BGM

|ID|專案相對路徑|Bytes|播放|
|---|---|---:|---|
|`BGM_01_title`|`assets/sounds/00-shared/BGM_01_title.mp3`|988681|循環|
|`BGM_02_ch1_ward`|`assets/sounds/01-chapter-one/BGM_02_ch1_ward.mp3`|1081468|循環|
|`BGM_03_ch2_corridor`|`assets/sounds/02-chapter-two/BGM_03_ch2_corridor.mp3`|910941|循環|
|`BGM_04_ch2_past`|`assets/sounds/00-shared/BGM_04_ch2_past.mp3`|887744|循環|
|`BGM_05_ch2_present`|`assets/sounds/00-shared/BGM_05_ch2_present.mp3`|844485|循環|
|`BGM_06_ch2_future`|`assets/sounds/00-shared/BGM_06_ch2_future.mp3`|1065168|循環|
|`BGM_07_ch3_bridge`|`assets/sounds/03-chapter-three/BGM_07_ch3_bridge.mp3`|669569|循環|
|`BGM_08_ch3_split`|`assets/sounds/03-chapter-three/BGM_08_ch3_split.mp3`|855143|循環|
|`BGM_09_ch3_count`|`assets/sounds/03-chapter-three/BGM_09_ch3_count.mp3`|810004|循環|
|`BGM_10_c4_lab`|`assets/sounds/04-chapter-four/BGM_10_c4_lab.mp3`|834454|循環|
|`BGM_11_c4_day`|`assets/sounds/04-chapter-four/BGM_11_c4_day.mp3`|626310|循環|
|`BGM_12_c4_echo_run`|`assets/sounds/04-chapter-four/BGM_12_c4_echo_run.mp3`|824423|循環|
|`BGM_13_c4_return`|`assets/sounds/04-chapter-four/BGM_13_c4_return.mp3`|910941|循環|
|`BGM_14_c4_zero_room`|`assets/sounds/04-chapter-four/BGM_14_c4_zero_room.mp3`|756714|循環|
|`BGM_15_end_tomorrow`|`assets/sounds/04-chapter-four/BGM_15_end_tomorrow.mp3`|684616|一次|
|`BGM_16_end_first_day`|`assets/sounds/04-chapter-four/BGM_16_end_first_day.mp3`|776776|一次|
|`BGM_17_end_101`|`assets/sounds/04-chapter-four/BGM_17_end_101.mp3`|964230|一次|
|`BGM_18_end_world_zero`|`assets/sounds/04-chapter-four/BGM_18_end_world_zero.mp3`|846366|一次|
|`BGM_19_egg_retro`|`assets/sounds/02-chapter-two/BGM_19_egg_retro.mp3`|613145|循環|
|`BGM_20_egg_67_race`|`assets/sounds/03-chapter-three/BGM_20_egg_67_race.mp3`|361742|循環|
|`BGM_21_egg_water`|`assets/sounds/03-chapter-three/BGM_21_egg_water.mp3`|641357|循環|
|`BGM_22_egg_basketball`|`assets/sounds/02-chapter-two/BGM_22_egg_basketball.mp3`|961723|循環|

## D. 缺失、LFS 與解碼失敗

指定 BGM 缺失 0，100 份原始檔中 LFS 指標 0、解碼失敗 0、同名或相同內容 0。沒有找到獨立語音檔。非 BGM 未提供完整預期 ID 清單，僅能確認庫內現有檔案。

## E. 檔案變更

- 修改 `game_home.py` 和 `controllers/settings_controller.py`。
- 新增 `managers/audio_manager.py`、`managers/audio_routes.py`、`data/audio.json`、`test/test_audio_manager.py`。
- 新增 `assets/sounds/` 下五個正式目錄及 100 個 MP3，另附本報告和逐檔清單。

## F. AudioManager 與資料流

主迴圈在處理輸入後、flip 前讀取共用音量、畫面來源、GameManager、籃球 match 與 67 王 race，依序同步目標、焦點及 dt。路徑由模組所在專案根目錄解析。注入 mixer 可檢查實際命令。music 單串流播放 BGM，Sound 按需快取。通道 0 留給語音，1～3 留給環境音，4～7 供短音效使用。場景切換清理通道，離開時停止並卸載。裝置初始化失敗會停用播放，單檔失敗記錄一次並略過該 ID。

## G. 網站與 Pygame 對應

依附件提供的網站 ID 或流程名稱整理，未提供網站 ID 的欄位使用流程名稱。

|網站場景或房間|實際 Pygame 節點或條件|BGM ID|
|---|---|---|
|主選單|UI_MENU、UI_GM_SKIP、來自主選單的圖鑑|`BGM_01_title`|
|新遊戲、第一章病房|intro、第一章探索與 chapter_1_end|`BGM_02_ch1_ward`|
|CH2_CORRIDOR|CH2_CORRIDOR、scene_09_corridor、scene_13_anchor_terminal、scene_14、chapter_2_end、demo_end|`BGM_03_ch2_corridor`|
|T3 / E2_PAST|T3、E2_PAST|`BGM_04_ch2_past`|
|T0 / E2_NOW|T0（含奶龍）、E2_NOW|`BGM_05_ch2_present`|
|T7 / E2_FUTURE|T7、E2_FUTURE|`BGM_06_ch2_future`|
|c3_bridge|scene_15|`BGM_07_ch3_bridge`|
|D1 / D2 / D3、第三章一般流程|scene_16、exploration + D1/D2/D3、chapter_3_front_room_pending、scene_17 系列、scene_18 / choice / a / b、chapter_3_end|`BGM_08_ch3_split`|
|第三章數數與最終選擇|COUNTING、chapter_3_count / pending、scene_19、scene_19_choice、scene_19_a/b/c|`BGM_09_ch3_count`|
|第四章實驗室與一般流程|C4_LAB、scene_22_c、chapter_4_c_crossroads、A/C 一般節點（含 scene_22_a）、訊號校準、座標與 scene_24_c|`BGM_10_c4_lab`|
|B 線日常|C4_WARD、scene_20_b、scene_21_b、scene_21_b_board、活動與重置、scene_22_b|`BGM_11_c4_day`|
|回聲跑酷|PARKOUR、chapter_4_a_run_pending、chapter_4_a_run、scene_21_a_echo_birthday/hospital/page|`BGM_12_c4_echo_run`|
|回聲返回|chapter_4_c_echo_explore、E2_HALL、E3_WARD、E3_MACHINE、E3_HALL、E4_LAB、echo_enter/third/recording/fourth/home|`BGM_13_c4_return`|
|C4_ZERO|C4_ZERO、scene_24_d、scene_25_d、scene_26_d、scene_26_d_photo、scene_27_d、chapter_4_d_silence|`BGM_14_c4_zero_room`|
|tomorrow《明天見》|good_end_01 → chapter_4_a_complete|`BGM_15_end_tomorrow`|
|first_day《第一天》|normal_end_first_day → chapter_4_b_complete|`BGM_16_end_first_day`|
|one_hundred_one《一百零一》|true_end_01 → chapter_4_c_complete|`BGM_17_end_101`|
|world_zero《第零個世界》|hidden_end_01 → chapter_4_d_complete|`BGM_18_end_world_zero`|
|CH2_RETRO / CH2_RETRO_CREDITS|CH2_RETRO、CH2_RETRO_CREDITS|`BGM_19_egg_retro`|
|67 王挑戰|interaction_controller.race 存在，涵蓋 intro、rules、countdown、race、result|`BGM_20_egg_67_race`|
|瘋狂水世界|c3_water_ending → water_world_end|`BGM_21_egg_water`|
|籃球挑戰|interaction_controller.basketball.match 存在，包含登場至結果|`BGM_22_egg_basketball`|
|BAD END 01《數完了》|scene_18_c、chapter_3_bad_end_pending|靜音|
|Game Over|GAME_OVER|靜音|

主選單和圖鑑來源優先。Demo 限定第二章。一般遊戲先排除失敗，再檢查獨立挑戰、水世界、結局、特殊狀態及空間。第三章 D1～D3 可在 chapter = 2 時選到 08。回聲時間房優先於共用回聲場景。

## H. 播放與切換

使用 dt 線性調整增益，完整淡出、淡入各 300 ms。淡出期間只保留最新目標，折返同曲則回升音量。設定、背包、圖鑑、普通互動、縮放和同曲換房保留播放進度。15～18 在結局演出節點播放一次，卡片沿用同一 ID，播畢保持安靜。其餘循環，包含水世界。無額外主迴圈或阻塞等待。

## I. 音量、靜音與保存

沿用原有滑桿及兩個按鈕，預設 50，範圍 0～100。總音量 50 時音樂、環境、音效和語音分別為 0.18、0.135、0.29、0.12。靜音令輸出歸零，保留上次非零值，主選單實測 75 → 0 → 75。拖曳即時生效，放開時保存。設定獨立存在 `%LOCALAPPDATA%/CountTo100/audio.json`，同目錄暫存檔替換並保留未知欄位。存檔槽與永久結局資料未加入音量。

## J. 焦點與恢復

失焦或最小化暫停音樂和環境音，丟棄短音效。重新聚焦且視窗已恢復才續播。若失焦期間換場，先停止舊曲。已驗證模擬後端的 pause/unpause、換場及正式入口最小化與還原事件。

## K. GM、F8、Demo 與讀檔

以正式 game_home.py 的事件來源注入離屏測試，驗證主選單實際串流、無裝置啟動、F8、跳關、Demo、圖鑑與返回。另逐一套用 148 個 DEV_PRESETS，每點取兩幀後的目標曲，涵蓋 02～22。快速切換驗證的是目標 ID，未等待每首播完。兩槽實測讀回 T0 和 T7，音量保持 75。未改存檔、自動存檔、Demo 或試玩限制。

## L. A-T01～A-T50

PASS 限於列出的程式與離屏驗證。素材使用正式檔案解碼，時序和通道另用可注入後端檢查。四種尺寸以正式設定畫面繪製滑桿，檢查邊界、點擊命中及拖曳數值。

|項目|結果|驗證內容|
|---|---|---|
|A-T01|PASS|正式素材清單與 Git 內容比對|
|A-T02|PASS|100 個 MP3 實際解碼|
|A-T03|PASS|中文目錄及檔名實測|
|A-T04|PASS|SDL dummy mixer 初始化與 music 播放|
|A-T05|PASS|模擬裝置失敗後正式入口仍可進入主線和像素房|
|A-T06|PASS|主選單|
|A-T07|PASS|序章與第一章|
|A-T08|PASS|白色通道|
|A-T09|PASS|T0 現在|
|A-T10|PASS|T7 未來|
|A-T11|PASS|T3 過去|
|A-T12|PASS|第三章過場、探索|
|A-T13|PASS|數數及最終選擇|
|A-T14|PASS|BAD END 01 靜音|
|A-T15|PASS|第四章實驗室|
|A-T16|PASS|B 線日常|
|A-T17|PASS|跑酷與檢查點|
|A-T18|PASS|回聲返回|
|A-T19|PASS|E2 三時間房|
|A-T20|PASS|第零個世界病房|
|A-T21|PASS|四結局各播放一次|
|A-T22|PASS|演出至卡片不重啟|
|A-T23|PASS|像素房與署名房|
|A-T24|PASS|67 王|
|A-T25|PASS|水世界循環|
|A-T26|PASS|籃球挑戰|
|A-T27|PASS|奶龍沿用 T0|
|A-T28|PASS|離開挑戰後恢復房間曲|
|A-T29|PASS|300 ms 淡出及淡入|
|A-T30|PASS|同曲去重|
|A-T31|PASS|設定、圖鑑與普通彈窗維持選曲|
|A-T32|PASS|快速切換僅啟動最新目標|
|A-T33|PASS|總音量即時更新|
|A-T34|PASS|總音量 0、50、100|
|A-T35|PASS|四類基礎比例|
|A-T36|PASS|靜音恢復 75|
|A-T37|PASS|設定重建後讀回音量與靜音|
|A-T38|PASS|兩個存檔槽共用音量|
|A-T39|PASS|失焦、最小化|
|A-T40|PASS|同曲續播與失焦期間換場|
|A-T41|PASS|讀檔後 T0、T7 選曲|
|A-T42|PASS|GM／F8 切換及隔離|
|A-T43|PASS|Demo 選曲及隔離|
|A-T44|PASS|遺失、LFS 指標及解碼錯誤容錯|
|A-T45|PASS|一次性曲目播畢保持安靜|
|A-T46|PASS|640×480 滑桿|
|A-T47|PASS|800×600 滑桿|
|A-T48|PASS|1024×768 滑桿|
|A-T49|PASS|1200×900 滑桿|
|A-T50|FAIL|完整回歸仍有基準的 67 王規則文案失敗|

## M. 完整測試前後比較

以不同專案副本執行，排除 .git、快取與 saves，隔離 LOCALAPPDATA、APPDATA、USERPROFILE、HOME、TEMP、TMP。使用相同指令。

```powershell
$env:SDL_VIDEODRIVER = "dummy"
$env:SDL_AUDIODRIVER = "dummy"
python -X utf8 -m unittest discover -s test -p "test_*.py" -v
```

|測試|總數|通過|失敗|錯誤|跳過|
|---|---:|---:|---:|---:|---:|
|開發前|456|452|1|0|3|
|開發後|469|465|1|0|3|
|新增音訊測試|13|13|0|0|0|

兩輪皆為 test_sixty_seven.CornerTests.test_frames_rules_and_save_guard 失敗。test/test_sixty_seven.py 第 299 行要求「電腦 15 秒完成，按錯不計次，每次加罰 0.67 秒。」畫面僅有「按錯不計次，每次加罰 0.67 秒。」保留原介面、規則及斷言。跳過的 test_keyboard、test_mouse、test_wasd 均為既有互動式測試，無新增跳過。

## N. 主線和彩蛋回歸

R01 明天見、R02 第一天、R03 略過回聲進入 101、R04 完成回聲進入 101、R05 略過回聲進入 000、R06 完成回聲進入 000、R07 返回及還原座標，在原主線與彩蛋整合版本均通過。奶龍、像素房、水世界、籃球通過。67 王音樂、進出及整合路線通過，獨立規則文案測試失敗。存讀檔、GM、Demo 沒有新增失敗。

## O. 人工試聽

- 用實體音訊裝置確認主選單、各章、回聲時間房、五個彩蛋的音量及循環接點。
- 從四個結局演出進入卡片，聽到曲終後確認保持安靜。水世界應持續循環。
- 快速跳關、Alt+Tab、最小化、切換圖鑑與靜音後恢復，確認淡入淡出、續播及無爆音。

## P. 規格差異與待辦

依附件描述建立對應，未取得網站 audio.js 本文。room_tone、ventilator、water_ocean 依命名暫列環境音，未接事件。語音僅保留 API。未進行 AUDIO-02／03。實體裝置與真人聽感尚未驗證。測試另有既有 icon_gm.png 找不到的提示，未更動圖片。

## Q. Git diff

`git diff --stat` 兩個既有檔案合計新增 77 行、刪除 8 行。未追蹤的 106 個新檔另計，含 100 個 MP3、4 個程式及設定測試檔、2 份 Markdown。`git diff --check` 通過，Git 提示工作區 LF 後續可能轉為 CRLF。暫存區無變更，未提交。

## R. 正式資料安全

開發前後比對原有 524 筆檔案的路徑、大小、UTC 修改時間及 SHA-256，差異 0。新增的 100 個 MP3 與 data/audio.json 另計。正式 managers/data/saves 無槽位檔，舊版 managers/data/save.json 不存在。CountTo100 內原有的 endings.json 維持 26 bytes，未建立正式使用者 audio.json。清單和測試紀錄保留在本機暫存目錄 `%TEMP%/audio01_1a189e7_1218`，未將私人路徑清單加入專案。
