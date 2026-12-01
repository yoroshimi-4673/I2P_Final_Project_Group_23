import pygame

from managers.echo_story import ROOT
from ui.dialogue_ui import wrap_text


PANELS = {
    "c4_echo_door": "回聲門", "c_terminal": "主控制台",
    "e2_past": "T−3_夕陽門", "e2_now": "T+0_晨光門", "e2_future": "T+7_夜色門",
    "e2_frame": "少一格的門框", "e2_paper": "翻面的拓印紙", "e2_page": "倒放的陪伴日記",
    "e2_anchor": "重置後的錨點終端", "e3_monitor": "倒數呼吸器", "e3_valve": "逆向分流閥",
    "e3_gate": "白門讀數器",
    "e4_clock": "停在_03_46_的時鐘", "e4_chute": "吐出字條的控制台",
    "e4_home": "通往原實驗室的白門",
}
COMPONENTS = {
    "走進門": "rift_走進門", "穿過裂隙": "rift_穿過裂隙", "確認讀數": "確認讀數",
    "確認 03:46": "echo-use_確認_03_46",
}


def draw_station(interaction_ui, screen, mouse_pos):
    ui = interaction_ui.game_ui
    target = interaction_ui.current_object_id
    result = interaction_ui.result
    modal = interaction_ui.draw_modal_base(screen, width=min(600, screen.get_width() - 24),
                                          height=min(416, screen.get_height() - 24))
    buttons = {}

    def button(key, label, area, *, native=False):
        if native:
            asset = COMPONENTS.get(label, "echo-use_" + label)
            image = ui.load_image(ROOT + "UI/獨立元件/" + asset + ".png")
        else:
            image = None
        if image is not None:
            area = ui.get_fitted_image_rect(image, area)
            ui.draw_asset(screen, ROOT + "UI/獨立元件/" + asset + ".png", area)
            if area.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (181, 234, 222), area, 1)
        else:
            ui.draw_button(screen, label, area, area.collidepoint(mouse_pos))
        buttons[key] = area

    title = ui.font_large.render(interaction_ui.objects[target]["name"], True, (241, 227, 185))
    screen.blit(title, (modal.x + 22, modal.y + 16))
    preview = pygame.Rect(modal.x + 24, modal.y + 66, 112, 112)
    panel = PANELS.get(target)
    if not panel and target.startswith("e2_exit_"):
        panel = "回白色通道"
    elif not panel and target.startswith("e3_"):
        panel = "裂隙通往機房"
    image = ui.load_image(ROOT + "UI/" + panel + ".png") if panel else None
    if image is not None:
        # 取用物件插圖並略過固定文字按鈕
        part = image.subsurface(pygame.Rect(133, 196, 150, 150))
        fitted = ui.scale_image_to_fit(part, preview)
        screen.blit(fitted, fitted.get_rect(center=preview.center))
    for index, line in enumerate(wrap_text(result["caption"], ui.font_ui, modal.width - 166)):
        screen.blit(ui.font_ui.render(line, True, (239, 241, 245)),
                    (modal.x + 154, modal.y + 72 + index * ui.font_ui.get_linesize()))

    digits = result["digits"]
    if digits is not None:
        background = "四位數字" if len(digits) == 4 else "兩位數字"
        strip = pygame.Rect(modal.centerx - 155, modal.y + 219, 310, 46)
        ui.draw_asset(screen, ROOT + "UI/獨立元件/echo-code_" + background + ".png", strip)
        for index, digit in enumerate(digits):
            x = modal.centerx + (2 * index - len(digits) + 1) * 26
            button((index, 1), "▲", pygame.Rect(x - 22, modal.y + 185, 44, 30))
            number = ui.font_large.render(digit, True, (241, 246, 252))
            screen.blit(number, number.get_rect(center=(x, modal.y + 242)))
            button((index, -1), "▼", pygame.Rect(x - 22, modal.y + 269, 44, 30))

    if result.get("error"):
        message = ui.font_small.render(result["error"], True, (255, 195, 139))
        screen.blit(message, message.get_rect(midtop=(modal.centerx, modal.bottom - 98)))
    button("back", "返回", pygame.Rect(modal.x + 20, modal.bottom - 57, 98, 38))
    for index, (key, label) in enumerate(result["options"].items()):
        width = 112 if len(result["options"]) > 1 else 230
        x = modal.right - 20 - width - index * (width + 12)
        button(key, label, pygame.Rect(x, modal.bottom - 59, width, 42), native=True)
    return buttons
