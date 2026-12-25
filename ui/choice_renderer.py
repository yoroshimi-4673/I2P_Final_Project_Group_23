import re

import pygame
from localization import get_language, translate

from ui.button_renderer import ButtonRenderer
from ui.story_dialogue_box import wrapped_spans


def option_label(option):
    key = re.escape(option["id"])
    return re.sub(rf"^\s*{key}(?:[.．、:：)）]\s*|\s+)", "", option["text"], count=1, flags=re.I)


def draw_story_choices(screen, controller, box, mouse_pos, *, area=None, pressed=False, chapter3=False):
    if controller.finished:
        return []
    scale = screen.get_height() / box.ui.base_height

    def px(value):
        return max(1, round(value * scale))

    area = screen.get_rect() if area is None else screen.get_rect().clip(area)
    panel = area.inflate(-2 * px(8), 0)
    margin, gap = px(19), px(9)
    inner = panel.width - 2 * margin
    font = box.font(px(19))
    prompt_font = box.font(px(22))
    title_font = box.font(px(18))
    portrait = box.resolve_portrait("黎念", controller.choice_id) if chapter3 else None
    portrait_size = px(64) if portrait is not None else 0
    offset = portrait_size + gap if portrait_size else 0
    prompt_width = max(1, inner - offset)
    prompt = translate(controller.prompt)
    prompt_rows = wrapped_spans(prompt, 0, prompt_font, prompt_width)
    title_height = 0 if chapter3 else title_font.get_linesize() + px(3)
    header = max(portrait_size, title_height + len(prompt_rows) * prompt_font.get_linesize())

    labels = [translate(option_label(option)) for option in controller.options]
    count = len(labels)
    # 實測字寬後決定橫排或直排
    text_padding = 2 * max(8, px(17)) + max(20, px(27)) + max(5, px(8))
    equal_width = (inner - (count - 1) * gap) // count
    horizontal = all("\n" not in text and font.size(text)[0] + text_padding <= equal_width for text in labels)
    if get_language() == "en" and equal_width - text_padding >= px(100):
        # Keep the original left/right choice order, wrapping longer English labels.
        horizontal = all(len(wrapped_spans(t, 0, font, equal_width - text_padding)) <= 3
                         for t in labels)
    width = equal_width if horizontal else inner
    heights = [max(px(46), len(wrapped_spans(text, 0, font, max(1, width - text_padding)))
                   * font.get_linesize() + px(19)) for text in labels]
    rows_height = max(heights) if horizontal else sum(heights) + (count - 1) * gap
    panel.height = margin * 2 + header + gap + rows_height
    panel.bottom = area.bottom - px(8)
    if not box.draw_frame(screen, "dialogue", panel, scale):
        pygame.draw.rect(screen, (16, 29, 40), panel, border_radius=7)
    x, y = panel.left + margin, panel.top + margin
    if portrait is not None:
        port = pygame.Rect(x, y, portrait_size, portrait_size)
        box.draw_frame(screen, "save_slot", port, scale)
        sprite = box.ui.scale_image_to_fit(portrait, port.inflate(-px(18), -px(18)))
        screen.blit(sprite, sprite.get_rect(center=port.center))
    if not chapter3:
        icon = pygame.Rect(x, y, px(19), px(19))
        box.ui.draw_shared_ui_asset(screen, "icons.clue", icon)
        screen.blit(title_font.render("307 病房", True, (174, 227, 213)), (icon.right + px(6), y))
    for row, (start, end) in enumerate(prompt_rows):
        label = prompt_font.render(prompt[start:end].rstrip("\n"), True, (241, 247, 246))
        screen.blit(label, (x + offset, y + title_height + row * prompt_font.get_linesize()))

    y += header + gap
    button = ButtonRenderer(box)
    hits = []
    for index, (option, text, height) in enumerate(zip(controller.options, labels, heights, strict=True)):
        rect = pygame.Rect(x + index * (width + gap) if horizontal else x,
                           y, width, rows_height if horizontal else height)
        if not option.get("enabled", True):
            state = "disabled"
        elif rect.collidepoint(mouse_pos):
            state = "pressed" if pressed else "hovered"
        else:
            state = "normal"
        hit = button.draw(screen, rect, text, shortcut=option["id"], state=state, font=font)
        if hit is not None:
            hits.append((hit, option))
        if not horizontal:
            y += height + gap
    return hits
