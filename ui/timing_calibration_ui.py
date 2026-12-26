from localization import localized_font
import pygame

from mechanisms.chapter4.timing_calibration import ARRIVAL, BEAT_DURATION, RECEIVE_WINDOWS, SEND_BEATS, SIGNAL_DELAY

BOARD = "assets/素材庫/第四章/相差兩拍/相差兩拍_背景板.png"
BLUE = (101, 224, 255)
VIOLET = (211, 177, 255)
GREEN = (146, 245, 201)
MISS = (255, 169, 132)
DIM = (105, 133, 157)


class TimingCalibrationUI:
    def __init__(self, game_ui):
        self.ui = game_ui
        self.fonts = {}

    def draw(self, screen, mouse_pos, state):
        canvas = screen if screen.get_size() == (800, 600) else pygame.Surface((800, 600))
        self.ui.draw_background_asset(canvas, BOARD)
        buttons = {}

        def label(title, x, y, size, color):
            if size not in self.fonts:
                self.fonts[size] = localized_font("microsoftjhenghei", size, bold=True)
            text = self.fonts[size].render(title, True, color)
            canvas.blit(text, text.get_rect(center=(x, y)))

        def button(key, area):
            scaled = self.ui.scale_rect(screen, dict(x=area.x, y=area.y, width=area.w, height=area.h))
            buttons[key] = scaled
            if scaled.collidepoint(mouse_pos):
                pygame.draw.rect(canvas, (245, 242, 255), area, 2, border_radius=8)

        def dot(x, color):
            pygame.draw.circle(canvas, color, (x, 282), 6)
            pygame.draw.circle(canvas, (245, 250, 255), (x, 282), 2)

        target = state.origin + SIGNAL_DELAY if state.playing and state.hit else state.target
        for i, n in enumerate(RECEIVE_WINDOWS):
            color = GREEN if n in state.delivered else BLUE if n == target else DIM
            x = 614 + i * 48
            pygame.draw.circle(canvas, color, (x, 91), 16, 2)
            label(str(n), x, 90, 16, color)
        label(f"讓訊號在第 {target} 拍抵達" if target else "雙向校準完成", 400, 176, 27, BLUE)
        for beat in SEND_BEATS:
            x = 102 + 85 * (beat - 1)
            if target and (beat <= target or beat == state.origin):
                active = beat == target
                color = BLUE if active else VIOLET
                face = pygame.Rect(x - 31, 315, 63, 69)
                pygame.draw.rect(canvas, (14, 48, 67) if active else (44, 35, 65), face, border_radius=7)
                pygame.draw.rect(canvas, color, face, 1, border_radius=7)
                label(str(beat), x, 335, 25, color)
                label("目標" if active else "發送", x, 365, 13, color)
                dot(x, color)
                if active:
                    label("接收", x, 256, 15, BLUE)
            if not state.playing and state.target:
                button(("send", beat), pygame.Rect(x - 38, 305, 76, 88))

        if state.can_transfer:
            area = pygame.Rect(252, 451, 296, 60)
            self.ui.draw_button(canvas, "傳輸樣本與資料", area, False, bg_color=(39, 83, 120))
            button("transfer", area)
        else:
            if state.playing:
                position = state.origin - 1 + min(ARRIVAL, state.elapsed) / BEAT_DURATION
                x = min(743, round(102.5 + 85 * position))
                color = GREEN if state.hit else MISS if state.hit is False else VIOLET
                pygame.draw.circle(canvas, color, (x, 282), 10, 2)
                dot(x, color)
            if state.hit is False:
                label("訊號超出軌道" if state.origin and state.origin + SIGNAL_DELAY > SEND_BEATS[-1] else "未對準接收點", 400, 457, 18, MISS)
                label("再試一次，已亮起的接收點會保留。", 400, 502, 15, MISS)
            elif state.playing:
                label("訊號已送達" if state.hit else "訊號傳送中", 400, 457, 18, GREEN if state.hit else VIOLET)
            else:
                label("從藍色目標往左數兩格，按下那個紫色鍵。", 400, 457, 17, (227, 239, 255))
                label("不用搶拍，選對位置就好。", 400, 502, 15, (149, 184, 212))
        if canvas is not screen:
            pygame.transform.smoothscale(canvas, screen.get_size(), screen)
        return buttons
