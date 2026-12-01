from dataclasses import asdict, dataclass, field


@dataclass
class WorldCoordinates:
    digits: list = field(default_factory=lambda: [0, 9, 9])
    intro_completed: bool = False
    submitted_coordinate: str | None = None
    invalid_attempt: bool = False

    @property
    def coordinate(self):
        return "".join(map(str, self.digits))

    def can_return(self):
        return self.intro_completed and self.submitted_coordinate is None

    def turn_digit(self, index, direction):
        if not self.can_return() or type(index) is not int or not 0 <= index < 3 or type(direction) is not int or direction not in (-1, 1):
            return False
        self.digits[index] = (self.digits[index] + direction) % 10
        self.invalid_attempt = False
        return True

    def submit(self):
        if not self.can_return():
            return None
        if self.coordinate in ("101", "000"):
            self.submitted_coordinate = self.coordinate  # 保留前導零並鎖定有效座標
            return self.coordinate
        self.invalid_attempt = True
        return None

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        if (not isinstance(data, dict) or set(data) != set(cls().to_dict())
                or not isinstance(data["digits"], list) or len(data["digits"]) != 3
                or any(type(d) is not int or not 0 <= d <= 9 for d in data["digits"])
                or type(data["intro_completed"]) is not bool
                or type(data["invalid_attempt"]) is not bool
                or data["submitted_coordinate"] not in (None, "101", "000")):
            raise ValueError("Invalid world coordinates")
        state = cls(**dict(data, digits=list(data["digits"])))
        if state.submitted_coordinate and (not state.intro_completed or state.submitted_coordinate != state.coordinate):
            raise ValueError("Invalid submitted coordinate")
        if ((not state.intro_completed and state.coordinate != "099")
                or (state.invalid_attempt and (not state.can_return() or state.coordinate in ("101", "000")))):
            raise ValueError("Invalid coordinate draft")
        return state
