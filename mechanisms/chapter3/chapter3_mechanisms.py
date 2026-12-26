from dataclasses import dataclass


ROOMS = {"D1", "D2", "D3"}
OBJECT_ROOMS = {
    "d_sink": "D1", "d_ventilator": "D1",
    "d_tank": "D2", "d_wheel": "D2", "d_drain": "D2",
    "d_valve": "D3", "d_white_door": "D3",
}
TANK_HINT = "把手在水底，得先讓水退下去。"


@dataclass
class Chapter3Mechanisms:
    """管理D1、D2和D3空間的物件互動機制"""
    drain_open: bool = False
    tank_drained: bool = False
    tap_open: bool = False
    explore_seconds: float = 0

    @property
    def powered(self):
        return self.tap_open and not self.drain_open

    def can_take_handle(self, game):
        return self.tank_drained and not game.has_event("d_handle_acquired") and not game.has_item("d_handle") and not game.has_event("d_handle_installed")

    def view(self, game, object_id):
        """回傳描述、操作文字及是否可直接使用內建面板。"""
        if object_id == "d_sink":
            if game.has_event("d_handle_installed"):
                if self.tap_open:
                    text = ("水全從排水口流走了。D2 的水車沒有轉。" if self.drain_open
                            else "水龍頭是開的。水管通往 D2。")
                    return text, "關閉水龍頭", False
                return "把手已裝好。牆上的水管標著 D2。", "打開水龍頭", False
            if game.has_item("d_handle"):
                return "金屬把手正好能裝上。", "裝上把手", False
            return "水龍頭少了一個把手。水管通往 D2。", None, True
        if object_id == "d_ventilator":
            if self.powered:
                return "呼吸器亮了。螢幕寫著「計數：85」。", None, False
            return "呼吸器的螢幕全黑，貼紙寫著「需供電」。", None, True
        if object_id == "d_tank":
            if self.tank_drained:
                if self.can_take_handle(game):
                    return "水槽已排空。金屬把手露了出來。", "拾取金屬把手", False
                return "水槽已排空。水底只剩排水口。", None, False
            return "水槽是滿的，水底有金屬反光。現在太深，伸手也夠不到。", None, True
        if object_id == "d_wheel":
            if self.powered:
                return "流水推動水車，發電機的電線把電送往 D1 和 D3。", None, False
            return "水車停著。標籤寫著「水流經過時，才會發電」。電線通往 D1 和 D3。", None, True
        if object_id == "d_drain":
            text = "鐵鏈把排水口拉開了。水順著管線流走。" if self.drain_open else "排水口封著。一條鐵鏈穿牆通往 D3。"
            return text, None, False
        if object_id == "d_valve":
            if self.drain_open:
                return "排水輪現在是「開」。它連著 D2 的排水口。", "關閉排水輪", False
            return "排水輪現在是「關」。牆上標著「↓ D2」。", "打開排水輪", True
        if game.has_event("d_white_door_opened"):
            return "白門已開啟。", None, False
        if self.powered:
            return "面板亮了。暖黃色的燈從前室照出來。", "開啟白門", False
        return "面板閃了一下又滅掉。還沒有電。", None, True

    def operate(self, game, object_id, action):
        # 每次點擊都重新驗證當下可用操作
        if OBJECT_ROOMS.get(object_id) != game.current_space or object_id not in OBJECT_ROOMS:
            return False
        if not action or self.view(game, object_id)[1] != action:
            return False
        if object_id == "d_tank":
            game.add_item("d_handle")
            game.complete_event("d_handle_acquired")
            return True
        if object_id == "d_white_door":
            game.complete_event("d_white_door_opened")
            game.current_scene = "chapter_3_front_room_pending"  # 保留正式前室劇情接續點
            game.collapse.paused = True
            return True
        if object_id == "d_valve":
            self.drain_open = not self.drain_open
        elif action == "裝上把手":
            game.remove_item("d_handle")
            game.complete_event("d_handle_acquired")
            game.complete_event("d_handle_installed")
        elif object_id == "d_sink":
            self.tap_open = not self.tap_open

        # 關閉排水輪時只在有水流時重新注水
        if self.drain_open:
            self.tank_drained = True
        elif self.tap_open:
            self.tank_drained = False
        if self.powered and not game.has_event("d_first_power"):
            game.complete_event("d_first_power")
            if not game.has_event("d_white_door_opened"):
                game.collapse.start(15, paused=game.collapse.paused)
        return True

    def update_exploration(self, game, dt):
        # 提示使用三房累積探索時間並只出現一次
        self.explore_seconds += dt
        if (game.current_space == "D2" and self.explore_seconds >= 30
                and not self.tank_drained and not game.has_event("d_tank_hint")
                and not game.has_item("d_handle") and not game.has_event("d_handle_acquired")
                and not game.has_event("d_handle_installed")):
            game.complete_event("d_tank_hint")

    def background_conditions(self, game):
        return {
            "d_power_ready": self.powered,
            "d_tank_drained": self.tank_drained,
            "d_tank_empty_taken": self.tank_drained and not self.can_take_handle(game),
        }
