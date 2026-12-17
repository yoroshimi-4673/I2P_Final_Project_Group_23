"""67 王的單場狀態，時間一律為單調時鐘的毫秒。"""
from time import monotonic_ns

TARGET = 67
COMPUTER_MS = 15000
PENALTY_MS = 670
COUNTDOWN_MS = 3000
INTRO_MS = 390
BGM = "BGM_20_egg_67_race"


def now_ms():
    return monotonic_ns() // 1_000_000


class Race:
    def __init__(self, clock=now_ms):
        self.clock = clock
        self.origin = clock()
        self.phase = "intro"
        self.events = ["67_rival_arrival"]
        self.held = set()
        self.elapsed_ms = self.mistakes = self.correct_count = 0
        self.result = None
        self.error = False

    @property
    def next_digit(self):
        return 6 + self.correct_count % 2

    @property
    def computer_count(self):
        return min(TARGET, self.elapsed_ms * TARGET // COMPUTER_MS) if self.phase in ("race", "result") else 0

    @property
    def total_ms(self):
        return self.elapsed_ms + self.mistakes * PENALTY_MS

    @property
    def score(self):
        # 非負毫秒換成百分秒，正中間一律進位。
        return (self.total_ms + 5) // 10

    def start(self):
        if self.phase not in ("rules", "result"):
            return
        self.phase = "countdown"
        self.origin = self.clock()
        self.elapsed_ms = self.mistakes = self.correct_count = 0
        self.error = False
        self.result = None
        self.events = ["67_countdown"]

    def update(self):
        if self.phase not in ("intro", "countdown", "race"):
            return
        self.elapsed_ms = self.clock() - self.origin
        if self.phase == "intro":
            if self.elapsed_ms >= INTRO_MS:
                self.phase = "rules"
            return
        if self.phase == "countdown":
            if self.elapsed_ms < COUNTDOWN_MS:
                return
            # 即使失焦或掉幀，也從原定的起跑時間計算。
            self.origin += COUNTDOWN_MS
            self.elapsed_ms -= COUNTDOWN_MS
            self.phase = "race"
            self.events.append("67_go")
        if self.elapsed_ms >= COMPUTER_MS:
            self.elapsed_ms = COMPUTER_MS
            self._finish("computer")

    def _finish(self, result):
        if self.phase == "race":
            self.phase = "result"
            self.result = result
            self.events.append("67_result_win" if result == "player" else "67_result_retry")

    def press(self, digit, key=None):
        self.update()
        if key is not None:
            if key in self.held:
                return
            self.held.add(key)
        if self.phase != "race" or digit not in range(10):
            return
        self.error = digit != self.next_digit
        if self.error:
            self.mistakes += 1
            self.events.append("67_penalty")
            return
        self.correct_count += 1
        self.events.append(f"67_key_{digit}")
        if self.correct_count == TARGET:
            self._finish("player" if self.score < 1500 else "tie" if self.score == 1500 else "computer")

    def cancel(self):
        self.phase = "closed"
        self.held.clear()
