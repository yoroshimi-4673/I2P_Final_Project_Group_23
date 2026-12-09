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

    is_echo_door = (target == "echo_door") or (panel == "回聲門")
    is_time_door = target in ("e2_past", "e2_now", "e2_future")
    is_frame_panel = target == "e2_frame"
    is_paper_panel = target == "e2_paper"
    is_page_panel = target == "e2_page"
    is_monitor_panel = (target == "e3_monitor") or (panel == "倒數呼吸器")
    is_gate_panel = target == "e3_gate"
    is_rift_panel = (panel == "裂隙通往機房") or (
        isinstance(target, str) and target.startswith("e3_") and not is_gate_panel
    )
    is_return_corridor = (panel == "回白色通道") or (isinstance(target, str) and target.startswith("e2_exit_"))
    is_anchor_panel = target == "e2_anchor"
    panel_asset = (ROOT + "UI/" + panel + ".png") if panel else None
    full_panel_img = ui.load_image(panel_asset) if panel_asset else None

    if is_anchor_panel or (full_panel_img is not None and (
        target == "c_terminal"
        or is_echo_door
        or is_time_door
        or is_frame_panel
        or is_paper_panel
        or is_page_panel
        or is_monitor_panel
        or is_rift_panel
        or is_return_corridor
        or is_gate_panel
    )):
        bounds = pygame.Rect(16, 16, screen.get_width() - 32, screen.get_height() - 32)
        if full_panel_img is not None:
            modal = ui.get_fitted_image_rect(full_panel_img, bounds)
            ui.draw_asset(screen, panel_asset, modal)
        else:
            # 缺少面板素材時仍可輸入與提交
            modal = interaction_ui.draw_modal_base(screen)
            caption = ui.font_ui.render(result["caption"], True, (239, 241, 245))
            screen.blit(caption, caption.get_rect(center=(modal.centerx, modal.y + modal.height // 3)))

        if is_frame_panel:
            btn_y = modal.y + round(modal.height * 0.652)
            btn_h = max(24, round(modal.height * 0.078))
            slot_specs = [
                ("back", 0.304, 0.118),
                ("circle", 0.488, 0.090),
                ("triangle", 0.613, 0.090),
                ("square", 0.708, 0.090),
            ]
            option_keys = list(((result or {}).get("options") or {}).keys())
            shape_aliases = {
                "circle": ["circle", "圓形", "A", "1"],
                "triangle": ["triangle", "三角", "B", "2"],
                "square": ["square", "方形", "C", "3"],
            }

            for idx, (kind, x_ratio, w_ratio) in enumerate(slot_specs):
                rect = pygame.Rect(
                    modal.x + round(modal.width * x_ratio),
                    btn_y,
                    max(48, round(modal.width * w_ratio)),
                    btn_h,
                )
                if kind == "back":
                    buttons["back"] = rect
                else:
                    matched_key = None
                    for alias in shape_aliases.get(kind, []):
                        if alias in option_keys:
                            matched_key = alias
                            break
                    opt_idx = idx - 1
                    if matched_key is None and opt_idx < len(option_keys):
                        matched_key = option_keys[opt_idx]
                    if matched_key is not None:
                        buttons[matched_key] = rect
                    elif kind in option_keys:
                        buttons[kind] = rect

                if rect.collidepoint(mouse_pos):
                    pygame.draw.rect(screen, (240, 210, 120), rect, width=2, border_radius=4)

            if isinstance(result, dict) and result.get("error"):
                message = ui.font_small.render(result["error"], True, (255, 195, 139))
                screen.blit(message, message.get_rect(midbottom=(modal.centerx, btn_y - 6)))

            return buttons

        if is_anchor_panel:
            # 輸入熱區對齊整個底圖文字框
            input_box = pygame.Rect(
                modal.x + round(modal.width * 129 / 768),
                modal.y + round(modal.height * 390 / 708),
                round(modal.width * 220 / 768),
                round(modal.height * 36 / 708),
            )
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

            confirm_rect = pygame.Rect(
                modal.x + round(modal.width * 0.655),
                modal.y + round(modal.height * 0.625),
                round(modal.width * 0.175),
                round(modal.height * 0.085),
            )
            back_rect = pygame.Rect(
                modal.x + round(modal.width * 0.72),
                modal.y + round(modal.height * 0.735),
                round(modal.width * 0.11),
                round(modal.height * 0.075),
            )

            if editable:
                buttons["confirm"] = buttons["submit"] = confirm_rect
            if full_panel_img is None or not editable:
                ui.draw_button(screen, "確認讀數", confirm_rect, enabled=editable)
            elif confirm_rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (240, 210, 120), confirm_rect, width=2, border_radius=4)

            buttons["back"] = back_rect
            if full_panel_img is None:
                ui.draw_button(screen, "返回", back_rect, back_rect.collidepoint(mouse_pos))
            elif back_rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (240, 210, 120), back_rect, width=2, border_radius=4)

            status_msg = result.get("error") if editable else result["caption"]
            if status_msg:
                msg_surf = ui.font_small.render(status_msg, True, (255, 195, 139))
                screen.blit(msg_surf, msg_surf.get_rect(midbottom=(modal.centerx, input_box.top - 6)))

            return buttons

        if is_gate_panel:
            # 沿用底圖按鈕並局部覆蓋舊輸入框
            scale_x = modal.width / full_panel_img.get_width()
            scale_y = modal.height / full_panel_img.get_height()

            def panel_rect(x, y, width, height):
                return pygame.Rect(modal.x + round(x * scale_x), modal.y + round(y * scale_y),
                                   round(width * scale_x), round(height * scale_y))

            area = panel_rect(128, 389, 222, 39)
            pygame.draw.rect(screen, (17, 28, 39), area, border_radius=3)
            buttons["back"] = panel_rect(548, 511, 90, 45)
            buttons["panel_close"] = panel_rect(598, 119, 40, 39)
            submit = panel_rect(516, 448, 122, 46)
            if result["digits"] is None:
                ui.draw_button(screen, "確認讀數", submit, enabled=False)
            else:
                buttons.update(draw_dials(screen, ui, result["digits"], center_x=area.centerx, top=area.top))
                buttons["submit"] = submit
            for key in ("back", "panel_close", "submit"):
                if key in buttons and buttons[key].collidepoint(mouse_pos):
                    pygame.draw.rect(screen, (240, 210, 120), buttons[key], 2, border_radius=4)
            status = result["error"] or (result["caption"] if result["digits"] is None else "")
            if status:
                message = ui.font_small.render(status, True, (255, 195, 139))
                screen.blit(message, message.get_rect(midleft=panel_rect(298, 360, 0, 40).midleft))
            return buttons

        is_adjusted_two_btn = is_time_door or is_paper_panel or is_page_panel or is_monitor_panel or is_rift_panel
        is_shift_right_door = is_time_door or is_return_corridor
        btn_h = max(24, round(modal.height * 0.078))
        btn_y = modal.y + round(modal.height * 0.652)

        left_x = modal.x + round(modal.width * 0.521) if is_adjusted_two_btn else modal.x + round(modal.width * 0.487)
        left_w = max(56, round(modal.width * 0.122)) if is_adjusted_two_btn else max(56, round(modal.width * 0.125))

        right_x = modal.x + round(modal.width * 0.637) if is_adjusted_two_btn else modal.x + round(modal.width * 0.625)
        right_w = max(70, round(modal.width * 0.182)) if is_adjusted_two_btn else max(70, round(modal.width * 0.197))

        if is_shift_right_door:
            left_x += round(left_w / 3)
            right_x += round(right_w / 3)

        left_rect = pygame.Rect(left_x, btn_y, left_w, btn_h)
        right_rect = pygame.Rect(right_x, btn_y, right_w, btn_h)

        buttons["back"] = left_rect
        if left_rect.collidepoint(mouse_pos):
            pygame.draw.rect(screen, (240, 210, 120), left_rect, width=2, border_radius=4)

        result_dict = result if isinstance(result, dict) else {}
        options_dict = result_dict.get("options") if isinstance(result_dict.get("options"), dict) else {}
        option_keys = list(options_dict.keys())
        if option_keys:
            buttons[option_keys[0]] = right_rect
            if is_monitor_panel:
                buttons.setdefault("listen_recording", right_rect)
                buttons.setdefault("聽倒數錄音", right_rect)
            if right_rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (240, 210, 120), right_rect, width=2, border_radius=4)
        elif is_monitor_panel:
            for action_key in ("listen_recording", "play_recording", "聽倒數錄音"):
                buttons[action_key] = right_rect
            if right_rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (240, 210, 120), right_rect, width=2, border_radius=4)

        if result.get("error"):
            message = ui.font_small.render(result["error"], True, (255, 195, 139))
            screen.blit(message, message.get_rect(midbottom=(modal.centerx, btn_y - 6)))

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
