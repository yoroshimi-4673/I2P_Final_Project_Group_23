from dataclasses import asdict, dataclass


ERAS = ("past", "present", "future")


@dataclass
class TimeLink:
    era: str = "past"
    carved: bool = False
    rubbed: bool = False
    queued: bool = False
    received: bool = False

    def select_era(self, era):
        if era not in ERAS or self.queued:
            return False
        self.era = era
        return True

    def available_action(self):
        if self.queued:
            return None
        if self.era == "past" and not self.carved:
            return "carve"
        if self.era == "present" and self.carved and not self.rubbed:
            return "rub"
        if self.era == "future" and self.rubbed:
            return "reply"
        return None

    def perform_action(self, action):
        if action is None or action != self.available_action():
            return False
        # 所有正式操作都須通過時間與因果檢查
        setattr(self, {"carve": "carved", "rub": "rubbed", "reply": "queued"}[action], True)
        return True

    def to_dict(self):
        return asdict(self)

    def open_return(self):
        if not (self.carved and self.rubbed and self.queued) or self.received:
            return False
        self.era = "present"
        return True

    def receive(self):
        if self.era != "present" or not (self.carved and self.rubbed and self.queued) or self.received:
            return False
        self.received = True  # 接收操作與原本的三時分頁分開
        return True

    @classmethod
    def from_dict(cls, data):
        flags = ("carved", "rubbed", "queued", "received")
        if (not isinstance(data, dict) or set(data) != {"era", *flags}
                or data["era"] not in ERAS or any(type(data[key]) is not bool for key in flags)
                or any(data[later] and not data[earlier] for earlier, later in zip(flags, flags[1:]))):
            raise ValueError("Invalid time link progress")
        return cls(**data)
