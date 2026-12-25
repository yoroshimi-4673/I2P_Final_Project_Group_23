from copy import deepcopy
from types import SimpleNamespace

from story.water_ending import SCENE, END, FILTER, WaterSequence
from managers.interaction_target_manager import filter_revealed
from story.chapter3_story import Chapter3Story
from story.chapter4_story import AFTER_DIALOGUE, Chapter4Story, checkpoint_ready
from game_states import (
    DIALOGUE,
    CHOICE,
    SPACE,
    SUCCESS
)

from managers.interaction_manager import (
    finish_photo_story_dialogue
)


# 只由正式對話結算發送，讀檔和重試直接重建畫面，不經這張表。
DIALOGUE_CHECKPOINTS = {
    "start_first_choice": ("intro", "AS-01"),
    "start_chapter2": ("chapter_1_end", "AS-02"),
    "open_anchor_age_verification": ("scene_13_terminal", "AS-03"),
    "enter_d1": ("scene_16", "AS-05"),
    "chapter3_choice": ("scene_18", "AS-06"),
    "chapter3_final_choice": ("scene_19", "AS-07"),
}


class StoryManager:
    """管理章節劇情流程與Dialogue完成後的後續動作。"""

    def __init__(
        self,
        game,
        dialogue_controller,
        choice_controller,
        dialogues
    ):
        self.before_water = None
        self.water_return = None
        self.water = None
        self.autosave_event = None
        self.room_effect = None
        self.water_pending = False
        self.game = game
        self.dialogue_controller = dialogue_controller
        self.choice_controller = choice_controller
        self.dialogues = dialogues
        self.chapter3 = Chapter3Story(self)
        self.chapter4 = Chapter4Story(self)

        self.chapter2_space_scenes = {
            "CH2_CORRIDOR": "scene_09_corridor",
            "T0": "scene_10_t0",
            "T7": "scene_11_t7",
            "T3": "scene_12_t3"
        }  # 統一保存第二章空間與劇情場景對應

        # 暫存Choice結果播放後要前往的空間
        self.pending_target_space = None

        # 記錄目前Dialogue結束後要執行的流程
        self.dialogue_after_action = None


        # 保存第一章結尾最後顯示的文字內容
        self.chapter_end_text = (
            "你只解開了一把鎖。"
            "但你還沒解開自己。"
        )


    def switch_room(self, change, *, warm=False):
        """Keep direct story calls synchronous outside the running game."""
        if self.room_effect is None or (not warm and self.game.collapse.remaining is not None
                                        and not self.game.collapse.paused):
            return change()
        return self.room_effect(change, warm)

    def start_water(self, ui):
        game = self.game
        if (ui.mode != "water_filter" or ui.current_object_id != FILTER or ui.game is not game
                or not isinstance(ui.result, dict) or self.water is not None
                or not filter_revealed(game, ui.result.get("player"), ui.result.get("viewport"), ui.game_ui.ui_layout)
                or game.egg_save_locked and not game.chapter3_trial):
            return False
        if self.before_water and not (game.chapter3_trial or game.egg_save_locked):
            self.mark_checkpoint("AS-W01")
            self.before_water(ui.result["viewport"].get_size())
        player = ui.result["player"]
        if not (game.chapter3_trial or game.demo_mode or game.egg_save_locked):
            # 與 AS-W01 無關，僅保留本次演出前的位置、面向及進度。
            self.water_return = (deepcopy(game), SimpleNamespace(rect=player.rect.copy(), direction=player.direction),
                                 ui.result["viewport"].get_size())
        player.cancel_mouse_movement()
        ui.close()
        self.water = WaterSequence()
        game.current_scene = SCENE
        game.current_space = None
        game.egg_save_locked = True
        self.start_dialogue(SCENE, after_action="water_world")
        return True

    def advance_water(self):
        dialogue = self.dialogue_controller
        if (self.water is None or self.game.demo_mode or self.game.current_scene != SCENE
                or dialogue.dialogue_id != SCENE or self.game.game_state != DIALOGUE):
            return
        if not self.water.ready and dialogue.is_current_line_complete():
            return
        result = dialogue.advance()
        if result == "next_line":
            self.water.enter(dialogue.get_current_line()["shot"])
        return result

    def register_water_ending(self, archive, saves, size, *, trial):
        game = self.game
        if (not self.water_pending or trial or game.chapter3_trial or game.demo_mode
                or game.current_scene != END or game.game_state != SUCCESS):
            return
        self.water_pending = False
        game.complete_event("ending_water_world")
        game.egg_save_locked = False
        try:
            archive.unlock("water_world")
            game.unlocked_endings = archive.unlocked()
        except (OSError, ValueError) as error:
            print(f"[Endings] {error}")

    def reset_story_state(self):
        """清除上一局尚未完成的劇情暫存狀態。"""
        self.water_return = None
        if (self.water or self.water_pending) and self.game.current_scene in (SCENE, END):
            self.game.egg_save_locked = self.game.chapter3_trial
        self.autosave_event = None
        self.water_pending = False
        self.water = None

        self.pending_target_space = None
        self.dialogue_after_action = None

        self.chapter_end_text = (
            "你只解開了一把鎖。"
            "但你還沒解開自己。"
        )


    def start_new_game(self):
        """重設遊戲並開始第一章序章Dialogue。"""

        self.game.reset_game()
        self.reset_story_state()

        self.dialogue_controller.start(
            "intro",
            self.dialogues.get(
                "intro",
                []
            )
        )

        self.game.game_state = DIALOGUE

        self.dialogue_after_action = (
            "start_first_choice"
        )

    def start_chapter2_demo(self):
        self.game.reset_game()
        self.reset_story_state()
        self.choice_controller.start(None, {})
        self.game.demo_mode = True
        self.start_chapter2()


    def start_first_choice(self):
        """開始307房第一次A/B/C選擇。"""

        self.game.current_scene = (
            "scene_04_choice"
        )

        self.game.game_state = CHOICE

        self.choice_controller.start(
            "scene_04_choice",
            self.dialogues[
                "scene_04_choice"
            ]
        )


    def start_choice_result(
        self,
        selected_option
    ):
        """播放玩家選擇之後的結果文字。"""

        if self.game.current_scene == "scene_19_choice":
            self.chapter3.select_final_branch(selected_option["id"])
            return
        if self.game.current_scene == "scene_18_choice":
            self.chapter3.select_branch(selected_option["id"])
            return

        self.pending_target_space = (
            selected_option.get(
                "target_space"
            )
        )

        result_text = (
            selected_option.get(
                "result_text",
                ""
            )
        )

        self.dialogue_controller.start(
            "scene_04_choice_result",
            [
                {
                    "speaker": "",
                    "text": result_text
                }
            ]
        )

        self.game.game_state = DIALOGUE

        self.dialogue_after_action = (
            "enter_selected_space"
        )


    def start_photo_story(
        self,
        photo_result
    ):
        """照片背面事件後播放劇情Dialogue。"""

        dialogue_lines = []

        # 加入照片事件第一段角色台詞
        dialogue_lines.append(
            {
                "speaker": "黎琛",
                "text": "空間D……還有？"
            }
        )

        # 加入顯示器亮起的旁白內容
        dialogue_lines.append(
            {
                "speaker": "",
                "text": (
                    "牆上顯示器突然亮起。"
                )
            }
        )

        system_message = photo_result.get(
            "system_message",
            {}
        )

        values = system_message.get(
            "values",
            {}
        )

        # 將目前三個空間收斂率整理成文字
        system_text = (
            "【收斂率更新】\n"
            f"空間A：{values.get('A', 81)}%\n"
            f"空間B：{values.get('B', 55)}%\n"
            f"空間C：{values.get('C', 37)}%"
        )

        dialogue_lines.append(
            {
                "speaker": "",
                "text": system_text
            }
        )

        dialogue_lines.append(
            {
                "speaker": "黎琛",
                "text": (
                    "收斂率在漲……"
                    "這個房間在消失。"
                    "我得走。"
                )
            }
        )

        self.dialogue_controller.start(
            "photo_back_story",
            dialogue_lines
        )

        self.game.game_state = DIALOGUE

        self.dialogue_after_action = (
            "finish_photo_story"
        )


    def start_chapter_end(
        self,
        ending_result
    ):
        """出口門進入後播放第一章結尾Dialogue。"""

        ending_dialogue = (
            ending_result.get(
                "dialogue",
                []
            )
        )

        self.chapter_end_text = (
            ending_result.get(
                "ending_text",
                self.chapter_end_text
            )
        )

        self.dialogue_controller.start(
            "chapter_1_end",
            ending_dialogue
        )

        # enter_door()已先切到SUCCESS，暫時改回對話狀態
        self.game.game_state = DIALOGUE

        self.dialogue_after_action = (
            "start_chapter2"
        )


    def start_dialogue(
        self,
        dialogue_id,
        after_action=None,
        *,
        lines=None
    ):
        """播放指定Dialogue並保存結束後流程。"""

        if dialogue_id == SCENE and (self.water is None or self.game.demo_mode):
            return
        dialogue_lines = self.dialogues.get(dialogue_id, []) if lines is None else lines

        self.dialogue_controller.start(
            dialogue_id,
            dialogue_lines
        )

        self.game.game_state = DIALOGUE
        self.dialogue_after_action = after_action

    def start_chapter2(self):
        """進入第二章白色通道並播放Scene 09開場。"""

        self.game.prepare_inventory(2)
        self.game.chapter = max(
            self.game.chapter,
            2
        )

        self.game.current_scene = (
            "scene_09_corridor"
        )

        self.game.complete_event(
            "t0_unlocked"
        )

        self.game.enter_space(
            "CH2_CORRIDOR"
        )

        self.start_dialogue(
            "scene_09_entry",
            after_action="return_to_space"
        )
        self.game.game_state = SPACE

    @property
    def chapter2_entry_playing(self):
        return (
            self.game.game_state == SPACE
            and self.game.current_space == "CH2_CORRIDOR"
            and self.dialogue_controller.dialogue_id == "scene_09_entry"
            and not self.dialogue_controller.finished
        )

    def dismiss_chapter2_entry(self):
        if self.chapter2_entry_playing:
            self.dialogue_controller.start("scene_09_entry", [])
            self.dialogue_after_action = None

    def inspect_chapter2_terminal(self):
        """播放符合目前解鎖狀態的白色通道終端說明。"""
        doors = (("T0", "T+0"), ("T7", "T+7"), ("T3", "T-3"))
        unlocked = [label for space, label in doors if self.game.is_time_door_unlocked(space)]
        locked = [label for space, label in doors if not self.game.is_time_door_unlocked(space)]
        lines = [dict(line) for line in self.dialogues.get("scene_09_terminal", [])]
        available_text = "目前可進入：" + ("、".join(unlocked) if unlocked else "沒有已解鎖的門") + "。"
        summary_text = (("、".join(unlocked) + " 已開啟。") if unlocked else "三扇時間門目前都未開啟。")
        if locked:
            summary_text += "尚未解鎖：" + "、".join(locked) + "。"
        if unlocked:
            summary_text += "先進入已開啟的時間門，依房內線索解鎖後續時間。"
        for line in lines:
            if line.get("speaker") == "終端機" and line.get("text", "").startswith("目前可進入："):
                line["text"] = available_text
            elif line.get("speaker") == "黎琛" and "其他兩扇" in line.get("text", ""):
                line["text"] = summary_text
        self.start_dialogue(
            "scene_09_terminal",
            after_action="open_anchor_terminal",
            lines=lines
        )

    def is_time_door_unlocked(
        self,
        target_space
    ):
        """確認指定時間門目前是否已經解鎖。"""

        return self.game.is_time_door_unlocked(target_space)

    def enter_t0(self):
        """進入Scene 10目前時間病房。"""

        if not self.is_time_door_unlocked(
            "T0"
        ):
            return False

        self.game.current_scene = (
            "scene_10_t0"
        )

        self.game.enter_space(
            "T0"
        )

        if not self.game.has_event("scene_10_entered_once"):
            self.game.complete_event("scene_10_entered_once")  # 首次播放前記錄進房事件
            if not self.game.has_event("t0_completed"):  # 已完成病房的舊存檔略過進場
                self.start_dialogue("scene_10_entry", after_action="return_to_space")

        return True

    def start_puzzle_event(
        self,
        event_id,
        completion=None
    ):
        """集中處理Puzzle完成後觸發的劇情事件。"""

        if event_id == "t0_completed":

            self.complete_t0()

        elif event_id == "t7_circuit_completed":

            self.complete_t7_circuit()

        elif event_id == "t3_capsule_opened":

            self.complete_t3_capsule()

        elif event_id == "anchor_verified":

            self.complete_anchor_verification()

        else:
            return False

        return True  # 回報劇情已接手以關閉舊介面


    def complete_t0(self):
        """完成T+0並解鎖未來時間。"""

        self.game.complete_event(
            "t0_completed"
        )

        self.game.complete_event(
            "t7_unlocked"
        )

        self.start_dialogue(
            "scene_10_fragment",
            after_action="return_to_space"
        )

    def enter_t7(self):
        """進入Scene 11未來病房。"""

        if not self.is_time_door_unlocked(
            "T7"
        ):
            return False

        self.game.current_scene = (
            "scene_11_t7"
        )

        self.game.enter_space(
            "T7"
        )

        if not self.game.has_event("t7_circuit_completed"):
            self.start_dialogue("scene_11_circuit_intro", after_action="open_t7_circuit")
        elif not self.game.has_event("scene_11_entered_once"):
            self.game.complete_event("scene_11_entered_once")  # 相容已修好電路的舊版存檔
        return True

    def complete_t7_circuit(self):
        """恢復未來病房供電並播放正式進場台詞。"""
        if not self.game.has_event("t7_circuit_completed"):
            self.game.complete_event("t7_circuit_completed")
            if not self.game.has_event("scene_11_entered_once"):
                self.game.complete_event("scene_11_entered_once")  # 正式進場對話只在首次供電播放
                self.start_dialogue("scene_11_entry", after_action="return_to_space")

    def complete_t7_rubbing(self):
        """保存0347情報並播放拓印劇情。"""

        self.game.learn_knowledge(
            "number_0347"
        )

        self.game.complete_event(
            "t7_rubbing_completed"
        )

        self.start_dialogue(
            "scene_11_rubbing",
            after_action="return_to_space"
        )

    def complete_t7_letter(self):
        """記錄玩家已閱讀十四歲黎念的信。"""

        self.game.learn_knowledge(
            "future_age_14"
        )

        self.game.complete_event(
            "t7_letter_read"
        )

        self.start_dialogue(
            "scene_11_letter",
            after_action="return_to_space"
        )

    def check_t7_completion(self):
        if (
            self.game.game_state != SPACE
            or self.game.current_space not in ("T7", "T0", "T3", "CH2_CORRIDOR")
            or self.game.is_time_door_unlocked("T3")
            or not self.game.t7_requirements_met()
        ):
            return
        self.start_dialogue(
            "scene_11_fragment",
            after_action="unlock_t3"
        )  # 等原本劇情與介面結束再銜接

    def request_enter_t3(self):
        """進入T-3前先播放終端警告。"""

        if not self.is_time_door_unlocked(
            "T3"
        ):
            return False

        self.start_dialogue(
            "scene_12_warning",
            after_action="enter_t3"
        )

        return True

    def enter_t3(self):
        """正式進入過去並移除不可帶回的未來物品。"""

        if not self.is_time_door_unlocked("T3"):
            return False  # 切換房間及化灰前再次驗證

        self.game.current_scene = (
            "scene_12_t3"
        )

        self.game.enter_space(
            "T3"
        )

        repaired = self.game.has_event("t3_ash_repair_pending")
        first_entry = not self.game.has_event("scene_12_entered_once")
        already_burned = self.game.has_event("t3_items_turned_to_ash")
        if repaired or (first_entry and not already_burned):
            self.game.complete_event("t3_items_turned_to_ash")
        if repaired:
            self.game.story_events.remove("t3_ash_repair_pending")  # 補做化灰後結束修復狀態

        self.game.complete_event("scene_12_entered_once")
        if first_entry and not already_burned:
            self.start_dialogue("scene_12_entry", after_action="return_to_space")
        return True

    def start_t3_search(self, object_id):
        """記錄已完成的搜尋並播放事後反應。"""

        if object_id not in ("t3_bed", "t3_desk", "t3_wardrobe"):
            return False
        self.game.complete_event(object_id + "_searched")
        if not self.game.has_event("scene_12_wrong_search_seen"):
            self.game.complete_event("scene_12_wrong_search_seen")
            self.start_dialogue("scene_12_wrong_search", after_action="return_to_space")
        return True


    def complete_t3_capsule(self):
        """時間膠囊打開後播放字條劇情。"""

        self.game.complete_event(
            "t3_capsule_opened"
        )

        self.start_dialogue(
            "scene_12_note",
            after_action="return_to_space"
        )

    def complete_t3_carving(self):
        """完成時間迴圈中的床板刻字事件。"""

        if not self.game.has_knowledge(
            "number_0347"
        ):
            return False

        if not self.game.has_item(
            "t3_knife"
        ):
            return False

        self.game.complete_event(
            "t3_0347_carved"
        )

        self.game.complete_event(
            "t3_completed"
        )

        self.start_dialogue(
            "scene_12_carving",
            after_action="return_to_space"
        )

        return True

    def return_to_chapter2_corridor(self):
        """由T0/T7/T3返回第二章白色通道。"""

        previous_space = (
            self.game.current_space
        )

        # 記錄返回白色走廊時對應的房門
        return_door_map = {
            "T0": "door_t0",
            "T7": "door_t7",
            "T3": "door_t3"
        }

        return_door_id = (
            return_door_map.get(
                previous_space
            )
        )

        # InteractionController若由外部注入/保存入口狀態，
        # 不要在StoryManager直接操作pixel座標。
        # 若目前StoryManager無法存取InteractionController，
        # 請只回傳return_door_id，並由呼叫端保存。
        #
        # 本函式最後可：
        # return return_door_id

        self.game.enter_space(
            "CH2_CORRIDOR"
        )

        if self.game.ready_for_anchor():
            self.game.current_scene = (
                "scene_13_anchor_terminal"
            )

            if not self.game.has_event("scene_13_started"):
                self.game.complete_event("scene_13_started")
                self.start_dialogue("scene_13_entry", after_action="return_to_space")  # 返回走廊後才播放終章開場

        elif self.game.has_event("scene_13_started"):
            self.game.current_scene = "scene_13_anchor_terminal"
        else:
            self.game.current_scene = (
                "scene_09_corridor"
            )

        return return_door_id


    def complete_anchor_fragments(self):
        """三枚碎片全部放入正確凹槽。"""

        self.game.complete_event(
            "anchor_fragments_placed"
        )

        self.start_anchor_verification_dialogue()

    def start_anchor_verification_dialogue(self):
        if (
            not self.game.has_event("scene_13_started")
            or not self.game.anchor_fragments_are_placed()
            or self.game.has_event("anchor_age_puzzle_ready")
            or self.game.is_puzzle_solved("anchor_age_verification")
        ):
            return False

        self.start_dialogue(
            "scene_13_terminal",
            after_action="open_anchor_age_verification"
        )
        return True

    def complete_anchor_verification(
        self
    ):
        """完成三個時間年齡驗證並解鎖D。"""

        self.game.complete_event(
            "anchor_verified"
        )

        self.game.complete_event(
            "space_d_unlocked"
        )

        self.start_dialogue(
            "scene_13_success",
            after_action="return_to_space"
        )


    def start_scene_14(self):
        """從 D 門進入純對話場景。"""
        self.game.current_scene = "scene_14"
        self.game.current_space = None
        self.start_dialogue("scene_14", after_action="finish_chapter2")

    def mark_checkpoint(self, checkpoint_id):
        # 每次完成事件都有獨立身分，讀檔還原場景不會產生事件。
        self.autosave_event = (checkpoint_id, object())

    def finish_chapter2(self):
        if self.game.current_scene == "chapter_2_end" and self.game.game_state == SUCCESS:
            return
        self.game.complete_chapter(2)
        self.game.complete_event("chapter_2_completed")
        self.game.current_scene = "demo_end" if self.game.demo_mode else "chapter_2_end"
        self.game.current_space = None
        self.game.game_state = SUCCESS
        self.mark_checkpoint("AS-04")

    def resume_chapter_boundary(self):
        """AS-04/08 儲存完成狀態後才切章，讀舊檔沿用同一路徑。"""
        if self.game.game_state != SUCCESS or self.game.demo_mode:
            return False
        if self.game.current_scene == "chapter_2_end":
            return self.start_chapter3()
        if self.game.current_scene == "chapter_3_end":
            return self.chapter3.continue_to_chapter4()
        return False

    def start_chapter3(self):
        if self.game.current_scene != "chapter_2_end" or not self.game.has_event("chapter_2_completed"):
            return False
        # 開始新章時沿用既有遊戲進度
        self.start_scene_15()
        return True

    def start_scene_15(self):
        self.game.prepare_inventory(3)
        self.game.current_space = None
        self.game.current_scene = "scene_15"
        self.game.collapse.start(37, paused=True)
        self.start_dialogue("scene_15", after_action="start_scene_16")

    def start_scene_16(self):
        self.game.prepare_inventory(3)
        self.game.complete_event("palm_evidence")
        self.game.collapse.start(36, paused=True)
        self.game.current_space = "D1"
        self.game.current_scene = "scene_16"
        self.start_dialogue("scene_16", after_action="enter_d1")

    def enter_d1(self):
        self.game.current_scene = "exploration"
        self.game.enter_space("D1")

    def inspect_time_door(
        self,
        target_space
    ):
        """顯示時間門名稱與目前狀態。"""

        door_names = {
            "T0": "T+0",
            "T7": "T+7",
            "T3": "T-3"
        }

        door_name = door_names.get(
            target_space,
            target_space
        )

        unlocked = (
            self.is_time_door_unlocked(
                target_space
            )
        )

        if unlocked:

            lines = [
                {
                    "speaker": "",
                    "text": door_name
                }
            ]

            after_actions = {
                "T0": "enter_t0_from_door",
                "T7": "enter_t7_from_door",
                "T3": "request_t3_from_door"
            }

            after_action = (
                after_actions.get(
                    target_space
                )
            )

        else:

            lines = [
                {
                    "speaker": "",
                    "text": door_name
                },
                {
                    "speaker": "黎琛",
                    "text": "還沒到時候。"
                }
            ]

            after_action = (
                "return_to_space"
            )

        self.dialogue_controller.start(
            f"time_door_{target_space}",
            lines
        )

        self.game.game_state = DIALOGUE
        self.dialogue_after_action = (
            after_action
        )

        return unlocked


    @property
    def pending_puzzle_id(self):
        if self.dialogue_after_action == "complete_puzzle":
            return self.dialogue_controller.dialogue_id
        return None

    def finish_dialogue_action(self):
        """依照Dialogue用途處理後續遊戲流程。"""

        action = self.dialogue_after_action
        dialogue = self.dialogue_controller
        completed = dialogue.dialogue_id if dialogue.finished else None
        if action == "chapter3_bad_end" and (
            completed != "scene_18_c" or self.game.current_scene != completed
            or dialogue.current_index != len(self.dialogues[completed])
        ):
            return
        if action == "water_world":
            if (self.game.demo_mode or self.water is None or self.water.shot != "shout"
                    or self.game.current_scene != SCENE or dialogue.dialogue_id != SCENE
                    or not dialogue.finished or dialogue.current_index != 15):
                return
            self.dialogue_after_action = None
            self.water = None
            self.game.current_scene = END
            self.game.game_state = SUCCESS
            # 首次繪出結局後才解除鎖定，讀檔及圖鑑返回不重複登錄。
            self.water_pending = not self.game.chapter3_trial
            return action
        if (
            action in ("open_anchor_terminal", "unlock_t3")
            or (action == "finish_chapter2" and self.game.demo_mode)
        ) and not self.dialogue_controller.finished:
            return None  # 最後一句完成後才推進劇情

        # 執行前先清除避免重複觸發
        self.dialogue_after_action = None

        if action == "complete_puzzle":
            self.game.game_state = SPACE
            return action

        if action == "start_first_choice":

            self.start_first_choice()

        elif action == "enter_selected_space":

            target = self.pending_target_space  # 保存序章選擇的實際目的地
            if target is not None:

                self.game.current_scene = (
                    "exploration"
                )

                self.game.enter_space(
                    target
                )

            # 完成切換後清除暫存目標空間
            self.pending_target_space = None
            if target in ("A", "B", "C"):
                return f"first_choice_{target.lower()}"

        elif action == "finish_photo_story":

            finish_photo_story_dialogue(
                self.game
            )

        elif action == "finish_chapter2":
            self.finish_chapter2()
            return self.game.current_scene

        elif action == "open_anchor_terminal":
            self.game.complete_event("ch2_terminal_rules_seen")
            self.game.game_state = SPACE
            return action

        elif action in ("chapter3_require_photo", "chapter3_require_palm"):
            self.chapter3.set_node("scene_17_evidence_photo" if action.endswith("photo") else "scene_17_evidence_palm")
            return "chapter3_evidence"

        elif action == "chapter3_arrival":
            self.chapter3.play("scene_18", "chapter3_choice")

        elif action == "chapter3_choice":
            self.chapter3.show_choice()

        elif action == "chapter3_count":
            self.chapter3.start_counting()

        elif action == "chapter3_bad_end":
            self.chapter3.show_bad_end()
            return "bad_end_01"

        elif action == "chapter3_final_choice":
            self.chapter3.show_final_choice()

        elif action in ("chapter3_finish_A", "chapter3_finish_B", "chapter3_finish_C"):
            if self.chapter3.finish_chapter(action[-1]):
                return "chapter_3_end"

        elif action in ("chapter4_b_dialogue", "chapter4_c_dialogue", "chapter4_echo_dialogue", "chapter4_final_dialogue", "chapter4_show_memories", "chapter4_finish_memory", "chapter4_finish_link",
                        "chapter4_follow_checkpoint", "chapter4_start_good_end", "chapter4_finish_good_end"):
            result = self.chapter4.finish_dialogue(action)
            key = AFTER_DIALOGUE.get(completed)
            if key and checkpoint_ready(self.game, key):
                self.mark_checkpoint(key)
                return "dialogue_checkpoint"
            return result

        elif action == "start_scene_16":
            self.start_scene_16()

        elif action == "enter_d1":
            self.enter_d1()

        elif action == "start_chapter2":

            self.start_chapter2()

        elif action == "return_to_space":

            self.game.game_state = SPACE

        elif action == "enter_t3":
            if self.is_time_door_unlocked("T3"):
                self.switch_room(self.enter_t3)
            else:
                self.game.game_state = SPACE

        elif action == "enter_t0_from_door":

            self.switch_room(self.enter_t0)

        elif action == "enter_t7_from_door":

            self.switch_room(self.enter_t7)

        elif action == "open_t7_circuit":

            self.game.game_state = SPACE
            return action

        elif action == "request_t3_from_door":

            if not self.request_enter_t3():
                self.game.game_state = SPACE

        elif action == "unlock_t3":
            self.game.game_state = SPACE
            if self.game.t7_requirements_met():  # 完成解鎖對話才開放過去房門
                self.game.complete_event("t7_completed")
                self.game.complete_event("t3_unlocked")

        elif action == "open_anchor_age_verification":

            self.game.complete_event(
                "anchor_age_puzzle_ready"
            )

            self.game.game_state = SPACE

        checkpoint = DIALOGUE_CHECKPOINTS.get(action)
        if checkpoint and checkpoint[0] == completed:
            self.mark_checkpoint(checkpoint[1])
            return "dialogue_checkpoint"
