# QA-008 終端機與時間資料盤點

盤點目前 Pygame 的劇情、物件資料、HUD、機關及選單。對話行次從 1 起算。

- 03:46／0346 對應回聲之廊提早一分鐘的白廊校準讀數。
- 03:47／0347 對應第二章門框及膠囊，也出現在實驗室、零世界入院紀錄與隱藏結局後的主選單。
- 03:48 出現在 TRUE END 的時鐘推進後。T+7 黎琛對 03:47 的解讀仍以問句呈現。
- 待確認「共時性座標」「世界座標」「校準座標」及「原始錨點」是否統一用語，並核對偏離率與終止條件的措辭。此次盤點保留原台詞、數值和密碼。

## 劇情逐則對照

| 場景 | 現有文字 | 時間或數值 | 來源檔案 | 劇情用途 | 是否疑似不一致 |
|---|---|---|---|---|---|
| scene_23_c #3 | 終端機：藥劑樣本雙向傳輸完成。等待原始錨點解除。 | — | data/dialogue.json | 主控制台最終座標及解除終止條件 | 無 |
| scene_23_c #4 | 終端機：當前計數：99。 | 99 | data/dialogue.json | 主控制台最終座標及解除終止條件 | 無 |
| scene_24_c #2 | 終端機：終止條件已解除。世界線偏離率：0。 | 0 | data/dialogue.json | 主控制台最終座標及解除終止條件 | 用語待確認 |
| scene_24_c #3 | 終端機：共時性座標鎖定成功。 | — | data/dialogue.json | 主控制台最終座標及解除終止條件 | 用語待確認 |
| true_end_01 #1 | 黎琛回到原始實驗室。／時鐘 03:47 | 03:47 | data/dialogue.json | 原始實驗室的時鐘恢復前進 | 無 |
| true_end_01 #2 | 實驗室的時鐘往前跳了一格。／時鐘 03:48 | 03:48 | data/dialogue.json | 原始實驗室的時鐘恢復前進 | 無 |
| true_end_01 #3 | 黎工程師！請回答！／時鐘 03:48 | 03:48 | data/dialogue.json | 原始實驗室的時鐘恢復前進 | 無 |
| true_end_01 #4 | 我在。實驗結束了。請醫療組來取樣本。／時鐘 03:48 | 03:48 | data/dialogue.json | 原始實驗室的時鐘恢復前進 | 無 |
| scene_24_d #2 | 終端機：偵測到未登錄座標。世界編號：0。 | 0 | data/dialogue.json | 世界零及觀測者辨識 | 無 |
| scene_24_d #3 | 終端機：觀測者身分：無法確認。原始世界：無法確認。 | — | data/dialogue.json | 世界零及觀測者辨識 | 無 |
| scene_25_d #6 | 入院原因：實驗事故　入院時間：03:47 | 03:47 | data/dialogue.json | 世界零及觀測者辨識 | 無 |
| hidden_end_01 #1 | 終端機：第一次觀測，開始。 | — | data/dialogue.json | 世界零及觀測者辨識 | 無 |
| echo_enter #2 | 回信把這扇門接到了更早的錨點。門後是我們走過的白廊，但有些東西已經換了位置。 | — | data/dialogue.json | 回聲門的較早錨點及轉場 | 無 |
| echo_enter #3 | 終端機：錨點重播。時間標記 03:46。 | 03:46 | data/dialogue.json | 回聲門的較早錨點及轉場 | 無 |
| echo_third #1 | 終端機：第二章錨點已對齊。重新載入空間 D。 | — | data/dialogue.json | 回聲門的較早錨點及轉場 | 無 |
| scene_22_c_transfer #1 | 終端機：雙向校準完成。正在傳送藥劑樣本與實驗資料。 | — | data/dialogue.json | 實驗事故、三時點及雙向校準 | 無 |
| scene_22_c_transfer #2 | 兩端樣本匣同時點亮。兩條世界線停止互相拉扯，只剩最初的錨點還連在一起。 | — | data/dialogue.json | 實驗事故、三時點及雙向校準 | 無 |
| scene_22_c_time_reply #1 | T+7 的黎琛在三角旁按下兩個小點。控制台記下這張回信，訊號卻還到不了現在。 | T+7 | data/dialogue.json | 實驗事故、三時點及雙向校準 | 無 |
| scene_20_c #2 | 緊急照明亮起。黎琛倒在控制台下，牆上的時鐘停在 03:47。 | 03:47 | data/dialogue.json | 實驗事故、三時點及雙向校準 | 無 |
| scene_20_c #3 | 終端機：共時性座標鎖定失敗。 | — | data/dialogue.json | 實驗事故、三時點及雙向校準 | 用語待確認 |
| scene_22_c_merge #8 | 黎琛認出自己先前留下的 03:47 刻痕。三個時點能沿著同一個錨點接起來。 | 03:47 | data/dialogue.json | 實驗事故、三時點及雙向校準 | 無 |
| scene_21_b_link #2 | 新痕疊在一個更淺的舊三角上。終端閃過 T−3 的生日窗台，四歲的黎念手邊有一截折成三角的彩帶。 | T−3 | data/dialogue.json | 留記號、病房迴圈及收斂 | 無 |
| scene_21_b_link #3 | 回到 T+0 的病房，兩道刻痕都還在。 | T+0 | data/dialogue.json | 留記號、病房迴圈及收斂 | 無 |
| scene_22_b #3 | 玻璃又映出 T+7 的日記。第六頁夾著一張三角拓印。病房的日曆仍停在今天，黎念也仍是七歲。 | T+7 | data/dialogue.json | 留記號、病房迴圈及收斂 | 無 |
| scene_22_b #4 | 終端機：空間 D 收斂率：0%。錨點已重新建立。 | 0% | data/dialogue.json | 留記號、病房迴圈及收斂 | 無 |
| scene_22_b #5 | 終端機：當前觀測者：黎琛。剩餘迴圈次數：∞。 | ∞ | data/dialogue.json | 留記號、病房迴圈及收斂 | 無 |
| intro #4 | 終端機：共時性座標鎖定失敗——世界線偏離率：∞ | ∞ | data/dialogue.json | 初次鎖定失敗 | 用語待確認 |
| scene_09_terminal #1 | 終端機：歡迎回來，黎琛。 | — | data/dialogue.json | 白色通道通行規則 | 無 |
| scene_09_terminal #2 | 終端機：你正站在時間的交叉口。三個時間，三枚錨點。 | — | data/dialogue.json | 白色通道通行規則 | 無 |
| scene_09_terminal #3 | 終端機：① 物品只能帶往未來。帶回過去的東西，會化為灰燼。 | — | data/dialogue.json | 白色通道通行規則 | 無 |
| scene_09_terminal #4 | 終端機：② 刻痕不會消失。它會一路留到未來。 | — | data/dialogue.json | 白色通道通行規則 | 無 |
| scene_09_terminal #5 | 終端機：③ 你自己，不受限制。 | — | data/dialogue.json | 白色通道通行規則 | 無 |
| scene_09_terminal #6 | 終端機：目前可進入：T+0。 | T+0 | data/dialogue.json | 白色通道通行規則 | 無 |
| scene_10_fragment #3 | 終端機：T+0 已確認。T+7 解鎖。 | T+0、T+7 | data/dialogue.json | 第二章線索、解鎖及錨點驗證 | 無 |
| scene_11_rubbing #3 | 03:47。她出生的時間？還是我按下啟動鍵的時間？ | 03:47 | data/dialogue.json | 第二章線索、解鎖及錨點驗證 | 角色提出疑問 |
| scene_11_rubbing #4 | 終端機：注意：個人身上的記錄，不受物品規則限制。 | — | data/dialogue.json | 第二章線索、解鎖及錨點驗證 | 無 |
| scene_11_fragment #2 | 終端機：T+7 已確認。T-3 解鎖。 | T+7、T-3 | data/dialogue.json | 第二章線索、解鎖及錨點驗證 | 無 |
| scene_12_warning #1 | 終端機：進入過去前，請注意：未來的物品將化為灰燼。 | — | data/dialogue.json | 第二章線索、解鎖及錨點驗證 | 無 |
| scene_12_carving #2 | 03:47。 | 03:47 | data/dialogue.json | 第二章線索、解鎖及錨點驗證 | 無 |
| scene_13_terminal #1 | 終端機：錨點驗證：請輸入她在三個時間的年紀。 | — | data/dialogue.json | 第二章線索、解鎖及錨點驗證 | 無 |
| scene_13_success #1 | 終端機：錨點驗證通過。 | — | data/dialogue.json | 第二章線索、解鎖及錨點驗證 | 無 |
| scene_13_success #2 | 終端機：警告：偵測到時間迴圈。 | — | data/dialogue.json | 第二章線索、解鎖及錨點驗證 | 無 |
| scene_13_success #3 | 終端機：迴圈起點：不存在。 | — | data/dialogue.json | 第二章線索、解鎖及錨點驗證 | 無 |
| scene_14 #2 | 錨點：已鎖定 | — | data/dialogue.json | 第二章線索、解鎖及錨點驗證 | 無 |
| scene_19_a #2 | 黎琛的輪廓慢慢變白。他的手從黎念的手中穿了過去。／收斂率 100% · 錨點已鎖定 | 100% | data/dialogue.json | 共同數數後的分支結算 | 無 |
| scene_19_c #3 | 共時性座標鎖定失敗。／共時性座標鎖定失敗 · 世界線偏離率 ∞ | ∞ | data/dialogue.json | 共同數數後的分支結算 | 用語待確認 |
| scene_19_c #5 | 監測儀響了一聲。三個人隨著白光墜進 03:47。 | 03:47 | data/dialogue.json | 共同數數後的分支結算 | 無 |
| scene_20_a #8 | 終端機：空間 D 收斂完成。外來觀測者已移除。 | — | data/dialogue.json | 記憶門、跑酷錨點及返回 | 無 |
| scene_20_a #9 | 終端機：原始世界線仍可定位。 | — | data/dialogue.json | 記憶門、跑酷錨點及返回 | 無 |
| scene_20_a #10 | 三扇門出現，分別標示 T-3、T+0、T+7。 | T-3、T+0、T+7 | data/dialogue.json | 記憶門、跑酷錨點及返回 | 無 |
| scene_21_a_link #6 | 最遠處有實驗室的門，門上的時鐘停在 03:47。 | 03:47 | data/dialogue.json | 記憶門、跑酷錨點及返回 | 無 |
| scene_21_a_link #8 | 終端機：正在辨識原始世界。請通過三處錨點。 | — | data/dialogue.json | 記憶門、跑酷錨點及返回 | 無 |
| scene_21_a_echo_birthday #1 | 窗台的生日彩帶動了一下。第一處錨點在黎琛腳下亮起。 | — | data/dialogue.json | 記憶門、跑酷錨點及返回 | 無 |
| scene_21_a_echo_page #2 | 三處錨點留在腳下，身後的長廊沉入水裡。門上先亮起 307，接著浮出掌心的 7。時鐘還是 03:47。 | 307、7、03:47 | data/dialogue.json | 記憶門、跑酷錨點及返回 | 無 |
| scene_21_a_echo_page #4 | 終端機：原始世界線已確認。藥劑樣本傳輸完成。 | — | data/dialogue.json | 記憶門、跑酷錨點及返回 | 無 |
| scene_21_a_echo_page #5 | 終端機：返回後將永久失去跨世界觀測能力。 | — | data/dialogue.json | 記憶門、跑酷錨點及返回 | 無 |
| scene_22_a #1 | 黎琛返回深層實驗室。時間 03:47。 | 03:47 | data/dialogue.json | 記憶門、跑酷錨點及返回 | 無 |

## HUD、機關、道具與選單

| 場景 | 現有文字 | 時間或數值 | 來源檔案 | 劇情用途 | 是否疑似不一致 |
|---|---|---|---|---|---|
| 第二章白色通道、三間病房及 GM | 時間終端機、T-3 過去、T+0 現在、T+7 未來 | T-3、T+0、T+7 | data/ui_layout.json、data/objects.json、ui/game_ui.py、managers/story_manager.py | HUD、門牌及入房順序 | 分隔符與減號格式有差異 |
| 第二章拓印與膠囊 | 門框刻痕、paper_0347.png、鐵盒四位輸入 | 03:47／0347 | data/objects.json、data/puzzles.json | 將 03:47 轉成膠囊密碼 | 無 |
| 第二章白色通道錨點 | 錨點驗證通過／失敗、過去／現在／未來的年紀 | 4／7／14 | data/puzzles.json、data/dialogue.json | 三槽與三時點年齡驗證 | 與回聲門四位錨點用途不同 |
| 第三章日常狀態 | 錨點不穩定、共同數數坍縮剩餘 | 85／15 起始，推進到 99 | data/levels.json、ui/game_ui.py、mechanisms/chapter3/counting_game.py | 顯示坍縮狀態、計數與分歧 | 無 |
| Scene21-A 三扇門 | 過去／現在／未來；門上的時鐘停在 03:47 | T-3、T+0、T+7、03:47 | mechanisms/chapter4/memory_doors.py、ui/game_ui.py、data/dialogue.json | 固定記憶及三段跑酷 | 無 |
| Scene21-B 病房 | 日曆停在同一天 | 第一天循環 | data/ui_layout.json、ui/game_ui.py、mechanisms/chapter4/day_cycle.py | 蠟、木記號跨日實驗 | 無 |
| 深層實驗室控制台 | T-3 過去生日窗台、T+0 現在三〇七病房、T+7 未來日記第六頁 | T-3、T+0、T+7 | ui/time_link_ui.py、mechanisms/chapter4/time_link.py | 刻痕、拓印、回信及回到現在 | 無 |
| 雙向校準 | 兩端相差兩拍；樣本傳輸需校準 | 八拍、相差兩拍、0.6 秒／拍 | mechanisms/chapter4/timing_calibration.py、data/dialogue.json | 訊號對齊及樣本傳輸 | 拍數獨立於時鐘 |
| 回聲門入口／E2_HALL | 時鐘顯示 03:46、偏移的白廊・03:46 | 03:46 | story/echo_story.py、data/ui_layout.json | 早一分鐘的回聲支線 | 無 |
| 回聲三扇門及 E2 錨點 | 夕陽門、晨光門、夜色門；03:46 的校準紀錄；白廊的校準座標為 0346 | T-3、T+0、T+7、0346 | data/objects.json、ui/game_ui.py、story/echo_story.py、mechanisms/chapter4/echo_branch.py | 三時點拼出四位校準讀數 | 「校準座標」用語待確認 |
| 回聲第三章白門 | 倒數停在九十七 | 97 | story/echo_story.py、mechanisms/chapter4/echo_branch.py | 呼吸器讀數解鎖白門 | 無 |
| 回聲第四章實驗室 | 折返・03:46；確認 03:46 | 03:46 | data/ui_layout.json、data/objects.json、story/echo_story.py | 確認早一分鐘後取第六頁 | 無 |
| 深層實驗室最後紀錄 | 第一次觀測之前；迴圈起點：不存在；座標空白 | — | data/objects.json | 為最終座標選擇提供線索 | 與第二章同一舊讀數 |
| Scene23-C 最終輸入 | 當前計數：99；請輸入下一個世界座標；確認座標 | 預設 099，有效 101／000 | ui/coordinate_ui.py、mechanisms/chapter4/world_coordinates.py、story/final_story.py | 101 返回原始世界，000 進世界零 | 「世界座標」與「共時性座標」用語待確認 |
| 零世界病房 | 時鐘顯示 03:47。秒針仍在一格一格地往前走。 | 03:47 | data/objects.json、data/ui_layout.json | 調查時鐘及病房異常 | 文字與底圖秒針表現待人工核對 |
| HIDDEN END 後主選單 | 開始觀測、主選單時鐘 | 03:47 | ui/game_ui.py | 永久結局解鎖後的外觀及正式新遊戲入口 | 無 |
