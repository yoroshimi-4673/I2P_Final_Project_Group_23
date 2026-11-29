from dataclasses import dataclass, field


MEMORIES = {
    "T-3": ("過去", "scene_21_a_t_minus_3"),
    "T+0": ("現在", "scene_21_a_t_plus_0"),
    "T+7": ("未來", "scene_21_a_t_plus_7"),
}


@dataclass
class MemoryDoors:
    viewed_memories: set = field(default_factory=set)
    active_memory: str | None = None
    link_started: bool = False
    link_completed: bool = False

    def open_memory(self, memory_id):
        if (not isinstance(memory_id, str) or memory_id not in MEMORIES
                or self.active_memory is not None or self.link_started):
            return False
        self.active_memory = memory_id
        return True

    def complete_memory(self, memory_id):
        # 只在播完目前這段記憶時登記完成
        if self.active_memory is None or self.active_memory != memory_id:
            return False
        self.viewed_memories.add(memory_id)
        self.active_memory = None
        return True

    def is_viewed(self, memory_id):
        return memory_id in self.viewed_memories

    def can_continue(self):
        return (not self.link_started and self.active_memory is None
                and self.viewed_memories == set(MEMORIES))

    def start_link(self):
        if not self.can_continue():
            return False
        self.link_started = True
        return True

    def complete_link(self):
        if not self.link_started or self.link_completed:
            return False
        self.link_completed = True
        return True

    def to_dict(self):
        return {
            "viewed_memories": [key for key in MEMORIES if key in self.viewed_memories],
            "active_memory": self.active_memory,
            "link_started": self.link_started,
            "link_completed": self.link_completed,
        }

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("Invalid memory doors")
        viewed = data.get("viewed_memories")
        active = data.get("active_memory")
        started, completed = data.get("link_started"), data.get("link_completed")
        if (not isinstance(viewed, list)
                or any(not isinstance(key, str) or key not in MEMORIES for key in viewed)
                or (active is not None and (not isinstance(active, str) or active not in MEMORIES))
                or type(started) is not bool or type(completed) is not bool
                or (completed and not started)
                or (started and (active is not None or set(viewed) != set(MEMORIES)))):
            raise ValueError("Invalid memory doors progress")
        return cls(set(viewed), active, started, completed)
