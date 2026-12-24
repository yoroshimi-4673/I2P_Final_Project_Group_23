"""共用調查面板內的 67 王比賽。"""
import pygame
from localization import translate
from managers.sixty_seven_manager import COUNTDOWN_MS, INTRO_MS, PENALTY_MS, TARGET

ROOT = "assets/素材庫/彩蛋素材庫/03_67王/"
GOLD = (255, 216, 124)
MINT = (113, 225, 199)
WHITE = (229, 240, 237)
RED = (255, 141, 125)


def draw_race(panel, screen, mouse):
    race = panel.result["race"]
    ui = panel.game_ui
    scale = min(screen.get_width() / 800, screen.get_height() / 600)
    modal = panel.draw_modal_base(screen, round(684 * scale), round(500 * scale))
    buttons = {}

    def box(x, y, w, h):
        return pygame.Rect(modal.x + round(x * scale), modal.y + round(y * scale),
                           round(w * scale), round(h * scale))

    def label(text, y, color=WHITE, size=26, x=342, width=600):
        font = ui.font_large if size >= 30 else ui.font_ui
        image = font.render(text, True, color)
        ratio = min(size * scale / image.get_height(), width * scale / image.get_width())
        image = pygame.transform.smoothscale_by(image, ratio)
        screen.blit(image, image.get_rect(center=box(x, y, 0, 0).center))

    def button(key, title, x, y, w=188, active=False):
        rect = box(x, y, w, 50)
        enabled = key not in ("6", "7") or race.phase == "race"
        ui.draw_button(screen, title, rect, rect.collidepoint(mouse) or active, enabled=enabled)
        if active:
            pygame.draw.rect(screen, GOLD, rect, 3, border_radius=6)
        buttons[key] = rect

    def bar(title, count, y, color):
        label(title, y, color, x=96)
        rect = box(154, y - 9, 362, 18)
        pygame.draw.rect(screen, (46, 65, 73), rect, border_radius=6)
        rect.width = round(rect.width * count / TARGET)
        if rect.width:
            pygame.draw.rect(screen, color, rect, border_radius=6)
        label(f"{count} / {TARGET}", y, x=581)

    phase = race.phase
    target = translate("第 {round}/3 輪　目標 {time:.2f} 秒").format(
        round=race.round_number, time=race.computer_ms / 1000)
    if phase in ("intro", "rules"):
        # 素材清單僅提供總時長，六幀等分，規則頁保留末幀。
        frame = min(6, 1 + race.elapsed_ms * 6 // INTRO_MS)
        ui.draw_asset(screen, ROOT + f"過場_挑戰者登場/{frame:02}.png", box(237, 20, 210, 210))
        if phase == "rules":
            label(target, 246, GOLD, 34)
            label("從 6 開始，交替按 6、7，共按對 67 下。", 297)
            label("按錯不計次，每次加罰 0.67 秒。", 334)
            label("挑戰67王，三輪全勝獲得「67王」徽章。", 371, MINT)
            button("start", "開始比賽", 133, 410)
    else:
        ui.draw_asset(screen, ROOT + "67王挑戰者.png", box(47, 26, 90, 90))
        if phase == "result":
            heading = {"player": "你是 67 王！" if race.champion else "本輪勝利", "tie": "平手", "computer": "電腦勝出"}[race.result]
        elif phase == "countdown":
            heading = translate("準備起跑   {seconds}").format(seconds=(COUNTDOWN_MS - race.elapsed_ms + 999) // 1000)
        else:
            heading = translate("下一鍵   {key}").format(key=race.next_digit)
        label(heading, 62, GOLD, 38)
        label(target, 110, MINT, 23)
        bar("玩家", race.correct_count, 146, MINT)
        bar("電腦", race.computer_count, 201, GOLD)
        score = (translate("未完成") if phase == "result" and race.correct_count < TARGET
                 else translate("{score:.2f} 秒").format(score=race.score / 100))
        label(translate("玩家（含加罰） {score}     電腦  {time:.2f} 秒").format(
            score=score, time=race.computer_ms / 1000), 257)
        label(translate("按錯 {count} 次     累計加罰 +{time:.2f} 秒").format(
            count=race.mistakes, time=race.mistakes * PENALTY_MS / 1000), 296,
              RED if race.error else WHITE)
        if phase == "result":
            action = "再挑戰三輪" if race.champion else "下一輪" if race.result == "player" else "重試本輪"
            button("start", action, 133, 410)
        else:
            for digit, x in ((6, 180), (7, 354)):
                button(str(digit), str(digit), x, 329, 150, phase == "race" and race.next_digit == digit)
            if race.error:
                label("按錯了！ +0.67 秒", 432, RED, x=212, width=235)
    button("leave", "回到走廊", 363, 410)
    return buttons
