import pygame

from mechanisms.chapter4.timing_calibration import RECEIVE_WINDOWS, SEND_BEATS, SIGNAL_DELAY
from ui.dialogue_ui import wrap_text


class TimingCalibrationUI:
    def __init__(self, game_ui):
        self.ui = game_ui

    def draw(self, screen, mouse_pos, state):
        violet = state.side == "violet"
        accent = (89, 54, 115) if violet else (39, 83, 120)
        screen.fill((21, 18, 33) if violet else (15, 24, 34))
        buttons = {}

        def rect(x, y, width, height):
            return self.ui.scale_rect(screen, dict(x=x, y=y, width=width, height=height))

        def button(key, title, x, y, width, height, *, selected=False, enabled=True):
            area = rect(x, y, width, height)
            if enabled:
                buttons[key] = area
            self.ui.draw_button(screen, title, area, area.collidepoint(mouse_pos),
                                enabled=enabled, bg_color=accent if selected else (40, 51, 65))

        def label(title, x, y, *, font=None):
            text = (font or self.ui.font_ui).render(title, True, (238, 236, 244))
            screen.blit(text, text.get_rect(center=rect(x, y, 0, 0).center))

        label("相差兩拍", 400, 40, font=self.ui.font_large)
        button("violet", "紫色控制台", 208, 74, 180, 42, selected=violet)
        button("blue", "藍色控制台", 412, 74, 180, 42, selected=not violet)
        frame = rect(635, 135, 129, 124)
        self.ui.draw_shared_ui_asset(screen, "frames.console", frame)
        self.ui.draw_item_asset(screen, "c_terminal", frame.inflate(-16, -16))
        small = self.ui.font_small
        if state.confirmed:
            # 確認燈在紫台與藍台同步顯示
            pygame.draw.rect(screen, (153, 239, 176), frame, 2, border_radius=6)
            label("已確認", 699, 281, font=small)

        if violet:
            label("測試拍數", 330, 146)
            for beat in SEND_BEATS:
                button(("test_beat", beat), str(beat), 60 + (beat - 1) * 69, 174, 57, 40,
                       selected=beat == state.test_beat, enabled=not state.confirmed)
            button("send_test", "送出測試訊號", 209, 232, 242, 42, enabled=not state.confirmed)
            label(f"正式排程　已排定 {len(state.plan)} / 3 個訊號", 330, 312)
            for beat in SEND_BEATS:
                button(("plan_beat", beat), str(beat), 60 + (beat - 1) * 69, 342, 57, 44,
                       selected=beat in state.plan, enabled=not state.confirmed)
            status = state.error or (f"第 {state.test_signal} 拍的測試訊號已送出。切到藍台試播。"
                                     if state.test_signal else "設定正式發送位置，切到藍台查看抵達時間。")
        else:
            matched = state.matched_windows()
            for row, name in enumerate(("拍數", "發送", "抵達", "接收窗")):
                label(name, 61, 157 + row * 48, font=small)
                for beat in range(1, 11):
                    area = rect(111 + (beat - 1) * 50, 137 + row * 48, 45, 40)
                    active = beat == state.cursor
                    pygame.draw.rect(screen, accent if active else (34, 48, 64), area)
                    pygame.draw.rect(screen, (172, 218, 244) if active else (75, 91, 106), area, 2 if active else 1)
                    if row == 0:
                        label(str(beat), 133 + (beat - 1) * 50, 157, font=small)
                    elif row == 1 and beat <= state.cursor and beat in state.sent:
                        pygame.draw.rect(screen, (215, 177, 246), area.inflate(-area.width // 2, -area.height // 2))
                    elif row == 2 and beat <= state.cursor and beat - SIGNAL_DELAY in state.sent:
                        pygame.draw.circle(screen, (155, 219, 250), area.center, max(3, area.height // 5))
                    elif row == 3 and beat in RECEIVE_WINDOWS:
                        pygame.draw.circle(screen, (153, 239, 176) if beat in matched else (241, 207, 136),
                                           area.center, max(3, area.height // 4), 0 if beat in matched else 2)
            label(f"第 {state.cursor} 拍　｜　已對上 {len(matched)} / 3 個接收窗", 400, 352)
            if not state.confirmed:
                button(("play", "test"), "播放試送", 65, 395, 145, 44, enabled=bool(state.test_signal))
                button(("play", "plan"), "播放排程", 240, 395, 145, 44, enabled=bool(state.plan))
                button("pause", "暫停", 415, 395, 145, 44, enabled=state.playing)
                button("step", "逐拍", 590, 395, 145, 44, enabled=bool(state.plan or state.test_signal))
            if state.can_transfer:
                button("transfer", "傳輸樣本與資料", 280, 517, 240, 47, selected=True)
            if state.confirmed:
                status = "藍台已回傳確認，紫台已收到確認。"
            elif state.finished and state.preview == "plan":
                status = f"已對上 {len(matched)} / 3 個接收窗。回紫台調整發送位置。"
            else:
                status = "訊號晚兩拍抵達。實心接收窗代表已對準。"
        if state.confirmed and violet:
            status = "紫台已收到確認，藍台已回傳確認。"
        for index, line in enumerate(wrap_text(status, small, rect(45, 0, 710, 0).width)):
            text = small.render(line, True, (238, 236, 244))
            screen.blit(text, text.get_rect(midtop=(screen.get_width() // 2,
                                                   rect(0, 457, 0, 0).top + index * small.get_linesize())))
        return buttons
