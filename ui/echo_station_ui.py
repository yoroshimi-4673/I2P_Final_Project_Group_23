import pygame

from mechanisms.chapter4.echo_branch import ANCHOR_DIGITS
from story.echo_story import ROOT
from ui.coordinate_ui import draw_dials, draw_photo_back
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
# 768 × 564 完整面板上返回鍵的左緣，單位為原圖像素。
BACK_X = {
    "主控制台": 368, "回聲門": 400,
    "T−3_夕陽門": 432, "T+0_晨光門": 432, "T+7_夜色門": 432, "回白色通道": 432,
    "翻面的拓印紙": 400, "倒放的陪伴日記": 384, "倒數呼吸器": 400,
    "裂隙通往機房": 416, "逆向分流閥": 368,
}
COMPONENTS = {
    "走進門": "rift_走進門", "穿過裂隙": "rift_穿過裂隙", "確認讀數": "確認讀數",
    "確認 03:46": "echo-use_確認_03_46",
}


def draw_station(interaction_ui, screen, mouse_pos):
    ui = interaction_ui.game_ui
    target = interaction_ui.current_object_id
    result = interaction_ui.result
    buttons = {}

    panel = PANELS.get(target) if target else None
    if not panel and isinstance(target, str) and target.startswith("e2_exit_"):
        panel = "回白色通道"
    elif not panel and isinstance(target, str) and target.startswith("e3_"):
        panel = "裂隙通往機房"

    panel_asset = ROOT + "UI/" + panel + ".png" if panel else None
    full_panel_img = ui.load_image(panel_asset) if panel_asset else None
    is_anchor = target == "e2_anchor"
    # E4 只取原圖的物件預覽，操作鍵由下方動態面板繪製。
    if is_anchor or (full_panel_img is not None and not target.startswith("e4_")):
        bounds = screen.get_rect().inflate(-32, -32)
        if full_panel_img is not None:
            modal = ui.get_fitted_image_rect(full_panel_img, bounds)
            ui.draw_asset(screen, panel_asset, bounds)
            source_width, source_height = full_panel_img.get_size()
        else:
            modal = interaction_ui.draw_modal_base(screen)
            source_width, source_height = 768, 708
            caption = ui.font_ui.render(result["caption"], True, (239, 241, 245))
            screen.blit(caption, caption.get_rect(center=(modal.centerx, modal.y + modal.height // 3)))

        def panel_rect(x, y, width, height):
            # 分別換算四條邊，避免縮放時位置和尺寸分開取整造成偏移。
            left = round(x * modal.width / source_width)
            top = round(y * modal.height / source_height)
            right = round((x + width) * modal.width / source_width)
            bottom = round((y + height) * modal.height / source_height)
            return pygame.Rect(modal.x + left, modal.y + top, right - left, bottom - top)

        def control(key, rect):
            buttons[key] = rect
            if rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (240, 210, 120), rect, width=2, border_radius=4)

        if full_panel_img is not None:
            control("panel_close", panel_rect(598, 119, 40, 39))

        if is_anchor:
            input_box = panel_rect(129, 390, 220, 36)
            # 只有解鎖的面板提供輸入熱區
            editable = "anchor_draft" in result
            if editable:
                buttons["anchor_input_box"] = input_box
            if full_panel_img is None:
                pygame.draw.rect(screen, (18, 29, 39), input_box, border_radius=3)
            code = result.get("anchor_draft", "")
            slot_w = max(1, input_box.width // ANCHOR_DIGITS)
            for idx in range(ANCHOR_DIGITS if editable else 0):
                cell = pygame.Rect(input_box.x + idx * slot_w, input_box.y, slot_w, input_box.height)
                ch = code[idx] if idx < len(code) else "_"
                color = (225, 255, 245) if idx < len(code) else (120, 150, 148)
                glyph = ui.font_ui.render(ch, True, color)
                screen.blit(glyph, glyph.get_rect(center=cell.center))

            if editable and (result.get("anchor_focused") or input_box.collidepoint(mouse_pos)):
                pygame.draw.rect(screen, (240, 210, 120), input_box, width=2, border_radius=4)

            confirm_rect = panel_rect(516, 448, 122, 45)
            back_rect = panel_rect(548, 511, 90, 45)
            if full_panel_img is None or not editable:
                ui.draw_button(screen, "確認讀數", confirm_rect, enabled=editable)
            if editable:
                control("confirm", confirm_rect)
                buttons["submit"] = confirm_rect
            if full_panel_img is None:
                ui.draw_button(screen, "返回", back_rect, back_rect.collidepoint(mouse_pos))
            control("back", back_rect)

            status_msg = result.get("error") if editable else result["caption"]
            if status_msg:
                msg_surf = ui.font_small.render(status_msg, True, (255, 195, 139))
                screen.blit(msg_surf, msg_surf.get_rect(midbottom=(modal.centerx, input_box.top - 6)))

            return buttons

        if target == "e3_gate":
            area = panel_rect(128, 389, 222, 39)
            pygame.draw.rect(screen, (17, 28, 39), area, border_radius=3)
            control("back", panel_rect(548, 511, 90, 45))
            submit = panel_rect(516, 448, 122, 45)
            if result["digits"] is None:
                ui.draw_button(screen, "確認讀數", submit, enabled=False)
            else:
                buttons.update(draw_dials(screen, ui, result["digits"], center_x=area.centerx, top=area.top))
                control("submit", submit)
            status = result["error"] or (result["caption"] if result["digits"] is None else "")
            if status:
                message = ui.font_small.render(status, True, (255, 195, 139))
                screen.blit(message, message.get_rect(midleft=panel_rect(298, 360, 0, 40).midleft))
            return buttons

        options = result["options"]
        if target == "e2_frame":
            control("back", panel_rect(248, 368, 90, 45))
            for index, key in enumerate(("circle", "triangle", "square")):
                if key in options:
                    control(key, panel_rect(348 + 100 * index, 368, 90, 45))
        else:
            # 雙鍵面板的返回鍵寬 90，間距 10，主操作鍵右緣在 638。
            x = BACK_X[panel]
            control("back", panel_rect(x, 368, 90, 45))
            if options:
                control(next(iter(options)), panel_rect(x + 100, 368, 538 - x, 45))

        if result.get("error"):
            message = ui.font_small.render(result["error"], True, (255, 195, 139))
            screen.blit(message, message.get_rect(midbottom=(modal.centerx, buttons["back"].top - 6)))
        return buttons

    modal = interaction_ui.draw_modal_base(screen, width=min(600, screen.get_width() - 24),
                                          height=min(416, screen.get_height() - 24))

    def button(key, label, area, *, native=False):
        if native:
            asset = COMPONENTS.get(label, "echo-use_" + label)
            image = ui.load_image(ROOT + "UI/獨立元件/" + asset + ".png")
        else:
            image = None
        if image is not None:
            scaled = ui.scale_image_to_fit(image, area)
            origin = scaled.get_rect(center=area.center).topleft
            screen.blit(scaled, origin)
            # 獨立按鍵 PNG 四周有透明留白，只讓可見外框接受點擊。
            area = scaled.get_bounding_rect().move(origin)
            if area.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (181, 234, 222), area, 1)
        else:
            ui.draw_button(screen, label, area, area.collidepoint(mouse_pos))
        buttons[key] = area

    title = ui.font_large.render(interaction_ui.objects[target]["name"], True, (241, 227, 185))
    screen.blit(title, (modal.x + 22, modal.y + 16))
    preview = pygame.Rect(modal.x + 24, modal.y + 66, 112, 112)
    image = full_panel_img
    if result.get("photo_back"):
        draw_photo_back(ui, screen, preview, dents=True)
    elif result.get("art"):
        ui.draw_asset(screen, result["art"], preview)
    elif image is not None:
        src_rect = pygame.Rect(133, 196, 150, 150).clip(image.get_rect())
        if src_rect.width > 0 and src_rect.height > 0:
            part = image.subsurface(src_rect)
            fitted = ui.scale_image_to_fit(part, preview)
            screen.blit(fitted, fitted.get_rect(center=preview.center))
    for index, line in enumerate(wrap_text(result["caption"], ui.font_ui, modal.width - 166)):
        screen.blit(ui.font_ui.render(line, True, (239, 241, 245)),
                    (modal.x + 154, modal.y + 72 + index * ui.font_ui.get_linesize()))

    result_dict = result if isinstance(result, dict) else {}
    digits = result_dict.get("digits")
    if digits is not None:
        background = "四位數字" if len(digits) == 4 else "兩位數字"
        strip = pygame.Rect(modal.centerx - 155, modal.y + 219, 310, 46)
        ui.draw_asset(screen, ROOT + "UI/獨立元件/echo-code_" + background + ".png", strip)
        buttons.update(draw_dials(screen, ui, digits, center_x=modal.centerx, top=modal.y + 185))

    if result.get("error"):
        message = ui.font_small.render(result["error"], True, (255, 195, 139))
        screen.blit(message, message.get_rect(midtop=(modal.centerx, modal.bottom - 98)))
    button("back", "返回", pygame.Rect(modal.x + 20, modal.bottom - 57, 98, 38))
    for index, (key, label) in enumerate(result["options"].items()):
        width = 112 if len(result["options"]) > 1 else 230
        x = modal.right - 20 - width - index * (width + 12)
        button(key, label, pygame.Rect(x, modal.bottom - 59, width, 42), native=not result.get("art"))
    return buttons
