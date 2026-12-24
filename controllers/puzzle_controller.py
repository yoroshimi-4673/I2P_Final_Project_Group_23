import random
from collections import deque

from game_states import PASSWORD, SPACE
from managers.game_manager import ANCHOR_FRAGMENT_TARGETS


CIRCUIT_DIRECTION_OFFSETS = {
    "up": (-1, 0),
    "right": (0, 1),
    "down": (1, 0),
    "left": (0, -1),
}
CIRCUIT_OPPOSITE_DIRECTION = {
    "up": "down",
    "right": "left",
    "down": "up",
    "left": "right",
}
CIRCUIT_DIRECTIONS = tuple(CIRCUIT_DIRECTION_OFFSETS)
CIRCUIT_BASE_CONNECTIONS = {
    "straight": (0, 2),
    "corner": (0, 1),
    "T": (3, 0, 1),
    "cross": (0, 1, 2, 3),
    "start": (0,),
    "end": (0,),
}


DIARY_PAGE_IDS = (
    "t0_diary_page_2",
    "t0_diary_page_4",
    "t0_diary_page_5",
)


class PuzzleController:
    """管理目前Puzzle的輸入與暫時UI狀態。"""

    def __init__(
        self,
        puzzle_manager
    ):
        self.puzzle_manager = (
            puzzle_manager
        )

        self.current_puzzle_id = None

        self.input_text = ""
        self.password_dial_states = {}
        self.dial_reset_generation = puzzle_manager.game.reset_generation

        self.sequence_input = []  # 記錄排序類謎題目前選擇順序
        self.multi_input = {}  # 記錄多欄輸入謎題各欄內容
        self.active_field_id = None  # 記錄目前正在輸入的欄位
        self.anchor_selected_fragment = None
        self.reset_anchor_drag_state()  # 控制器重建只清除拖曳暫存資料
        self.reset_diary_drag_state()
        self.diary_reader_page = 0
        self.circuit_tiles = {}
        self.circuit_initial_tiles = {}
        self.circuit_powered_tiles = set()

        self.last_result = None


    @property
    def puzzle(self):
        """取得目前正在操作的Puzzle資料。"""

        return (
            self.puzzle_manager
            .get_puzzle(
                self.current_puzzle_id
            )
            or {}
        )


    @property
    def ui_mode(self):
        """取得目前Puzzle指定的UI模式。"""

        return self.puzzle.get(
            "ui_mode",
            "password"
        )


    @property
    def remaining_attempts(self):
        """取得目前Puzzle剩餘嘗試次數。"""

        return (
            self.puzzle_manager
            .get_remaining_attempts(
                self.current_puzzle_id
            )
        )


    def open_puzzle(
        self,
        puzzle_id
    ):
        """開啟指定Puzzle並建立暫時輸入狀態。"""

        self.close_puzzle()

        self.current_puzzle_id = (
            puzzle_id
        )

        puzzle = self.puzzle

        if not puzzle:

            result = {
                "status": "puzzle_not_found",
                "message": "找不到這個謎題。"
            }

        elif self.puzzle_manager.is_solved(
            puzzle_id
        ):

            result = {
                "status": "puzzle_solved",
                "message": "這個謎題已經完成。"
            }

        elif not self.puzzle_manager.can_attempt(
            puzzle_id
        ):

            result = {
                "status": "puzzle_unavailable",
                "message": "目前無法操作此謎題。是不是還缺少了什麼情報呢？",
                "remaining_attempts": (
                    self.remaining_attempts
                )
            }

        else:

            # PASSWORD目前實際扮演通用Puzzle Overlay State，
            # 未來出現非密碼UI後可以再重新命名。
            self.puzzle_manager.game.game_state = (
                PASSWORD
            )

            if self.ui_mode == "dial_password":
                generation = self.puzzle_manager.game.reset_generation
                if self.dial_reset_generation != generation:
                    self.password_dial_states.clear()
                    self.dial_reset_generation = generation
                self.password_dial_states.setdefault(puzzle_id, [0] * puzzle["length"])

            if self.ui_mode == "multi_input":
                fields = puzzle.get("fields", [])
                self.multi_input = {
                    field["id"]: ""
                    for field in fields
                }
                if fields:
                    self.active_field_id = fields[0]["id"]

            if self.ui_mode == "diary_drag":
                self.reset_diary_drag_state()

            if self.ui_mode == "circuit":
                self.reset_circuit_state()

            result = {
                "status": "input_required",
                "remaining_attempts": (
                    self.remaining_attempts
                )
            }

        self.last_result = result

        return result


    def close_puzzle(self):
        """關閉Puzzle並清除單次開啟的輸入資料。"""

        game = self.puzzle_manager.game

        if (
            self.current_puzzle_id
            is not None
            and game.game_state == PASSWORD
            and game.current_space is not None
        ):

            game.game_state = SPACE

        self.reset_diary_drag_state()
        self.circuit_tiles.clear()
        self.circuit_initial_tiles.clear()
        self.circuit_powered_tiles.clear()

        self.current_puzzle_id = None

        self.input_text = ""

        self.sequence_input = []
        self.multi_input = {}
        self.active_field_id = None

        self.last_result = None


    def _t7_path(self):
        """保留兩端朝向，限制每次 DFS 的搜尋量。"""
        path = [(4, 0), (4, 1)]
        budget = 600

        def search(turns):
            nonlocal budget
            budget -= 1
            row, col = path[-1]
            # 最短剩餘距離包含從 (0, 8) 接入終點的最後一步。
            if turns > 16 or len(path) + row + abs(col - 8) + 1 > 26:
                return False
            if (row, col) == (0, 8):
                turns += path[-2] != (0, 7)
                return len(path) in (23, 25) and 12 <= turns <= 16

            directions = list(CIRCUIT_DIRECTION_OFFSETS.values())
            random.shuffle(directions)
            previous = path[-2]
            for dr, dc in directions:
                if budget <= 0:
                    break
                pos = row + dr, col + dc
                if not (0 <= pos[0] < 5 and 0 <= pos[1] < 10):
                    continue
                if pos in path or pos == (0, 9):
                    continue
                path.append(pos)
                if search(turns + (previous != (row - dr, col - dc))):
                    return True
                path.pop()
            return False

        return path + [(0, 9)] if search(0) else None

    def _t7_solution(self, path):
        tiles = [tile.copy() for tile in self.puzzle["tiles"] if tile["type"] in ("start", "end")]
        offsets = tuple(CIRCUIT_DIRECTION_OFFSETS.values())
        for before, (row, col), after in zip(path, path[1:], path[2:]):
            a, b = (offsets.index((r - row, c - col)) for r, c in (before, after))
            if (a - b) % 4 == 2:
                kind, rotation = "straight", a % 2
            else:
                kind, rotation = "corner", a if (a + 1) % 4 == b else b
            tiles.append(dict(row=row, col=col, type=kind, rotation=rotation))

        empty = [(r, c) for r in range(5) for c in range(10) if (r, c) not in path]
        for row, col in random.sample(empty, 28 - len(path)):
            tiles.append(dict(row=row, col=col, type=random.choice(("straight", "corner", "T")),
                              rotation=random.randrange(4)))
        return tiles

    def _scramble_t7(self, solution):
        tiles = [tile.copy() for tile in solution]
        movable = [tile for tile in tiles if tile.get("rotatable", True)]
        for tile in random.sample(movable, random.randint(17, 21)):
            kind = tile["type"]
            original = self.get_circuit_connections(kind, tile["rotation"])
            tile["rotation"] = random.choice([
                r for r in range(4) if self.get_circuit_connections(kind, r) != original
            ])
        return sorted(tiles, key=lambda tile: (tile["row"], tile["col"]))

    def _generate_t7_board(self):
        # 驗證時只更新控制器的暫存盤面，不觸發通關事件。
        for _ in range(16):
            path = self._t7_path()
            if not path:
                continue
            solution = self._t7_solution(path)
            self.circuit_tiles = self._circuit_grid(solution)
            if not self.is_circuit_complete():
                continue
            shuffled = self._scramble_t7(solution)
            self.circuit_tiles = self._circuit_grid(shuffled)
            if not self.is_circuit_complete():
                return shuffled
        return [tile.copy() for tile in self.puzzle["tiles"]]

    @staticmethod
    def _circuit_grid(tiles):
        return {
            (tile["row"], tile["col"]): {
                "type": tile["type"],
                "rotation": tile["rotation"] % 4,
                "rotatable": tile.get("rotatable", True),
            }
            for tile in tiles
        }

    def reset_circuit_state(self):
        tiles = self.puzzle.get("tiles", [])
        if self.current_puzzle_id == "t7_circuit":
            game = self.puzzle_manager.game
            if game.t7_circuit_board is None:
                game.t7_circuit_board = self._generate_t7_board()
            tiles = game.t7_circuit_board
        self.circuit_initial_tiles = self._circuit_grid(tiles)
        self.circuit_tiles = {
            position: tile.copy() for position, tile in self.circuit_initial_tiles.items()
        }
        self.calculate_circuit_powered_tiles()

    def get_circuit_connections(self, tile_type, rotation):
        """取得指定方塊順時針旋轉後的導電方向。"""
        return {
            CIRCUIT_DIRECTIONS[(direction + rotation) % 4]
            for direction in CIRCUIT_BASE_CONNECTIONS.get(tile_type, ())
        }

    def are_circuit_tiles_connected(self, tile, neighbor, direction):
        """相鄰電線必須都有朝對方延伸的接點。"""
        return (
            direction in self.get_circuit_connections(tile["type"], tile["rotation"])
            and CIRCUIT_OPPOSITE_DIRECTION[direction]
            in self.get_circuit_connections(neighbor["type"], neighbor["rotation"])
        )

    def get_circuit_tile_position(self, tile_type):
        return next(
            (position for position, tile in self.circuit_tiles.items() if tile["type"] == tile_type),
            None,
        )

    def calculate_circuit_powered_tiles(self):
        """從起點廣度優先搜尋所有通電方塊。"""
        start = self.get_circuit_tile_position("start")
        powered = set()
        queue = deque()
        if start is not None:
            powered.add(start)
            queue.append(start)

        while queue:
            row, col = queue.popleft()
            tile = self.circuit_tiles[(row, col)]
            for direction in self.get_circuit_connections(tile["type"], tile["rotation"]):
                row_offset, col_offset = CIRCUIT_DIRECTION_OFFSETS[direction]
                position = (row + row_offset, col + col_offset)
                neighbor = self.circuit_tiles.get(position)
                if (
                    position not in powered
                    and neighbor is not None
                    and self.are_circuit_tiles_connected(tile, neighbor, direction)
                ):
                    powered.add(position)
                    queue.append(position)

        self.circuit_powered_tiles = powered
        return powered

    def is_circuit_complete(self, powered_tiles=None):
        """終點通電即完成。"""
        if powered_tiles is None:
            powered_tiles = self.calculate_circuit_powered_tiles()
        return self.get_circuit_tile_position("end") in powered_tiles

    def rotate_circuit_tile(self, row, col, *, defer_success=False):
        """順時針旋轉一格，並檢查是否已接通電路。"""
        if self.ui_mode != "circuit":
            return {"status": "not_circuit"}

        position = (row, col)
        tile = self.circuit_tiles.get(position)
        if tile is None:
            return {"status": "empty"}
        if not tile["rotatable"]:
            return {"status": "fixed"}
        if self.puzzle_manager.is_solved(self.current_puzzle_id):
            return {"status": "puzzle_solved"}

        tile["rotation"] = (tile["rotation"] + 1) % 4
        powered = self.calculate_circuit_powered_tiles()
        if self.is_circuit_complete(powered):
            if defer_success:
                return {"status": "success_dialogue", "puzzle_id": self.current_puzzle_id}
            self.last_result = self.puzzle_manager.apply_success(self.current_puzzle_id)
            return self.last_result

        return {"status": "rotated", "position": position, "rotation": tile["rotation"]}

    def append_input(
        self,
        value
    ):
        """依Puzzle規則加入玩家輸入內容。"""

        if self.ui_mode == "multi_input":
            self.append_multi_input(value)
            return

        if self.ui_mode != "password":
            return

        if self.current_puzzle_id is None:
            return

        if not self.puzzle_manager.can_attempt(
            self.current_puzzle_id
        ):
            return

        value = str(
            value
        )

        input_type = self.puzzle.get(
            "input_type",
            "text"
        )

        if (
            input_type == "digits"
            and not value.isdigit()
        ):
            return

        new_text = (
            self.input_text
            + value
        )

        maximum_length = self.puzzle.get(
            "length"
        )

        if maximum_length is not None:

            new_text = new_text[
                :maximum_length
            ]

        self.input_text = new_text


    def remove_input(self):
        """刪除目前輸入內容最後一個字元。"""

        if self.ui_mode == "multi_input":
            self.remove_multi_input()
            return

        if self.ui_mode != "password":
            return

        self.input_text = (
            self.input_text[:-1]
        )


    def clear_input(self):
        """清除目前Puzzle的全部輸入。"""

        self.input_text = ""

    @property
    def dial_digits(self):
        return self.password_dial_states[self.current_puzzle_id]

    def turn_password_dial(self, index, step):
        if self.ui_mode != "dial_password" or self.puzzle_manager.is_solved(self.current_puzzle_id):
            return
        digits = self.dial_digits
        digits[index] = (digits[index] + step) % 10


    def submit(self, *, defer_success=False):
        """提交目前Puzzle輸入內容。"""

        if (self.last_result or {}).get("status") == "final_failure_pending":
            return self.last_result  # 確認最終失敗前禁止重複提交答案

        if self.current_puzzle_id is None:

            return {
                "status": "no_puzzle",
                "message": "目前沒有正在操作的謎題。"
            }

        if self.ui_mode == "diary_drag":
            answer = self.get_diary_submission()
            if any(page is None for page in answer):
                self.last_result = {
                    "status": "incomplete_input",
                    "message": "請先將所有日記紙放入空槽中。"
                }
                return self.last_result

        elif self.ui_mode == "dial_password":
            answer = "".join(map(str, self.dial_digits))

        elif self.ui_mode == "sequence":

            answer = list(
                self.sequence_input
            )

        elif self.ui_mode == "multi_input":

            answer = dict(
                self.multi_input
            )

        else:

            answer = self.input_text

        self.last_result = (
            self.puzzle_manager
            .submit_answer(
                self.current_puzzle_id,
                answer,
                defer_success=defer_success
            )
        )

        if self.ui_mode == "sequence":

            if self.last_result.get(
                "status"
            ) != "correct":

                self.clear_sequence()

        elif self.ui_mode == "password":

            self.clear_input()

        elif self.ui_mode == "multi_input" and self.last_result.get("status") in ("wrong", "final_failure_pending"):
            fields = self.puzzle.get("fields", [])
            self.multi_input = {field["id"]: "" for field in fields}  # 年齡輸錯後清空全部輸入欄位
            if fields:
                self.active_field_id = fields[0]["id"]

        return self.last_result


    def append_sequence_item(
        self,
        item_id
    ):
        """將指定項目加入排序Puzzle目前順序。"""

        if self.ui_mode != "sequence":
            return False

        if item_id in self.sequence_input:
            return False

        expected = self.puzzle.get(
            "answer",
            []
        )

        if item_id not in expected:
            return False

        self.sequence_input.append(
            item_id
        )

        return True


    def remove_sequence_item(
        self,
        item_id
    ):
        """從排序Puzzle目前順序移除項目。"""

        if item_id not in self.sequence_input:
            return False

        self.sequence_input.remove(
            item_id
        )

        return True


    def clear_sequence(self):
        """清空目前排序Puzzle內容。"""

        self.sequence_input = []


    def set_active_field(
        self,
        field_id
    ):
        """切換Multi Input目前輸入欄位。"""

        if field_id not in self.multi_input:
            return False

        self.active_field_id = field_id
        return True


    def append_multi_input(
        self,
        value
    ):
        """在目前Multi Input欄位加入內容。"""

        if (
            self.ui_mode != "multi_input"
            or self.active_field_id is None
        ):
            return

        value = str(
            value
        )

        if (
            self.puzzle.get(
                "input_type"
            ) == "digits"
            and not value.isdigit()
        ):
            return

        current = self.multi_input[
            self.active_field_id
        ]

        # 年齡最多兩位即可涵蓋4、7、14
        self.multi_input[
            self.active_field_id
        ] = (
            current + value
        )[:2]


    def clear_active_multi_input(self):
        """只清除目前選取欄位並保留其他年齡。"""

        if self.active_field_id in self.multi_input:
            self.multi_input[self.active_field_id] = ""


    def remove_multi_input(self):
        """刪除目前欄位最後一個字元。"""

        if self.active_field_id is None:
            return

        current = self.multi_input.get(
            self.active_field_id,
            ""
        )

        self.multi_input[
            self.active_field_id
        ] = current[:-1]


    @property
    def anchor_slots(self):
        """直接讀取角色保存的三枚錨點位置。"""
        return self.puzzle_manager.game.scene13_anchor_slots

    def reset_anchor_slots(self):
        """重設Scene13三個錨點凹槽。"""

        if self.puzzle_manager.game.anchor_verification_complete():
            return  # 完成驗證後保留固定的碎片
        self.anchor_selected_fragment = None

        self.puzzle_manager.game.scene13_anchor_slots = {
            "past": None,
            "present": None,
            "future": None
        }
        self.reset_anchor_drag_state()

    def reset_anchor_drag_state(self):
        """清除拖曳暫存並保留已固定的碎片。"""
        self.anchor_dragging_fragment = None
        self.anchor_drag_offset = (0, 0)
        self.anchor_fragment_positions = {}


    def select_anchor_fragment(
        self,
        item_id
    ):
        """選取一枚尚未放入凹槽的錨點碎片。"""

        if self.puzzle_manager.game.anchor_verification_complete():
            return False  # 已驗證的碎片禁止再次選取
        if item_id not in ANCHOR_FRAGMENT_TARGETS:
            return False

        if not self.puzzle_manager.game.has_item(
            item_id
        ):
            return False

        if item_id in self.anchor_slots.values():
            return False

        self.anchor_selected_fragment = (
            item_id
        )

        return True


    def place_anchor_fragment(
        self,
        item_id,
        slot_id
    ):
        """將目前選取碎片放入指定凹槽。"""

        if self.puzzle_manager.game.anchor_verification_complete():
            return {"status": "anchor_read_only"}  # 即使直接呼叫也禁止修改
        if item_id not in ANCHOR_FRAGMENT_TARGETS:
            return {"status": "invalid_fragment"}
        if not self.puzzle_manager.game.has_item(item_id):
            return {"status": "fragment_missing"}

        expected_slot = (
            ANCHOR_FRAGMENT_TARGETS.get(
                item_id
            )
        )

        if slot_id != expected_slot:

            self.anchor_selected_fragment = None

            return {
                "status": "wrong_slot",
                "slot": slot_id,
                "item_id": item_id
            }

        if not self.puzzle_manager.game.place_fragment(item_id, slot_id):
            return {"status": "fragment_missing"}

        self.anchor_selected_fragment = None

        complete = self.puzzle_manager.game.anchor_fragments_are_placed()

        return {
            "status": (
                "anchor_complete"
                if complete
                else "fragment_placed"
            ),
            "slot": slot_id,
            "item_id": item_id
        }


    @property
    def diary_spreads(self):
        config = self.puzzle_manager.get_puzzle("t0_diary_restore") or {}
        return config.get("spreads", [])

    def previous_diary_spread(self):
        self.diary_spread_index = max(0, self.diary_spread_index - 1)

    def next_diary_spread(self):
        last_index = max(0, len(self.diary_spreads) - 1)
        self.diary_spread_index = min(last_index, self.diary_spread_index + 1)

    def start_diary_drag(self, page_id, page_position, mouse_pos):
        if page_id not in self.get_available_diary_pages():
            return

        self.remove_diary_page_from_slot(page_id)
        self.diary_dragging_page = page_id
        self.diary_drag_offset = (
            page_position[0] - mouse_pos[0],
            page_position[1] - mouse_pos[1]
        )
        self.diary_page_positions[page_id] = page_position

    def update_diary_drag(self, mouse_pos):
        page_id = self.diary_dragging_page
        if page_id is None:
            return

        offset_x, offset_y = self.diary_drag_offset
        self.diary_page_positions[page_id] = (
            mouse_pos[0] + offset_x,
            mouse_pos[1] + offset_y
        )

    def finish_diary_drag(self, slot_id):
        page_id = self.diary_dragging_page
        if page_id is None:
            return

        if slot_id is not None:
            old_page = self.set_diary_slot(slot_id, page_id)
            if old_page is not None:
                self.diary_page_positions.pop(old_page, None)

        self.diary_page_positions.pop(page_id, None)
        self.diary_dragging_page = None
        self.diary_drag_offset = (0, 0)

    def reset_diary_drag_state(self):
        """清除本次尚未完成的日記排列。"""

        self.diary_spread_index = 0
        self.diary_slots = {
            "page_2": None,
            "page_4": None,
            "page_5": None
        }

        self.diary_dragging_page = None
        self.diary_drag_offset = (
            0,
            0
        )

        self.diary_page_positions = {}

    def discard_diary_drag(self):
        game = self.puzzle_manager.game
        if not game.is_puzzle_solved("t0_diary_restore"):
            for page_id in DIARY_PAGE_IDS:
                if (game.has_discovered_item(page_id) and not game.has_item(page_id)
                        and page_id not in game.chapter2_time.ashed and page_id not in game.chapter2_time.consumed):
                    game.add_item(page_id)
        self.reset_diary_drag_state()

    def get_available_diary_pages(self):
        game = self.puzzle_manager.game
        return [page_id for page_id in DIARY_PAGE_IDS if game.has_item(page_id)]


    def get_diary_submission(self):
        """按照Page2/Page4/Page5槽位順序產生Puzzle答案。"""

        return [
            self.diary_slots[
                "page_2"
            ],
            self.diary_slots[
                "page_4"
            ],
            self.diary_slots[
                "page_5"
            ]
        ]


    def set_diary_slot(
        self,
        slot_id,
        page_id
    ):
        """將散頁放入指定槽位並排除重複佔用。"""

        if slot_id not in self.diary_slots or page_id not in self.get_available_diary_pages():
            return False

        # 同一頁若原本位於其他槽先移除
        for existing_slot in self.diary_slots:

            if (
                self.diary_slots[
                    existing_slot
                ]
                == page_id
            ):
                self.diary_slots[
                    existing_slot
                ] = None

        previous_page = (
            self.diary_slots[
                slot_id
            ]
        )

        self.diary_slots[
            slot_id
        ] = page_id

        return previous_page


    def remove_diary_page_from_slot(
        self,
        page_id
    ):
        """開始重新拖曳時解除原槽位。"""

        for slot_id in self.diary_slots:

            if (
                self.diary_slots[
                    slot_id
                ]
                == page_id
            ):

                self.diary_slots[
                    slot_id
                ] = None

                return slot_id

        return None
