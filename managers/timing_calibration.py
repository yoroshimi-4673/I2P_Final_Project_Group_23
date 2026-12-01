from dataclasses import asdict, dataclass, field


SEND_BEATS = tuple(range(1, 9))
RECEIVE_WINDOWS = (3, 6, 8)
SIGNAL_DELAY = 2
BEAT_DURATION = 0.6


@dataclass
class TimingCalibration:
    side: str = "violet"
    test_beat: int = 1
    test_signal: int | None = None
    plan: list[int] = field(default_factory=list)
    preview: str | None = None
    sent: list[int] = field(default_factory=list)
    cursor: int = 0
    finished: bool = False
    confirmed: bool = False
    confirmation_dialogue_done: bool = False
    transferred: bool = False
    playing: bool = field(default=False, init=False)
    elapsed: float = field(default=0.0, init=False)
    error: str = ""

    @property
    def length(self):
        return max(8, max(self.sent, default=0) + SIGNAL_DELAY)

    @property
    def can_transfer(self):
        return self.side == "blue" and self.confirmation_dialogue_done and self.confirmed and not self.transferred

    def matched_windows(self):
        return tuple(window for window in RECEIVE_WINDOWS
                     if window <= self.cursor and window - SIGNAL_DELAY in self.sent)

    def select_side(self, side):
        if side not in ("violet", "blue") or self.transferred:
            return False
        if side != self.side:
            self.pause()
        self.side = side
        self.error = ""
        return True

    def _editable(self):
        return self.side == "violet" and not self.confirmed

    def select_test_beat(self, beat):
        if not self._editable() or not self.valid_beat(beat):
            return False
        self.test_beat = beat
        return True

    def send_test(self):
        if not self._editable():
            return False
        if self.test_signal != self.test_beat:
            self.test_signal = self.test_beat
            self._invalidate("test")
        self.error = ""
        return True

    def toggle_plan_beat(self, beat):
        if not self._editable() or not self.valid_beat(beat):
            return False
        if beat in self.plan:
            self.plan.remove(beat)
        elif len(self.plan) == 3:
            self.error = "只能排三個訊號。先取消一個發送位置。"
            return False
        else:
            self.plan.append(beat)
            self.plan.sort()
        self.error = ""
        self._invalidate("plan")
        return True

    def _invalidate(self, kind):
        if self.preview == kind:
            # 來源變動後清除同類舊輪次結果
            self.pause()
            self.preview, self.sent, self.cursor, self.finished = None, [], 0, False
            self.elapsed = 0.0

    def source(self, kind):
        if kind == "test" and self.test_signal is not None:
            return [self.test_signal]
        return self.plan if kind == "plan" else []

    def _prepare(self, kind):
        source = self.source(kind)
        if self.side != "blue" or self.confirmed or not source:
            return False
        if self.preview != kind or self.finished or source != self.sent:
            self.preview, self.sent = kind, list(source)
            self.cursor, self.finished, self.elapsed = 0, False, 0.0
        return True

    def play(self, kind):
        if not self._prepare(kind):
            return False
        self.playing = True
        return True

    def pause(self):
        self.playing = False

    def step(self, kind=None):
        self.pause()
        kind = kind or self.preview or ("test" if self.test_signal is not None else "plan")
        if not self._prepare(kind):
            return False
        self.elapsed = 0.0
        self._advance()
        return True

    def update(self, dt):
        if not self.playing or dt <= 0:
            return
        self.elapsed += dt
        while self.playing and self.elapsed + 1e-9 >= BEAT_DURATION:
            self.elapsed = max(0., self.elapsed - BEAT_DURATION)
            self._advance()

    def _advance(self):
        self.cursor += 1
        if self.cursor == self.length:
            self.finished = True
            self.pause()
            self.elapsed = 0.0
            # 只有完整正式輪次能回傳確認
            self.confirmed = (self.preview == "plan" and self.sent == self.plan
                              and self.matched_windows() == RECEIVE_WINDOWS)

    def transfer(self):
        if not self.can_transfer:
            return False
        self.transferred = True
        return True

    def to_dict(self):
        data = asdict(self)
        del data["playing"], data["elapsed"]
        return data

    @staticmethod
    def valid_beat(beat):
        return type(beat) is int and beat in SEND_BEATS

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict) or set(data) != set(cls().to_dict()):
            raise ValueError("Invalid calibration fields")
        state = cls(**data)
        for beats in (state.plan, state.sent):
            if (not isinstance(beats, list) or len(beats) > 3
                    or any(not cls.valid_beat(beat) for beat in beats) or beats != sorted(set(beats))):
                raise ValueError("Invalid calibration beats")
        if (state.side not in ("violet", "blue") or not cls.valid_beat(state.test_beat)
                or (state.test_signal is not None and not cls.valid_beat(state.test_signal))
                or state.preview not in (None, "test", "plan")
                or type(state.cursor) is not int or not 0 <= state.cursor <= state.length
                or not isinstance(state.error, str)
                or any(type(flag) is not bool for flag in
                       (state.finished, state.confirmed, state.confirmation_dialogue_done, state.transferred))
                or state.sent != state.source(state.preview) or bool(state.sent) != (state.preview is not None)
                or (not state.sent and state.cursor != 0)
                or state.finished != (state.cursor == state.length)
                or state.confirmed != (state.finished and state.preview == "plan"
                                       and state.matched_windows() == RECEIVE_WINDOWS)
                or (state.confirmation_dialogue_done and not state.confirmed)
                or (state.transferred and (not state.confirmation_dialogue_done or state.side != "blue"))):
            raise ValueError("Invalid calibration progress")
        state.plan, state.sent = list(state.plan), list(state.sent)
        return state
