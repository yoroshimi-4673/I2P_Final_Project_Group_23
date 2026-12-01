from dataclasses import asdict, dataclass, field
import math


ZERO_SPACE = "C4_ZERO"
ZERO_SCENE = "scene_26_d"
PHOTO = "c4_other_photo"
CLUES = ("d_clock", "d_mirror", "d_diary")


@dataclass
class ZeroInvestigation:
    seen: list = field(default_factory=list)
    photo_side: str = "front"
    photo_phase: str = "unseen"
    door_opened: bool = False
    silence: float = 0.0
    station: str | None = None

    def inspect(self, target):
        if self.door_opened or target not in CLUES + ("d_photo", "d_door"):
            return False
        self.station = target
        if target in CLUES and target not in self.seen:
            self.seen.append(target)
        return True

    def flip_photo(self):
        if self.door_opened or self.station != "d_photo" or self.photo_phase == "playing":
            return False
        self.photo_side = "back" if self.photo_side == "front" else "front"
        if self.photo_phase == "unseen":
            self.photo_phase = "playing"
        return True

    def finish_photo(self):
        if self.photo_phase != "playing" or self.photo_side != "back":
            return False
        self.photo_phase = "complete"  # 背面演出完成才允許領取
        return True

    def can_open(self):
        return not self.door_opened and set(self.seen) == set(CLUES) and self.photo_phase == "complete"

    def open_door(self):
        if not self.can_open() or self.station != "d_door":
            return False
        self.door_opened = True
        self.station = None
        return True

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict) or set(data) != set(cls().to_dict()):
            raise ValueError("Invalid zero investigation")
        s = cls(**data)
        if (not isinstance(s.seen, list) or any(k not in CLUES for k in s.seen)
                or len(set(s.seen)) != len(s.seen) or s.photo_side not in ("front", "back")
                or s.photo_phase not in ("unseen", "playing", "complete")
                or (s.photo_phase == "unseen" and s.photo_side != "front")
                or (s.photo_phase == "playing" and (s.photo_side != "back" or s.station != "d_photo"))
                or type(s.door_opened) is not bool or (s.door_opened and
                    (s.photo_phase != "complete" or set(s.seen) != set(CLUES) or s.station is not None))
                or type(s.silence) not in (int, float) or not math.isfinite(s.silence) or not 0 <= s.silence <= 3
                or (s.silence and not s.door_opened) or s.station not in (None, *CLUES, "d_photo", "d_door")
                or (s.station in CLUES and s.station not in s.seen)):
            raise ValueError("Invalid zero investigation progress")
        s.seen = list(s.seen)
        return s
