from dataclasses import asdict, dataclass, field

from game_states import SPACE


WARD = "C4_WARD"
ACTIVITIES = ("b_book", "b_meal", "b_draw", "b_diary")
EMBLEMS = ("book", "meal", "draw")
TOOLS = ("wax", "wood")
EXPLORE = "scene_21_b"


@dataclass
class DayCycle:
    loop: int = 0
    activity: int = 0
    paper_mark: bool = False
    wood_mark: bool = False
    mark_tool: str | None = None
    verified: bool = False
    linked: bool = False
    prefix: list = field(default_factory=list)
    white_door: bool = False

    @property
    def complete(self):
        return len(self.prefix) == len(EMBLEMS)

    @property
    def daily_objects(self):
        # 物件狀態由活動階段統一推導
        return {
            "b_book": "故事讀完" if self.activity > 0 else "第一頁",
            "b_meal": ("尚未送達", "午餐送達", "餐盤已撤")[min(self.activity, 2)],
            "b_draw": "樹／窗上蠟屑" if self.activity > 2 else "空白畫紙",
            "b_diary": "第六頁已填寫" if self.activity > 3 else "第六頁空白",
        }

    def available(self, object_id):
        if object_id in ACTIVITIES:
            return not self.verified and self.activity < len(ACTIVITIES) and object_id == ACTIVITIES[self.activity]
        return {
            "b_frame": self.loop > 0 and not self.white_door,
            "b_chair": self.mark_tool is not None and not self.verified,
            "b_white_door": self.white_door,
        }.get(object_id, False)

    def finish_activity(self, object_id):
        if object_id not in ACTIVITIES or not self.available(object_id):
            return False
        self.activity += 1  # 對話結束時才推進當日活動
        return True

    def mark(self, tool):
        if self.loop == 0 or self.verified or tool not in TOOLS:
            return False
        self.mark_tool = tool
        # 同日改選工具時仍保留已壓刻痕
        self.paper_mark |= tool == "wax"
        self.wood_mark |= tool == "wood"
        return True

    def next_day(self):
        testing_wood = self.mark_tool == "wood"
        self.loop += 1
        self.activity = 0
        self.paper_mark = False
        self.mark_tool = None
        # 醒來後確認木框刻痕仍然存在
        if testing_wood and self.wood_mark and not self.verified:
            self.verified = True
            return True
        return False

    def imprint(self, emblem):
        if not self.linked or self.complete or emblem not in EMBLEMS:
            return None
        if emblem != EMBLEMS[len(self.prefix)]:
            return False
        self.prefix.append(emblem)  # 錯誤輸入保留前方正確刻痕
        return True

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict) or set(data) != set(cls().to_dict()):
            raise ValueError("Invalid day cycle fields")
        state = cls(**data)
        if (type(state.loop) is not int or state.loop < 0
                or type(state.activity) is not int or not 0 <= state.activity <= len(ACTIVITIES)
                or any(type(data[key]) is not bool for key in
                       ("paper_mark", "wood_mark", "verified", "linked", "white_door"))
                or not isinstance(state.prefix, list) or tuple(state.prefix) != EMBLEMS[:len(state.prefix)]
                or state.mark_tool not in (None, *TOOLS)
                or (state.mark_tool == "wax" and not state.paper_mark)
                or (state.mark_tool == "wood" and not state.wood_mark)
                or (state.verified and not state.wood_mark)
                or (state.linked and not state.verified)
                or (state.prefix and not state.linked)
                or (state.white_door and not state.complete)):
            raise ValueError("Invalid day cycle progress")
        state.prefix = list(state.prefix)
        return state


def ward_target_available(game, object_id):
    return (game.chapter4_route == "B" and game.game_state == SPACE
            and game.current_space == WARD and game.current_scene == EXPLORE
            and game.day_cycle is not None and game.day_cycle.available(object_id))
