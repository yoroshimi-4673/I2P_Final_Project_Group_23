from dataclasses import asdict, dataclass
from enum import IntEnum


class Progress(IntEnum):
    START = 0
    MARK = 1
    TRACE = 2
    READING = 3
    ANCHOR = 4
    FLOW = 5
    COUNT = 6
    GATE = 7
    CLOCK = 8
    PAGE = 9
    RETURN = 10
    COMPLETE = 11


ROOMS = {
    "E2_HALL": ("e2_past", "e2_now", "e2_future", "e2_anchor"),
    "E2_PAST": ("e2_frame", "e2_exit_past"),
    "E2_NOW": ("e2_paper", "e2_exit_now"),
    "E2_FUTURE": ("e2_page", "e2_exit_future"),
    "E3_WARD": ("e3_monitor", "e3_ward_machine", "e3_ward_hall"),
    "E3_MACHINE": ("e3_valve", "e3_machine_ward", "e3_machine_hall"),
    "E3_HALL": ("e3_gate", "e3_hall_ward", "e3_hall_machine"),
    "E4_LAB": ("e4_clock", "e4_chute", "e4_home"),
}
# The frame and dispenser remain part of the room after their one-time interaction.
PICKUPS = {"e2_frame": Progress.MARK, "e2_paper": Progress.TRACE,
           "e2_page": Progress.READING, "e4_chute": Progress.PAGE}


def collected(game, target):
    branch = getattr(game, "echo_branch", None)
    return bool(target in PICKUPS and branch and branch.progress >= PICKUPS[target])


DESTINATIONS = {
    "e2_past": "E2_PAST", "e2_now": "E2_NOW", "e2_future": "E2_FUTURE",
    **dict.fromkeys(("e2_exit_past", "e2_exit_now", "e2_exit_future"), "E2_HALL"),
    "e3_ward_machine": "E3_MACHINE", "e3_ward_hall": "E3_HALL",
    "e3_machine_ward": "E3_WARD", "e3_machine_hall": "E3_HALL",
    "e3_hall_ward": "E3_WARD", "e3_hall_machine": "E3_MACHINE",
}
DIALS = {"e2_anchor": ("anchor_code", "0346"), "e3_gate": ("gate_code", "97")}
ANCHOR_DIGITS = len(DIALS["e2_anchor"][1])
ASCII_DIGITS = "0123456789"
ITEMS = {Progress.MARK: "echo_mark", Progress.TRACE: "echo_trace",
         Progress.READING: "echo_reading", Progress.PAGE: "echo_last_page"}
EVENTS = {Progress.START: "echo_started", Progress.ANCHOR: "echo_anchor_unlocked",
          Progress.FLOW: "echo_flow_ward", Progress.COUNT: "echo_count_heard",
          Progress.GATE: "echo_gate_unlocked", Progress.CLOCK: "echo_clock_seen",
          Progress.COMPLETE: "echo_completed"}
REQUIRED = {
    "e2_frame": Progress.START, "e2_paper": Progress.MARK, "e2_page": Progress.TRACE,
    "e2_anchor": Progress.READING, "e3_valve": Progress.ANCHOR, "e3_monitor": Progress.FLOW,
    "e3_gate": Progress.COUNT, "e4_clock": Progress.GATE, "e4_chute": Progress.CLOCK,
    "e4_home": Progress.PAGE,
}


@dataclass
class EchoBranch:
    progress: int = 0
    anchor_code: str = "0000"
    gate_code: str = "00"
    anchor_draft: str = ""

    @property
    def stage(self):
        if self.progress < Progress.ANCHOR:
            return "E2"
        if self.progress < Progress.GATE:
            return "E3"
        if self.progress < Progress.RETURN:
            return "E4"
        return "returning" if self.progress == Progress.RETURN else "completed"

    @property
    def completed(self):
        return self.progress == Progress.COMPLETE

    def contains(self, room, target):
        return room in ROOMS and room.startswith(self.stage + "_") and target in ROOMS[room]

    def can_operate(self, room, target):
        return self.contains(room, target) and self.progress == REQUIRED.get(target)

    def set_anchor_draft(self, room, draft):
        # 草稿獨立保存並沿用機關解鎖條件
        if (not self.can_operate(room, "e2_anchor") or not isinstance(draft, str) or len(draft) > ANCHOR_DIGITS
                or any(digit not in ASCII_DIGITS for digit in draft)):
            return False
        self.anchor_draft = draft
        return True

    def turn_dial(self, room, target, index, direction):
        if (target not in DIALS or not self.can_operate(room, target)
                or type(direction) is not int or direction not in (-1, 1)):
            return False
        key, _ = DIALS[target]
        digits = getattr(self, key)
        if type(index) is not int or not 0 <= index < len(digits):
            return False
        # 逐位環繞數字並保留前導零
        setattr(self, key, digits[:index] + str((int(digits[index]) + direction) % 10) + digits[index + 1:])
        return True

    def operate(self, room, target, action):
        if not self.can_operate(room, target):
            return False
        if target in DIALS:
            key, expected = DIALS[target]
            if action != "submit" or getattr(self, key) != expected:
                return False
        elif action != {"e2_frame": "triangle", "e3_monitor": "finish_recording"}.get(target, "operate"):
            return False
        self.progress += 1  # 所有機關沿單一因果鏈推進
        return True

    def finish_return(self):
        if self.progress != Progress.RETURN:
            return False
        self.progress = int(Progress.COMPLETE)
        return True

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        required = {"progress", "anchor_code", "gate_code"}
        if (not isinstance(data, dict) or set(data) - {"anchor_draft"} != required
                or type(data["progress"]) is not int or not 0 <= data["progress"] <= Progress.COMPLETE
                or any(not isinstance(data[key], str) or len(data[key]) != len(code)
                       or any(digit not in ASCII_DIGITS for digit in data[key])
                       for key, code in DIALS.values())
                or (data["progress"] >= Progress.ANCHOR and data["anchor_code"] != "0346")
                or (data["progress"] >= Progress.GATE and data["gate_code"] != "97")
                or (data["progress"] < Progress.READING and data["anchor_code"] != "0000")
                or (data["progress"] < Progress.COUNT and data["gate_code"] != "00")):
            raise ValueError("Invalid echo branch progress")
        # 舊存檔沿用原撥輪讀數作為草稿
        draft = data.get("anchor_draft", data["anchor_code"] if data["progress"] >= Progress.READING else "")
        if (not isinstance(draft, str) or len(draft) > ANCHOR_DIGITS
                or any(digit not in ASCII_DIGITS for digit in draft)
                or (draft and data["progress"] < Progress.READING)):
            raise ValueError("Invalid echo anchor draft")
        return cls(**(data | {"anchor_draft": draft}))
