from game_states import DAY_BOARD, MEMORY_DOORS, PARKOUR, SPACE, SUCCESS, TIME_LINK
from managers.time_link import ERAS, TimeLink
from managers.day_cycle import ACTIVITIES, EXPLORE, WARD, DayCycle, ward_target_available
from managers.lab_investigation import INVESTIGATIONS, LAB_SCENE, LAB_SPACE, PALM, LabInvestigation, lab_target_available
from managers.parkour_manager import ParkourManager
from managers.memory_doors import MEMORIES, MemoryDoors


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
C_TIME_SCENES = {C_TIME_LINK, C_TIME_REPLY, C_TIMING_PENDING}
C_DIALOGUES = {C_INTRO, C_FATHERS, C_MERGE, C_TIME_REPLY}
ROUTE_C_SCENES = {C_PENDING, LAB_SCENE, C_TIME_PENDING, *C_DIALOGUES, *C_TIME_SCENES}


class Chapter4Story:
    """統一管理第四章路線、獨立玩法及章節劇情的銜接。"""

    def __init__(self, story):
        self.story = story
        self.game = story.game
        self.board_error = ""

    def start_route_c(self):
        game = self.game
        if (game.current_scene not in ("chapter_3_end", C_PENDING) or game.chapter4_route != "C"
                or game.chapter < 3 or not game.has_event("chapter_3_completed")):
            return False
        game.collapse.paused = True
        game.counting = game.parkour = game.memory_doors = game.day_cycle = None
        game.lab_investigation = LabInvestigation()  # 新路線保留前三章正式進度
        game.time_link = None
        self._play(C_INTRO, "chapter4_c_dialogue")
        return True

    def inspect_lab_object(self, object_id):
        if not lab_target_available(self.game, object_id):
            return False
        self.game.lab_investigation.inspect(object_id)
        if object_id == PALM:
            self._play(C_MERGE, "chapter4_c_dialogue")
        return True

    def _show_c(self, scene):
        self.game.current_scene = scene
        self.game.current_space = LAB_SPACE if scene == LAB_SCENE else None
        self.game.game_state = {LAB_SCENE: SPACE, C_TIME_LINK: TIME_LINK}.get(scene, SUCCESS)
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
            self._show_c(C_TIMING_PENDING)  # 回信播完才到雙向校準入口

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
        return True

    def finish_dialogue(self, action):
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
            if scene in (C_TIME_PENDING, C_TIME_LINK):
                return self._enter_time_link()
            if scene in C_DIALOGUES:
                self._play(scene, "chapter4_c_dialogue")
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
