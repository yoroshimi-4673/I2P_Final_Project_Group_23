# 英文語系校訂報告 — Count to 100

基準：test_main / af03c677f8e6726fa93b7160b76ba2beeb5fbacf（唯讀；FINAL-POLISH-03 進行中，未修改專案）。

## 範圍及結果

- 現有英文語系共 2,029 筆；另發現 1 筆資料文本缺項「認證成功」。
- 對照 8 個資料檔、400 筆不重複劇情文本與 229 筆物件文本；檢視 UI 原始碼中的文本及其餘語系的靜態盤點。
- 提出 **830 筆**修訂（含缺項 1 筆）；其餘並不等於玩家畫面已驗收。程式註解、開發者字串與素材檔名亦被機翻收錄，不必全部改譯。
- 30 筆原譯存在阿拉伯數字格式不一致（包括合法轉為英文數字，須人工判斷），15 筆疑似機翻雜訊，119 筆原譯超過 100 字元。
- 參考 DejaVu Sans（非 Windows 實際字型），按一般全寬有肖像對話框 646px 粗估，修訂後劇情中 31 筆以 22px 超過兩行；0 筆在 14px 仍超過三行。僅作篩查，不能代替 Pygame 實際畫面。窄區、字幕、嵌入式文字需另外驗證。
- 各筆實際來源及長度見同附 JSON。JSON 的 replacements 是建議合併值，不是整份 en.json。

## 重大問題與修正順序

1. P0：過去＝Past、未解鎖＝Locked；保留 0347、0346、03:47、97、85、日記缺席次數、3/7 手指、0.67 秒等。故事不可新增、刪除或改變必須通關的資訊。
2. P1：人物 Li Chen、Li Nian（暱稱 Nian）、術語 Worldline、White Corridor、Rift、Anchor、Ventilator、Waterwheel、Rubbing Paper、Seed Bag、Watering Can、Inventory、Item Codex、Ending Gallery。Time Together Diary 是建議譯名，請組員確認；Nailoong 為建議拼寫。
3. P1：字幕逐字顯示速度 35 字元/秒；較長的英文需避免定時演出、跳過或切換語音時被截斷。DialogueController.start 已先翻譯，故不可直接斷言中文索引錯位；仍須檢查讀檔、refresh_language、字幕自動演進及其他未走共用控制器的模式。
4. P1：UI 按鈕有縮放或換行，但 HUD 目標逐行累加高度，位置名稱直接靠右繪出；英文字過長會擠壓道具欄、可能蓋住標籤。設定、結局圖鑑、存讀檔、顧客指引與 GM/F8 都需以 800×600 實機驗證。
5. P1：目前 localization.py 先精確比對，再做字串片段替換。如動態片段（「件」「個」「嗎？」）及拼接文字，不應依靠片段替換；用完整帶參數模板翻譯後 format。保留原中文 key、物件和事件 ID、資料路徑。
6. P2：圖片直接內嵌文字（謎題素材、日曆、信件、結局 CG 等）並不會經 LocalizedFont 翻譯。需列清單人工核對，不能由 en.json 靜態審查證明已有英文素材。
7. 67 王現行語系中的部分描述可能仍為單場舊版規則，需依 FINAL-POLISH-03 合併後的正式玩法驗證三輪 10／8／6.7 秒；不要單靠舊 catalog 新增規則。

## 建議長度準則（不是測試結果）

- 小按鈕：約 5–15 個英文字元，常用 1–2 詞；普通按鈕優先 1–4 詞。
- HUD 目標：約 40–80 字元，動詞開頭，最多約 2–3 行；不應為壓字數刪掉解謎線索。
- 一般對話優先保留節奏、標點與語氣，約 50–120 字元一段，超長則按實際對話框分頁。
- 2 秒自動存檔提示：Autosaved / Autosave Failed；不要用 Auto-archive。
- 所有精確數字、座標和符號（α、β、∞、←、→、↑、↓、{name}、{count} 等）不得誤譯。
- 正式流程與開發模式都應以實際英文畫面核定，不要把所有機器翻譯收錄的開發原始碼註解視作玩家文本。

## 建議修訂逐筆清單

字元數包含空格與標點；為字面比較，不等於像素寬度。依資料先後分類；每個原中文 key 只列一次。

### 其他語系條目及開發選單（225 筆）

| 中文原文 | 原英文 | 建議英文 | 字元數（原→新） |
|---|---|---|---|
| 0. 返回 | 0.0 Return | 0. Back | 10 → 7 |
| 2. 取消 | Cancellation | 2. Cancel | 12 → 9 |
| 67王 · 已取得徽章 | 67 kings have won the badge. | 67 King · Badge Owned | 28 → 21 |
| 67王 · 挑戰者登場 | • The challenger's presence. | 67 King · Challenger Intro | 28 → 26 |
| 67王 · 比賽結果 | • The results of the competition | 67 King · Results | 32 → 17 |
| 67王 · 走廊入口 | • The corridor entrance. | 67 King · Corridor Entrance | 24 → 27 |
| 67王 · 起跑倒數 | ♪ 67 kings running backwards ♪ | 67 King · Countdown | 30 → 19 |
| A/D 或 ←/→ 移動   Space 跳躍   S/↓ 滑行   Esc 設定 | A/D or  ⁇  Move Space Jump S/  ⁇  Slide Esc Set | A/D or ←/→ Move   Space Jump   S/↓ Slide   Esc Settings | 47 → 55 |
| A1_水中的三扇門 | A1_Thirty doors in water | A1_Three Doors in the Water | 24 → 27 |
| BAD END 01《數完了》 | BAD END 01 "The Count is Over." | BAD END 01: Finished Counting | 31 → 29 |
| C1b_第八拍的回音 | C1b_C8 Echo | C1b_Echo of the Eighth Beat | 11 → 27 |
| Scene 13 · 碎片拼合 | Scene 13: Fragmentation | Scene 13 · Fragment Assembly | 23 → 28 |
| T+0 · 健康花苞 | T+0. Healthy flowers. | T+0 · Healthy Bud | 21 → 17 |
| T+0 · 我才是奶龍（已取得） | T+0. I'm the Cream. | T+0 · Nailoong (Owned) | 19 → 22 |
| T+0 · 我才是奶龍（未取得） | T+0. I'm the Cream. | T+0 · Nailoong (Not Owned) | 19 → 26 |
| T+7 · 已領碎片 | T+7. Possessed debris | T+7 · Fragment Collected | 21 → 24 |
| T+7 · 未來 | The future | T+7 · Future | 10 → 12 |
| T+7 · 枯萎花苞 | T+7. Abstinence. | T+7 · Withered Bud | 16 → 18 |
| T+7 · 盛開未領 | T+7. Unaccompanied. | T+7 · Bloomed (Unclaimed) | 19 → 25 |
| TRUE END · 黑屏數數 | TRUE END Number of black screens | TRUE END · Counting in Darkness | 32 → 31 |
| [E]互動: 門框 | [E] Interaction: door frame | [E] Interact: Doorframe | 27 → 23 |
| 【收斂率更新】 | [Concentration rate update] | [Convergence Updated] | 27 → 21 |
| 一個健康的花苞，還沒有綻放。 | A healthy flower, not yet bloomed. | A healthy flower bud that has not yet bloomed. | 34 → 46 |
| 一具種植物時會使用的澆水壺 | A pot of water to be used in a plant. | A watering can used for tending plants. | 37 → 39 |
| 七歲的黎念量過身高，門框旁留著過去的三角。抽出一張紙，可以把刻痕拓下來。 | The seven-year-old is oversized and has a triangle of the past next to the door frame. Draws out a piece of paper that will stretch the marks. | Li Nian measured her height at age seven. A triangle from the past remains by the doorframe. Take out a sheet of paper to make a rubbing of the mark. | 142 → 149 |
| 三場都拿下了。這顆球你留著，走廊外面的人得知道你來過。 | All three games have been taken. You keep the ball. People outside the hallway have to know you've been here. | You won all three games. Keep the ball. People beyond the corridor should know you were here. | 109 → 93 |
| 三時點已連接 | Three o'clock connected. | All Three Time Points Linked | 24 → 28 |
| 三枚碎片全部放入正確凹槽。 | All three fragments were placed in the correct den. | All three fragments are in the correct slots. | 51 → 45 |
| 三球先到。移動後在亮區出手！ | Three goals first. Move and strike in the bright area! | First to three baskets wins. Move into the lit zone and shoot! | 54 → 62 |
| 三角 | Triangular | Triangle | 10 → 8 |
| 三角刻痕 · 時間聯動 | Triangular marks .. Time connection. | Triangle Mark · Time Link | 36 → 25 |
| 上 | Let's go. | Up | 9 → 2 |
| 不存檔 | Unarchived | Don't Save | 10 → 10 |
| 你只解開了一把鎖。但你還沒解開自己。 | You just unlocked a lock. But you didn't untie yourself. | You unlocked a lock, but you haven't unlocked yourself. | 56 → 55 |
| 你已沿著彩帶補上一個缺角的三角。 | You've filled up a trigonometric triangle along the ribbon. | You followed the ribbon and completed a triangle with a missing corner. | 59 → 71 |
| 你想當67王嗎，先打敗我 | You want to be 67 kings? | Want to be the 67 King? Beat me first. | 24 → 38 |
| 你把三角拓印夾在第六頁。切到未來，就能看看紙有沒有留下來。 | You put the triangulation on page six. Cut to the future and see if there's any paper left. | You placed the triangle rubbing inside page six. Switch to the future to see whether the paper remains. | 91 → 103 |
| 你真的確定要刪除嗎？請注意此操作無法復原。 | Are you sure you want to delete it? Please note that this operation cannot recover. | Are you sure you want to delete this? This cannot be undone. | 83 → 60 |
| 保存0347情報並播放拓印劇情。 | • Keeping information on 0347 and airing the plot. | Save the 0347 clue and play the rubbing scene. | 50 → 46 |
| 先查看時鐘、鏡子、日記及床頭照片。 | The clocks, mirrors, journals and bedhead photos are first looked at. | First inspect the clock, mirror, diary, and bedside photo. | 69 → 58 |
| 先沿三扇門找齊刻痕、拓印和新的校準紀錄。 | Three doors were opened to engraved, stamped and new calibration records. | Find the marks, rubbing, and new calibration record beyond the three doors first. | 73 → 81 |
| 先等護理推車滑走。 | Wait for the nursing cart to slip away. | Wait for the nursing cart to pass. | 39 → 34 |
| 共同數數 | Common number | Count Together | 13 → 14 |
| 再來。下一次，等你的腳站穩了再出手。 | Again. Next time, when your feet are steady. | Again. Next time, plant your feet before you shoot. | 44 → 51 |
| 再打一場。這次跟著我的腳步，別被球騙走。 | One more fight. Follow my footsteps this time. Don't get fooled by the ball. | One more game. Watch my footwork this time; don't follow the ball. | 76 → 66 |
| 再比一次 | Let's do it again. | Rematch | 18 → 7 |
| 出手！ | Let's go! | Shoot! | 9 → 6 |
| 分流方向改了。原來的管口只接到排水；另一個管口接著病房呼吸器。 | The draining direction was changed. The original pipe was only drained; the other pipe was attached to the ward respirator. | The flow direction has changed. One pipe leads only to the drain; the other leads to the ward's ventilator. | 123 → 107 |
| 分流閥把水送向病房了。呼吸器應該能讀到倒數。 | The split valves take the water to the ward. The respirator should be able to read it to the countdown. | The valve redirects water to the ward. The ventilator should now reveal the countdown. | 103 → 86 |
| 切入後停下來跳投 | And when you're in, you stop and jump. | Drive in, stop, and take a jump shot. | 38 → 37 |
| 別想著數到哪裡。想想……還剩下多少個，是你們兩個都能說的數。 | Don't think about where to count. Think about how many are left, that's what you both can say. | Don't focus on which number you'll reach. Think about how many numbers remain that both of you are allowed to say. | 94 → 114 |
| 刻痕已經太淡了。需要某種方法把它保存下來。 | It's too thin. There's a way to save it. | The engraving is too faint. You need a way to preserve it. | 40 → 58 |
| 前兩場你都守住了。這場我直接攻籃下，你還跟得上嗎？ | You've got the first two. Can you keep up with me on this one? | You held your ground in the first two games. This time I'm driving straight to the basket. Can you keep up? | 62 → 107 |
| 剩餘嘗試次數：1。最後一次。 | Number of remaining attempts: 1. Last time. | Attempts left: 1. Last chance. | 43 → 30 |
| 取出校準紀錄 | Remove calibration records | Collect Calibration Record | 26 → 26 |
| 取得碎片 | Get the debris. | Collect Fragment | 15 → 16 |
| 呼吸器亮了。右邊出現一個倒著數的錄音。 | The respirator's on. There's a countdown on the right. | The ventilator lights up. A countdown recording appears on the right. | 54 → 69 |
| 呼吸器亮了。螢幕寫著「計數：85」。 | The respirator is on. The screen says " Count:85." | The ventilator lights up. Its screen reads "Count: 85." | 50 → 55 |
| 呼吸器沒有電。螢幕的線與機房的分流閥相連。 | The respirator has no electricity. The screen's wire is connected to the air room's diversion valve. | The ventilator has no power. Its screen is connected to the machine room's flow valve. | 100 → 86 |
| 呼吸器重播：「九十九、九十八、九十七。」它在九十七停住。 | Respirator replaying: "99, 98, 97." It stopped at 97. | The ventilator replays: "99, 98, 97." It stops at 97. | 53 → 53 |
| 喬丹 | Jordan. | Jordan | 7 → 6 |
| 喬丹登場 | Jordan's in. | Jordan Enters | 12 → 13 |
| 回信完成 · 劇情 | . . . . . . . . . . . . | Reply Complete · Story | 23 → 22 |
| 回信已寫好。另一座控制台還在等校準。 | The reply is in writing. The other control station is still waiting for calibration. | The reply is ready. The other console is still waiting for calibration. | 84 → 71 |
| 回到兩座控制台 | Back to the two control stations. | Return to Both Consoles | 33 → 23 |
| 回到這一段的安全平台。 | Go back to this segment of the security platform. | Return to this section's safe platform. | 49 → 39 |
| 在拓印上留下回信 | Leave a reply on the print. | Leave a reply on the rubbing | 27 → 28 |
| 在門框刻下三角 | Cut the triangle under the door frame. | Carve a triangle into the doorframe | 38 → 35 |
| 夕陽照著窗台。下面藏著一只巴掌大的鐵盒，上面刻著：「給七歲的你」。 | And the sun shines upon the windows. Under it is a metal box with large palms inscribed on it, "For you, seven years old." | The setting sun shines on the windowsill. A palm-sized metal box is hidden beneath it, engraved: "For you at age seven." | 122 → 120 |
| 外面不是醫院走廊——是一條無限延伸的白色通道。 | It's not a hospital corridor - it's an endlessly extended white passageway. | Beyond the door is not a hospital corridor, but an endlessly stretching white corridor. | 75 → 87 |
| 她數幾個，你就補成幾個，讓兩人加起來剛好是四。 | She's counting, you make it up to a few, so the two of them add up exactly four. | Count enough numbers after her so that together you count exactly four. | 80 → 71 |
| 存檔完成。 | Archiving complete. | Game saved. | 19 → 11 |
| 存檔後返回 | Archived and returned | Save and Return | 21 → 15 |
| 守到時間到，換你進攻。 | Time to go, you're on the offensive. | Defend until time runs out, then take your turn on offense. | 36 → 59 |
| 尚未解鎖： | Unlocked: | Locked: | 9 → 7 |
| 尚無道具 | No props yet. | No items | 13 → 8 |
| 已取得改寫後的第六頁 | Page 6 has been rewritten | Rewritten Page 6 Collected | 25 → 26 |
| 已完成拓印 · T+7 | Print completed: T+7 | Rubbing Complete · T+7 | 20 → 22 |
| 已對齊 | Alignment | Aligned | 9 → 7 |
| 已驗證 | Verifyed | Verified | 8 → 8 |
| 床板上的刻痕已經完成拓印。 | The marks on the bedboard have been painted. | The bedboard engraving has already been transferred by rubbing. | 44 → 63 |
| 床板底下已經刻著：0 3 4 7。 | Under the bedboard is engraved: 0 3 4 7. | The underside of the bedboard now reads: 0 3 4 7. | 40 → 49 |
| 彩帶下方的木框留著三角。到現在的病房看看這道痕跡。 | The wooden frame below the ribbon contains a triangle. Go to the ward and look at the marks. | A triangle remains in the wooden frame beneath the ribbon. Look for this mark in the present ward. | 92 → 98 |
| 彩帶留下的是三條邊。再仔細看它的折角。 | The ribbon leaves three sides. Then look closely at its corner. | The ribbon forms three sides. Look closely at its folds. | 63 → 56 |
| 彩蛋音效 | Eggs Sound | Easter Egg SFX | 10 → 14 |
| 從喬丹重新挑戰 | A new challenge from Jordan. | Retry from Jordan | 28 → 17 |
| 從背面拓印 | Tread from the back. | Make a rubbing from the back | 20 → 28 |
| 徽章揭曉 | I'll show you the badge. | Badge Revealed | 24 → 14 |
| 成功！換你進攻。 | Success! Your turn to attack. | Success! Your turn on offense. | 29 → 30 |
| 我以為那個空檔是我的。你比我早到一步。 | I thought the slot was mine. You were one step ahead of me. | I thought that opening was mine. You got there one step ahead of me. | 59 → 68 |
| 我打側翼。你想知道我會往哪走，就看我的腳，別跟著球跑。 | I play the flank. You want to know where I'm going, look at my feet. Don't follow the ball. | I play on the wing. Watch my feet to read my next move; don't chase the ball. | 91 → 77 |
| 抄截 | Intercept. | Steal | 10 → 5 |
| 抄截／封阻 F | Copying/Cutting F | Steal / Block [F] | 17 → 17 |
| 把手在水底，得先讓水退下去。 | Put your hand under the water. We have to get the water back. | The handle is underwater. Drain the water first. | 61 → 48 |
| 把手已裝好。牆上的水管標著 D2。 | Hands in place. Water pipes on the wall are marked D2. | The handle is fitted. The wall pipe is marked D2. | 54 → 49 |
| 把拓印夾進日記 | Put the top print in the diary. | Place the rubbing in the diary | 31 → 30 |
| 把水流送回病房 | Get the current back to the ward. | Redirect water to the ward | 33 → 26 |
| 抓準運球或起手的那一刻。 | Grab the ball or start the moment. | Time your move to the dribble or the start of the shot. | 34 → 55 |
| 投籃 Space | Space | Shoot [Space] | 5 → 13 |
| 投籃時機 | The time to shoot. | Shot Timing | 18 → 11 |
| 拉到側翼快速出手 | Pull to the flank and hit it fast. | Move to the wing and shoot quickly. | 34 → 35 |
| 拉開窗簾 | Pull the curtains. | Open Curtains | 18 → 13 |
| 拓印紙已收進道具欄。 | The paper has been entered into the inventary. | Rubbing paper added to inventory. | 46 → 33 |
| 拓印讓日記多了一頁。夾層裡有一張校準紀錄，時刻比原本早了一分鐘。 | It adds a page to the diary. There's a calibration record in the layer, a minute earlier than originally. | The rubbing adds a page to the diary. Inside is a calibration record dated one minute earlier than before. | 105 → 106 |
| 拾取 | Pick | Pick Up | 4 → 7 |
| 挑戰結束 | The challenge is over. | Challenge Complete | 22 → 18 |
| 捲簾 | Curtains. | Rolling Shutter | 9 → 15 |
| 掀起的地板 | Lift the floor. | Raised Floor | 15 → 12 |
| 排水中 | In the drain. | Draining | 13 → 8 |
| 接下未來的回信 | Take a reply from the future. | Receive the reply from the future | 29 → 33 |
| 控制台還在等黎念回答。你可以回到原本的實驗。 | Console is still waiting for Liao to answer. You can go back to the original experiment. | The console is still waiting for Li Nian's answer. You can return to the original experiment. | 88 → 93 |
| 推車 | Push. | Cart | 5 → 4 |
| 換你進攻。 | Your turn to attack. | Your turn on offense. | 20 → 21 |
| 換你防守。 | Your defense. | Your turn on defense. | 13 → 21 |
| 收下改寫後的第六頁 | Take page 6 of the rewrite | Collect Rewritten Page 6 | 26 → 24 |
| 收斂率在漲……這個房間在消失。我得走。 | This room is disappearing. I have to go. | Convergence is rising... This room is disappearing. I have to go. | 40 → 65 |
| 收斂率更新 | Concentration rate update | Convergence Updated | 25 → 19 |
| 方向鍵選擇    Enter 確認    Esc / F8 關閉 | Key Selection Enter Confirms Esc / F8 Close | Arrow Keys: Select   Enter: Confirm   Esc / F8: Close | 43 → 53 |
| 日記倒著放在床邊。第六頁的夾層還是空的。 | The diary is kept upside down by the bedside. The lair on page six is empty. | The diary lies upside down by the bed. The pocket inside page six is still empty. | 76 → 81 |
| 是否要在返回主畫面前存檔？ | Should it be archived in front of the main painting? | Save before returning to the main menu? | 52 → 39 |
| 是否要將目前進度存入此存檔欄位？ | Do you want to put the current progress in this archive field? | Save your current progress to this slot? | 62 → 40 |
| 是否要讀取這個存檔？ | Do you want to read this archive? | Load this save? | 33 → 15 |
| 是否進入 | Whether to enter | Enter? | 16 → 6 |
| 是否進入？ | Are you in? | Enter? | 11 → 6 |
| 時間膠囊就在窗台下。 | The time capsule is under the window. | The time capsule is beneath the windowsill. | 37 → 43 |
| 最後那球你沒急著出手。好球。接下來換他，他可不會讓你站著瞄。 | You didn't rush the ball. Good shot. He won't let you stand. | You didn't rush that last shot. Nice. Next is him—he won't give you time to aim. | 60 → 80 |
| 未供電 | No power supply | Unpowered | 15 → 9 |
| 未流動 | Not mobile | No Flow | 10 → 7 |
| 本段失敗  | This paragraph failed | Section Failed  | 21 → 15 |
| 查看戰績 | Look at the performance. | View Results | 24 → 12 |
| 查看結局 | Look for the ending. | View Ending | 20 → 11 |
| 此存檔欄位已有資料。開始新遊戲後，之後存檔可能覆蓋原有進度，是否繼續？ | This archive field is already available. After the start of a new game, the archive may cover the status quo. | This slot already contains a save. Starting a new game may overwrite it when you save later. Continue? | 109 → 102 |
| 此存檔欄位已有資料，確定要覆蓋嗎？ | This archive field has information. Are you sure you want to overwrite it? | This slot already contains a save. Overwrite it? | 74 → 48 |
| 此欄位無資料，是否開始新遊戲？ | There is no information on this field. Are new games started? | This slot is empty. Start a new game? | 61 → 37 |
| 此欄位的存檔已損毀，無法讀取。 | The archive of this field is damaged and cannot be read. | This save is corrupted and cannot be loaded. | 56 → 44 |
| 水全從排水口流走了。D2 的水車沒有轉。 | The water ran away from the drain. The D2 water truck didn't turn. | All the water drained away. The D2 waterwheel isn't turning. | 66 → 60 |
| 水槽已排空。水底只剩排水口。 | The sink has been drained. The bottom of the water is a drain. | The sink is empty. Only the drain remains. | 62 → 42 |
| 水槽已排空。金屬把手露了出來。 | The sink is empty. Metal hands are out. | The sink has drained, revealing the metal handle. | 39 → 49 |
| 水流通過水車 | Water flows through the water truck. | Water Flows Through the Waterwheel | 36 → 34 |
| 水龍頭是開的。水管通往 D2。 | The tap is open. The hose leads to D2. | The faucet is on. The pipe leads to D2. | 38 → 39 |
| 沒進！ | Not in! | Miss! | 7 → 5 |
| 泥土還是濕潤的。 | The mud's still wet. | The soil is still moist. | 20 → 24 |
| 流水推動水車，發電機的電線把電送往 D1 和 D3。 | Water drives the water truck and the generator wires the power to D1 and D3. | Flowing water drives the waterwheel. The generator supplies power to D1 and D3. | 76 → 79 |
| 測試跳轉不代表正式遊戲進度。 | Testing a jump does not represent a formal game progress. | Developer jumps do not count as normal game progress. | 57 → 53 |
| 準備出手。靠近後封阻！ | Get ready to go. Get close to the back! | He's about to shoot. Move close and block! | 39 → 42 |
| 澆水 | Water. | Water Plant | 6 → 11 |
| 無法儲存分支點 | Could not store branch point | Could Not Save Branch Point | 28 → 27 |
| 無法刪除存檔，請重試。 | Could not close temporary folder: %s | Could not delete the save. Please try again. | 36 → 44 |
| 無法完成存讀檔，請重試。 | Could not close temporary folder: %s | Could not save or load the game. Please try again. | 36 → 50 |
| 燈滅了。球也不見了。掌心裡卻多了一枚徽章，還是熱的。 | The lights are out. The ball is gone. But there's an insignia in the palm, it's still hot. | The lights go out. The ball vanishes. A badge appears in your palm, still warm. | 90 → 79 |
| 獲勝可得『67王』徽章。 | The winner will be awarded the "67 King" badge. | Win to earn the 67 King badge. | 47 → 30 |
| 獲得： | Access: | Obtained: | 7 → 9 |
| 現在的日記裡多出一張紙。原來的三角旁，出現了兩個只在未來按下的小點。 | Now there's one more piece of paper in the journal. By the original triangle, there are two little points that just press in the future. | A new sheet has appeared in the present diary. Two dots now sit beside the original triangle, added in the future. | 136 → 114 |
| 球給你。三球先到的人留下。你如果贏了，那邊還有兩個人在等。 | Here you go. The first three will stay. If you win, there's two more waiting. | Here, take the ball. First to three baskets wins. If you win, two more opponents await. | 77 → 87 |
| 球還在。下次先卡住籃下，再來試一次。 | The ball's still there. Next time it's stuck in the basket, try again. | The ball is still here. Next time, defend the basket first, then try again. | 70 → 75 |
| 環境音 | Environment sound | Ambient Sound | 17 → 13 |
| 生日窗台有一截折成三角的彩帶。門框還空著，可以把形狀刻進木頭。 | There is a triangulated ribbon on the birthday window. The door frame is empty, and you can carve shapes into wood. | A ribbon folded into a triangle lies on the birthday windowsill. The doorframe is unmarked; you can carve the shape into the wood. | 115 → 130 |
| 略過序章 | Skip | Skip Prologue | 4 → 13 |
| 直攻籃下，抄截窗口較短 | Right under the basket. Short-cut window. | Drive to the basket; shorter steal window. | 41 → 42 |
| 相差兩拍 · 初始 | It's two different shots. | Two Beats Apart · Start | 25 → 23 |
| 相差兩拍 · 第三輪重試 | It's two shots apart. Third round. | Two Beats Apart · Retry Round 3 | 34 → 31 |
| 相差兩拍 · 第二輪 | It's two shots apart. Second round. | Two Beats Apart · Round 2 | 35 → 25 |
| 確定刪除 | Determined to Delete | Confirm Deletion | 20 → 16 |
| 確定要刪除 存檔  | Are you sure you want to delete the archive? | Delete Save  | 44 → 12 |
| 確認座標 | Coordinate confirmed. | Confirm Coordinates | 21 → 19 |
| 確認讀數 | Confirmed readings | Confirm Reading | 18 → 15 |
| 確認重種 | Confirm heavy seed. | Confirm Replanting | 19 → 18 |
| 科比 | Kirby. | Kobe | 6 → 4 |
| 科比登場 | Kirby's in. | Kobe Enters | 11 → 11 |
| 秒針向前走了一格，又回來。你能在同一分鐘看到被留下的痕跡。 | The second needle goes one step forward and comes back. You can see the marks left in the same minute. | The second hand moves one tick forward, then back. You can see the marks left within the same minute. | 102 → 101 |
| 秘密署名 · 首次進入 | Secretly signed . First entry | Secret Credits · First Entry | 29 → 28 |
| 種下種子 | Seed | Plant Seed | 4 → 10 |
| 窗簾擋住了陽光。 | The curtains blocked the sun. | The curtains block the sunlight. | 29 → 32 |
| 第六頁多了現在放進來的拓印。讓另一個黎琛在三角旁按兩個小點，回給現在。 | There's more on page six than the one that's now in. Let the other one push two little points by the triangle, back to the present. | Page six now contains the rubbing placed in the present. Have the other Li Chen add two dots beside the triangle and send it back. | 131 → 130 |
| 第六頁已收進道具欄。 | Page 6 is in the inventary. | Page 6 added to inventory. | 27 → 26 |
| 第六頁的夾層還沒有紙。現在若留下拓印，這裡才會收到。 | On page six, there's no paper. If you leave a print, you'll get it here. | The pocket inside page six is empty. Leave a rubbing in the present so it can arrive here. | 72 → 90 |
| 籃球 · 科比 | Basketball. Kirby. | Basketball · Kobe | 18 → 17 |
| 紙條卡在出口。顯示器請你先確認這裡的時刻，才能把頁面帶回去。 | The card is in the exit. The monitor will first confirm the moment before you bring the page back. | A note is stuck at the exit. Confirm the time on the display before you take the page back. | 98 → 91 |
| 紙被翻到背面，門框留著一道空白。有些東西還沒從過去抵達。 | The paper was turned to the back and the door box left a blank. Some things had not arrived from the past. | The paper is turned over. A blank space remains in the doorframe. Something has yet to arrive from the past. | 106 → 108 |
| 紙頁尚未攤平。請觀察開合再前進。 | The page is not even yet distributed. Please observe the opening and then move forward. | The page is not flat yet. Watch it open and close before advancing. | 87 → 67 |
| 終點通電即完成。 | The end-point power is complete. | Complete the circuit by powering the endpoint. | 32 → 46 |
| 自動存檔失敗 | Autoarching failed | Autosave Failed | 18 → 15 |
| 花已經盛開了，不需要再澆水了 | The flowers are blooming. No more water. | The flower is in full bloom. It doesn't need any more water. | 40 → 60 |
| 花盆裡裝著泥土。 | There's dirt in the flowerpot. | The pot is filled with soil. | 30 → 28 |
| 花苞枯萎了。 | The flowers are dying. | The flower bud has withered. | 22 → 28 |
| 花開了，在花蕊正中心可以看到未來碎片閃閃發光的模樣 | The flowers are blooming, and we can see the light of the future in the center of the flower. | The flower has bloomed. The Future Fragment glimmers at its center. | 93 → 67 |
| 若退出將會清空排列，並將全部的日記紙返回道具欄 | If you exit, you will be empty and return all the journal pages to the inventary. | Exiting will reset the arrangement and return all diary pages to your inventory. | 81 → 80 |
| 衣櫃下層只剩那條疊好的小毛毯。 | There's only that folded little blanket on the bottom of the closet. | Only the folded blanket remains on the lower shelf of the wardrobe. | 68 → 67 |
| 衣櫃下層疊著一條小毛毯。毯子旁露出一張圓圓的黃色笑臉。 | Under the closet there's a little blanket. A round yellow smile on the side of the blanket. | A folded blanket lies on the lower shelf. A round yellow smiling face peeks out beside it. | 91 → 90 |
| 裂隙彼端傳來另一個房間的回聲。 | There's an echo from across the cracks in another room. | An echo from another room comes through the rift. | 55 → 49 |
| 詹姆斯 | James. | James | 6 → 5 |
| 詹姆斯登場 | James is in. | James Enters | 12 → 12 |
| 請填寫三個時間的年齡。 | Please fill in the age of three times. | Enter the ages for all three time periods. | 38 → 42 |
| 請手動存檔 | Please file manually. | Please save manually. | 21 → 21 |
| 請跳過掀起的地板。 | Please skip the lift floor. | Jump over the raised floor. | 27 → 27 |
| 請輸入完整 | Please enter the complete text. | Complete all required fields. | 31 → 29 |
| 讀數器沒有收到倒數的最後一個數字。先讓病房的呼吸器工作。 | Readers do not receive the last count of the countdown. | The reader hasn't received the last number of the countdown. Power the ward's ventilator first. | 55 → 95 |
| 跳過過場 | Skipping the field. | Skip Cutscene | 19 → 13 |
| 身分未確認 | ID not confirmed. | Identity Unverified | 17 → 19 |
| 輸入內容只能包含數字。 | Enter only a number. | Only digits are allowed. | 20 → 24 |
| 輸入校準紀錄上的四位時刻，重新打開空間 D。 | Enter the four-bit moment on the calibration record and re-open space D. | Enter the four-digit time on the calibration record to reopen Space D. | 72 → 70 |
| 這扇門與偏移白廊的 03:46 相連。 | This door is connected to the deflection of 03:46 in the White Gallery. | This door is connected to 03:46 in the displaced white corridor. | 71 → 64 |
| 這次白門讀數器要的是倒數停住的數字。 | This time, the white reader wants the number that stops. | This time, the white door reader needs the number where the countdown stopped. | 56 → 78 |
| 這道刻痕沒有亮起。從這一格重試。 | It's not starting. Try again from this level. | The mark did not light up. Retry from this tile. | 45 → 48 |
| 這道門正等待原實驗室送來的回信。看看控制台吐出的紙。 | The door is waiting for a reply from the original lab. Look at the paper from the control table. | The door is waiting for a reply from the original lab. Check the note dispensed by the console. | 96 → 95 |
| 進入訊號門？ | Entering the signal? | Enter the Signal Door? | 20 → 22 |
| 進攻時間到，換你防守。 | It's time to attack. Your defense. | Offense time is up. Your turn to defend. | 34 → 40 |
| 進球！ | Goal! | Basket! | 5 → 7 |
| 過去補上的三角浮現在門框。這一次，刻痕從紙的背面透出來。 | The triangle that was filled up in the past is now in the door box. This time, the marks are coming out of the back of the paper. | The triangle completed in the past appears on the doorframe. This time, the marks show through the back of the paper. | 129 → 117 |
| 避開護理推車，再按 S/↓ 滑過鐵捲簾前往 307 病房。 | Avoiding the nursing cart and pressing the S/S to slide over the iron curtains to room 307. | Avoid the nursing cart, then press S/↓ to slide under the shutter toward Room 307. | 91 → 82 |
| 還有日記頁尚未放回。 | There are also journal pages that have not yet been returned. | Some diary pages have not been returned yet. | 61 → 44 |
| 那顆球明明停了。怎麼還有運球聲？ | That ball stopped. Why is it still playing? | The ball clearly stopped. Why can I still hear it bouncing? | 43 → 59 |
| 重置三間病房的窗簾及澆水紀錄，取回一份種子。已取得的碎片會保留。 | Reset the curtains and watering records in three wards and retrieve a seed. The fragments obtained will be retained. | Reset the curtains and watering records in all three wards and recover a seed. Collected fragments will be retained. | 116 → 116 |
| 金屬把手正好能裝上。 | Metal handles are just right on board. | The metal handle fits perfectly. | 38 → 32 |
| 錯誤次數已達上限。 | The maximum number of errors has been reached. | Attempt limit reached. | 46 → 22 |
| 鐵盒已經打開了。要從一顆種子重新開始嗎？ | The iron box is open. Do you want to start over from a seed? | The metal box is already open. Start over with a seed? | 60 → 54 |
| 門板中央有一道細長的信封口。那讓你想起剛才得到的那張照片。 | There's a long envelope at the center of the door. It reminds you of the photograph you just got. | A narrow mail slot runs across the center of the door. It reminds you of the photo you just found. | 97 → 98 |
| 門框只有身高刻度。這一格還在等過去留下的記號。 | The door frame is only in height. This is still waiting for the marks left in the past. | The doorframe has only height marks. This space is still waiting for a mark from the past. | 87 → 90 |
| 門框少了一格。窗台上的彩帶折成一個三角，缺去一角。沿哪個形狀留下記號？ | The frame is missing one. The ribbon on the window stands is folded into a triangle, missing one corner. Which shape does it mark? | A mark is missing from the doorframe. The ribbon on the windowsill forms a triangle with one corner missing. Which shape should you carve? | 130 → 138 |
| 門縫映出白廊，時鐘顯示 03:46。門框上的三角朝著另一個方向。 | The door sews out the White Gallery, and the clock shows 03:46. The triangle in the door frame is in another direction. | Through the gap in the door, you see the white corridor and a clock reading 03:46. The triangle on the doorframe faces the other way. | 119 → 133 |
| 門那邊傳來現在的控制台聲音。紙上多出的那一句還在。 | There's a voice from the control table over the door. The extra line on the paper is still there. | The present console's voice comes from beyond the door. The added sentence remains on the paper. | 97 → 96 |
| 陽光照在窗台上。 | Sunshine on the window stand. | Sunlight shines on the windowsill. | 29 → 34 |
| 需要一個能在木板上留下刻痕的工具。 | We need a tool that leaves marks on the board. | You need a tool that can carve a mark into the wooden board. | 46 → 60 |
| 需要一把澆水壺。 | Need a waterpot. | You need a watering can. | 16 → 24 |
| 面板亮了。暖黃色的燈從前室照出來。 | The panels are on. The warm yellow lights are coming out of the room. | The panel lights up. Warm yellow light shines from the antechamber. | 69 → 67 |

### 劇情及對話（248 筆）

| 中文原文 | 原英文 | 建議英文 | 字元數（原→新） |
|---|---|---|---|
| 2、3、5、8、13……下一個數字……是未來。 | 2, 3, 5, 8, 13 ... The next figure is the future. | 2, 3, 5, 8, 13… The next number… is the future. | 49 → 47 |
| T+7 的黎琛在三角旁按下兩個小點。控制台記下這張回信，訊號卻還到不了現在。 | T+7 Li Chen pushes two little points by the triangle. The controller takes this reply, but the signal is not yet there. | Li Chen at T+7 presses two dots beside the triangle. The console records his reply, but the signal still cannot reach the present. | 119 → 130 |
| ……念兒？ | ..to read? | …Nian? | 10 → 6 |
| ……念念。 | ...reading. | …Nian-Nian. | 11 → 11 |
| ① 物品只能帶往未來。帶回過去的東西，會化為灰燼。 | 1 Items can only be brought to the future. Bring back what is past, and it will become ashes. | ① Items can only travel forward in time. Items brought into an earlier time turn to ash. | 93 → 88 |
| ② 刻痕不會消失。它會一路留到未來。 | 2 The marks won't disappear. It'll stay all the way to the future. | ② Engraved marks never disappear. They persist into the future. | 66 → 63 |
| ③ 你自己，不受限制。 | Three on your own, unrestricted. | ③ These restrictions do not apply to you. | 32 → 41 |
| 《陪伴日記》已經寫滿，旁邊又放了幾本新的。 | The Journal of Accompaniment has been filled with several new copies. | The Time Together Diary is full, with several new volumes beside it. | 69 → 68 |
| 「……對不起。爸爸來晚了。」 | "I'm sorry. Daddy's late." | '…I'm sorry. Dad's late.' | 26 → 25 |
| 「念兒，你聽好。這不是你的世界……」 | "Read, listen. This isn't your world..." | 'Nian, listen carefully. This isn't your world…' | 40 → 48 |
| 一、二……三。 | I. II.III. | One, two… three. | 10 → 16 |
| 一月至五月的缺席紀錄還在，第六頁依然空白。 | The absences from January to May are still in place and page 6 remains blank. | The records of his absences from January through May are still there. Page six remains blank. | 77 → 93 |
| 一百以後，他們還有很多時間。 | After a hundred years, they have plenty of time. | After one hundred, they still have so much time. | 48 → 48 |
| 一隻濕漉漉的靴子跨過管線。漂流船長跑進機房，腰上拖著一條還在往外滑的繩子。 | A wet boot crossed the pipe. The drifting captain ran into the engine room and dragged a rope on his waist that was still slipping out. | A wet boot steps over the pipes. The Drifting Captain rushes into the engine room, a rope still slipping from his waist. | 135 → 120 |
| 七年後。兒童房還貼著星星。門框新增了好幾道身高刻度，最高處寫著十四歲。 | Seven years later, the children's room is still attached to the stars. | Seven years later. Stars still decorate her room. New height marks line the doorframe; the highest reads 'Age 14'. | 70 → 114 |
| 七歲的黎念在 307 病房將這道刻痕拓印到紙上。 | Seven-year-old Li Xin, in 307 wards, painted this engraved on paper. | At age seven, Li Nian makes a rubbing of that mark in Room 307. | 68 → 63 |
| 七歲的黎念躺在三〇七病房的病床上。 | Seven-year-old Liao is lying on the bed of ward 307. | Seven-year-old Li Nian lies in the bed in Room 307. | 52 → 51 |
| 三個不同時間所出現的是同一道三角刻痕。 | Three different times show the same triangulation. | The same triangular mark appears at three different points in time. | 50 → 67 |
| 三扇門的倒影在水面接成一條長廊。 | The reflections of the three doors were placed on the surface of the water into a gallery. | The reflections of the three doors join to form a long corridor across the water. | 90 → 81 |
| 三處錨點留在腳下，身後的長廊沉入水裡。門上先亮起 307，接著浮出掌心的 7。時鐘還是 03:47。 | Three anchor points remain under your feet, and the porch behind you sank into the water. The door is lit up 307, followed by the seven with the palms. The clock is still 03:47. | The three anchors remain beneath his feet as the corridor behind him sinks. First 307 lights up on the door, then the 7 from his palm appears. The clock still reads 03:47. | 177 → 171 |
| 三道刻痕讓白門旁的終端通了電，門把依然轉不動。 | The three marks gave the terminal by the White Gate electricity, and the door was still in motion. | The three marks power the terminal beside the white door, but the doorknob still won't turn. | 98 → 92 |
| 下一輪的晨光亮起時，黎琛又站在病房門口。 | In the next round of light, Li Chen stood at the door of the ward. | As morning comes around again, Li Chen is back at the ward door. | 66 → 64 |
| 不在睡覺的地方，不在畫畫的地方，在太陽公公坐下來的地方。 | Not where you sleep, not where you paint, where you sit down. | Not where I sleep, not where I draw, but where the sun sits down. | 61 → 65 |
| 中央出現兩扇門。藍門通往原始世界，白門通往空間 D 所在的世界。 | There are two doors in the center. The blue door leads to the original world, the white door to the world in which space D is located. | Two doors appear in the center. The blue door leads to the original world; the white door leads to the world of Space D. | 134 → 120 |
| 九十五……九十六……九十七……九十八……九十九…… | Ninety-five, ninety-six, ninety-eight, ninety-nine... | Ninety-five… ninety-six… ninety-seven… ninety-eight… ninety-nine… | 53 → 65 |
| 九十八、九十九……一百。 | Ninety-eight, ninety-nine hundred. | Ninety-eight, ninety-nine… one hundred. | 34 → 39 |
| 今天好開心！明天還要一起玩喔。 | Have a good day! We're going to play together tomorrow. | Today was so much fun! Let's play together again tomorrow. | 55 → 58 |
| 他 | Him. | Him | 4 → 3 |
| 他抬起手，掌心的「7」重新浮現。 | He lifts his hand and the palm of "7" reappears. | He raises his hand. The 7 reappears on his palm. | 48 → 48 |
| 以前訊號一斷，我就立刻再按一次。你先幫我看看這一個會去哪。 | Once the signal's off, I'll press it again. First, show me where this one is going. | I used to press it again as soon as the signal cut out. Help me see where this one goes first. | 83 → 94 |
| 但這裡有人住過。 | But there were people here who lived. | But someone has lived here. | 37 → 27 |
| 你們這樣，像在隔著門敲門。 | You're like, knockin' at the door. | It's like you're knocking on a door from opposite sides. | 34 → 56 |
| 你怎麼知道，這一次已經醒了？ | How do you know that this time you're awake? | How do you know you're really awake this time? | 44 → 46 |
| 你替她數完了。但你自己，還欠一個數字。 | You're done counting for her. But you owe yourself a number. | You finished counting for her. But you still owe yourself one number. | 60 → 69 |
| 你正站在時間的交叉口。三個時間，三枚錨點。 | You're standing at the intersection of time. Three times, three anchors. | You stand at the crossroads of time. Three points in time, three anchors. | 72 → 73 |
| 你留下了最早的記號。那我從最後面回你一聲。 | You left the earliest marks. Then I'll call you back from the end. | You left the earliest mark. I'll send an answer back from the very end. | 66 → 71 |
| 你的手心有一道污漬。 | There's a stain in your hand. | There's an ink stain on your palm. | 29 → 34 |
| 你終於給了她所有的今天，卻再也無法給她一個明天。 | You've finally given her all today, but you can't give her another tomorrow. | You finally gave her every today, but you can never give her a tomorrow. | 76 → 72 |
| 倒數從六十三開始。一百減六十三，剛好三十七。她數的，就是這裡的時間。 | The countdown starts at 63. One hundred and sixty-three, just thirty-seven. She's counting, here's the time. | The countdown began at sixty-three. One hundred minus sixty-three is exactly thirty-seven. Her counting is the time we have here. | 108 → 129 |
| 倒數歸零。病房的牆一面一面剝落，白光湧進來。 | The count is zero. The walls of the ward are torn and white. | The countdown reaches zero. The ward walls peel away one by one, and white light floods in. | 60 → 91 |
| 偵測到未登錄座標。世界編號：0。 | Not-in-board coordinates detected. World number: 0. | Unregistered coordinates detected. World ID: 0. | 51 → 47 |
| 入院原因：實驗事故　入院時間：03:47 | Reasons for admission: Experimental accident | Reason for admission: Lab accident    Time: 03:47 | 44 → 49 |
| 兩人交換研究紀錄，從控制台叫出兩條世界線。藍線是原始世界，紫線是空間 D。 | The two exchanged research records, calling out two world lines from the control platform. The Blue Line is the original world and the Purple Line is Space D. | They exchange research logs and display two worldlines on the console. Blue is the original world; purple is Space D. | 158 → 117 |
| 兩端樣本匣同時點亮。兩條世界線停止互相拉扯，只剩最初的錨點還連在一起。 | Both ends of the sample box are lit at the same time. The two world lines stop pulling each other, and only the initial anchors are connected. | Both sample cases light up at once. The two worldlines stop pulling apart; only the original anchor still links them. | 142 → 117 |
| 六十七沒亮。七十到七十九……全都沒有。 | Sixty-seven is not bright. Seventy-seven to seventy-nine none. | Sixty-seven didn't light up. Seventy through seventy-nine… none of them did. | 62 → 76 |
| 六月。今天爸爸陪我看完了整本繪本。他說明天還會來。這個月爸爸缺席：0 次。 | June. Dad finished the whole painting with me today. He said he'll be back tomorrow. Dad's absent from school: zero times. | June. Dad read the whole picture book with me today. He said he'll come tomorrow, too. Times Dad was absent this month: 0. | 122 → 122 |
| 共時性座標鎖定失敗 · 世界線偏離率 ∞ | • World-line deviation rate  ⁇  | Synchronicity coordinate lock failed · Worldline deviation rate: ∞ | 31 → 66 |
| 共時性座標鎖定失敗——世界線偏離率：∞ | Clock locking failed - World Line Departure Rate:  ⁇  | Synchronicity coordinate lock failed — Worldline deviation rate: ∞ | 53 → 66 |
| 共時性座標鎖定失敗。 | Synchronous coordinates failed to lock. | Synchronicity coordinate lock failed. | 39 → 37 |
| 共時性座標鎖定成功。 | The common-temporal coordinates were locked successfully. | Synchronicity coordinates locked. | 57 → 33 |
| 再次睜眼時，黎琛又站在病房門口。晨光與餐車都停在原來的位置。 | Once again, Li Chen stands at the door of the ward. The morning light and the dining car are parked in their original position. | When Li Chen opens his eyes again, he is back at the ward door. The morning light and meal trolley are exactly where they were. | 127 → 127 |
| 午餐送來。黎琛把繪本移到床頭，拉近餐桌。念念留了自己最喜歡的一口給他。 | Lunch. Li Chen took the painting to the bedside, pulled the table. He took his favorite bite. | Lunch arrives. Li Chen moves the picture book to the bedside and pulls the table closer. Nian-Nian saves her favorite bite for him. | 93 → 131 |
| 原來這扇門框能把記號交給下一個醒來的人。 | Turns out this door box will give the mark to the next person who wakes up. | So this doorframe can pass a mark to the next person who wakes up. | 75 → 66 |
| 原始世界線已確認。藥劑樣本傳輸完成。 | The original world line has been confirmed. | Original worldline confirmed. Drug sample transfer complete. | 43 → 60 |
| 另一個黎琛 | Another Li Chen | The other Li Chen | 15 → 17 |
| 另一個黎琛把手移到發送鍵上。 | The other one, Li Chen, moves his hand to the sender key. | The other Li Chen moves his hand to the send button. | 57 → 52 |
| 另一個黎琛消失了，黎念仍站在原地。 | Another Li Xin disappeared and Li Xin remained in place. | The other Li Chen disappears. Li Nian remains. | 56 → 46 |
| 另一條世界線。同一間房，擺設有些不同。另一個黎琛請十四歲的黎念站在門框旁量身高。 | There's another world line. There's something different about the same room. The other one has a 14-year-old Xiao Xin standing next to the door. | Another worldline. The same room, arranged a little differently. The other Li Chen asks fourteen-year-old Li Nian to stand by the doorframe so he can measure her height. | 144 → 169 |
| 只剩最後一個數字。黎琛張開嘴，聲音卡在喉嚨。 | There's only one number left. Li Sam opened his mouth and his voice was stuck in his throat. | Only one number remains. Li Chen opens his mouth, but the words catch in his throat. | 92 → 84 |
| 只有現在能進去。其他兩扇……還沒到時候。 | Only now. The other two are not yet there. | Only the present is accessible. The other two doors… it's not time yet. | 42 → 71 |
| 可她每一次叫我，我都會答應。 | But every time she calls me, I'll say yes. | But whenever she calls me, I'll answer. | 42 → 39 |
| 吃過午餐，餐盤撤走了。 | I had lunch and the plate was taken away. | After lunch, the tray is taken away. | 41 → 36 |
| 呼吸器 | Respirator. | Ventilator | 11 → 10 |
| 咦？爸爸今天已經來了！ | Dad's here today! | Huh? Dad's already here today! | 17 → 30 |
| 嗯。那是明天傳來的。 | Yeah. That's tomorrow. | Yes. It came from tomorrow. | 22 → 27 |
| 四分鐘，夠一個人死一次，也夠一個宇宙死一次。 | Four minutes, enough for one person to die, enough for one universe to die. | Four minutes. Enough for a person to die once, and for a universe to die once. | 75 → 78 |
| 四歲的黎念在木框內側留下三角刻痕。 | The four-year-old Li Xin left a triangulation on the inside of the wooden frame. | Four-year-old Li Nian leaves a triangular mark inside the wooden frame. | 80 → 71 |
| 四歲的黎念在窗台前畫畫。 | Four-year-old Leigh painted in front of the window stand. | Four-year-old Li Nian draws by the windowsill. | 57 → 46 |
| 回信把這扇門接到了更早的錨點。門後是我們走過的白廊，但有些東西已經換了位置。 | A letter was sent to the door to the earlier anchor. The door was behind the White Gallery, but something had been changed. | The reply connected this door to an earlier anchor. Beyond it is the white corridor we walked through, but some things have changed places. | 123 → 139 |
| 因為今天沒有加班。 | Because there is no overtime today. | Because I'm not working late today. | 35 → 35 |
| 壓進木門框的新痕跡仍在。 | New traces of pressure into the wood gate frame are still in place. | The new marks pressed into the wooden doorframe are still there. | 67 → 64 |
| 太陽一次次升起又落下。黎琛陪她看書、畫畫，坐在床邊等她睡著。病房的日曆始終停在同一天。 | The sun rises and falls. She is accompanied by her books, drawings, sitting by her bed, waiting for her to fall asleep. The calendar of the wards is always the same day. | The sun rises and sets again and again. Li Chen reads and draws with her and sits by her bed until she falls asleep. The calendar never moves beyond the same day. | 169 → 162 |
| 她把畫紙的最後一格留白。 | She left the last piece of the drawing paper white. | She leaves the last panel of her drawing blank. | 51 → 47 |
| 她抬頭。看著我。 | She looked up. Look at me. | She looks up. At me. | 26 → 20 |
| 她抬頭看了一次門，又低頭替畫上的蛋糕添了一根蠟燭。 | She looked up at the door once and put a candle on the cake on her head. | She looks up at the door, then adds another candle to the cake in her drawing. | 72 → 78 |
| 她每數出一個數字，就有一塊橋板亮起。 | Every time she counted a number, there was a bridge. | With every number she counts, a plank of the bridge lights up. | 52 → 62 |
| 她還來得及。 | She can still make it. | There's still time to save her. | 22 → 31 |
| 好。我在這裡收。 | Okay. I'll take it here. | All right. I'll receive it here. | 24 → 32 |
| 如果他沒來，那我就把他藏起來的盒子找出來，當作他來過。 | If he doesn't come, I'll find the box he hid and think of it as him. | If he doesn't come, I'll find the box he hid and pretend he was here. | 68 → 69 |
| 如果理論是對的……打開一條縫，拿到那個世界的藥劑樣本，回來注入—— | If the theory is right... open a stitch, get a sample of the world's medicine, come back and inject it... | If the theory is right… open a rift, retrieve a drug sample from that world, come back and administer it— | 105 → 105 |
| 實驗室的時鐘往前跳了一格。 | The clock at the lab jumped one point forward. | The laboratory clock ticks forward. | 46 → 35 |
| 實驗室的聲音消失了。原本兩條世界線淡去，螢幕浮出第三條線。 | The voice of the lab disappeared. The two world lines faded and the screen came out of line three. | The lab falls silent. The two worldlines fade, and a third appears on the screen. | 98 → 81 |
| 實驗室開始震動，兩條世界線往不同方向拉開。黎念指尖出現一道細細的裂縫。 | The lab started to vibrate, and two world lines were pulled in different directions. There was a fine crack on the fingertips of Li Xin. | The laboratory shakes as two worldlines pull apart. A fine crack appears at Li Nian's fingertips. | 136 → 97 |
| 對。後面還有很多、很多。就像明天一樣。 | Yeah. There's a lot back there, a lot. Just like tomorrow. | Yes. There are many, many more. Just like tomorrow. | 58 → 51 |
| 小女孩自己把彩帶貼了回去。 | The little girl put the ribbon back on herself. | The little girl sticks the ribbon back in place herself. | 47 → 56 |
| 帶著這張紙回去吧。現在的控制台還在等你。 | Take this paper with you. The control table is still waiting for you. | Take this paper back. The console in the present is still waiting for you. | 69 → 74 |
| 幾個月後，黎念的病情經醫療團隊治療後穩定下來。 | A few months later, Liao ' s condition stabilized after being treated by a medical team. | Several months later, Li Nian's condition stabilizes after treatment by the medical team. | 88 → 89 |
| 念兒，一百。爸爸來了。 | Reader, 100. Daddy's here. | Nian, one hundred. Dad's here. | 26 → 30 |
| 念兒，妳知道一百後面是什麼嗎？ | Reader, do you know what's behind a hundred? | Nian, do you know what comes after one hundred? | 44 → 47 |
| 念兒，我想把這一頁留給妳寫。 | Son, I'd like to leave this page for you. | Nian, I'd like to leave this page for you to write. | 41 → 51 |
| 念兒，是真的。爸爸在這裡。 | Ren, it's true. Daddy's here. | Nian, I'm real. Dad's here. | 29 → 27 |
| 念兒，這個世界是妳數出來的。妳一直在等的，不只是我。 | Son, you counted the world. You've been waiting, not just me. | Nian, you counted this world into existence. It wasn't just me you were waiting for. | 61 → 84 |
| 我不數了。我陪著你。 | I don't count. I'm with you. | I won't count anymore. I'll stay with you. | 28 → 42 |
| 我不知道今天是第幾次了。一百次？一千次？ | I don't know how many times today. A hundred times? A thousand times? | I've lost count of how many times I've lived today. A hundred? A thousand? | 69 → 74 |
| 我也不知道。每次替她說完一百，我就會被帶走。再醒來時，又聽見她說「一」。 | I don't know. Every time I finish a hundred for her, I'll be taken away. And when I wake up, I hear her say, "One." | I don't know either. Every time I say one hundred for her, I'm taken away. When I wake up again, I hear her say 'one.' | 115 → 118 |
| 我以前只會叫妳再等一下。這次換我等。 | I used to tell you to wait. This time I'll wait. | I used to always tell you to wait a little longer. This time, I'll wait. | 48 → 72 |
| 我以為會痛。但沒有。只有……安靜。 | I thought it would hurt. No. Just... be quiet. | I thought it would hurt. But it didn't. There was only… silence. | 46 → 64 |
| 我以為，找到她已經好起來的世界，就能把結果帶回來。 | I thought if I found her world that was better, I'd bring back the results. | I thought that if I found a world where she had recovered, I could bring the result back. | 75 → 89 |
| 我來說 | I'll do it. | I'll say it | 11 → 11 |
| 我只是怕等一下，沒有人記得我們今天做了什麼。 | I'm just afraid to wait. No one remembers what we did today. | I just worry that in a moment, no one will remember what we did today. | 60 → 70 |
| 我在。實驗結束了。請醫療組來取樣本。 | I'm here. The experiment is over. The medical team is here to sample the book. | I'm here. The experiment is over. Send the medical team to collect the sample. | 78 → 78 |
| 我女兒呢？黎念在哪裡？ | Where's my daughter? Where's Niu? | Where's my daughter? Where's Li Nian? | 33 → 37 |
| 我帶過。每天。只在她數數的時候。 | I did. Every day. Only when she counted. | I did. Every day. Only while she was counting. | 40 → 46 |
| 我數到一百你沒來，我就自己醒啦。 | On the count of a hundred, I woke up without you. | I counted to one hundred and you didn't come, so I woke up myself! | 49 → 66 |
| 我數到三。一、二、三。 | I'll count to three. One, two, three. | I counted to three. One, two, three. | 37 → 36 |
| 我數過了。從我按下啟動鍵到現在，大概……四分鐘。 | I've counted. From the time I pressed the start button until now, about four minutes. | I've been counting. Since I pressed the activation button, it's been… about four minutes. | 85 → 89 |
| 我是她想要的那個爸爸。七歲那一天，她……不想留下那一天。 | I was the father she wanted. The day she was seven, she didn't want to stay that day. | I'm the father she wished for. On the day she turned seven, she… didn't want that day to end. | 85 → 93 |
| 我是黎琛。念念的爸爸。她數到一百的時候，我就會來。 | I'm Li Chen. I'll be there when she counts to 100. | I'm Li Chen. Nian-Nian's father. When she counts to one hundred, I come back. | 50 → 77 |
| 我本來要沿著病房的門牌找她。可這一輪，我想把地圖收起來。 | I was going to look for her along the door signs of the ward. But this time, I'd like to put the map away. | I was going to follow the ward numbers to find her. But this time, I want to put the map away. | 106 → 94 |
| 我現在記得啊。你幫書裡那隻熊配音，難聽死了。 | I remember it now. The bear in your book sounds terrible. | I remember now! Your bear voice was awful. | 57 → 42 |
| 我的字，寫給還沒讀到它的我。 | My handwriting to me that hasn't read it yet. | My handwriting, addressed to the me who hasn't read it yet. | 45 → 59 |
| 所以那組數字，從來沒有人寫下過。 | So the numbers were never written down. | So nobody ever wrote those numbers in the first place. | 39 → 54 |
| 手背的灼傷回來了。控制台旁多出淡藍色液體樣本管。 | The burns on the back of the hand came back. There were light blue liquid sample tubes on the control table. | The burns on the back of his hand return. A tube of pale blue liquid sits beside the console. | 108 → 93 |
| 抱住她，不說 | Hold her. Don't say anything. | Hold her without speaking | 29 → 25 |
| 指縫夾著一張探病許可證。 | A visitation permit is attached to the finger. | A visitor's pass is tucked between my fingers. | 46 → 46 |
| 掉下來的彩帶折成一個三角，她照著它，在木框內側劃下一道記號。 | The tape fell into a triangle, and she followed it and drew a mark on the inside of the wooden frame. | The fallen ribbon is folded into a triangle. Following its shape, she scratches a mark inside the wooden frame. | 101 → 111 |
| 掌心的 7 消失了。玻璃上的倒影，站在另一個黎琛站過的位置。 | The palm seven is gone. The reflection on the glass stands in another position at Lishan. | The 7 on his palm disappears. His reflection stands where the other Li Chen once stood. | 89 → 87 |
| 探視對象：黎念 | Visitee: Li Xin | Patient to visit: Li Nian | 15 → 25 |
| 控制台吐出最後一段實驗紀錄。 | The Console spits out the last experimental record. | The console prints the final experiment log. | 51 → 44 |
| 推開門的一瞬間，來自現在與未來的物品化成細灰。 | The moment when the door was opened, things from the present and from the future were turned into dust. | The instant the door opens, items from the present and future turn to fine ash. | 103 → 79 |
| 收斂率 100% · 錨點已鎖定 | Reconciling rate 100% anchor locked | Convergence rate: 100% · Anchor locked | 35 → 38 |
| 數到一百，世界就會收走那個來了的人。我已經數不清被收走過幾次。 | On the count of a hundred, the world will take the man who came. I can't count how many times. | When she reaches one hundred, the world takes away whoever came. I've lost count of how many times it has taken me. | 94 → 115 |
| 新痕疊在一個更淺的舊三角上。終端閃過 T−3 的生日窗台，四歲的黎念手邊有一截折成三角的彩帶。 | New marks are stacked on a lighter, old triangle. The terminal flashes through the T-3 birthday window, with a four-year-old trajectories in a triangulation ribbon. | A new mark overlaps a fainter old triangle. The terminal flashes to the birthday windowsill at T−3, where four-year-old Li Nian has a ribbon folded into a triangle. | 164 → 164 |
| 日光漸暗。黎琛把這一天寫進《陪伴日記》第六頁。 | The sun is getting darker. Li Chen wrote this day on page 6 of the Accompaniment Journal. | As daylight fades, Li Chen writes about the day on page six of the Time Together Diary. | 89 → 87 |
| 明天也會來。妳要從哪一頁開始？ | Tomorrow, too. Which page do you want to start? | I'll come tomorrow, too. Which page shall we start with? | 47 → 56 |
| 是我跟她說的。數到一百，爸爸就會回來。後來我每次來，她都還在數。 | I told her. On the count of a hundred, Dad'll be back. And every time I come, she's counting. | It was me who told her: count to 100 and Dad will come back. Every time I came back, she was still counting. | 93 → 108 |
| 時間變慢，黎念伸出手。 | Time is slowing down, Le Xin reaches out his hand. | Time slows. Li Nian reaches out. | 50 → 32 |
| 晨光落進病房，餐車還在門外。念念先把繪本塞到黎琛手裡。 | The morning light falls into the ward, and the dining car is still outside the door. | Morning light spills into the ward. The meal trolley is still outside. Nian-Nian slips the picture book into Li Chen's hands. | 84 → 125 |
| 最遠處有實驗室的門，門上的時鐘停在 03:47。 | There's a lab door as far away as the clock on the door stops at 03:47. | At the far end stands the laboratory door. Its clock is stopped at 03:47. | 71 → 73 |
| 未來的黎琛從《陪伴日記》第六頁的夾層找到這張拓印紙。第六頁本身仍然是空白的。 | The future Li Chen found this pamphlet from the folder on page 6 of the Accompaniment Journal. Page 6 itself is still blank. | The future Li Chen finds the rubbing tucked into page six of the Time Together Diary. The page itself is still blank. | 124 → 117 |
| 歡迎回來，黎琛。 | Welcome back, Lishan. | Welcome back, Li Chen. | 21 → 22 |
| 正在辨識原始世界。請通過三處錨點。 | Identifying the original world. Please go through three anchors. | Identifying the original world. Pass all three anchors. | 64 → 55 |
| 每一行的最後，都有幾個小黑點……是她數出來的。 | At the end of each line, there were a few little black spots... she counted them. | At the end of each line are tiny black dots… she counted them. | 81 → 62 |
| 注意：個人身上的記錄，不受物品規則限制。 | N.B. Records on individuals are not subject to object rules. | Note: Records on the body are exempt from the item rule. | 60 → 56 |
| 為什麼有兩個爸爸？ | Why two dads? | Why are there two Dads? | 13 → 23 |
| 照片背面 | On the back of the photo. | Back of the photo | 25 → 17 |
| 父女牽手走出醫院，天空沒有裂縫。 | The father and daughter took their hands out of the hospital and there was no crack in the sky. | Father and daughter walk out of the hospital hand in hand. There are no cracks in the sky. | 95 → 90 |
| 爸爸讓妳等了這麼久。 | Dad made you wait so long. | I'm sorry I kept you waiting so long. | 26 → 37 |
| 爸爸！你又加班到忘了時間？ | Dad, you're working late again? | Dad! Did you lose track of time working late again? | 31 → 51 |
| 爸爸，你抱得好緊。 | Dad, you're holding tight. | Dad, you're holding me so tight. | 26 → 32 |
| 爸爸，如果我再數一下，你們是不是又要走了？ | Dad, if I count again, are you leaving again? | Dad, if I count one more number, will you both leave again? | 45 → 59 |
| 爸爸，我都這麼大了，你還要量喔？ | Dad, I'm so old, you want to measure it? | Dad, I'm already this old! Do you still have to measure me? | 40 → 59 |
| 爸爸，這些是你畫的嗎？ | Dad, did you paint these? | Dad, did you draw these? | 25 → 24 |
| 牆上的生日彩帶掉了一角。 | The birthday ribbon on the wall dropped a corner. | One corner of the birthday ribbon has come loose. | 49 → 49 |
| 玻璃又映出 T+7 的日記。第六頁夾著一張三角拓印。病房的日曆仍停在今天，黎念也仍是七歲。 | The glass displays a journal of T+7. The sixth page is covered with a triangulation. The calendar of the ward is still today. | The glass shows the T+7 diary again. A rubbing of the triangle is tucked into page six. The calendar is still stuck on today, and Li Nian is still seven. | 125 → 153 |
| 玻璃閃過剛才重排的片段，停在黎念畫的最後一格。兩個人都在床邊。再一閃，只剩黎琛的倒影。 | The glass flashes past the footage that was rehearsed and stops at the last frame of the painting. Both of them are by the bed. One flash, only the reflection of Li Xing. | The glass flashes through the reordered scenes, stopping on the last panel of Li Nian's drawing. Both are by the bed. Another flash, and only Li Chen's reflection remains. | 170 → 171 |
| 現在只能被選擇。 | It's the only choice now. | Only the present can be chosen. | 25 → 31 |
| 用鉛筆和拓印紙拓印床底板的刻痕。紙上逐漸浮現四個數字：0 3 4 7。下面還刻著：「刻給還沒出生的我們。」 | And the marks on the bottom of the bed are painted with pencils and paper. Four numbers are gradually appearing on the paper: zero, three, four, seven. And the following is engraved, "Let us carve to the unborn." | Use the pencil and rubbing paper to copy the marks on the bedboard. Four digits emerge: 0 3 4 7. Beneath them: 'For us, before we were born.' | 212 → 141 |
| 當前觀測者：黎琛。剩餘迴圈次數：∞。 | Current observer: Li Chen. Remaining loops:  ⁇ . | Current observer: Li Chen. Remaining loops: ∞. | 48 → 46 |
| 瘋狂水世界 啟動！ | Crazy Water World, start! | Crazy Water World: Activate! | 25 → 28 |
| 監測儀響了一聲。三個人隨著白光墜進 03:47。 | The monitor rang. Three people fell with the white light in 03:47. | The monitor beeps once. All three fall into 03:47 with the white light. | 66 → 71 |
| 睡覺的地方……畫畫的地方……太陽坐下來的地方。 | The place to sleep the place to paint the place where the sun sits down. | Where she sleeps… where she draws… where the sun sits down. | 72 → 59 |
| 破舊的兒童房。 | Old children's rooms. | A worn-down child's room. | 21 → 25 |
| 空間 D — 收斂率 100% | Space D - Collection Rate 100% | Space D — Convergence rate: 100% | 30 → 32 |
| 空間 D 分裂成三個互相連動的房間。打開白色的門。 | Space D splits into three interconnected rooms. Opens the white door. | Space D has split into three interconnected rooms. Open the white door. | 69 → 71 |
| 空間 D 收斂完成。外來觀測者已移除。 | Space D retreat complete. External observers removed. | Space D convergence complete. External observer removed. | 53 → 56 |
| 空間 D 收斂率重置 · 倒數 100 | Space D Reset Retrieval . Last 100 | Space D convergence reset · Countdown: 100 | 34 → 42 |
| 空間 D 收斂率：0%。錨點已重新建立。 | Space D collection rate: 0%. The anchor point has been recreated. | Space D convergence rate: 0%. Anchor re-established. | 65 → 52 |
| 空間 D 收斂，他的手穿過黎念的手，被世界收走。 | Space D. Condensed, his hand passed through Le Xin's hand, and the world took it away. | Space D converges. His hand passes through Li Nian's, and the world takes him away. | 86 → 83 |
| 窗台的生日彩帶動了一下。第一處錨點在黎琛腳下亮起。 | The birthday color on the window stand drives a little bit. The first anchor is lit under the foot of Li Chen. | The birthday ribbon at the windowsill stirs. The first anchor lights up beneath Li Chen's feet. | 110 → 95 |
| 窗外有陽光。黎念跳下床抱住黎琛，窗玻璃上沒有裂縫，也沒有倒數。 | There's sunlight outside the window. Li Xing jumps off the bed and holds on to Li Xing without cracks or countdowns on the window. | Sunlight shines through the window. Li Nian jumps off the bed and hugs Li Chen. There are no cracks or countdowns on the glass. | 130 → 127 |
| 第一次觀測，開始。 | First observation, start. | First observation: Begin. | 25 → 25 |
| 第一章那扇門後面的地方。 | Chapter one, behind that door. | The place beyond the door in Chapter 1. | 30 → 39 |
| 第三聲一響，水車倒著轉了半圈。牆上的鐵閘抬了起來，鹹風把病房的指示圖吹到黎琛腳邊。 | And the third sound, the water truck turned half a circle upside down. The gate was lifted up on the wall and the salty wind blew the chart of the ward to the foot of Li. | At the third sound, the waterwheel turns half a revolution backward. The iron gate lifts, and a salty gust blows the ward map to Li Chen's feet. | 170 → 144 |
| 第二章錨點已對齊。重新載入空間 D。 | Chapter 2 is aligned. Reload space D. | Chapter 2 anchors aligned. Reloading Space D. | 37 → 45 |
| 第八拍收到最後一聲回音。藍台回傳確認，兩座控制台都亮了起來。 | The 8th shot received the last echo. Blue counter echo confirmed that both control stations were on. | The final echo arrives on beat eight. The blue console sends its confirmation, and both consoles light up. | 100 → 106 |
| 紙上的蠟筆筆跡消失了。門框上的舊刻痕卻沒有變。 | The crayons on the paper are gone. The old marks on the door frame have not changed. | The crayon marks on the paper are gone. The old marks on the doorframe remain. | 84 → 78 |
| 紫線繞回原處，紫色控制台空了第七格。另一個黎琛低頭看見黎琛的掌心。 | The purple line goes back to where it was, and the purple control table is empty. The other one, Li Chen, looks down and sees Li Chen's palm. | The purple line loops back. The seventh slot on the purple console is empty. The other Li Chen notices Li Chen's palm. | 141 → 118 |
| 繪本翻回第一頁，畫紙和日記第六頁都一片空白。玻璃上的蠟屑消失了，日曆停在同一天。 | The drawings turn back to the first page, and the drawing paper and the sixth page of the diary are blank. The waxes on the glass disappear and the calendar stops on the same day. | The picture book is back on its first page. The drawing paper and page six of the diary are blank. The wax is gone from the glass, and the calendar is stuck on the same day. | 179 → 173 |
| 船長才數到一，黎琛已經解開繩結。黃帆吃滿了風，木筏離開機房。 | The captain only counted one, and Li Chen has untied the knots. The yellow sails are full of wind and the raft leaves the engine room. | Before the captain can count past one, Li Chen unties the rope. The yellow sail catches the wind, and the raft leaves the engine room. | 134 → 134 |
| 藥劑樣本雙向傳輸完成。等待原始錨點解除。 | Two-way transmission of the drug sample is complete. | Two-way sample transfer complete. Awaiting release of the original anchor. | 52 → 74 |
| 螢幕全部熄滅。重新亮起時，兩塊螢幕映出兩片不同的天空。 | The screens are all out. When they reboot, two different pieces of the sky are shown. | All the screens go dark. When they light up again, two different skies appear. | 85 → 78 |
| 螢幕詢問是否重新開啟共時性通道。黎琛按下關閉鍵，拿起樣本。 | The screen asks if the common-temporal channel should be reopened. Li Sam presses to close and takes the sample. | The screen asks whether to reopen the synchronicity channel. Li Chen presses close and picks up the sample. | 112 → 107 |
| 訊號仍比預期晚到。控制台把三個時點投在同一扇木門框上。 | The signal still arrives later than expected. | The signal still arrives late. The console projects three points in time onto the same wooden doorframe. | 45 → 104 |
| 警告：偵測到時間迴圈。 | Warning: Time return detected. | Warning: Time loop detected. | 30 → 28 |
| 護士 | Nurse. | Nurse | 6 → 5 |
| 護士姐姐說你又在加班。 | Nurse sister says you're working late again. | The nurse says you're working late again. | 44 → 41 |
| 護士頓了一下，說她這就去請醫師。黎琛轉頭查看床邊的資料卡。 | The nurse went down and said she was going to get a doctor. Li Chen turned around and looked at the information card by the bed. | The nurse pauses, then says she'll fetch the doctor. Li Chen turns to the information card beside his bed. | 128 → 106 |
| 讓他說 | Let him speak. | Let him say it | 14 → 14 |
| 走到床邊 | Go to the bed. | Approach the bed | 14 → 16 |
| 身後傳來女兒的聲音： | The sound of the daughter from behind: | His daughter's voice comes from behind: | 38 → 39 |
| 返回後將永久失去跨世界觀測能力。 | On return, trans-world observation capabilities will be permanently lost. | Returning will permanently disable cross-world observation. | 73 → 59 |
| 迴圈起點：不存在。 | The starting point of the loop: does not exist. | Loop origin: None. | 47 → 18 |
| 這一次，他說明天見。明天真的來了。 | This time, he said I'll see you tomorrow. Tomorrow really comes. | This time, he said, 'See you tomorrow.' And tomorrow really came. | 64 → 65 |
| 這個世界，重新開始了。你，還在裡面。 | The world, it's starting again. You, it's still inside. | This world has started over. And you're still inside it. | 55 → 56 |
| 這個房間的電燈線路壞掉了，必須先重新接好。 | The light line in this room is broken and must be reconnected. | The lighting circuit is broken. It needs to be reconnected first. | 62 → 65 |
| 這台機器還能濾出兩壺水。我有一張筏子，你要上船嗎？ | This machine can filter two pots of water. I have a raft. Do you want to get on board? | This machine can filter two more jugs of water. I've got a raft. Coming aboard? | 86 → 79 |
| 這是啟動之前的那一分鐘。看看那張紙是不是也到了。 | This is the minute before the start. Let's see if that piece of paper has arrived. | This is the minute before activation. See if that piece of paper arrived too. | 82 → 77 |
| 這是我寫的。但我不記得寫過。 | I wrote it. But I don't remember. | I wrote this. But I don't remember writing it. | 33 → 46 |
| 這裡是念念的病房。可是空間在碎。 | This is the ward of reading. But space is breaking. | This is Nian-Nian's ward. But space is breaking apart. | 51 → 54 |
| 這裡有字。但磨得太淡了，看不清。 | Here's the word. But it's too thin to see. | There's writing here, but it's too worn to read. | 42 → 48 |
| 那一分鐘真的留下來了。她在第六頁寫了「我聽見了」。 | That minute was really left behind. She wrote "I hear you." | That minute really stayed. On page six, she wrote, 'I heard it.' | 59 → 64 |
| 錨點驗證通過。 | The anchor is authenticated. | Anchor verification passed. | 28 → 27 |
| 錨點驗證：請輸入她在三個時間的年紀。 | anchor: Please enter her age at three times. | Anchor verification: Enter her age at all three points in time. | 44 → 63 |
| 錨點：已鎖定 | anchor: locked | Anchor: Locked | 14 → 14 |
| 門外傳來第一聲敲門。 | The first knock came from outside. | A first knock comes from outside the door. | 34 → 42 |
| 門外傳來第二聲敲門。 | There's a second knock outside. | A second knock comes from outside the door. | 31 → 43 |
| 門外的身影化成一點光。病房裡，黎念重新睜開眼睛。 | The body outside the door becomes a little light. In the ward, Li Xin opens his eyes again. | The figure beyond the door dissolves into a point of light. Inside the ward, Li Nian opens her eyes again. | 91 → 106 |
| 門外，他靠在牆邊，隔著玻璃輕輕搖頭，又點了點頭。 | Outside the door, he leaned against the wall, shaking his head lightly through the glass and noding his head. | Outside the door, he leans against the wall, gently shakes his head through the glass, then nods. | 109 → 97 |
| 門框內側還有看過的身高刻痕，和一行熟悉的字跡：「如果妳忘了昨天，把今天刻在這裡。」 | And there are marks on the inside of the door that have been seen, and a line of familiar writings: "If you forget yesterday, carve it here today." | The old height marks are still inside the doorframe, along with familiar handwriting: 'If you forget yesterday, carve today here.' | 147 → 130 |
| 門框內沿浮出三個可以依序壓印的圖案。 | Three patterns that can be printed in sequence appear along the door frame. | Three patterns emerge along the inside edge of the doorframe, ready to be imprinted in order. | 75 → 93 |
| 門牌 307 亮起。病房外的空椅子落到地上，指出下一個安全平台。 | The empty chair outside the ward falls to the ground and points to the next security platform. | Room number 307 lights up. The empty chair outside the ward drops to the ground, indicating the next safe platform. | 94 → 115 |
| 門認得九十七！爸爸，這裡的鐘還沒走到三點四十七分。 | Door knows 97! Dad, the clock here hasn't reached 3:47. | The door recognizes ninety-seven! Dad, the clock here hasn't reached 3:47 yet. | 55 → 78 |
| 開關卡了一下。濾芯亮起，接水的空杯裡落下三滴水。 | The switch's on. The filter's on and three drops of water drop in the empty cup. | The switch catches for a moment. The filter lights up, and three drops fall into the empty cup. | 80 → 95 |
| 閘門外是一整片海。漂流船長拉了拉腰上的繩子，一張掛著黃帆的木筏順著浪靠過來。 | Outside the gate is an entire sea. The drifting captain pulls ropes on his waist, and a raft with yellow sails follows the waves. | Beyond the gate lies an open sea. The captain tugs his rope, and a raft with a yellow sail drifts toward them. | 129 → 110 |
| 陪伴日記 | Accompaniment journal | Time Together Diary | 21 → 19 |
| 陽光照進病房。黎琛張開眼睛，手背插著輸液管，床邊監測儀規律地響著。 | Sunshine comes into the ward. Li Sam opens his eyes, his hands are in the tub, and the bedside monitors are regularly ringing. | Sunlight streams into the ward. Li Chen opens his eyes, an IV in the back of his hand. The bedside monitor beeps steadily. | 126 → 122 |
| 雙向校準完成。正在傳送藥劑樣本與實驗資料。 | Bidirectional calibration is complete. | Two-way calibration complete. Transmitting drug samples and experimental data. | 38 → 78 |
| 霧堵住了橋下的視線。遠處，一扇門透出微光。 | The fog blocked the view under the bridge. Far away, a door opened up a light. | Fog obscures the view beneath the bridge. A door glimmers in the distance. | 78 → 74 |
| 餐盤撤走了。念念這才把畫紙攤上桌，畫了一棵樹。她拿著蠟筆靠向窗邊，玻璃沾了一點蠟。 | The plate was removed. That's why she put the paper stand on the table and drew a tree. She took the crayons to the window, and the glass was waxed a little. | With the tray gone, Nian-Nian spreads out her drawing paper and draws a tree. She leans toward the window with a crayon, leaving a little wax on the glass. | 157 → 155 |
| 黎先生？您終於醒了。 | Mr. Neff? You're awake. | Mr. Li? You're finally awake. | 23 → 29 |
| 黎工程師！收到請回答！醫院正在進行緊急處置—— | Engineer Lai, come in. The hospital is in the process of emergency disposal. | Engineer Li! Do you copy? The hospital is providing emergency treatment— | 76 → 72 |
| 黎工程師！請回答！ | Engineer Lai, come in! | Engineer Li! Do you copy? | 22 → 25 |
| 黎工程師，醫院來電。黎念患者的生命維持系統出現波動，建議您—— | Engineer Lil, call from the hospital. | Engineer Li, the hospital called. Li Nian's life-support system is unstable. They advise you to— | 37 → 96 |
| 黎念在日記空白的第六頁寫下：「今天是爸爸陪我的第一天。」 | Lai wrote on page 6 of his diary, "Today is my first day with my father." | On the blank sixth page of the diary, Li Nian writes: 'Today is the first day Dad spent with me.' | 73 → 97 |
| 黎念坐在床上——不是躺著。穿自己的衣服，腿上放著繪本。 | Sitting on couches, not lying down, wearing their own clothes, with their drawings on their legs. | Li Nian is sitting up in bed—not lying down. She's wearing her own clothes, a picture book on her lap. | 97 → 102 |
| 黎念從床上跳下來，伸手朝黎琛跑來。你要怎麼做？ | Li Xing jumped out of bed and reached for Li Xing. What are you going to do? | Li Nian jumps off the bed and runs toward Li Chen with her arms outstretched. What do you do? | 76 → 93 |
| 黎念感到困惑。 | Li Xin is confused. | Li Nian looks confused. | 19 → 23 |
| 黎念抱住另一個黎琛，兩人牽著手走向白門。 | Li Xin held another Li Chen and took his hand to the White Gate. | Li Nian hugs the other Li Chen. Hand in hand, they walk toward the white door. | 64 → 78 |
| 黎念用手指各敲一下回信上的兩個點。 | Li Xin hit the two points of the letter with his fingers. | Li Nian taps each of the two dots on the reply with her finger. | 57 → 63 |
| 黎琛下意識要接著數。這一次，他把那個字嚥了回去。 | He's going to have to count it. This time, he swallowed the word back. | Li Chen instinctively starts to count along. This time, he swallows the word. | 70 → 77 |
| 黎琛伸手去接，黎念先握住兩個爸爸的手。 | Li Chen reached out to pick up and Li Xin held the hands of two dads first. | Li Chen reaches out, but Li Nian takes both fathers' hands first. | 75 → 65 |
| 黎琛低頭看了看空空的掌心，慢慢握住門把。 | Li Chen bowed his head and looked at the empty palm, slowly holding the door. | Li Chen looks at his empty palm and slowly grips the doorknob. | 77 → 62 |
| 黎琛回到原始實驗室。 | Li Chen goes back to the original lab. | Li Chen returns to the original laboratory. | 38 → 43 |
| 黎琛在一片漆黑的淺水裡醒來，水面映不出他的臉。遠處有三扇門。 | Li Chen woke up in a dark shallow water and the water couldn't see his face. There were three doors far away. | Li Chen wakes in dark, shallow water. His face has no reflection. Three doors stand in the distance. | 109 → 100 |
| 黎琛從書桌上拿起《陪伴日記》。 | Li Chen took the Accompanied Diaries from the desk. | Li Chen picks up the Time Together Diary from the desk. | 51 → 55 |
| 黎琛把掌心的 7 貼上讀取區。缺失的第七格補齊了，世界線延伸到第八格。 | Li Chen put the palm 7 onto the reading area. The missing seventh was completed, and the world line was extended to the eighth. | Li Chen presses the 7 on his palm against the reader. The missing seventh slot fills, and the worldline extends to the eighth. | 127 → 126 |
| 黎琛拿起美工刀，在床板底部一筆一筆刻下：0 3 4 7。 | Li Chen took the knife and made a cut at the bottom of the bedboard: 03,47. | Li Chen takes the utility knife and carves four digits into the underside of the bedboard: 0 3 4 7. | 75 → 99 |
| 黎琛推開房門。刺眼的陽光湧進來，把女孩的臉遮住。她朝他伸出手。 | Li Sheng pushed the door open. The bright sun came in and covered the girl's face. She extended her hand to him. | Li Chen opens the door. Blinding sunlight floods in, obscuring the girl's face. She reaches out to him. | 112 → 103 |
| 黎琛推開終於有了重量的門。有人透過廣播喊他的名字。 | Li Chen pushed the door with the weight at last. His name was called on the radio. | Li Chen pushes open the door, which finally has weight. Someone calls his name over the radio. | 82 → 94 |
| 黎琛摺起指示圖，踏上木筏。他伸手接過船長遞來的舵柄。 | Li Chen turned up the chart and set foot on the raft. He reached out to the handle of the ship's captain. | Li Chen folds the map and steps onto the raft. He takes the tiller from the captain. | 105 → 84 |
| 黎琛攤開手。墨水暈成一團，只留下一個 7。 | Li Sam spreads his hand. The ink swollen, leaving only one seven. | Li Chen opens his hand. The ink has blurred, leaving only a 7. | 65 → 62 |
| 黎琛替故事裡的熊配音。念念笑得差點把書翻掉。 | Li Chen spelled the bear in the story. She almost flipped the book. | Li Chen voices the bear in the story. Nian-Nian laughs so hard she nearly drops the book. | 67 → 89 |
| 黎琛替黎念說出一百。 | Li Chen said 100 for Li Xin. | Li Chen says one hundred for Li Nian. | 28 → 37 |
| 黎琛的輪廓慢慢變白。他的手從黎念的手中穿了過去。 | The contours of Li Chen became white. His hand passed through from Li Xin's hand. | Li Chen's outline slowly turns white. His hand passes through Li Nian's. | 81 → 72 |
| 黎琛笑了一聲。黎念翻到下一頁。白門背後傳來一聲輕輕的敲擊。 | Li Xin smiled. Le Xin turned to the next page. A soft knock was passed on the back of the white door. | Li Chen laughs. Li Nian turns the page. A faint knock comes from behind the white door. | 101 → 87 |
| 黎琛認出自己先前留下的 03:47 刻痕。三個時點能沿著同一個錨點接起來。 | Li Chen recognizes his previous 03:47 marks. Three points can be connected along the same anchor. | Li Chen recognizes the 03:47 mark he left earlier. All three points in time can be linked through the same anchor. | 97 → 114 |
| 黎琛走向病房門口，腳步聲停了。 | Li Chen went to the door of the ward and the sound of his feet stopped. | Li Chen walks toward the ward door. His footsteps stop. | 71 → 55 |
| 黎琛走進藍門。兩扇門同時關閉。 | Li Chen walked into the blue door. Two doors were closed simultaneously. | Li Chen steps through the blue door. Both doors close at once. | 72 → 62 |
| 黎琛踩上第一塊地磚，身後的磚沉進水裡。 | Li Shen stepped on the first brick and the brick behind him sank into the water. | Li Chen steps onto the first tile. The tiles behind him sink into the water. | 80 → 76 |
| 黎琛蹲下接住女兒。 | Li Chen, get down and catch her daughter. | Li Chen crouches down and catches his daughter. | 41 → 47 |
| 黎琛返回深層實驗室。時間 03:47。 | Li Xing returns to the Deep Laboratory. Time 03:47. | Li Chen returns to the deep laboratory. Time: 03:47. | 51 → 52 |
| 黎琛退到門口，手搭上門把。 | Le Sam back to the door and put his hand on the door. | Li Chen backs toward the door and rests his hand on the doorknob. | 53 → 65 |
| 黎琛闔上電腦，拿起外套，和黎念並肩走出房間。 | Li Xiao's computer, pick up his coat and walk out of the room side by side. | Li Chen closes his laptop, grabs his coat, and walks out beside Li Nian. | 75 → 72 |
| 黎琛關上了門。門內的聲音又開始數。直到他轉身，世界已經鎖死了那扇門。 | Lishan closed the door. The sound inside the door started counting again. Until he turned around, the world had locked the door. | Li Chen closes the door. The voice inside starts counting again. By the time he turns away, the world has sealed the door shut. | 128 → 127 |
| 黎琛關掉手機，在曾經空過許多次的椅子上坐下。 | Li Chen turned off his cell phone and sat down on a chair that had been empty many times. | Li Chen turns off his phone and sits in the chair that has been empty so many times. | 89 → 84 |
| 黎琛鬆開門把，回到病房。 | Le Samson open the door and go back to the ward. | Li Chen lets go of the doorknob and returns to the ward. | 48 → 56 |
| 黑屏，水滴落下。 | Black screen, drop water. | Darkness. A drop of water falls. | 25 → 32 |

### 場景配置及 HUD（60 筆）

| 中文原文 | 原英文 | 建議英文 | 字元數（原→新） |
|---|---|---|---|
| 307 病房 | 307 Wards | Room 307 | 9 → 8 |
| 307病房 Background Placeholder | 307, Background Placeholdr. | Room 307 Background Placeholder | 27 → 31 |
| Space A / 病房 | Space A/ Ward | Space A / Ward | 13 → 14 |
| Space B / 工作區 | Space B/ Workspace | Space B / Workspace | 18 → 19 |
| T+0 ・ 現在 | T+0. Now. | T+0 · Present | 9 → 13 |
| T+0／307病房 | Room T+0/307 | T+0 / Room 307 | 12 → 14 |
| T+7 ・ 未來 | T+7. Future. | T+7 · Future | 12 → 12 |
| T+7／307病房 | T+7/307 Ward | T+7 / Room 307 | 12 → 14 |
| T-3 ・ 過去 | T-3. Over there. | T-3 · Past | 16 → 10 |
| T-3／307病房 | T-3/307 Ward | T-3 / Room 307 | 12 → 14 |
| 三〇七病房｜沒有明天的世界 | There's no tomorrow's world in Ward 307. | Room 307 \| A World Without Tomorrow | 40 → 35 |
| 世界線偏離率 | World Line Departure Rate | Worldline Deviation | 25 → 19 |
| 世界線合併 | World Line Merger | Worldline Merge | 17 → 15 |
| 偏移的白廊 | Offset White Gallery | Displaced White Corridor | 20 → 24 |
| 像素房 | Pixels Room | Pixel Room | 11 → 10 |
| 共時性座標鎖定 | Timewise Lock | Synchronicity Coordinate Lock | 13 → 29 |
| 出口門 Placeholder | Placeholder. | Exit Door Placeholder | 12 → 21 |
| 前往D空間 | To D-space. | Go to Space D | 11 → 13 |
| 匣中訊號 | Signal in Tray | Signal in the Box | 14 → 17 |
| 四歲黎念 | I'm 4 years old. | Li Nian, Age 4 | 16 → 14 |
| 回聲時間標記 | Echo Time Mark | Echo Timestamp | 14 → 14 |
| 回聲門錨點 | Echo door anchor. | Echo Door Anchor | 17 → 16 |
| 地板裂隙 | The crack on the floor. | Floor Rift | 23 → 10 |
| 坍縮剩餘 | Collapse surplus | Collapse Remaining | 16 → 18 |
| 折返 | Fall back | Return | 9 → 6 |
| 折返・第三章 | Fall back. Chapter three. | Return · Chapter 3 | 25 → 18 |
| 折返・第二章 | Fall back. Chapter two. | Return · Chapter 2 | 23 → 18 |
| 時間流動 | Time flow | Time Flow | 9 → 9 |
| 機房 | Machine room. | Machine Room | 13 → 12 |
| 檢查洗手台和呼吸器，沿著管線找出它們連到哪個房間。 | Check the handwashers and the respirators and find out which room they were connected to along the pipe. | Inspect the washbasin and ventilator. Follow the pipes to find which rooms they connect to. | 104 → 91 |
| 水流／供電 | Water flow/electricity | Water Flow / Power | 22 → 18 |
| 牆角的藍光 | Blue light on the corner. | Blue Glow in the Corner | 25 → 23 |
| 病床 | The bed. | Hospital Bed | 8 → 12 |
| 病床 Placeholder | Placeholdr. | Hospital Bed Placeholder | 11 → 24 |
| 病房 | The ward. | Ward | 9 → 4 |
| 白色通道 | White Channel | White Corridor | 13 → 14 |
| 相對年代 | In relation to years | Relative Time | 20 → 13 |
| 看看水槽裡有什麼，並找出水車怎麼發電。 | Let's see what's in the sink and find out how the tankers generate electricity. | Inspect the sink and find out how the waterwheel generates power. | 79 → 65 |
| 秘密署名 | Secret signature. | Secret Credits | 17 → 14 |
| 空間時間 | Space time | Space-Time | 10 → 10 |
| 第一章 | Chapter I | Chapter 1 | 9 → 9 |
| 第三章 | Chapter III | Chapter 3 | 11 → 9 |
| 第二章 | Chapter II | Chapter 2 | 10 → 9 |
| 第二章／白色通道 | Chapter II/White Channel | Chapter 2 / White Corridor | 24 → 26 |
| 第四章 | Chapter IV | Chapter 4 | 10 → 9 |
| 終止條件 | Termination conditions | End Condition | 22 → 13 |
| 裂隙 α Placeholder | Placeholder | Rift α Placeholder | 11 → 18 |
| 裂隙 β Placeholder | Breath, Placeholdr | Rift β Placeholder | 18 → 18 |
| 觀測狀態 | Observing state | Observation Status | 15 → 18 |
| 觀測錨點 | Observe anchor points | Observation Anchor | 21 → 18 |
| 設法讓白色的門通電。 | Try to get the white door wired. | Find a way to restore power to the white door. | 32 → 46 |
| 迴圈起點 | The starting point of the loop. | Loop Origin | 31 → 11 |
| 通風管裂隙 | Ventilation tube cracks | Ventilation Duct Rift | 23 → 21 |
| 錨點狀態 | anchor status | Anchor Status | 13 → 13 |
| 錨點終端 | anchor terminal | Anchor Terminal | 15 → 15 |
| 錨點驗證 | Dock Authentication | Anchor Verification | 19 → 19 |
| 雙向校準 | Double Calibration | Two-Way Calibration | 18 → 19 |
| 驗證 | Authentication | Verify | 14 → 6 |
| 黎念 Placeholder | Placeholder. | Li Nian Placeholder | 12 → 19 |
| 黎琛 Placeholder | Li Shan, Placeolder. | Li Chen Placeholder | 20 → 19 |

### 道具、場景物件及調查（170 筆）

| 中文原文 | 原英文 | 建議英文 | 字元數（原→新） |
|---|---|---|---|
| 67王 | Sixty-seven. | 67 King | 12 → 7 |
| D 門尚未解鎖。 | D door's not unlocked. | Door D is still locked. | 22 → 23 |
| D 門已解鎖。 | D. Door unlocked. | Door D is unlocked. | 17 → 19 |
| T+0 晨光門 | T+0 Morning Light Door | T+0 Morning Door | 22 → 16 |
| T-3 夕陽門 | T-3 Sunset Gate | T-3 Sunset Door | 15 → 15 |
| 一封泛黃的信，信封上寫著：「給爸爸」。 | A yellow letter with an envelope saying, "To Daddy." | A yellowed letter in an envelope marked "To Dad." | 52 → 49 |
| 一張空白紙，可以覆在刻痕上進行拓印。 | A blank piece of paper that can be extrapolated over the marks. | A blank sheet of paper for making a rubbing of the engraved marks. | 63 → 66 |
| 一支普通的鉛筆，可以用來進行拓印。 | A common pencil, which can be used to carry out the printing. | An ordinary pencil for making rubbings. | 61 → 39 |
| 一月・二月 | January, February. | January–February | 18 → 16 |
| 一本由黎琛寫下、卻沒有記憶的陪伴日記。 | A companion diary written by Li Chen but without memory. | A diary written by Li Chen, though he has no memory of writing it. | 56 → 66 |
| 一枚像素彩蛋徽章。你找回失落的像素，走進了藏有 I2P Group23 署名的秘密房。 | A pixel egg badge. You recovered lost pixels and entered a secret room under the signature of I2P Group 23. | A pixel-art Easter egg badge. You recovered the missing pixel and entered the secret room bearing the I2P Group 23 signature. | 107 → 125 |
| 一枚刻著 67 的黃銅徽章。你在走廊的挑戰中交替按對 67 下，擊敗了挑戰者。 | A bronze badge engraved in 67. You staggered the challenge in the corridor and beat the challenger. | A brass badge engraved with 67. You alternated between 6 and 7 for 67 correct presses and defeated the challenger. | 99 → 114 |
| 一枚奶龍徽章。你從 T+0 病房的衣櫃帶走了那隻笑得很開心的奶龍玩偶。 | A Nailoong badge. You took that happy-joyed Nailoong doll from the T+0 closet. | A Nailoong badge. You took the smiling plush from the wardrobe in the T+0 ward. | 78 → 79 |
| 一枚籃框徽章。你在白色走廊的球場連勝喬丹、科比、詹姆斯。 | A box badge. You won Jordan, Kirby, James at the White Corridor. | A basketball hoop badge. You defeated Jordan, Kobe, and James in succession on the court beyond the white corridor. | 64 → 115 |
| 七年後的書桌。 | Seven years later, the desk. | The desk, seven years later. | 28 → 28 |
| 三月・四月 | March April | March–April | 11 → 11 |
| 三角旁的兩個小點是 T+7 留下的回訊。 | The two little points around the triangle are left behind by T+7. | The two small dots beside the triangle are a reply from T+7. | 65 → 60 |
| 二月的日記頁。本月缺席：3次。 | The journal page of February. Absence of the month: three. | February diary page. Absences this month: 3. | 58 → 44 |
| 五月・六月 | May June | May–June | 8 → 8 |
| 五月的日記頁。本月缺席：13次。 | The journal page in May. Absence this month: 13. | May diary page. Absences this month: 13. | 48 → 40 |
| 今天陪她只有一小時。本月缺席：2 次。 | There's only one hour with her today. This month's absence: two. | I spent only an hour with her today. Absences this month: 2. | 64 → 60 |
| 你伸手握住門把。這一次，門沒有鎖。 | You reach out and hold the door. This time, the door is unlocked. | You reach for the door handle. This time, the door is unlocked. | 65 → 63 |
| 你從水槽與牆之間摸到一台帶著鹽霜的機器。藍色濾芯還亮著，開關旁貼著「船用」兩個字。 | You touch from the sink to the wall to a machine with saline cream. The blue filter is still on, and the switch is close to the word "ship." | Between the sink and the wall, you find a salt-encrusted machine. Its blue filter is still glowing. Beside the switch is a label: "Marine Use." | 140 → 143 |
| 你查看門框。 | You look at the door box. | You inspect the doorframe. | 25 → 26 |
| 你看向鏡子。鏡中的黎琛影像似乎比你的動作慢了大約0.5秒。 | You look to the mirror. The shaman image in the mirror seems to be about 0.5 seconds slower than your movement. | You look in the mirror. Li Chen's reflection seems to lag about 0.5 seconds behind your movements. | 111 → 98 |
| 倒放的陪伴日記 | Back-down with the diary. | Upside-Down Time Together Diary | 25 → 31 |
| 倒數呼吸器 | Last Respirator | Countdown Ventilator | 15 → 20 |
| 停在 03:46 的時鐘 | The clock stopped at 03:46. | Clock Stopped at 03:46 | 27 → 22 |
| 兒童保險箱 | Children ' s safe | Child's Safe | 17 → 12 |
| 兩位數密碼鎖旁貼著：「寫給還沒到的那個月」。 | Two-digit password locks on: "To the month that has not yet arrived." | A note beside the two-digit lock reads: "For the month that hasn't arrived yet." | 69 → 80 |
| 兩位觀測者在各自的世界啟動實驗，都在尋找能救黎念的樣本。兩條時間線重疊在黎念七歲的那一天。 | Two observers started experiments in their respective worlds, looking for samples that could save Lai-chan. The two time lines overlap on the day he was seven years old. | Two observers launched experiments in their respective worlds, both searching for a sample that could save Li Nian. Their timelines overlapped on her seventh birthday. | 169 → 167 |
| 六月：本月缺席：＿＿ 次（還沒到） | June: Absence this month: __ (not yet arrived) | June: Absences this month: __ (not yet arrived) | 46 → 47 |
| 出口門 | The exit. | Exit Door | 9 → 9 |
| 刻度只停在「7歲 121」，之後再也沒有新的痕跡。 | The scale was only "7 years old 121" and then there were no new traces. | The height marks stop at "Age 7 — 121". There are no new marks after that. | 71 → 74 |
| 匣內有兩支試管。兩個世界取得的研究資料各有缺漏，合併後可供各自的醫療團隊檢驗。 | There are two test tubes in the box. There are gaps in the research materials available in each of the two worlds that can be tested by their respective medical teams. | The case contains two test tubes. Each world's research is incomplete. Together, the samples can be examined by their respective medical teams. | 167 → 143 |
| 反面的拓印 | Tails of the opposite side | Reverse-Side Rubbing | 26 → 20 |
| 吐出字條的控制台 | Pass the note to the control table. | Note-Dispensing Console | 35 → 23 |
| 呼吸器的螢幕全黑，貼紙寫著「需供電」。 | The respirator's screens are black and the sticker says "in need of electricity". | The ventilator's screen is black. A sticker reads: "Power required." | 81 → 68 |
| 四月的日記頁。本月缺席：8次。 | April journal page. Absence this month: 8 times. | April diary page. Absences this month: 8. | 48 → 41 |
| 回白色通道 | Back to the white channel. | Return to the White Corridor | 26 → 28 |
| 回聲門・後續開發中 | Echo door, follow-up. | Echo Door · In Development | 21 → 26 |
| 回聲門支線。三角旁有兩個小點，並多出一句「我聽見了」。那一分鐘確實留下來了。 | Echoing the door feed. There were two small points on the side of the triangle, and there was an additional "I hear you." That minute did stay. | Echo Door side route. Two small dots appear beside the triangle, along with the words "I heard you." That minute really did remain. | 143 → 131 |
| 回聲門支線。終端機停在實驗啟動前一分鐘。白廊的校準座標為 0346。 | Echo door feed. The terminal stops one minute before the experiment starts. The White Gallery calibration coordinates are 0346. | Echo Door side route. The terminal stopped one minute before the experiment began. The white corridor's calibration code is 0346. | 127 → 129 |
| 回聲門支線。這一輪的凹痕印在紙的背面。 | Echo door feed. This round has dents on the back of the paper. | Echo Door side route. This time, the indentations are printed on the back of the paper. | 62 → 87 |
| 回聲門支線。過去那扇門框上刻出的記號。這一輪少了一角。 | Echo door stubbles. Past mark inscribed on the door frame. This round is missing a corner. | Echo Door side route. A mark carved on the doorframe in the past. This time, one corner is missing. | 90 → 99 |
| 地板裂縫 | The crack on the floor. | Floor Rift | 23 → 10 |
| 地面出現一道不穩定裂縫，裂縫另一側似乎連接著另一個空間。 | There is an unstable crack on the ground, and the other side of the crack appears to be connected to another space. | An unstable rift has appeared in the floor. It seems to lead to another space. | 115 → 78 |
| 夕陽正照在窗台上。 | Sunset on the window stand. | The setting sun lights up the windowsill. | 27 → 41 |
| 奶龍玩偶 | Nailoong dolls. | Nailoong Plush | 15 → 14 |
| 奶龍睜著圓圓的綠眼睛，張嘴笑著，肚子上有一塊奶白色的布。 | Nailoong had round green eyes, smiled and had a cloth of milk and white on its stomach. | Nailoong has round green eyes, a wide smile, and a patch of milky-white fabric on its belly. | 87 → 92 |
| 她問我，爸爸為什麼總是在加班。本月缺席：5 次。 | She asked me why Dad always worked overtime. This month was absent: five times. | She asked why Dad always works overtime. Absences this month: 5. | 79 → 64 |
| 她畫了一幅畫給我。本月缺席：3 次。 | She drew a painting for me. He was absent three times this month. | She drew me a picture. Absences this month: 3. | 65 → 46 |
| 如果你看見這個，說明你已經去過未來了。床底下，有一塊空白的木板。刻上你手心的數字，這樣七年後，才有人看得見。 | If you see this, it means you've been to the future. Under the bed, there's a blank board. You have a number on your hand, so no one can see it until seven years later. | If you're reading this, you've already been to the future. There's a blank wooden board beneath the bed. Carve the number on your palm into it, so someone can see it seven years from now. | 168 → 187 |
| 將掌心的 7 貼上讀取區。 | Place the seven of your palms on the reading section. | Place the 7 on your palm against the scanner. | 53 → 45 |
| 少一格的門框 | One less door frame. | Doorframe Missing a Mark | 20 → 24 |
| 已經按照時間順序重新整理完成的陪伴日記。 | Accompanied journals have been redacted in chronological order. | The Time Together Diary, restored to chronological order. | 63 → 57 |
| 巴掌大的金屬碎片。上面有女兒的圖畫：一家人，其中一個火柴人右手3指、左手7指。 | There's a picture of her: a family, one of the matches, three fingers on his right hand and seven fingers on his left hand. | A palm-sized metal fragment bearing your daughter's drawing of a family. One stick figure has 3 fingers on its right hand and 7 on its left. | 123 → 140 |
| 巴掌大的鐵盒上刻著：「給七歲的你」。 | "To you, seven years old." | A palm-sized metal box engraved with "For you at age seven." | 26 → 60 |
| 床底裂縫 | The crack in the bottom of the bed. | Rift beneath the Bed | 35 → 20 |
| 床板底下有被磨損的刻痕，肉眼已經看不清楚。 | Under the bedboard there were worn marks and the naked eye was not clear. | The worn engravings under the bedboard are no longer legible to the naked eye. | 73 → 78 |
| 床板底部 | Bottom of the bedboard. | Underside of the Bedboard | 23 → 25 |
| 床板底面很光滑，目前沒有任何刻痕。 | The floor of the bedboard is smooth and there are no marks. | The underside of the bedboard is smooth, with no engravings yet. | 59 → 64 |
| 床頭照片 | Bedhead photos. | Bedside Photo | 15 → 13 |
| 廢棄的通風管持續吹出異常冰冷的風，其中形成了一道扭曲的裂隙。 | The abandoned vents continued to blow an unusually cold wind, creating a distorted crack. | An unusually cold wind blows from the abandoned vent, forming a distorted rift. | 89 → 79 |
| 彩色繪本 | Colour Books | Picture Book | 12 → 12 |
| 從 D2 的水槽底找到的把手。尺寸正好合乎 D1 的水龍頭。 | The handle found at the bottom of the D2 sink. The size fits the D1 tap. | A handle found at the bottom of the D2 sink. It fits the D1 faucet perfectly. | 72 → 77 |
| 我才是奶龍 | I'm Nailoong. | I'm the Real Nailoong | 13 → 21 |
| 我送她的繪本，她只翻到第一頁。本月缺席：8 次。 | I sent her a copy, she turned to the first page. This month was absent: eight times. | She only turned to the first page of the picture book I gave her. Absences this month: 8. | 84 → 89 |
| 抽屜裝著三位數密碼鎖。旁邊寫著：「她長到這裡，我就把秘密還給她。」 | And the drawer was locked with a three-digit code. Then it was said: "She grew here, so I returned her secret." | The drawer has a three-digit lock. Beside it: "When she reaches this height, I'll give her back her secret." | 111 → 108 |
| 拓印前的紙 | The paper before it's printed. | Blank Rubbing Paper | 30 → 19 |
| 拓印完成的紙。上面微微地刻著「0347」四個數字，下面還有一行小字：「刻給還沒出生的我們。」 | The finished paper. Four numbers are inscribed on it: "0347," and there is a small line of words: "It is for us who are not yet born." | The completed rubbing faintly reveals 0347. Below is a tiny inscription: "Carved for us before we were born." | 134 → 109 |
| 拓印後的紙 | Paper after printing | Completed Rubbing | 20 → 17 |
| 拓印紙 | Tile Paper | Rubbing Paper | 10 → 13 |
| 掌心讀取區 | Palm Read Area | Palm Scanner | 14 → 12 |
| 排水口與鐵鏈 | Drainholes and chains | Drain and Chain | 21 → 15 |
| 排水輪 | Drain wheels | Drain Wheel | 12 → 11 |
| 排水輪現在是「關」。牆上標著「↓ D2」。 | The drainage wheels are now "closed" . | The drain wheel is set to CLOSED. The wall is marked "↓ D2". | 38 → 60 |
| 日曆上留著照顧花朵的筆記。 | The calendar contains notes for the flowers. | The calendar contains notes on caring for the flower. | 44 → 53 |
| 日曆上的日期幾乎全部被塗黑，只剩下一個清楚的數字「7」。 | Almost all the dates on the calendar were blacked out, leaving only a clear number of "7 " . | Nearly every date on the calendar is blacked out. Only the number 7 remains clear. | 92 → 82 |
| 日曆停在某一天，那一天被特別圈了起來。 | The calendar stops on one day, when it is special circleed. | The calendar is stopped on a date that has been specially circled. | 59 → 66 |
| 是否繼續探索枕頭底下？ | Will you continue to explore under the pillow? | Look under the pillow? | 46 → 22 |
| 是否繼續搜索抽屜內部？ | Will you continue searching inside the drawer? | Search inside the drawer? | 46 → 25 |
| 時鐘顯示 03:47。秒針仍在一格一格地往前走。 | The clock shows 03:47. The second needle is still moving forward in one grid. | The clock reads 03:47. Its second hand continues to tick. | 77 → 57 |
| 時間膠囊 | Time capsule. | Time Capsule | 13 → 12 |
| 時間膠囊裡的種子。把它種在過去的病房裡。 | Seeds in time capsules. Plant them in the old ward. | Seeds from the time capsule. Plant them in the ward in the past. | 51 → 64 |
| 書桌 | Book table | Desk | 10 → 4 |
| 書桌抽屜 | Table drawer. | Desk Drawer | 13 → 11 |
| 最後一段實驗紀錄 | Last test record. | Final Experiment Log | 17 → 20 |
| 未來的回信 | Messages for the Future | Reply from the Future | 23 → 21 |
| 桌上放著一把小美工刀。 | There was a small knife on the table. | A small craft knife lies on the desk. | 37 → 37 |
| 正面是鞦韆上的父女。背面寫著「你怎麼知道，這是你的記憶？」三角旁有兩個位置不對的凹痕。 | The front is the father and daughter of the swing. The back says, "How do you know this is your memory?" There are two wrong dents on the side of the triangle. | The front shows a father and daughter on a swing. On the back: "How do you know this is your memory?" Two indentations beside the triangle are out of place. | 159 → 156 |
| 水槽是滿的，水底有金屬反光。現在太深，伸手也夠不到。 | The sink is full and there's a reflection of metal on the bottom. It's too deep to reach. | The sink is full. Something metallic glints at the bottom, but the water is too deep to reach it. | 89 → 97 |
| 水車停著。標籤寫著「水流經過時，才會發電」。電線通往 D1 和 D3。 | The water truck is parked. The label says, "The current passes before the electricity is generated." The wire leads to D1 and D3. | The waterwheel is stationary. Its label reads: "Generates electricity only when water flows through it." Wires lead to D1 and D3. | 129 → 129 |
| 水車與發電機 | Truck, water and generators | Waterwheel and Generator | 27 → 24 |
| 水龍頭少了一個把手。水管通往 D2。 | The tap is missing a handle. The hose leads to D2. | The faucet is missing a handle. The pipe leads to D2. | 50 → 53 |
| 洗手台 | Handwasher. | Washbasin | 11 → 9 |
| 洗手台鏡子 | A hand-washing mirror. | Bathroom Mirror | 22 → 15 |
| 海水過濾器 | Seawater Filters | Seawater Filter | 16 → 15 |
| 澆水壺 | Water kettles. | Watering Can | 14 → 12 |
| 照片裡，父女坐在鞦韆上。黎琛記得這是從空間 C 找到的那一張。 | In the photo, the father and daughter sit on the swing. Li-Sam remembers this is the one from Space C. | The photo shows a father and daughter on a swing. Li Chen recognizes it as the one he found in Space C. | 102 → 103 |
| 牆上時鐘 | Clock on the wall | Wall Clock | 17 → 10 |
| 牆角的敲擊聲 | The knock on the corner. | Knocking in the Corner | 24 → 22 |
| 牆邊放著一座廢棄的工作檯。 | The wall is surrounded by an abandoned workstation. | An abandoned workbench stands against the wall. | 51 → 47 |
| 畫面上少了一個像素。再看一眼上排牆後的暗角。 | There's a pixel missing. Look at the dark corner behind the wall. | A pixel is missing from the screen. Look again in the dark corner behind the upper wall. | 65 → 88 |
| 異樣的床頭照片 | A different picture of the bedhead. | Unusual Bedside Photo | 35 → 21 |
| 病床上的被褥有些凌亂。 | The bed was a little messy. | The bedding is slightly disheveled. | 27 → 35 |
| 病房門 | Ward door. | Ward Door | 10 → 9 |
| 白門讀數器 | White Reader | White Door Reader | 12 → 17 |
| 破碎的紙條。上面只剩一句仍能辨認的文字：「……開與關的語言……」 | Broken piece of paper. There's only one word left: "The language of the switch and the switch..." | A torn scrap of paper. Only one phrase remains legible: "...the language of on and off..." | 97 → 90 |
| 碎片1 | Fragment1 | Fragment 1 | 9 → 10 |
| 碎片（未來） | Debris (future) | Fragment (Future) | 15 → 17 |
| 碎片（現在） | Fragmentation (now) | Fragment (Present) | 19 → 18 |
| 碎片（過去） | Fragmentation (in the past) | Fragment (Past) | 27 → 15 |
| 種子袋 | Torrent bag | Seed Bag | 11 → 8 |
| 窗台 | Window stand | Windowsill | 12 → 10 |
| 窗台上似乎放著一張紙。 | There seems to be a piece of paper on the window stand. | A piece of paper seems to lie on the windowsill. | 55 → 48 |
| 窗台上已經沒有其他東西。 | There's nothing else on the window stand. | There's nothing else on the windowsill. | 41 → 39 |
| 第一顆彩蛋 | First egg. | First Easter Egg | 10 → 16 |
| 籃球場入口 | Basketball court entrance. | Basketball Court Entrance | 26 → 25 |
| 籃球天才 | Basketball genius. | Basketball Prodigy | 18 → 18 |
| 純白房間右側的空氣扭曲成一道裂隙，另一側似乎連接著空間B。 | The air on the right side of the white room is distorted into a crack and the other side appears to be connected to space B. | The air on the right side of the white room twists into a rift that seems to lead to Space B. | 124 → 93 |
| 純白房間左側的空氣扭曲成一道裂隙，另一側似乎連接著空間A。 | The air on the left side of the white room is distorted into a crack and the other side appears to be connected to space A. | The air on the left side of the white room twists into a rift that seems to lead to Space A. | 123 → 92 |
| 終端機記錄著三個時間的通行規則。 | The terminal records the three-time rule. | The terminal records the rules for traveling between the three time periods. | 41 → 76 |
| 缺了一角的三角刻痕 | There's a little triangulation missing. | Triangle with a Missing Corner | 39 → 30 |
| 缺失的像素 | Missing pixels | Missing Pixel | 14 → 13 |
| 美工刀 | An art knife. | Craft Knife | 13 → 11 |
| 翻面的拓印紙 | Tile paper overturned | Reversed Rubbing | 21 → 16 |
| 舊讀數：迴圈起點：不存在 | Old reading: loop starting: does not exist | Previous reading: Loop origin: nonexistent | 42 → 42 |
| 若所有世界都源於觀測，那麼，在第一次觀測之前，又存在著什麼？ | If all the world comes from observations, what is there before the first observation? | If all worlds arise from observation, what existed before the very first observation? | 85 → 85 |
| 蠟筆與圖畫 | crayons and drawings | Crayons and Drawings | 20 → 20 |
| 衣櫃後壁出現一道空氣扭曲的裂隙。裂隙不穩定，可以跳轉。 | There's a fissure of air on the back wall of the closet. It's unstable and it can jump. | A distorted rift has appeared in the air behind the wardrobe. It is unstable, but you can travel through it. | 87 → 108 |
| 衣櫃裂隙 | The closet crack. | Wardrobe Rift | 17 → 13 |
| 裂隙α | Crack alpha | Rift α | 11 → 6 |
| 裂隙β | Brackets. | Rift β | 9 → 6 |
| 裂隙通往 D1。 | The crack leads to D1. | The rift leads to D1. | 22 → 21 |
| 裂隙通往 D2。 | The crack leads to D2. | The rift leads to D2. | 22 → 21 |
| 裂隙通往 D3。 | The crack leads to D3. | The rift leads to D3. | 22 → 21 |
| 裂隙通往機房 | The breach leads to the engine room. | Rift to the Machine Room | 36 → 24 |
| 裂隙通往病房 | The breach leads to the ward. | Rift to the Ward | 29 → 16 |
| 裂隙通往白門 | The crack leads to the white door. | Rift to the White Door | 34 → 22 |
| 裝滿水的小壺，可以反覆用來澆花。 | Small canteens filled with water, which can be used again and again to pour flowers. | A small can full of water. It can be used repeatedly to water the flower. | 84 → 73 |
| 要檢查窗台嗎？ | Do you want to check the windows? | Inspect the windowsill? | 33 → 23 |
| 訊號門 | Signal. | Signal Door | 7 → 11 |
| 護士說，她最近都不再問了。本月缺席：13 次。 | The nurse said that she had recently stopped asking. | The nurse said she has stopped asking lately. Absences this month: 13. | 52 → 70 |
| 返回白色通道？ | Back to the white passageway? | Return to the White Corridor? | 29 → 29 |
| 返回門 | Back to the door. | Return Door | 17 → 11 |
| 逆向分流閥 | Reverse split valve | Reverse Flow Valve | 19 → 18 |
| 這不是你的記憶。這是空間D的。 | It's not your memory. It's space D. | This isn't your memory. It belongs to Space D. | 35 → 46 |
| 這裡是畫畫的地方。 | This is where the paintings are drawn. | This is where you draw. | 38 → 23 |
| 通往原實驗室的白門 | White door to the original lab. | White Door to the Original Lab | 31 → 30 |
| 通風管道裂隙 | Ventilation leaks. | Ventilation Duct Rift | 18 → 21 |
| 配電櫃裂隙 | Power distribution cabinet crack. | Electrical Cabinet Rift | 33 → 23 |
| 重置後的錨點終端 | Resetd anchor terminal | Reset Anchor Terminal | 22 → 21 |
| 金屬碎片上刻著：「……未來，是還沒被數完的數……」 | The metal fragments were engraved: "The future is the number that has not been counted... " | The metal fragment reads: "...the future is the number yet to be counted..." | 91 → 76 |
| 金屬碎片上刻著：「……現在，只能被選擇……」 | The metal fragments were engraved: "...now, they can only be chosen..." | The metal fragment reads: "...the present can only be chosen..." | 71 → 64 |
| 金屬碎片上刻著：「……過去，不能被改寫……」 | The metal fragments were engraved: "The past cannot be rewritten..." | The metal fragment reads: "...the past cannot be rewritten..." | 68 → 62 |
| 鏡中的黎琛慢了一瞬才抬起手。原本寫著 7 的掌心空空的。 | In the mirror, Li Chen lifted his hand a moment later. It was written that 7 hands were empty. | Li Chen's reflection raises its hand a moment late. The 7 once written on his palm is gone. | 94 → 91 |
| 門上的六位數密碼鎖仍然亮著。 | The six-digit password lock on the door is still on. | The six-digit keypad on the door is still lit. | 52 → 46 |
| 門上的圖案缺了一小格。先找回那一點訊號。 | The pattern on the door is missing a little bit. Get that signal back. | A tiny square is missing from the door's pattern. Recover that piece of the signal first. | 70 → 89 |
| 門外有細微的聲音。 | There's a tiny sound outside the door. | A faint sound comes from outside the door. | 38 → 42 |
| 門框上留著一排身高刻度。最後一道寫著：「7歲 121」。 | A row of heights is left on the door frame. The last line reads, "7 years old 121". | A row of height marks runs up the doorframe. The last reads: "Age 7 — 121". | 83 → 75 |
| 門框身高刻度 | The height of the door frame | Height Marks on the Doorframe | 28 → 29 |
| 門邊空氣裂隙 | Air breach at the door | Rift beside the Door | 22 → 20 |
| 雙瓶樣本匣 | Double Bottle Sample Box | Dual Sample Case | 24 → 16 |
| 面板閃了一下又滅掉。還沒有電。 | The panel flashed and went out. There was no electricity. | The panel flickers and goes dark. There is still no power. | 57 → 58 |
| 餐車／餐盤 | Restaurant/diner | Meal Cart / Tray | 16 → 16 |
| 鬆動瓷磚 | Unplugged tiles | Loose Tile | 15 → 10 |
| 黎琛和女兒在公園鞦韆上。兩人都笑著。背景陽光明媚。 | Li Sam and her daughter are on the swing in the park. They both laugh. The background is sunny. | Li Chen and his daughter sit on a park swing, both smiling in the sunshine. | 95 → 75 |
| 黎琛的字條 | Li Shan's note. | Li Chen's Note | 15 → 14 |
| 黎琛翻遍《陪伴日記》，從第一頁到最後一頁，沒有一個字。 | Li Chen went through the Accompaniment Diaries, from the first to the last page, without a word. | Li Chen searches the Time Together Diary from cover to cover. Every page is blank. | 96 → 82 |

### UI 原始碼及操作提示（94 筆）

| 中文原文 | 原英文 | 建議英文 | 字元數（原→新） |
|---|---|---|---|
| Enter 確認    Esc 返回 | Enter confirmed Esc returns | Enter Confirm   Esc Back | 27 → 24 |
| Esc 返回 | Esc returns | Esc Back | 11 → 8 |
| [E] 互動： | [E] Interaction: | [E] Interact: | 16 → 13 |
| ← → 選擇    Enter 確認    Esc 返回 |  ⁇  Select Enter to confirm Esc returns | ← → Select   Enter Confirm   Esc Back | 39 → 37 |
| ↑ ↓ 選擇    Enter 確認     |  ⁇  Select Enter confirmed. | ↑ ↓ Select   Enter Confirm    | 27 → 29 |
| ↑ ↓ 選擇    Enter 確認    Esc 返回 |  ⁇  Select Enter to confirm Esc returns | ↑ ↓ Select   Enter Confirm   Esc Back | 39 → 37 |
| ● 目前目標 | :: Current objectives | ● Objective | 21 → 11 |
| 【圖鑑操作 1/2】 | [AG/AP.1/2] | [Codex Guide 1/2] | 11 → 17 |
| 【圖鑑操作 2/2】 | [Introduction 2/2] | [Codex Guide 2/2] | 18 → 17 |
| 【操作提示 3/5】 | [Operational hint 3-5] | [Controls 3/5] | 22 → 14 |
| 不用搶拍，選對位置就好。 | You don't have to shoot. Just pick the right spot. | There's no need to rush the beat. Just choose the right position. | 50 → 65 |
| 互動標記 | Interactive Tags | Interaction Markers | 16 → 19 |
| 你是 67 王！ | You're 67 kings! | You're the 67 King! | 16 → 19 |
| 使用 WASD 鍵或點擊地板移動 | Move with WASD or click on the floor | Move with WASD or click the floor | 36 → 33 |
| 依照收到的回聲校準第八拍，讓兩座控制台同時確認。 | On the basis of the echo calibration received for the eighth shot, the two control stations were identified simultaneously. | Use the received echo to calibrate the eighth beat so both consoles confirm at the same time. | 123 → 93 |
| 先回偏移白廊，留意過去房間門框上的痕跡。 | The White Gallery will be moved back to look for traces of the past room door frame. | Return to the displaced white corridor and inspect the marks on the past room's doorframe. | 84 → 90 |
| 到 D1 打開水龍頭，讓水流經 D2 水車發電。 | Go to D1 to open the tap and let the water flow through the D2 water truck to generate electricity. | Open the D1 faucet so water flows through the D2 waterwheel to generate power. | 99 → 78 |
| 到 D3 關閉排水輪，讓水流推動 D2 水車。 | Go to D3 to close the drainage wheel and let the current drive the D2 water truck. | Close the D3 drain wheel so the water drives the D2 waterwheel. | 82 → 63 |
| 劇 情 探 索 解 謎 | Illustrative settlements | Story · Exploration · Puzzles | 24 → 29 |
| 另行存檔 | Separately archived | Save As | 19 → 7 |
| 回主選單 | Return to main menu | Main Menu | 19 → 9 |
| 回到 T+0，從床頭抽屜取得鉛筆。 | Go back to T+0 and get pencils from the drawers on the bed. | Return to T+0 and collect the pencil from the bedside drawer. | 59 → 61 |
| 回到 T+7，查看書桌抽屜並取得拓印紙。 | Go back to T+7, check the desk drawer and get paper. | Return to T+7 and collect the rubbing paper from the desk drawer. | 52 → 65 |
| 回到 T+7，查看矮櫃上的花並取得未來碎片。 | Go back to T+7, look at the flowers on the short cabinet and get future fragments. | Return to T+7 and collect the Future Fragment from the flower on the low cabinet. | 82 → 81 |
| 回到 T+7，用拓印紙和鉛筆拓印斷床床板上的刻痕。 | Go back to T+7 and cut the marks on the bedboards with paper and pencils. | Return to T+7 and use rubbing paper and a pencil to copy the marks on the broken bedboard. | 73 → 90 |
| 回到 T-3，試著把拓印上的記號留在床板上。 | Go back to T-3 and try to keep the marks on the top print on the bedboard. | Return to T-3 and try carving the marks from the rubbing into the bedboard. | 74 → 75 |
| 回到主畫面 | Back to the main picture. | Main Menu | 25 → 9 |
| 圖鑑 | Figure | Codex | 6 → 5 |
| 在未來頁回覆訊號 | Reply to signal on the next page | Reply to the signal on the future page | 32 → 38 |
| 在現在頁拓印 7 | At present page lengths 7 | Make a rubbing of 7 on the present page | 25 → 39 |
| 在過去頁刻下 7 | 7 engraved in the past page | Carve 7 on the past page | 27 → 24 |
| 坍縮剩餘　 | Collapse surplus | Collapse Remaining  | 16 → 19 |
| 報數完成 | Report complete. | Counting Complete | 16 → 17 |
| 報數播放中 | Reporting | Counting… | 9 → 9 |
| 存檔  | Archive | Save  | 7 → 5 |
| 完成三個時間頁面的連動 | Complete 3-time page connection | Link All Three Time Pages | 31 → 25 |
| 尚待解鎖 | It's still unlocked. | Locked | 20 → 6 |
| 尚未完整觀看 | Not yet fully viewed | Not Fully Viewed | 20 → 16 |
| 已取得兩塊密碼碎片 | We got two pieces of code. | Two code fragments collected. | 26 → 29 |
| 已完整觀看 | Full view | Fully Viewed | 9 → 12 |
| 已解鎖 {count} / {total} | Unlocked {count} / {total} | Unlocked {count}/{total} | 26 → 24 |
| 序章 | Chapter | Prologue | 7 → 8 |
| 序章 · 三〇七病房 | Chronology . 37 | Prologue · Room 307 | 15 → 19 |
| 彩蛋 | The egg. | Easter Egg | 8 → 10 |
| 從 6 開始，交替按 6、7，共按對 67 下。 | From 6 to 6, press 6 to 7 for 67 pairs. | Alternate between 6 and 7, starting with 6. Make 67 correct presses. | 39 → 68 |
| 打開 D1 水龍頭，讓水流經 D2 水車發電。 | Open the D1 tap and let the water flow through the D2 water truck to generate electricity. | Open the D1 faucet to drive the D2 waterwheel and generate power. | 90 → 65 |
| 把拓印紙覆在斷床床板刻痕上，再用鉛筆拓印。 | Covering the sheet on the bed-breaker's bedboard and using pencils. | Place the rubbing paper over the marks on the broken bedboard and rub with a pencil. | 67 → 84 |
| 把金屬把手裝上 D1 洗手台，再打開水龍頭。 | Put the metal hand on the D1 handwasher and open the tap. | Fit the metal handle to the D1 faucet, then turn it on. | 57 → 55 |
| 按錯不計次，每次加罰 0.67 秒。 | By mistake, a fine of 0.67 seconds per time. | Wrong presses don't count and add 0.67 s each. | 44 → 46 |
| 按錯了！ +0.67 秒 | +0.67 seconds. | Wrong key! +0.67 s | 14 → 18 |
| 數到100 | Count to 100. | Count to 100 | 13 → 12 |
| 數字橋 | Digital Bridge | Number Bridge | 14 → 13 |
| 未對準接收點 | Unfocused reception point | Receiver Not Aligned | 25 → 20 |
| 未解鎖 | Unlocked | Locked | 8 → 6 |
| 查看 D1 呼吸器螢幕，記下數字後到 D3 開啟白門。 | View the D1 Respirator screen, record the numbers and open the white door to D3. | Read the number on the D1 ventilator, then use it to open the white door in D3. | 80 → 79 |
| 查看 T+7 矮櫃上的花，取得未來碎片。 | View the flowers on the T+7 short cabinet and get the future fragments. | Inspect the flower on the T+7 cabinet to collect the Future Fragment. | 71 → 69 |
| 根據陪伴日記提供的線索，輸入兒童保險箱的兩位數密碼。 | The double-digit password to the children ' s safe is entered on the basis of leads provided by the accompanying diary. | Use the clues in the Time Together Diary to enter the two-digit code for the child's safe. | 119 → 90 |
| 每回合數一至三個，跳過含 7 的數字。 | One to three per round, skipping the number containing seven. | Count one to three numbers per turn, skipping any number containing 7. | 61 → 70 |
| 清除此欄 | Clear this column | Clear Slot | 17 → 10 |
| 測 試 模 式 | Test Modelling | Test Mode | 14 → 9 |
| 滑鼠左鍵：旋轉電線　R：重設　Esc：離開 | Left mouse button: Rotation wire R: Reset Esc: Leave | LMB: Rotate wire   R: Reset   Esc: Exit | 52 → 39 |
| 照片可於道具欄中查看正反面。 | Photos can be viewed on both sides of the inventary. | View both sides of the photo in your inventory. | 52 → 47 |
| 獲得成就！ | Accomplish! | Achievement Unlocked! | 11 → 21 |
| 獲得新物品！ | Get a new item! | New Item! | 15 → 9 |
| 玩家 | Players | Player | 7 → 6 |
| 玩家（含加罰）  | Player (with increased penalty) | Player (incl. penalties)  | 31 → 25 |
| 目前數字 | Current figures | Current Number | 15 → 14 |
| 目前目標 | Current Objective | Objective | 17 → 9 |
| 窗邊的光線或許會影響盆栽的變化。 | The light on the window may influence the change of the pelvic plant. | Light from the window may affect the plant. | 69 → 43 |
| 結局圖鑑 | Ending Codex | Ending Gallery | 12 → 14 |
| 缺少必要證據，請讀取備有該道具的進度。 | In the absence of the necessary evidence, please read the progress of the prop. | Required evidence is missing. Load a save containing the item. | 79 → 62 |
| 自動存檔僅於指定章節事件觸發，尚未儲存的進度可能遺失。 | Autoarching is triggered only by the specified chapter event, and progress that has not yet been stored may be lost. | Autosave occurs only at certain checkpoints. Unsaved progress may be lost. | 116 → 74 |
| 自動存檔完成 | Auto-archive complete | Autosaved | 21 → 9 |
| 花苞似乎需要不同的光線條件。 | Flowers seem to require different light conditions. | The bud seems to need different lighting conditions. | 51 → 52 |
| 訊號傳送中 | Signal transmission. | Sending Signal | 20 → 14 |
| 訊號已送達 | Signal's on. | Signal Delivered | 12 → 16 |
| 訊號超出軌道 | The signal's out of orbit. | Signal Off Track | 26 → 16 |
| 跳過劇情 >> | Skip the plot > | Skip Story >> | 15 → 13 |
| 輪到黎琛 | It's Li Sam's turn. | Li Chen's turn | 19 → 14 |
| 返回主選單 | Returns main menu | Main Menu | 17 → 9 |
| 返回圖鑑 | Return to Diagram | Back to Codex | 17 → 13 |
| 追上回音——待續 | Catch the echo. | Chase the Echo — To Be Continued | 15 → 32 |
| 道具欄 | inventary | Inventory | 9 → 9 |
| 重新挑戰 | Rechallenging | Retry | 13 → 5 |
| 開啟自動存檔後，將在特定章節事件自動存檔 | Autosave saves progress at certain chapter events. | When enabled, autosave saves progress at specific chapter checkpoints. | 50 → 70 |
| 開始比賽 | Let's start the game. | Start Race | 21 → 10 |
| 電腦勝出 | Computer wins. | Computer Wins | 14 → 13 |
| 黎念先數到了一百 | Li Xin counted to 100. | Li Nian reached 100 first. | 22 → 26 |
| 黎念正在報數 | Li Xin is counting | Li Nian is counting | 18 → 19 |
| 黎琛正在報數 | Li Chen is counting. | Li Chen is counting | 20 → 19 |
| 點擊「道具圖鑑」 | Click on "Property Diagram" | Click "Item Codex" | 27 → 18 |
| 點擊上方「道具圖鑑」查看已收集的物品詳情 | Click on "Property mapping" above to see the details of the collected items | Click "Item Codex" to view collected items. | 75 → 43 |
| 點擊右側道具欄或按 Enter 鍵 | Click the right inventary or press Enter | Click the inventory or press Enter | 40 → 34 |
| 點擊右側道具欄（或按數字鍵 / Enter）查看物品 | Click on the right inventary (or press / Enter) to view the object | Click the inventory (or press a number key / Enter) to inspect items. | 66 → 69 |

### 結局（8 筆）

| 中文原文 | 原英文 | 建議英文 | 字元數（原→新） |
|---|---|---|---|
| 一百零一 | One hundred and one. | One Hundred and One | 20 → 19 |
| 你找到了所有的門。卻沒有找到她。 | You found all the doors. You didn't find her. | You found every door, but you never found her. | 45 → 46 |
| 彩蛋結局 | Egg ending. | Easter Egg Ending | 11 → 17 |
| 數完了 | We're done. | Finished Counting | 11 → 17 |
| 明天見 | See you tomorrow. | See You Tomorrow | 17 → 16 |
| 木筏離開了機房。病房的門牌消失在水面上，黎琛握住船舵，朝天亮的方向駛去。 | The raft left the engine room. The door signs of the ward disappeared over the water, and Li Chen took the rudder and headed in the direction of dawn. | The raft leaves the machine room. The ward signs disappear beneath the water. Li Chen takes the helm and sails toward dawn. | 150 → 123 |
| 第一天 | First day. | The First Day | 10 → 13 |
| 第零個世界 | World Zero. | World Zero | 11 → 10 |

### 地圖及章節（11 筆）

| 中文原文 | 原英文 | 建議英文 | 字元數（原→新） |
|---|---|---|---|
| 三〇七病房 | Room 307. | Room 307 | 9 → 8 |
| 倒數病房 | Countdown ward. | Countdown Ward | 15 → 14 |
| 偏移的白色通道 | Offset White Channel | Displaced White Corridor | 20 → 24 |
| 反流機房 | Backstream room. | Reverse-Flow Machine Room | 16 → 25 |
| 尚未啟動的實驗室 | The lab hasn't been activated yet. | Inactive Laboratory | 34 → 19 |
| 左右顛倒的病房 | The inverted ward. | Mirrored Ward | 18 → 13 |
| 時間停住的病房 | The time-stop ward. | Ward Frozen in Time | 19 → 19 |
| 深層實驗室 | Deep laboratory | Deep Laboratory | 15 → 15 |
| 異常病房 | Anomalous ward. | Anomalous Ward | 15 → 14 |
| 白門走廊 | White door corridor. | White Door Corridor | 20 → 19 |
| 缺了一格的病房 | There's a one-bed room missing. | Ward Missing a Mark | 31 → 19 |

### 人物（3 筆）

| 中文原文 | 原英文 | 建議英文 | 字元數（原→新） |
|---|---|---|---|
| 主角的女兒 | The daughter of the lead man. | The protagonist's daughter. | 29 → 27 |
| 遊戲主角 | Play hero | Protagonist | 9 → 11 |
| 醫院中的護士角色 | The role of a nurse in a hospital | A nurse at the hospital. | 33 → 24 |

### 謎題（11 筆）

| 中文原文 | 原英文 | 建議英文 | 字元數（原→新） |
|---|---|---|---|
| 保險箱發出低沉的哀鳴聲。 | The safe made a low cry. | The safe gives a low groan. | 24 → 27 |
| 密碼錯誤。 | Password error. | Incorrect code. | 15 → 15 |
| 日記頁已經按照月份恢復。 | The journal pages have been restored by month. | The diary pages have been restored to chronological order. | 46 → 58 |
| 未來 | The future. | Future | 11 → 6 |
| 現在 | Now. | Present | 4 → 7 |
| 過去 | Get over there. | Past | 15 → 4 |
| 錯誤次數已達上限。空間C已永久封鎖。 | Space C has been permanently blocked. | Attempt limit reached. Space C is permanently sealed. | 37 → 53 |
| 鐵盒碎裂。時間迴圈被破壞了。 | The iron box is broken. The time loop is broken. | The metal box shatters. The time loop is broken. | 48 → 48 |
| 電路恢復供電。 | The electrical circuits have been restored. | Power has been restored to the circuit. | 43 → 39 |
| 頁面的順序似乎不對。 | The order of the page does not seem to be correct. | The pages seem to be in the wrong order. | 50 → 40 |
| 認證成功 | （未收錄） | Verification successful. | — → 24 |

## 尚待人工核對的自動篩查條目（未提供改譯）

包括內部註解、檔名與合法翻譯差異；不應盲目修改。

| 中文 | 現有英文 | 旗標 |
|---|---|---|
| 01_換房暗場 | _Other Organiser | 原譯數字遺失或格式變動 |
| 02_白門暖光 | White House warms up. | 原譯數字遺失或格式變動 |
| 67 王的單場狀態，時間一律為單調時鐘的毫秒。 | The King's single-field state is always the millisecond of a single clock. | 原譯數字遺失或格式變動 |
| ======== 照片 ======== | == sync, corrected by elderman == | 原譯疑似機翻異常 |
| A3_明天見 | See you tomorrow. | 原譯數字遺失或格式變動 |
| Answer (輸入0返回):  | Answer (input zero returns): | 原譯數字遺失或格式變動；動態片段／前後空白 |
| C1_兩個爸爸 | Two fathers. | 原譯數字遺失或格式變動 |
| D0_病床上的黎琛 | Li Chen in his bed | 原譯數字遺失或格式變動 |
| E2_HALL · 白廊 | E2_HALL . White Gallery | 原譯術語／專名疑似錯誤 |
| [Polygon Editor] 至少需要3個頂點。 | [Polygon Editor] It takes at least three vertexes. | 原譯數字遺失或格式變動 |
| 依照Puzzle設定驗證玩家輸入格式。 | Could not close temporary folder: %s | 原譯疑似機翻異常 |
| 取得目前圖鑑正在查看的章節資料。 | Can not get folder: %s: %s | 原譯疑似機翻異常 |
| 完成道具欄教學後，在圖鑑內顯示三階段連貫操作提示。 | Once the inventary has been taught, a three-stage consistent action hint is shown in the graph. | 原譯術語／專名疑似錯誤 |
| 將背景圖片完整鋪滿目前畫面。 | This post is part of our special coverage Syria Protests 2011. | 原譯疑似機翻異常 |
| 播放符合目前解鎖狀態的白色通道終端說明。 | Plays a white channel terminal description that matches the current unlocking state. | 原譯術語／專名疑似錯誤 |
| 由T0/T7/T3返回第二章白色通道。 | From T0/T7/T3 to chapter II, the white channel. | 原譯術語／專名疑似錯誤 |
| 白廊 · 可輸入 0346 | White Gallery • Enterable 0346 | 原譯術語／專名疑似錯誤 |
| 計算右側資訊與道具欄面板區域。 | This post is part of our special coverage Human Rights Watch. | 原譯疑似機翻異常 |
| 進入第二章白色通道並播放Scene 09開場。 | To enter the white channel of chapter II and play the opening of Scene 09. | 原譯術語／專名疑似錯誤 |
