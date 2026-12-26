from dataclasses import dataclass
from copy import deepcopy
import logging

import pygame

import managers.save_manager as save_manager
from game_states import CHOICE, DIALOGUE, GAME_OVER, PASSWORD, SPACE, SUCCESS
from managers.ending_manager import COMPLETED_ENDINGS
from managers.game_manager import GameManager
from story.chapter4_story import CHECKPOINTS, CHECKPOINT_SCENES, PARKOUR_CHECKPOINT_IDS, checkpoint_ready
from managers.interaction_target_manager import filter_available
from managers.save_manager import VALID_SAVE_SLOTS, get_save_slot_info


MAP_CHECKPOINTS = {"AS-02", "AS-03", "AS-05", "AS-W01"} | {
    key for key, (_, _, _, space) in CHECKPOINTS.items() if space is not None
}
CHOICE_CHECKPOINTS = {"AS-01": "scene_04_choice", "AS-06": "scene_18_choice", "AS-07": "scene_19_choice"}


@dataclass(frozen=True)
class AutosaveResult:
    status: str
    checkpoint_id: str | None
    slot: int | None


class SaveController:
    """管理選擇欄位、確認與回到遊戲的介面流程。"""

    START_ACTIONS = (("new", "開始新遊戲"), ("load", "讀取進度"), ("back", "返回"))

    def __init__(self, *, game=None, player=None, hotbar_controller=None,
                 dialogue_controller=None, story_manager=None, settings=None, formal_play=None,
                 retry_snapshot=None, trial_mode=None):
        self.retry_snapshot = retry_snapshot
        self.trial_mode = trial_mode
        self.settings = settings
        self.formal_play = formal_play
        self._pending_map_save = None
        self._last_attempt = None
        self.notice = None
        self.last_autosave_result = AutosaveResult("inactive", None, None)
        self.game = game
        self.player = player
        self.hotbar_controller = hotbar_controller
        self.dialogue_controller = dialogue_controller
        self.story_manager = story_manager
        self.active_save_slot = None
        if self.settings is not None:
            self.settings.can_edit_slot = self.can_change_autosave
        self.close()

    def execute_action(self, action, *, screen_size=None, player_viewport_size=None,
                       restore_loaded_session=None, start_new_game=None):
        """執行已確認的存讀檔操作，並回傳主畫面切換指令。"""
        if action is None or getattr(self.game, "demo_mode", False):
            return None

        operation, slot = action
        if operation in ("new", "load", "menu"):
            self.cancel_map_checkpoint()
        if operation in ("save", "reset") and not self.can_manage_slots():
            return None
        if operation == "save" and self.formal_play and not self.formal_play():
            return None
        if operation in ("save", "load", "reset"):
            self.selected_slot = slot
        if operation == "save":
            try:
                self._save(slot, screen_size, player_viewport_size, screenshot=self.screenshot)
            except (OSError, ValueError, pygame.error):
                self.complete("save", False)
            else:
                if self.return_after_save and self.is_result():
                    return self._return_to_menu()
                self.complete("save", True)
        elif operation == "load":
            session = {}
            metadata = {}
            success = save_manager.load_game(
                self.game, slot, self.player, self.hotbar_controller, restored_session=session,
                restored_metadata=metadata,
            )
            if success:
                if self.settings is not None:
                    self.settings.use_slot(slot, metadata)
                restore_loaded_session(session)  # 由遊戲主程式還原畫面與執行狀態
            self.complete("load", success)
        elif operation == "reset":
            try:
                save_manager.reset_save(slot)
            except OSError:
                self.complete("reset", False)
            else:
                if self.settings is not None:
                    self.settings.forget_override(slot)
                    if slot == self.active_save_slot:
                        self.settings.use_slot()
                self.complete("reset", True)
        elif operation == "new":
            self.active_save_slot = slot
            if self.settings is not None:
                self.settings.use_slot(slot)
            self.close()
            start_new_game()
        else:
            if operation == "menu":
                return self._return_to_menu()
            self.close()
            return operation
        return None

    def _return_to_menu(self):
        self.active_save_slot = None
        if self.settings is not None:
            self.settings.use_slot()
        if self.story_manager is not None:
            self.story_manager.water_return = None
        self.close()
        return "menu"

    def reset_autosave_ui(self):
        self.cancel_map_checkpoint()
        self.notice = None

    def notice_alpha(self):
        if self.notice is None:
            return 0
        elapsed = pygame.time.get_ticks() - self.notice[1]
        return round(255 * max(0, min(1, elapsed / 150, (2000 - elapsed) / 250)))

    def notice_lines(self):
        if self.notice is None:
            return None
        result, start = self.notice
        if pygame.time.get_ticks() - start >= 2000:
            self.notice = None
            return None
        if result.status == "saved":
            return "自動存檔完成", f"存檔 {result.slot}"
        return "自動存檔失敗", "請手動存檔"

    def dialogue_checkpoint(self, screen_size):
        event = self.story_manager.autosave_event
        if not event or event[0] not in MAP_CHECKPOINTS:
            return self.autosave_active_slot(screen_size)
        # 地圖事件只交給下一次出生配置結算，不能補存到下一個房間或欄位。
        if (self.settings is None or self.settings.autosave_enabled is not True
                or not self._can_autosave() or event[1] is self._last_attempt):
            return self.autosave_active_slot(screen_size)
        self._pending_map_save = (event, self.active_save_slot)
        return False

    @property
    def pending_checkpoint_id(self):
        if self._pending_map_save:
            event, _ = self._pending_map_save
            return event[0]
        return None

    def cancel_map_checkpoint(self):
        if self._pending_map_save:
            event, slot = self._pending_map_save
            self._pending_map_save = None
            if event is self.story_manager.autosave_event:
                self._last_attempt = event[1]
                self.last_autosave_result = AutosaveResult("blocked", event[0], slot)

    def finish_map_checkpoint(self, screen_size, viewport_size):
        if not self._pending_map_save:
            return False
        event, slot = self._pending_map_save
        if event is not self.story_manager.autosave_event or slot != self.active_save_slot:
            self.cancel_map_checkpoint()
            return False
        self._pending_map_save = None
        return self.autosave_active_slot(screen_size, player_viewport_size=viewport_size)

    def can_manage_slots(self):
        return not (getattr(self.game, "demo_mode", False)
                    or getattr(self.game, "egg_save_locked", False) or (self.trial_mode and self.trial_mode()))

    def can_change_autosave(self):
        return self._can_autosave() and self.game.game_state != GAME_OVER

    def _can_autosave(self):
        slot = self.active_save_slot
        return (type(slot) is int and slot in VALID_SAVE_SLOTS
                and (self.formal_play is None or self.formal_play())
                and self.can_manage_slots() and not self.game.chapter3_trial
                and not getattr(self.story_manager, "water", None)
                and not getattr(self.story_manager, "water_pending", False))

    def _safe_map_checkpoint(self, checkpoint):
        game = self.game
        expected = PASSWORD if checkpoint == "AS-03" else SPACE
        if game.game_state != expected or self.player is None:
            return False
        if checkpoint == "AS-02":
            return (game.current_scene == "scene_09_corridor" and game.chapter == 2
                    and game.has_event("t0_unlocked") and self.story_manager.chapter2_entry_playing)
        if checkpoint == "AS-03":
            return (game.anchor_age_is_ready() and game.has_event("anchor_fragments_placed")
                    and game.has_event("anchor_age_ui_opened")
                    and "anchor_age_verification" not in game.puzzle_attempts
                    and not game.is_puzzle_solved("anchor_age_verification")
                    and not game.has_event("anchor_verified"))
        return (game.current_scene == "exploration" and game.current_space == "D1"
                and game.has_event("chapter_2_completed") and game.has_event("palm_evidence")
                and game.collapse.remaining is not None)

    def _safe_choice_checkpoint(self, checkpoint):
        game = self.game
        choice = self.story_manager.choice_controller
        if (game.game_state != CHOICE or game.current_scene != CHOICE_CHECKPOINTS[checkpoint]
                or choice.choice_id != game.current_scene or choice.finished
                or {option["id"] for option in choice.options} != {"A", "B", "C"}
                or self.story_manager.dialogue_after_action is not None):
            return False
        if checkpoint == "AS-01":
            return game.chapter == 0
        retry = game.chapter3_retry
        if (not retry or retry["gm_trial"] or not game.has_event("d_white_door_opened")
                or game.chapter4_route is not None):
            return False
        return checkpoint == "AS-06" or (game.counting is not None and game.counting.phase == "final")

    def _safe_checkpoint(self, checkpoint):
        game = self.game
        if checkpoint == "AS-W01":
            return self.player is not None and filter_available(game) and not game.has_event("ending_water_world")
        if checkpoint in CHECKPOINTS:
            if checkpoint in MAP_CHECKPOINTS and self.player is None:
                return False
            if checkpoint == "AS-B04":
                dialogue = self.dialogue_controller
                if (not dialogue or dialogue.finished or dialogue.dialogue_id != game.current_scene
                        or dialogue.current_index != 0 or self.story_manager.dialogue_after_action != "chapter4_b_dialogue"):
                    return False
            return checkpoint_ready(game, checkpoint)
        if checkpoint in MAP_CHECKPOINTS:
            return self._safe_map_checkpoint(checkpoint)
        if game.current_space is not None:
            return False
        if checkpoint in CHOICE_CHECKPOINTS:
            return self._safe_choice_checkpoint(checkpoint)
        if checkpoint in ("AS-04", "AS-08"):
            chapter = 2 if checkpoint == "AS-04" else 3
            return (game.game_state == SUCCESS and game.chapter == chapter
                    and game.current_scene == f"chapter_{chapter}_end"
                    and game.has_event(f"chapter_{chapter}_completed")
                    and (chapter == 2 or game.chapter4_route in ("A", "B", "C")))
        run = game.parkour
        return (game.game_state == DIALOGUE and game.chapter4_route == "A"
                and game.chapter == 3 and game.has_event("chapter_3_completed")
                and run is not None and 0 <= run.section < len(CHECKPOINT_SCENES)
                and checkpoint == PARKOUR_CHECKPOINT_IDS[run.section]
                and run.section in run.completed and game.has_event(f"chapter4_a_anchor_{run.section + 1}")
                and game.current_scene == CHECKPOINT_SCENES[run.section]
                and self.story_manager.dialogue_after_action == "chapter4_follow_checkpoint"
                and self.dialogue_controller is not None and not self.dialogue_controller.finished
                and self.dialogue_controller.dialogue_id == game.current_scene)

    def autosave_active_slot(self, screen_size, *, player_viewport_size=None):
        """同步處理一次事件。維持布林回傳，通知端可讀取 last_autosave_result。"""
        slot = self.active_save_slot
        event = getattr(self.story_manager, "autosave_event", None)
        checkpoint, token = event or (None, None)

        def report(status):
            self.last_autosave_result = AutosaveResult(status, checkpoint, slot)
            if status in ("saved", "failed"):
                self.notice = self.last_autosave_result, pygame.time.get_ticks()
            return status == "saved"

        if event is None:
            return report("inactive")
        if token is self._last_attempt:
            return report("duplicate")
        # 消耗通知而非記為成功，關閉或失敗時不排程補寫。
        self._last_attempt = token
        if self.settings is None or self.settings.autosave_enabled is not True:
            return report("inactive")
        if (not self._can_autosave()
                or (checkpoint in MAP_CHECKPOINTS and not player_viewport_size)
                or not self._safe_checkpoint(checkpoint)):
            return report("blocked")
        try:
            viewport = player_viewport_size if checkpoint in MAP_CHECKPOINTS else None
            self._save(slot, screen_size, viewport, screenshot=None, autosave=True)
        except (OSError, TypeError, ValueError, pygame.error) as error:
            logging.warning("Autosave %s slot %s failed: %s", checkpoint, slot, error)
            return report("failed")
        return report("saved")

    def _write_progress(self, game, slot, *args, **kwargs):
        if self.settings is not None:
            kwargs["autosave_enabled"] = self.settings.autosave_enabled
        metadata = save_manager.save_game(game, slot, *args, **kwargs)
        if self.settings is not None:
            self.settings.forget_override(slot)
            self.settings.use_slot(slot, metadata)

    def is_result(self):
        return (getattr(self.game, "game_state", None) == GAME_OVER
                or (getattr(self.game, "game_state", None) == SUCCESS
                    and self.game.current_scene in COMPLETED_ENDINGS))

    def _save(self, slot, screen_size, player_viewport_size, *, screenshot, autosave=False):
        session = {"screen_size": list(screen_size)}
        if player_viewport_size is not None:
            session["player_viewport_size"] = list(player_viewport_size)  # 區分新版與舊版角色座標基準
        if self.game.game_state == GAME_OVER:
            if (autosave or not self.return_after_save or not self.retry_snapshot
                    or self.game.chapter3_trial or not self.player
                    or (self.formal_play and not self.formal_play())):
                raise ValueError("Only a manual return-to-menu save is allowed")
            retry = self.retry_snapshot()
            if retry.anchor_age_is_ready():
                session["resume_age_verification"] = True
            self._write_progress(retry, slot, self.player, self.hotbar_controller,
                                 None, session=session, validate=True)
            return
        if self.is_result():
            if autosave or self.game.chapter3_trial or getattr(self.story_manager, "water_pending", False):
                raise ValueError("Cannot save an unfinished or trial ending")
            ending = COMPLETED_ENDINGS[self.game.current_scene]
            if ending == "water_world":
                snapshot = getattr(self.story_manager, "water_return", None)
                if snapshot:
                    resume, player, viewport = snapshot
                    session["player_viewport_size"] = list(viewport)
                else:
                    # 舊版終止畫面沒有進場快照，從 D2 的合法出生點續玩。
                    resume, player = deepcopy(self.game), None
                    resume.story_events = [e for e in resume.story_events if e != "ending_water_world"]
                    resume.current_scene = "exploration"
                    resume.enter_space("D2")
                self._write_progress(resume, slot, player, self.hotbar_controller, None, session=session, validate=True)
            elif ending == "bad_end_01":
                # save_game 只將 Scene 18 快照套用至序列化副本。
                self._write_progress(self.game, slot, None, None, None, session=session, validate=True)
            else:
                self._write_progress(GameManager(), slot, None, None, None, session=session, validate=True)
            return
        dialogue = self.dialogue_controller
        if dialogue is not None and not dialogue.finished and (
            self.game.game_state == DIALOGUE
            or (self.story_manager is not None and self.story_manager.chapter2_entry_playing)
        ):  # 一般遊戲仍可保存走廊字幕進度
            session["dialogue"] = {  # 保留原有對話存檔的欄位與結構
                "id": dialogue.dialogue_id,
                "lines": getattr(dialogue, "source_lines", dialogue.lines),
                "index": dialogue.current_index,
                "visible_characters": dialogue.visible_characters,
                "after_action": self.story_manager.dialogue_after_action,
                "target_space": self.story_manager.pending_target_space,
            }
            if getattr(dialogue, "language", None) == "en":
                session["dialogue"]["display_length"] = len(dialogue.display_line()["text"])
            if getattr(dialogue, "page_start", 0):
                session["dialogue"]["page_start"] = dialogue.page_start
        if autosave:
            checkpoint = self.story_manager.autosave_event[0]
            session["checkpoint_id"] = checkpoint
            player = self.player if checkpoint in MAP_CHECKPOINTS else None
            self._write_progress(self.game, slot, player, self.hotbar_controller, None,
                                   session=session, validate=True)
        else:
            self._write_progress(self.game, slot, self.player, self.hotbar_controller,
                                   screenshot, session=session)

    def close(self):
        self.mode = None
        self.operation = None
        self.selected_slot = None
        self.delete_click_slot = None
        self.focused_slot = VALID_SAVE_SLOTS[0]
        self.focused_action = None
        self.slots = {}
        self.screenshot = None
        self.return_after_save = False
        self.message = ""

    def open_start(self):
        self.close()
        self.show("start")

    def open_ingame(self, screenshot, return_after_save=False):
        self.close()
        self.screenshot = screenshot
        self.return_after_save = return_after_save
        if return_after_save:
            self.show("return")
        else:
            self.open_slots("save")

    def open_slots(self, operation, preferred_slot=None):
        self.operation = operation
        self.slots = {slot: get_save_slot_info(slot) for slot in VALID_SAVE_SLOTS}
        for slot, info in self.slots.items():
            if info["exists"]:
                meta = info["metadata"]
                info["autosave_enabled"] = (self.settings.slot_autosave(slot, meta)
                                            if self.settings is not None else meta.get("autosave_enabled") is True)
        self.focused_slot = preferred_slot or self.active_save_slot or VALID_SAVE_SLOTS[0]
        self.show("slots")

    def show(self, mode):
        self.mode = mode
        choices = self.action_choices()
        self.focused_action = "cancel" if mode in ("delete_confirm_1", "delete_confirm_2") else (
            choices[0][0] if choices else None
        )

    def action_choices(self):
        if self.mode == "start":
            return self.START_ACTIONS
        if self.mode in ("return", "confirm", "overwrite", "saved", "error",
                         "delete_confirm_1", "delete_confirm_2", "deleted", "delete_error"):
            return self.confirmation()[1]
        return ()

    def handle_navigation(self, key):
        if key == "reset" and self.mode == "slots" and self.operation == "load" and self.can_manage_slots():
            self.selected_slot = None
            self.delete_click_slot = None
            self.show("delete_select")
            return None
        if key == "escape":
            return self.back()
        selecting_slot = self.mode in ("slots", "delete_select")
        if key == "enter":
            return self.activate(self.focused_slot if selecting_slot else self.focused_action)

        if selecting_slot and key in ("up", "down"):
            self.delete_click_slot = None
            index = VALID_SAVE_SLOTS.index(self.focused_slot)
            step = 1 if key == "down" else -1
            self.focused_slot = VALID_SAVE_SLOTS[(index + step) % len(VALID_SAVE_SLOTS)]
        elif (
            (self.mode == "start" and key in ("up", "down"))
            or (not selecting_slot and self.mode != "start" and key in ("left", "right"))
        ):
            controls = [control for control, _ in self.action_choices()]
            if controls:
                step = 1 if key in ("right", "down") else -1
                self.focused_action = controls[(controls.index(self.focused_action) + step) % len(controls)]
        return None

    def complete(self, operation, success):
        if operation == "reset":
            if success and self.selected_slot == self.active_save_slot:
                self.active_save_slot = None
            self.message = f"存檔 {self.selected_slot} 已刪除。" if success else "無法刪除存檔，請重試。"
            self.show("deleted" if success else "delete_error")
            return
        if success:
            self.active_save_slot = self.selected_slot
        if success and operation == "load":
            self.close()
        else:
            self.message = "存檔完成。" if success else "無法完成存讀檔，請重試。"
            self.show("saved" if success else "error")

    def handle_click(self, control):
        if control == "reset":
            return self.handle_navigation("reset")
        if self.mode == "delete_select" and control in self.slots:
            if self.slots[control]["status"] == "NO DATA":
                return None
            self.focused_slot = control
            if self.delete_click_slot != control:
                self.delete_click_slot = control
                return None
        return self.activate(control)

    def activate(self, control):
        if self.mode == "delete_select" and control in self.slots:
            if self.slots[control]["status"] != "NO DATA":
                self.focused_slot = control
                self.selected_slot = control
                self.show("delete_confirm_1")
            return None
        if self.mode == "delete_confirm_1" and control == "delete":
            self.show("delete_confirm_2")
            return None
        if self.mode == "delete_confirm_2" and control == "delete":
            return "reset", self.selected_slot
        if self.mode in ("deleted", "delete_error") and control == "yes":
            return self.back()
        if self.mode == "start" and control in ("new", "load"):
            self.open_slots(control)
        elif self.mode == "return" and control == "save":
            self.open_slots("save")
        elif self.mode == "return" and control == "discard":
            return "menu", None
        elif self.mode == "slots" and control in self.slots:
            self.focused_slot = control
            self.selected_slot = control
            if self.operation == "load" and self.slots[control]["status"] == "CORRUPTED":
                self.message = "此欄位的存檔已損毀，無法讀取。"
                self.show("error")
            else:
                self.show("confirm")
        elif self.mode in ("confirm", "overwrite") and control == "yes":
            slot = self.selected_slot
            status = self.slots[slot]["status"]
            if self.operation == "save":
                if status != "NO DATA" and self.mode == "confirm":
                    self.show("overwrite")
                else:
                    return "save", slot
            elif self.operation == "new" or status == "NO DATA":
                return "new", slot
            else:
                return "load", slot
        elif self.mode == "saved" and control == "yes":
            return ("menu" if self.return_after_save else "game"), None
        elif control in ("back", "no", "cancel"):
            return self.back()
        elif self.mode == "error" and control == "yes":
            self.open_slots(self.operation, self.selected_slot)
        return None

    def back(self):
        if self.return_after_save and self.is_result():
            self.close()
            return "game", None
        if self.mode == "delete_confirm_2":
            self.show("delete_confirm_1")
        elif self.mode == "delete_confirm_1":
            self.selected_slot = None
            self.delete_click_slot = None
            self.show("delete_select")
        elif self.mode in ("delete_select", "deleted", "delete_error"):
            slot = self.focused_slot
            self.selected_slot = None
            self.delete_click_slot = None
            self.open_slots("load", slot)
        elif self.mode == "saved":
            return ("menu" if self.return_after_save else "game"), None
        elif self.mode in ("confirm", "overwrite", "error"):
            self.open_slots(self.operation, self.selected_slot)
        elif self.mode == "slots" and self.operation != "save":
            operation = self.operation
            self.open_start()
            self.focused_action = operation
        elif self.mode == "start":
            return "menu", None
        else:
            return "settings", None
        return None

    def confirmation(self):
        if self.mode == "delete_confirm_1":
            return f"確定要刪除 存檔 {self.selected_slot} 嗎？", (("delete", "刪除"), ("cancel", "取消"))
        if self.mode == "delete_confirm_2":
            return "你真的確定要刪除嗎？請注意此操作無法復原。", (("delete", "確定刪除"), ("cancel", "取消"))
        if self.mode == "return":
            if self.is_result():
                return "是否要在返回主畫面前存檔？", (("save", "儲存"), ("discard", "不儲存"), ("no", "取消"))
            return "是否要在返回主畫面前存檔？", (("save", "存檔後返回"), ("discard", "不存檔"), ("no", "取消"))
        if self.mode == "overwrite":
            return "此存檔欄位已有資料，確定要覆蓋嗎？", (("yes", "覆蓋"), ("no", "取消"))
        if self.mode in ("saved", "error", "deleted", "delete_error"):
            return self.message, (("yes", "確定"),)
        status = self.slots[self.selected_slot]["status"]
        if self.operation == "save":
            message = "是否要將目前進度存入此存檔欄位？"
        elif status == "NO DATA":
            message = "此欄位無資料，是否開始新遊戲？"
        elif self.operation == "new":
            message = "此存檔欄位已有資料。開始新遊戲後，之後存檔可能覆蓋原有進度，是否繼續？"
        else:
            message = "是否要讀取這個存檔？"
        return message, (("yes", "是"), ("no", "否"))
