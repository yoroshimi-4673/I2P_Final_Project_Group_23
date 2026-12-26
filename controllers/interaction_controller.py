"""負責interaction的鍵盤焦點與輸入處理"""
from mechanisms.chapter3.chapter3_mechanisms import OBJECT_ROOMS
from story.chapter3_story import EVIDENCE
from mechanisms.chapter4.day_cycle import WARD
from mechanisms.chapter4.lab_investigation import CROSSROADS, CROSSROADS_TARGETS, LAB_SPACE, PALM
from mechanisms.chapter4.echo_branch import ASCII_DIGITS, ITEMS as ECHO_ITEMS, ROOMS as ECHO_ROOMS
from mechanisms.chapter4.zero_investigation import PHOTO, ZERO_SPACE

import pygame
from mechanisms.chapter2_time import curtain_blocks
from controllers.flower_controller import open_flower, operate_flower
from controllers.button_focus import neighbor, rectangles
from controllers.basketball_controller import BasketballController
from managers.sixty_seven_manager import Race, BGM, COUNTDOWN_MS, INTRO_MS, ROUND_TIMES, TARGET, now_ms
from managers.interaction_target_manager import court_revealed, corner_revealed, corner_available, filter_revealed
from story.water_ending import FILTER

DIGITS = {getattr(pygame, f"K_{prefix}{i}"): i for prefix in ("", "KP") for i in range(10)}
from game_states import DIALOGUE, SPACE
from managers.interaction_manager import (
    achievement_notification,
    search_object,
    interaction_object,
    collect_item
)

PASSWORD_SUCCESS_DIALOGUES = {
    "chapter1_password",
    "t0_bedside_drawer",
    "t0_child_safe",
    "t7_desk_drawer",
    "t3_time_capsule",
}


class InteractionController:

    def __init__(self, interaction_ui, story_manager, game, puzzle_controller):

        self.basketball = BasketballController(game, interaction_ui, story_manager)
        self.race = None
        self.audio_sink = None
        self.water_preset = None
        self.race_preset = None
        self.interaction_ui = interaction_ui
        self.story_manager = story_manager
        self.game = game
        self.puzzle_controller = puzzle_controller
        self.reset_puzzle_completion()
        self.pending_post_interaction_dialogue = None

        # 紀錄目前鍵盤焦點控制向ID
        self.focus_id = None

        # 紀錄焦點所屬Interaction模式
        self.focus_mode = None

        # 保存上一幀產生的按鈕Rect
        self.last_buttons = {}

        self.pending_entry_rift = None
        self.pending_entry_object = None  # 記錄下個空間的物件型出生來源
        
    def close_race(self):
        self.race_preset = None
        if self.race is not None:
            self.race.cancel()
            self.race = None
            self.game.egg_save_locked = self.race_trial and self.game.chapter3_trial
            self.interaction_ui.close()
            self.reset_interaction_focus()

    def _open_race(self, player, viewport, clock=None):
        ui = self.interaction_ui
        if ui.is_open() or not corner_revealed(self.game, player, viewport, ui.game_ui.ui_layout):
            return False
        self.race_trial = self.game.egg_save_locked
        self.race = Race(clock) if clock else Race()
        ui.current_object_id = "d67_corner"
        ui.mode = "sixty_seven"
        ui.result = {"race": self.race, "bgm": BGM}
        self.reset_interaction_focus()
        self.update_race()
        return True

    def update_race(self):
        race, ui = self.race, self.interaction_ui
        if race is None:
            return
        if not corner_available(self.game) or not ui.is_open():
            self.close_race()
            return
        race.update()
        self.game.egg_save_locked = self.race_trial or race.phase in ("intro", "countdown", "race")
        # 僅在結果轉換時發放，通知關閉後沿用原有面板堆疊。
        if race.events:
            ui.result["sound_events"] = tuple(race.events)
            if self.audio_sink:
                self.audio_sink(race, race.events)
            race.events.clear()
            if race.champion and self.game.grant_achievement("d67_medal"):
                ui.push_current()
                ui.notification = achievement_notification("d67_medal", ui.objects)
                ui.mode = "item_notification"
                self.reset_interaction_focus()
        else:
            ui.result.pop("sound_events", None)

    def race_key(self, event):
        race = self.race
        if event.type == pygame.KEYUP:
            race.held.discard(event.key)
            return
        if getattr(event, "repeat", False):
            return
        if self.interaction_ui.mode == "item_notification":
            if event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                self.interaction_ui.go_back()
            return
        if event.key == pygame.K_ESCAPE:
            self.close_race()
            return
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and race.phase in ("rules", "result"):
            race.start()
        elif event.key in DIGITS:
            race.press(DIGITS[event.key], event.key)
        self.update_race()

    def race_click(self, buttons, pos):
        key = next((name for name, rect in buttons.items() if rect.collidepoint(pos)), None)
        if self.interaction_ui.mode == "item_notification":
            if key == "ok":
                self.interaction_ui.go_back()
            return
        if key == "leave":
            self.close_race()
            return
        if key == "start":
            self.race.start()
        elif key in ("6", "7"):
            self.race.press(int(key))
        self.update_race()

    def place_water_preset(self, player, viewport):
        preset, self.water_preset = self.water_preset, None
        if not self.game.chapter3_trial or not preset or preset == "egg_water_entrance":
            return
        if not self.open_object(FILTER, player, viewport) or preset == "egg_water_inspect":
            return
        story = self.story_manager
        if not story.start_water(self.interaction_ui):
            return
        # 只在試玩快轉已經過的鏡頭，目標鏡頭仍從第一幀播放。
        target = preset.removeprefix("egg_water_")
        for _ in range(15):
            if story.water.shot == target:
                break
            story.water.start -= 1000
            story.dialogue_controller.complete_current_line()
            if story.advance_water() == "dialogue_finished":
                story.finish_dialogue_action()
                break

    def place_race_preset(self, player, viewport):
        # 試玩在合法出生點重播正常輸入，不直接填入徽章。
        preset, self.race_preset = self.race_preset, None
        if not self.game.chapter3_trial or not preset or preset == "egg_67_entrance":
            return
        if preset == "egg_67_intro":
            self.open_object("d67_corner", player, viewport)
            return
        offset = 0
        if not self._open_race(player, viewport, lambda: now_ms() + offset):
            return
        race = self.race
        offset += INTRO_MS
        race.update()
        race.start()
        if preset != "egg_67_countdown":
            for _ in ROUND_TIMES:
                offset += COUNTDOWN_MS + 4000
                for i in range(TARGET):
                    race.press(6 + i % 2)
                if race.result != "player":
                    break
                if not race.champion:
                    race.start()
        self.update_race()
        if preset == "egg_67_owned":
            self.close_race()
        elif preset == "egg_67_result" and self.interaction_ui.mode == "item_notification":
            self.interaction_ui.go_back()

    def on_credits_entered(self):
        # 跨房及角色定位完成後才開通知，關閉時留在署名房。
        game = self.game
        badge = "ch2_first_easter_egg"
        if (game.current_space == "CH2_RETRO_CREDITS" and game.has_event("retro_pixel_found")
                and game.grant_achievement(badge)):
            self.interaction_ui.close()
            self.interaction_ui.notification = achievement_notification(badge, self.interaction_ui.objects)
            self.interaction_ui.mode = "item_notification"
            self.reset_interaction_focus()

    def open_object(self, object_id, player=None, viewport=None):
        if curtain_blocks(self.game, object_id):
            return False
        if object_id == "ch2_basketball_court":
            self.reset_interaction_focus()
            return self.basketball.open(player, viewport)
        if self.basketball.match:
            return False
        if object_id == FILTER:
            ui = self.interaction_ui
            if ui.is_open() or not filter_revealed(self.game, player, viewport, ui.game_ui.ui_layout):
                return False
            self.reset_interaction_focus()
            ui.current_object_id = FILTER
            ui.mode = "water_filter"
            ui.result = {"player": player, "viewport": viewport}
            return True
        if object_id == "d67_corner":
            return self._open_race(player, viewport)
        if self.race is not None:
            return False
        if object_id == "ch2_retro_door" and not court_revealed(
                self.game, player, viewport, self.interaction_ui.game_ui.ui_layout, object_id):
            return False
        if object_id.startswith("ch2_retro_"):
            obj = self.interaction_ui.objects[object_id]
            if self.game.demo_mode or self.game.current_space != obj["space"]:
                return False
            if object_id == "ch2_retro_pixel":
                from managers.interaction_target_manager import pixel_revealed
                if not pixel_revealed(self.game, player, viewport):
                    return False
                self.game.complete_event("retro_pixel_found")
                return True
        self.story_manager.dismiss_chapter2_entry()
        if self.game.current_space == WARD and object_id.startswith("b_"):
            return self.story_manager.chapter4.open_ward_object(object_id)
        if self.game.current_space in ECHO_ROOMS or self.game.current_scene == CROSSROADS:
            return self.open_echo_station(object_id)
        if self.game.current_space == ZERO_SPACE:
            return self.open_zero_station(object_id)
        if self.game.current_space == LAB_SPACE:
            if not self.story_manager.chapter4.inspect_lab_object(object_id):
                return False
            self.reset_interaction_focus()
            if object_id != PALM:
                self.interaction_ui.open_object(object_id)
            return True
        current_object = interaction_object(self.game, object_id, self.interaction_ui.objects)
        if current_object.get("easter_egg") and self.game.demo_mode:
            return False
        if not current_object.get("easter_egg") and not self.game.has_event("tutorial_interact_done"):
            self.game.complete_event("tutorial_interact_done")

        if object_id in OBJECT_ROOMS and OBJECT_ROOMS[object_id] == self.game.current_space:
            self.game.inspect_object(object_id)  # 保留既有物件調查進度紀錄
            self.reset_interaction_focus()
            self.interaction_ui.open_chapter_mechanism(object_id)
            return

        if (current_object["type"] == "flower" or object_id == "watering_can"
                or object_id == "t3_time_capsule" and self.game.has_event("t3_capsule_opened")):
            self.reset_interaction_focus()
            open_flower(self.interaction_ui, self.game, object_id)
            return

        if self.recover_time_items(current_object.get("puzzle_id")):
            return

        if (
            object_id == "t0_diary"
            and self.game.is_puzzle_solved(
                "t0_diary_restore"
            )
        ):

            self.open_fixed_diary()

            return

        if current_object.get("reader_type") == "diary":
            self.puzzle_controller.diary_reader_page = 0
            self.interaction_ui.open_diary_reader(object_id)
            return

        object_type = current_object["type"]

        # 三個錯誤搜尋位置在互動結束後播放反應
        if (
            self.game.current_space == "T3"
            and object_id in ("t3_bed", "t3_desk", "t3_wardrobe")
            and not self.game.has_event("t3_capsule_opened")
        ):
            self.pending_post_interaction_dialogue = object_id
            self.reset_interaction_focus()
            self.interaction_ui.open_object(object_id)
            return


        # 特殊互動交由劇情或既有介面處理
        if object_id == "ch2_terminal" and self.game.current_space == "CH2_CORRIDOR":
            if (
                not self.game.has_event("ch2_terminal_rules_seen")
                and not self.game.has_event("anchor_age_puzzle_ready")
                and not self.game.anchor_verification_complete()
            ):
                self.interaction_ui.close()
                self.story_manager.inspect_chapter2_terminal()
            else:
                self.open_anchor_terminal()
            return

        if object_type == "optional_passage":
            locked = object_id == "ch2_retro_gate" and not self.game.has_event("retro_pixel_found")
            ui = self.interaction_ui
            ui.current_object_id = object_id
            ui.mode = "door"
            ui.result = dict(current_object, status="door_locked" if locked else "door_available")
            if object_id == "ch2_retro_gate" and not locked:
                ui.result["description"] = "進入訊號門？"
            return

        if object_type == "time_door":

            target_space = current_object.get(
                "target_space"
            )

            self.interaction_ui.close()

            self.story_manager.inspect_time_door(
                target_space
            )

            return

        if object_type == "time_exit":

            self.interaction_ui.open_exit_confirmation(
                object_id
            )

            return

        if object_type == "rubbing_target":

            required_items = (
                current_object.get(
                    "required_items",
                    []
                )
            )

            has_all_items = all(
                self.game.has_item(item_id)
                for item_id in required_items
            )

            if not has_all_items:

                self.interaction_ui.open_message(
                    "刻痕已經太淡了。需要某種方法把它保存下來。",
                    object_id
                )

                return

            if self.game.t7_rubbing_is_complete():

                self.interaction_ui.open_message(
                    "床板上的刻痕已經完成拓印。",
                    object_id
                )

                return

            self.interaction_ui.close()

            self.story_manager.complete_t7_rubbing()

            return

        if object_type == "readable":

            self.interaction_ui.open_readable(
                object_id
            )

            return

        if object_type == "searchable_location":

            if object_id == "t3_windowsill":

                if not self.game.has_event(
                    "t3_time_capsule_found"
                ):

                    self.game.complete_event("t3_windowsill_searched")
                    self.game.complete_event(
                        "t3_time_capsule_found"
                    )

                    self.interaction_ui.open_message(
                        "夕陽照著窗台。下面藏著一只巴掌大的鐵盒，上面刻著：「給七歲的你」。",
                        object_id
                    )

                else:

                    self.interaction_ui.open_message(
                        "時間膠囊就在窗台下。",
                        object_id
                    )

                return

        if (
            object_id == "t3_time_capsule"
            and not self.game.has_event(
                "t3_time_capsule_found"
            )
        ):

            self.interaction_ui.open_message(
                "現在還沒有發現這個盒子。",
                object_id
            )

            return

        if object_type == "carving_target":

            if not self.game.has_event(
                "t3_capsule_opened"
            ):

                self.interaction_ui.open_message(
                    "床板底部目前沒有什麼值得注意的地方。",
                    object_id
                )

                return

            if not self.game.has_item(
                "t3_knife"
            ):

                self.interaction_ui.open_message(
                    "需要一個能在木板上留下刻痕的工具。",
                    object_id
                )

                return

            if not self.game.has_knowledge(
                "number_0347"
            ):

                self.interaction_ui.open_message(
                    "黎琛想不起該留下什麼數字。",
                    object_id
                )

                return

            if self.game.has_event(
                "t3_0347_carved"
            ):

                self.interaction_ui.open_message(
                    "床板底下已經刻著：0 3 4 7。",
                    object_id
                )

                return

            self.interaction_ui.close()

            self.story_manager.complete_t3_carving()

            return

        puzzle_id = current_object.get("puzzle_id")
        door_needs_puzzle = (
            object_type == "door"
            and puzzle_id is not None
            and not self.game.is_puzzle_solved(puzzle_id)
        )
        if object_type != "puzzle" and not door_needs_puzzle:

            self.interaction_ui.open_object(
                object_id
            )

            return

        self.interaction_ui.current_object_id = (
            object_id
        )

        result = (
            self.puzzle_controller
            .open_puzzle(
                puzzle_id
            )
        )

        self.interaction_ui.result = (
            result
        )

        if result[
            "status"
        ] == "input_required":

            self.interaction_ui.mode = (
                self.puzzle_controller
                .ui_mode
            )

        else:

            self.interaction_ui.mode = (
                "message"
            )

        self.reset_interaction_focus()

    def open_echo_station(self, object_id, error=None):
        view = self.story_manager.chapter4.echo.view(object_id)
        if view is None:
            return False
        caption, options, digits = view
        self.reset_interaction_focus()
        self.interaction_ui.current_object_id = object_id
        self.interaction_ui.mode = "echo_station"
        self.interaction_ui.result = dict(caption=caption, options=options, digits=digits, error=error)
        # 每次開啟皆從支線還原文字草稿
        if object_id == "e2_anchor" and "submit" in options:
            self.interaction_ui.result["anchor_draft"] = self.game.echo_branch.anchor_draft
        return True

    def open_zero_station(self, object_id):
        chapter = self.story_manager.chapter4.final
        if not chapter.inspect(object_id):
            return False
        state = self.game.zero_investigation
        obj = self.interaction_ui.objects[object_id]
        options = {}
        back = object_id == "d_photo" and state.photo_side == "back"
        caption = obj["description"]
        if object_id == "d_photo":
            options["flip"] = "翻回正面" if back else "翻至背面"
            if back:
                caption = "你怎麼知道，這是你的記憶？兩點的位置和回信不同。"
        if object_id == "d_door":
            if state.can_open() and self.game.has_item(PHOTO):
                options["operate"] = "推開房門"
            else:
                caption = "先查看時鐘、鏡子、日記及床頭照片。"
        self.reset_interaction_focus()
        self.interaction_ui.current_object_id = object_id
        self.interaction_ui.mode = "echo_station"
        self.interaction_ui.result = dict(caption=caption, options=options, digits=None,
                                          art=obj["ui_asset"], photo_back=back)
        return True

    def _echo_click(self, buttons, position):
        for action, rect in buttons.items():
            if rect.collidepoint(position):
                return self._dispatch_echo_action(action)

    def _dispatch_echo_action(self, action):
        # 鍵盤與滑鼠共用機關動作派發
        ui = self.interaction_ui
        obj = ui.current_object_id
        if action in ("back", "panel_close"):
            if self.game.current_space == ZERO_SPACE:
                self.game.zero_investigation.station = None
            self.return_from_interaction()
            return
        if self.game.current_space == ZERO_SPACE:
            result = self.story_manager.chapter4.final.zero_action(obj, action)
            if result == "close":
                self.return_from_interaction()
            elif result == "refresh":
                self.open_zero_station(obj)
            return
        if obj == "e2_anchor":
            if action == "anchor_input_box" and "anchor_draft" in ui.result:
                ui.result["anchor_focused"] = True
                return
            if action in ("confirm", "submit"):
                action = "submit_anchor"
        if action == "travel":
            return self.story_manager.switch_room(lambda: self._echo_action(obj, action))
        return self._echo_action(obj, action)

    def _echo_action(self, obj, action):
        ui = self.interaction_ui
        result = self.story_manager.chapter4.echo.action(obj, action)
        if result == "placeholder":
            ui.open_message(CROSSROADS_TARGETS[obj], obj)
        elif result in ("close", "travel"):
            if result == "travel":
                self.pending_entry_object = obj  # 使用來源物件選擇對應出生點
            self.return_from_interaction()
        elif result in ECHO_ITEMS.values():
            self.show_dialogue_item_notification(result)
            ui.notification["echo_station"] = obj
        elif result:
            errors = {"bad_code": "讀數不吻合。可以重新輸入。",
                      "incomplete_code": "請輸入完整的四位讀數。",
                      "bad_shape": "彩帶留下的是三條邊。再仔細看它的折角。"}
            focused = ui.result.get("anchor_focused", False)
            self.open_echo_station(obj, errors.get(result))
            if focused and "anchor_draft" in ui.result:
                ui.result["anchor_focused"] = True

    def _handle_anchor_key(self, event):
        # 僅在文字框聚焦後接收數字
        result = self.interaction_ui.result
        if "anchor_draft" not in result:
            return
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return self._dispatch_echo_action("submit")
        if not result.get("anchor_focused"):
            return
        draft = result["anchor_draft"]
        digit = getattr(event, "unicode", "")
        if event.key == pygame.K_BACKSPACE:
            draft = draft[:-1]
        elif len(digit) == 1 and digit in ASCII_DIGITS:
            draft += digit
        else:
            return
        if self.game.echo_branch.set_anchor_draft(self.game.current_space, draft):
            result.update(anchor_draft=draft, error=None)

    def show_dialogue_item_notification(self, display_id):
        """用現有道具資料顯示通知。"""
        item = self.interaction_ui.objects[display_id]
        self.interaction_ui.notification = {
            "item_id": display_id,
            "name": item["name"],
            "display_description": item["description"],  # 只顯示資料，不再發放道具
        }
        self.interaction_ui.mode = "item_notification"
        self.reset_interaction_focus()

    def open_t7_circuit(self):
        """開啟 T+7 修電謎題並初始化盤面。"""
        result = self.puzzle_controller.open_puzzle("t7_circuit")
        self.interaction_ui.current_object_id = None
        self.interaction_ui.result = result
        self.interaction_ui.mode = "circuit" if result["status"] == "input_required" else "message"
        self.reset_interaction_focus()
        return result

    def leave_t7_circuit(self):
        self.interaction_ui.close()
        self.pending_entry_object = self.story_manager.return_to_chapter2_corridor()
        self.reset_interaction_focus()

    def open_anchor_terminal(self):
        if (
            self.game.anchor_age_is_ready()
            and not self.game.is_puzzle_solved("anchor_age_verification")
        ):
            self.open_anchor_age_verification()
            return

        self.interaction_ui.close()
        if self.story_manager.start_anchor_verification_dialogue():
            return
        self.interaction_ui.current_object_id = "ch2_terminal"
        self.interaction_ui.mode = "anchor_fragments"
        self.puzzle_controller.reset_anchor_drag_state()
        self.reset_interaction_focus()

    def open_anchor_age_verification(self):
        """共用自動開啟與重新查看年齡謎題入口。"""

        self.interaction_ui.close()
        result = self.puzzle_controller.open_puzzle("anchor_age_verification")
        self.interaction_ui.current_object_id = "ch2_terminal"
        self.interaction_ui.result = result
        self.interaction_ui.mode = (
            self.puzzle_controller.ui_mode
            if result.get("status") == "input_required"
            else "message"
        )
        self.reset_interaction_focus()
        return result

    def retry_demo_anchor(self):
        return self.game.demo_mode and self.game.anchor_age_is_ready() and self.retry_challenge()

    def retry_challenge(self):
        pc = self.puzzle_controller
        key = pc.puzzle_manager.retry_challenge()
        if not key:
            return False
        self.interaction_ui.close()
        pc.password_dial_states.pop(key, None)
        self.reset_interaction_focus()
        if key == "anchor_age_verification":
            self.interaction_ui.wall_transition = None
            pc.reset_anchor_drag_state()
            self.game.current_scene = "scene_13_anchor_terminal"
            self.game.complete_event("scene_13_started")
            if self.game.anchor_fragments_are_placed():
                self.game.complete_event("anchor_age_puzzle_ready")
                self.open_anchor_age_verification()
            else:
                self.open_anchor_terminal()
        return True

    def input_password_digit(self, digit):
        binary_lock = self.puzzle_controller.current_puzzle_id == "chapter1_password"
        if binary_lock and str(digit) not in ("0", "1"):
            return
        self.puzzle_controller.append_input(digit)
        if binary_lock and len(self.puzzle_controller.input_text) == self.puzzle_controller.puzzle["length"]:
            self.submit_puzzle()

    def submit_puzzle(self):
        """提交目前Puzzle並處理通用完成流程。"""

        diary_drag = self.puzzle_controller.ui_mode == "diary_drag"

        result = self.puzzle_controller.submit(
            defer_success=self.puzzle_controller.current_puzzle_id in PASSWORD_SUCCESS_DIALOGUES
        )

        self.interaction_ui.result = (
            result
        )

        status = result.get(
            "status"
        )

        if status == "success_dialogue":
            self.start_puzzle_success_dialogue(result["puzzle_id"])

        elif status == "correct":

            if diary_drag:
                self.puzzle_controller.reset_diary_drag_state()


            completion = result.get("on_complete")
            rewards = result.get("rewards", [])
            self.puzzle_controller.close_puzzle()

            if any(reward.get("type") == "item" for reward in rewards):
                self.item_notification_queue = self.get_new_item_notifications(rewards)
                self.item_notification_completion = completion
                self.item_notification_result = result
                self.item_notification_object_id = self.interaction_ui.current_object_id
                if result.get("reward_notification_order") == "before_completion":
                    self.puzzle_completion_stage = "before_completion"
                    self.show_next_item_notification()
                else:
                    self.puzzle_completion_stage = "message"
                    self.interaction_ui.mode = "message"
                    self.reset_interaction_focus()
                return result

            if completion is not None:

                self.handle_puzzle_completion(
                    completion
                )

            else:

                self.interaction_ui.mode = (
                    "message"
                )

        elif status == "game_over":

            self.interaction_ui.close()

        elif status == "wrong" and self.puzzle_controller.current_puzzle_id == "chapter1_password":
            self.interaction_ui.mode = "message"
            self.reset_interaction_focus()

        return result

    def start_puzzle_success_dialogue(self, puzzle_id):
        puzzle = self.puzzle_controller.puzzle_manager.get_puzzle(puzzle_id)
        self.interaction_ui.close()
        self.reset_interaction_focus()
        self.story_manager.start_dialogue(
            puzzle_id,
            after_action="complete_puzzle",
            lines=[{"text": puzzle["success_message"]}],
        )

    def finish_puzzle_success_dialogue(self, puzzle_id):
        result = self.puzzle_controller.puzzle_manager.apply_success(puzzle_id)
        if result["status"] != "correct":
            return

        self.item_notification_queue = self.get_new_item_notifications(result["rewards"])
        self.item_notification_completion = result["on_complete"]
        self.item_notification_result = result
        self.puzzle_completion_stage = "before_completion" if result["on_complete"] else "notifications"
        self.show_next_item_notification()

    def get_new_item_notifications(self, rewards):
        notifications = []
        for reward in rewards:
            result = reward.get("result") or {}
            if reward.get("type") == "item" and result.get("status") == "item_found":
                notifications.append(result)
                if result.get("achievement"):
                    notifications.append(result["achievement"])
        return notifications

    def reset_puzzle_completion(self):
        self.item_notification_queue = []
        self.item_notification_completion = None
        self.item_notification_result = None
        self.item_notification_object_id = None
        self.puzzle_completion_stage = None

    def acknowledge_puzzle_success(self):
        completion = self.item_notification_completion
        self.item_notification_completion = None
        self.puzzle_completion_stage = "waiting"  # 劇情接手時保留整批道具通知
        self.interaction_ui.close()
        if completion is not None and not self.handle_puzzle_completion(completion):
            self.interaction_ui.close()
        self.resume_pending_item_notifications()

    def resume_pending_item_notifications(self):
        if (
            self.puzzle_completion_stage == "waiting"
            and self.game.game_state == SPACE
            and not self.interaction_ui.is_open()
        ):
            self.puzzle_completion_stage = "notifications"
            self.show_next_item_notification()

    def finish_interaction_sequence(self):
        """先完成待顯示的獎勵，再處理互動的事後反應。"""
        self.resume_pending_item_notifications()
        if not self.interaction_ui.is_open() and self.puzzle_completion_stage is None:
            self.story_manager.check_t7_completion()  # 讀信與獎勵視窗關閉後再銜接
        if (
            self.pending_post_interaction_dialogue is None
            or self.puzzle_completion_stage is not None
            or self.game.game_state != SPACE
            or self.interaction_ui.is_open()
        ):
            return

        object_id = self.pending_post_interaction_dialogue
        self.pending_post_interaction_dialogue = None  # 播放前清除避免重複觸發反應
        if self.game.current_space == "T3" and not self.game.has_event("t3_capsule_opened"):
            self.story_manager.start_t3_search(object_id)

    def sync_chapter3_evidence(self):
        entry = EVIDENCE.get(self.game.current_scene)
        if entry is not None:
            self.reset_interaction_focus()
            self.interaction_ui.open_story_evidence(entry[0])

    def return_from_interaction(self):
        self.interaction_ui.go_back()
        self.finish_interaction_sequence()

    def show_next_item_notification(self):
        if self.item_notification_queue:
            notification = self.item_notification_queue.pop(0)
            self.interaction_ui.notification = notification
            self.interaction_ui.current_object_id = notification["item_id"]
            self.interaction_ui.mode = "item_notification"
            self.reset_interaction_focus()
            return

        if self.puzzle_completion_stage == "before_completion":
            completion = self.item_notification_completion
            self.interaction_ui.result = self.item_notification_result
            self.interaction_ui.current_object_id = self.item_notification_object_id
            self.interaction_ui.notification = None
            self.reset_puzzle_completion()
            if completion is not None:
                self.handle_puzzle_completion(completion)
            else:
                self.interaction_ui.mode = "message"
        else:
            self.reset_puzzle_completion()
            self.interaction_ui.close()
        self.reset_interaction_focus()

    def handle_puzzle_completion(
        self,
        completion
    ):
        """依Puzzle資料執行完成後的通用流程。"""

        action_type = completion.get(
            "type"
        )

        if action_type == "open_photo":

            item_id = completion.get(
                "item_id"
            )

            if item_id is None:

                self.interaction_ui.mode = (
                    "message"
                )

                return False

            self.interaction_ui.open_photo(
                item_id,
                mode=completion.get(
                    "mode",
                    "inventory"
                )
            )

            return True

        if action_type == "story_event":

            # 未來第二章若需要劇情事件可由StoryManager處理
            event_id = completion.get(
                "event"
            )

            if (
                event_id is not None
                and hasattr(
                    self.story_manager,
                    "start_puzzle_event"
                )
            ):

                handled = self.story_manager.start_puzzle_event(
                    event_id,
                    completion
                )

                if handled is True:
                    self.interaction_ui.close()
                    return True

        self.interaction_ui.mode = (
            "message"
        )
        return False

    def focus_targets(self, buttons):
        targets = rectangles(buttons)
        mode = self.interaction_ui.mode
        pc = self.puzzle_controller
        if mode == "rift" and self.interaction_ui.result.get("status") != "rift_available":
            targets.pop("enter", None)
        if mode == "circuit":
            for pos, tile in pc.circuit_tiles.items():
                if not tile["rotatable"] or pc.puzzle_manager.is_solved(pc.current_puzzle_id):
                    targets.pop(("_tiles", pos), None)
        if mode == "echo_station" and "confirm" in targets:
            targets.pop("submit", None)  # 同一個確認區的相容別名
        if mode == "sixty_seven" and self.race.phase != "race":
            targets.pop("6", None)
            targets.pop("7", None)
        if mode == "diary_drag":
            if not pc.diary_spread_index:
                targets.pop("diary_prev_page", None)
            if pc.diary_spread_index >= len(pc.diary_spreads) - 1:
                targets.pop("diary_next_page", None)
        if mode in ("anchor_fragments", "diary_drag"):
            dragging = pc.anchor_dragging_fragment if mode == "anchor_fragments" else pc.diary_dragging_page
            slots = ("slot:", "diary_slot:")
            if dragging:
                return {k: r for k, r in targets.items() if k.startswith(slots)}
            return {k: r for k, r in targets.items() if not k.startswith(slots)}
        return targets

    def activate_drag_focus(self, key, targets):
        """Enter picks up a piece, then places it using the normal drop checks."""
        if not isinstance(key, str):
            return False
        pos = targets[key].center
        if key.startswith("fragment:"):
            self.start_anchor_drag(targets, pos)
        elif key.startswith("slot:"):
            self.finish_anchor_drag(targets, pos)
        elif key.startswith("diary_page:"):
            self.start_diary_drag(key.split(":", 1)[1], targets[key], pos)
        elif key.startswith("diary_slot:"):
            self.finish_diary_drag(targets, pos)
        else:
            return False
        return True

    def reset_interaction_focus(self):
        """重新開啟Interaction時清除上一個鍵盤焦點。"""

        self.focus_id = None
        self.focus_mode = None
        self.last_buttons = {}

    def get_interaction_rect_buttons(self, buttons):
        """只保留Interaction UI中可取得Rect的控制項。"""

        if self.interaction_ui.mode in ("dial_password", "sixty_seven", "basketball"):
            return {}
        return {
            control_id: rect
            for control_id, rect in buttons.items()
            if isinstance(
                rect,
                pygame.Rect
            )
        }


    def ensure_interaction_focus(self, buttons):
        """確保目前Interaction模式具有有效鍵盤焦點。"""

        mode = self.interaction_ui.mode
        rect_buttons = self.get_interaction_rect_buttons(
            buttons
        )

        # 切換Interaction模式時重新選第一個控制項
        if mode != self.focus_mode:
            self.focus_mode = mode
            self.focus_id = None

        if not rect_buttons:
            self.focus_id = None
            return

        if self.focus_id not in rect_buttons:
            self.focus_id = next(
                iter(
                    rect_buttons
                )
            )


    def update_interaction_hover_focus(self, buttons, mouse_pos, mouse_moved=True):
        """滑鼠移到控制項時同步鍵盤焦點。"""

        self.ensure_interaction_focus(
            buttons
        )

        if not mouse_moved:
            return

        for control_id, rect in (
            self.get_interaction_rect_buttons(
                buttons
            ).items()
        ):

            if rect.collidepoint(
                mouse_pos
            ):
                self.focus_id = control_id
                break


    def move_interaction_focus(self, direction_key, buttons):
        self.ensure_interaction_focus(buttons)
        targets = self.get_interaction_rect_buttons(buttons)
        if self.focus_id in targets:
            self.focus_id = neighbor(targets, self.focus_id, direction_key)

    def activate_interaction_focus(self, buttons):
        """用Enter執行目前Interaction焦點控制項。"""

        self.ensure_interaction_focus(
            buttons
        )

        rect_buttons = self.get_interaction_rect_buttons(
            buttons
        )

        rect = rect_buttons.get(
            self.focus_id
        )

        if rect is None:
            return

        # 重用滑鼠點擊流程避免產生第二套互動邏輯
        self.handle_click(
            buttons,
            rect.center
        )

    def close_dial_password(self):
        self.interaction_ui.close()
        self.reset_interaction_focus()

    def _dismiss_covered_object(self):
        ui = self.interaction_ui
        if not curtain_blocks(self.game, ui.current_object_id):
            return False
        if self.puzzle_controller.current_puzzle_id == "t3_time_capsule":
            self.puzzle_controller.close_puzzle()
        ui.close()
        self.reset_interaction_focus()
        return True

    def handle_key(self, event):

        """處理所有Interaction UI共用鍵盤操作。"""
        if self.interaction_ui.is_open() and self._dismiss_covered_object():
            return
        if self.basketball.match:
            return self.basketball.event(event, self.last_buttons)
        if self.race is not None:
            return self.race_key(event)

        if not self.interaction_ui.is_open():
            return
        if self.interaction_ui.mode == "echo_station":
            if event.key == pygame.K_ESCAPE:
                self._dispatch_echo_action("back")
            elif self.interaction_ui.current_object_id == "e2_anchor":
                self._handle_anchor_key(event)
            return
        if self.interaction_ui.mode == "item_notification" and event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
            notification = self.interaction_ui.notification or {}
            if notification.get("item_id") == "t7_letter":
                self.open_newly_collected_t7_letter()
                return
            if notification.get("achievement"):
                self.show_next_item_notification()
                return
            if notification.get("zero_photo"):
                self.interaction_ui.close()
                self.open_zero_station("d_photo")
                return
            station = notification.get("echo_station")
            if station:
                self.interaction_ui.close()
                self.open_echo_station(station)
                return

        if self.interaction_ui.mode == "story_evidence" and event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
            return  # 必要證據視窗不接受取消操作

        if self.interaction_ui.mode == "dial_password":
            if event.key == pygame.K_ESCAPE:
                self.close_dial_password()
            return

        if self.interaction_ui.mode == "circuit":
            if event.key == pygame.K_r:
                self.puzzle_controller.reset_circuit_state()
                return
            if event.key == pygame.K_ESCAPE:
                self.interaction_ui.open_circuit_exit_confirmation()
                self.reset_interaction_focus()
                return
        elif self.interaction_ui.mode == "circuit_exit_confirmation" and event.key == pygame.K_ESCAPE:
            self.interaction_ui.mode = "circuit"
            self.reset_interaction_focus()
            return

        if self.interaction_ui.mode == "multi_input" and (self.puzzle_controller.last_result or {}).get("status") == "final_failure_pending":
            if event.key == pygame.K_RETURN:
                self.acknowledge_anchor_final_failure()
            return  # 最終失敗確認前不接受其他輸入

        if event.key == pygame.K_ESCAPE and self.interaction_ui.mode == "anchor_fragments":
            self.puzzle_controller.reset_anchor_drag_state()
            self.interaction_ui.close()
            return

        # 密碼介面仍保留數字鍵與Backspace快速輸入
        if self.interaction_ui.mode in ("password", "multi_input"):

            if (
                pygame.K_0
                <= event.key
                <= pygame.K_9
            ):
                digit = (
                    event.key
                    - pygame.K_0
                )

                self.input_password_digit(
                    digit
                )
                return

            if event.key == pygame.K_BACKSPACE:
                self.puzzle_controller.remove_input()
                return
        # 陪伴日記拖放介面支援左右方向鍵直接翻頁
        if self.interaction_ui.mode == "diary_drag":
            if event.key == pygame.K_LEFT:
                self.puzzle_controller.previous_diary_spread()
                return
            if event.key == pygame.K_RIGHT:
                self.puzzle_controller.next_diary_spread()
                return
        # 四方向鍵統一移動目前Interaction焦點
        if event.key in (
            pygame.K_UP,
            pygame.K_DOWN,
            pygame.K_LEFT,
            pygame.K_RIGHT
        ):
            self.move_interaction_focus(
                event.key,
                self.last_buttons
            )
            return

        # Enter等同點擊目前鍵盤焦點控制項
        if event.key == pygame.K_RETURN:
            self.activate_interaction_focus(
                self.last_buttons
            )
            return

        # Escape統一處理返回或關閉互動視窗
        if event.key == pygame.K_ESCAPE:

            if self.interaction_ui.mode == "photo" and self.interaction_ui.photo_mode == "story":
                return  # 劇情照片需查看背面才能離開

            if (
                self.interaction_ui.mode == "item_notification"
                and (
                    self.game.game_state == DIALOGUE
                    or self.puzzle_completion_stage in ("before_completion", "notifications")
                    or self.pending_post_interaction_dialogue is not None
                )
            ) or (
                self.puzzle_completion_stage == "message"
                and self.interaction_ui.result is self.item_notification_result
            ):
                return  # 確認成功訊息後才能繼續獎勵流程

            if self.interaction_ui.mode == "diary_drag":
                self.interaction_ui.open_diary_exit_confirmation()
                return
            if self.interaction_ui.mode == "diary_exit_confirmation":
                self.interaction_ui.mode = "diary_drag"
                return


            if self.interaction_ui.mode == "readable":
                self.close_readable()

            elif self.interaction_ui.mode == "password":
                self.interaction_ui.close()

            elif self.interaction_ui.parent_stack:
                self.return_from_interaction()

            else:
                self.interaction_ui.close()
                self.finish_interaction_sequence()

    def open_inventory_document(self, item_id, item_data):
        """開啟背包文件。"""
        self.interaction_ui.open_readable(item_id)

    def close_readable(self):
        """關閉文件後記錄首次閱讀並播放讀信劇情。"""
        item_id = self.interaction_ui.current_object_id
        self.interaction_ui.close()
        if item_id == "t7_letter" and not self.game.t7_letter_is_read():
            self.story_manager.complete_t7_letter()
        self.finish_interaction_sequence()


    def handle_click(
        self,
        buttons,
        mouse_pos
        ):
        """處理所有Interaction Popup滑鼠操作。"""
        if self.interaction_ui.is_open() and self._dismiss_covered_object():
            return
        if self.basketball.match:
            return self.basketball.click(buttons, mouse_pos)
        if self.race is not None:
            return self.race_click(buttons, mouse_pos)

        if not self.interaction_ui.is_open():

            return

        mode = self.interaction_ui.mode
        if mode in ("flower", "flower_confirm"):
            if buttons.get("operate") and buttons["operate"].collidepoint(mouse_pos):
                operate_flower(self.interaction_ui, self.game)
            elif buttons.get("back") and buttons["back"].collidepoint(mouse_pos):
                self.interaction_ui.close()
            self.reset_interaction_focus()
            return
        if mode == "water_filter":
            if buttons.get("back") and buttons["back"].collidepoint(mouse_pos):
                self.interaction_ui.close()
            elif buttons.get("activate") and buttons["activate"].collidepoint(mouse_pos):
                self.story_manager.start_water(self.interaction_ui)
            return
        if mode == "echo_station":
            return self._echo_click(buttons, mouse_pos)
        panel_close = buttons.get("panel_close")
        if panel_close is not None and panel_close.collidepoint(mouse_pos):
            self.return_from_interaction()  # 完整面板的右上角也能返回
            return

        if mode == "story_evidence":
            flip = buttons.get("flip")
            present = buttons.get("present")
            if flip and flip.collidepoint(mouse_pos):
                self.interaction_ui.photo_side = "back" if self.interaction_ui.photo_side == "front" else "front"
            elif present and present.collidepoint(mouse_pos):
                if self.story_manager.chapter3.present_evidence(self.interaction_ui.current_object_id):
                    self.interaction_ui.close()
                    self.reset_interaction_focus()
            return

        if mode == "chapter_mechanism":
            operation = buttons.get("operate")
            if operation is not None and operation.collidepoint(mouse_pos):
                obj = self.interaction_ui.current_object_id
                action = self.interaction_ui.result["action"]
                if self.game.chapter3_mechanisms.operate(self.game, obj, action):
                    if obj == "d_tank":
                        # 沿用取得通知顯示已入袋的把手
                        self.interaction_ui.current_object_id = "d_handle"
                        return self.show_dialogue_item_notification("d_handle")
                    elif obj == "d_white_door":
                        self.interaction_ui.close()
                        self.story_manager.switch_room(self.story_manager.chapter3.start_front_room, warm=True)
                    else:
                        self.interaction_ui.open_chapter_mechanism(obj)
                self.reset_interaction_focus()
            elif buttons["back"].collidepoint(mouse_pos):
                self.return_from_interaction()
            return

        if mode == "dial_password":
            if buttons["confirm"].collidepoint(mouse_pos):
                self.submit_puzzle()
            elif buttons["back"].collidepoint(mouse_pos):
                self.close_dial_password()
            else:
                for (index, step), rect in buttons["_dial_regions"].items():
                    if rect.collidepoint(mouse_pos):
                        self.puzzle_controller.turn_password_dial(index, step)
                        break
            return

        if mode == "circuit":
            reset = buttons.get("reset")
            leave = buttons.get("leave")
            if reset is not None and reset.collidepoint(mouse_pos):
                self.puzzle_controller.reset_circuit_state()
            elif leave is not None and leave.collidepoint(mouse_pos):
                self.interaction_ui.open_circuit_exit_confirmation()
                self.reset_interaction_focus()
            else:
                for position, rect in buttons.get("_tiles", {}).items():
                    if rect.collidepoint(mouse_pos):
                        result = self.puzzle_controller.rotate_circuit_tile(
                            *position,
                            defer_success=self.puzzle_controller.current_puzzle_id == "t7_circuit",
                        )
                        if result["status"] == "success_dialogue":
                            self.start_puzzle_success_dialogue(result["puzzle_id"])
                        elif result["status"] == "correct":
                            self.interaction_ui.result = result
                            self.handle_puzzle_completion(result["on_complete"])
                        break
            return

        if mode == "circuit_exit_confirmation":
            continue_button = buttons.get("continue")
            leave = buttons.get("leave")
            if continue_button is not None and continue_button.collidepoint(mouse_pos):
                self.interaction_ui.mode = "circuit"
                self.reset_interaction_focus()
            elif leave is not None and leave.collidepoint(mouse_pos):
                self.story_manager.switch_room(self.leave_t7_circuit)
            return

        # ========================================================
        # Container
        # ========================================================

        if mode == "container":

            if (
                "close" in buttons
                and buttons[
                    "close"
                ].collidepoint(
                    mouse_pos
                )
            ):

                self.interaction_ui.close()
                self.finish_interaction_sequence()

                return

            for (
                child_id,
                rect
            ) in buttons.items():

                if child_id == "close":

                    continue

                if rect.collidepoint(
                    mouse_pos
                ):

                    self.open_container_child(
                        child_id
                    )

                    return

        # ========================================================
        # Searchable
        # ========================================================

        elif mode == "searchable":

            if buttons[
                "yes"
            ].collidepoint(
                mouse_pos
            ):

                self.interaction_ui.confirm_search()

            elif buttons[
                "no"
            ].collidepoint(
                mouse_pos
            ):

                self.interaction_ui.go_back()

        # ========================================================
        # Inspectable
        # ========================================================

        elif mode == "inspectable":

            if buttons[
                "back"
            ].collidepoint(
                mouse_pos
            ):

                self.return_from_interaction()

        # ========================================================
        # Rift
        # ========================================================

        elif mode == "rift":

            if buttons[
                "enter"
            ].collidepoint(
                mouse_pos
            ):

                if (
                    self.interaction_ui.result[
                        "status"
                    ]
                    == "rift_available"
                ):

                    # 切換前先保存來源裂隙與預期目的空間
                    source_rift_id = (
                        self.interaction_ui.current_object_id
                    )

                    target_space = (
                        self.interaction_ui.result.get(
                            "target_space"
                        )
                    )

                    def enter_rift():
                        self.interaction_ui.confirm_rift()
                        if self.game.current_space == target_space:
                            self.pending_entry_rift = source_rift_id

                    self.story_manager.switch_room(enter_rift)

            elif buttons[
                "cancel"
            ].collidepoint(
                mouse_pos
            ):

                self.interaction_ui.close()

        # ========================================================
        # Password
        # ========================================================

        elif mode == "exit_confirmation":

            if buttons["leave"].collidepoint(
                mouse_pos
            ):

                self.story_manager.switch_room(self.confirm_time_room_exit)
                return

            if buttons["cancel"].collidepoint(
                mouse_pos
            ):

                self.interaction_ui.close()
                return

        elif mode == "diary_drag":

            if "_drag_rects" not in buttons:
                return

            # 翻頁按鈕 (< / >)
            if (
                "diary_prev_page" in buttons
                and buttons["diary_prev_page"].collidepoint(mouse_pos)
            ):
                self.puzzle_controller.previous_diary_spread()
                return

            if (
                "diary_next_page" in buttons
                and buttons["diary_next_page"].collidepoint(mouse_pos)
            ):
                self.puzzle_controller.next_diary_spread()
                return

            drag_rects = buttons.get(
                "_drag_rects",
                {}
            )

            # 先判斷頁面，避免按鈕區搶事件
            for page_id, rect in reversed(
                list(
                    drag_rects.items()
                )
            ):

                if rect.collidepoint(
                    mouse_pos
                ):

                    self.start_diary_drag(
                        page_id,
                        rect,
                        mouse_pos
                    )

                    return

            if buttons["confirm"].collidepoint(
                mouse_pos
            ):

                result = (
                    self.submit_puzzle()
                )

                self.interaction_ui.result = (
                    result
                )

                return

            if buttons["reset"].collidepoint(
                mouse_pos
            ):

                self.puzzle_controller.reset_diary_drag_state()

                self.interaction_ui.result = {
                    "status": "input_required",
                    "message": ""
                }

                return

            if buttons["exit"].collidepoint(
                mouse_pos
            ):

                self.interaction_ui.open_diary_exit_confirmation()

                return

        elif mode == "diary_exit_confirmation":

            if buttons["cancel"].collidepoint(
                mouse_pos
            ):

                self.interaction_ui.mode = "diary_drag"

                return

            if buttons["confirm"].collidepoint(
                mouse_pos
            ):

                self.puzzle_controller.discard_diary_drag()

                self.interaction_ui.close()

                return

        elif mode == "diary_reader":

            if (
                buttons.get(
                    "can_previous"
                )
                and buttons[
                    "previous"
                ].collidepoint(
                    mouse_pos
                )
            ):

                self.puzzle_controller.diary_reader_page -= 1
                return

            if (
                buttons.get(
                    "can_next"
                )
                and buttons[
                    "next"
                ].collidepoint(
                    mouse_pos
                )
            ):

                self.puzzle_controller.diary_reader_page += 1
                return

            if buttons[
                "close"
            ].collidepoint(
                mouse_pos
            ):

                self.interaction_ui.close()
                return

        elif mode == "sequence":

            for button_id, rect in buttons.items():
                if button_id.startswith("page:") and rect.collidepoint(mouse_pos):
                    item_id = button_id.split(":", 1)[1]
                    if item_id in self.puzzle_controller.sequence_input:
                        self.puzzle_controller.remove_sequence_item(item_id)
                    else:
                        self.puzzle_controller.append_sequence_item(item_id)
                    return

            if buttons["clear"].collidepoint(mouse_pos):
                self.puzzle_controller.clear_sequence()
            elif buttons["submit"].collidepoint(mouse_pos):
                self.submit_puzzle()
            elif buttons["back"].collidepoint(mouse_pos):
                self.interaction_ui.close()

        elif mode == "anchor_fragments":
            if buttons["close"].collidepoint(mouse_pos):
                self.puzzle_controller.reset_anchor_drag_state()
                self.interaction_ui.close()
            return

        elif mode == "multi_input":

            if (self.puzzle_controller.last_result or {}).get("status") == "final_failure_pending":
                if buttons["ack_failure"].collidepoint(mouse_pos):
                    self.acknowledge_anchor_final_failure()
                return

            for button_id, rect in buttons.items():
                if button_id.startswith("field:") and rect.collidepoint(mouse_pos):
                    self.puzzle_controller.set_active_field(button_id.split(":", 1)[1])
                    return
            for digit in map(str, range(10)):
                if buttons[digit].collidepoint(mouse_pos):
                    self.puzzle_controller.append_input(digit)
                    return
            if buttons["clear"].collidepoint(mouse_pos):
                self.puzzle_controller.clear_active_multi_input()
            elif buttons["submit"].collidepoint(mouse_pos):
                self.submit_puzzle()
            elif buttons["back"].collidepoint(mouse_pos):
                self.interaction_ui.close()

        elif mode == "password":

            for digit in (
                "0", "1", "2", "3", "4",
                "5", "6", "7", "8", "9"
            ):

                if (
                    digit in buttons
                    and buttons[
                        digit
                    ].collidepoint(
                        mouse_pos
                    )
                ):

                    self.input_password_digit(
                        digit
                    )

                    return

            if self.puzzle_controller.current_puzzle_id == "chapter1_password":
                return

            if buttons[
                "clear"
            ].collidepoint(
                mouse_pos
            ):

                self.puzzle_controller.clear_input()

            elif buttons[
                "submit"
            ].collidepoint(
                mouse_pos
            ):

                self.submit_puzzle()

            elif buttons[
                "back"
            ].collidepoint(
                mouse_pos
            ):

                self.interaction_ui.close()

        # ========================================================
        # Photo
        # ========================================================

        elif mode == "photo":

            if buttons[
                "front"
            ].collidepoint(
                mouse_pos
            ):

                self.interaction_ui.view_photo_front()

            elif buttons[
                "back"
            ].collidepoint(
                mouse_pos
            ):

                result = (
                    self.interaction_ui
                    .view_photo_back()
                )

                if (
                    result.get(
                        "status"
                    )
                    == "photo_story_triggered"
                ):

                    self.interaction_ui.close()

                    self.story_manager.start_photo_story(
                        result
                    )

            elif (
                buttons[
                    "allow_close"
                ]
                and buttons[
                    "close"
                ].collidepoint(
                    mouse_pos
                )
            ):

                self.interaction_ui.close()

        # ========================================================
        # Door
        # ========================================================

        elif mode == "door":

            if (
                "enter" in buttons
                and buttons[
                    "enter"
                ].collidepoint(
                    mouse_pos
                )
            ):

                key = self.interaction_ui.current_object_id
                obj = self.interaction_ui.objects.get(key, {})
                if obj.get("type") == "optional_passage":
                    self.interaction_ui.close()
                    if (self.game.demo_mode or self.game.current_space != obj["space"]
                            or (key == "ch2_retro_gate" and not self.game.has_event("retro_pixel_found"))):
                        return
                    self.pending_entry_object = key
                    self.game.enter_space(obj["target_space"])
                    return

                result = (
                    self.interaction_ui
                    .confirm_door()
                )

                if (
                    result.get(
                        "status"
                    )
                    == "chapter_end"
                ):

                    self.interaction_ui.close()

                    self.story_manager.start_chapter_end(
                        result
                    )

                elif result.get("status") == "scene_transition" and result.get("target_scene") == "scene_14":
                    self.interaction_ui.close()
                    self.reset_interaction_focus()
                    self.story_manager.start_scene_14()

            elif (
                "cancel" in buttons
                and buttons[
                    "cancel"
                ].collidepoint(
                    mouse_pos
                )
            ):

                self.interaction_ui.close()

            elif (
                "close" in buttons
                and buttons[
                    "close"
                ].collidepoint(
                    mouse_pos
                )
            ):

                self.interaction_ui.close()

        # ========================================================
        # Item
        # ========================================================

        elif mode == "readable":

            if buttons["close"].collidepoint(mouse_pos):
                self.close_readable()

        elif mode == "item":

            if self.interaction_ui.current_object_id == PHOTO and (flip := buttons.get("flip")) and flip.collidepoint(mouse_pos):
                result = self.interaction_ui.result
                result["photo_back"] = not result.get("photo_back", False)
            elif buttons[
                "close"
            ].collidepoint(
                mouse_pos
            ):

                self.interaction_ui.close()

        # ========================================================
        # Item Notification
        # ========================================================

        elif mode == "item_notification":

            if buttons[
                "ok"
            ].collidepoint(
                mouse_pos
            ):
                notification = self.interaction_ui.notification or {}
                station = notification.get("echo_station")
                if notification.get("item_id") == "t7_letter":
                    self.open_newly_collected_t7_letter()
                elif notification.get("achievement"):
                    self.show_next_item_notification()
                elif notification.get("zero_photo"):
                    self.interaction_ui.close()
                    self.open_zero_station("d_photo")
                elif station:
                    self.interaction_ui.close()
                    self.open_echo_station(station)
                elif self.puzzle_completion_stage in ("before_completion", "notifications"):
                    self.show_next_item_notification()
                    self.finish_interaction_sequence()
                else:
                    self.return_from_interaction()

        # ========================================================
        # Message
        # ========================================================

        elif mode == "message":

            ok_button = buttons.get("ok")
            if ok_button is not None and ok_button.collidepoint(mouse_pos):

                if (
                    self.puzzle_completion_stage == "message"
                    and self.interaction_ui.result is self.item_notification_result
                ):
                    self.acknowledge_puzzle_success()
                elif (
                    self.puzzle_controller.current_puzzle_id == "chapter1_password"
                    and self.interaction_ui.result.get("status") == "wrong"
                ):
                    self.interaction_ui.mode = "password"
                    self.reset_interaction_focus()
                else:
                    self.return_from_interaction()


    def open_newly_collected_t7_letter(self):
        """確認取得信件後直接顯示內容，閱讀後才可繼續。"""
        self.interaction_ui.close()
        self.open_inventory_document("t7_letter", self.interaction_ui.objects["t7_letter"])

    def open_container_child(
        self,
        child_id
    ):
        """
        開啟Container子物件。

        已搜尋過的Searchable不再顯示是/否，
        而是直接顯示empty_text。
        """

        child = self.interaction_ui.objects[
            child_id
        ]

        if child.get("easter_egg") and (
            self.game.demo_mode or self.interaction_ui.mode != "container"
            or not any(entry["object_id"] == child_id for entry in self.interaction_ui.result["contents"])
        ):
            return

        hide_item_id = child.get("hide_after_discovered")
        if hide_item_id is not None and not self.game.source_available(hide_item_id):
            return

        if child["type"] == "item" and child.get("collectable"):
            if not self.game.source_available(child_id):
                return

            result = collect_item(self.game, child_id, self.interaction_ui.objects)
            if result["status"] != "item_found":
                return
            self.interaction_ui.push_current()
            if result.get("achievement"):
                self.item_notification_queue.append(result["achievement"])
            self.interaction_ui.current_object_id = child_id
            self.interaction_ui.result = result
            self.interaction_ui.notification = result
            self.interaction_ui.mode = "item_notification"
            return

        if child[
            "type"
        ] == "searchable":

            item_id = child.get(
                "item"
            )

            if (
                item_id is not None
                and not self.game.source_available(
                    item_id
                )
            ):

                self.interaction_ui.push_current()

                self.interaction_ui.current_object_id = (
                    child_id
                )

                self.interaction_ui.result = (
                    search_object(
                        self.game,
                        child_id,
                        self.interaction_ui.objects
                    )
                )

                self.interaction_ui.mode = (
                    "message"
                )

                return

        if child["type"] in ("puzzle", "carving_target"):
            if child["type"] == "carving_target":
                self.interaction_ui.push_current()  # 床板提示結束後先回到床的容器
            self.open_object(child_id)
        else:
            self.interaction_ui.open_child(child_id)

    def draw_focus(
        self,
        screen,
        buttons
    ):
        """繪製方向鍵與Enter目前作用的控制項外框。"""

        self.ensure_interaction_focus(
            buttons
        )

        rect = self.get_interaction_rect_buttons(
            buttons
        ).get(
            self.focus_id
        )

        if rect is None:
            return

        if (
            self.interaction_ui.mode == "password"
            and self.puzzle_controller.current_puzzle_id == "chapter1_password"
            and self.focus_id in ("1", "0")
        ):
            pygame.draw.rect(screen, (255, 220, 0), rect.inflate(8, 8), width=3, border_radius=6)
            return

        pygame.draw.rect(
            screen,
            (255, 225, 120),
            rect.inflate(6, 6),
            width=3,
            border_radius=9
        )


    def confirm_time_room_exit(self):
        """確認離開時間房並保存返回白色走廊的出生門。"""

        self.interaction_ui.close()

        entry_object = (
            self.story_manager
            .return_to_chapter2_corridor()
        )

        self.pending_entry_object = (
            entry_object
        )

        return entry_object


    def start_anchor_drag(self, buttons, mouse_pos):
        """開始拖曳尚未固定於凹槽的時間碎片。"""
        if buttons.get("close") and buttons["close"].collidepoint(mouse_pos):
            self.puzzle_controller.reset_anchor_drag_state()
            self.interaction_ui.close()
            return True
        pc = self.puzzle_controller
        if self.game.anchor_verification_complete():
            return False  # 驗證成功後僅保留返回操作
        for key, rect in buttons.items():
            if key.startswith("fragment:") and rect.collidepoint(mouse_pos):
                item_id = key.split(":", 1)[1]
                if not self.game.has_item(item_id) or item_id in pc.anchor_slots.values():
                    return False
                pc.anchor_dragging_fragment = item_id
                pc.anchor_drag_offset = (mouse_pos[0] - rect.x, mouse_pos[1] - rect.y)
                pc.anchor_fragment_positions[item_id] = rect.topleft
                return True
        return False

    def update_anchor_drag(self, mouse_pos):
        """滑鼠移動只更新碎片的暫時畫面座標。"""
        pc = self.puzzle_controller
        if pc.anchor_dragging_fragment:
            pc.anchor_fragment_positions[pc.anchor_dragging_fragment] = (
                mouse_pos[0] - pc.anchor_drag_offset[0], mouse_pos[1] - pc.anchor_drag_offset[1]
            )

    def finish_anchor_drag(self, buttons, mouse_pos):
        """放對凹槽才固定碎片並保存放置狀態。"""
        pc = self.puzzle_controller
        item_id = pc.anchor_dragging_fragment
        if item_id is None:
            return
        result = None
        for key, rect in buttons.items():
            if key.startswith("slot:") and rect.collidepoint(mouse_pos):
                result = pc.place_anchor_fragment(item_id, key.split(":", 1)[1])
                break
        pc.reset_anchor_drag_state()  # 空白與錯槽放置皆回到原本位置
        if result:
            self.interaction_ui.result = result
            if result["status"] == "anchor_complete":
                self.interaction_ui.close()
                self.story_manager.complete_anchor_fragments()

    def acknowledge_anchor_final_failure(self):
        """確認白牆完全吞沒走廊後結束遊戲。"""
        from game_states import GAME_OVER
        if (self.puzzle_controller.last_result or {}).get("status") == "final_failure_pending":
            self.interaction_ui.close()
            self.game.game_state = GAME_OVER

    def start_diary_drag(self, page_id, page_rect, mouse_pos):
        self.puzzle_controller.start_diary_drag(page_id, page_rect.topleft, mouse_pos)

    def update_diary_drag(self, mouse_pos):
        self.puzzle_controller.update_diary_drag(mouse_pos)

    def finish_diary_drag(self, buttons, mouse_pos):
        for name, rect in buttons.items():
            if name.startswith("diary_slot:") and rect.collidepoint(mouse_pos):
                self.puzzle_controller.finish_diary_drag(name.split(":", 1)[1])
                return

        self.puzzle_controller.finish_diary_drag(None)


    def recover_time_items(self, puzzle_id):
        """已解鎖的來源只補回化灰物品，不再結算謎題或劇情。"""
        if puzzle_id not in ("t0_bedside_drawer", "t7_desk_drawer", "t0_diary_restore"):
            return False
        if not self.game.is_puzzle_solved(puzzle_id):
            return False
        rewards = self.puzzle_controller.puzzle_manager.puzzles[puzzle_id]["rewards"]
        recovered = []
        for reward in rewards:
            item = reward.get("value")
            if (reward["type"] == "item" and item in self.game.chapter2_time.ashed
                    and self.game.source_available(item)):
                recovered.append(collect_item(self.game, item, self.interaction_ui.objects))
        if not recovered:
            return False
        self.item_notification_queue = recovered
        self.puzzle_completion_stage = "notifications"
        self.show_next_item_notification()
        return True

    def open_fixed_diary(self):
        """開啟完成後的陪伴日記閱讀器。"""

        self.puzzle_controller.diary_reader_page = (
            0
        )

        self.interaction_ui.open_diary_reader(
            "t0_fixed_diary"
        )
