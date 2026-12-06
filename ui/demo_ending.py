import pygame


class DemoEnding:
    FADE_OUT, BLACK_HOLD, TITLE_IN, BUTTONS_IN = 1.0, 0.5, 0.8, 0.4
    DURATION = FADE_OUT + BLACK_HOLD + TITLE_IN + BUTTONS_IN

    def __init__(self):
        self.reset()

    def reset(self):
        self.elapsed = None
        self.background = None

    def start(self, background):
        if self.elapsed is None:
            self.elapsed = 0.0  # 每次試玩只啟動一次演出
            self.background = background

    @property
    def ready(self):
        return self.elapsed is not None and self.elapsed >= self.DURATION

    def update(self, dt):
        if self.elapsed is not None and not self.ready:
            self.elapsed = min(self.DURATION, self.elapsed + dt)
            if self.elapsed >= self.FADE_OUT:
                self.background = None  # 淡出後釋放最後場景畫面

    def draw(self, screen, mouse_pos, game_ui):
        screen.fill((0, 0, 0))
        if self.elapsed is None:
            return {}
        if self.background is not None:
            frame = pygame.transform.smoothscale(self.background, screen.get_size())
            frame.set_alpha(round(255 * (1 - self.elapsed / self.FADE_OUT)))
            screen.blit(frame, (0, 0))
            return {}

        title_time = self.elapsed - self.FADE_OUT - self.BLACK_HOLD
        title_alpha = round(255 * max(0, min(1, title_time / self.TITLE_IN)))
        buttons_alpha = round(255 * max(0, min(1, (title_time - self.TITLE_IN) / self.BUTTONS_IN)))
        # 按鈕完全顯示後才註冊命中範圍
        return game_ui.draw_demo_end(screen, mouse_pos, title_alpha, buttons_alpha, self.ready)
