"""存檔管理。只讀取欄位摘要，所有操作交由 SaveController。"""
from datetime import datetime
from localization import get_language, translate
import logging
from types import SimpleNamespace

import pygame

from controllers.frame_sequence import BRIDGE_BACKGROUND
from game_states import SPACE
from managers.ending_manager import ENDINGS
from mechanisms.chapter3.chapter3_mechanisms import Chapter3Mechanisms
from story import chapter4_story as ch4, final_story, water_ending
from story.echo_story import ECHO_BACKGROUNDS
from ui.dialogue_ui import wrap_text
from story.chapter3_story import BAD_END
from ui.frame_renderer import FrameRenderer


ENDING_SCENES = {
    ch4.GOOD_END: "tomorrow", ch4.COMPLETE: "tomorrow",
    ch4.B_END: "first_day", ch4.B_COMPLETE: "first_day",
    final_story.C_TRUE_END: "one_hundred_one", final_story.D_HIDDEN_END: "world_zero",
    BAD_END: "bad_end_01",
    **final_story.ENDINGS_BY_SCENE, water_ending.END: "water_world",
}
CHAPTER_FOUR = ch4.ROUTE_A_SCENES | ch4.ROUTE_B_SCENES | ch4.ROUTE_C_SCENES
DAY_WARD = "assets/素材庫/第四章/原始場景/三〇七病房_白天過場.png"
CHAPTERS = ("第一章", "第二章", "第三章", "第四章")
REPRESENTATIVES = ("A", "CH2_CORRIDOR", "D1", "C4_LAB")
ROOM_NAMES = {
    "A": "空間 A 病房", "B": "空間 B 工作區", "C": "空間 C 純白房間",
    "T0": "T+0 現在", "T7": "T+7 未來", "T3": "T-3 過去", "CH2_CORRIDOR": "白色通道",
    "D1": "D1 病房", "D2": "D2 機房", "D3": "D3 走廊",
}
TITLES = {"new": "開始新遊戲", "load": "讀取進度", "save": "儲存進度"}


def room_chapter(room):
    if room in ("A", "B", "C"):
        return 1
    if room.startswith(("CH2_", "T")):
        return 2
    return 3 if room.startswith("D") else 4


def saved_time(metadata):
    try:
        return datetime.fromisoformat(metadata["saved_at"]).strftime("%m/%d %H:%M")
    except (ValueError, KeyError, TypeError):
        return ""


class ConsoleFrame(FrameRenderer):
    """保留邊中央的燈條，只延伸兩側金屬。"""

    @staticmethod
    def _scale(source, size, source_insets, destination_insets):
        result = FrameRenderer._scale(source, size, source_insets, destination_insets)
        if result is None:
            return None
        x, y = source_insets[:2]
        w, h = destination_insets[:2]
        sw, sh = source.get_size()
        dw, dh = size
        for vertical in (False, True):
            length, edge, dest, border = (sh, y, dh, h) if vertical else (sw, x, dw, w)
            start = round(length * .30)
            half = round((length / 2 - start) * border / edge)
            src = (edge, start, length - start, length - edge)
            dst = (border, dest // 2 - half, dest // 2 + half, dest - border)
            for i in range(3):
                a, b = src[i + 1] - src[i], dst[i + 1] - dst[i]
                for opposite in (False, True):
                    if vertical:
                        region = (sw - x if opposite else 0, src[i], x, a)
                        target = pygame.Rect(dw - w if opposite else 0, dst[i], w, b)
                    else:
                        region = (src[i], sh - y if opposite else 0, a, y)
                        target = pygame.Rect(dst[i], dh - h if opposite else 0, b, h)
                    result.fill((0, 0, 0, 0), target)
                    result.blit(pygame.transform.smoothscale(source.subsurface(region), target.size), target)
        return result


class SaveUI:
    INK = (240, 245, 232)
    SOFT = (175, 207, 199)
    GOLD = (249, 209, 142)

    def __init__(self, game_ui):
        self.game_ui = game_ui
        self.frames = FrameRenderer()
        self.console = ConsoleFrame(limit=12)
        self.thumbnails = {}
        self.thumbnail_language = get_language()
        self.missing = set()

    def _rect(self, screen, x, y, width, height):
        return self.game_ui.scale_rect(screen, dict(x=x, y=y, width=width, height=height))

    def _font(self, screen, size):
        if "story_dialogue" not in self.game_ui.ui_layout:
            return self.game_ui.font_small
        return self.game_ui.story_dialogue_box.font(round(size * screen.get_width() / 800))

    def _text(self, screen, text, box, size, color=None, align="center"):
        text = translate(text)
        font = self._font(screen, size)
        if get_language() != "en" and font.size(text)[0] > box.width:
            text = wrap_text(text, font, box.width - font.size("…")[0])[0] + "…"
        label = font.render(text, True, color or self.INK)
        if get_language() == "en" and not box.contains(label.get_rect(center=box.center)):
            label = self.game_ui.scale_image_to_fit(label, box)
        screen.blit(label, label.get_rect(**{align: getattr(box, align)}))

    def _asset(self, key):
        path, _ = self.game_ui._get_shared_ui_asset(key, "normal", "normal", 255)
        return self.game_ui.load_image(path)

    def _frame(self, screen, rect, name, cut, edge, *, focus=False, hover=False):
        image = self._asset("frames." + name)
        fill = {"console": "#111c26", "save_slot": "#0d171c", "warning": "#382722"}.get(name, "#12262b")
        pygame.draw.rect(screen, fill, rect, border_radius=6)
        if image:
            # 四角保持原比例，長邊只延展中段。
            x, y = (round(n * cut) for n in image.get_size())
            h = self.game_ui.scale_y(screen, edge)
            w = round(h * x / y)
            renderer = self.console if name == "console" else self.frames
            renderer.draw_nine_slice(screen, image, rect, (x, y, x, y), (w, h, w, h))
        if hover or focus:
            tint = (21, 35, 28) if hover else (12, 13, 5)
            screen.fill(tint, rect.inflate(-6, -6), pygame.BLEND_RGB_ADD)
        if focus:
            pygame.draw.rect(screen, self.GOLD, rect.inflate(4, 4), 2, border_radius=7)

    def _background(self, room, info):
        bg = self.game_ui.ui_layout.get("spaces", {}).get(room, {}).get("background", {})
        snapshot = SimpleNamespace(current_space=room, has_event=info.get("story_events", []).__contains__,
                                   has_item=info.get("inventory", []).__contains__)
        state = info.get("chapter3_mechanisms")
        if state:
            snapshot.chapter3_mechanisms = Chapter3Mechanisms(
                **{k: state[k] for k in ("drain_open", "tank_drained", "tap_open")})
        return self.game_ui.get_space_background_asset(snapshot, bg)

    def location(self, info):
        """以場景優先辨認結局及章末，舊檔才使用文字摘要推斷。"""
        meta = info["metadata"]
        room = info.get("current_space") or meta.get("space")
        name = str(meta.get("space_name") or "")
        scene = info.get("current_scene") or name
        spaces = self.game_ui.ui_layout.get("spaces", {})
        if not isinstance(room, str) or room not in spaces:
            room = next((k for k, v in spaces.items() if name and name in
                         (k, v["background"].get("label"), ROOM_NAMES.get(k),
                          self.game_ui.levels.get(k, {}).get("name"))), None)
        ending = ENDING_SCENES.get(scene)
        if ending:
            entry = ENDINGS[ending]
            # 前兩個結局沒有獨立 art，沿用結局對話的實際背景。
            art = entry.get("art") or (DAY_WARD if ending == "first_day" else self._background("C4_WARD", info))
            return "結局 · " + entry["title"], art
        if scene in (ch4.LEGACY_ENTRY, ch4.B_PENDING, ch4.C_PENDING):
            return "第三章 · 已完成", self._background("D3", info)
        if scene in ECHO_BACKGROUNDS:
            return "第四章 · 回聲門", ECHO_BACKGROUNDS[scene]
        if scene in ("chapter_1_end", "chapter_2_end", "chapter_3_end"):
            chapter = int(scene[8])
            return CHAPTERS[chapter - 1] + " · 已完成", self._background(("C", "T3", "D3")[chapter - 1], info)
        if info.get("game_state") != SPACE:
            if scene == "intro" and not room:
                return "序章 · 三〇七病房", "assets/序章/2.png"
            if scene == "scene_15":
                return "第三章 · 數字橋", BRIDGE_BACKGROUND
        if scene == water_ending.SCENE:
            return "第三章 · 瘋狂水世界", ENDINGS["water_world"]["art"]
        if room:
            chapter = room_chapter(room)
            label = (ROOM_NAMES.get(room) or spaces[room]["background"].get("label")
                     or self.game_ui.levels.get(room, {}).get("name") or name or room)
            return CHAPTERS[chapter - 1] + " · " + label, self._background(room, info)
        chapter = info.get("chapter") or meta.get("chapter")
        if scene in CHAPTER_FOUR:
            chapter = 4
        elif scene.startswith(("scene_16", "scene_17", "scene_18", "scene_19", "chapter_3")):
            chapter = 3
        elif scene.startswith(("scene_09", "scene_10", "scene_11", "scene_12", "scene_13", "scene_14")):
            chapter = 2
        elif scene.startswith("scene_0"):
            chapter = 1
        if type(chapter) is not int or chapter not in (1, 2, 3, 4):
            chapter = next((n for n, title in enumerate(CHAPTERS, 1)
                            if meta.get("chapter_name") in (title, f"Chapter {n}")), None)
        if chapter:
            representative = REPRESENTATIVES[chapter - 1]
            if scene in ch4.ROUTE_B_SCENES:
                representative = "C4_WARD"
            elif scene in final_story.ZERO_SCENES:
                representative = "C4_ZERO"
            detail = name if name and name != info.get("current_scene") and not name.isascii() else "劇情進度"
            return CHAPTERS[chapter - 1] + " · " + detail, self._background(representative, info)
        return (name if name and not name.isascii() else "未知位置"), None

    def _preview(self, screen, rect, info, path):
        self._frame(screen, rect, "save_slot", .25, 7)
        inset = self.game_ui.scale_y(screen, 8)
        inner = rect.inflate(-2 * inset, -2 * inset)
        image = self.game_ui.load_image(path)
        if image is None:
            if info["exists"]:
                key = (info.get("current_scene"), info.get("current_space"), path)
                if key not in self.missing:
                    logging.warning("Missing save background %s", key)
                    self.missing.add(key)
            icon = self._asset("icons.warning" if info["status"] == "CORRUPTED" else "icons.save")
            if icon:
                scaled = self.game_ui.scale_image_to_fit(icon, inner)
                screen.blit(scaled, scaled.get_rect(center=inner.center))
            return
        room = info.get("current_space")
        bg = self.game_ui.ui_layout["spaces"].get(room, {}).get("background", {})
        curtains = (info.get("chapter2_time") or {}).get("curtains", {})
        closed = bool(bg.get("curtain_asset") and bg.get("asset") == path and curtains.get(room) is False)
        key = (path, inner.size, bg["curtain_asset"]) if closed else (path, inner.size)
        if self.thumbnail_language != get_language():
            self.thumbnails.clear()
            self.thumbnail_language = get_language()
        if key not in self.thumbnails:
            if len(self.thumbnails) >= 48:
                self.thumbnails.pop(next(iter(self.thumbnails)))
            if closed:
                image = image.copy()
                self.game_ui.draw_curtain(image, bg)
            crop = inner.fit(image.get_rect())
            crop.center = image.get_rect().center
            self.thumbnails[key] = pygame.transform.smoothscale(image.subsurface(crop), inner.size)
        screen.blit(self.thumbnails[key], inner)

    def _button(self, screen, mouse, rect, label, focused=False, danger=False):
        self._frame(screen, rect, "warning" if danger else "button", .38, 9,
                    focus=focused, hover=rect.collidepoint(mouse))
        inner = rect.inflate(-18, -8)
        font = self._font(screen, 18)
        surface = font.render(label, True, self.GOLD if danger else self.INK)
        if surface.get_width() > inner.width or surface.get_height() > inner.height:
            surface = self.game_ui.scale_image_to_fit(surface, inner)
        screen.blit(surface, surface.get_rect(center=inner.center))

    def draw(self, screen, mouse, controller, *, external_focus=False):
        shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        shade.fill((3, 10, 15, 184))
        screen.blit(shade, (0, 0))
        mode = controller.mode
        slots = mode in ("slots", "delete_select")
        start = mode == "start"
        width, height = (660, 500) if slots else (440, 364) if start else (610, 292)
        top = (600 - height) // 2
        modal = self._rect(screen, 400 - width // 2, top, width, height)
        self._frame(screen, modal, "console", .22, 22)
        title = "刪除存檔" if mode.startswith("delete") else TITLES.get(controller.operation, "開始遊戲")
        title = {"return": "返回主選單", "overwrite": "覆寫存檔", "saved": "儲存成功",
                 "error": "存讀檔失敗", "deleted": "已刪除存檔", "delete_error": "刪除失敗"}.get(mode, title)
        warning = mode in ("overwrite", "error", "delete_error", "delete_confirm_1", "delete_confirm_2")
        icon = self._asset("icons.warning" if warning else "icons.save")
        if icon:
            box = self._rect(screen, 350, top + 28, 22, 20)
            screen.blit(self.game_ui.scale_image_to_fit(icon, box), box)
        self._text(screen, "存檔管理", self._rect(screen, 380, top + 26, 142, 24), 16, self.GOLD, "midleft")
        self._text(screen, title, self._rect(screen, 200, top + 51, 400, 40), 27)
        if slots:
            return self.draw_slots(screen, mouse, controller, external_focus=external_focus)
        if start:
            choices = controller.action_choices()
        else:
            message, choices = controller.confirmation()
            if mode == "return" and getattr(controller.settings, "autosave_enabled", False) is True:
                hint = "自動存檔僅於指定章節事件觸發，尚未儲存的進度可能遺失。"
                self._text(screen, hint, self._rect(screen, 136, 304, 528, 24), 16, self.GOLD)
            font = self._font(screen, 19)
            lines = wrap_text(message, font, self.game_ui.scale_x(screen, 520))
            for i, line in enumerate(lines):
                y = (280 if mode == "return" and get_language() == "en" else 290) + 28 * i - 14 * len(lines)
                self._text(screen, line, self._rect(screen, 136, y, 528, 28), 19, self.SOFT)
        buttons = {}
        for i, (key, label) in enumerate(choices):
            rect = (self._rect(screen, 258, 228 + 62 * i, 284, 48) if start else
                    self._rect(screen, 408 - 84 * len(choices) + 168 * i, 340, 152, 46))
            danger = key in ("delete", "discard") or (key == "yes" and (
                mode == "overwrite" or (mode == "confirm" and controller.operation == "new"
                                        and controller.slots[controller.selected_slot]["status"] != "NO DATA")))
            self._button(screen, mouse, rect, label, not external_focus and key == controller.focused_action, danger)
            buttons[key] = rect
        hint = "↑ ↓ 選擇    Enter 確認    Esc 返回" if start else "← → 選擇    Enter 確認    Esc 返回"
        if len(choices) == 1:
            hint = "Enter 確認    Esc 返回"
        self._text(screen, hint, self._rect(screen, 200, top + height - 51, 400, 24), 14, self.SOFT)
        return buttons

    def draw_slots(self, screen, mouse, controller, *, external_focus=False):
        buttons = {}
        for slot, info in controller.slots.items():
            y = 150 + 98 * (slot - 1)
            row = self._rect(screen, 111, y, 578, 86)
            selectable = controller.mode != "delete_select" or info["status"] != "NO DATA"
            self._frame(screen, row, "button", .36, 10,
                        focus=selectable and not external_focus and slot == controller.focused_slot,
                        hover=selectable and row.collidepoint(mouse))
            path = None
            damaged = info["status"] == "CORRUPTED"
            if info["exists"]:
                detail, path = self.location(info)
                date = saved_time(info["metadata"])
                self._text(screen, date, self._rect(screen, 530, y + 44, 129, 28), 16, self.SOFT, "midright")
                if info["status"] == "DATA":
                    enabled = info.get("autosave_enabled", info["metadata"].get("autosave_enabled")) is True
                    label = "自動存檔：開啟" if enabled else "自動存檔：關閉"
                    color = (161, 230, 191) if enabled else (172, 180, 188)
                    box = self._rect(screen, 532, y + 15, 127, 28)
                    icon = self.game_ui.load_image("assets/素材庫/UI/UI圖示/時間.png")
                    if icon:
                        image = self.game_ui.scale_image_to_fit(icon, self._rect(screen, 0, 0, 17, 17))
                        width = min(box.width, self._font(screen, 16).size(translate(label))[0])
                        screen.blit(image, image.get_rect(midright=(box.right - width - 6, box.centery)))
                    self._text(screen, label, box, 16, color, "midright")
            else:
                detail = "存檔已損毀" if damaged else "空白存檔"
            self._preview(screen, self._rect(screen, 138, y + 13, 90, 60), info, path)
            self._text(screen, f"存檔 {slot}", self._rect(screen, 248, y + 14, 277, 30), 21, align="midleft")
            self._text(screen, detail, self._rect(screen, 248, y + 44, 277, 28), 16,
                       self.GOLD if damaged else self.SOFT, "midleft")
            if selectable:
                buttons[slot] = row
            else:
                screen.fill((150, 150, 150), row, pygame.BLEND_RGB_MULT)
        load = controller.mode == "slots" and controller.operation == "load" and controller.can_manage_slots()
        if load:
            buttons["reset"] = self._rect(screen, 111, 449, 155, 44)
            self._button(screen, mouse, buttons["reset"], "刪除存檔", danger=True)
        buttons["back"] = self._rect(screen, 534 if load else 323, 449, 155, 44)
        self._button(screen, mouse, buttons["back"], "返回")
        hint = "↑ ↓ 選擇    Enter 確認    " + ("R 刪除存檔    " if load else "") + "Esc 返回"
        self._text(screen, hint, self._rect(screen, 150, 498, 500, 24), 14, self.SOFT)
        return buttons
