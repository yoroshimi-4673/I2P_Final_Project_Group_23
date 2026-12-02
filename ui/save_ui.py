from datetime import datetime

import pygame

from ui.dialogue_ui import wrap_text


class SaveUI:
    BACKGROUND = (223, 227, 224)
    PANEL = (242, 243, 237)
    INK = (35, 45, 43)
    MUTED = (72, 88, 83)
    BORDER = (116, 134, 128)
    FOCUS = (39, 63, 61)
    ON_FOCUS = (248, 249, 242)

    def __init__(self, game_ui):
        self.game_ui = game_ui
        self.thumbnails = {}

    def _rect(self, screen, x, y, width, height):
        return self.game_ui.scale_rect(screen, dict(x=x, y=y, width=width, height=height))

    def _text(self, screen, text, x, y, *, font=None, color=None, width=None):
        font = font or self.game_ui.font_small
        color = color or self.INK
        text = str(text)
        if width is not None:
            limit = self.game_ui.scale_x(screen, width)
            if font.size(text)[0] > limit:
                text = wrap_text(text, font, max(1, limit - font.size("…")[0]))[0] + "…"
        position = self.game_ui.scale_x(screen, x), self.game_ui.scale_y(screen, y)
        screen.blit(font.render(text, True, color), position)

    def _thumbnail(self, path):
        if path is None:
            return None
        try:
            stamp = path.stat().st_mtime_ns
            cached = self.thumbnails.get(path)
            if cached is None or cached[0] != stamp:
                self.thumbnails[path] = (stamp, pygame.image.load(path).convert_alpha())
            return self.thumbnails[path][1]
        except (OSError, pygame.error):
            return None

    def _draw_9slice_slot(self, screen, img, rect, border=135, border_scale=0.38):
        trimmed = img.get_bounding_rect()
        if trimmed.width > 0 and trimmed.height > 0:
            img = img.subsurface(trimmed)

        iw, ih = img.get_size()
        sb = max(12, min(border, iw // 3, ih // 3))
        db = max(10, min(int(sb * border_scale), rect.width // 4, rect.height // 3))
        x0, y0, w, h = rect.x, rect.y, rect.width, rect.height
        cw, ch = w - 2 * db, h - 2 * db
        scw, sch = iw - 2 * sb, ih - 2 * sb

        # 四角（等比例縮小以變薄）
        screen.blit(pygame.transform.smoothscale(img.subsurface((0, 0, sb, sb)), (db, db)), (x0, y0))
        screen.blit(pygame.transform.smoothscale(img.subsurface((iw - sb, 0, sb, sb)), (db, db)), (x0 + w - db, y0))
        screen.blit(pygame.transform.smoothscale(img.subsurface((0, ih - sb, sb, sb)), (db, db)), (x0, y0 + h - db))
        screen.blit(pygame.transform.smoothscale(img.subsurface((iw - sb, ih - sb, sb, sb)), (db, db)), (x0 + w - db, y0 + h - db))

        # 上下邊（取不含中間突出的平滑邊段）
        if cw > 0:
            screen.blit(pygame.transform.smoothscale(img.subsurface((sb, 0, scw, sb)), (cw, db)), (x0 + db, y0))
            screen.blit(pygame.transform.smoothscale(img.subsurface((sb, ih - sb, scw, sb)), (cw, db)), (x0 + db, y0 + h - db))

        # 左右邊（避開正中央大銅扣，改取上下平滑金屬邊段拉伸，避免壓到左邊縮圖）
        if ch > 0:
            side_h = max(8, sch // 4)
            screen.blit(pygame.transform.smoothscale(img.subsurface((0, sb, sb, side_h)), (db, ch)), (x0, y0 + db))
            screen.blit(pygame.transform.smoothscale(img.subsurface((iw - sb, sb, sb, side_h)), (db, ch)), (x0 + w - db, y0 + db))

        # 中央深色底
        if cw > 0 and ch > 0:
            screen.blit(pygame.transform.smoothscale(img.subsurface((sb, sb, scw, sch)), (cw, ch)), (x0 + db, y0 + db))

    def _buttons(self, screen, mouse, choices, center_x, y, focused_action=None, vertical=False):
        width = 270 if vertical else 150
        x = center_x - (width if vertical else len(choices) * (width + 16) - 16) // 2
        buttons = {}
        for key, label in choices:
            rect = self._rect(screen, x, y, width, 38)
            focused = key == focused_action
            color = self.FOCUS if focused else (93, 110, 106)
            self.game_ui.draw_button(screen, label, rect, rect.collidepoint(mouse), bg_color=color)
            if focused:
                pygame.draw.rect(screen, self.INK, rect.inflate(4, 4), width=2, border_radius=8)
            buttons[key] = rect
            if vertical:
                y += 56
            else:
                x += width + 16
        return buttons

    def draw_background(self, screen, ingame):
        if not ingame:
            screen.fill(self.BACKGROUND)
            return
        shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        shade.fill((*self.BACKGROUND, 236))
        screen.blit(shade, (0, 0))

    def draw_title(self, screen, title):
        self._text(screen, title, 55, 32, font=self.game_ui.font_large)
        pygame.draw.rect(screen, self.BORDER, self._rect(screen, 55, 82, 690, 1))

    def draw_footer_hint(self, screen, *, text=None, horizontal=False, dismiss_only=False):
        pygame.draw.rect(screen, self.BORDER, self._rect(screen, 55, 544, 690, 1))
        if text is not None:
            hint = text
        elif dismiss_only:
            hint = "Enter 確定    Esc 返回"
        elif horizontal:
            hint = "← → 選擇    Enter 確認    Esc 取消"
        else:
            hint = "↑ ↓ 選擇    Enter 確認    Esc 返回"
        self._text(screen, hint, 55, 561, color=self.MUTED)

    def draw(self, screen, mouse, controller):
        self.draw_background(screen, controller.operation == "save" or controller.return_after_save)
        if controller.mode == "start":
            self.draw_title(screen, "開始遊戲")
            self.draw_footer_hint(screen)
            return self._buttons(
                screen, mouse, controller.action_choices(), 190, 120,
                controller.focused_action, vertical=True,
            )
        if controller.mode in ("slots", "delete_select"):
            return self.draw_slots(screen, mouse, controller)
        return self.draw_confirmation(screen, mouse, controller)

    def draw_confirmation(self, screen, mouse, controller):
        message, choices = controller.confirmation()
        modal = self._rect(screen, 110, 190, 580, 220)
        pygame.draw.rect(screen, self.PANEL, modal, border_radius=8)
        pygame.draw.rect(screen, self.FOCUS, modal, width=2, border_radius=8)
        font = self.game_ui.font_ui
        width = self.game_ui.scale_x(screen, 524)
        lines = wrap_text(message, font, width)
        y = self.game_ui.scale_y(screen, 231)
        for line in lines:
            surface = font.render(line, True, self.INK)
            screen.blit(surface, surface.get_rect(midtop=(modal.centerx, y)))
            y += font.get_linesize()
        hint = "← → 選擇    Enter 確認    Esc 返回" if controller.mode in (
            "delete_confirm_1", "delete_confirm_2"
        ) else None
        self.draw_footer_hint(screen, text=hint, horizontal=True, dismiss_only=len(choices) == 1)
        return self._buttons(screen, mouse, choices, 400, 344, controller.focused_action)

    def draw_slots(self, screen, mouse, controller):
        titles = {"new": "新遊戲", "load": "讀取遊戲", "save": "存檔"}
        deleting = controller.mode == "delete_select"
        self.draw_title(screen, "刪除存檔" if deleting else titles[controller.operation])
        if deleting:
            self._text(screen, "請選擇欲刪除的存檔。", 55, 91, color=self.MUTED)
        buttons = {}
        for index, (slot, info) in enumerate(controller.slots.items()):
            y = (119 if deleting else 105) + 135 * index
            row = self._rect(screen, 55, y, 690, 120)
            focused = controller.focused_slot == slot
            hovered = row.collidepoint(mouse)
            slot_frame_img = self.game_ui.load_image("assets/素材庫/UI/UI框/存檔欄框.png")
            if slot_frame_img is not None:
                self._draw_9slice_slot(screen, slot_frame_img, row, border=135, border_scale=0.38)
                color = self.ON_FOCUS
                if focused:
                    overlay = pygame.Surface(row.size, pygame.SRCALPHA)
                    overlay.fill((255, 235, 160, 45))
                    screen.blit(overlay, row.topleft)
                    pygame.draw.rect(screen, (240, 210, 120), row, width=2, border_radius=6)
                elif hovered:
                    pygame.draw.rect(screen, (210, 221, 216), row, width=2, border_radius=6)
            else:
                fill = self.FOCUS if focused else (210, 221, 216) if hovered else self.PANEL
                color = self.ON_FOCUS if focused else self.INK
                pygame.draw.rect(screen, fill, row, border_radius=6)
                pygame.draw.rect(screen, self.INK if focused or hovered else self.BORDER,
                                 row, width=2 if focused or hovered else 1, border_radius=6)
            self._text(screen, f"SLOT {slot}", 95, y + 20, color=color)
            if slot == controller.active_save_slot:
                self._text(screen, "CURRENT", 625, y + 20, color=color)
            self.draw_thumbnail(screen, info, y)
            self.draw_slot_metadata(screen, info, y, color)
            buttons[slot] = row
        hint = None
        if deleting:
            hint = "↑ ↓ 選擇    Enter 選取    Esc 返回"
        elif controller.operation == "load":
            hint = "↑ ↓ 選擇    Enter 讀取    R 刪除存檔    Esc 返回"
        self.draw_footer_hint(screen, text=hint)
        buttons.update(self._buttons(screen, mouse, (("back", "返回"),), 670, 552))
        return buttons

    def draw_thumbnail(self, screen, info, y):
        preview = self._rect(screen, 95, y + 44, 112, 56)
        pygame.draw.rect(screen, (62, 72, 74), preview, border_radius=4)
        image = self._thumbnail(info["thumbnail_path"])
        if image is not None:
            scaled = self.game_ui.scale_image_to_fit(image, preview)
            screen.blit(scaled, scaled.get_rect(center=preview.center))
        else:
            label = "NO IMAGE" if info["exists"] else "—"
            text = self.game_ui.font_small.render(label, True, self.INK)
            screen.blit(text, text.get_rect(center=preview.center))

    def draw_slot_metadata(self, screen, info, y, color):
        font = self.game_ui.font_ui
        if not info["exists"]:
            status = "CORRUPTED DATA" if info["status"] == "CORRUPTED" else "NO DATA"
            self._text(screen, status, 224, y + 58, font=font, color=color)
            return

        metadata = info["metadata"]
        self._text(screen, metadata.get("chapter_name", ""), 224, y + 40, font=font, color=color, width=265)
        self._text(screen, metadata.get("space_name", ""), 224, y + 70, font=font, color=color, width=265)
        seconds = max(0, int(metadata.get("play_time", 0)))
        hours, minutes = divmod(seconds // 60, 60)
        self._text(screen, "PLAY TIME", 506, y + 42, color=color)
        self._text(screen, f"{hours:02d}:{minutes:02d}:{seconds % 60:02d}", 506, y + 66, font=font, color=color)

        saved_at = str(metadata.get("saved_at", ""))
        try:
            date = datetime.fromisoformat(saved_at)
        except ValueError:
            self._text(screen, saved_at, 506, y + 86, color=color, width=195)
        else:
            self._text(screen, date.strftime("%Y-%m-%d"), 614, y + 45, color=color)
            self._text(screen, date.strftime("%H:%M"), 614, y + 70, color=color)
