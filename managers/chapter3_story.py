from copy import deepcopy
from dataclasses import asdict

from game_states import CHOICE, DIALOGUE
from managers.chapter3_mechanisms import Chapter3Mechanisms


EVIDENCE = {
    "scene_17_evidence_photo": ("photo_1", "scene_17_photo", "chapter3_require_palm"),
    "scene_17_evidence_palm": ("d_palm", "scene_17_truth", "chapter3_arrival"),
}
HANDOFFS = {
    "chapter_3_count_pending": "共同數數待續",
    "chapter_3_bad_end_pending": "BAD END 01《數完了》待續",
}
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
        if entry is None or entry[0] != item_id or not self.game.has_item(item_id):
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
        self.game.chapter3_trial = snapshot["gm_trial"]
        self.story.dialogue_after_action = None
        self.show_choice(capture=False)
        return True


def asdict_countdown(countdown):
    return {"remaining": countdown.remaining, "paused": countdown.paused}
