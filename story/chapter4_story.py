from game_states import COORDINATES, DIALOGUE, DAY_BOARD, MEMORY_DOORS, PARKOUR, SPACE, SUCCESS, TIME_LINK, TIMING_CALIBRATION
from mechanisms.chapter4.time_link import ERAS, TimeLink
from mechanisms.chapter4.timing_calibration import TimingCalibration
from story.echo_story import ECHO_SCENES, EchoStory
from story.final_story import (C_COORDINATES, C_NINETY, D_WAKE, FINAL_DIALOGUES, FINAL_SCENES,
                               ZERO_SCENE, ZERO_SPACE, FinalStory)
from mechanisms.chapter4.day_cycle import ACTIVITIES, EXPLORE, WARD, DayCycle, ward_target_available
from mechanisms.chapter4.lab_investigation import CROSSROADS, INVESTIGATIONS, LAB_SCENE, LAB_SPACE, PALM, LabInvestigation, lab_target_available
from mechanisms.chapter4.parkour_manager import ParkourManager
from mechanisms.chapter4.memory_doors import MEMORIES, MemoryDoors


INTRO = "scene_20_a"
DOORS = "scene_21_a"
LINK = "scene_21_a_link"
RUN_PENDING = "chapter_4_a_run_pending"
LEGACY_ENTRY = "chapter_4_a_pending"
RUN = "chapter_4_a_run"
LAB = "scene_22_a"
GOOD_END = "good_end_01"
COMPLETE = "chapter_4_a_complete"
CHECKPOINT_SCENES = ("scene_21_a_echo_birthday", "scene_21_a_echo_hospital", "scene_21_a_echo_page")
PARKOUR_CHECKPOINT_IDS = ("AS-A03", "AS-A04", "AS-A05")
RUN_SCENES = {RUN_PENDING, RUN, LAB, GOOD_END, COMPLETE, *CHECKPOINT_SCENES}
MEMORY_SCENES = {scene: key for key, (_, scene) in MEMORIES.items()}
ROUTE_A_SCENES = {INTRO, DOORS, LINK, LEGACY_ENTRY, *MEMORY_SCENES, *RUN_SCENES}
B_PENDING = "chapter_4_b_pending"
B_INTRO = "scene_20_b"
B_BOARD = "scene_21_b_board"
B_HALL = "scene_22_b"
B_END = "normal_end_first_day"
B_COMPLETE = "chapter_4_b_complete"
B_WAKE = "scene_21_b_wake"
B_WAX = "scene_21_b_wax"
B_WOOD = "scene_21_b_wood"
B_LINK = "scene_21_b_link"
B_IMPRINTED = "scene_21_b_imprinted"
B_ACTIVITIES = {obj: f"scene_21_{obj}" for obj in ACTIVITIES}
B_DIALOGUES = {B_INTRO, B_WAKE, B_WAX, B_WOOD, B_LINK, B_IMPRINTED, B_HALL, B_END,
               *B_ACTIVITIES.values()}
ROUTE_B_SCENES = {B_PENDING, EXPLORE, B_BOARD, B_COMPLETE, *B_DIALOGUES}
C_PENDING = "chapter_4_c_pending"
C_INTRO = "scene_20_c"
C_FATHERS = "scene_21_c"
C_MERGE = "scene_22_c_merge"
C_TIME_PENDING = "chapter_4_c_time_link_pending"
C_TIME_LINK = "chapter_4_c_time_link"
C_TIME_REPLY = "scene_22_c_time_reply"
C_TIMING_PENDING = "chapter_4_c_timing_pending"
C_TIMING_INTRO = "scene_22_c_timing_intro"
C_TIMING = "chapter_4_c_timing"
C_TIMING_CONFIRMED = "scene_22_c_timing_confirmed"
C_TRANSFER = "scene_22_c_transfer"
C_TIME_RETURN = "chapter_4_c_time_return"
C_RECEIVED = "scene_22_c_received"
C_TIMING_SCENES = {C_TIMING_INTRO, C_TIMING, C_TIMING_CONFIRMED, C_TRANSFER, C_TIME_RETURN, C_RECEIVED, CROSSROADS}
C_TIME_SCENES = {C_TIME_LINK, C_TIME_REPLY, C_TIMING_PENDING, *C_TIMING_SCENES}
C_DIALOGUES = {C_INTRO, C_FATHERS, C_MERGE, C_TIME_REPLY, C_TIMING_INTRO, C_TIMING_CONFIRMED, C_TRANSFER, C_RECEIVED}
LAST_RECORD = "c4_last_record"
FUTURE_REPLY = "c4_future_reply"
CALIBRATED_EVENT = "c4_calibrated"
TRANSFER_EVENT = "c4_transferred"
REPLY_EVENT = "c4_reply_received"
C_DIALOGUES |= FINAL_DIALOGUES
ROUTE_C_SCENES = {C_PENDING, LAB_SCENE, C_TIME_PENDING, *C_DIALOGUES, *C_TIME_SCENES, *ECHO_SCENES, *FINAL_SCENES}


# 對話來源、落點、遊戲狀態及探索空間。還原函式不發送抵達事件。
CHECKPOINTS = {
    "AS-A01": (INTRO, DOORS, MEMORY_DOORS, None),
    "AS-A02": (LINK, RUN, PARKOUR, None),
    "AS-B01": (B_INTRO, EXPLORE, SPACE, WARD),
    "AS-B02": (B_WAKE, B_BOARD, DAY_BOARD, None),
    "AS-B03": (B_LINK, B_BOARD, DAY_BOARD, None),
    "AS-B04": (None, B_IMPRINTED, DIALOGUE, None),  # 最後一次正確壓印
    "AS-C01": (C_FATHERS, LAB_SCENE, SPACE, LAB_SPACE),
    "AS-C02": (C_MERGE, C_TIME_LINK, TIME_LINK, None),
    "AS-C03": (C_TIMING_INTRO, C_TIMING, TIMING_CALIBRATION, None),
    "AS-C04": (C_TIMING_CONFIRMED, C_TIMING, TIMING_CALIBRATION, None),
    "AS-C05": (C_RECEIVED, CROSSROADS, SPACE, LAB_SPACE),
    "AS-C06": (C_NINETY, C_COORDINATES, COORDINATES, None),
    "AS-C07": (D_WAKE, ZERO_SCENE, SPACE, ZERO_SPACE),
}
AFTER_DIALOGUE = {source: key for key, (source, *_) in CHECKPOINTS.items() if source}


def checkpoint_ready(game, key):
    _, scene, mode, space = CHECKPOINTS[key]
    route = key.removeprefix("AS-")[0]
    if (game.current_scene != scene or game.game_state != mode or game.current_space != space
            or game.chapter4_route != route or game.chapter != 3 or not game.has_event("chapter_3_completed")):
        return False
    if game.chapter4_route == "A":
        doors, run = game.memory_doors, game.parkour
        if key == "AS-A01":
            return doors == MemoryDoors() and run is None
        return (doors is not None and doors.link_completed and doors.viewed_memories == set(MEMORIES)
                and run is not None and run.section == 0 and not run.completed and not any(run.failures)
                and run.time == 0 and not run.jump_requested)
    if game.chapter4_route == "B":
        day = game.day_cycle
        if not day or day.white_door:
            return False
        if key == "AS-B01":
            return day == DayCycle()
        if key == "AS-B02":
            return day.loop == 1 and not day.activity and not day.verified and not day.mark_tool
        if not (day.linked and day.verified and game.has_event("chapter4_b_mark_verified")):
            return False
        if key == "AS-B03":
            return not day.prefix
        return day.complete and game.is_puzzle_solved("chapter4_b_restore_day")

    lab, link, timing = game.lab_investigation, game.time_link, game.timing_calibration
    if key == "AS-C01":
        return lab == LabInvestigation() and link is None
    if not (lab and lab.palm_read and lab.seen.issuperset(INVESTIGATIONS) and link):
        return False
    if key == "AS-C02":
        return link == TimeLink() and timing is None
    if not (link.queued and timing and not timing.playing):
        return False
    if key == "AS-C03":
        return not link.received and timing == TimingCalibration()
    if not (timing.confirmed and timing.confirmation_dialogue_done and game.has_event(CALIBRATED_EVENT)):
        return False
    if key == "AS-C04":
        return timing.can_transfer and not link.received and not game.has_item(LAST_RECORD)
    if not (timing.transferred and link.received and game.has_event(REPLY_EVENT)
            and game.has_event(TRANSFER_EVENT) and game.has_item(FUTURE_REPLY) and game.has_item(LAST_RECORD)):
        return False
    coords = game.world_coordinates
    if key == "AS-C05":
        return coords is None
    if not coords or not coords.intro_completed:
        return False
    if key == "AS-C06":
        return coords.can_return() and not coords.submitted_coordinate
    zero = game.zero_investigation
    return (coords.submitted_coordinate == "000" and zero is not None and not zero.seen and not zero.station
            and zero.photo_phase == "unseen" and not zero.door_opened and not game.has_item("d_palm"))


class Chapter4Story:
    """統一管理第四章路線、獨立玩法及章節劇情的銜接。"""

    def __init__(self, story):
        self.story = story
        self.game = story.game
        self.board_error = ""
        self.echo = EchoStory(self)
        self.final = FinalStory(self)

    def start_route_c(self):
        game = self.game
        if (game.current_scene not in ("chapter_3_end", C_PENDING) or game.chapter4_route != "C"
                or game.chapter < 3 or not game.has_event("chapter_3_completed")):
            return False
        game.collapse.paused = True
        game.counting = game.parkour = game.memory_doors = game.day_cycle = None
        game.lab_investigation = LabInvestigation()  # 新路線保留前三章正式進度
        game.time_link = None
        game.timing_calibration = None
        game.echo_branch = None
        self._play(C_INTRO, "chapter4_c_dialogue")
        return True

    def inspect_lab_object(self, object_id):
        if self.game.current_scene != LAB_SCENE or not lab_target_available(self.game, object_id):
            return False
        self.game.lab_investigation.inspect(object_id)
        if object_id == PALM:
            self._play(C_MERGE, "chapter4_c_dialogue")
        return True

    def _show_c(self, scene):
        self.game.current_scene = scene
        self.game.current_space = LAB_SPACE if scene in (LAB_SCENE, CROSSROADS) else None
        self.game.game_state = {LAB_SCENE: SPACE, CROSSROADS: SPACE, C_TIME_LINK: TIME_LINK,
                                C_TIME_RETURN: TIME_LINK, C_TIMING: TIMING_CALIBRATION}.get(scene, SUCCESS)
        self.story.dialogue_after_action = None
        self.story.dialogue_controller.start(scene, [])

    def _enter_time_link(self):
        game = self.game
        lab = game.lab_investigation
        if (game.chapter4_route != "C" or game.chapter < 3 or not game.has_event("chapter_3_completed")
                or lab is None or not lab.palm_read or not lab.seen.issuperset(INVESTIGATIONS)
                or game.current_scene not in (C_MERGE, C_TIME_PENDING, C_TIME_LINK)
                or (game.current_scene == C_MERGE and self.story.dialogue_after_action is not None)):
            return False
        if game.time_link is None:
            game.time_link = TimeLink()  # 首次進入才建立投影進度
        if game.time_link.queued:
            return False
        self._show_c(C_TIME_LINK)
        return True

    def time_link_action(self, action):
        game = self.game
        if (action == "receive" and game.chapter4_route == "C" and game.game_state == TIME_LINK
                and game.current_scene == C_TIME_RETURN and game.timing_calibration
                and game.timing_calibration.transferred and game.timing_calibration.confirmed
                and game.timing_calibration.confirmation_dialogue_done
                and game.time_link and game.time_link.receive()):
            game.add_item(FUTURE_REPLY)  # 背包與第四章圖鑑同步登錄
            game.complete_event(REPLY_EVENT)
            self._play(C_RECEIVED, "chapter4_c_dialogue")
            return True
        if (game.chapter4_route != "C" or game.current_scene != C_TIME_LINK
                or game.game_state != TIME_LINK or game.time_link is None):
            return False
        if action in ERAS:
            return game.time_link.select_era(action)
        if not game.time_link.perform_action(action):
            return False
        if action == "reply":
            self._play(C_TIME_REPLY, "chapter4_c_dialogue")
        return True

    def _enter_timing(self, *, intro):
        game = self.game
        link, lab = game.time_link, game.lab_investigation
        if (game.chapter4_route != "C" or game.chapter < 3 or not game.has_event("chapter_3_completed")
                or game.current_scene not in (C_TIME_REPLY, C_TIMING_PENDING)
                or (game.current_scene == C_TIME_REPLY and self.story.dialogue_after_action is not None)
                or not lab or not lab.palm_read or not lab.seen.issuperset(INVESTIGATIONS)
                or not link or not (link.carved and link.rubbed and link.queued) or link.received):
            return False
        if game.timing_calibration is None:
            game.timing_calibration = TimingCalibration()
        if intro:
            self._play(C_TIMING_INTRO, "chapter4_c_dialogue")
        else:
            self._show_c(C_TIMING)
        return True

    def timing_action(self, action):
        game = self.game
        timing = game.timing_calibration
        if game.chapter4_route != "C" or game.current_scene != C_TIMING or game.game_state != TIMING_CALIBRATION or not timing:
            return False
        if action in ("violet", "blue"):
            return timing.select_side(action)
        if action == "transfer":
            if not game.time_link or not game.time_link.queued or game.time_link.received or not timing.transfer():
                return False
            # 領取與傳輸旗標在同次操作寫入
            game.complete_event(TRANSFER_EVENT)
            game.add_item(LAST_RECORD)
            self._play(C_TRANSFER, "chapter4_c_dialogue")
            return True
        if isinstance(action, tuple) and len(action) == 2:
            verb, value = action
            handlers = {"test_beat": timing.select_test_beat, "plan_beat": timing.toggle_plan_beat, "play": timing.play}
            return handlers[verb](value) if verb in handlers else False
        if action == "send_test":
            return timing.send_test()
        if action == "pause":
            timing.pause()
            return True
        if action == "step" and timing.step():
            self._show_timing_confirmation()
            return True
        return False

    def update_timing(self, dt):
        if self.game.game_state == TIMING_CALIBRATION and self.game.current_scene == C_TIMING:
            self.game.timing_calibration.update(dt)
            self._show_timing_confirmation()

    def _show_timing_confirmation(self):
        timing = self.game.timing_calibration
        if timing.confirmed and not timing.confirmation_dialogue_done:
            self.game.complete_event(CALIBRATED_EVENT)
            self._play(C_TIMING_CONFIRMED, "chapter4_c_dialogue")

    def _finish_c_dialogue(self):
        scene = self.game.current_scene
        if self.game.chapter4_route != "C" or self.game.lab_investigation is None:
            return
        if scene == C_INTRO:
            self._play(C_FATHERS, "chapter4_c_dialogue")
        elif scene == C_FATHERS:
            self._show_c(LAB_SCENE)
        elif scene == C_MERGE and self.game.lab_investigation.palm_read:
            self._enter_time_link()
        elif scene == C_TIME_REPLY and self.game.time_link and self.game.time_link.queued:
            self._enter_timing(intro=True)
        elif scene == C_TIMING_INTRO:
            self._show_c(C_TIMING)
        elif scene == C_TIMING_CONFIRMED and self.game.timing_calibration.confirmed:
            self.game.timing_calibration.confirmation_dialogue_done = True
            self.game.timing_calibration.select_side("blue")
            self._show_c(C_TIMING)
        elif scene == C_TRANSFER and self.game.timing_calibration.transferred and self.game.time_link.open_return():
            self._show_c(C_TIME_RETURN)
        elif scene == C_RECEIVED and self.game.time_link.received:
            self._show_c(CROSSROADS)

    def start_route_b(self):
        if (self.game.current_scene not in ("chapter_3_end", B_PENDING)
                or self.game.chapter4_route != "B" or self.game.chapter < 3
                or not self.game.has_event("chapter_3_completed")):
            return False
        self.game.collapse.paused = True
        self.game.counting = None
        self.game.day_cycle = DayCycle()  # 病房日常狀態獨立於前三章
        self.game.current_space = None
        self._play_b(B_INTRO)
        return True

    def _play_b(self, scene):
        self.game.current_scene = scene
        self.story.start_dialogue(scene, after_action="chapter4_b_dialogue")

    def _show_b(self, scene=EXPLORE, mode=SPACE):
        self.game.current_scene = scene
        self.game.current_space = WARD if mode == SPACE else None
        self.game.game_state = mode
        self.story.dialogue_after_action = None
        self.story.dialogue_controller.start(scene, [])
        self.board_error = ""

    def open_ward_object(self, object_id):
        if not ward_target_available(self.game, object_id):
            return False
        self._play_b(B_ACTIVITIES[object_id])
        return True

    def _next_day(self):
        day = self.game.day_cycle
        paper = day.paper_mark
        first = day.loop == 0
        verified = day.next_day()
        self.game.current_space = None  # 看完醒來劇情後重新放置角色
        if verified:
            self._play_b(B_WOOD)
        elif first:
            self._play_b(B_WAKE)
        elif paper:
            self._play_b(B_WAX)
        else:
            self._play_b(B_WAKE)
        return "chapter4_b_respawn"

    def board_action(self, action):
        if self.game.current_scene != B_BOARD or self.game.game_state != DAY_BOARD:
            return False
        day = self.game.day_cycle
        if action == "wait":
            if not day.can_wait:
                return False
            self._next_day()  # 直接在固定面板結束當天
        elif not day.linked:
            return day.mark(action)
        else:
            result = day.imprint(action)
            if result is None:
                return False
            self.board_error = "" if result else "這道刻痕沒有亮起。從這一格重試。"
            if day.complete:
                self.game.solve_puzzle("chapter4_b_restore_day")
                self._play_b(B_IMPRINTED)
        return True

    def _finish_b_dialogue(self):
        scene = self.game.current_scene
        day = self.game.day_cycle
        if self.game.chapter4_route != "B" or day is None or scene not in B_DIALOGUES:
            return None
        for object_id, activity_scene in B_ACTIVITIES.items():
            if scene == activity_scene and day.finish_activity(object_id):
                if object_id == "b_diary":
                    return self._next_day()
                break
        if scene == B_WOOD:
            self._play_b(B_LINK)
        elif scene == B_LINK:
            day.linked = True  # 時間聯動播完才開放壓印
            self.game.complete_event("chapter4_b_mark_verified")
            self._show_b(B_BOARD, DAY_BOARD)
        elif scene in (B_WAKE, B_WAX):
            self._show_b(B_BOARD, DAY_BOARD)
        elif scene == B_IMPRINTED:
            day.white_door = True
            self._play_b(B_HALL)
        elif scene == B_HALL:
            self._play_b(B_END)
        elif scene == B_END and day.white_door:
            self.game.complete_chapter(4)
            self.game.complete_event("chapter_4_completed")
            self._show_b(B_COMPLETE, SUCCESS)
            return "chapter4_normal_end"
        elif day.loop:
            self._show_b(B_BOARD, DAY_BOARD)  # 舊版重複陪伴存檔回到面板
        else:
            self._show_b()
        return None

    def _play(self, scene, after):
        self.game.current_scene = scene
        self.game.current_space = None
        self.story.start_dialogue(scene, after_action=after)

    def _show(self, scene):
        self.game.current_scene = scene
        self.game.current_space = None
        self.game.game_state = MEMORY_DOORS
        self.story.dialogue_after_action = None
        self.story.dialogue_controller.start(scene, [])

    def start_route_a(self):
        if (self.game.current_scene not in ("chapter_3_end", LEGACY_ENTRY)
                or self.game.chapter4_route != "A"
                or self.game.chapter < 3 or not self.game.has_event("chapter_3_completed")):
            return False
        # 進入第四章時保留跨章進度與道具
        self.game.collapse.paused = True
        self.game.counting = None
        self.game.memory_doors = MemoryDoors()
        self._play(INTRO, "chapter4_show_memories")
        return True

    def open_memory(self, memory_id):
        if self.game.current_scene != DOORS or not self.game.memory_doors.open_memory(memory_id):
            return False
        self._play(MEMORIES[memory_id][1], "chapter4_finish_memory")
        return True

    def continue_memories(self):
        if self.game.current_scene != DOORS or not self.game.memory_doors.start_link():
            return False
        self._play(LINK, "chapter4_finish_link")
        return True

    def start_parkour(self):
        if (self.game.chapter4_route != "A" or not self.game.has_event("chapter_3_completed")
                or self.game.chapter < 3 or not self.game.memory_doors.link_completed):
            return False
        if self.game.parkour is None:
            self.game.parkour = ParkourManager()
        if self.game.parkour.section in self.game.parkour.completed:
            return False
        self._show(RUN)
        self.game.game_state = PARKOUR
        return True

    def finish_parkour_section(self):
        run = self.game.parkour
        if self.game.current_scene != RUN or run is None or run.section not in run.completed:
            return False
        # 先切到區段結尾再保存檢查點
        self.game.complete_event(f"chapter4_a_anchor_{run.section + 1}")
        self._play(CHECKPOINT_SCENES[run.section], "chapter4_follow_checkpoint")
        self.story.mark_checkpoint(PARKOUR_CHECKPOINT_IDS[run.section])
        return True

    def finish_dialogue(self, action):
        if action == "chapter4_final_dialogue":
            return self.final.finish()
        if action == "chapter4_echo_dialogue":
            return self.echo.finish_dialogue()
        if action == "chapter4_b_dialogue":
            return self._finish_b_dialogue()
        if action == "chapter4_c_dialogue":
            return self._finish_c_dialogue()
        scene = self.game.current_scene
        state = self.game.memory_doors
        if action == "chapter4_show_memories" and scene == INTRO:
            self._show(DOORS)
        elif action == "chapter4_finish_memory" and state.complete_memory(MEMORY_SCENES.get(scene)):
            self._show(DOORS)
        elif action == "chapter4_finish_link" and scene == LINK and state.complete_link():
            self.start_parkour()
        elif action == "chapter4_follow_checkpoint":
            run = self.game.parkour
            if run and scene == CHECKPOINT_SCENES[run.section] and run.section in run.completed:
                if run.finished:
                    self._play(LAB, "chapter4_start_good_end")
                elif run.next_section():
                    self.start_parkour()
        elif action == "chapter4_start_good_end" and scene == LAB and self.game.parkour and self.game.parkour.finished:
            self._play(GOOD_END, "chapter4_finish_good_end")
        elif action == "chapter4_finish_good_end" and scene == GOOD_END and self.game.parkour and self.game.parkour.finished:
            self.game.complete_chapter(4)
            self.game.complete_event("chapter_4_completed")
            self._show(COMPLETE)
            self.game.game_state = SUCCESS
            return "chapter4_good_end"
        return None

    def restore(self, saved_dialogue):
        scene = self.game.current_scene
        if self.game.chapter4_route == "B":
            return self._restore_b(scene, saved_dialogue)
        if self.game.chapter4_route == "C":
            if scene == C_PENDING:
                return self.start_route_c()
            if scene not in ROUTE_C_SCENES or self.game.lab_investigation is None:
                return False
            self.game.collapse.paused = True
            self.game.counting = None
            if scene in FINAL_SCENES:
                return self.final.restore(saved_dialogue)
            if scene in ECHO_SCENES:
                return self.echo.restore(saved_dialogue)
            if scene in (C_TIME_PENDING, C_TIME_LINK):
                return self._enter_time_link()
            if scene == C_TIMING_PENDING:
                # 舊版回信末句已包含試送開場
                return self._enter_timing(intro=False)
            if scene in C_DIALOGUES:
                self._play(scene, "chapter4_c_dialogue")
                if (scene == C_TIME_REPLY and saved_dialogue and saved_dialogue["id"] == scene
                        and saved_dialogue["lines"][:len(self.story.dialogue_controller.lines)] == self.story.dialogue_controller.lines):
                    if saved_dialogue["index"] == len(self.story.dialogue_controller.lines):
                        self.story.dialogue_after_action = None
                        if self._enter_timing(intro=True):
                            self.story.dialogue_controller.current_index = 1
                            self.story.dialogue_controller.visible_characters = saved_dialogue["visible_characters"]
                            self.story.dialogue_controller.page_start = saved_dialogue.get("page_start", 0)
                            return True
                    saved_dialogue = dict(saved_dialogue, lines=self.story.dialogue_controller.lines)
                self._restore_dialogue_position(scene, saved_dialogue)
            else:
                self._show_c(scene)
            return True
        if scene not in ROUTE_A_SCENES or self.game.chapter4_route != "A":
            return False
        if scene == LEGACY_ENTRY:
            return self.start_route_a()
        state = self.game.memory_doors
        self.game.collapse.paused = True
        self.game.counting = None
        if state.link_completed:
            # 先還原跑酷檢查點和後續劇情節點
            run = self.game.parkour
            if run is None or run.section not in run.completed:
                return self.start_parkour()
            if scene == COMPLETE and run.finished and self.game.has_event("chapter_4_completed"):
                self._show(COMPLETE)
                self.game.game_state = SUCCESS
                return True
            if scene == GOOD_END and run.finished:
                after = "chapter4_finish_good_end"
            elif scene == LAB and run.finished:
                after = "chapter4_start_good_end"
            else:
                scene, after = CHECKPOINT_SCENES[run.section], "chapter4_follow_checkpoint"
        elif state.link_started:
            scene, after = LINK, "chapter4_finish_link"
        elif state.active_memory is not None:
            scene, after = MEMORIES[state.active_memory][1], "chapter4_finish_memory"
        elif scene == INTRO:
            after = "chapter4_show_memories"
        elif scene in MEMORY_SCENES and state.open_memory(MEMORY_SCENES[scene]):
            after = "chapter4_finish_memory"
        else:
            self._show(DOORS)
            return True
        self._play(scene, after)
        self._restore_dialogue_position(scene, saved_dialogue)
        return True

    def _restore_b(self, scene, saved_dialogue):
        if scene == B_PENDING:
            return self.start_route_b()
        if scene not in ROUTE_B_SCENES or self.game.day_cycle is None:
            return False
        self.game.collapse.paused = True
        self.game.counting = None
        if scene in B_DIALOGUES:
            self._play_b(scene)
            self._restore_dialogue_position(scene, saved_dialogue)
        elif scene == B_COMPLETE:
            self._show_b(B_COMPLETE, SUCCESS)
        elif scene == B_BOARD:
            self._show_b(B_BOARD, DAY_BOARD)
        elif self.game.day_cycle.complete:
            self.game.day_cycle.white_door = True  # 舊存檔略過等待白門互動
            self.game.current_space = None
            self._play_b(B_HALL)
        elif self.game.day_cycle.loop:
            self._show_b(B_BOARD, DAY_BOARD)
        else:
            self._show_b()
        return True

    def _restore_dialogue_position(self, scene, saved_dialogue):
        dialogue = self.story.dialogue_controller
        # 台詞版本相符才恢復對話位置
        if saved_dialogue and saved_dialogue["id"] == scene and saved_dialogue["lines"] == dialogue.lines:
            dialogue.current_index = saved_dialogue["index"]
            dialogue.visible_characters = saved_dialogue["visible_characters"]
            dialogue.page_start = saved_dialogue.get("page_start", 0)
