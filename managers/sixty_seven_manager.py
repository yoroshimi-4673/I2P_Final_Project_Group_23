"""67 王的三輪競賽，時間一律為單調時鐘的毫秒。"""
from time import monotonic_ns

TARGET = 67
ROUND_TIMES = (10000, 8000, 6700)
PENALTY_MS = 670
COUNTDOWN_MS = 3000
INTRO_MS = 390
BGM = "BGM_20_egg_67_race"


def now_ms():
    return monotonic_ns() // 1_000_000


class Race:
    def __init__(self, clock=now_ms):
        self.round_number = 1
        self.clock = clock
        self.origin = clock()
        self.phase = "intro"
        self.events = ["67_rival_arrival"]
        self.held = set()
        self.elapsed_ms = self.mistakes = self.correct_count = 0
        self.result = None
        self.error = False

    @property
    def computer_ms(self):
        return ROUND_TIMES[self.round_number - 1]

    @property
    def champion(self):
        return self.result == "player" and self.round_number == len(ROUND_TIMES)

    @property
    def next_digit(self):
        return 6 + self.correct_count % 2

    @property
    def computer_count(self):
        return min(TARGET, self.elapsed_ms * TARGET // self.computer_ms) if self.phase in ("race", "result") else 0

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
        if self.result == "player":
            self.round_number = 1 if self.champion else self.round_number + 1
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
        if self.elapsed_ms >= self.computer_ms:
            self.elapsed_ms = self.computer_ms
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
            limit = self.computer_ms // 10
            self._finish("player" if self.score < limit else "tie" if self.score == limit else "computer")

    def cancel(self):
        self.round_number = 1
        self.result = None
        self.elapsed_ms = self.mistakes = self.correct_count = 0
        self.events.clear()
        self.phase = "closed"
        self.held.clear()
