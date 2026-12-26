"""第二章病房的因果、實體道具來源及植物狀態。"""
from dataclasses import asdict, dataclass, field
from enum import Enum


ROOM_TIME = {"T3": -3, "T0": 0, "T7": 7}
DIARY_PAGES = ("t0_diary_page_2", "t0_diary_page_4", "t0_diary_page_5")
# 只列受時間限制的實體物品。來源時間由物品取得位置決定。
ITEM_SOURCE = {
    "t3_knife": "T3", "t3_note": "T3",
    **dict.fromkeys(DIARY_PAGES, "T0"),
    "t0_fixed_diary": "T0", "pencil": "T0", "rubbing_paper": "T7",
    "seed_bag": "T3", "watering_can": "T3",
    "t7_letter": "T7",
}


class PlantState(str, Enum):
    EMPTY = "EMPTY"
    PLANTED = "PLANTED"
    BUD = "BUD"
    WILTED = "WILTED"
    BLOOMED = "BLOOMED"


def pot_asset(state):
    return f"assets/素材庫/第二章/plants/pot_{state.value.lower()}.png"


@dataclass
class Chapter2Time:
    curtains: dict = field(default_factory=lambda: dict.fromkeys(ROOM_TIME, True))
    capsule_open: bool = False
    planted: bool = False
    watered_t3: bool = False
    watered_t0: bool = False
    future_fragment_acquired: bool = False
    ashed: set = field(default_factory=set)
    consumed: set = field(default_factory=set)

    def enter(self, room, inventory):
        if room not in ROOM_TIME:
            return
        for item, source in ITEM_SOURCE.items():
            if item in inventory and ROOM_TIME[source] > ROOM_TIME[room]:
                inventory.remove(item)
                self.ashed.add(item)

    def set_curtain(self, room, opened):
        for target, time in ROOM_TIME.items():
            if time >= ROOM_TIME[room]:
                self.curtains[target] = opened

    @property
    def seed_count(self):
        return int(self.capsule_open and not self.planted)

    def curtain_open(self, room):
        return self.curtains.get(room, False)

    def plant(self, room):
        if room != "T3" or not self.seed_count:
            return False
        self.planted = True
        return True

    @property
    def bud_ready(self):
        return self.planted and self.curtains["T3"] and self.watered_t3

    def water(self, room):
        if room == "T3" and self.planted and self.curtains[room] and not self.watered_t3:
            self.watered_t3 = True
            return True
        if room == "T0" and self.bud_ready and self.curtains[room] and not self.watered_t0:
            self.watered_t0 = True
            return True
        return False

    def plant_state(self, room):
        if room not in ROOM_TIME:
            raise ValueError("Unknown time room")
        if room == "T3":
            return PlantState.PLANTED if self.planted else PlantState.EMPTY
        if not self.bud_ready:
            return PlantState.EMPTY
        if room == "T0":
            return PlantState.BUD
        if self.watered_t0 and not self.curtains["T0"]:
            return PlantState.BLOOMED
        return PlantState.WILTED

    def reset_plant(self):
        self.capsule_open = True
        self.planted = self.watered_t3 = self.watered_t0 = False
        self.curtains = dict.fromkeys(ROOM_TIME, False)

    def to_dict(self):
        return {**asdict(self), "ashed": sorted(self.ashed), "consumed": sorted(self.consumed)}

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict) or data.keys() != cls.__dataclass_fields__.keys():
            raise ValueError("Invalid chapter two time state")
        curtains = data["curtains"]
        if (not isinstance(curtains, dict) or curtains.keys() != ROOM_TIME.keys()
                or any(type(value) is not bool for value in curtains.values())
                or any(type(data[key]) is not bool for key in data.keys() - {"curtains", "ashed", "consumed"})):
            raise ValueError("Invalid curtain or plant state")
        for key in ("ashed", "consumed"):
            if not isinstance(data[key], list) or any(
                    not isinstance(item, str) or item not in ITEM_SOURCE for item in data[key]):
                raise ValueError("Invalid time item")
        state = cls(**data)
        state.ashed = set(state.ashed)
        state.consumed = set(state.consumed)
        if (state.ashed & state.consumed or state.planted and not state.capsule_open
                or state.watered_t3 and not state.planted or state.watered_t0 and not state.watered_t3):
            raise ValueError("Inconsistent chapter two time state")
        return state


BEHIND_CURTAIN = {
    "t3_windowsill": "T3", "t3_time_capsule": "T3", "t0_windowsill": "T0",
}


def curtain_blocks(game, object_id):
    room = BEHIND_CURTAIN.get(object_id)
    return room is not None and (game.current_space != room or not game.chapter2_time.curtain_open(room))
