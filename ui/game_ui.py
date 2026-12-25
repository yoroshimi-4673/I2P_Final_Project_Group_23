from localization import get_language, localized_font, translate
from mechanisms.chapter4.echo_branch import collected as echo_collected
from pathlib import Path
from math import cos, tau
from functools import cached_property
from game_states import SPACE

from mechanisms.chapter3.counting_game import HINTS
from mechanisms.chapter4.memory_doors import MEMORIES
from story.chapter4_story import RUN_PENDING
from mechanisms.chapter4.day_cycle import ACTIVITIES, WARD, ward_target_available
from mechanisms.chapter4.lab_investigation import CROSSROADS, INVESTIGATIONS, LAB_SPACE, PALM, lab_target_available
from mechanisms.chapter4.zero_investigation import ZERO_SPACE
from ui.time_link_ui import TimeLinkUI
from ui.choice_renderer import draw_story_choices
from ui.frame_renderer import FrameRenderer
from ui.story_dialogue_box import StoryDialogueBox
from ui.terminal_panel import TerminalPanel
from managers.ending_manager import ENDINGS

from mechanisms.chapter3.chapter3_mechanisms import OBJECT_ROOMS, ROOMS

from controllers.developer_controller import DEV_PRESETS
from controllers.frame_sequence import BRIDGE_BACKGROUND

from mechanisms.chapter2_time import pot_asset, curtain_blocks
import pygame
from managers.interaction_target_manager import court_revealed, filter_available, filter_revealed, corner_available, corner_revealed, pixel_revealed


# Only the lab slip is baked into its background. Cover it after pickup.
ECHO_COVERS = {
    "E4_LAB": ("e4_chute", [(599, 135, 33, 26, 584, 14),
                            (604, 161, 31, 38, 575, 28),
                            (586, 199, 63, 27, 541, 44)]),
}

MEMORY_SCENE_ROOMS = {MEMORIES[key][1]: room for key, room in
                      (("T-3", "T3"), ("T+0", "T0"), ("T+7", "T7"))}
MEMORY_SCENE_ROOMS.update({
    "scene_20_a": "D1",
    "scene_21_a_link": "CH2_CORRIDOR",
    "scene_21_a_echo_birthday": "T3",
    "scene_21_a_echo_hospital": "T0",
    "scene_21_a_echo_page": "T7",
    "scene_22_a": "C4_LAB",
    "good_end_01": "C4_WARD",
})


D2_POWER_FRAMES = tuple(
    f"assets/素材庫/第三章/物件/水車旋轉/機房背景序列/D2_power_{i:02}.png"
    for i in range(24)
)


class GameUI:
    """負責一般遊戲介面的繪製，不處理核心遊戲規則。"""

    def __init__(self, ui_layout, levels, objects):
        self.ui_layout = ui_layout
        self.levels = levels
        self.objects = objects

        self.project_root = (
            Path(__file__).resolve().parent.parent
        )  # 取得專案根目錄供圖片路徑使用

        self._missing_shared_assets = set()
        self.image_cache = {}  # 快取已載入圖片避免每幀重讀
        self.d2_phase = None
        self.visible_offset_markers = {}
        self.space_hud_frames = FrameRenderer()  # 快取探索介面外框的縮放結果

        self.base_width = ui_layout["base_resolution"]["width"]
        self.base_height = ui_layout["base_resolution"]["height"]

        self.font_title = localized_font(
            "microsoftjhenghei",
            40
        )

        self.font_large = localized_font(
            "microsoftjhenghei",
            28
        )

        self.font_ui = localized_font(
            "microsoftjhenghei",
            20
        )

        self.font_small = localized_font(
            "microsoftjhenghei",
            16
        )


    # ========================================================
    # 通用工具
    # ========================================================

    def scale_x(self, screen, value):
        """依照目前視窗寬度縮放X座標。"""

        screen_width = screen.get_width()

        return int(
            value * screen_width / self.base_width
        )


    def scale_y(self, screen, value):
        """依照目前視窗高度縮放Y座標。"""

        screen_height = screen.get_height()

        return int(
            value * screen_height / self.base_height
        )


    def scale_rect(self, screen, layout_data):
        """將ui_layout資料轉成目前視窗使用的Rect。"""

        position = self.base_to_viewport((layout_data["x"], layout_data["y"]), screen)
        size = self.base_to_viewport((layout_data["width"], layout_data["height"]), screen)
        return pygame.Rect(position, size)

    def load_image(
        self,
        asset_path
    ):
        """載入圖片並快取原始Surface。"""

        if not asset_path:
            return None

        if asset_path in self.image_cache:
            return self._display_image(asset_path, self.image_cache[asset_path])

        full_path = (
            self.project_root
            / asset_path
        )

        if not full_path.exists():
            print(
                f"[GameUI] 找不到圖片：{full_path}"
            )
            self.image_cache[asset_path] = None
            return None

        try:
            image = pygame.image.load(
                str(full_path)
            ).convert_alpha()
        except (pygame.error, OSError) as error:
            print(f"[GameUI] 圖片載入失敗：{full_path} ({error})")
            self.image_cache[asset_path] = None
            return None

        self.image_cache[
            asset_path
        ] = image

        return self._display_image(asset_path, image)

    def _display_image(self, path, image):
        if image is None or get_language() != "en":
            return image
        from ui.english_art import reading_copy
        key = ("en", path)
        if key not in self.image_cache:
            self.image_cache[key] = reading_copy(path, image)
        return self.image_cache[key]

    def remove_near_white_background(self, image, threshold=245):
        """複製圖片並只清除近白色像素的透明度。"""
        processed = image.copy()
        width, height = processed.get_size()
        for y in range(height):
            for x in range(width):
                red, green, blue, alpha = processed.get_at((x, y))
                if alpha and min(red, green, blue) >= threshold:
                    processed.set_at((x, y), (red, green, blue, 0))
        return processed

    def load_asset_without_white_background(self, asset_path, threshold=245):
        key = ("remove_white_background", asset_path, threshold)
        if key not in self.image_cache:
            image = self.load_image(asset_path)
            self.image_cache[key] = (
                self.remove_near_white_background(image, threshold) if image is not None else None
            )
        return self.image_cache[key]


    def get_item_display_value(self, item_id, key, game=None, default=None):
        item_data = self.objects.get(item_id, {})
        state_event = item_data.get("state_event")
        value = item_data.get(key, default)
        if game is not None and state_event and game.has_event(state_event):
            return item_data.get(f"completed_{key}", value)
        return value

    def draw_item_asset(self, screen, item_id, rect, padding=4, asset_key="ui_asset", game=None, *, detail=False):
        """共用道具圖片繪製並保留原始比例。"""

        # 依指定欄位共用正反面圖片快取
        asset_path = self.get_item_display_value(item_id, asset_key, game)
        if not asset_path:
            return False

        image = self.load_image(asset_path)  # 沿用既有圖片快取避免重讀
        target = pygame.Rect(rect).inflate(-2 * padding, -2 * padding)
        if image is None or target.width <= 0 or target.height <= 0:
            return False

        crop = self.get_item_display_value(item_id, f"{asset_key}_crop", game)
        if crop:
            source = image.get_rect().clip(pygame.Rect(crop))
            if not source.width or not source.height:
                return False
            image = image.subsurface(source)  # 擷取手掌圖示以保留原始素材
        ratio = min(target.width / image.get_width(), target.height / image.get_height())
        size = (
            max(1, min(target.width, round(image.get_width() * ratio))),
            max(1, min(target.height, round(image.get_height() * ratio)))
        )
        scaled = pygame.transform.scale(image, size)  # 使用最近鄰縮放保留像素邊緣
        fitted = scaled.get_rect(center=target.center)
        screen.blit(scaled, fitted)
        if detail and self.objects.get(item_id, {}).get("reply_marks"):
            TimeLinkUI.draw_marks(screen, fitted, (.43, .48), dotted=True)
            if note := self.objects[item_id].get("reply_note"):
                label = self.font_small.render(note, True, (70, 39, 23))
                label = self.scale_image_to_fit(label, pygame.Rect(0, 0, fitted.width // 2, fitted.height // 6))
                screen.blit(label, label.get_rect(center=(fitted.centerx, fitted.y + round(fitted.height * .67))))
        return True


    def get_fitted_image_rect(self, image, rect):
        width, height = image.get_size()
        scale = min(rect.width / width, rect.height / height)
        fitted = pygame.Rect(0, 0, max(1, round(width * scale)), max(1, round(height * scale)))
        fitted.center = rect.center
        return fitted


    def scale_image_to_fit(
        self,
        image,
        rect
    ):
        """保持原始比例縮放至指定區域。"""

        image_width = image.get_width()
        image_height = image.get_height()

        if (
            image_width <= 0
            or image_height <= 0
        ):
            return image

        return pygame.transform.smoothscale(image, self.get_fitted_image_rect(image, rect).size)


    def draw_asset(
        self,
        screen,
        asset_path,
        rect,
        *,
        remove_white_background=False,
        white_background_threshold=245,
        opacity=255,
        flip_x=False,
    ):
        """保持比例將素材畫進指定區域。"""

        image = (
            self.load_asset_without_white_background(asset_path, white_background_threshold)
            if remove_white_background
            else self.load_image(asset_path)
        )

        if image is None:
            return False

        scaled_image = (
            self.scale_image_to_fit(
                image,
                rect
            )
        )

        if flip_x:
            scaled_image = pygame.transform.flip(scaled_image, True, False)
        if opacity != 255:
            scaled_image.set_alpha(opacity)  # 只調整縮放副本的不透明度
        image_rect = scaled_image.get_rect(
            center=rect.center
        )

        screen.blit(
            scaled_image,
            image_rect
        )

        return True

    def _get_trimmed_image(self, asset_path):
        """載入圖片並裁除周圍透明留白，讓框線貼齊 Rect 邊緣。"""
        key = ("trimmed", asset_path)
        if key not in self.image_cache:
            img = self.load_image(asset_path)
            if img is None:
                self.image_cache[key] = None
            else:
                bounds = img.get_bounding_rect()
                self.image_cache[key] = img.subsurface(bounds).copy() if bounds.width > 0 and bounds.height > 0 else img
        return self.image_cache[key]

    def draw_console_frame(
        self,
        screen,
        rect,
        asset_path="assets/素材庫/UI/UI框/控制台框.png",
        corner_ratio=0.25,
        draw_center=True,
        max_border=18
    ):
        """以九宮格方式繪製控制台框，限制邊框最大厚度並保持四角不變形。"""
        img = self._get_trimmed_image(asset_path)
        if img is None or rect.width <= 0 or rect.height <= 0:
            return False

        sw, sh = img.get_size()
        src_b = max(1, int(min(sw, sh) * corner_ratio))
        dst_b = max(1, min(src_b, max_border, rect.width // 2, rect.height // 2))

        src_mid_w = max(1, sw - src_b * 2)
        src_mid_h = max(1, sh - src_b * 2)
        dst_mid_w = max(0, rect.width - dst_b * 2)
        dst_mid_h = max(0, rect.height - dst_b * 2)

        x0, x1, x2 = rect.x, rect.x + dst_b, rect.right - dst_b
        y0, y1, y2 = rect.y, rect.y + dst_b, rect.bottom - dst_b
        sx1, sx2 = sw - src_b, sw
        sy1, sy2 = sh - src_b, sh

        # 四角（1:1 等比例縮放，不變形）
        for src_r, dst_pos in (
            ((0, 0, src_b, src_b), (x0, y0)),
            ((sx1, 0, src_b, src_b), (x2, y0)),
            ((0, sy1, src_b, src_b), (x0, y2)),
            ((sx1, sy1, src_b, src_b), (x2, y2)),
        ):
            screen.blit(pygame.transform.smoothscale(img.subsurface(src_r), (dst_b, dst_b)), dst_pos)

        # 上下邊
        if dst_mid_w > 0:
            screen.blit(pygame.transform.smoothscale(img.subsurface((src_b, 0, src_mid_w, src_b)), (dst_mid_w, dst_b)), (x1, y0))
            screen.blit(pygame.transform.smoothscale(img.subsurface((src_b, sy1, src_mid_w, src_b)), (dst_mid_w, dst_b)), (x1, y2))

        # 左右邊
        if dst_mid_h > 0:
            screen.blit(pygame.transform.smoothscale(img.subsurface((0, src_b, src_b, src_mid_h)), (dst_b, dst_mid_h)), (x0, y1))
            screen.blit(pygame.transform.smoothscale(img.subsurface((sx1, src_b, src_b, src_mid_h)), (dst_b, dst_mid_h)), (x2, y1))

        # 中央底色
        if draw_center and dst_mid_w > 0 and dst_mid_h > 0:
            screen.blit(pygame.transform.smoothscale(img.subsurface((src_b, src_b, src_mid_w, src_mid_h)), (dst_mid_w, dst_mid_h)), (x1, y1))

        return True


    def _get_shared_ui_asset(self, asset_id, state, fallback_state, opacity):
        group, name = asset_id.split(".", 1)
        entry = self.ui_layout.get("shared_ui_assets", {}).get(group, {}).get(name, {})
        if isinstance(entry, str):
            return entry, opacity

        # 優先採用正式狀態圖再降低透明度
        path = entry.get(state)
        if path and self.load_image(path) is not None:
            return path, 255
        fallback_path = entry.get(fallback_state)
        if fallback_path and fallback_path != path:
            return fallback_path, opacity
        if not path and (asset_id, state) not in self._missing_shared_assets:
            print(f"[GameUI] 找不到共用素材設定：{asset_id} ({state})")
            self._missing_shared_assets.add((asset_id, state))
        return None, opacity

    def draw_shared_ui_asset(
        self, screen, asset_id, rect, *, state="normal", fallback_state="normal", opacity=255
    ):
        """依共用識別名稱繪製素材，並回報是否成功。"""
        path, alpha = self._get_shared_ui_asset(asset_id, state, fallback_state, opacity)
        return self.draw_asset(screen, path, rect, opacity=alpha)

    def _draw_layered_button(
        self,
        screen,
        label,
        rect,
        icon_path=None,
        hovered=False,
        font=None,
        text_color=(238, 245, 242),
        frame_path="assets/素材庫/UI/UI框/按鍵框.png",
        fallback_icon_type=None,
    ):
        """使用按鍵框底圖 + 獨立UI圖示 + 清晰渲染文字的疊圖按鈕。"""
        frame_img = self._get_trimmed_image(frame_path)
        if frame_img is not None:
            scaled_frame = pygame.transform.smoothscale(frame_img, rect.size)
            screen.blit(scaled_frame, rect.topleft)
            if hovered:
                hl = pygame.Surface(rect.size, pygame.SRCALPHA)
                hl.fill((140, 225, 195, 28))
                screen.blit(hl, rect.topleft)
        else:
            bg = (34, 54, 52) if hovered else (24, 38, 38)
            border = (135, 215, 185) if hovered else (75, 105, 102)
            pygame.draw.rect(screen, bg, rect, border_radius=4)
            pygame.draw.rect(screen, border, rect, width=1, border_radius=4)

        use_font = font if font is not None else self.font_small
        txt_surf = use_font.render(label, True, text_color)

        icon_surf = None
        if icon_path:
            raw_icon = self._get_trimmed_image(icon_path)
            if raw_icon is not None:
                max_icon_h = max(16, int(rect.height * 0.56))
                max_icon_w = max(16, int(rect.height * 0.62))
                iw, ih = raw_icon.get_size()
                scale = min(max_icon_w / max(1, iw), max_icon_h / max(1, ih))
                icon_surf = pygame.transform.smoothscale(
                    raw_icon, (max(1, int(iw * scale)), max(1, int(ih * scale)))
                )

        gap = 8 if (icon_surf is not None or fallback_icon_type) else 0
        icon_w = icon_surf.get_width() if icon_surf is not None else (18 if fallback_icon_type else 0)
        text_bounds = pygame.Rect(0, 0, max(1, rect.width - 12 - icon_w - gap), max(1, rect.height - 8))
        if txt_surf.get_width() > text_bounds.width or txt_surf.get_height() > text_bounds.height:
            txt_surf = self.scale_image_to_fit(txt_surf, text_bounds)
        total_w = icon_w + gap + txt_surf.get_width()
        start_x = rect.centerx - total_w // 2

        if icon_surf is not None:
            screen.blit(icon_surf, (start_x, rect.centery - icon_surf.get_height() // 2))
            start_x += icon_w + gap
        elif fallback_icon_type:
            icon_box = pygame.Rect(start_x, rect.centery - 9, 18, 18)
            self._draw_menu_icon(screen, fallback_icon_type, icon_box, text_color)
            start_x += icon_w + gap

        screen.blit(txt_surf, (start_x, rect.centery - txt_surf.get_height() // 2))

    def _draw_framed_hud_button(self, screen, text, rect, *, icon=None, enabled=True, hovered=False):
        """在正式按鍵框內放置動態標籤。"""
        state = "normal" if enabled else "disabled"
        path, opacity = self._get_shared_ui_asset("frames.button", state, "normal", 255 if enabled else 145)
        frame = self.load_image(path)
        if frame is None or not self.draw_asset(screen, path, rect, opacity=opacity):
            return False

        # 文字與圖示均限制在等比例外框內
        inner = self.get_fitted_image_rect(frame, rect).inflate(-14, -10)
        if icon and inner.width >= 31:
            icon_rect = pygame.Rect(inner.x, inner.centery - 7, 14, 14)
            if self.draw_shared_ui_asset(screen, icon, icon_rect):
                inner.left += 17
                inner.width -= 17
        color = (255, 255, 255) if hovered and enabled else (215, 248, 232)
        label = self.font_small.render(text, True, color if enabled else (160, 175, 172))
        if label.get_width() > inner.width or label.get_height() > inner.height:
            label = self.scale_image_to_fit(label, inner)
        screen.blit(label, label.get_rect(center=inner.center))
        return True

    def draw_decoration(self, screen, decoration, rect):
        """沿用圖片快取繪製單格靜態角色或裝飾。"""

        asset = decoration.get("asset")
        grid = decoration.get("sprite_sheet")
        if not grid:
            return self.draw_asset(screen, asset, rect)
        frame, bounds = self.decoration_frame_bounds(decoration, rect)
        if frame is None:
            return False
        screen.blit(pygame.transform.scale(frame, bounds.size), bounds)
        return True

    def decoration_frame_bounds(self, decoration, rect):
        """繪製與碰撞共用整格圖片的置中範圍，保留透明邊緣。"""
        asset = decoration["asset"]
        grid = decoration["sprite_sheet"]
        sheet = self.load_image(asset)
        if sheet is None or rect.width <= 0 or rect.height <= 0:
            return None, None
        columns, rows = grid.get("columns", 4), grid.get("rows", 3)
        column, row = grid.get("column", 0), grid.get("row", 0)
        if (columns <= 0 or rows <= 0 or not 0 <= column < columns
                or not 0 <= row < rows or sheet.get_width() % columns
                or sheet.get_height() % rows):
            return None, None
        width, height = sheet.get_width() // columns, sheet.get_height() // rows
        if width <= 0 or height <= 0:
            return None, None
        key = ("decoration_frame", asset, columns, rows, column, row)
        if key not in self.image_cache:
            # 只快取指定單格，不播放角色移動動畫
            self.image_cache[key] = sheet.subsurface(
                pygame.Rect(column * width, row * height, width, height)
            ).copy()
        frame = self.image_cache[key]
        ratio = min(rect.width / width, rect.height / height)
        size = (max(1, round(width * ratio)), max(1, round(height * ratio)))
        bounds = pygame.Rect((0, 0), size)
        bounds.center = rect.center
        return frame, bounds


    def draw_background_asset(
        self,
        screen,
        asset_path
    ):
        """將背景圖片完整鋪滿目前畫面。"""

        image = self.load_image(
            asset_path
        )

        if image is None:
            return False

        scaled_image = (
            pygame.transform.smoothscale(
                image,
                screen.get_size()
            )
        )

        screen.blit(
            scaled_image,
            (0, 0)
        )

        return True


    def draw_debug_collision(
        self,
        screen,
        walkable_polygon,
        collision_rects,
        collision_polygons=None,
    ):
        """顯示Polygon與家具Rect供校正碰撞。"""

        if len(walkable_polygon) >= 3:
            pygame.draw.polygon(
                screen,
                (255, 220, 0),
                walkable_polygon,
                width=3
            )

            for index, point in enumerate(
                walkable_polygon
            ):
                pygame.draw.circle(
                    screen,
                    (255, 220, 0),
                    point,
                    5
                )

                label = self.font_small.render(
                    str(index),
                    True,
                    (255, 245, 150)
                )

                screen.blit(
                    label,
                    (
                        point[0] + 7,
                        point[1] - 8
                    )
                )

        for obstacle in (collision_polygons or {}).values():
            pygame.draw.polygon(screen, (255, 70, 70), obstacle.points, width=2)

        for zone_id, rect in (
            collision_rects.items()
        ):
            pygame.draw.rect(
                screen,
                (255, 70, 70),
                rect,
                width=2
            )

            label = self.font_small.render(
                zone_id,
                True,
                (255, 120, 120)
            )

            screen.blit(
                label,
                (rect.x + 3, rect.y + 3)
            )


    # ========================================================
    # Button
    # ========================================================

    def _draw_9slice_button(self, screen, img, rect, opacity=255):
        """以九宮格縮放繪製按鍵框，保持四角螺絲與斜切角不變形。"""
        trimmed = img.get_bounding_rect()
        if trimmed.width > 0 and trimmed.height > 0:
            img = img.subsurface(trimmed)

        iw, ih = img.get_size()
        # 依按鈕高度等比例計算目標角落大小，避免被寬按鈕拉扁
        sb = max(12, min(int(ih * 0.36), iw // 3))
        db = max(8, min(int(rect.height * 0.36), rect.width // 3))
        x0, y0, w, h = rect.x, rect.y, rect.width, rect.height
        cw, ch = w - 2 * db, h - 2 * db
        scw, sch = iw - 2 * sb, ih - 2 * sb

        panel = pygame.Surface((w, h), pygame.SRCALPHA)

        # 四角（含斜切角與銅色螺絲，保持正比不變形）
        panel.blit(pygame.transform.smoothscale(img.subsurface((0, 0, sb, sb)), (db, db)), (0, 0))
        panel.blit(pygame.transform.smoothscale(img.subsurface((iw - sb, 0, sb, sb)), (db, db)), (w - db, 0))
        panel.blit(pygame.transform.smoothscale(img.subsurface((0, ih - sb, sb, sb)), (db, db)), (0, h - db))
        panel.blit(pygame.transform.smoothscale(img.subsurface((iw - sb, ih - sb, sb, sb)), (db, db)), (w - db, h - db))

        # 上下邊與左右邊（只拉伸平滑金屬邊段）
        if cw > 0:
            panel.blit(pygame.transform.smoothscale(img.subsurface((sb, 0, scw, sb)), (cw, db)), (db, 0))
            panel.blit(pygame.transform.smoothscale(img.subsurface((sb, ih - sb, scw, sb)), (cw, db)), (db, h - db))
        if ch > 0:
            panel.blit(pygame.transform.smoothscale(img.subsurface((0, sb, sb, sch)), (db, ch)), (0, db))
            panel.blit(pygame.transform.smoothscale(img.subsurface((iw - sb, sb, sb, sch)), (db, ch)), (w - db, db))

        # 中央深綠拉絲底面
        if cw > 0 and ch > 0:
            panel.blit(pygame.transform.smoothscale(img.subsurface((sb, sb, scw, sch)), (cw, ch)), (db, db))

        if opacity != 255:
            panel.set_alpha(opacity)
        screen.blit(panel, (x0, y0))

    def draw_button(
        self,
        screen,
        text,
        rect,
        hovered=False,
        enabled=True,
        bg_color=(50, 100, 150)
    ):
        """繪製通用按鈕（優先使用按鍵框.png 九宮格縮放）。"""

        frame_img = self.load_image("assets/素材庫/UI/UI框/按鍵框.png")
        if frame_img is not None:
            self._draw_9slice_button(screen, frame_img, rect, opacity=255 if enabled else 145)

            if enabled and hovered:
                pygame.draw.rect(screen, (240, 210, 120), rect, width=2, border_radius=6)

            text_color = (
                (145, 155, 152) if not enabled
                else (255, 245, 210) if hovered
                else (235, 242, 238)
            )
        else:
            if not enabled:
                color = (65, 65, 70)
                text_color = (135, 135, 140)
            else:
                if hovered:
                    color = (
                        min(bg_color[0] + 30, 255),
                        min(bg_color[1] + 30, 255),
                        min(bg_color[2] + 30, 255)
                    )
                else:
                    color = bg_color
                text_color = (255, 255, 255)

            pygame.draw.rect(screen, color, rect, border_radius=8)
            pygame.draw.rect(screen, (220, 220, 225), rect, width=2, border_radius=8)

        text_surface = self.font_ui.render(text, True, text_color)
        inner = rect.inflate(-18, -8)
        if inner.width > 0 and inner.height > 0 and (
            text_surface.get_width() > inner.width or text_surface.get_height() > inner.height
        ):
            text_surface = self.scale_image_to_fit(text_surface, inner)

        screen.blit(text_surface, text_surface.get_rect(center=rect.center))


    # ========================================================
    # Placeholder
    # ========================================================

    def draw_placeholder_rect(
        self,
        screen,
        rect,
        label,
        color=(75, 80, 95),
        *,
        fit_label=False,
    ):
        """繪製尚未有正式美術素材的Placeholder。"""

        pygame.draw.rect(
            screen,
            color,
            rect,
            border_radius=8
        )

        pygame.draw.rect(
            screen,
            (180, 185, 200),
            rect,
            width=2,
            border_radius=8
        )

        label_surface = self.font_small.render(
            label,
            True,
            (235, 235, 240)
        )
        if fit_label and label_surface.get_width() > rect.width - 6:
            label_surface = self.scale_image_to_fit(label_surface, rect.inflate(-6, -4))

        screen.blit(
            label_surface,
            label_surface.get_rect(
                center=rect.center
            )
        )


    # ========================================================
    # Main Menu
    # ========================================================

    def draw_success_end(self, screen, mouse_pos):
        """繪製第二章暫時結束資訊並回傳按鈕範圍。"""
        screen.fill((25, 25, 32))
        center_x, center_y = screen.get_rect().center
        title = self.font_title.render("To be continued", True, (245, 245, 245))
        summary = self.font_ui.render("Chapter 2 已完成。", True, (230, 230, 235))
        screen.blit(title, title.get_rect(center=(center_x, center_y - 100)))
        screen.blit(summary, summary.get_rect(center=(center_x, center_y - 20)))

        buttons = {
            "settings": pygame.Rect(center_x - 175, center_y + 100, 150, 42),
            "menu": pygame.Rect(center_x + 25, center_y + 100, 150, 42),
        }
        for action, label in (("settings", "設定"), ("menu", "回到主畫面")):
            rect = buttons[action]
            self.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))
        return buttons

    def draw_chapter3_cinematic(self, screen, scene, flicker_elapsed=None):
        root = "assets/素材庫/第三章/過場動畫/"
        screen.fill((12, 18, 25))
        is_front_room = scene.startswith("scene_17")
        image = "Scene17_網站前室.jpg" if is_front_room or scene == "scene_19_b" else "Scene18_網站病房.jpg"
        duration, period, minimum = self.CHAPTER3_FLICKER
        opacity = 255
        if is_front_room and flicker_elapsed is not None and flicker_elapsed < duration:
            # 以原前室圖整張閃爍並保留快取
            opacity = round(minimum + (255 - minimum) * (1 + cos(tau * flicker_elapsed / period)) / 2)
        self.draw_asset(screen, root + image, screen.get_rect(), opacity=opacity)

    CHAPTER3_FLICKER = (1.2, 0.24, 55)

    @cached_property
    def story_dialogue_box(self):
        return StoryDialogueBox(self)

    def draw_chapter3_choices(self, screen, mouse_pos, controller, *, area=None, pressed=False):
        return draw_story_choices(screen, controller, self.story_dialogue_box, mouse_pos,
                                  area=area, pressed=pressed, chapter3=True)

    def draw_chapter3_final_status(self, screen, remaining, status=None):
        label = translate(f"坍縮 {remaining:g}")
        if status:
            label += f"    {translate(status)}"
        text = self.font_small.render(label, True, (238, 225, 190))
        panel = text.get_rect(center=(screen.get_width() // 2, 70)).inflate(24, 12)
        pygame.draw.rect(screen, (18, 29, 34), panel, border_radius=4)
        screen.blit(text, text.get_rect(center=panel.center))

    def draw_memory_doors(self, screen, mouse_pos, doors, scene):
        screen.fill((12, 18, 24))
        pending = scene == RUN_PENDING
        background_asset = "assets/素材庫/第四章/地圖/water.jpg"
        image = None if pending else self.load_image(background_asset)
        background = self.get_fitted_image_rect(image, screen.get_rect()) if image is not None else None
        if background is not None:
            self.draw_asset(screen, background_asset, background)
        title = self.font_large.render("追上回音——待續" if pending else "未完成的記憶", True, (240, 245, 245))
        title_y = background.top + round(background.height * 0.085) if background else self.scale_y(screen, 126)
        screen.blit(title, title.get_rect(center=(screen.get_width() // 2, title_y)))
        buttons = {}
        if not pending:
            door_lefts = (242, 571, 901)
            for index, (key, (label, _)) in enumerate(MEMORIES.items()):
                if background is not None:
                    # 門框座標隨底圖等比例換算
                    left = door_lefts[index]
                    rect = pygame.Rect(
                        background.x + round(left * background.width / 1280),
                        background.y + round(125 * background.height / 720),
                        round(140 * background.width / 1280),
                        round(225 * background.height / 720),
                    )
                    if rect.collidepoint(mouse_pos):
                        pygame.draw.rect(screen, (217, 246, 237), rect, width=1)
                    caption = self.font_ui.render(f"{key}｜{label}", True, (240, 245, 245))
                    caption_rect = caption.get_rect(midtop=(rect.centerx, rect.bottom + 5))
                    screen.blit(caption, caption_rect)
                    status_top = caption_rect.bottom + 2
                else:
                    rect = self.scale_rect(screen, {"x": 76 + index * 220, "y": 203, "width": 208, "height": 151})
                    self.draw_button(screen, f"{key}｜{label}", rect, rect.collidepoint(mouse_pos))
                    status_top = rect.bottom - rect.height // 4
                watched = doors.is_viewed(key)
                status = self.font_small.render(
                    "已完整觀看" if watched else "尚未完整觀看",
                    True,
                    (125, 240, 165) if watched else (255, 105, 105),
                )
                screen.blit(status, status.get_rect(midtop=(rect.centerx, status_top)))
                buttons[key] = rect
        rect = self.scale_rect(screen, {"x": 300, "y": 423, "width": 200, "height": 52})
        enabled = pending or doors.can_continue()
        self.draw_button(screen, "返回主選單" if pending else "繼續", rect,
                         rect.collidepoint(mouse_pos), enabled=enabled)
        # 停用的繼續按鈕不加入點擊區域
        if enabled:
            buttons["menu" if pending else "continue"] = rect
        return buttons

    def draw_counting_game(self, screen, mouse_pos, counting):
        self.draw_chapter3_cinematic(screen, "scene_18")

        def area(x, y, w, h):
            return self.scale_rect(screen, dict(x=x, y=y, width=w, height=h))

        def write(label, font, rect, color=(240, 245, 240)):
            text = font.render(label, True, color)
            if text.get_width() > rect.width or text.get_height() > rect.height:
                text = self.scale_image_to_fit(text, rect)
            screen.blit(text, text.get_rect(center=rect.center))

        panel = area(40, 239, 720, 321)
        pygame.draw.rect(screen, (18, 29, 34), panel, border_radius=6)
        waiting = counting.phase == "waiting"
        failed = counting.phase == "failed"
        speaker = {
            "waiting": "輪到黎琛", "player": "黎琛正在報數", "nian": "黎念正在報數",
            "failed": "黎念先數到了一百", "final": "報數完成",
        }[counting.phase]
        write("目前數字", self.font_small, area(90, 252, 230, 25))
        write(str(counting.number), self.font_title, area(90, 278, 230, 57))
        write(speaker, self.font_large, area(340, 256, 370, 36))
        write(f"坍縮剩餘　{counting.remaining}", self.font_ui, area(340, 299, 370, 30),
              (240, 212, 155))

        if failed:
            rect = area(280, 406, 240, 48)
            self.draw_button(screen, "回到分支點重試", rect, rect.collidepoint(mouse_pos))
            return {"retry": rect}

        buttons = {}
        for amount in (1, 2, 3):
            rect = area(60 + (amount - 1) * 230, 352, 220, 76)
            enabled = counting.can_submit(amount)
            hovered = enabled and rect.collidepoint(mouse_pos)
            fill = (48, 88, 83) if hovered else (35, 64, 62) if enabled else (34, 40, 44)
            pygame.draw.rect(screen, fill, rect, border_radius=5)
            label_color = (240, 245, 240) if enabled else (159, 176, 177)
            write(f"數 {amount} 個", self.font_ui, area(65 + (amount - 1) * 230, 359, 210, 27),
                  label_color)
            numbers = counting.upcoming[:amount]
            preview = "、".join(map(str, numbers)) if len(numbers) == amount else "—"
            write(preview, self.font_small, area(65 + (amount - 1) * 230, 391, 210, 27), label_color)
            if enabled:
                buttons[amount] = rect

        hint = (HINTS[counting.hints - 1] if counting.hints else
                "每回合數一至三個，跳過含 7 的數字。")
        write(hint, self.font_small, area(60, 441, 680, 40), (240, 212, 155))
        rect = area(328, 494, 144, 44)
        if waiting and counting.hints < len(HINTS):
            self.draw_button(screen, "提示", rect, rect.collidepoint(mouse_pos))
            buttons["hint"] = rect
        elif not waiting:
            write("報數播放中", self.font_small, rect, (159, 176, 177))
        return buttons

    def draw_bad_end(self, screen, mouse_pos, ending, from_codex):
        self.draw_chapter3_cinematic(screen, "scene_18_c")
        screen.fill((85, 85, 85), special_flags=pygame.BLEND_RGB_MULT)
        art = self.load_image(ending["art"])
        cx, cy = screen.get_rect().center
        panel = pygame.Rect(0, 0, 720, 360)
        panel.center = cx, cy
        if art:
            # 網站圖下半部已有舊按鈕，沿用門、外框及空白紋理，文字和操作另排。
            for y, height, offset, target in ((0, 100, 0, 82), (124, 18, 82, 260), (308, 22, 342, 18)):
                row = art.subsurface((0, y, art.get_width(), height))
                screen.blit(pygame.transform.smoothscale(row, (panel.width, target)), (panel.x, panel.y + offset))
        else:
            pygame.draw.rect(screen, (24, 36, 41), panel)
        title = f"{ending['tag']}《{ending['title']}》"
        for label, size, y, color in (
            (title, 32, -65, (172, 245, 219)),
            (ending["description"], 21, -8, (242, 248, 248)),
            (ending["hint"], 17, 37, (183, 207, 211)),
        ):
            text = self.story_dialogue_box.font(size).render(label, True, color)
            screen.blit(text, text.get_rect(center=(cx, cy + y)))
        actions = [("menu", "返回圖鑑")] if from_codex else [
            ("retry", "回到分支點"), ("archive", "結局圖鑑"), ("menu", "返回主選單")]
        buttons = {}
        for i, (key, label) in enumerate(actions):
            rect = pygame.Rect(0, 0, 160, 46)
            rect.center = (cx + (2 * i - len(actions) + 1) * 90, cy + 108)
            self.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))
            buttons[key] = rect
        return buttons

    def draw_good_end_01(self, screen, mouse_pos, ending_id="tomorrow", *, from_codex=False, allow_save=True):
        screen.fill((12, 18, 24))
        ending = ENDINGS[ending_id]
        if ending_id == "bad_end_01":
            return self.draw_bad_end(screen, mouse_pos, ending, from_codex)
        if ending.get("art"):
            self.draw_background_asset(screen, ending["art"])
            shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            shade.fill((9, 14, 21, 170))
            screen.blit(shade, (0, 0))
        cx, cy = screen.get_rect().center
        if ending_id == "water_world":
            from ui.dialogue_ui import wrap_text
            scale = screen.get_width() / 800
            font = self.story_dialogue_box.font
            body = font(round(21 * scale))
            lines = wrap_text(ending["description"], body, round(530 * scale))
            for y, title, style in [(-116, ending["tag"], body), (-59, ending["title"], font(round(44 * scale)))] + [
                    (12 + 32 * i, line, body) for i, line in enumerate(lines)]:
                text = style.render(title, True, (245, 249, 242))
                screen.blit(text, text.get_rect(center=(cx, cy + round(y * scale))))
            actions = [("menu", "返回圖鑑" if from_codex else "返回主選單")]
            if not from_codex:
                if allow_save:
                    actions.insert(0, ("save", "另行存檔"))
                actions.insert(0, ("archive", "結局圖鑑"))
            buttons = {}
            for i, (key, label) in enumerate(actions):
                left = 400 - len(actions) * 96 + 192 * i + 6
                rect = self.scale_rect(screen, dict(x=left, y=450, width=180, height=46))
                self.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))
                buttons[key] = rect
            return buttons
        for y, label, font in ((cy - 82, ending["tag"], self.font_ui),
                               (cy - 42, ending["title"], self.font_title),
                               (cy + 24, ending["description"], self.font_ui)):
            text = font.render(label, True, (240, 245, 245))
            if text.get_width() > screen.get_width() - 60:
                text = self.scale_image_to_fit(text, pygame.Rect(0, 0, screen.get_width()-60, 68))
            screen.blit(text, text.get_rect(center=(cx, y)))
        buttons = {"menu": pygame.Rect(cx - 100, cy + 85, 200, 42),
                   "settings": self.get_settings_button_rect(screen)}
        self.draw_button(screen, "返回圖鑑" if from_codex else "返回主選單",
                         buttons["menu"], buttons["menu"].collidepoint(mouse_pos))
        if not from_codex:
            self.draw_settings_button(screen, mouse_pos)
        return buttons

    def draw_day_board(self, screen, mouse_pos, day, error):
        screen.fill((29, 32, 39))
        labels = {"book": "繪本", "meal": "餐盤", "draw": "畫筆"}
        title = "還原一天" if day.linked else "留給昨天的記號"
        text = self.font_large.render(title, True, (240, 240, 242))
        screen.blit(text, text.get_rect(center=(screen.get_width() // 2, self.scale_y(screen, 120))))
        if day.linked:
            # 每一格只顯示已確認的正確圖案
            for index in range(3):
                rect = self.scale_rect(screen, dict(x=187 + index * 147, y=180, width=132, height=55))
                pygame.draw.rect(screen, (68, 74, 83), rect)
                label = labels[day.prefix[index]] if index < len(day.prefix) else "—"
                text = self.font_ui.render(label, True, (240, 240, 242))
                screen.blit(text, text.get_rect(center=rect.center))
            choices = labels
            status = error or "依照今天發生的順序壓印。"
        else:
            choices = {"wax": "蠟筆｜紙上留痕", "wood": "壓花棒｜門框留痕"}
            status = ("記號已留下。" if day.mark_tool else
                      "如果妳忘了昨天，把今天刻在這裡。")
        text = self.font_ui.render(status, True, (240, 240, 242))
        screen.blit(text, text.get_rect(center=(screen.get_width() // 2, self.scale_y(screen, 275))))
        width = 145 if day.linked else 245
        start = (800 - len(choices) * (width + 12) + 12) // 2
        buttons = {}
        for index, (key, label) in enumerate(choices.items()):
            rect = self.scale_rect(screen, dict(x=start + index * (width + 12), y=318, width=width, height=48))
            buttons[key] = rect
            self.draw_button(screen, label, rect, rect.collidepoint(mouse_pos) or day.mark_tool == key)
        if day.can_wait:
            rect = self.scale_rect(screen, dict(x=270, y=435, width=260, height=45))
            buttons["wait"] = rect
            self.draw_button(screen, "坐回椅子，等到隔天", rect, rect.collidepoint(mouse_pos))
        return buttons

    def draw_demo_end(self, screen, mouse_pos, title_alpha, buttons_alpha, ready):
        cx, cy = screen.get_rect().center
        title = self.font_title.render("To be continued", True, (245, 245, 245))
        title.set_alpha(title_alpha)
        screen.blit(title, title.get_rect(center=(cx, cy - self.scale_y(screen, 90))))
        if not buttons_alpha:
            return {}

        layer = pygame.Surface(screen.get_size(), pygame.SRCALPHA) if not ready else screen
        buttons = {}
        actions = (("settings", "設定"), ("codex", "圖鑑"), ("menu", "回主選單"))
        for index, (action, label) in enumerate(actions):
            width = self.scale_x(screen, 200)
            rect = pygame.Rect(cx - width // 2, cy + self.scale_y(screen, -40 + index * 50),
                               width, self.scale_y(screen, 42))
            self.draw_button(layer, label, rect, ready and rect.collidepoint(mouse_pos))
            buttons[action] = rect
        if not ready:
            layer.set_alpha(buttons_alpha)  # 整組按鍵框與標籤一起淡入
            screen.blit(layer, (0, 0))
            return {}
        return buttons

    def draw_chapter2_end(self, screen, mouse_pos, *, allow_save=True, chapter=2, route=None,
                          pending=False, pending_title=None, allow_load=False):
        screen.fill((25, 25, 32))
        cx, cy = screen.get_rect().center
        label = "第二章已完成" if chapter == 2 else f"第三章已完成 · 路線 {route}"
        if pending:
            label = pending_title or f"第四章 · 路線 {route} 待續"
        title = self.font_title.render(label, True, (245, 245, 245))
        screen.blit(title, title.get_rect(center=(cx, cy - 90)))
        actions = [("settings", "設定"), ("menu", "返回主選單")]
        if not pending:
            actions.insert(0, ("continue", "繼續第三章" if chapter == 2 else "繼續第四章"))
        if allow_save:
            actions.insert(1, ("save", "儲存進度"))
        if allow_load:
            actions.insert(-1, ("load", "讀取存檔"))
        buttons = {}
        for index, (action, label) in enumerate(actions):
            rect = pygame.Rect(cx - 100, cy - 40 + index * 50, 200, 42)
            self.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))
            buttons[action] = rect
        return buttons

    def _draw_menu_icon(self, screen, icon_type, rect, color):
        """在尚未放入外部圖示素材時，繪製主選單按鈕內建向量小圖示。"""
        pass

    def _draw_styled_menu_button(
        self,
        screen,
        text,
        rect,
        hovered=False,
        bg_color=(28, 42, 42),
        border_color=(82, 112, 110),
        text_color=(228, 238, 236),
        icon_type=None,
        icon_asset=None,
        enabled=True
    ):
        """繪製深色科幻懸疑風格的主選單按鈕。"""
        if text == "返回":
            self._draw_layered_button(
                screen,
                "返回",
                rect,
                icon_path=None,
                hovered=enabled and hovered,
                font=self.font_ui,
                text_color=(145, 155, 152) if not enabled else (238, 245, 242),
            )
            return

        if not enabled:
            fill = (24, 32, 34)
            border = (56, 72, 72)
            fg = (115, 130, 128)
        elif hovered:
            fill = (
                min(bg_color[0] + 18, 255),
                min(bg_color[1] + 22, 255),
                min(bg_color[2] + 22, 255)
            )
            border = (145, 225, 185)
            fg = (255, 255, 255)
        else:
            fill = bg_color
            border = border_color
            fg = text_color

        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        panel.fill((*fill, 225))
        screen.blit(panel, rect.topleft)
        pygame.draw.rect(screen, border, rect, width=1, border_radius=3)

        font = self.font_small if rect.height <= 34 else self.font_ui
        text_surf = font.render(text, True, fg)

        has_icon = icon_type is not None or icon_asset is not None
        icon_size = 18
        gap = 8 if has_icon else 0
        text_bounds = pygame.Rect(0, 0, max(1, rect.width - 12 - (icon_size + gap if has_icon else 0)),
                                  max(1, rect.height - 6))
        if text_surf.get_width() > text_bounds.width or text_surf.get_height() > text_bounds.height:
            text_surf = self.scale_image_to_fit(text_surf, text_bounds)
        total_w = (icon_size if has_icon else 0) + gap + text_surf.get_width()
        start_x = rect.centerx - total_w // 2

        if has_icon:
            icon_rect = pygame.Rect(start_x, rect.centery - icon_size // 2, icon_size, icon_size)
            if not (icon_asset and self.draw_asset(screen, icon_asset, icon_rect)):
                self._draw_menu_icon(screen, icon_type, icon_rect, fg)
            start_x += icon_size + gap

        screen.blit(text_surf, (start_x, rect.centery - text_surf.get_height() // 2))

    def draw_main_menu(
        self,
        screen,
        mouse_pos,
        sound_enabled=True,
        observation=False,
        developer_mode_enabled=True,
        demo_button_enabled=True,
    ):
        """繪製《數到100》主選單畫面。"""
        screen_width, screen_height = screen.get_size()
        screen.fill((14, 22, 24))

        # 1. 頂部工具列高度
        topbar_h = max(50, self.scale_y(screen, 54))
        content_rect = pygame.Rect(0, topbar_h, screen_width, screen_height - topbar_h)

        # 2. 主視覺背景圖
        bg_image = self.load_image("assets/素材庫/UI/主選單插畫.png")
        if bg_image is not None and content_rect.height > 0:
            iw, ih = bg_image.get_size()
            scale = max(content_rect.width / iw, content_rect.height / ih)
            scaled_w = max(1, int(iw * scale))
            scaled_h = max(1, int(ih * scale))
            scaled_bg = pygame.transform.smoothscale(bg_image, (scaled_w, scaled_h))
            bg_pos = (
                content_rect.centerx - scaled_w // 2,
                content_rect.centery - scaled_h // 2
            )
            screen.blit(scaled_bg, bg_pos)
        else:
            pygame.draw.rect(screen, (18, 28, 30), content_rect)
            glow_x = int(screen_width * 0.72)
            glow_rect = pygame.Rect(glow_x - 70, topbar_h + 40, 140, content_rect.height - 80)
            pygame.draw.rect(screen, (26, 46, 44), glow_rect)
            pygame.draw.rect(screen, (52, 88, 82), glow_rect, width=1)

        # 3. 左側漸層暗幕
        gradient_w = int(screen_width * 0.62)
        if gradient_w > 0 and content_rect.height > 0:
            grad_strip = pygame.Surface((gradient_w, 1), pygame.SRCALPHA)
            for gx in range(gradient_w):
                ratio = 1.0 - (gx / gradient_w)
                alpha = int(215 * (ratio ** 1.35))
                grad_strip.set_at((gx, 0), (10, 16, 18, alpha))
            grad_overlay = pygame.transform.scale(grad_strip, (gradient_w, content_rect.height))
            screen.blit(grad_overlay, content_rect.topleft)

        pygame.draw.rect(screen, (58, 82, 82), content_rect.inflate(-8, -8), width=1)

        # 4. 頂部導覽列
        pygame.draw.rect(screen, (13, 20, 22), (0, 0, screen_width, topbar_h))
        pygame.draw.line(screen, (55, 78, 78), (0, topbar_h - 1), (screen_width, topbar_h - 1), 1)

        logo_box = pygame.Rect(16, (topbar_h - 26) // 2, 26, 26)
        pygame.draw.rect(screen, (28, 44, 44), logo_box, border_radius=3)
        pygame.draw.rect(screen, (88, 130, 125), logo_box, width=1, border_radius=3)
        if not self.draw_asset(screen, "assets/素材庫/UI/UI圖示/主選單_門.png", logo_box.inflate(-4, -4)):
            self._draw_menu_icon(screen, "start", logo_box, (155, 240, 195))

        mini_title = self.font_small.render("數到100", True, (235, 242, 240))
        if observation:
            clock = self.font_ui.render("03:47", True, (235, 242, 240))
            screen.blit(clock, clock.get_rect(center=(screen_width // 2, topbar_h // 2)))
        mini_sub = localized_font("consolas", 11).render("C O U N T   T O   1 0 0", True, (135, 165, 160))
        screen.blit(mini_title, (logo_box.right + 10, topbar_h // 2 - 15))
        screen.blit(mini_sub, (logo_box.right + 10, topbar_h // 2 + 3))

        top_btn_h = 40
        top_btn_y = (topbar_h - top_btn_h) // 2
        settings_rect = pygame.Rect(screen_width - 142, top_btn_y, 126, top_btn_h)
        sound_rect = pygame.Rect(settings_rect.x - 210, top_btn_y, 200, top_btn_h)

        self._draw_layered_button(
            screen,
            "音效開啟" if sound_enabled else "音效關閉",
            sound_rect,
            icon_path="assets/素材庫/UI/UI圖示/音效開啟.png",
            hovered=sound_rect.collidepoint(mouse_pos),
            font=self.font_small,
            text_color=(175, 238, 205) if sound_enabled else (175, 185, 185),
        )

        self._draw_layered_button(
            screen,
            "設定",
            settings_rect,
            icon_path="assets/素材庫/UI/UI圖示/設定.png",
            hovered=settings_rect.collidepoint(mouse_pos),
            font=self.font_small,
        )

        # 5. 左側主標題與劇情標語區塊
        left_x = self.scale_x(screen, 62)
        tag_y = topbar_h + self.scale_y(screen, 52)

        pygame.draw.lines(
            screen,
            (110, 150, 145),
            False,
            [(left_x, tag_y + 14), (left_x, tag_y), (left_x + 14, tag_y)],
            width=1
        )
        tag_surf = self.font_small.render("劇 情 探 索 解 謎", True, (165, 195, 190))
        screen.blit(tag_surf, (left_x + 22, tag_y - 3))

        hero_font_size = max(44, self.scale_y(screen, 64))
        hero_font = localized_font("microsoftjhenghei", hero_font_size, bold=True)
        title_y = tag_y + self.scale_y(screen, 26)

        part1 = hero_font.render("數到", True, (242, 246, 245))
        part2 = hero_font.render("100", True, (158, 242, 196))
        screen.blit(part1, (left_x, title_y))
        screen.blit(part2, (left_x + part1.get_width() + 2, title_y))

        sub_y = title_y + part1.get_height() + self.scale_y(screen, 8)
        eng_font = localized_font("consolas", max(14, self.scale_y(screen, 17)), bold=True)
        eng_surf = eng_font.render("C O U N T   T O   1 0 0", True, (195, 210, 208))
        screen.blit(eng_surf, (left_x + 2, sub_y))

        lore_y = sub_y + eng_surf.get_height() + self.scale_y(screen, 22)
        lore_lines = [
            "一扇門，三個時間。",
            "黎琛循著女兒的聲音，走向 307 病房。"
        ]
        for idx, line in enumerate(lore_lines):
            lore_surf = self.font_small.render(line, True, (185, 200, 198))
            screen.blit(lore_surf, (left_x + 2, lore_y + idx * self.scale_y(screen, 26)))

        # 6. 左下方功能按鈕群
        btn_y1 = lore_y + self.scale_y(screen, 68)
        btn_gap_x = max(12, self.scale_x(screen, 14))
        # Keep all three columns inside the screen while giving English labels room.
        available_width = (screen_width - left_x - self.scale_x(screen, 24) - 2 * btn_gap_x) // 3
        btn_w = min(max(160, self.scale_x(screen, 190)), available_width)
        btn_h = max(44, self.scale_y(screen, 48))
        btn_gap_y = max(12, self.scale_y(screen, 14))

        buttons = {
            "sound": sound_rect,
            "settings": settings_rect,
            "start": pygame.Rect(left_x, btn_y1, btn_w, btn_h),
            "codex": pygame.Rect(left_x + btn_w + btn_gap_x, btn_y1, btn_w, btn_h),
        }

        # 開始遊戲（使用 警告框.png）
        self._draw_layered_button(
            screen,
            "開始觀測" if observation else "開始遊戲",
            buttons["start"],
            icon_path="assets/素材庫/UI/UI圖示/主選單_門.png",
            hovered=buttons["start"].collidepoint(mouse_pos),
            font=self.font_ui,
            text_color=(255, 244, 222),
            frame_path="assets/素材庫/UI/UI框/警告框.png",
        )

        if developer_mode_enabled:
            buttons["gm_skip"] = pygame.Rect(left_x + (btn_w + btn_gap_x) * 2, btn_y1, btn_w, btn_h)
            self._draw_styled_menu_button(
                screen,
                "GM 跳關",
                buttons["gm_skip"],
                hovered=buttons["gm_skip"].collidepoint(mouse_pos),
                bg_color=(26, 40, 40),
                border_color=(76, 106, 104),
                icon_type="gm",
                icon_asset=self.ui_layout["shared_ui_assets"]["icons"]["gm"]
            )

        if demo_button_enabled:
            buttons["demo"] = pygame.Rect(left_x, btn_y1 + btn_h + btn_gap_y, btn_w, btn_h)
            self._draw_styled_menu_button(
                screen, "Demo 版", buttons["demo"],
                hovered=buttons["demo"].collidepoint(mouse_pos),
                bg_color=(26, 40, 40),
                border_color=(76, 106, 104),
                icon_type="start",
            )

        # 結局圖鑑（使用 按鍵框.png + 道具圖鑑.png）
        self._draw_layered_button(
            screen,
            "結局圖鑑",
            buttons["codex"],
            icon_path="assets/素材庫/UI/UI圖示/道具圖鑑.png",
            hovered=buttons["codex"].collidepoint(mouse_pos),
            font=self.font_ui,
        )

        return buttons


    # ========================================================
    # 307房
    # ========================================================

    def draw_room_307(self, screen):
        """繪製307病房Placeholder場景。"""

        scene_data = self.ui_layout.get(
            "scenes",
            {}
        ).get(
            "room_307"
        )

        screen.fill(
            (115, 118, 125)
        )

        if scene_data is None:
            return

        background_label = scene_data[
            "background"
        ].get(
            "label",
            "307病房"
        )

        title_surface = self.font_large.render(
            background_label,
            True,
            (235, 235, 240)
        )

        screen.blit(
            title_surface,
            title_surface.get_rect(
                center=(
                    screen.get_width() // 2,
                    35
                )
            )
        )

        for character_data in scene_data.get(
            "characters",
            {}
        ).values():

            rect = self.scale_rect(
                screen,
                character_data
            )

            self.draw_placeholder_rect(
                screen,
                rect,
                character_data.get(
                    "label",
                    "Character Placeholder"
                ),
                color=(85, 90, 110)
            )

        for object_data in scene_data.get(
            "objects",
            {}
        ).values():

            rect = self.scale_rect(
                screen,
                object_data
            )

            self.draw_placeholder_rect(
                screen,
                rect,
                object_data.get(
                    "label",
                    "Object Placeholder"
                ),
                color=(90, 95, 100)
            )


    # ========================================================
    # 序章背景
    # ========================================================

    def draw_intro_background(
        self,
        screen,
        dialogue_controller
    ):
        """依目前序章節點繪製全畫面背景。"""

        line = dialogue_controller.get_current_line() or {}  # 讀取節點資料並處理對話結束
        background = line.get("background")  # 使用資料設定的序章圖片路徑
        if line.get("background_mode") != "black" and background:
            if self.draw_background_asset(screen, background):  # 沿用素材快取與全畫面縮放
                return

        screen.fill((0, 0, 0))  # 純黑節點或素材缺失時清空畫面


    # ========================================================
    # Space Layout & HUD（雙欄式探索介面）
    # ========================================================

    def get_space_available_rect(self, window_size):
        """計算左欄保留區域，也是舊版畫布未裁切前的尺寸。"""
        sw, sh = window_size
        topbar_h = max(44, int(48 * sh / self.base_height))
        subbar_h = max(46, int(50 * sh / self.base_height))
        margin = max(10, int(12 * sw / self.base_width))
        sidebar_w = max(230, int(sw * 0.30))

        top = topbar_h + subbar_h + margin
        width = max(200, sw - sidebar_w - margin * 3)
        height = max(160, sh - top - margin)
        return pygame.Rect(margin, top, width, height)

    def get_legacy_space_viewport_size(self, window_size):
        bounds = pygame.Rect((0, 0), window_size)
        original_rect = self.get_space_available_rect(window_size).clip(bounds)
        return original_rect.size if original_rect.width and original_rect.height else window_size

    def get_space_viewport_rect_for_size(self, window_size):
        available = self.get_space_available_rect(window_size).clip(pygame.Rect((0, 0), window_size))
        units = min(available.width // 4, available.height // 3)
        # 以整數比例維持原有四比三畫布尺寸
        viewport = pygame.Rect(0, 0, units * 4, units * 3)
        viewport.center = available.center
        return viewport

    def get_space_viewport_rect(self, screen):
        """取得完整視窗內的探索畫布矩形。"""
        return self.get_space_viewport_rect_for_size(screen.get_size())

    def get_space_viewport_surface(self, screen):
        """取得左側探索畫布的子畫布。"""
        return screen.subsurface(self.get_space_viewport_rect(screen))

    def screen_to_viewport(self, position, screen):
        viewport = self.get_space_viewport_rect(screen)
        if not viewport.collidepoint(position):
            return None  # 拒絕介面及留白區域的座標
        return position[0] - viewport.x, position[1] - viewport.y

    def viewport_to_screen(self, position, screen):
        viewport = self.get_space_viewport_rect(screen)
        return position[0] + viewport.x, position[1] + viewport.y

    def base_to_viewport(self, position, viewport):
        return self.scale_x(viewport, position[0]), self.scale_y(viewport, position[1])

    def viewport_to_base(self, position, viewport):
        return (
            round(position[0] * self.base_width / viewport.get_width()),
            round(position[1] * self.base_height / viewport.get_height()),
        )

    def get_exploration_scale(self, viewport_width):
        reference = self.get_space_viewport_rect_for_size((self.base_width, self.base_height))
        return viewport_width / reference.width

    def get_sidebar_rect(self, screen):
        """計算右側資訊與道具欄面板區域。"""
        available = self.get_space_available_rect(screen.get_size())
        margin = available.left  # 側欄對齊左欄保留區域的邊界
        sw = screen.get_width()
        return pygame.Rect(available.right + margin, available.top,
                           max(180, sw - available.right - margin * 2), available.height)

    def get_settings_button_rect(self, screen):
        """取得頂部設定按鈕位置。"""
        sw = screen.get_width()
        topbar_h = max(50, self.scale_y(screen, 52))
        btn_h = 38
        btn_w = 106
        return pygame.Rect(sw - btn_w - 16, (topbar_h - btn_h) // 2, btn_w, btn_h)

    def get_hud_sound_button_rect(self, screen):
        settings = self.get_settings_button_rect(screen)
        return pygame.Rect(settings.left - 142, settings.top, 134, settings.height)

    def draw_autosave_notice(self, screen, lines, has_hud, alpha=255):
        success = lines[0] == "自動存檔完成"
        color = "#A1F3D4" if success else "#FFC9A2"
        font = self.story_dialogue_box.font(14)
        label = font.render((" · " if success else "／").join(map(translate, lines)), True, color)
        icon = self.load_image("assets/素材庫/UI/UI圖示/時間.png")
        size = 16
        rect = pygame.Rect(0, 0, 24 + size + 8 + label.get_width(), 14 + max(size, label.get_height()))
        if has_hud:
            rect.midright = self.get_hud_sound_button_rect(screen).left - 8, 22
        else:
            rect.topright = screen.get_width() - 6, self.get_settings_button_rect(screen).bottom + 6
        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel, "#0C1725E8", panel.get_rect(), border_radius=6)
        pygame.draw.rect(panel, "#415E67", panel.get_rect(), 1, border_radius=6)
        if icon:
            image = self.scale_image_to_fit(icon, pygame.Rect(0, 0, size, size))
            panel.blit(image, image.get_rect(center=(12 + size // 2, rect.height // 2)))
        panel.blit(label, label.get_rect(midleft=(12 + size + 8, rect.height // 2)))
        panel.set_alpha(alpha)
        screen.blit(panel, rect)
        return rect

    def draw_settings_button(self, screen, mouse_pos):
        """繪製非探索畫面（對話、選項）右上角的設定按鈕。"""
        rect = self.get_settings_button_rect(screen)
        self._draw_layered_button(
            screen,
            "設定",
            rect,
            icon_path="assets/素材庫/UI/UI圖示/設定.png",
            hovered=rect.collidepoint(mouse_pos),
            font=self.font_small,
        )
        return rect

    def draw_skip_dialogue_button(self, screen, mouse_pos, has_hud=False):
        """在劇情對話畫面右上角繪製「跳過劇情」按鈕（位於設定按鈕左側）。"""
        settings_rect = self.get_settings_button_rect(screen)
        btn_w = 112
        right = self.get_hud_sound_button_rect(screen).left if has_hud else settings_rect.left
        rect = pygame.Rect(
            right - btn_w - 10,
            settings_rect.y,
            btn_w,
            settings_rect.height
        )
        self._draw_styled_menu_button(
            screen,
            "跳過劇情 >>",
            rect,
            hovered=rect.collidepoint(mouse_pos),
            bg_color=(20, 30, 34),
            border_color=(115, 165, 160),
            text_color=(230, 245, 240)
        )
        return rect

    def _get_space_hud_metadata(self, space_id):
        # 場景資料與地圖介面共用空間識別碼
        level = self.levels.get(space_id, {})
        layout = self.ui_layout.get("spaces", {}).get(space_id, {})
        metadata = {"name": f"空間 {space_id}", **layout.get("hud", {})}
        if "name" in level:
            metadata["name"] = level["name"]
        metadata.update(level.get("hud", {}))
        return metadata

    def get_space_display_name(self, space_id):
        """回傳顯示在上方副標題與右側「位置」欄的空間名稱。"""
        return translate(self._get_space_hud_metadata(space_id)["name"])

    def get_space_objective_text(self, game):
        """Return the next concrete action for the current story state."""
        room = game.current_space

        if room in ("A", "B", "C"):
            if room == "A":
                if not game.has_item("fragment_1") and not game.has_discovered_item("fragment_1"):
                    return "調查病床和枕頭。"
                if not game.has_item("fragment_2") and not game.has_discovered_item("fragment_2"):
                    return "穿過衣櫃裂隙到空間 B，搜索工作檯抽屜。"
                return "穿過地板裂隙到空間 C，依碎片線索輸入出口門密碼。"
            if room == "B":
                if not game.has_item("fragment_2") and not game.has_discovered_item("fragment_2"):
                    return "搜索工作檯下方的抽屜，取得破碎紙條。"
                if not game.has_item("fragment_1") and not game.has_discovered_item("fragment_1"):
                    return "穿過地板裂隙回空間 A，搜索枕頭下方。"
                return "穿過通風管裂隙到空間 C，依碎片線索輸入出口門密碼。"
            if not game.has_event("chapter1_password_solved"):
                missing = [item for item in ("fragment_1", "fragment_2")
                           if not game.has_item(item) and not game.has_discovered_item(item)]
                if missing:
                    return "先回到 " + ("空間 A 的枕頭下方。" if missing[0] == "fragment_1"
                                      else "空間 B 的工作檯抽屜。")
                return "根據碎片與照片線索，輸入出口門的六位數密碼。"
            return "出口門已開啟，前往門後的空間。"

        if room == "CH2_RETRO":
            return ("調查像素房右上角的訊號門，進入隱藏房間。"
                    if game.has_event("retro_pixel_found")
                    else "查看訊號檢查器指出的位置，找回缺失的像素。")
        if room == "CH2_RETRO_CREDITS":
            return "走到左側返回門，回到像素房。"

        if room in ("CH2_CORRIDOR", "T0", "T7", "T3") and hasattr(game, "chapter2_time"):
            t = game.chapter2_time
            if game.anchor_verification_complete():
                return "走到白色走廊的 D 門並進入。"
            if game.ready_for_anchor():
                return "走到白色走廊中央的錨點終端，放入過去、現在和未來三枚碎片。"

            if not game.has_event("t0_completed"):
                if room == "T0":
                    if not game.is_puzzle_solved("t0_diary_restore"):
                        return "透過枕頭、窗台、床頭抽屜及門框上的線索，取得日記中殘缺的頁面。"
                    if not game.is_puzzle_solved("t0_child_safe"):
                        return "根據陪伴日記提供的線索，輸入兒童保險箱的兩位數密碼。"
                    return "查看床邊抽屜，找出日記缺少的頁面。"
                return "進入 T+0 現在病房，整理書桌上的陪伴日記。"

            # 白色走廊也沿用目前謎題階段的目標，不用終端介紹覆蓋下一步指引。
            if not game.has_event("t7_circuit_completed"):
                return ("依照牆上的電路圖接通 T+7 病房電路。"
                        if room == "T7" else "進入 T+7 未來病房，修好牆上的電路。")

            if not game.is_puzzle_solved("t7_desk_drawer"):
                return ("查看書桌抽屜的密碼提示，打開抽屜取得拓印紙。"
                        if room == "T7" else "回到 T+7，查看書桌抽屜並取得拓印紙。")

            if not game.has_knowledge("number_0347"):
                if room == "T7":
                    if not game.has_item("rubbing_paper"):
                        return "從書桌抽屜取出拓印紙，再用鉛筆拓印斷床床板上的刻痕。"
                    if not game.has_item("pencil"):
                        return "回到 T+0，從床頭抽屜取得鉛筆。"
                    return "把拓印紙覆在斷床床板刻痕上，再用鉛筆拓印。"
                return "回到 T+7，用拓印紙和鉛筆拓印斷床床板上的刻痕。"

            if not game.has_event("t3_capsule_opened"):
                return ("根據女兒敘述，解開時光膠囊。"
                        if room == "T3" else "進入 T-3 過去病房，打開床邊的時間膠囊。")

            if not game.t7_fragment_was_acquired():
                if not game.has_item("seed_bag") and not t.planted:
                    return ("病床附近似乎留著和盆栽有關的東西。"
                            if room == "T3" else "回到 T-3，留意病床附近和盆栽有關的線索。")
                if not t.planted:
                    return ("盆栽裡的土看起來需要一些照料。"
                            if room == "T3" else "回到 T-3，看看盆栽的土還缺少什麼。")
                if not t.bud_ready:
                    return ("窗邊的光線或許會影響盆栽的變化。"
                            if room == "T3" else "回到 T-3，觀察窗邊光線和盆栽的變化。")
                if not t.watered_t0:
                    return ("T+0 的盆栽狀態和先前不同，留意它對環境的反應。"
                            if room == "T0" else "回到 T+0，觀察盆栽狀態和病房環境。")
                if t.curtains["T0"]:
                    return ("花苞似乎需要不同的光線條件。"
                            if room == "T0" else "回到 T+0，留意花苞與窗邊光線的變化。")
                return ("查看 T+7 矮櫃上的花，取得未來碎片。"
                        if room == "T7" else "回到 T+7，查看矮櫃上的花並取得未來碎片。")

            if not game.has_event("t3_0347_carved"):
                if not game.has_item("t3_knife"):
                    return ("床板上的刻痕或許能留下新的記號。"
                            if room == "T3" else "回到 T-3，想想如何把線索留在床板上。")
                return ("拓印上的記號或許能轉移到床板上。"
                        if room == "T3" else "回到 T-3，試著把拓印上的記號留在床板上。")

            return "回到白色走廊，將三枚時間碎片放入中央錨點終端。"

        mechanisms = getattr(game, "chapter3_mechanisms", None)
        if room in ROOMS and mechanisms is not None:
            if game.has_event("d_white_door_opened"):
                return "走進已開啟的白門，前往前室。"
            if mechanisms.powered:
                return ("在 D1 查看呼吸器螢幕上的數字，再前往 D3。"
                        if room == "D1" else "前往 D3，操作白門旁已通電的控制面板。")
            handle_ready = game.has_item("d_handle") or game.has_event("d_handle_acquired")
            if not handle_ready and not game.has_event("d_handle_installed"):
                if room == "D2" and mechanisms.can_take_handle(game):
                    return "水槽底露出一件金屬物件，查看它是否能修復 D1 的水龍頭。"
                if room == "D2" and mechanisms.drain_open:
                    return "水位退去後，回到 D2 水槽底查看露出的物件。"
                if room == "D3":
                    return "查看 D3 排水輪和通往 D2 的鐵鏈，想想它會怎樣改變水位。"
                return "查看 D1 缺少把手的水龍頭，再沿管線觀察 D2 水槽和 D3 排水輪。"
            if not game.has_event("d_handle_installed"):
                return ("把金屬把手裝上 D1 洗手台，再打開水龍頭。"
                        if room == "D1" else "帶著金屬把手回 D1，裝上洗手台。")
            if mechanisms.drain_open:
                return ("到 D3 關閉排水輪，讓水流推動 D2 水車。"
                        if room == "D3" else "到 D3 關閉排水輪，再檢查 D1 呼吸器是否通電。")
            if not mechanisms.tap_open:
                return ("打開 D1 水龍頭，讓水流經 D2 水車發電。"
                        if room == "D1" else "到 D1 打開水龍頭，讓水流經 D2 水車發電。")
            return "查看 D1 呼吸器螢幕，記下數字後到 D3 開啟白門。"

        route = getattr(game, "chapter4_route", None)
        if route == "A":
            doors, run = game.memory_doors, game.parkour
            if doors and not doors.link_completed:
                if doors.viewed_memories != set(MEMORIES):
                    next_memory = next(key for key in MEMORIES if key not in doors.viewed_memories)
                    label = {"T-3": "過去", "T+0": "現在", "T+7": "未來"}[next_memory]
                    return f"走到牆上的「{label}」記憶門，觀看這段記憶。"
                return "查看三段記憶之後亮起的連結物件，接通時間線。"
            if run and not run.finished:
                section = run.section + 1
                return f"穿過第 {section} 段回憶跑酷，抵達終點後進入下一段。"
            if game.lab_investigation:
                return ("查看主控制台，將掌心的 7 貼上讀取區。"
                        if lab_target_available(game, "c_palm")
                        else "調查實驗紀錄、樣本匣，再查看主控制台。")

        if route == "B" and game.day_cycle:
            day = game.day_cycle
            if day.white_door:
                return "走進白色走廊的門，完成病房這一天。"
            if day.loop == 0 and day.activity < len(ACTIVITIES):
                activity_names = {
                    "b_book": "讀完彩色繪本",
                    "b_meal": "把餐車推到床邊並送上餐盤",
                    "b_draw": "陪黎念畫畫",
                    "b_diary": "讀完陪伴日記，結束今天"
                }
                return "到床邊" + activity_names[ACTIVITIES[day.activity]] + "。"
            if not day.verified:
                if day.mark_tool is None:
                    return "在白板選蠟筆留下紙痕，或選木頭留下刻痕，再按下等待隔天。"
                return "按下等待隔天，確認昨天留下的痕跡有沒有保留下來。"
            if not day.linked:
                return "查看白板上的蠟筆、木頭痕跡，完成時間連動。"
            if not day.complete:
                return "白板上的幾種痕跡似乎和每天的活動有關，試著找出它們的排列規律。"
            return "沿走廊走到白門，前往結局場景。"

        if route == "C":
            lab = game.lab_investigation
            if room == LAB_SPACE and game.current_scene == CROSSROADS:
                return ("前往主控制台，繼續原實驗。"
                        if game.echo_branch and game.echo_branch.completed
                        else "查看主控制台，或進入右側回聲門。")
            if room == LAB_SPACE and lab:
                missing = [key for key in INVESTIGATIONS if key not in lab.seen]
                if missing:
                    names = {"c_notes": "實驗紀錄", "c_samples": "樣本匣", "c_terminal": "主控制台"}
                    return f"查看{names[missing[0]]}，完成三項實驗室調查。"
                if not lab.palm_read:
                    return "把掌心的 7 貼上主控制台讀取區。"
                if game.time_link and not game.time_link.queued:
                    action = game.time_link.available_action()
                    labels = {"carve": "在過去頁刻下 7", "rub": "在現在頁拓印 7", "reply": "在未來頁回覆訊號"}
                    return "在時間連結介面" + labels.get(action, "完成三個時間頁面的連動") + "。"
                if game.timing_calibration and not game.timing_calibration.confirmed:
                    return "依照收到的回聲校準第八拍，讓兩座控制台同時確認。"
                if game.timing_calibration and game.timing_calibration.confirmed and not game.timing_calibration.transferred:
                    return "在藍色控制台送出測試，確認後傳送樣本與實驗資料。"
                if game.time_link and game.time_link.received:
                    return "在交叉路口查看回信，再選擇下一段座標路線。"
                if game.world_coordinates:
                    if not game.world_coordinates.intro_completed:
                        return "走到座標輸入器，查看三位座標的操作說明。"
                    if not game.world_coordinates.submitted_coordinate:
                        return "調整三位座標並提交。"
        if room == ZERO_SPACE and game.zero_investigation and not game.zero_investigation.door_opened:
            zero = game.zero_investigation
            if zero.photo_phase != "complete":
                return "調查房間照片並翻到背面，等照片記憶播放完成。"
            missing = [key for key in ("d_clock", "d_mirror", "d_diary") if key not in zero.seen]
            if missing:
                names = {"d_clock": "時鐘", "d_mirror": "鏡子", "d_diary": "日記"}
                return f"調查{names[missing[0]]}，找齊房間裡的三件線索。"
            return "調查房門，離開零號房間。"

        if room == "E2_HALL":
            return ("把第六頁的校準紀錄交給錨點終端。"
                    if game.has_item("echo_reading") else "依序進入過去、現在和未來三扇門，找齊刻痕、拓印和校準紀錄。")
        if room in ("E2_PAST", "E2_NOW", "E2_FUTURE", "E3_WARD", "E3_MACHINE", "E3_HALL", "E4_LAB"):
            branch = game.echo_branch
            if branch:
                if room == "E2_PAST":
                    return "門框缺角和房間裡的彩帶，似乎藏著可以互相對照的形狀。"
                if room == "E2_NOW":
                    return ("現在房間的門框刻痕值得留下來比對。" if branch.progress >= 1
                            else "先回偏移白廊，留意過去房間門框上的痕跡。")
                if room == "E2_FUTURE":
                    return ("日記裡也許還藏著一段尚未發現的紀錄。" if branch.progress >= 2
                            else "先找出過去與現在兩個房間留下的對照線索。")
                if room == "E3_MACHINE":
                    return "機房的分流閥和病房設備之間，似乎有管線相連。"
                if room == "E3_WARD":
                    return ("呼吸器的錄音裡，似乎藏著一段數字線索。"
                            if branch.progress >= 5 else "先留意機房裡的管線與病房設備之間的關聯。")
                if room == "E3_HALL":
                    return ("白門讀數器或許能讀取病房留下的線索。"
                            if branch.progress >= 6 else "先找出病房設備留下了什麼訊息。")
                if room == "E4_LAB":
                    return ("控制台似乎還有一份紀錄尚未取回。" if branch.progress >= 8
                            else "先弄清白門讀數器需要讀取哪一項線索。")

        if room == "CH2_CORRIDOR":
            if not game.has_event("ch2_terminal_rules_seen"):
                return "查看白色走廊中央的時間終端，閱讀三扇時間門的通行條件。"
            return "選擇已解鎖的時間門，前往對應病房。"
        if room == "T0":
            return "查看書桌上的陪伴日記，整理散落的頁面。"
        if room == "T7":
            return "查看牆上的電路圖，接通未來病房的電路。"
        if room == "T3":
            return "查看床邊時間膠囊，找出打開它的方法。"
        return (self._get_space_hud_metadata(room).get("objective")
                or "查看畫面中可互動的物件，尋找下一個線索。")

    def get_current_tutorial_text(self, game):
        """正式版沿用第一章提示，Demo 在第二章跨房保留教學。"""
        if getattr(game, "demo_mode", False):
            if game.game_state != SPACE or game.current_space not in ("CH2_CORRIDOR", "T0", "T7", "T3"):
                return None
        elif game.current_space not in ("A", "B", "C") or game.has_event("tutorial_closed"):
            return None

        if not game.has_event("tutorial_move_done"):
            return "【操作提示 1/5】\n使用 WASD 鍵或點擊地板移動"

        if not game.has_event("tutorial_marker_done"):
            return "【操作提示 2/5】\n點擊上方「互動標記」可切換顯示所有可互動物件位置\n（關閉時靠近才顯示）"

        if not game.has_event("tutorial_interact_done"):
            return "【操作提示 3/5】\n靠近物件時，按 [E] 鍵進行調查"

        if len(game.inventory) > 0 and not game.has_event("tutorial_hotbar_done"):
            return "【操作提示 4/5】\n點擊右側道具欄或按 Enter 鍵\n檢視物品"

        if game.has_event("tutorial_hotbar_done") and not game.has_event("tutorial_codex_done"):
            return "【操作提示 5/5】\n點擊「道具圖鑑」\n查看已收集的物品"

        return None

    def draw_tutorial_hint(self, screen, game, *, area=None, hotbar_top=None):
        """將新手教學提示框繪製在右側面板下方的空白區域（使用圖鑑框.png）。"""
        hint_text = self.get_current_tutorial_text(game)
        if not hint_text:
            return

        sb_rect = self.get_sidebar_rect(screen)
        pad = 18

        visible_slots = self.ui_layout["hotbar"].get("visible_slots", 5)
        inner_w = sb_rect.width - pad * 2
        slot_size = max(34, (inner_w - 6 * (visible_slots - 1)) // visible_slots)
        base_hotbar_y = max(sb_rect.y + 195, hotbar_top) if hotbar_top is not None else (sb_rect.y + 195)
        pager_h = 30 if len(game.inventory) > visible_slots else 0
        top_y = base_hotbar_y + slot_size + pager_h + 12
        avail_h = sb_rect.bottom - pad - top_y
        if area is not None:
            sb_rect = area
            inner_w = min(340, area.width - 2 * pad)
            top_y = area.top + 8
            avail_h = area.height - 16
        if avail_h < 56:
            return

        # 左側預留書背與鉸鏈寬度，右側預留邊框內距
        left_margin = max(26, int(inner_w * 0.15))
        right_margin = 14
        text_max_w = max(80, inner_w - left_margin - right_margin)

        from ui.dialogue_ui import wrap_text
        raw_lines = hint_text.split("\n")
        wrapped_lines = []
        for idx, raw in enumerate(raw_lines):
            if idx == 0:
                wrapped_lines.append(raw)
            else:
                wrapped_lines.extend(wrap_text(raw, self.font_small, text_max_w))

        line_gap = 21
        box_h = min(avail_h, max(96, 26 + len(wrapped_lines) * line_gap))
        box_rect = pygame.Rect(sb_rect.x + pad, top_y, inner_w, box_h)

        frame_img = self._get_trimmed_image("assets/素材庫/UI/UI框/圖鑑框.png")
        if frame_img is not None:
            scaled_frame = pygame.transform.smoothscale(frame_img, box_rect.size)
            screen.blit(scaled_frame, box_rect.topleft)
        else:
            panel = pygame.Surface(box_rect.size, pygame.SRCALPHA)
            panel.fill((22, 34, 36, 235))
            screen.blit(panel, box_rect.topleft)
            pygame.draw.rect(screen, (95, 155, 145), box_rect, width=1, border_radius=4)

        cur_y = box_rect.y + 13
        text_x = box_rect.x + left_margin
        for idx, line in enumerate(wrapped_lines):
            if cur_y + line_gap > box_rect.bottom - 8:
                break
            color = (255, 225, 130) if idx == 0 else (235, 242, 238)
            txt_surf = self.font_small.render(line, True, color)
            if txt_surf.get_width() > text_max_w:
                txt_surf = self.scale_image_to_fit(txt_surf, pygame.Rect(0, 0, text_max_w, line_gap))
            screen.blit(txt_surf, (text_x, cur_y))
            cur_y += line_gap

    def _get_interaction_marker_asset(self, game, object_id):
        obj = self.objects.get(object_id, {})
        object_type = obj.get("type")
        if object_id == "d_white_door" and hasattr(game, "chapter3_mechanisms"):
            if not game.chapter3_mechanisms.powered and not game.has_event("d_white_door_opened"):
                return "markers.locked_door"
            return "markers.passage"
        if object_id in OBJECT_ROOMS:
            return "markers.mechanism"
        required_event = obj.get("required_event")
        if object_type == "time_door" and not game.is_time_door_unlocked(obj["target_space"]):
            return "markers.locked_door"
        if object_type == "door" and required_event and not game.has_event(required_event):
            return "markers.locked_door"
        if object_type in ("rift", "time_door", "time_exit", "door"):
            return "markers.passage"
        if object_type == "puzzle":
            return "markers.mechanism"
        return "icons.investigate"

    def draw_interaction_markers(
        self,
        viewport_surface,
        game,
        object_rects,
        player=None,
        interaction_rects=None,
        show_all=True
    ):
        """開啟時顯示全部可互動物件準星；關閉時僅在角色靠近物件才顯示。"""
        self.visible_offset_markers = {}
        if game.current_space is None:
            return
        space_objects = self.ui_layout.get("spaces", {}).get(game.current_space, {}).get("objects", {})
        proximity = round(70 * self.get_exploration_scale(viewport_surface.get_width()))
        for obj_id, rect in object_rects.items():
            if echo_collected(game, obj_id) or curtain_blocks(game, obj_id):
                continue
            if game.current_space == WARD and not ward_target_available(game, obj_id):
                continue  # 鎖定中的物件不顯示互動標記
            if game.current_space == LAB_SPACE and not lab_target_available(game, obj_id):
                continue
            if obj_id == "d_seawater_filter" and not filter_revealed(game, player, viewport_surface, self.ui_layout):
                continue
            if obj_id in ("ch2_basketball_court", "ch2_retro_door") and not court_revealed(
                    game, player, viewport_surface, self.ui_layout, obj_id):
                continue
            if obj_id == "d67_corner" and not corner_revealed(game, player, viewport_surface, self.ui_layout):
                continue
            if obj_id == "ch2_retro_pixel" and not pixel_revealed(game, player, viewport_surface):
                continue
            obj_layout = space_objects.get(obj_id, {})
            if obj_layout.get("interactive") is False:
                continue
            req_event = obj_layout.get("visible_after_event")
            if req_event and not game.has_event(req_event):
                continue

            # 走廊隱藏入口已經通過精確半徑判定。
            if not show_all and obj_id not in ("ch2_basketball_court", "ch2_retro_door"):
                if player is None:
                    continue
                inter_rect = (interaction_rects or {}).get(obj_id, rect)
                # 標記顯示距離隨探索畫布縮放
                if not inter_rect.inflate(proximity, proximity).colliderect(player.rect):
                    continue

            center = obj_layout.get("marker_center")
            cx, cy = self.base_to_viewport(center, viewport_surface) if center else rect.center
            box = pygame.Rect(cx - 12, cy - 12, 24, 24)
            if center:
                self.visible_offset_markers[obj_id] = box
            # 圖示中心沿用原本的標記座標
            marker = self._get_interaction_marker_asset(game, obj_id)
            if self.draw_shared_ui_asset(viewport_surface, marker, box):
                continue
            bg = pygame.Surface(box.size, pygame.SRCALPHA)
            bg.fill((16, 28, 30, 210))
            viewport_surface.blit(bg, box.topleft)
            pygame.draw.rect(viewport_surface, (130, 225, 190), box, width=1, border_radius=3)
            pygame.draw.circle(viewport_surface, (155, 240, 200), (cx, cy), 5, width=1)
            pygame.draw.line(viewport_surface, (155, 240, 200), (cx - 8, cy), (cx + 8, cy), 1)
            pygame.draw.line(viewport_surface, (155, 240, 200), (cx, cy - 8), (cx, cy + 8), 1)

    def _draw_space_hud_frame(self, screen, name, rect):
        config = self.ui_layout.get("space_hud_frames", {}).get(name)
        if config is None:
            return False

        path, _ = self._get_shared_ui_asset(f"frames.{name}", "normal", "normal", 255)
        display = config["display"]
        if name == "game_viewport":
            # 將透明開口對準原有探索畫布
            left, top, right, bottom = display
            rect = pygame.Rect(rect.x - left, rect.y - top,
                               rect.width + left + right, rect.height + top + bottom)
        return self.space_hud_frames.draw_nine_slice(
            screen, self.load_image(path), rect, config["source"], display
        )

    def draw_space_hud(
        self,
        screen,
        game,
        mouse_pos=(0, 0),
        sound_enabled=True,
        show_markers=True,
        show_terminal=True,
        terminal_dt=0,
        show_tutorial=True,
    ):
        """繪製探索畫面的頂部雙層導覽列、視窗外框與右側資訊面板。"""
        sw, sh = screen.get_size()
        topbar_h = max(44, self.scale_y(screen, 48))
        subbar_h = max(46, self.scale_y(screen, 50))
        margin = max(10, self.scale_x(screen, 12))

        hud_buttons = {}

        # 1. 最頂層導覽列
        pygame.draw.rect(screen, (13, 20, 22), (0, 0, sw, topbar_h))
        pygame.draw.line(screen, (55, 78, 78), (0, topbar_h - 1), (sw, topbar_h - 1), 1)

        logo_box = pygame.Rect(16, (topbar_h - 26) // 2, 26, 26)
        pygame.draw.rect(screen, (28, 44, 44), logo_box, border_radius=3)
        pygame.draw.rect(screen, (88, 130, 125), logo_box, width=1, border_radius=3)
        if not self.draw_shared_ui_asset(screen, "icons.door", logo_box.inflate(-4, -4)):
            self._draw_menu_icon(screen, "start", logo_box, (155, 240, 195))

        mini_title = self.font_small.render("數到100", True, (235, 242, 240))
        mini_sub = localized_font("consolas", 11).render("C O U N T   T O   1 0 0", True, (135, 165, 160))
        screen.blit(mini_title, (logo_box.right + 10, topbar_h // 2 - 15))
        screen.blit(mini_sub, (logo_box.right + 10, topbar_h // 2 + 3))

        settings_rect = self.get_settings_button_rect(screen)
        sound_rect = self.get_hud_sound_button_rect(screen)

        self._draw_layered_button(
            screen,
            "音效開啟" if sound_enabled else "音效關閉",
            sound_rect,
            icon_path="assets/素材庫/UI/UI圖示/音效開啟.png",
            hovered=sound_rect.collidepoint(mouse_pos),
            font=self.font_small,
            text_color=(175, 238, 205) if sound_enabled else (175, 185, 185),
        )
        self._draw_layered_button(
            screen,
            "設定",
            settings_rect,
            icon_path="assets/素材庫/UI/UI圖示/設定.png",
            hovered=settings_rect.collidepoint(mouse_pos),
            font=self.font_small,
        )
        hud_buttons["sound"] = sound_rect
        hud_buttons["settings"] = settings_rect

        # 2. 第二層場景標題列
        sub_rect = pygame.Rect(margin, topbar_h + 6, sw - margin * 2, subbar_h - 6)
        pygame.draw.rect(screen, (18, 28, 30), sub_rect, border_radius=3)
        # 透明長框先於場景文字與按鈕合成
        framed_header = self._draw_space_hud_frame(screen, "chapter_header", sub_rect)
        if not framed_header:
            pygame.draw.rect(screen, (62, 88, 86), sub_rect, width=1, border_radius=3)

        space_hud = self._get_space_hud_metadata(game.current_space)
        space_label = space_hud["name"]
        chapter_tag = space_hud.get("chapter", "")

        badge = pygame.Rect(sub_rect.x + 12, sub_rect.centery - 14, 28, 28)
        pygame.draw.rect(screen, (30, 48, 48), badge, border_radius=3)
        pygame.draw.rect(screen, (95, 145, 138), badge, width=1, border_radius=3)
        if not self.draw_shared_ui_asset(screen, "icons.scene", badge.inflate(-4, -4)):
            self._draw_menu_icon(screen, "start", badge, (165, 240, 200))

        chap_surf = localized_font("microsoftjhenghei", 12).render(
            f"{chapter_tag} ・ {space_label}" if chapter_tag else space_label, True, (150, 185, 180)
        )
        room_title = space_hud.get("room_title", space_label)
        room_surf = localized_font("microsoftjhenghei", 20, bold=True).render(
            room_title, True, (240, 246, 244)
        )
        title_y = sub_rect.y + (2 if framed_header else 5)  # 上移標題避免碰到長框下緣
        screen.blit(chap_surf, (badge.right + 10, title_y))
        screen.blit(room_surf, (badge.right + 10, title_y + 15))

        sub_btn_h = 34
        sub_btn_y = sub_rect.centery - sub_btn_h // 2
        codex_rect = pygame.Rect(sub_rect.right - 128, sub_btn_y, 116, sub_btn_h)
        marker_rect = pygame.Rect(codex_rect.x - 144, sub_btn_y, 134, sub_btn_h)

        self._draw_layered_button(
            screen,
            "互動標記",
            marker_rect,
            icon_path="assets/素材庫/UI/UI圖示/GM跳關_準星.png",
            hovered=marker_rect.collidepoint(mouse_pos),
            font=self.font_small,
            text_color=(185, 250, 218) if show_markers else (135, 150, 150),
        )
        self._draw_layered_button(
            screen,
            "道具圖鑑",
            codex_rect,
            icon_path="assets/素材庫/UI/UI圖示/道具圖鑑.png",
            hovered=codex_rect.collidepoint(mouse_pos),
            font=self.font_small,
        )
        hud_buttons["toggle_markers"] = marker_rect
        hud_buttons["codex"] = codex_rect

        # 3. 左側遊戲視窗邊框
        vp_rect = self.get_space_viewport_rect(screen)
        # 地圖完成後只在畫布外側繪框
        if not self._draw_space_hud_frame(screen, "game_viewport", vp_rect):
            pygame.draw.rect(screen, (68, 96, 94), vp_rect.inflate(4, 4), width=2, border_radius=3)

        # 4. 右側資訊面板
        sb_rect = self.get_sidebar_rect(screen)
        pygame.draw.rect(screen, (18, 27, 29), sb_rect, border_radius=4)
        # 側欄底色透過新框保留文字對比
        if not self._draw_space_hud_frame(screen, "right_sidebar", sb_rect):
            pygame.draw.rect(screen, (64, 92, 90), sb_rect, width=1, border_radius=4)

        compact = show_terminal and sh <= 600
        pad = 12 if compact else 14
        cur_y = sb_rect.y + pad

        goal_icon = pygame.Rect(sb_rect.x + pad, cur_y, 17, 17)
        has_goal_icon = self.draw_shared_ui_asset(screen, "icons.clue", goal_icon)
        obj_header = self.font_small.render("目前目標" if has_goal_icon else "● 目前目標", True, (155, 225, 190))
        screen.blit(obj_header, (goal_icon.right + 5 if has_goal_icon else goal_icon.x, cur_y))
        cur_y += 20 if compact else 24

        from ui.dialogue_ui import wrap_text
        goal_text = self.get_space_objective_text(game)
        for line in wrap_text(goal_text, self.font_small, sb_rect.width - pad * 2):
            line_surf = self.font_small.render(line, True, (225, 235, 232))
            screen.blit(line_surf, (sb_rect.x + pad, cur_y))
            cur_y += 17 if compact else 21

        cur_y += 5 if compact else 8

        loc_box = pygame.Rect(sb_rect.x + pad, cur_y, sb_rect.width - pad * 2, 30 if compact else 42)
        pygame.draw.rect(screen, (24, 36, 38), loc_box, border_radius=3)
        pygame.draw.rect(screen, (58, 84, 82), loc_box, width=1, border_radius=3)

        loc_icon = pygame.Rect(loc_box.x + 8, loc_box.centery - 11, 22, 22)
        pygame.draw.rect(screen, (34, 52, 52), loc_icon, border_radius=2)
        if not self.draw_shared_ui_asset(screen, "icons.scene", loc_icon.inflate(-4, -4)):
            self._draw_menu_icon(screen, "start", loc_icon, (165, 235, 195))

        loc_lbl = self.font_small.render("位置", True, (150, 175, 172))
        screen.blit(loc_lbl, (loc_icon.right + 8, loc_box.centery - loc_lbl.get_height() // 2))

        loc_val = localized_font("microsoftjhenghei", 15, bold=True).render(
            space_label, True, (240, 246, 244)
        )
        if get_language() == "en":
            room_width = loc_box.right - loc_icon.right - loc_lbl.get_width() - 32
            if loc_val.get_width() > room_width:
                loc_val = self.scale_image_to_fit(loc_val, pygame.Rect(0, 0, room_width, 22))
        screen.blit(loc_val, (loc_box.right - loc_val.get_width() - 10, loc_box.centery - loc_val.get_height() // 2))

        cur_y = loc_box.bottom + (7 if compact else 14)
        pygame.draw.line(screen, (48, 68, 68), (sb_rect.x + pad, cur_y), (sb_rect.right - pad, cur_y), 1)
        cur_y += 6 if compact else 12

        inv_title = self.font_small.render("道具欄", True, (185, 215, 210))
        inv_count = self.font_small.render(
            translate("{count} 件").format(count=len(game.inventory)), True, (145, 175, 170)
        )
        screen.blit(inv_title, (sb_rect.x + pad, cur_y))
        screen.blit(inv_count, (sb_rect.right - pad - inv_count.get_width(), cur_y))

        # 依視窗大小調整道具欄起始位置
        hotbar_top = cur_y + (18 if compact else 26)
        hud_buttons["_sidebar_hotbar_top"] = hotbar_top

        if show_terminal and "terminal_panel" in self.ui_layout:
            # 繪製第二章終端機側欄面板
            terminal_rect = self.terminal_panel.target_rect(screen, sb_rect)
            self.terminal_panel.draw(screen, terminal_rect, game, terminal_dt)
            hud_buttons["_terminal_top"] = terminal_rect.top

            if show_tutorial and getattr(game, "game_state", SPACE) == SPACE:
                self.draw_tutorial_hint(screen, game, area=vp_rect)
        elif show_tutorial:
            # 保留新版提示框的動態定位
            self.draw_tutorial_hint(screen, game, hotbar_top=hotbar_top)

        return hud_buttons    

    # ========================================================
    # Exploration
    # ========================================================

    def update_d2_wheel(self, game, dt):
        """Advance once per game tick, independent of overlays and redraws."""
        if game is None or game.current_space != "D2" or not game.chapter3_mechanisms.powered:
            self.d2_phase = None
        elif self.d2_phase is None:
            self.d2_phase = 0.0
        else:
            self.d2_phase = (self.d2_phase + dt * len(D2_POWER_FRAMES)) % len(D2_POWER_FRAMES)

    def get_space_background_asset(self, game, background):
        time_state = getattr(game, "chapter2_time", None)
        if background.get("open_asset") and time_state and time_state.curtains.get(game.current_space):
            return background["open_asset"]
        conditions = (game.chapter3_mechanisms.background_conditions(game)
                      if game.current_space in ROOMS and hasattr(game, "chapter3_mechanisms") else {})
        # 按設定優先序套用即時供電與水槽版本
        for event, asset in background.get("variants", {}).items():
            if conditions.get(event, game.has_event(event)):
                return asset
        return background.get("asset")

    def draw_memory_scene(self, screen, game, dialogue_id):
        # 記憶門投影沿用原房間繪製順序
        room = MEMORY_SCENE_ROOMS.get(dialogue_id)
        if projection := self.ui_layout["memory_projections"].get(room):
            layout = self.ui_layout["spaces"][room]
            screen.fill((12, 18, 24))
            self.draw_background_asset(screen, projection["background"])
            for key in projection["objects"]:
                prop = layout["objects"][key]
                self.draw_asset(screen, prop["asset"], self.scale_rect(screen, prop),
                                remove_white_background=prop.get("remove_white_background", False),
                                white_background_threshold=prop.get("white_background_threshold", 245))
            for key in projection.get("decorations", ()):
                prop = layout["decorations"][key]
                self.draw_decoration(screen, prop, self.scale_rect(screen, prop))
            if actor := projection.get("daughter"):
                self.draw_decoration(screen, actor, self.scale_rect(screen, actor))
        elif room:
            self.draw_space(screen, game, (-1, -1), projection_space=room)
        else:
            screen.fill((12, 18, 24))

    def draw_plant_stand(self, screen, stand):
        rect = self.scale_rect(screen, stand)
        key = ("plant_stand", stand["asset"], rect.size)
        if key not in self.image_cache:
            image = self.load_image(stand["asset"])
            if image is None:
                return
            body = image.subsurface(image.get_bounding_rect(min_alpha=128))
            self.image_cache[key] = pygame.transform.smoothscale(body, rect.size)
        screen.blit(self.image_cache[key], rect)

    def draw_curtain(self, screen, background):
        if background.get("curtain_asset"):
            # Match the full background stretch, including the smaller exploration viewport.
            x, y, w, h = background["curtain_rect"]
            sx, sy = screen.get_width() / 1536, screen.get_height() / 1024
            rect = pygame.Rect(round(x * sx), round(y * sy), round(w * sx), round(h * sy))
            curtain = self.load_image(background["curtain_asset"])
            if curtain is not None:
                screen.blit(pygame.transform.smoothscale(curtain, rect.size), rect)

    def draw_space(
        self,
        screen,
        game,
        mouse_pos,
        *,
        player=None, projection_space=None,
    ):
        """繪製目前探索空間與正式圖片素材。"""

        current_space = projection_space or game.current_space

        space_layout = self.ui_layout[
            "spaces"
        ].get(
            current_space
        )

        if space_layout is None:
            screen.fill(
                (30, 30, 35)
            )
            return {}

        background = space_layout.get(
            "background",
            {}
        )

        background_asset = background.get("asset") if projection_space else self.get_space_background_asset(game, background)
        background_drawn = False
        if not projection_space and current_space == "D2" and game.chapter3_mechanisms.powered:
            # Snap floating-point noise at exact frame boundaries, including 23 → 00.
            index = int((self.d2_phase or 0) + 1e-9) % len(D2_POWER_FRAMES)
            background_drawn = self.draw_background_asset(screen, D2_POWER_FRAMES[index])
        if not background_drawn:
            background_drawn = self.draw_background_asset(screen, background_asset)

        if background_drawn and current_space in ECHO_COVERS:
            target, strips = ECHO_COVERS[current_space]
            if echo_collected(game, target):
                image = self.load_image(background_asset)
                for x, y, width, height, source_x, source_width in strips:
                    patch = image.subsurface((source_x, y, source_width, height))
                    rect = self.scale_rect(screen, dict(x=x, y=y, width=width, height=height))
                    screen.blit(pygame.transform.smoothscale(patch, rect.size), rect)

        if not background_drawn:
            if current_space == "C":
                screen.fill(
                    (218, 218, 215)
                )
                text_color = (40, 40, 45)
            else:
                screen.fill(
                    (50, 53, 62)
                )
                text_color = (225, 225, 230)

            label = background.get(
                "label",
                f"Space {current_space}"
            )

            label_surface = self.font_large.render(
                label,
                True,
                text_color
            )

            screen.blit(
                label_surface,
                label_surface.get_rect(
                    center=(
                        screen.get_width() // 2,
                        40
                    )
                )
            )

        object_rects = {}
        objects = space_layout.get("objects", {})
        # Window props sit behind the curtain. The stand and plant are in front.
        closed = background.get("curtain_asset") and not game.chapter2_time.curtains[current_space]
        entries = objects.items()
        if background.get("curtain_asset") and not projection_space:
            entries = sorted(entries, key=lambda item: "stand" in item[1])
        for object_id, object_layout in entries:
            if echo_collected(game, object_id):
                continue
            if stand := object_layout.get("stand"):
                if projection_space:
                    # Memory scenes keep the original windowsill composition.
                    object_layout = dict(object_layout, draw_rect=object_layout["memory_draw_rect"])
                else:
                    if closed:
                        self.draw_curtain(screen, background)
                    self.draw_plant_stand(screen, stand)
            if object_id == "watering_can" and game.has_item(object_id):
                continue
            if object_id in ("t0_pot", "t3_pot", "t7_pot"):
                state = game.chapter2_time.plant_state(current_space)
                object_layout = dict(object_layout, asset=pot_asset(state))
            if (current_space == LAB_SPACE and object_id in (PALM, "c4_echo_door")
                    and not lab_target_available(game, object_id)):
                continue  # 掌心讀取標示隨探索進度開放
            if object_id == "d_seawater_filter" and not filter_available(game):
                continue
            if object_id in ("ch2_basketball_court", "ch2_retro_door") and not court_revealed(
                    game, player, screen, self.ui_layout, object_id):
                continue
            if object_id == "d67_corner" and not corner_available(game):
                continue
            if object_id == "ch2_retro_pixel" and game.has_event("retro_pixel_found"):
                continue
            if object_id == "ch2_retro_gate" and game.has_event("retro_pixel_found"):
                object_layout = dict(object_layout, asset=object_layout["unlocked_asset"])
            # 尚未發現的物件不繪圖或顯示名稱
            required_event = object_layout.get("visible_after_event")
            if required_event and not game.has_event(required_event):
                continue

            rect = self.scale_rect(
                screen,
                object_layout
            )

            interactive = (object_layout.get("interactive", True) and projection_space is None
                           and not curtain_blocks(game, object_id))
            hovered = interactive and object_id not in ("ch2_retro_pixel", "ch2_retro_door", "ch2_basketball_court", "d67_corner", "d_seawater_filter") and rect.collidepoint(mouse_pos)

            render_mode = object_layout.get(
                "render_mode",
                "normal"
            )

            # 花盆與矮櫃共用點擊區。
            art_rect = self.scale_rect(screen, object_layout["draw_rect"]) if "draw_rect" in object_layout else rect
            if object_id in ("e2_paper", "e2_page"):
                self.draw_item_asset(screen, object_id, rect, padding=0)
            if render_mode == "background" and object_layout.get("draw_background_prop"):
                self.draw_asset(screen, object_layout["asset"], rect)  # 獨立背景素材在角色之前繪製
            elif render_mode != "background":
                asset_drawn = self.draw_asset(
                    screen,
                    object_layout.get(
                        "asset"
                    ),
                    art_rect,
                    remove_white_background=object_layout.get("remove_white_background", False),
                    white_background_threshold=object_layout.get("white_background_threshold", 245),
                    **({"flip_x": True} if object_layout.get("flip_x") else {}),
                )

                if not asset_drawn and interactive:
                    label = object_layout.get("label", object_id)
                    if current_space == WARD and game.day_cycle:
                        day = game.day_cycle
                        label = day.daily_objects.get(object_id, label)
                    color = (
                        (120, 125, 145)
                        if hovered
                        else
                        (78, 82, 95)
                    )

                    self.draw_placeholder_rect(
                        screen,
                        rect,
                        label,
                        color=color,
                        fit_label=current_space == WARD,
                    )

                overlay_asset = object_layout.get(
                    "overlay_asset"
                )

                if overlay_asset:
                    self.draw_asset(
                        screen,
                        overlay_asset,
                        rect,
                        **({"flip_x": True} if object_layout.get("flip_x") else {}),
                    )

            if object_id == "t7_pot" and game.flower_reward_ready():
                gem = pygame.Rect(0, 0, round(art_rect.width * .26), round(art_rect.height * .26))
                gem.center = art_rect.centerx, art_rect.y + round(art_rect.height * 178 / 512)
                self.draw_asset(screen, self.objects["future_fragment"]["ui_asset"], gem)
            if interactive:
                object_rects[object_id] = rect

            if (
                hovered and (current_space != WARD or ward_target_available(game, object_id))
                and render_mode != "background"
            ):
                object_name = self.objects.get(
                    object_id,
                    {}
                ).get(
                    "name",
                    object_id
                )

                name_surface = (
                    self.font_small.render(
                        object_name,
                        True,
                        (255, 245, 180)
                    )
                )

                screen.blit(
                    name_surface,
                    (
                        rect.centerx
                        - name_surface.get_width()
                        // 2,
                        rect.y - 22
                    )
                )

        if projection_space and closed:
            self.draw_curtain(screen, background)

        # 純視覺角色僅繪圖不建立互動範圍
        for decoration in space_layout.get(
            "decorations",
            {}
        ).values():
            event = decoration.get("visible_after_event")
            if event and not game.has_event(event):
                continue
            rect = self.scale_rect(
                screen,
                decoration
            )

            self.draw_decoration(screen, decoration, rect)

        # Hit test the foreground stand before the windowsill beneath it.
        if background.get("curtain_asset"):
            return {key: object_rects[key] for key in space_layout["objects"] if key in object_rects}
        return object_rects


    # ========================================================
    # Hotbar
    # ========================================================

    def get_hotbar_max_offset(self, game):
        visible_slots = self.ui_layout["hotbar"].get("visible_slots", 5)
        return max(0, len(game.inventory) - visible_slots)

    def get_visible_inventory(
        self,
        game,
        hotbar_offset
    ):
        """取得目前Hotbar應顯示的物品。"""

        inventory_display = list(reversed(game.inventory))

        visible_slots = self.ui_layout[
            "hotbar"
        ].get(
            "visible_slots",
            5
        )

        hotbar_offset = max(0, min(hotbar_offset, self.get_hotbar_max_offset(game)))
        return inventory_display[
            hotbar_offset:
            hotbar_offset + visible_slots
        ]


    @cached_property
    def terminal_panel(self):
        return TerminalPanel(self, self.ui_layout["terminal_panel"])

    def draw_hotbar(
        self,
        screen,
        game,
        selected_slot,
        hotbar_offset,
        mouse_pos,
        *,
        top=None,
        terminal_top=None,
    ):
        """在右側資訊面板內繪製道具格與檢視按鈕。"""
        sb_rect = self.get_sidebar_rect(screen)
        pad = 14
        visible_slots = self.ui_layout["hotbar"].get("visible_slots", 5)
        gap = 6
        inner_w = sb_rect.width - pad * 2
        slot_size = max(30 if terminal_top else 34, (inner_w - gap * (visible_slots - 1)) // visible_slots)

        visible_inventory = self.get_visible_inventory(game, hotbar_offset)
        start_x = sb_rect.x + pad
        start_y = sb_rect.y + 195
        if top is not None:
            start_y = max(start_y, top)  # 長目標文字之後保留道具欄間距

        arrow_height = 25
        if terminal_top is not None:
            # 留出固定終端機空間與道具翻頁列
            start_y = top if top is not None else start_y
            arrow_height = 16 if screen.get_height() <= 480 else 19
            available = terminal_top - start_y - arrow_height - 8
            slot_size = min(slot_size, max(24, available))

        slot_rects = []
        for index in range(visible_slots):
            rect = pygame.Rect(
                start_x + index * (slot_size + gap),
                start_y,
                slot_size,
                slot_size
            )
            is_selected = (index == selected_slot)
            pygame.draw.rect(screen, (26, 38, 40), rect, border_radius=3)
            pygame.draw.rect(
                screen,
                (155, 235, 195) if is_selected else (64, 90, 88),
                rect,
                width=2 if is_selected else 1,
                border_radius=3
            )

            num_surf = localized_font("consolas", 11).render(str(index + 1), True, (130, 155, 152))
            screen.blit(num_surf, (rect.x + 4, rect.y + 2))

            if index < len(visible_inventory):
                item_id = visible_inventory[index]
                item_name = self.objects.get(item_id, {}).get("name", item_id)
                if not self.draw_item_asset(screen, item_id, rect, padding=6, game=game):
                    txt = self.font_small.render(item_name[:3], True, (240, 245, 242))
                    screen.blit(txt, txt.get_rect(center=rect.center))

            slot_rects.append(rect)

        total = len([item_id for item_id in game.inventory if item_id != "d_palm"])
        offset = max(0, min(hotbar_offset, self.get_hotbar_max_offset(game)))
        arrows = {"left": None, "right": None}
        if total > visible_slots:
            # 呈現頁面範圍與可用的翻頁方向
            row_y = start_y + slot_size + 5
            for key, label, x, enabled in (
                ("left", "<", start_x, offset > 0),
                ("right", ">", start_x + inner_w - 31, offset + len(visible_inventory) < total),
            ):
                rect = pygame.Rect(x, row_y, 31, arrow_height)
                self.draw_button(screen, label, rect, rect.collidepoint(mouse_pos), enabled=enabled)
                if enabled:
                    arrows[key] = rect
            label = self.font_small.render(
                f"{offset + 1}–{offset + len(visible_inventory)} / {total}", True, (215, 248, 232),
            )
            screen.blit(label, label.get_rect(center=(start_x + inner_w // 2, row_y + arrow_height // 2)))

        return {
            "slots": slot_rects,
            **arrows,
            "visible_items": visible_inventory
        }


    # ========================================================
    # Settings
    # ========================================================

    def draw_settings_overlay(
        self,
        screen,
        mouse_pos,
        volume,
        allow_save=True,
        trial_mode=False,
        allow_load=False,
        autosave_enabled=False,
        language="zh-TW",
        autosave_scope=None,
    ):
        """繪製共用設定Overlay。"""

        screen_width, screen_height = (
            screen.get_size()
        )

        overlay = pygame.Surface(
            (
                screen_width,
                screen_height
            ),
            pygame.SRCALPHA
        )

        overlay.fill(
            (0, 0, 0, 175)
        )

        screen.blit(
            overlay,
            (0, 0)
        )

        modal_width = min(
            490,
            screen_width - 40
        )

        has_save_row = allow_save or trial_mode or allow_load
        modal_height = min(
            460 if has_save_row else 386,
            screen_height - 36
        )

        modal_rect = pygame.Rect(
            (
                screen_width
                - modal_width
            ) // 2,

            (
                screen_height
                - modal_height
            ) // 2,

            modal_width,
            modal_height
        )

        if not self.draw_console_frame(
            screen,
            modal_rect,
            asset_path="assets/素材庫/UI/UI框/控制台框.png",
            corner_ratio=0.22,
            draw_center=True,
            max_border=24,
        ):
            pygame.draw.rect(
                screen,
                (45, 45, 60),
                modal_rect,
                border_radius=12
            )

            pygame.draw.rect(
                screen,
                (235, 235, 240),
                modal_rect,
                width=2,
                border_radius=12
            )

        title_surface = self.font_large.render(
            "系統設定",
            True,
            (255, 220, 130)
        )

        screen.blit(
            title_surface,
            title_surface.get_rect(
                center=(
                    modal_rect.centerx,
                    modal_rect.y + 42
                )
            )
        )

        buttons = {}

        volume_surface = self.font_ui.render(
            f"總音量：{volume}%",
            True,
            (245, 245, 245)
        )

        screen.blit(
            volume_surface,
            (
                modal_rect.x + 35,
                modal_rect.y + 82
            )
        )

        slider_x = modal_rect.x + (205 if get_language() == "en" else 175)
        slider_y = modal_rect.y + 89

        slider_width = (
            modal_rect.right - slider_x - 45
        )

        pygame.draw.rect(
            screen,
            (85, 85, 90),
            (
                slider_x,
                slider_y,
                slider_width,
                10
            ),
            border_radius=5
        )

        fill_width = int(
            slider_width
            * volume
            / 100
        )

        if fill_width > 0:

            pygame.draw.rect(
                screen,
                (130, 200, 140),
                (
                    slider_x,
                    slider_y,
                    fill_width,
                    10
                ),
                border_radius=5
            )

        pygame.draw.circle(
            screen,
            (245, 245, 245),
            (
                slider_x + fill_width,
                slider_y + 5
            ),
            9
        )

        buttons["slider"] = pygame.Rect(
            slider_x,
            slider_y - 10,
            slider_width,
            30
        )

        left, right = modal_rect.left + 40, modal_rect.centerx + 10
        width = modal_rect.width // 2 - 50

        def option(key, label, x, y):
            rect = pygame.Rect(x, modal_rect.top + y, width, 38)
            buttons[key] = rect
            self.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))

        middle = modal_rect.centerx - width // 2
        if autosave_scope == "locked":
            rect = pygame.Rect(middle, modal_rect.top + 128, width, 38)
            self.draw_button(screen, "自動存檔不可用", rect, enabled=False)
        else:
            option("autosave", "自動存檔：開啟" if autosave_enabled else "自動存檔：關閉", middle, 128)
        hint_text = {
            "menu": "僅設定新遊戲的自動存檔預設值，不影響已有存檔。",
            "slot": "僅套用於目前欄位，於指定章節事件自動存檔。",
            "locked": "目前無法變更欄位設定。",
        }.get(autosave_scope, "開啟自動存檔後，將在特定章節事件自動存檔")
        hint = self.font_small.render(hint_text, True, (239, 219, 164))
        if hint.get_width() > modal_rect.width - 32:
            hint = self.scale_image_to_fit(hint, pygame.Rect(0, 0, modal_rect.width - 32, 32))
        screen.blit(hint, hint.get_rect(center=(modal_rect.centerx, modal_rect.top + 190)))
        option("language", "Language: English" if language == "en" else "語言：繁體中文", middle, 215)
        option("tutorial", "新手教學", left, 265)
        option("codex", "結局圖鑑", right, 265)
        if allow_save:
            option("save", "存檔", left if allow_load else middle, 315)
        elif trial_mode:
            notice = self.font_small.render("試玩模式不支援正式存檔", True, (239, 219, 164))
            center = left + width // 2 if allow_load else modal_rect.centerx
            screen.blit(notice, notice.get_rect(center=(center, modal_rect.top + 299)))
        if allow_load:
            option("load", "讀取存檔", right if allow_save or trial_mode else middle, 315)

        buttons["menu"] = pygame.Rect(left, modal_rect.bottom - 70, width, 38)
        buttons["close"] = pygame.Rect(right, modal_rect.bottom - 70, width, 38)

        self.draw_button(
            screen,
            "回到主選單",
            buttons["menu"],
            buttons["menu"].collidepoint(
                mouse_pos
            ),
            bg_color=(90, 90, 105)
        )

        self.draw_button(
            screen,
            "繼續遊戲",
            buttons["close"],
            buttons["close"].collidepoint(
                mouse_pos
            ),
            bg_color=(120, 70, 70)
        )

        return buttons

    # ========================================================
    # Tutorial Guide Modal（從系統設定點開的操作總覽）
    # ========================================================

    def draw_tutorial_guide_overlay(
        self,
        screen,
        mouse_pos
    ):
        """繪製完整操作步驟的新手教學總覽視窗。"""

        screen_width, screen_height = screen.get_size()

        overlay = pygame.Surface(
            (screen_width, screen_height),
            pygame.SRCALPHA
        )
        overlay.fill((0, 0, 0, 185))
        screen.blit(overlay, (0, 0))

        modal_width = min(540, screen_width - 50)
        modal_height = min(430, screen_height - 50)
        modal_rect = pygame.Rect(
            (screen_width - modal_width) // 2,
            (screen_height - modal_height) // 2,
            modal_width,
            modal_height
        )

        pygame.draw.rect(
            screen,
            (16, 24, 28),
            modal_rect.inflate(-16, -16),
            border_radius=8
        )
        if not self.draw_console_frame(
            screen,
            modal_rect,
            asset_path="assets/素材庫/UI/UI框/控制台框.png",
            corner_ratio=0.22,
            draw_center=False,
            max_border=22,
        ):
            pygame.draw.rect(
                screen,
                (38, 42, 56),
                modal_rect,
                border_radius=12
            )
            pygame.draw.rect(
                screen,
                (225, 225, 235),
                modal_rect,
                width=2,
                border_radius=12
            )

        title_surface = self.font_large.render(
            "新手教學・操作說明",
            True,
            (255, 220, 130)
        )
        screen.blit(
            title_surface,
            title_surface.get_rect(
                center=(modal_rect.centerx, modal_rect.y + 30)
            )
        )

        steps = [
            ("1. 角色移動", "使用 WASD 鍵，或直接點擊地板移動"),
            ("2. 互動標記", "點擊上方「互動標記」可顯示全部可互動物件（關閉時靠近才顯示）"),
            ("3. 調查物件", "靠近可互動物件時，按 [E] 鍵進行調查"),
            ("4. 檢視道具", "點擊右側道具欄（或按數字鍵 / Enter）查看物品"),
            ("5. 道具圖鑑", "點擊上方「道具圖鑑」查看已收集的物品詳情"),
        ]

        y = modal_rect.y + 62
        for step_title, step_desc in steps:
            t_surf = self.font_ui.render(step_title, True, (150, 205, 255))
            if get_language() == "en":
                from ui.dialogue_ui import wrap_text
                font = self.story_dialogue_box.font(14)
                screen.blit(t_surf, (modal_rect.x + 36, y))
                for i, row in enumerate(wrap_text(step_desc, font, modal_rect.width - 84)):
                    screen.blit(font.render(row, True, (235, 238, 245)),
                                (modal_rect.x + 54, y + 23 + 17*i))
                y += 59
                continue
            d_surf = self.font_small.render(step_desc, True, (235, 238, 245))
            screen.blit(t_surf, (modal_rect.x + 36, y))
            screen.blit(d_surf, (modal_rect.x + 54, y + 23))
            y += 53

        close_rect = pygame.Rect(
            modal_rect.centerx - 70,
            modal_rect.bottom - 54,
            140,
            38
        )
        self.draw_button(
            screen,
            "我知道了",
            close_rect,
            close_rect.collidepoint(mouse_pos),
            bg_color=(70, 110, 155)
        )

        return {"close": close_rect}

    # ========================================================
    # GM 跳關畫面
    # ========================================================

    def draw_gm_skip_screen(self, screen, mouse_pos, selected_chapter=1):
        """繪製測試模式「GM 跳關」選單畫面。"""
        sw, sh = screen.get_size()
        screen.fill((12, 20, 22))

        margin = max(16, self.scale_x(screen, 22))
        frame_rect = pygame.Rect(margin, margin, sw - margin * 2, sh - margin * 2)
        pygame.draw.rect(screen, (16, 26, 28), frame_rect, border_radius=4)
        pygame.draw.rect(screen, (62, 92, 90), frame_rect, width=1, border_radius=4)

        pad_x = frame_rect.x + max(24, self.scale_x(screen, 32))
        cur_y = frame_rect.y + max(22, self.scale_y(screen, 26))

        # 1. 頂部標題區塊
        icon_box = pygame.Rect(pad_x, cur_y, 50, 50)
        pygame.draw.rect(screen, (24, 42, 42), icon_box, border_radius=4)
        pygame.draw.rect(screen, (105, 165, 155), icon_box, width=1, border_radius=4)
        self.draw_shared_ui_asset(screen, "icons.gm", icon_box.inflate(-10, -10))

        sub_tag = self.font_small.render("測 試 模 式", True, (150, 185, 180))
        title_font = localized_font("microsoftjhenghei", 30, bold=True)
        title_surf = title_font.render("GM 跳關", True, (242, 248, 246))
        screen.blit(sub_tag, (icon_box.right + 14, cur_y - 2))
        screen.blit(title_surf, (icon_box.right + 14, cur_y + 18))

        cur_y += 66
        desc_surf = self.font_small.render(
            "選擇關卡即可試玩。試玩進度不會寫入存檔。",
            True,
            (185, 205, 202)
        )
        screen.blit(desc_surf, (pad_x, cur_y))

        # 第四章按路線分頁以容納測試點
        cur_y += 34
        buttons = {"chapters": {}, "stages": [], "back": None}
        ch_names = ("第一章", "第二章", "第三章", "第四章 A", "第四章 B", "第四章 C", "回聲門", "最終分支", "彩蛋")
        tab_h = 34
        tab_gap = 5
        tab_w = min(self.scale_x(screen, 92), (frame_rect.right - pad_x - 32 + tab_gap) // len(ch_names) - tab_gap)

        for ch, label in enumerate(ch_names, 1):
            tab_rect = pygame.Rect(pad_x + (ch - 1) * (tab_w + tab_gap), cur_y, tab_w, tab_h)
            is_active = (ch == selected_chapter)
            self._draw_styled_menu_button(
                screen,
                label,
                tab_rect,
                hovered=tab_rect.collidepoint(mouse_pos),
                bg_color=(34, 62, 58) if is_active else (22, 34, 36),
                border_color=(135, 225, 190) if is_active else (66, 92, 90),
                text_color=(215, 252, 232) if is_active else (175, 195, 192)
            )
            buttons["chapters"][ch] = tab_rect

        # 3. 各章節關卡卡片資料
        # 兩個跳關介面共用第三章節點清單
        spaces = self.ui_layout.get("spaces", {})
        ward = "assets/素材庫/第三章/過場動畫/Scene18_網站病房.jpg"
        d3_background = spaces.get("D3", {}).get("background", {})
        chapter3_cards = {
            "chapter3_bridge": ("第三章開場", BRIDGE_BACKGROUND),
            "chapter3_d1_free": ("調查水龍頭與呼吸器", spaces.get("D1", {}).get("background", {}).get("asset")),
            "chapter3_d2_initial": ("調查水槽與發電機", spaces.get("D2", {}).get("background", {}).get("asset")),
            "chapter3_d3_initial": ("調查排水輪與白門", d3_background.get("asset")),
            "chapter3_choices": ("直接進入病床前三選項", ward),
            "chapter3_c": ("Scene 18 · 轉身離開", ENDINGS["bad_end_01"]["art"]),
            "chapter3_count_start": ("從 85 開始", ward),
            "chapter3_final_choice": ("直接測試三個最終選項", ward),
            "chapter3_d3_ready": ("已供電，可手動開門", d3_background.get("variants", {}).get("d_power_ready")),
        }
        chapter_stages = {
            1: [
                {
                    "id": "ch1_intro",
                    "title": "序章",
                    "desc": "從第一段劇情開始",
                    "thumb": "assets/素材庫/UI/主選單插畫.png",
                    "enabled": True
                },
                {
                    "id": "ch1_space_a",
                    "title": "空間 A · 病房",
                    "desc": "探索起點",
                    "thumb": self.ui_layout.get("spaces", {}).get("A", {}).get("background", {}).get("asset"),
                    "enabled": True
                },
                {
                    "id": "ch1_space_b",
                    "title": "空間 B · 工作區",
                    "desc": "調查工作檯",
                    "thumb": self.ui_layout.get("spaces", {}).get("B", {}).get("background", {}).get("asset"),
                    "enabled": True
                },
                {
                    "id": "ch1_space_c",
                    "title": "空間 C · 出口密碼",
                    "desc": "已取得兩塊密碼碎片",
                    "thumb": self.ui_layout.get("spaces", {}).get("C", {}).get("background", {}).get("asset"),
                    "enabled": True
                },
            ],
            2: [
                {
                    "id": "ch2_corridor",
                    "title": "白色通道",
                    "desc": "第二章開場",
                    "thumb": self.ui_layout.get("spaces", {}).get("CH2_CORRIDOR", {}).get("background", {}).get("asset"),
                    "enabled": True
                },
                {
                    "id": "ch2_t0",
                    "title": "T+0·現在",
                    "desc": "調查病房內的日記與線索",
                    "thumb": self.ui_layout.get("spaces", {}).get("T0", {}).get("background", {}).get("asset"),
                    "enabled": True
                },
                {
                    "id": "ch2_t7",
                    "title": "T+7·未來",
                    "desc": "尋找遺留的信件與刻痕",
                    "thumb": self.ui_layout.get("spaces", {}).get("T7", {}).get("background", {}).get("asset"),
                    "enabled": True
                },
                {
                    "id": "ch2_t3",
                    "title": "T-3·過去",
                    "desc": "探索過去的病房線索",
                    "thumb": self.ui_layout.get("spaces", {}).get("T3", {}).get("background", {}).get("asset"),
                    "enabled": True
                },
            ] + [
                {"id": key, "title": label, "desc": "使花盛開", "enabled": True,
                 "thumb": self.objects["seed_bag"]["ui_asset"]}
                for key, label in DEV_PRESETS["Chapter 2"] if key.startswith("chapter2_flower_")
            ],
            3: [
                {"id": preset_id, "title": label, "desc": chapter3_cards[preset_id][0],
                 "thumb": chapter3_cards[preset_id][1], "enabled": True}
                for preset_id, label in DEV_PRESETS["Chapter 3"]
            ],
            4: [
                {"id": key, "title": label, "desc": "", "thumb": None, "enabled": True}
                for key, label in DEV_PRESETS["Chapter 4"]
            ],
            5: [
                {"id": key, "title": label, "desc": "", "thumb": None, "enabled": True}
                for key, label in DEV_PRESETS["Chapter 4 B"]
            ],
            6: [
                {"id": key, "title": label, "desc": "", "thumb": None, "enabled": True}
                for key, label in DEV_PRESETS["Chapter 4 C"]
            ],
            7: [
                {"id": key, "title": label, "desc": "", "thumb": None, "enabled": True}
                for key, label in DEV_PRESETS["Chapter 4 Echo"]
            ],
            8: [
                {"id": key, "title": label, "desc": "", "thumb": None, "enabled": True}
                for key, label in DEV_PRESETS["Chapter 4 Final"]
            ],
            9: [
                {"id": key, "title": label, "enabled": True}
                for key, label in DEV_PRESETS["彩蛋"]
            ],
        }

        # 4. 繪製 2×2 關卡卡片網格
        cur_y += tab_h + 18
        grid_w = frame_rect.right - 32 - pad_x
        col_gap = 16
        row_gap = 14
        card_w = (grid_w - col_gap) // 2
        card_h = max(72, self.scale_y(screen, 82))

        stages = chapter_stages.get(selected_chapter, [])
        columns = 3 if selected_chapter >= 4 else 2
        if selected_chapter == 9:
            columns = 2
        if selected_chapter >= 2:
            # 多列測試點保留底部返回按鈕空間
            row_gap = 4
            col_gap = 8
            card_w = (grid_w - col_gap * (columns - 1)) // columns
            rows = (len(stages) + columns - 1) // columns
            card_h = (frame_rect.bottom - 68 - cur_y - row_gap * (rows - 1)) // rows
            if selected_chapter == 9:
                card_h = min(card_h, self.scale_y(screen, 82))
        for idx, stage in enumerate(stages):
            row, col = divmod(idx, columns)
            card_rect = pygame.Rect(
                pad_x + col * (card_w + col_gap),
                cur_y + row * (card_h + row_gap),
                card_w,
                card_h
            )
            enabled = stage["enabled"]
            hovered = enabled and card_rect.collidepoint(mouse_pos)
            if selected_chapter >= 4:
                pygame.draw.rect(screen, (52, 82, 87) if hovered else (25, 42, 48), card_rect)
                title = self.font_small.render(stage["title"], True, (235, 242, 245))
                inner = card_rect.inflate(-8, -4)
                if title.get_width() > inner.width or title.get_height() > inner.height:
                    title = self.scale_image_to_fit(title, inner)
                screen.blit(title, title.get_rect(center=card_rect.center))
                buttons["stages"].append((card_rect, stage["id"]))
                continue

            fill = (30, 52, 50) if hovered else ((22, 36, 38) if enabled else (18, 25, 27))
            border = (145, 225, 190) if hovered else ((74, 108, 105) if enabled else (46, 62, 62))
            pygame.draw.rect(screen, fill, card_rect, border_radius=4)
            pygame.draw.rect(screen, border, card_rect, width=1, border_radius=4)

            # 左側縮圖框
            thumb_h = max(1, card_h - 16)
            thumb_w = int(thumb_h * 1.35)
            thumb_rect = pygame.Rect(card_rect.x + 8, card_rect.y + 8, thumb_w, thumb_h)
            pygame.draw.rect(screen, (14, 22, 24), thumb_rect, border_radius=2)
            if not (stage["thumb"] and self.draw_asset(screen, stage["thumb"], thumb_rect)):
                self._draw_menu_icon(screen, "start", thumb_rect, (95, 135, 130))
            pygame.draw.rect(screen, (68, 98, 95), thumb_rect, width=1, border_radius=2)

            # 右側文字
            text_x = thumb_rect.right + 14
            st_title = localized_font("microsoftjhenghei", 18, bold=True).render(
                stage["title"],
                True,
                (242, 248, 246) if enabled else (120, 135, 135)
            )
            st_desc = self.font_small.render(
                stage["desc"],
                True,
                (165, 195, 190) if enabled else (95, 110, 110)
            )
            if selected_chapter in (2, 3) or get_language() == "en":
                text_width = card_rect.right - text_x - 8
                line_height = (card_h - 8) // 2
                for index, line in enumerate((st_title, st_desc)):
                    area = pygame.Rect(text_x, card_rect.y + 4 + index * line_height, text_width, line_height)
                    if line.get_width() > area.width or line.get_height() > area.height:
                        line = self.scale_image_to_fit(line, area)
                    screen.blit(line, line.get_rect(midleft=area.midleft))
            else:
                screen.blit(st_title, (text_x, card_rect.y + 14))
                screen.blit(st_desc, (text_x, card_rect.y + 42))

            if enabled:
                buttons["stages"].append((card_rect, stage["id"]))

        # 5. 右下角「返回」按鈕
        back_w = 104
        back_h = 38
        back_rect = pygame.Rect(
            frame_rect.right - 32 - back_w,
            frame_rect.bottom - 22 - back_h,
            back_w,
            back_h
        )
        self._draw_styled_menu_button(
            screen,
            "返回",
            back_rect,
            hovered=back_rect.collidepoint(mouse_pos),
            bg_color=(24, 38, 38),
            border_color=(78, 108, 105),
            icon_type="load",
            icon_asset="assets/素材庫/主選單/icon_back.png"
        )
        buttons["back"] = back_rect

        return buttons

    # ========================================================
    # 結局圖鑑畫面
    # ========================================================

    def _draw_lock_icon(self, screen, rect):
        """繪製未解鎖結局卡片左側的紅鎖頭圖示。"""
        cx, cy = rect.center
        # 鎖環（銀灰色圓弧）
        shackle_rect = pygame.Rect(cx - 7, cy - 12, 14, 14)
        pygame.draw.arc(screen, (150, 162, 165), shackle_rect, 0, 3.1416, 3)
        pygame.draw.line(screen, (150, 162, 165), (shackle_rect.left + 1, cy - 5), (shackle_rect.left + 1, cy - 1), 3)
        pygame.draw.line(screen, (150, 162, 165), (shackle_rect.right - 2, cy - 5), (shackle_rect.right - 2, cy - 1), 3)
        # 鎖身（暗紅色方塊）
        body_rect = pygame.Rect(cx - 10, cy - 2, 20, 16)
        pygame.draw.rect(screen, (135, 58, 62), body_rect, border_radius=3)
        pygame.draw.rect(screen, (185, 90, 95), body_rect, width=1, border_radius=3)
        # 鎖孔
        pygame.draw.circle(screen, (42, 20, 22), (cx, cy + 5), 2)
        pygame.draw.line(screen, (42, 20, 22), (cx, cy + 5), (cx, cy + 10), 2)

    def draw_ending_codex_screen(self, screen, game, mouse_pos):
        """繪製主選單「結局圖鑑」畫面（無右上角按鈕）。"""
        sw, sh = screen.get_size()
        screen.fill((12, 20, 22))

        margin = max(16, self.scale_x(screen, 22))
        frame_rect = pygame.Rect(margin, margin, sw - margin * 2, sh - margin * 2)
        pygame.draw.rect(screen, (16, 26, 28), frame_rect, border_radius=4)
        pygame.draw.rect(screen, (62, 92, 90), frame_rect, width=1, border_radius=4)

        pad_x = frame_rect.x + max(24, self.scale_x(screen, 32))
        cur_y = frame_rect.y + max(22, self.scale_y(screen, 26))

        unlocked_set = getattr(game, "unlocked_endings", set())
        endings = [{"id": key, "title": f"{item['tag']} · {item['title']}",
                    "desc": item["description"], "unlocked": key in unlocked_set}
                   for key, item in ENDINGS.items()
                   if not (key == "water_world" and getattr(game, "demo_mode", False))]
        buttons = {}

        unlocked_count = sum(1 for item in endings if item["unlocked"])

        # 1. 左上角標題區塊（不繪製右上角按鈕）
        icon_box = pygame.Rect(pad_x, cur_y, 50, 50)
        pygame.draw.rect(screen, (24, 42, 42), icon_box, border_radius=4)
        pygame.draw.rect(screen, (105, 165, 155), icon_box, width=1, border_radius=4)
        if not self.draw_asset(screen, "assets/素材庫/UI/UI圖示/道具圖鑑.png", icon_box.inflate(-10, -10)):
            self._draw_menu_icon(screen, "codex", icon_box, (165, 245, 205))

        sub_tag = self.font_small.render(
            translate("已解鎖 {count} / {total}").format(count=unlocked_count, total=len(endings)),
            True, (175, 215, 200)
        )
        title_font = localized_font("microsoftjhenghei", 30, bold=True)
        title_surf = title_font.render("結局圖鑑", True, (242, 248, 246))
        screen.blit(sub_tag, (icon_box.right + 14, cur_y - 2))
        screen.blit(title_surf, (icon_box.right + 14, cur_y + 18))

        # 標題下方分隔線
        cur_y += 66
        pygame.draw.line(
            screen,
            (54, 80, 78),
            (pad_x, cur_y),
            (frame_rect.right - 32, cur_y),
            1
        )

        # 2. 繪製 2 欄 × 3 列（共 5 張）結局卡片
        cur_y += 20
        grid_w = frame_rect.right - 32 - pad_x
        col_gap = 18
        row_gap = 14
        card_w = (grid_w - col_gap) // 2
        card_h = max(68, self.scale_y(screen, 104 if get_language() == "en" else 76))

        for idx, item in enumerate(endings):
            col = idx % 2
            row = idx // 2
            card_rect = pygame.Rect(
                pad_x + col * (card_w + col_gap),
                cur_y + row * (card_h + row_gap),
                card_w,
                card_h
            )
            unlocked = item["unlocked"]
            hovered = unlocked and card_rect.collidepoint(mouse_pos)

            if unlocked:
                fill = (28, 48, 46) if hovered else (22, 36, 38)
                border = (140, 220, 185) if hovered else (76, 112, 108)
                pygame.draw.rect(screen, fill, card_rect, border_radius=3)
                pygame.draw.rect(screen, border, card_rect, width=1, border_radius=3)

                thumbnail_rect = pygame.Rect(
                    card_rect.x + 12,
                    card_rect.centery - min(26, card_rect.height // 3),
                    min(96, max(68, card_rect.width // 5)),
                    min(52, card_rect.height - 20),
                )
                text_x = thumbnail_rect.right + 14

                buttons[item["id"]] = card_rect
                pygame.draw.rect(screen, (10, 18, 19), thumbnail_rect, border_radius=3)
                art = self.load_image(ENDINGS[item["id"]].get("art"))
                if get_language() == "en" and item["id"] == "bad_end_01" and art:
                    art = art.subsurface((0, 0, art.get_width(), 100))
                if art is not None and art.get_width() > 0 and art.get_height() > 0:
                    crop = thumbnail_rect.fit(art.get_rect())
                    crop.center = art.get_rect().center
                    preview = pygame.transform.smoothscale(art.subsurface(crop), thumbnail_rect.size)
                    screen.blit(preview, thumbnail_rect)
                else:
                    self._draw_menu_icon(screen, "codex", thumbnail_rect, (165, 245, 205))
                pygame.draw.rect(screen, (95, 155, 145), thumbnail_rect, width=1, border_radius=3)

                if get_language() == "en":
                    from ui.dialogue_ui import wrap_text
                    entry = ENDINGS[item["id"]]
                    width = card_rect.right - text_x - 8
                    font = self.story_dialogue_box.font(13)
                    summary = "木筏離開了機房。" if item["id"] == "water_world" else item["desc"]
                    rows = wrap_text(summary, font, width)
                    for label, style, top, color in [
                        (entry["tag"], font, 6, (152, 218, 199)),
                        (entry["title"], self.story_dialogue_box.font(17), 24, (242, 248, 246)),
                        *((row, font, 47 + i*16, (185, 211, 202)) for i, row in enumerate(rows)),
                    ]:
                        surface = style.render(label, True, color)
                        if surface.get_width() > width:
                            surface = self.scale_image_to_fit(surface, pygame.Rect(0, 0, width, 20))
                        screen.blit(surface, (text_x, card_rect.y + top))
                    continue
                t_surf = localized_font("microsoftjhenghei", 18, bold=True).render(
                    item["title"], True, (242, 248, 246)
                )
                d_surf = self.font_small.render(item["desc"], True, (170, 200, 195))
                if item["id"] == "water_world":
                    # 圖鑑卡片使用短摘要，詳情頁保留完整換行描述。
                    d_surf = self.font_small.render("木筏離開了機房。", True, (170, 200, 195))
                    if t_surf.get_width() > card_rect.right - text_x - 8:
                        t_surf = self.scale_image_to_fit(t_surf, pygame.Rect(0, 0, card_rect.right - text_x - 8, 23))
                if item["id"] in ENDINGS:
                    # 新結局字幕限定在卡片文字區內
                    width = card_rect.right - text_x - 8
                    if d_surf.get_width() > width:
                        d_surf = self.scale_image_to_fit(d_surf, pygame.Rect(0, 0, width, 20))
                if t_surf.get_width() > width:
                    t_surf = self.scale_image_to_fit(t_surf, pygame.Rect(0, 0, width, 23))
                screen.blit(t_surf, (text_x, card_rect.y + 13))
                screen.blit(d_surf, (text_x, card_rect.y + 41))
            else:
                locked_img = None if get_language() == "en" else self.load_image("assets/素材庫/UI/ending-detail_未解鎖_停用.png")
                if locked_img is not None:
                    trimmed = locked_img.get_bounding_rect()
                    if trimmed.width > 0 and trimmed.height > 0:
                        locked_img = locked_img.subsurface(trimmed)
                    scaled_locked = pygame.transform.smoothscale(locked_img, card_rect.size)
                    screen.blit(scaled_locked, card_rect.topleft)
                else:
                    pygame.draw.rect(screen, (19, 29, 31), card_rect, border_radius=3)
                    pygame.draw.rect(screen, (52, 74, 72), card_rect, width=1, border_radius=3)
                    left_icon_rect = pygame.Rect(card_rect.x + 18, card_rect.centery - 18, 36, 36)
                    text_x = left_icon_rect.right + 18
                    self._draw_lock_icon(screen, left_icon_rect)
                    lock_lbl = self.font_small.render("未解鎖", True, (130, 155, 152))
                    q_surf = localized_font("microsoftjhenghei", 20, bold=True).render(
                        "？？？", True, (220, 232, 230)
                    )
                    screen.blit(lock_lbl, (text_x, card_rect.y + 13))
                    screen.blit(q_surf, (text_x, card_rect.y + 38))

        # 3. 右下角「返回」按鈕
        back_w = 104
        back_h = 38
        back_rect = pygame.Rect(
            frame_rect.right - 32 - back_w,
            frame_rect.bottom - 22 - back_h,
            back_w,
            back_h
        )
        self._draw_styled_menu_button(
            screen,
            "返回",
            back_rect,
            hovered=back_rect.collidepoint(mouse_pos),
            bg_color=(24, 38, 38),
            border_color=(78, 108, 105),
            icon_type="load"
        )

        return dict(buttons, back=back_rect)

    # ========================================================
    # Codex 暫時畫面
    # ========================================================

    def draw_codex_placeholder(
        self,
        screen,
        mouse_pos
    ):
        """正式Codex接入前的暫時畫面。"""

        screen.fill(
            (25, 25, 35)
        )

        title = self.font_title.render(
            "圖鑑",
            True,
            (245, 245, 245)
        )

        screen.blit(
            title,
            title.get_rect(
                center=(
                    screen.get_width() // 2,
                    80
                )
            )
        )

        message = self.font_ui.render(
            "Codex UI 將於後續接入",
            True,
            (180, 180, 190)
        )

        screen.blit(
            message,
            message.get_rect(
                center=(
                    screen.get_width() // 2,
                    screen.get_height() // 2
                )
            )
        )

        back_rect = pygame.Rect(
            30,
            screen.get_height() - 65,
            120,
            40
        )

        self.draw_button(
            screen,
            "返回",
            back_rect,
            back_rect.collidepoint(
                mouse_pos
            )
        )

        return back_rect
