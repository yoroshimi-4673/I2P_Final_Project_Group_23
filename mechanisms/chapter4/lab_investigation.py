from dataclasses import dataclass, field

from game_states import SPACE


LAB_SPACE = "C4_LAB"
LAB_SCENE = "scene_22_c"
CROSSROADS = "chapter_4_c_crossroads"
CROSSROADS_TARGETS = {
    "c_terminal": "第九十九個數字・後續開發中",
    "c4_echo_door": "回聲門・後續開發中",
}
INVESTIGATIONS = ("c_notes", "c_samples", "c_terminal")
PALM = "c_palm"


@dataclass
class LabInvestigation:
    seen: set[str] = field(default_factory=set)
    palm_read: bool = False

    def available(self, object_id):
        return object_id in INVESTIGATIONS or (
            object_id == PALM and not self.palm_read and all(key in self.seen for key in INVESTIGATIONS)
        )

    def inspect(self, object_id):
        if not self.available(object_id):
            return False
        if object_id == PALM:
            self.palm_read = True  # 讀取進度獨立於掌心道具
        else:
            self.seen.add(object_id)
        return True

    def to_dict(self):
        return {"seen": sorted(self.seen), "palm_read": self.palm_read}

    @classmethod
    def from_dict(cls, data):
        if (not isinstance(data, dict) or set(data) != {"seen", "palm_read"}
                or type(data["palm_read"]) is not bool or not isinstance(data["seen"], list)
                or any(key not in INVESTIGATIONS for key in data["seen"])
                or len(set(data["seen"])) != len(data["seen"])
                or (data["palm_read"] and len(data["seen"]) != len(INVESTIGATIONS))):
            raise ValueError("Invalid lab investigation progress")
        return cls(set(data["seen"]), data["palm_read"])


def lab_target_available(game, object_id):
    if game.chapter4_route != "C" or game.current_space != LAB_SPACE or game.game_state != SPACE:
        return False
    if game.current_scene == CROSSROADS:
        lab, link, timing = game.lab_investigation, game.time_link, game.timing_calibration
        ready = (game.chapter >= 3 and game.has_event("chapter_3_completed")
                 and lab and lab.palm_read and lab.seen.issuperset(INVESTIGATIONS)
                 and link and link.carved and link.rubbed and link.queued and link.received
                 and timing and timing.confirmed and timing.confirmation_dialogue_done and timing.transferred
                 and game.has_item("c4_future_reply"))
        return bool(ready and object_id in CROSSROADS_TARGETS
                    and (object_id != "c4_echo_door" or game.echo_branch is None))
    return (game.current_scene == LAB_SCENE and game.lab_investigation is not None
            and game.lab_investigation.available(object_id))
