from localization import localized_font, translate
import re
from functools import lru_cache

import pygame

from ui.frame_renderer import FrameRenderer


TOKENS = re.compile(r"T[+-]\d+|[A-Za-z0-9]+(?:[.:'/-][A-Za-z0-9]+)*|[^\S\n]+|.", re.DOTALL)


@lru_cache(maxsize=256)
def wrapped_spans(text, start, font, width):
    """以原字串索引保留換行與分頁位置。"""
    rows = []
    left = start
    for match in TOKENS.finditer(text, start):
        token = match.group()
        offset, right = match.span()
        if token == "\n":
            rows.append((left, right))
            left = right
            continue
        if offset > left and font.size(text[left:right])[0] > width:
            rows.append((left, offset))
            left = offset
        # 超寬單字仍需能在窄視窗閱讀
        for end in range(left + 1, right + 1) if font.size(token)[0] > width else ():
            if end - left > 1 and font.size(text[left:end])[0] > width:
                rows.append((left, end - 1))
                left = end - 1
    if left < len(text):
        rows.append((left, len(text)))
    return tuple(rows)


class StoryDialogueBox:
    def __init__(self, game_ui):
        self.ui = game_ui
        self.config = game_ui.ui_layout["story_dialogue"]
        self.frames = FrameRenderer()
        self.fonts = {}

    def resolve_portrait(self, speaker, dialogue_id):
        for rule in self.config["portrait_overrides"]:
            if speaker == rule["speaker"] and (
                dialogue_id == rule.get("scene")
                or (rule.get("prefix") and (dialogue_id or "").startswith(rule["prefix"]))
            ):
                image = self.ui.load_image(rule["asset"])
                if image is not None:
                    return image
        speaker = speaker or "旁白"
        path = self.config["portraits"].get(speaker)
        return self.ui.load_image(path) or self.ui.load_image(self.config["portraits"]["旁白"])

    def font(self, size):
        if size not in self.fonts:
            if len(self.fonts) >= 24:
                self.fonts.pop(next(iter(self.fonts)))
            self.fonts[size] = localized_font("microsoftjhenghei", size)
        return self.fonts[size]

    def layout(self, line, dialogue_id, size, area):
        mode = (
            "subtitle"
            if line.get("blackout") or line.get("background_mode") == "black"
            else line.get("dialogue_display", "normal")
        )
        if line.get("hide_dialogue_box"):
            mode = "hidden"
        scale = size[1] / self.ui.base_height

        def px(value):
            return max(1, round(value * scale))

        area = pygame.Rect((0, 0), size) if area is None else area
        box = area.inflate(-2 * px(8), 0)
        box.height = min(round(size[1] * self.config["height_ratio"]), area.height - px(12))
        box.bottom = area.bottom - px(8)
        if dialogue_id == "c3_water_ending" and line.get("shot") == "leak":
            box.bottom -= px(90)  # 讓底部初漏圖層露出
        if mode in ("embedded_frame", "embedded_text") and "dialogue_rect" in line:
            x, y, w, h = line["dialogue_rect"]
            box = pygame.Rect(tuple(round(v * scale) for v in (x, y, w, h))).clip(area)

        portrait = (
            self.resolve_portrait(line.get("speaker", ""), dialogue_id)
            if mode == "normal"
            else None
        )
        name = line.get("speaker", "")
        if name == "旁白" or mode in ("subtitle", "hidden", "embedded_text"):
            name = ""
        name_font = self.font(px(self.config["speaker_font_size"]))
        left = box.left + px(19)
        portrait_rect = None
        if portrait:
            length = px(self.config["portrait_size"])
            portrait_rect = pygame.Rect(left, box.centery - length // 2, length, length)
            left = portrait_rect.right + px(self.config["portrait_gap"])
        footer = pygame.Rect(left, box.bottom - px(48), max(1, box.right - px(19) - left), px(25))
        top = box.top + px(25)
        if name:
            body_top = top + name_font.get_height() + px(2)
        elif mode == "normal":
            body_top = top + px(12)
        else:
            body_top = top
        body_width = footer.width

        base_body_size = px(self.config["body_font_size"])
        min_body_size = max(12, px(self.config.get("min_body_font_size", 14)))
        text = line.get("text", "")

        chosen_font = self.font(base_body_size)
        chosen_spacing = max(1, px(base_body_size * self.config["line_height_ratio"]))
        body = pygame.Rect(
            left,
            body_top,
            body_width,
            max(chosen_font.get_height(), footer.top - body_top - px(2)),
        )
        capacity = max(1, 1 + (body.height - chosen_font.get_height()) // chosen_spacing)

        if mode not in ("hidden", "embedded_text") and text:
            for font_size in range(base_body_size, min_body_size - 1, -1):
                font = self.font(font_size)
                spacing = max(1, px(font_size * self.config["line_height_ratio"]))
                rect = pygame.Rect(
                    left,
                    body_top,
                    body_width,
                    max(font.get_height(), footer.top - body_top - px(2)),
                )
                cap = max(1, 1 + (rect.height - font.get_height()) // spacing)
                rows = wrapped_spans(text, 0, font, rect.width)
                chosen_font, chosen_spacing, body, capacity = font, spacing, rect, cap
                if len(rows) <= cap:
                    break

        return mode, box, portrait, portrait_rect, name, name_font, chosen_font, body, footer, chosen_spacing, capacity

    def page_rows(self, line, page_start, layout):
        mode, *_, font, body, footer, spacing, capacity = layout
        if mode in ("hidden", "embedded_text"):
            return ()
        return wrapped_spans(line.get("text", ""), page_start, font, body.width)[:capacity]

    def page_end(self, line, dialogue_id, page_start, size, area):
        rows = self.page_rows(line, page_start, self.layout(line, dialogue_id, size, area))
        return rows[-1][1] if rows else len(line.get("text", ""))

    def draw_frame(self, screen, name, rect, scale):
        path = self.ui.ui_layout["shared_ui_assets"]["frames"].get(name)
        image = self.ui.load_image(path)
        frame = self.config["frame_slices"][name]
        insets = [round(value * scale) for value in frame["display"]]
        if self.frames.draw_nine_slice(screen, image, rect, frame["source"], insets):
            return True
        return image is not None and self.ui.draw_asset(screen, path, rect)

    def draw(self, screen, dialogue, area=None, mouse_pos=(-1, -1)):
        line = getattr(dialogue, "display_line", dialogue.get_current_line)()
        if line is None:
            return {}
        size = screen.get_size()
        scale = size[1] / self.ui.base_height
        mode, box, portrait, port, name, name_font, font, body, footer, spacing, capacity = layout = (
            self.layout(line, dialogue.dialogue_id, size, area)
        )
        if mode == "normal":
            if not self.draw_frame(screen, "dialogue", box, scale):
                pygame.draw.rect(screen, (16, 29, 40), box, border_radius=5)
            if portrait:
                self.draw_frame(screen, "save_slot", port, scale)
                inset = port.inflate(-round(22 * scale), -round(22 * scale))
                image = self.ui.scale_image_to_fit(portrait, inset)
                screen.blit(image, image.get_rect(midbottom=inset.midbottom))
        if name:
            color = (166, 223, 250) if name in ("終端機", "系統") else (246, 219, 151)
            label = name_font.render(name, True, color)
            screen.blit(label, (body.left, body.y - name_font.get_height() - max(1, round(2 * scale))))

        text = line.get("text", "")
        start = dialogue.page_start
        rows = self.page_rows(line, start, layout)
        for i, (left, right) in enumerate(rows):
            visible = text[left:min(right, dialogue.visible_characters)].strip(" \n")
            label = font.render(visible, True, (240, 245, 245))
            x = body.centerx - label.get_width() // 2 if mode == "subtitle" else body.left
            screen.blit(label, (x, body.top + spacing * i))
        if mode == "subtitle" and dialogue.dialogue_id != "intro":
            return {}

        end = rows[-1][1] if rows else len(text)
        ready = dialogue.visible_characters >= end
        small = self.font(max(12, round(14 * scale)))
        progress = f"{dialogue.current_index + 1} / {len(dialogue.lines)}"
        if start > 0 or end < len(text):
            progress += translate("  ·  分頁")
        right_edge = footer.right
        buttons = {}
        last_water_line = dialogue.dialogue_id == "c3_water_ending" and line.get("shot") == "shout"
        actions = [("continue", "查看結局" if last_water_line else "繼續", ready)]
        if dialogue.dialogue_id == "intro":
            actions.append(("skip", "略過序章", True))
        elif dialogue.dialogue_id == "scene_09_entry":  # 僅走廊開場字幕可整段略過
            actions.append(("skip", "略過", True))
        for action, label, enabled in actions:
            btn_w = round((72 if action == "continue" and not last_water_line else 92) * scale)
            frame_rect = pygame.Rect(0, footer.top, btn_w, footer.height)
            frame_rect.right = right_edge
            if not self.draw_frame(screen, "button", frame_rect, scale):
                pygame.draw.rect(screen, (40, 63, 67), frame_rect, border_radius=4)
            color = (246, 250, 248) if enabled else (141, 160, 161)
            message = small.render(label, True, color)
            bounds = frame_rect.inflate(-8, -4)
            if message.get_width() > bounds.width or message.get_height() > bounds.height:
                message = self.ui.scale_image_to_fit(message, bounds)
            screen.blit(message, message.get_rect(center=frame_rect.center))
            if enabled:
                buttons[action] = frame_rect
                if frame_rect.collidepoint(mouse_pos):
                    pygame.draw.rect(screen, (162, 235, 215), frame_rect, 1, border_radius=4)
            right_edge = frame_rect.left - round(10 * scale)
        count = small.render(progress, True, (205, 224, 226))
        screen.blit(count, count.get_rect(midright=(right_edge - round(4 * scale), footer.centery)))
        return buttons
