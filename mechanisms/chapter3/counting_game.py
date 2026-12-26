from dataclasses import dataclass, field
from random import randint


NUMBERS = tuple(n for n in range(86, 101) if "7" not in str(n))
START = 85
STEP_SECONDS = 0.35
HINTS = (
    "別想著數到哪裡。想想……還剩下多少個，是你們兩個都能說的數。",
    "她數幾個，你就補成幾個，讓兩人加起來剛好是四。",
    "七不存在。重新數一遍，從八十六到一百，一共有幾個數字？",
)


@dataclass
class CountingGame:
    number: int = START
    phase: str = "waiting"
    queue: list = field(default_factory=list)
    history: list = field(default_factory=list)
    elapsed: float = 0.0
    hints: int = 0
    player_targets_100: bool = False

    @property
    def remaining(self):
        return 100 - self.number

    @property
    def upcoming(self):
        return [n for n in NUMBERS if n > self.number]

    def can_submit(self, amount):
        return (self.phase == "waiting" and type(amount) is int
                and 1 <= amount <= min(3, len(self.upcoming)))

    def submit(self, amount):
        if not self.can_submit(amount):
            return False
        self.queue = self.upcoming[:amount]
        self.player_targets_100 = self.queue[-1] == 100
        # 將最後的一百留給下一場劇情
        if self.player_targets_100:
            self.queue.pop()
        self.phase = "player"
        self.elapsed = 0
        return True

    def reveal_hint(self):
        if self.phase != "waiting" or self.hints == len(HINTS):
            return False
        self.hints += 1
        return True

    def update(self, dt, roll=randint):
        """推進逐字報數，並只回報一次終局。"""
        while self.phase in ("player", "nian"):
            self.elapsed += dt
            dt = 0
            if self.queue and self.elapsed < STEP_SECONDS:
                break
            if self.queue:
                self.elapsed -= STEP_SECONDS
                self.number = self.queue.pop(0)
                self.history.append([self.phase, self.number])
            if self.queue:
                continue
            if self.phase == "player" and self.player_targets_100:
                self.phase = "final"
                self.elapsed = 0
                return "scene_19"
            if self.phase == "player":
                # 均勻抽取一至三，剩餘不足則截短
                self.phase = "nian"
                self.queue = self.upcoming[:roll(1, 3)]
            elif self.number == 100:
                self.phase = "failed"
                self.elapsed = 0
                return "failed"
            else:
                self.phase = "waiting"
                self.elapsed = 0
        return None

    @classmethod
    def from_save(cls, data):
        """接受結構完備的播放資料，讀檔不先結算回合。"""
        if not isinstance(data, dict) or set(data) != set(cls.__dataclass_fields__):
            raise ValueError("Invalid counting state")
        state = cls(**data)
        if (type(state.number) is not int or state.number not in (START, *NUMBERS)
                or state.phase not in ("waiting", "player", "nian", "failed", "final")
                or type(state.hints) is not int or not 0 <= state.hints <= len(HINTS)
                or type(state.elapsed) not in (int, float) or not 0 <= state.elapsed < STEP_SECONDS
                or type(state.player_targets_100) is not bool
                or not isinstance(state.queue, list) or len(state.queue) > 3
                or state.queue != state.upcoming[:len(state.queue)]
                or not isinstance(state.history, list)
                or any(not isinstance(entry, list) or len(entry) != 2 or entry[0] not in ("player", "nian")
                       for entry in state.history)):
            raise ValueError("Invalid counting state")
        consumed = [n for n in NUMBERS if n <= state.number]
        if ([entry[1] for entry in state.history] != consumed
                or (state.phase in ("waiting", "failed", "final") and state.queue)
                or (state.phase == "nian" and not state.queue)
                or (state.phase == "player" and (100 in state.queue or not state.queue and not state.player_targets_100))
                or (state.phase == "player" and state.player_targets_100 and state.queue != state.upcoming[:-1])
                or (state.phase == "failed") != (state.number == 100)
                or (state.phase == "final" and state.number != 99)):
            raise ValueError("Invalid counting progress")
        return state
