from game_states import MEMORY_DOORS
from managers.memory_doors import MEMORIES, MemoryDoors


INTRO = "scene_20_a"
DOORS = "scene_21_a"
LINK = "scene_21_a_link"
RUN_PENDING = "chapter_4_a_run_pending"
LEGACY_ENTRY = "chapter_4_a_pending"
MEMORY_SCENES = {scene: key for key, (_, scene) in MEMORIES.items()}
ROUTE_A_SCENES = {INTRO, DOORS, LINK, RUN_PENDING, LEGACY_ENTRY, *MEMORY_SCENES}


class Chapter4Story:
    """統一管理第四章路線、獨立玩法及章節劇情的銜接。"""

    def __init__(self, story):
        self.story = story
        self.game = story.game

    def _play(self, scene, after):
        self.game.current_scene = scene
        self.game.current_space = None
        self.story.start_dialogue(scene, after_action=after)

    def _show(self, scene):
        self.game.current_scene = scene
        self.game.current_space = None
        self.game.game_state = MEMORY_DOORS
        self.story.dialogue_after_action = None
        self.story.dialogue_controller.start(scene, [])

    def start_route_a(self):
        if (self.game.current_scene not in ("chapter_3_end", LEGACY_ENTRY)
                or self.game.chapter4_route != "A"
                or self.game.chapter < 3 or not self.game.has_event("chapter_3_completed")):
            return False
        # 進入第四章時保留跨章進度與道具
        self.game.collapse.paused = True
        self.game.counting = None
        self.game.memory_doors = MemoryDoors()
        self._play(INTRO, "chapter4_show_memories")
        return True

    def open_memory(self, memory_id):
        if self.game.current_scene != DOORS or not self.game.memory_doors.open_memory(memory_id):
            return False
        self._play(MEMORIES[memory_id][1], "chapter4_finish_memory")
        return True

    def continue_memories(self):
        if self.game.current_scene != DOORS or not self.game.memory_doors.start_link():
            return False
        self._play(LINK, "chapter4_finish_link")
        return True

    def finish_dialogue(self, action):
        scene = self.game.current_scene
        state = self.game.memory_doors
        if action == "chapter4_show_memories" and scene == INTRO:
            self._show(DOORS)
        elif action == "chapter4_finish_memory" and state.complete_memory(MEMORY_SCENES.get(scene)):
            self._show(DOORS)
        elif action == "chapter4_finish_link" and scene == LINK and state.complete_link():
            self._show(RUN_PENDING)

    def restore(self, saved_dialogue):
        scene = self.game.current_scene
        if scene not in ROUTE_A_SCENES or self.game.chapter4_route != "A":
            return False
        if scene == LEGACY_ENTRY:
            return self.start_route_a()
        state = self.game.memory_doors
        self.game.collapse.paused = True
        self.game.counting = None
        if state.link_completed:
            self._show(RUN_PENDING)
            return True
        if state.link_started:
            scene, after = LINK, "chapter4_finish_link"
        elif state.active_memory is not None:
            scene, after = MEMORIES[state.active_memory][1], "chapter4_finish_memory"
        elif scene == INTRO:
            after = "chapter4_show_memories"
        elif scene in MEMORY_SCENES and state.open_memory(MEMORY_SCENES[scene]):
            after = "chapter4_finish_memory"
        else:
            self._show(DOORS)
            return True
        # 重用正式節點內容，缺少位置時由本段開始
        self._play(scene, after)
        dialogue = self.story.dialogue_controller
        if saved_dialogue and saved_dialogue["id"] == scene and saved_dialogue["lines"] == dialogue.lines:
            dialogue.current_index = saved_dialogue["index"]
            dialogue.visible_characters = saved_dialogue["visible_characters"]
        return True
