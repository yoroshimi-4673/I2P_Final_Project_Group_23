"""管理探索地圖的版面、碰撞、互動範圍與出生點。"""

from mechanisms.chapter4.echo_branch import collected as echo_collected
from mechanisms.chapter2_time import curtain_blocks
from math import ceil
from managers.interaction_target_manager import court_available, filter_available, corner_available
from geometry.polygon_obstacle import PolygonObstacle


class MapManager:
    """將ui_layout中的Space資料轉成遊戲執行時資料。"""

    def __init__(self, ui_layout, game_ui, game):
        self.ui_layout = ui_layout
        self.game_ui = game_ui
        self.game = game  # 依劇情事件啟用場景物件與碰撞

        # 保存Player原始版面供出生點系統使用
        self.player_layouts = {
            space_id: (
                dict(space_data["player"])
                if space_data.get("player") is not None
                else None
            )
            for space_id, space_data
            in ui_layout.get("spaces", {}).items()
        }

        # 正式Player會自行繪製，關閉舊Placeholder
        for space_data in ui_layout.get("spaces", {}).values():
            space_data["player"] = None

    def get_space_layout(self, space_id):
        """取得指定Space的原始版面資料。"""

        return self.ui_layout.get(
            "spaces",
            {}
        ).get(
            space_id,
            {}
        )

    def get_object_rects(self, space_id, screen):
        """建立指定Space所有互動物件的畫面Rect。"""

        space_layout = self.get_space_layout(
            space_id
        )

        object_rects = {}

        for object_id, object_layout in (
            space_layout.get(
                "objects",
                {}
            ).items()
        ):
            if echo_collected(self.game, object_id) or curtain_blocks(self.game, object_id):
                continue
            if object_id == "watering_can" and self.game.has_item(object_id):
                continue
            if object_id == "d_seawater_filter" and not filter_available(self.game):
                continue
            if object_id == "ch2_basketball_court" and not court_available(self.game):
                continue
            if object_id == "d67_corner" and not corner_available(self.game):
                continue
            if object_id == "ch2_retro_door" and self.game.demo_mode:
                continue
            if object_id == "ch2_retro_pixel" and self.game.has_event("retro_pixel_found"):
                continue
            if object_layout.get("interactive") is False:
                continue  # 裝飾碰撞獨立於互動區域
            required_event = object_layout.get("visible_after_event")
            if required_event and not self.game.has_event(required_event):
                continue  # 未解鎖物件不建立地圖互動範圍
            object_rects[object_id] = (
                self.game_ui.scale_rect(
                    screen,
                    object_layout
                )
            )

        return object_rects

    def get_collision_rects(self, space_id, screen):
        """建立家具等局部障礙物的畫面Rect。"""

        space_layout = self.get_space_layout(
            space_id
        )

        collision_rects = {}

        for zone_id, zone_layout in (
            space_layout.get(
                "collision_zones",
                {}
            ).items()
        ):
            required_event = zone_layout.get("visible_after_event")
            if required_event and not self.game.has_event(required_event):
                continue  # 物件尚未出現時不建立隱形碰撞
            if "polygon" in zone_layout:
                continue
            collision_rects[zone_id] = (
                self.game_ui.scale_rect(
                    screen,
                    zone_layout
                )
            )

            # 家具碰撞跟隨圖片等比例縮放範圍
            object_id = zone_layout.get("fit_object_asset")
            if object_id:
                object_layout = space_layout.get("objects", {}).get(object_id, {})
                image = self.game_ui.load_image(object_layout.get("asset"))
                if image is not None:
                    target = self.game_ui.scale_rect(screen, object_layout)
                    fitted = self.game_ui.scale_image_to_fit(image, target)
                    collision_rects[zone_id] = fitted.get_rect(center=target.center)

        for name, decoration in space_layout.get("decorations", {}).items():
            event = decoration.get("visible_after_event")
            if not decoration.get("solid") or (event and not self.game.has_event(event)):
                continue
            target = self.game_ui.scale_rect(screen, decoration)
            _, bounds = self.game_ui.decoration_frame_bounds(decoration, target)
            if bounds is not None:
                collision_rects[name] = bounds
        return collision_rects

    def get_collision_polygons(self, space_id, screen):
        layout = self.get_space_layout(space_id)
        zones = dict(layout.get("collision_zones", {}))
        for key, obj in layout.get("objects", {}).items():
            if stand := obj.get("stand"):
                zones[key + "_stand"] = stand
        return {
            key: PolygonObstacle([self.game_ui.base_to_viewport(point, screen) for point in zone["polygon"]])
            for key, zone in zones.items()
            if "polygon" in zone and (not zone.get("visible_after_event")
                                     or self.game.has_event(zone["visible_after_event"]))
        }

    def get_walkable_polygon(
        self,
        space_id,
        screen
    ):
        """將Base座標的可行走Polygon縮放到目前視窗。"""

        space_layout = self.get_space_layout(
            space_id
        )

        polygon_layout = space_layout.get(
            "walkable_polygon",
            []
        )

        return [self.game_ui.base_to_viewport(point, screen) for point in polygon_layout]


    def get_interaction_rects(
        self,
        space_id,
        screen,
        object_rects=None,
        collision_rects=None,
    ):
        """依碰撞、校正多邊形或物件本身大小建立互動範圍。"""

        if object_rects is None:
            object_rects = self.get_object_rects(
                space_id,
                screen
            )

        space_layout = self.get_space_layout(
            space_id
        )

        object_layouts = space_layout.get(
            "objects",
            {}
        )
        if collision_rects is None:
            collision_rects = self.get_collision_rects(space_id, screen)
        collision_by_object = {}
        for zone_id, collision in collision_rects.items():
            zone = space_layout.get("collision_zones", {}).get(zone_id, {})
            object_id = zone.get("interaction_object") or zone.get("fit_object_asset")
            if object_id in object_rects:
                # 同個物件的多個碰撞區合併為外框
                previous = collision_by_object.get(object_id)
                collision_by_object[object_id] = collision if previous is None else previous.union(collision)
        # 獨立保留物件原有互動距離
        for zone in space_layout.get("collision_zones", {}).values():
            if "interaction_bounds" in zone:
                collision_by_object[zone["interaction_object"]] = self.game_ui.scale_rect(
                    screen, zone["interaction_bounds"],
                )

        interaction_rects = {}
        padding_x = self.game_ui.scale_x(screen, 20)
        padding_y = self.game_ui.scale_y(screen, 20)

        for object_id, rect in object_rects.items():
            if bounds := object_layouts[object_id].get("interaction_bounds"):
                region = self.game_ui.scale_rect(screen, bounds)
                if object_layouts[object_id].get("interaction_center_x"):
                    # Scale shared edges together to prevent a one-pixel gap at viewport sizes.
                    region.width = self.game_ui.scale_x(screen, bounds["x"] + bounds["width"]) - region.left
                interaction_rects[object_id] = region
                continue
            collision = collision_by_object.get(object_id)
            if collision is not None:
                interaction_rects[object_id] = collision.inflate(2 * padding_x, 2 * padding_y)
            elif len(object_layouts[object_id].get("interaction_polygon", ())) >= 3:
                interaction_rects[object_id] = rect.copy()  # 保留人工校正多邊形的粗略外框
            else:
                interaction_rects[object_id] = rect.inflate(2 * padding_x, 2 * padding_y)

        return interaction_rects

    def build_space_runtime_data(self, space_id, screen):
        """一次建立探索模式需要的所有Space物理資料。"""

        object_rects = self.get_object_rects(
            space_id,
            screen
        )

        collision_rects = self.get_collision_rects(
            space_id,
            screen
        )

        walkable_polygon = self.get_walkable_polygon(
            space_id,
            screen
        )

        interaction_rects = self.get_interaction_rects(
            space_id,
            screen,
            object_rects,
            collision_rects,
        )

        return {
            "object_rects": object_rects,
            "collision_rects": collision_rects,
            "collision_polygons": self.get_collision_polygons(space_id, screen),
            "walkable_polygon": walkable_polygon,
            "interaction_rects": interaction_rects
        }

    def correct_resized_player(self, player, space_id, viewport, previous_width):
        obstacles = [*self.get_collision_rects(space_id, viewport).values(),
                     *self.get_collision_polygons(space_id, viewport).values()]
        polygon = self.get_walkable_polygon(space_id, viewport)
        center = player.rect.center
        if player.is_footprint_walkable(center, obstacles, polygon):
            return True

        # 只在像素取整可能影響的範圍找落腳點
        radius = min(12, ceil(3 * max(1, viewport.get_width() / previous_width)))
        offsets = sorted(
            ((x, y) for x in range(-radius, radius + 1) for y in range(-radius, radius + 1)
             if x * x + y * y <= radius * radius),
            key=lambda offset: offset[0] ** 2 + offset[1] ** 2,
        )
        for dx, dy in offsets:
            candidate = (center[0] + dx, center[1] + dy)
            if player.is_footprint_walkable(candidate, obstacles, polygon):
                player.correct_resized_center(candidate)
                return True
        return False

    def get_spawn_layout(
        self,
        space_id,
        entry_rift_id=None
    ):
        """依Space與入口裂隙取得Player出生版面。"""

        default_layout = self.player_layouts.get(
            space_id
        )

        if default_layout is None:
            return None

        player_layout = dict(
            default_layout
        )

        if entry_rift_id is None:
            return player_layout

        space_layout = self.get_space_layout(
            space_id
        )

        entry_layout = space_layout.get(
            "entry_spawns",
            {}
        ).get(
            entry_rift_id
        )

        if entry_layout is not None:
            player_layout.update(
                entry_layout
            )

        return player_layout

    def get_player_size(self, viewport, layout):
        rect = self.game_ui.scale_rect(viewport, layout)
        return int(rect.width * .75), int(rect.height * .75)

    def restore_player_size(self, player, space_id, viewport, previous_width=None):
        layout = self.player_layouts.get(space_id)
        if layout is None:
            return
        player.set_pixel_style(layout.get("style") == "pixel")
        size = self.get_player_size(viewport, layout)
        if player.rect.size != size:
            # 舊存檔換用新尺寸並保留腳底座標
            feet = player.rect.midbottom
            player.set_geometry_size(size)
            player.rect.midbottom = feet
            player.position.update(player.rect.topleft)
        self._correct_or_spawn(player, space_id, viewport, previous_width or viewport.get_width())

    def restore_saved_player(self, player, space_id, viewport, previous_width):
        if space_id.startswith(("CH2_RETRO", "C4_", "E2_", "E3_", "E4_")):
            self.restore_player_size(player, space_id, viewport, previous_width)
        else:
            player.set_pixel_style(False)
            self._correct_or_spawn(player, space_id, viewport, previous_width)

    def _correct_or_spawn(self, player, space_id, viewport, previous_width):
        if not self.correct_resized_player(player, space_id, viewport, previous_width):
            direction = player.direction
            self.place_player(player, space_id, viewport)
            player.direction = direction

    def get_object_entry_spawn(
        self,
        space_id,
        object_id
    ):
        """依指定物件Base Rect計算右側出生位置。"""

        if object_id is None:
            return None

        space_layout = (
            self.get_space_layout(
                space_id
            )
        )

        # 人工指定入口優先於門右側的預設計算
        entry_spawn = space_layout.get("entry_spawns", {}).get(object_id)
        if entry_spawn is not None:
            return dict(entry_spawn)

        object_layout = (
            space_layout
            .get(
                "objects",
                {}
            )
            .get(
                object_id
            )
        )

        if object_layout is None:
            return None

        x = (
            object_layout["x"]
            + object_layout["width"]
            + 20
        )

        y = (
            object_layout["y"]
            + object_layout["height"] / 2
        )

        return {
            "x": x,
            "y": y
        }

    def place_player(
        self,
        player,
        space_id,
        screen,
        entry_rift_id=None,
        entry_object_id=None
    ):
        """將Player放到指定Space的正確出生位置。"""

        player_layout = self.get_spawn_layout(
            space_id,
            entry_rift_id
        )

        if player_layout is None:
            return False

        if entry_object_id is not None:

            object_spawn = (
                self.get_object_entry_spawn(
                    space_id,
                    entry_object_id
                )
            )

            if object_spawn is not None:

                player_layout = dict(
                    player_layout
                )

                player_layout.update(
                    object_spawn
                )

        spawn_rect = self.game_ui.scale_rect(
            screen,
            player_layout
        )
        center = player_layout.get("center")  # 獨立縮放明確指定的出生中心
        if center is not None:
            spawn_rect.center = self.game_ui.base_to_viewport(center, screen)

        player.set_pixel_style(player_layout.get("style") == "pixel")
        player.set_geometry_size(self.get_player_size(screen, player_layout))

        # 縮小後仍維持原本出生點中心位置
        player.rect.center = (
            spawn_rect.center
        )

        player.position.update(
            player.rect.x,
            player.rect.y
        )

        # 切換Space後取消舊的滑鼠移動目標
        player.cancel_mouse_movement()
        if "direction" in player_layout:
            player.direction = player_layout["direction"]  # 僅指定入口覆寫角色原本朝向
            player.frame_index = 0  # 進門後先顯示該方向的站姿

        return True
