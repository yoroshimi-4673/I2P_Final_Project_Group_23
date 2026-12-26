import pygame

from mechanisms.chapter4.echo_branch import ANCHOR_DIGITS
from ui.coordinate_ui import draw_dials

def draw_station(interaction_ui, screen, mouse_pos):
    """Draw each part of the station independently."""
    ui = interaction_ui.game_ui
    target = interaction_ui.current_object_id
    result = interaction_ui.result
    modal = interaction_ui.draw_modal_base(screen, width=590, height=420)
    icon, crop = (result["art"], None) if result.get("art") else interaction_ui.interaction_icon(target)
    interaction_ui.draw_layered_object_content(
        screen, modal, interaction_ui.objects[target]["name"], result["caption"],
        icon_path=icon, icon_crop=crop, photo_back=result.get("photo_back", False)
    )
    buttons = {}

    def button(key, label, rect, enabled=True):
        ui.draw_button(screen, label, rect, rect.collidepoint(mouse_pos), enabled=enabled)
        if enabled:
            buttons[key] = rect

    back = pygame.Rect(modal.x + 25, modal.bottom - 60, 105, 38)
    button("back", "返回", back)
    close = pygame.Rect(modal.right - 55, modal.y + 15, 30, 30)
    button("panel_close", "X", close)
    if target == "e2_anchor":
        editable = "anchor_draft" in result
        if editable:
            label = ui.font_small.render("四位數字", True, (174, 227, 213))
            screen.blit(label, (modal.x + 25, modal.y + 195))
            box = pygame.Rect(modal.x + 25, modal.y + 225, 220, 38)
            pygame.draw.rect(screen, (18, 29, 39), box, border_radius=3)
            pygame.draw.rect(screen, (240, 210, 120) if result.get("anchor_focused") else (100, 145, 165),
                             box, width=2, border_radius=3)
            code = result["anchor_draft"]
            for index in range(ANCHOR_DIGITS):
                glyph = ui.font_ui.render(code[index] if index < len(code) else "_", True, (225, 255, 245))
                screen.blit(glyph, glyph.get_rect(center=(box.x + (index + .5) * box.width / ANCHOR_DIGITS, box.centery)))
            buttons["anchor_input_box"] = box
        button("confirm", "確認讀數", pygame.Rect(modal.right - 175, back.y, 150, 38), editable)
    elif target == "e3_gate":
        if result.get("digits") is not None:
            buttons.update(draw_dials(screen, ui, result["digits"], center_x=modal.centerx, top=modal.y + 205))
        button("submit", "確認讀數", pygame.Rect(modal.right - 175, back.y, 150, 38),
               result.get("digits") is not None)
    else:
        options = list(result["options"].items())
        width = 112 if len(options) > 1 else 210
        for index, (key, label) in enumerate(options):
            rect = pygame.Rect(0, back.y, width, 38)
            rect.right = modal.right - 25 - (len(options) - 1 - index) * (width + 8)
            button(key, label, rect)
    if result.get("error"):
        message = ui.font_small.render(result["error"], True, (255, 195, 139))
        screen.blit(message, message.get_rect(midbottom=(modal.centerx, back.top - 6)))
    return buttons
