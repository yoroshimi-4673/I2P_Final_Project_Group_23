import json
import time
from pathlib import Path

from game_states import DIALOGUE, SPACE
from mechanisms.chapter2_time import Chapter2Time, DIARY_PAGES, ITEM_SOURCE, PlantState
from mechanisms.chapter3.collapse_countdown import CollapseCountdown
from mechanisms.chapter4.memory_doors import MemoryDoors
from mechanisms.chapter3.chapter3_mechanisms import Chapter3Mechanisms


OBJECTS = json.loads((Path(__file__).resolve().parents[1] / "data" / "objects.json").read_text(encoding="utf-8"))

ANCHOR_FRAGMENT_TARGETS = {
    "past_fragment": "past",
    "present_fragment": "present",
    "future_fragment": "future",
}
# Only story props expire. Collectibles, achievements and unknown legacy items survive.
LAST_USE = {
    "fragment_1": 1, "fragment_2": 1, "photo_1": 3,
    **dict.fromkeys(ITEM_SOURCE, 2), **dict.fromkeys(ANCHOR_FRAGMENT_TARGETS, 2),
    "d_handle": 3,
    **dict.fromkeys(("c4_last_record", "c4_future_reply", "c4_other_photo",
                     "echo_mark", "echo_trace", "echo_reading", "echo_last_page"), 4),
}


def reconcile_inventory(inventory, discovered, slots, chapter):
    for key in (*inventory, *slots.values()):
        if key and key != "d_palm" and key not in discovered:
            discovered.append(key)
    discovered[:] = [key for key in discovered if key != "d_palm"]
    inventory[:] = [key for key in inventory if key != "d_palm" and key not in slots.values()
                    and LAST_USE.get(key, chapter) >= chapter]


T3_ASH_ITEMS = ("rubbing_paper", "pencil", "t7_letter")
T7_UNLOCK_MESSAGE = "T+7 已確認。T-3 解鎖。"


class GameManager:
    def __init__(self):
        self.parkour = None
        self.day_cycle = None
        self.lab_investigation = None
        self.time_link = None
        self.timing_calibration = None
        self.echo_branch = None
        self.world_coordinates = None
        self.zero_investigation = None
        self.memory_doors = MemoryDoors()
        self.counting = None
        self.chapter4_route = None
        self.chapter3_retry = None
        self.chapter3_trial = False
        self.demo_mode = False
        self.egg_save_locked = False  # 彩蛋試玩、即時遊戲或動畫期間使用，不寫入存檔
        self.chapter2_time = Chapter2Time()
        self.t7_circuit_board = None
        self.chapter3_mechanisms = Chapter3Mechanisms()
        self.collapse = CollapseCountdown()  # 重開遊戲時重建倒數狀態
        self.game_state = DIALOGUE  # 記錄目前所處的主要遊戲狀態
        self.current_scene = "intro"  # 記錄目前正在進行的劇情階段
        self.current_space = None  # 記錄玩家目前所在的探索空間

        self.inventory = []  # 記錄玩家目前實際持有的所有道具
        self.discovered_items = []  # 記錄玩家曾經取得過的所有道具
        self.knowledge = []  # 記錄角色已知且不屬於實體道具的情報

        self.unlocked_objects = []  # 保留給未來章節，記錄已解鎖場景物件
        self.inspected_objects = []  # 保留給未來章節，記錄已調查場景物件

        self.solved_puzzles = []  # 記錄玩家目前已經完成的所有謎題
        self.puzzle_attempts = {}  # 分別記錄每一個謎題剩餘的嘗試次數

        self.story_events = []  # 記錄目前已經發生的重要劇情事件
        self.scene13_anchor_slots = {"past": None, "present": None, "future": None}  # 永久保存三枚時間碎片放置狀態

        self.chapter = 0  # 記錄玩家目前完成到哪一個遊戲章節
        self.game_over_reason = None  # 記錄玩家進入失敗狀態的具體原因

        self.play_time = 0
        self.session_start = time.time()
        self.reset_generation = 0


    # ======== 空間管理 ======== #

    def enter_space(self, space_name):  # 將玩家目前所在位置切換到指定空間
        if space_name in ("CH2_RETRO", "CH2_RETRO_CREDITS"):
            if self.demo_mode or (space_name == "CH2_RETRO_CREDITS" and not self.has_event("retro_pixel_found")):
                return
        self.chapter2_time.enter(space_name, self.inventory)
        self.current_space = space_name
        self.game_state = SPACE

    # ======== 圖鑑欄 ======== #

    def discover_item(self, item_id):  # 將曾經取得過的道具加入圖鑑紀錄
        if item_id in ("d_palm", "d_seawater_filter", "ch2_basketball_court"):
            return False
        if self.demo_mode and OBJECTS.get(item_id, {}).get("easter_egg"):
            return False
        if item_id == "future_fragment":
            self.chapter2_time.future_fragment_acquired = True
        if item_id not in self.discovered_items:
            self.discovered_items.append(item_id)
            return True

        return False

    def add_item(self, item_id):  # 將指定道具加入背包並同步圖鑑紀錄
        return bool(self.acquire_items(item_id))

    def acquire_items(self, item_id, objects=OBJECTS):
        """依取得順序回傳本次新增的道具，成就沿用存檔內的發現紀錄。"""
        if item_id == "d_palm" or item_id in self.scene13_anchor_slots.values():
            return []
        if item_id == "seed_bag" and self.chapter2_time.planted:
            return []
        if item_id in DIARY_PAGES and self.is_puzzle_solved("t0_diary_restore"):
            return []
        item = objects.get(item_id, {})
        if item.get("type") in ("signal", "optional_passage", "sixty_seven", "water_ending", "basketball"):
            return []
        if item.get("achievement") or (self.demo_mode and item.get("easter_egg")):
            return []
        if (item.get("easter_egg") and item.get("hide_after_discovered") == item_id
                and self.has_discovered_item(item_id)):
            return []
        if not self._store_item(item_id):
            return []
        acquired = [item_id]
        reward = item.get("achievement_reward")
        if reward and self.grant_achievement(reward, objects):
            acquired.append(reward)
        return acquired

    def grant_achievement(self, reward, objects=OBJECTS):
        # 拾取獎勵與跨房獎勵共用存檔內的圖鑑紀錄去重。
        return (not self.demo_mode and objects[reward].get("achievement", False)
                and not self.has_discovered_item(reward) and self._store_item(reward))

    def _store_item(self, item_id):
        self.discover_item(item_id)  # 每次取得道具都同步更新圖鑑資料

        if item_id not in self.inventory:
            self.chapter2_time.ashed.discard(item_id)
            self.chapter2_time.consumed.discard(item_id)
            self.inventory.append(item_id)
            return True

        return False

    def remove_item(self, item_id):  # 從目前背包移除但保留圖鑑紀錄
        if OBJECTS.get(item_id, {}).get("consumable") is False:
            return False
        if item_id in self.inventory:
            self.inventory.remove(item_id)
            if item_id in ITEM_SOURCE:
                self.chapter2_time.consumed.add(item_id)
            return True

        return False

    def source_available(self, item_id):
        """已發現物品只有化灰後可在原房間重取。"""
        state = self.chapter2_time
        if self.has_item(item_id) or item_id in state.consumed:
            return False
        if item_id in DIARY_PAGES and self.is_puzzle_solved("t0_diary_restore"):
            return False
        if item_id in self.scene13_anchor_slots.values():
            return False
        if item_id in state.ashed:
            return ITEM_SOURCE[item_id] == self.current_space
        return not self.has_discovered_item(item_id)

    def has_item(self, item_id):  # 檢查玩家目前是否已經擁有指定道具
        return item_id in self.inventory

    def has_discovered_item(self, item_id):  # 檢查玩家是否曾經取得指定道具
        return item_id in self.discovered_items


    # ======== Knowledge ======== #

    def learn_knowledge(self, knowledge_id):
        """記錄角色已經取得指定的重要情報。"""

        if knowledge_id not in self.knowledge:
            self.knowledge.append(knowledge_id)
            return True

        return False


    def has_knowledge(self, knowledge_id):
        """檢查角色目前是否已經知道指定情報。"""

        return knowledge_id in self.knowledge


    # ======== Object Unlock ======== #

    def unlock_object(self, object_id):  # 將指定場景物件記錄為已經完成解鎖
        if object_id not in self.unlocked_objects:
            self.unlocked_objects.append(object_id)

    def is_object_unlocked(self, object_id):  # 檢查指定場景物件是否已經被解鎖
        return object_id in self.unlocked_objects


    # ======== Inspectable Object ======== #

    def inspect_object(self, object_id):  # 將指定場景物件標記成已經調查完成
        if object_id not in self.inspected_objects:
            self.inspected_objects.append(object_id)

    def is_object_inspected(self, object_id):  # 檢查指定場景物件是否曾被調查
        return object_id in self.inspected_objects


    # ======== Puzzle ======== #

    def anchor_fragments_are_placed(self):
        return all(
            self.scene13_anchor_slots.get(slot) == fragment
            for fragment, slot in ANCHOR_FRAGMENT_TARGETS.items()
        )

    def anchor_age_is_ready(self):
        return (  # 插槽與劇情條件必須同時成立
            self.current_space == "CH2_CORRIDOR"
            and self.current_scene == "scene_13_anchor_terminal"
            and self.has_event("scene_13_started")
            and self.has_event("anchor_age_puzzle_ready")
            and self.anchor_fragments_are_placed()
        )

    def anchor_verification_complete(self):
        return (  # 成功展示取自既有遊戲進度
            self.is_puzzle_solved("anchor_age_verification")
            and self.anchor_fragments_are_placed()
        )

    def solve_puzzle(self, puzzle_id):  # 將指定謎題記錄成目前已經成功完成
        if puzzle_id not in self.solved_puzzles:
            self.solved_puzzles.append(puzzle_id)

    def is_puzzle_solved(self, puzzle_id):  # 檢查指定謎題目前是否已經解開
        return puzzle_id in self.solved_puzzles


    # ======== Story Event ======== #

    def complete_event(self, event_id):  # 將指定重要劇情事件記錄為已經發生
        if event_id == "t3_capsule_opened":
            self.chapter2_time.capsule_open = True
        if event_id not in self.story_events:
            self.story_events.append(event_id)

    def has_event(self, event_id):  # 檢查指定重要劇情事件是否已經發生
        return event_id in self.story_events

    def t7_rubbing_is_complete(self):
        return self.has_event("t7_rubbing_completed") and self.has_knowledge("number_0347")

    def t7_letter_is_read(self):
        return self.has_event("t7_letter_read") and self.has_knowledge("future_age_14")

    def t7_requirements_met(self):
        return self.is_puzzle_solved("t7_desk_drawer") and self.t7_rubbing_is_complete()

    def t7_fragment_was_acquired(self):
        return (self.chapter2_time.future_fragment_acquired or self.has_discovered_item("future_fragment")
                or self.has_item("future_fragment") or self.scene13_anchor_slots.get("future") == "future_fragment")

    def flower_reward_ready(self):
        return (self.current_space == "T7" and not self.t7_fragment_was_acquired()
                and self.chapter2_time.plant_state("T7") == PlantState.BLOOMED)

    def plant_seed(self):
        if not self.has_item("seed_bag") or not self.chapter2_time.plant(self.current_space):
            return False
        return self.remove_item("seed_bag")

    def reset_plant(self):
        if self.current_space != "T3" or not self.has_event("t3_capsule_opened"):
            return False
        self.chapter2_time.reset_plant()
        self.add_item("seed_bag")
        return True

    def ready_for_anchor(self):
        return (self.has_event("t3_0347_carved") and self.has_event("t3_completed")
                and self.t7_fragment_was_acquired()
                and all(self.has_item(item) or self.scene13_anchor_slots.get(slot) == item
                        for item, slot in ANCHOR_FRAGMENT_TARGETS.items()))

    def chapter2_is_complete(self):
        return self.chapter >= 3 or self.has_event("chapter_2_completed") or self.current_scene == "chapter_2_end"

    def is_time_door_unlocked(self, target_space):
        if target_space == "T3":
            return self.chapter2_is_complete() or (  # 舊解鎖事件仍須通過事實驗證
                self.has_event("t3_unlocked") and self.t7_requirements_met()
            )
        event = {"T0": "t0_unlocked", "T7": "t7_unlocked"}.get(target_space)
        return event is not None and self.has_event(event)


    # ======== Chapter ======== #

    def prepare_inventory(self, chapter):
        reconcile_inventory(self.inventory, self.discovered_items, self.scene13_anchor_slots, chapter)

    def place_fragment(self, item, slot):
        if (item not in ANCHOR_FRAGMENT_TARGETS or ANCHOR_FRAGMENT_TARGETS[item] != slot
                or self.scene13_anchor_slots[slot] or item not in self.inventory):
            return False
        self.scene13_anchor_slots[slot] = item
        self.discover_item(item)
        self.inventory.remove(item)
        return True

    def complete_chapter(self, chapter_number):  # 更新玩家目前已經完成的最高章節
        if chapter_number > self.chapter:
            self.chapter = chapter_number


    # ======== Play Time ======== #

    def get_play_time(self):  # 計算目前這次執行期間累積的遊戲時間
        current_session = time.time() - self.session_start
        return self.play_time + current_session

    def get_formatted_play_time(self):  # 將累積秒數轉換成時分秒顯示格式
        total_seconds = int(self.get_play_time())

        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


    # ======== New Game ======== #

    def reset_game(self):  # 將所有遊戲狀態重新恢復成全新遊戲
        self.demo_mode = False
        self.egg_save_locked = False
        self.chapter2_time = Chapter2Time()
        self.t7_circuit_board = None
        self.parkour = None
        self.day_cycle = None
        self.lab_investigation = None
        self.time_link = None
        self.timing_calibration = None
        self.echo_branch = None
        self.world_coordinates = None
        self.zero_investigation = None
        self.memory_doors = MemoryDoors()
        self.counting = None
        self.chapter4_route = None
        self.chapter3_retry = None
        self.chapter3_trial = False
        self.chapter3_mechanisms = Chapter3Mechanisms()
        self.collapse = CollapseCountdown()
        self.reset_generation += 1
        self.game_state = DIALOGUE
        self.current_scene = "intro"
        self.current_space = None

        self.inventory = []
        self.discovered_items = []  # 新遊戲同步清空圖鑑解鎖紀錄
        self.knowledge = []  # 新遊戲清空所有角色已知情報

        self.unlocked_objects = []
        self.inspected_objects = []

        self.solved_puzzles = []
        self.puzzle_attempts = {}

        self.story_events = []
        self.scene13_anchor_slots = {"past": None, "present": None, "future": None}  # 新遊戲清空所有時間碎片凹槽

        self.chapter = 0
        self.game_over_reason = None

        self.play_time = 0
        self.session_start = time.time()
