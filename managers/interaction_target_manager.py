import pygame
from mechanisms.chapter4.echo_branch import collected as echo_collected
from mechanisms.chapter2_time import curtain_blocks
from mechanisms.chapter4.day_cycle import WARD, ward_target_available
from mechanisms.chapter4.lab_investigation import LAB_SPACE, lab_target_available
from mechanisms.chapter4.echo_branch import ROOMS as ECHO_ROOMS
from story.echo_story import ECHO_EXPLORE
from game_states import SPACE
from managers.basketball_manager import COURT
from story.water_ending import FILTER


def court_available(game):
    return (game.current_space == "CH2_CORRIDOR" and game.chapter == 2
            and game.game_state == SPACE and not game.demo_mode)


RETRO_DOOR = "ch2_retro_door"


def court_revealed(game, player, viewport, layout, object_id=COURT):
    return (court_available(game) and player is not None and viewport is not None
            and _within_radius(player, viewport, layout["spaces"]["CH2_CORRIDOR"]["objects"][object_id]))


def filter_available(game):
    return (game.game_state == SPACE and game.current_scene == "exploration"
            and corner_available(game, "D2"))


def corner_available(game, room="D3"):
    # 舊版第三章探索仍沿用第二章編號，須同時核對通關事件與場景。
    return (game.current_space == room and not game.demo_mode and
            (game.chapter == 3 or (game.chapter == 2 and game.current_scene == "exploration"
                                   and game.has_event("chapter_2_completed"))))


def corner_revealed(game, player, viewport, layout):
    if not corner_available(game) or player is None or viewport is None:
        return False
    return _within_radius(player, viewport, layout["spaces"]["D3"]["objects"]["d67_corner"])


def filter_revealed(game, player, viewport, layout):
    return (filter_available(game) and player is not None and viewport is not None
            and _within_radius(player, viewport, layout["spaces"]["D2"]["objects"][FILTER]))


def _within_radius(player, viewport, obj):
    x, y = player.rect.center
    dx = x * 800 / viewport.get_width() - obj["x"] - obj["width"] / 2
    dy = y * 600 / viewport.get_height() - obj["y"] - obj["height"] / 2
    return dx * dx + dy * dy <= obj["reveal_radius"] ** 2


def pixel_revealed(game, player, viewport):
    # 使用基準圖上的角色中心與像素中心，避免不同視窗改變揭露半徑。
    if (game.current_space != "CH2_RETRO" or game.demo_mode or game.has_event("retro_pixel_found")
            or player is None or viewport is None):
        return False
    x, y = player.rect.center
    return (x * 800 / viewport.get_width() - 199) ** 2 + (y * 600 / viewport.get_height() - 113) ** 2 <= 48 ** 2


class InteractionTargetManager:
    """依互動區域與角色面向選擇場景目標。"""

    def __init__(self, ui_layout, game_ui, game):
        self.ui_layout = ui_layout
        self.game_ui = game_ui
        self.game = game

    def is_in_interaction_region(
        self, player, space_id, object_id, interaction_rect, screen, *, player_rect=None
    ):
        """先檢查矩形，再精確判斷非矩形互動區域。"""
        if object_id in (COURT, RETRO_DOOR):
            return court_revealed(self.game, player, screen, self.ui_layout, object_id)
        if object_id == FILTER:
            return filter_revealed(self.game, player, screen, self.ui_layout)
        if object_id == "d67_corner":
            return corner_revealed(self.game, player, screen, self.ui_layout)
        if object_id == "ch2_retro_pixel":
            return pixel_revealed(self.game, player, screen)
        if player_rect is None:
            player_rect = player.rect
        if not player_rect.colliderect(interaction_rect):
            return False

        layout = self.ui_layout.get("spaces", {}).get(space_id, {}).get("objects", {}).get(object_id, {})
        if band := layout.get("interaction_center_x"):
            # Use the same half-open horizontal band for E and candidate path stops.
            left, right = band
            if not self.game_ui.scale_x(screen, left) <= player_rect.centerx < self.game_ui.scale_x(screen, right):
                return False
        points = layout.get("interaction_polygon", [])
        if len(points) < 3:
            return True

        polygon = [self.game_ui.base_to_viewport(point, screen) for point in points]  # 與地圖共用基準座標換算
        corners = (player_rect.topleft, player_rect.topright,
                   player_rect.bottomleft, player_rect.bottomright)
        if any(player.point_in_polygon(point, polygon) for point in corners):
            return True
        return any(
            player_rect.collidepoint(point)
            or player_rect.clipline(point, polygon[(index + 1) % len(polygon)])
            for index, point in enumerate(polygon)
        )

    def get_available_target(self, space_id, object_id, object_rects, interaction_rects):
        if object_id in (COURT, RETRO_DOOR) and (space_id != "CH2_CORRIDOR" or not court_available(self.game)):
            return None
        if object_id == FILTER and (space_id != "D2" or not filter_available(self.game)):
            return None
        if object_id == "d67_corner" and (space_id != "D3" or not corner_available(self.game)):
            return None
        if space_id in ECHO_ROOMS and (
                echo_collected(self.game, object_id) or self.game.current_scene != ECHO_EXPLORE or not self.game.echo_branch
                or not self.game.echo_branch.contains(space_id, object_id)):
            return None
        if space_id == WARD and not ward_target_available(self.game, object_id):
            return None  # 尚未開放的物件無法成為目標
        if space_id == LAB_SPACE and not lab_target_available(self.game, object_id):
            return None  # 前置調查完成後才允許讀取
        if curtain_blocks(self.game, object_id):
            return None
        object_rect = object_rects.get(object_id)
        interaction_rect = interaction_rects.get(object_id)
        if object_rect is None or interaction_rect is None:
            return None
        objects = self.ui_layout.get("spaces", {}).get(space_id, {}).get("objects", {})
        layout = objects.get(object_id, {})
        if layout.get("interactive") is False:
            return None
        required_event = layout.get("visible_after_event")
        if required_event and not self.game.has_event(required_event):
            return None
        return {"id": object_id, "rect": object_rect, "interaction_rect": interaction_rect}

    def get_interaction_target(self, player, space_id, object_rects, interaction_rects, screen):
        """優先選最近的前方物件，否則選範圍內最近者。"""
        nearest_target = None
        nearest_priority = None
        player_center = pygame.Vector2(player.rect.center)
        facing = pygame.Vector2(((0, 1), (1, 0), (0, -1), (-1, 0))[player.direction])
        for object_id, interaction_rect in interaction_rects.items():
            target = self.get_available_target(space_id, object_id, object_rects, interaction_rects)
            if target is None:
                continue
            if not self.is_in_interaction_region(player, space_id, object_id, interaction_rect, screen):
                continue

            offset = pygame.Vector2(target["rect"].center) - player_center
            distance = offset.length_squared()
            forward = facing.dot(offset)
            in_front = forward >= 0 and 2 * forward * forward >= distance
            priority = (not in_front, distance)  # 先比較是否在前方，再比較距離
            if nearest_priority is None or priority < nearest_priority:
                nearest_priority = priority
                nearest_target = target

        return nearest_target
