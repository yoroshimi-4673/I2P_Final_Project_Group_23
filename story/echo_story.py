from game_states import SPACE
from mechanisms.chapter4.echo_branch import (
    collected,
    ANCHOR_DIGITS, DIALS, DESTINATIONS, EVENTS, ITEMS, REQUIRED, ROOMS, EchoBranch, Progress,
)
from mechanisms.chapter4.lab_investigation import CROSSROADS, LAB_SPACE, lab_target_available


ECHO_EXPLORE = "chapter_4_c_echo_explore"
ECHO_DOOR = "c4_echo_door"
CONSOLE = "c_terminal"
ROOT = "assets/素材庫/第四章/回聲門支線/"
ECHO_BACKGROUNDS = {
    "echo_enter": ROOT + "原始場景/第二章_偏移的白色通道.png",
    "echo_third": ROOT + "地圖/第三章_D1倒數病房.png",
    "echo_recording": ROOT + "地圖/第三章_D1倒數病房_開始倒數.png",
    "echo_fourth": ROOT + "原始場景/第四章_03-46尚未啟動的實驗室.png",
    "echo_home": "assets/素材庫/第四章/原始場景/原始實驗室_過場.png",
}
ECHO_SCENES = {ECHO_EXPLORE, *ECHO_BACKGROUNDS}
DIALOGUE_PROGRESS = {
    "echo_enter": Progress.START, "echo_third": Progress.ANCHOR,
    "echo_recording": Progress.FLOW, "echo_fourth": Progress.GATE, "echo_home": Progress.RETURN,
}
CAPTIONS = {
    "e2_frame": ("門框少了一格。窗台上的彩帶折成一個三角，缺去一角。沿哪個形狀留下記號？",
                 "你已沿著彩帶補上一個缺角的三角。"),
    "e2_paper": ("紙被翻到背面，門框留著一道空白。有些東西還沒從過去抵達。",
                 "過去補上的三角浮現在門框。這一次，刻痕從紙的背面透出來。", "拓印紙已收進道具欄。"),
    "e2_page": ("日記倒著放在床邊。第六頁的夾層還是空的。",
                "拓印讓日記多了一頁。夾層裡有一張校準紀錄，時刻比原本早了一分鐘。", "第六頁夾層保留著 03:46 的校準紀錄。"),
    "e2_anchor": ("先沿三扇門找齊刻痕、拓印和新的校準紀錄。", "輸入校準紀錄上的四位時刻，重新打開空間 D。"),
    "e3_valve": ("分流方向改了。原來的管口只接到排水；另一個管口接著病房呼吸器。",
                 "分流閥把水送向病房了。呼吸器應該能讀到倒數。"),
    "e3_monitor": ("呼吸器沒有電。螢幕的線與機房的分流閥相連。",
                   "呼吸器亮了。右邊出現一個倒著數的錄音。", "呼吸器重播：「九十九、九十八、九十七。」它在九十七停住。"),
    "e3_gate": ("讀數器沒有收到倒數的最後一個數字。先讓病房的呼吸器工作。", "這次白門讀數器要的是倒數停住的數字。"),
    "e4_clock": ("秒針向前走了一格，又回來。你能在同一分鐘看到被留下的痕跡。", "時鐘停在實驗啟動前一分鐘。"),
    "e4_chute": ("紙條卡在出口。顯示器請你先確認這裡的時刻，才能把頁面帶回去。",
                 "第六頁已收進道具欄。"),
    "e4_home": ("這道門正等待原實驗室送來的回信。看看控制台吐出的紙。",
                "門那邊傳來現在的控制台聲音。紙上多出的那一句還在。"),
}
OPERATIONS = {
    "e2_paper": "從背面拓印", "e2_page": "取出校準紀錄",
    "e3_valve": "把水流送回病房", "e3_monitor": "聽倒數錄音", "e4_clock": "確認 03:46",
    "e4_chute": "收下改寫後的第六頁", "e4_home": "回到原實驗室",
}


class EchoStory:
    def __init__(self, chapter):
        self.chapter = chapter
        self.game = chapter.game

    def available(self, target):
        game = self.game
        if game.chapter4_route != "C" or game.game_state != SPACE:
            return False
        state = game.echo_branch
        if (game.current_scene, game.current_space) == (CROSSROADS, LAB_SPACE):
            return lab_target_available(game, target)
        return bool(game.current_scene == ECHO_EXPLORE and state and not collected(game, target)
                    and state.contains(game.current_space, target))

    def view(self, target):
        if not self.available(target):
            return None
        if target == CONSOLE:
            return ("控制台還在等黎念回答。你可以回到原本的實驗。", {"continue": "回到兩座控制台"}, None)
        if target == ECHO_DOOR:
            return ("門縫映出白廊，時鐘顯示 03:46。門框上的三角朝著另一個方向。",
                    {"enter": "走進回聲門"}, None)
        if target in DESTINATIONS:
            rift = target.startswith("e3_")
            if rift:
                action_label = "穿過裂隙"
            elif target.startswith("e2_exit_"):
                action_label = "走出門"
            else:
                action_label = "走進門"
            return ("裂隙彼端傳來另一個房間的回聲。" if rift else "這扇門與偏移白廊的 03:46 相連。",
                    {"travel": action_label}, None)
        state = self.game.echo_branch
        required = REQUIRED[target]
        options, digits = {}, None
        if state.can_operate(self.game.current_space, target):
            if target in DIALS:
                digits = getattr(state, DIALS[target][0])
                options["submit"] = "確認讀數"
            elif target == "e2_frame":
                options = {"circle": "圓形", "triangle": "三角", "square": "方形"}
            else:
                options["operate"] = OPERATIONS[target]
        captions = CAPTIONS[target]
        index = (int(state.progress >= required) + int(state.progress > required) if len(captions) == 3
                 else int(state.progress > required))
        if target in ("e2_anchor", "e3_gate", "e4_home"):
            index = int(state.progress >= required)
        return captions[index], options, digits

    def action(self, target, action):
        view = self.view(target)
        if view is None:
            return None
        game = self.game
        state = game.echo_branch
        if target == "e2_anchor" and action == "submit_anchor" and "submit" in view[1]:
            # 完整草稿才交給既有讀數驗證
            if len(state.anchor_draft) != ANCHOR_DIGITS:
                return "incomplete_code"
            state.anchor_code = state.anchor_draft
            action = "submit"
        if isinstance(action, tuple) and len(action) == 2 and view[2] is not None:
            return "refresh" if state.turn_dial(game.current_space, target, *action) else None
        if action not in view[1]:
            return None
        if target == CONSOLE:
            return "close" if self.chapter.final.start() else None
        if target == ECHO_DOOR:
            game.echo_branch = EchoBranch()
            game.complete_event(EVENTS[Progress.START])
            game.collapse.paused = True
            self.play("echo_enter")
            return "close"
        if target in DESTINATIONS:
            self.show_room(DESTINATIONS[target])
            return "travel"
        if target == "e3_monitor":
            self.play("echo_recording")
            return "close"
        if not state.operate(game.current_space, target, action):
            return "bad_code" if target in DIALS else "bad_shape"
        if event := EVENTS.get(state.progress):
            game.complete_event(event)
        if item := ITEMS.get(state.progress):
            game.add_item(item)
            game.complete_event(item + "_obtained")
            return item
        if scene := {"e2_anchor": "echo_third", "e3_gate": "echo_fourth", "e4_home": "echo_home"}.get(target):
            self.play(scene)
            return "close"
        return "refresh"

    def play(self, scene):
        self.chapter._play(scene, "chapter4_echo_dialogue")
        if scene == "echo_recording":
            self.game.current_space = "E3_WARD"  # 錄音期間保留玩家腳下位置

    def show_room(self, room):
        if room not in ROOMS or not self.game.echo_branch.contains(room, ROOMS[room][0]):
            return False
        self.chapter._show_c(ECHO_EXPLORE)
        self.game.enter_space(room)  # 保留正式章節並切換支線地圖
        return True

    def finish_dialogue(self):
        scene = self.game.current_scene
        state = self.game.echo_branch
        if state is None or DIALOGUE_PROGRESS.get(scene) != state.progress:
            return
        if scene == "echo_home":
            if state.finish_return():
                self.game.complete_event(EVENTS[Progress.COMPLETE])
                self.chapter._show_c(CROSSROADS)
        else:
            if scene == "echo_recording":
                state.operate("E3_WARD", "e3_monitor", "finish_recording")
                self.game.complete_event(EVENTS[Progress.COUNT])
            self.show_room({"echo_enter": "E2_HALL", "echo_third": "E3_WARD",
                            "echo_recording": "E3_WARD", "echo_fourth": "E4_LAB"}[scene])

    def restore(self, saved_dialogue):
        scene = self.game.current_scene
        if self.game.echo_branch is None:
            return False
        if scene == ECHO_EXPLORE:
            self.show_room(self.game.current_space)
        else:
            self.play(scene)
            self.chapter._restore_dialogue_position(scene, saved_dialogue)
        return True
