# Hotbar 道具欄
import pygame

class HotbarController:

    def __init__(
        self,
        game,
        game_ui,
        interaction_ui,
        interaction_controller
    ):
        self.game = game
        self.game_ui = game_ui
        self.interaction_ui = interaction_ui
        self.interaction_controller = (
            interaction_controller
        )

        self.reset()

    def sync_inventory(self):
        """依背包變動校正可見範圍與選取。"""
        inventory = tuple(self.game.inventory)
        if inventory != self._inventory and self.selected_item in inventory:
            index = len(inventory) - 1 - inventory.index(self.selected_item)
            capacity = len(self.game_ui.get_visible_inventory(self.game, 0))
            self.offset = max(index - capacity + 1, min(self.offset, index))
        self._inventory = inventory
        self.offset = max(0, min(self.offset, self.game_ui.get_hotbar_max_offset(self.game)))
        visible = self.game_ui.get_visible_inventory(self.game, self.offset)
        if self.selected_item in visible:
            self.selected_slot = visible.index(self.selected_item)
        self.selected_slot = max(0, min(self.selected_slot, len(visible) - 1))
        self.selected_item = visible[self.selected_slot] if visible else None
        return visible

    def get_selected_item(self):
        self.sync_inventory()
        return self.selected_item

    def open_item(self, item_id):
        """從Hotbar開啟物品詳細內容。"""

        if item_id is None:
            return

        if len(self.game.inventory) > 0 and not self.game.has_event("tutorial_hotbar_done"):
            self.game.complete_event("tutorial_hotbar_done")

        if item_id == "photo_1":

            self.interaction_controller.reset_interaction_focus()

            self.interaction_ui.open_photo(
                item_id,
                mode="inventory"
            )

            return

        self.interaction_controller.reset_interaction_focus()

        item_data = self.interaction_ui.objects.get(item_id, {})
        if item_data.get("reader_type") == "document":
            self.interaction_controller.open_inventory_document(item_id, item_data)
            return

        self.interaction_ui.open_object(
            item_id
        )

    def handle_wheel(self, event):
        self._move_selection(-event.y)

    def _move_selection(self, delta):
        visible = self.sync_inventory()
        if not visible:
            return
        index = max(0, min(self.offset + self.selected_slot + delta, len(self.game.inventory) - 1))
        # 選取超出視窗時同步捲動背包
        self.offset = max(index - len(visible) + 1, min(self.offset, index))
        self._select(index - self.offset, self.game_ui.get_visible_inventory(self.game, self.offset))

    def _select(self, index, visible):
        if not 0 <= index < len(visible):
            return False
        self.selected_slot, self.selected_item = index, visible[index]
        return True

    def select_slot(self, index):
        if not self._select(index, self.sync_inventory()):
            return False
        self.open_item(self.selected_item)
        return True

    def move_page_left(self):
        return self._move_page(-1)

    def move_page_right(self):
        return self._move_page(1)

    def _move_page(self, delta):
        self.sync_inventory()
        limit = self.game_ui.get_hotbar_max_offset(self.game)
        offset = max(0, min(self.offset + delta, limit))
        if offset == self.offset:
            return False
        self.offset = offset
        visible = self.game_ui.get_visible_inventory(self.game, offset)
        return self._select(self.selected_slot, visible)

    def handle_key(self, event):
        if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self._move_selection(-1 if event.key == pygame.K_LEFT else 1)
        elif pygame.K_1 <= event.key <= pygame.K_5:
            self._select(event.key - pygame.K_1, self.sync_inventory())
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.open_item(self.get_selected_item())

    def reset(self):
        self.selected_slot = 0
        self.selected_item = None
        self.offset = 0
        self._inventory = ()
