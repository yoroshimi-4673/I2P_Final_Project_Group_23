import pygame
from localization import translate, get_language

from ui.dialogue_ui import wrap_text
from ui.frame_renderer import FrameRenderer
from ui.terminal_readings import terminal_readings


class TerminalPanel:
    def __init__(self, ui, config):
        self.ui = ui
        self.config = config
        self.frames = FrameRenderer(limit=12)
        self.signature = None
        self.values = {}
        self.flashes = {}
        self.scroll_regions = {}
        self.offsets = {"readings": 0, "message": 0}

    def target_rect(self, screen, sidebar):
        scale = screen.get_height() / self.ui.base_height
        margin = max(5, round(self.config["outer_margin"] * scale))
        height = max(self.config["minimum_height"], round(self.config["height"] * scale))
        return pygame.Rect(sidebar.left + margin, sidebar.bottom - height - margin,
                           sidebar.width - 2 * margin, height)

    def scroll(self, position, amount):
        for key, (rect, limit) in self.scroll_regions.items():
            if limit and rect.collidepoint(position):
                self.offsets[key] = max(0, min(limit, self.offsets[key] - amount))
                return True
        return False

    def draw(self, screen, rect, game, dt=0):
        values = terminal_readings(game)
        self.scroll_regions.clear()
        if not values:
            return
        signature = (get_language(), id(game), getattr(game, "reset_generation", 0), game.current_space,
                     id(getattr(game, "knowledge", None)))
        if signature != self.signature:
            self.signature = signature
            self.values = {}
            self.flashes.clear()
            self.offsets = dict.fromkeys(self.offsets, 0)
        # 同一房內只短暫標出有變動的資訊
        self.flashes = {key: left - dt for key, left in self.flashes.items() if left > dt}
        for key, value in values.items():
            if self.values and self.values.get(key) != value and key != "M04":
                self.flashes[key] = self.config["flash_seconds"]
                if key == "S09":
                    self.offsets["message"] = 0
        self.values = values

        scale = screen.get_height() / self.ui.base_height
        cfg = self.config

        def px(n):
            return max(1, round(n * scale))

        def label(line, x, y, key="", size="reading_size", color=(207, 233, 230)):
            if key in self.flashes:
                color = (255, 231, 165)
            font = self.ui.story_dialogue_box.font(max(11, px(cfg[size])))
            screen.blit(font.render(line, True, color), (x, y))

        frame = self.ui.load_image(self.ui.ui_layout["shared_ui_assets"]["frames"].get(cfg["frame"]))
        if not self.frames.draw_nine_slice(screen, frame, rect, cfg["source"], [px(n) for n in cfg["display"]]):
            pygame.draw.rect(screen, (16, 32, 39), rect, border_radius=6)
        safe = rect.inflate(-2 * px(cfg["padding"]), -2 * px(cfg["padding"]))
        old_clip = screen.get_clip()
        screen.set_clip(safe.clip(old_clip))
        x, y = safe.topleft
        label("終端機資訊", x, y, size="title_size", color=(158, 222, 215))
        y += px(18)
        label(cfg["fields"]["T01"], x, y + px(5))
        clock = values.get("T01", "--:--")
        font = self.ui.story_dialogue_box.font(px(cfg["clock_size"]))
        label(clock, safe.right - font.size(clock)[0], y, "T01", "clock_size", (168, 246, 218))
        y += px(28)
        step = max(13, px(cfg["line_height"]))
        if "M04" in values:
            icon = pygame.Rect(x, y, px(15), px(15))
            self.ui.draw_shared_ui_asset(screen, "icons.time", icon)
            label(translate(cfg["fields"]["M04"]) + " " + translate(values["M04"]), icon.right + px(4), y)
            y += step
        has_message = "S09" in values
        message_height = step * 3 if has_message else 0
        reading_area = pygame.Rect(x, y, safe.width, max(0, safe.bottom - y - message_height))
        rows = [(key, translate(cfg["fields"][key]) + "  " + translate(values[key]))
                for key in cfg["fields"] if key in values and key not in ("T01", "S09", "M04")]
        # 實驗室優先顯示校準與傳輸結果
        priority = {"M11": 0, "M12": 1, "M09": 2}
        rows.sort(key=lambda row: priority.get(row[0], 3))
        font = self.ui.story_dialogue_box.font(max(11, px(cfg["reading_size"])))
        reading_lines = [(key, line) for key, value in rows for line in wrap_text(value, font, safe.width - 6)]
        self.draw_rows(reading_area, reading_lines, "readings", step, label)

        if has_message:
            message_area = pygame.Rect(x, safe.bottom - message_height + step, safe.width, step * 2)
            pygame.draw.line(screen, (59, 96, 104), (x, message_area.top - step), (safe.right, message_area.top - step))
            label("最新訊息", x, message_area.top - step + 1, "S09", "message_size")
            font = self.ui.story_dialogue_box.font(max(11, px(cfg["message_size"])))
            lines = wrap_text(values["S09"], font, safe.width - 6)
            self.draw_rows(message_area, [("S09", line) for line in lines], "message", step, label)
        screen.set_clip(old_clip)

    def draw_rows(self, area, rows, section, step, label):
        capacity = area.height // step
        limit = max(0, len(rows) - capacity)
        self.offsets[section] = min(self.offsets[section], limit)
        offset = self.offsets[section]
        self.scroll_regions[section] = (area, limit)
        for index, (key, text) in enumerate(rows[offset:offset + capacity]):
            label(text, area.left, area.top + index * step, key,
                  "message_size" if section == "message" else "reading_size")
        if limit and capacity:
            label("↕", area.right - 8, area.top, size="message_size")
