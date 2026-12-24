import pygame

from localization import translate
from ui.story_dialogue_box import wrapped_spans


class ButtonRenderer:
    """共用金屬按鍵與完整按鈕素材。"""

    def __init__(self, dialogue_box):
        self.box = dialogue_box

    def draw(self, screen, rect, text="", *, shortcut="", icon=None, asset=None,
             state="normal", font=None):
        ui = self.box.ui
        scale = screen.get_height() / ui.base_height
        image = ui.load_image(asset)
        visual = rect.move(0, 1) if state == "pressed" else rect
        if image is not None:
            # 完整圖保留原有圖文與美術比例
            ui.draw_asset(screen, asset, visual, opacity=115 if state == "disabled" else 255)
            highlight = ui.get_fitted_image_rect(image, visual)
        else:
            highlight = visual
            if not self.box.draw_frame(screen, "button", visual, scale):
                pygame.draw.rect(screen, (28, 51, 53), visual, border_radius=5)
            if state in ("pressed", "disabled"):
                pygame.draw.rect(screen, (27, 39, 42), visual.inflate(-12, -8), border_radius=5)
            if font is None:
                font = self.box.font(max(12, round(19 * scale)))
            pad = max(8, round(17 * scale))
            color = (149, 170, 173) if state == "disabled" else (239, 249, 246)
            content = visual.inflate(-2 * pad, -8)
            x = content.left
            if shortcut:
                badge = pygame.Rect(x, 0, max(20, round(27 * scale)), max(18, round(25 * scale)))
                badge.centery = visual.centery
                pygame.draw.rect(screen, (19, 34, 41), badge, border_radius=4)
                key = font.render(shortcut, True, (160, 237, 211) if state != "disabled" else color)
                screen.blit(key, key.get_rect(center=badge.center))
                x = badge.right + max(5, round(8 * scale))
            if icon is not None:
                side = max(12, round(20 * scale))
                slot = pygame.Rect(x, visual.centery - side // 2, side, side)
                ui.draw_asset(screen, icon, slot)
                x = slot.right + max(5, round(8 * scale))
            text = translate(text)
            width = max(1, content.right - x)
            rows = wrapped_spans(text, 0, font, width)
            labels = [font.render(text[left:right].rstrip("\n"), True, color) for left, right in rows]
            if labels:
                block = pygame.Surface((max(label.get_width() for label in labels),
                                        len(labels) * font.get_linesize()), pygame.SRCALPHA)
                for index, label in enumerate(labels):
                    block.blit(label, (0, index * font.get_linesize()))
                bounds = pygame.Rect(0, 0, width, max(1, visual.height - 8))
                if block.get_width() > bounds.width or block.get_height() > bounds.height:
                    block = ui.scale_image_to_fit(block, bounds)
                screen.blit(block, (x, visual.centery - block.get_height() // 2))
        if state in ("hovered", "selected", "keyboard_focus", "pressed"):
            colors = {"hovered": (159, 221, 203), "selected": (244, 211, 143),
                      "keyboard_focus": (244, 211, 143), "pressed": (108, 185, 171)}
            pygame.draw.rect(screen, colors[state], highlight, 2, border_radius=5)
        return None if state == "disabled" else rect
