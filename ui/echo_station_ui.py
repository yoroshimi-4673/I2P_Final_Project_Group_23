import pygame

from story.echo_story import ROOT
from ui.coordinate_ui import draw_dials, draw_photo_back
from ui.dialogue_ui import wrap_text

DEBUG_ANCHOR_BOXES = True  # 對齊底圖後可改為 False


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


def get_anchor_code(interaction_ui):
    if interaction_ui is None:
        return ""
    result = getattr(interaction_ui, "result", None)
    if not isinstance(result, dict):
        return ""
    anchor_code = result.get("anchor_code")
    if isinstance(anchor_code, str):
        return "".join(ch for ch in anchor_code if ch.isdigit())[:4]
    digits = result.get("digits")
    if isinstance(digits, (list, tuple)) and len(digits) > 0:
        return "".join(str(d) for d in digits[:4] if str(d).isdigit())
    return ""


def set_anchor_code(interaction_ui, code_str):
    if interaction_ui is None:
        return ""
    cleaned = "".join(ch for ch in str(code_str or "") if ch.isdigit())[:4]
    result = getattr(interaction_ui, "result", None)
    if not isinstance(result, dict):
        result = {}
        try:
            interaction_ui.result = result
        except Exception:
            return cleaned
    result["anchor_code"] = cleaned
    if isinstance(result.get("digits"), list):
        padded = (cleaned + "0000")[:4]
        result["digits"] = [int(ch) for ch in padded]
    return cleaned


def handle_anchor_key(interaction_ui, event):
    try:
        if interaction_ui is None or event is None:
            return None
        if getattr(event, "type", None) != pygame.KEYDOWN:
            return None
        if getattr(interaction_ui, "mode", None) != "echo_station":
            return None
        if getattr(interaction_ui, "current_object_id", None) != "e2_anchor":
            return None
        if not isinstance(getattr(interaction_ui, "result", None), dict):
            interaction_ui.result = {}

        code = get_anchor_code(interaction_ui)
        key = getattr(event, "key", None)

        if key == pygame.K_ESCAPE:
            return "back"
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return "confirm"
        if key == pygame.K_BACKSPACE:
            set_anchor_code(interaction_ui, code[:-1])
            interaction_ui.result["error"] = ""
            return "typing"

        digit_keys = {
            pygame.K_0: "0", pygame.K_1: "1", pygame.K_2: "2", pygame.K_3: "3", pygame.K_4: "4",
            pygame.K_5: "5", pygame.K_6: "6", pygame.K_7: "7", pygame.K_8: "8", pygame.K_9: "9",
            pygame.K_KP0: "0", pygame.K_KP1: "1", pygame.K_KP2: "2", pygame.K_KP3: "3", pygame.K_KP4: "4",
            pygame.K_KP5: "5", pygame.K_KP6: "6", pygame.K_KP7: "7", pygame.K_KP8: "8", pygame.K_KP9: "9",
        }
        ch = digit_keys.get(key)
        if ch is not None:
            set_anchor_code(interaction_ui, (code + ch) if len(code) < 4 else (code[:3] + ch))
            interaction_ui.result["error"] = ""
            return "typing"
        return None
    except Exception as exc:
        print(f"[handle_anchor_key] {exc}")
        return None


def handle_anchor_click(interaction_ui, buttons, pos):
    try:
        if interaction_ui is None or not isinstance(buttons, dict):
            return None
        if getattr(interaction_ui, "mode", None) != "echo_station":
            return None
        if getattr(interaction_ui, "current_object_id", None) != "e2_anchor":
            return None

        back_rect = buttons.get("back")
        if isinstance(back_rect, pygame.Rect) and back_rect.collidepoint(pos):
            return "back"

        confirm_rect = buttons.get("confirm")
        if isinstance(confirm_rect, pygame.Rect) and confirm_rect.collidepoint(pos):
            return "confirm"

        # 純鍵盤輸入模式下不透過上下格調整數字，僅保留輸入框聚焦與確認/返回按鈕

        box_rect = buttons.get("anchor_input_box")
        if isinstance(box_rect, pygame.Rect) and box_rect.collidepoint(pos):
            if isinstance(interaction_ui.result, dict):
                interaction_ui.result["anchor_focused"] = True
            return "handled"
        return None
    except Exception as exc:
        print(f"[handle_anchor_click] {exc}")
        return None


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
    is_rift_panel = (panel == "裂隙通往機房") or (isinstance(target, str) and target.startswith("e3_"))
    is_return_corridor = (panel == "回白色通道") or (isinstance(target, str) and target.startswith("e2_exit_"))
    is_anchor_panel = target == "e2_anchor"
    panel_asset = (ROOT + "UI/" + panel + ".png") if panel else None
    full_panel_img = ui.load_image(panel_asset) if panel_asset else None

    if full_panel_img is not None and (
        target == "c_terminal"
        or is_echo_door
        or is_time_door
        or is_frame_panel
        or is_paper_panel
        or is_page_panel
        or is_monitor_panel
        or is_rift_panel
        or is_return_corridor
        or is_anchor_panel
    ):
        bounds = pygame.Rect(16, 16, screen.get_width() - 32, screen.get_height() - 32)
        modal = ui.get_fitted_image_rect(full_panel_img, bounds)
        ui.draw_asset(screen, panel_asset, modal)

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
            # 往左對齊底圖「四位數字」下方輸入框（若仍差幾像素可微調 0.215 與 0.225）
            input_box = pygame.Rect(
                modal.x + round(modal.width * 0.215),
                modal.y + round(modal.height * 0.542),
                round(modal.width * 0.225),
                round(modal.height * 0.055),
            )
            buttons["anchor_input_box"] = input_box

            code = get_anchor_code(interaction_ui)
            slot_w = max(1, input_box.width // 4)
            for idx in range(4):
                cell = pygame.Rect(input_box.x + idx * slot_w, input_box.y, slot_w, input_box.height)
                ch = code[idx] if idx < len(code) else "_"
                color = (225, 255, 245) if idx < len(code) else (120, 150, 148)
                glyph = ui.font_ui.render(ch, True, color)
                screen.blit(glyph, glyph.get_rect(center=cell.center))

            if DEBUG_ANCHOR_BOXES:
                pygame.draw.rect(screen, (90, 220, 255), input_box, width=1, border_radius=3)
            if input_box.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (240, 210, 120), input_box, width=2, border_radius=4)

            result_dict = result if isinstance(result, dict) else {}
            option_keys = list((result_dict.get("options") or {}).keys())
            confirm_key = option_keys[0] if option_keys else "confirm"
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

            buttons["confirm"] = confirm_rect
            buttons[confirm_key] = confirm_rect
            if DEBUG_ANCHOR_BOXES:
                pygame.draw.rect(screen, (255, 200, 90), confirm_rect, width=1, border_radius=3)
                pygame.draw.rect(screen, (120, 255, 160), back_rect, width=1, border_radius=3)
            if confirm_rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (240, 210, 120), confirm_rect, width=2, border_radius=4)

            buttons["back"] = back_rect
            if back_rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (240, 210, 120), back_rect, width=2, border_radius=4)

            status_msg = result_dict.get("error") or result_dict.get("message") or ""
            if status_msg:
                msg_surf = ui.font_small.render(status_msg, True, (255, 195, 139))
                screen.blit(msg_surf, msg_surf.get_rect(midbottom=(modal.centerx, input_box.top - 6)))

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