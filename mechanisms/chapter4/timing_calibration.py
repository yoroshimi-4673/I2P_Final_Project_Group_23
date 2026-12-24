from dataclasses import dataclass, field
from types import SimpleNamespace


SEND_BEATS = tuple(range(1, 9))
RECEIVE_WINDOWS = (3, 6, 8)
SIGNAL_DELAY = 2
BEAT_DURATION = .280
ARRIVAL = BEAT_DURATION * SIGNAL_DELAY
HOLD = .480


@dataclass
class TimingCalibration:
    delivered: list[int] = field(default_factory=list)
    confirmed: bool = False
    confirmation_dialogue_done: bool = False
    transferred: bool = False
    # Presentation and sound edges are never persisted.
    origin: int | None = field(default=None, init=False)
    elapsed: float = field(default=0., init=False)
    attempts: int = field(default=0, init=False)
    arrivals: int = field(default=0, init=False)
    hit: bool | None = field(default=None, init=False)

    @property
    def playing(self):
        return self.origin is not None

    @property
    def target(self):
        return next((n for n in RECEIVE_WINDOWS if n not in self.delivered), None)

    @property
    def can_transfer(self):
        return self.confirmation_dialogue_done and self.confirmed and not self.transferred

    def send(self, beat):
        if self.playing or self.target is None or not self.valid_beat(beat):
            return False
        self.origin, self.elapsed, self.hit = beat, 0., None
        self.attempts += 1
        return True

    def update(self, dt):
        if self.playing:
            self.elapsed += max(dt, 0)
            if self.hit is None and self.elapsed + 1e-9 >= ARRIVAL:
                destination = self.origin + SIGNAL_DELAY
                self.hit = destination == self.target
                self.arrivals += 1
                if self.hit:
                    self.delivered.append(destination)
                    self.delivered.sort()
            if self.elapsed + 1e-9 < ARRIVAL + HOLD:
                return
            self.origin, self.elapsed = None, 0.
        # Loading during the final hold skips the animation, not the dialogue.
        if self.target is None:
            self.confirmed = True

    def transfer(self):
        if not self.can_transfer:
            return False
        self.transferred = True
        return True

    def to_dict(self):
        return dict(delivered=list(self.delivered), confirmed=self.confirmed,
                    confirmation_dialogue_done=self.confirmation_dialogue_done,
                    transferred=self.transferred)

    @staticmethod
    def valid_beat(beat):
        return type(beat) is int and beat in SEND_BEATS

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("Invalid calibration")
        if "delivered" not in data:
            return cls._legacy(data)
        if set(data) != set(cls().to_dict()):
            raise ValueError("Invalid calibration fields")
        state = cls(**data)
        beats = state.delivered
        if (not isinstance(beats, list)
                or any(type(b) is not int or b not in RECEIVE_WINDOWS for b in beats)
                or beats != sorted(set(beats))
                or any(type(flag) is not bool for flag in
                       (state.confirmed, state.confirmation_dialogue_done, state.transferred))
                or (state.confirmed and state.target is not None)
                or (state.confirmation_dialogue_done and not state.confirmed)
                or (state.transferred and not state.confirmation_dialogue_done)):
            raise ValueError("Invalid calibration progress")
        state.delivered = list(beats)
        return state

    @classmethod
    def _legacy(cls, data):
        fields = ("side test_beat test_signal plan preview sent cursor finished confirmed "
                  "confirmation_dialogue_done transferred error").split()
        if set(data) != set(fields):
            raise ValueError("Invalid legacy calibration fields")
        state = SimpleNamespace(**data)
        for beats in (state.plan, state.sent):
            if (not isinstance(beats, list) or len(beats) > 3
                    or any(not cls.valid_beat(beat) for beat in beats) or beats != sorted(set(beats))):
                raise ValueError("Invalid calibration beats")
        length = max(8, max(state.sent, default=0) + SIGNAL_DELAY)
        source = (state.plan if state.preview == "plan" else
                  [state.test_signal] if state.preview == "test" and state.test_signal is not None else [])
        if type(state.cursor) is not int:
            raise ValueError("Invalid cursor")
        matched = tuple(n for n in RECEIVE_WINDOWS if state.preview == "plan"
                        and n <= state.cursor and n - SIGNAL_DELAY in state.sent)
        if (state.side not in ("violet", "blue") or not cls.valid_beat(state.test_beat)
                or (state.test_signal is not None and not cls.valid_beat(state.test_signal))
                or state.preview not in (None, "test", "plan")
                or not 0 <= state.cursor <= length
                or not isinstance(state.error, str)
                or any(type(flag) is not bool for flag in
                       (state.finished, state.confirmed, state.confirmation_dialogue_done, state.transferred))
                or state.sent != source or bool(state.sent) != (state.preview is not None)
                or (not state.sent and state.cursor != 0)
                or state.finished != (state.cursor == length)
                or state.confirmed != (state.finished and state.preview == "plan"
                                       and matched == RECEIVE_WINDOWS)
                or (state.confirmation_dialogue_done and not state.confirmed)
                or (state.transferred and (not state.confirmation_dialogue_done or state.side != "blue"))):
            raise ValueError("Invalid calibration progress")
        return cls(list(matched), state.confirmed, state.confirmation_dialogue_done, state.transferred)
