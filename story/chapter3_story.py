from copy import deepcopy
from dataclasses import asdict

from game_states import CHOICE, COUNTING, DIALOGUE, SUCCESS
from mechanisms.chapter3.counting_game import CountingGame
from mechanisms.chapter3.chapter3_mechanisms import Chapter3Mechanisms


EVIDENCE = {
    "scene_17_evidence_photo": ("photo_1", "scene_17_photo", "chapter3_require_palm"),
    "scene_17_evidence_palm": ("palm_evidence", "scene_17_truth", "chapter3_arrival"),
}
# 沿用舊存檔與音訊路由的場景識別碼。
BAD_END = "chapter_3_bad_end_pending"
SNAPSHOT_LISTS = ("inventory", "discovered_items", "knowledge", "solved_puzzles",
                  "story_events", "inspected_objects", "unlocked_objects")
SNAPSHOT_DICTS = ("puzzle_attempts", "scene13_anchor_slots")


class Chapter3Story:
    """管理白門之後的劇情節點與內部重試。"""

    def __init__(self, story):
        self.story = story
        self.game = story.game

    def play(self, scene, after):
        self.game.current_scene = scene
        self.game.current_space = None
        self.game.collapse.paused = True
        self.story.start_dialogue(scene, after_action=after)

    def set_node(self, scene):
        if scene == "scene_17_evidence_palm":
            self.game.complete_event("palm_evidence")
        self.game.current_scene = scene
        self.game.current_space = None
        self.game.game_state = DIALOGUE
        self.story.dialogue_after_action = None
        self.story.dialogue_controller.start(scene, [])

    def start_front_room(self):
        if (self.game.current_scene != "chapter_3_front_room_pending"
                or not self.game.has_event("d_white_door_opened")):
            return False
        self.play("scene_17", "chapter3_require_photo")
        return True

    def present_evidence(self, item_id):
        entry = EVIDENCE.get(self.game.current_scene)
        # 比對待出示節點後才接續對話
        if entry is None or entry[0] != item_id:
            return False
        if not (self.game.has_event(item_id) if item_id == "palm_evidence" else self.game.has_item(item_id)):
            return False
        self.play(entry[1], entry[2])
        return True

    def show_choice(self, *, capture=True):
        self.game.current_scene = "scene_18_choice"
        self.game.current_space = None
        self.game.game_state = CHOICE
        self.story.choice_controller.start("scene_18_choice", self.story.dialogues["scene_18_choice"])
        if capture and self.game.chapter3_retry is None:
            # 只快照分支前的進度與劇情位置
            progress = {key: deepcopy(getattr(self.game, key)) for key in (*SNAPSHOT_LISTS, *SNAPSHOT_DICTS)}
            self.game.chapter3_retry = {
                "scene": self.game.current_scene, "choice_id": "scene_18_choice",
                "mechanisms": asdict(self.game.chapter3_mechanisms),
                "collapse": asdict_countdown(self.game.collapse),
                "progress": progress, "gm_trial": self.game.chapter3_trial,
            }

    def select_branch(self, key):
        if self.game.current_scene != "scene_18_choice" or self.game.game_state != CHOICE or key not in ("A", "B", "C"):
            return False
        self.play("scene_18_" + key.lower(), "chapter3_bad_end" if key == "C" else "chapter3_count")
        return True

    def show_bad_end(self):
        if self.game.chapter3_retry is None:  # 舊版 pending 可能未附快照
            self.show_choice()
        self.set_node(BAD_END)
        self.game.game_state = SUCCESS

    def start_counting(self):
        self.set_node("chapter_3_count")
        self.game.game_state = COUNTING
        self.game.counting = CountingGame()
        self.game.collapse.start(15, paused=True)

    def update_counting(self, dt, **kwargs):
        counting = self.game.counting
        if self.game.game_state != COUNTING or counting is None:
            return
        counting.update(dt, **kwargs)
        self.game.collapse.remaining = counting.remaining
        if counting.phase == "final":
            self.play("scene_19", "chapter3_final_choice")

    def show_final_choice(self):
        self.game.current_scene = "scene_19_choice"
        self.game.collapse.start(1, paused=True)
        self.game.game_state = CHOICE
        self.story.choice_controller.start("scene_19_choice", self.story.dialogues["scene_19_choice"])

    def select_final_branch(self, key):
        if (self.game.current_scene != "scene_19_choice" or self.game.game_state != CHOICE
                or key not in ("A", "B", "C")):
            return False
        # 路線先鎖定，對話播完才結算章節
        self.play("scene_19_" + key.lower(), "chapter3_finish_" + key)
        return True

    def update_finale(self):
        line = self.story.dialogue_controller.get_current_line() or {}
        if "collapse" in line:
            self.game.collapse.remaining = line["collapse"]

    def finish_chapter(self, key):
        if self.game.current_scene != "scene_19_" + key.lower() or key not in ("A", "B", "C"):
            return False
        self.game.collapse.start(100 if key == "B" else 0, paused=True)
        self.game.chapter4_route = key
        self.game.complete_chapter(3)
        self.game.complete_event("chapter_3_completed")
        self.game.current_scene = "chapter_3_end"
        self.game.game_state = SUCCESS
        self.story.mark_checkpoint("AS-08")
        return True

    def continue_to_chapter4(self):
        if self.game.chapter4_route == "B":
            return self.story.chapter4.start_route_b()
        if self.game.chapter4_route == "C":
            return self.story.chapter4.start_route_c()
        if self.game.chapter4_route == "A":
            return self.story.chapter4.start_route_a()
        return False

    def restore_retry(self):
        snapshot = self.game.chapter3_retry
        if not snapshot:
            return False
        # 結局圖鑑事件與可重試進度分開保留
        endings = [event for event in self.game.story_events
                   if isinstance(event, str) and event.startswith("ending_") and event.endswith("_unlocked")]
        for key, value in snapshot["progress"].items():
            if key in SNAPSHOT_LISTS or key in SNAPSHOT_DICTS:
                setattr(self.game, key, deepcopy(value))
        for event in endings:
            self.game.complete_event(event)
        self.game.chapter3_mechanisms = Chapter3Mechanisms(**snapshot["mechanisms"])
        timer = snapshot["collapse"]
        self.game.collapse.start(timer["remaining"], paused=timer["paused"])
        self.game.counting = None
        self.game.chapter4_route = None
        self.game.chapter3_trial = snapshot["gm_trial"]
        self.story.dialogue_after_action = None
        self.story.dialogue_controller.start(None, [])
        self.show_choice(capture=False)
        return True


def asdict_countdown(countdown):
    return {"remaining": countdown.remaining, "paused": countdown.paused}
