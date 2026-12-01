import pygame

from mechanisms.chapter4.parkour_manager import PHYSICS


PAPER_LABELS = {"closed": "紙頁收起", "moving": "紙頁開合中", "flat": "紙頁完全平放"}


class ParkourUI:
    def __init__(self, game_ui):
        self.game_ui = game_ui
        self.surface = pygame.Surface((PHYSICS["width"], PHYSICS["height"]))

    def draw(self, screen, run):
        canvas = self.surface
        canvas.fill((16, 27, 44))
        camera = run.camera

        def display_rect(rect):
            return pygame.Rect(round(rect.x - camera), round(rect.y), round(rect.w), round(rect.h))

        for rect, state in run.platforms():
            if state in ("solid", "flat"):
                pygame.draw.rect(canvas, (159, 212, 198) if state == "flat" else (79, 130, 142),
                                 display_rect(rect))
            elif state in ("warning", "moving"):
                pygame.draw.rect(canvas, (245, 213, 156), display_rect(rect), 2)
        for label, rect in run.hazards().items():
            area = display_rect(rect)
            pygame.draw.rect(canvas, (162, 93, 91), area)
            self._write(label, (area.x + 4, area.y + 3))
        goal = run.level["goal"] - camera
        pygame.draw.line(canvas, (180, 236, 176), (goal, 218), (goal, PHYSICS["ground"]), 2)
        self._write("錨點", (goal + 4, 224))
        pygame.draw.rect(canvas, (223, 239, 249), display_rect(run.body()))

        self._write(f"追上回音 · {run.section + 1}/3 · {run.level['name']}", (20, 12), large=True)
        self._write("A/D 或 ←/→ 移動   Space 跳躍   S/↓ 滑行   Esc 設定", (20, 48))
        self._write(run.message or run.level["hint"], (20, 352))
        self._write(f"本段失敗 {run.failures[run.section]} 次", (20, 375))
        status = PAPER_LABELS.get(run.paper_state()) or run.cart_warning()
        if run.preview_remaining > 0:
            status = "觀察一次紙頁開合 · " + status
        if status:
            self._write(status, (20, 74))
        # 畫布縮放不回寫任何世界座標
        screen.fill((10, 15, 24))
        target = self.game_ui.get_fitted_image_rect(canvas, screen.get_rect())
        screen.blit(pygame.transform.smoothscale(canvas, target.size), target)

    def _write(self, text, at, *, large=False):
        font = self.game_ui.font_large if large else self.game_ui.font_small
        self.surface.blit(font.render(text, True, (235, 242, 239)), at)
