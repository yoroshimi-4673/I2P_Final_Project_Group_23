import pygame

from localization import get_language

from mechanisms.chapter4.time_link import ERAS
from ui.dialogue_ui import wrap_text


PROJECTIONS = {
    "past": ("T-3｜過去", "T3", "生日窗台",
             "assets/素材庫/第四章/回聲門支線/物件/帶刻痕的木門框.png", (.25, .79)),
    "present": ("T+0｜現在", "T0", "三〇七病房",
                "assets/素材庫/第二章/T+0/empty_paper.png", (.51, .49)),
    "future": ("T+7｜未來", "T7", "日記第六頁",
               "assets/素材庫/第四章/物件/陪伴日記.png", (.58, .58)),
}
ACTIONS = {"carve": "在門框刻下三角", "rub": "把拓印夾進日記", "reply": "在拓印上留下回信"}


class TimeLinkUI:
    def __init__(self, game_ui):
        self.game_ui = game_ui

    def caption(self, state):
        # These three instructions need compact wording for the two-line caption.
        if get_language() == "en":
            if state.era == "past" and not state.carved:
                return ("The birthday ribbon on the sill forms a triangle. "
                        "Carve it into the bare wooden doorframe.")
            if state.era == "present" and state.carved and not state.rubbed:
                return ("Li Nian measured her height here at seven. "
                        "Make a paper rubbing of the old triangle on the doorframe.")
            if state.era == "future" and state.rubbed and not state.queued:
                return ("The rubbing from the present is on page six. "
                        "Have the other Li Chen reply with two dots beside the triangle.")
        if state.era == "past":
            return ("彩帶下方的木框留著三角。到現在的病房看看這道痕跡。" if state.carved else
                    "生日窗台有一截折成三角的彩帶。門框還空著，可以把形狀刻進木頭。")
        if state.era == "present":
            if not state.carved:
                return "門框只有身高刻度。這一格還在等過去留下的記號。"
            return ("你把三角拓印夾在第六頁。切到未來，就能看看紙有沒有留下來。" if state.rubbed else
                    "七歲的黎念量過身高，門框旁留著過去的三角。抽出一張紙，可以把刻痕拓下來。")
        if not state.rubbed:
            return "第六頁的夾層還沒有紙。現在若留下拓印，這裡才會收到。"
        return ("回信已寫好。另一座控制台還在等校準。" if state.queued else
                "第六頁多了現在放進來的拓印。讓另一個黎琛在三角旁按兩個小點，回給現在。")

    @staticmethod
    def draw_marks(screen, fitted, anchor, dotted=False):
        # 記號定位以實際縮放後的物件為準
        x = fitted.x + round(fitted.width * anchor[0])
        y = fitted.y + round(fitted.height * anchor[1])
        radius = max(4, round(min(fitted.size) * .05))
        ink = (70, 39, 23)
        pygame.draw.polygon(screen, ink, [(x, y - radius), (x - radius, y + radius),
                                          (x + radius, y + radius)], max(1, radius // 4))
        if dotted:
            for offset in (2, 3):
                pygame.draw.circle(screen, ink, (x + offset * radius, y + radius // 2), max(2, radius // 4))

    def draw_evidence(self, screen, state, area, *, receiving=False):
        ui = self.game_ui
        _, _, _, asset, anchor = PROJECTIONS[state.era]
        if receiving:
            asset, anchor = PROJECTIONS["future"][3:]
        pygame.draw.rect(screen, (31, 36, 45), area)
        image = ui.load_image(asset)
        bounds = area.inflate(-24, -24)
        fitted = ui.get_fitted_image_rect(image, bounds) if image is not None else bounds
        if image is not None:
            ui.draw_asset(screen, asset, fitted)
        else:
            ui.draw_placeholder_rect(screen, fitted, PROJECTIONS[state.era][2], fit_label=True)
        marked = state.rubbed if state.era == "future" else state.carved
        if receiving:
            # 將回訊拓印疊在日記第六頁
            paper = pygame.Rect(0, 0, fitted.width // 4, fitted.height // 4)
            paper.center = (fitted.x + round(fitted.width * .66), fitted.y + round(fitted.height * .48))
            ui.draw_asset(screen, PROJECTIONS["present"][3], paper)
            self.draw_marks(screen, paper, (.40, .48), dotted=True)
        elif marked:
            self.draw_marks(screen, fitted, anchor, state.era == "future" and state.queued)
        pygame.draw.rect(screen, (114, 132, 150), area, 1)

    def draw(self, screen, mouse_pos, game, *, receiving=False):
        state, ui = game.time_link, self.game_ui
        _, room, detail, _, _ = PROJECTIONS[state.era]
        screen.fill((18, 24, 34))

        def rect(x, y, width, height):
            return ui.scale_rect(screen, dict(x=x, y=y, width=width, height=height))

        title = ui.font_large.render("把記號留到明天", True, (243, 231, 195))
        screen.blit(title, title.get_rect(center=rect(400, 47, 0, 0).center))
        buttons = {}
        for index, era in enumerate(ERAS if not receiving else ("present",)):
            tab = rect(139 + index * 181, 84, 160, 43)
            if not receiving:
                buttons[era] = tab
            ui.draw_button(screen, PROJECTIONS[era][0], tab, tab.collidepoint(mouse_pos),
                           bg_color=(64, 104, 106) if era == state.era else (37, 50, 67))
        room_rect = rect(36, 146, 380, 285)
        ui.draw_space(screen.subsurface(room_rect), game, (-1, -1), projection_space=room)
        pygame.draw.rect(screen, (114, 132, 150), room_rect, 1)
        detail_label = ui.font_ui.render(detail, True, (224, 229, 235))
        screen.blit(detail_label, detail_label.get_rect(center=rect(596, 163, 0, 0).center))
        self.draw_evidence(screen, state, rect(455, 183, 282, 248), receiving=receiving)
        caption = rect(45, 447, 710, 74)
        message = ("現在的日記裡多出一張紙。原來的三角旁，出現了兩個只在未來按下的小點。"
                   if receiving else self.caption(state))
        for index, line in enumerate(wrap_text(message, ui.font_ui, caption.width)):
            label = ui.font_ui.render(line, True, (224, 229, 235))
            screen.blit(label, label.get_rect(midtop=(caption.centerx, caption.top + index * ui.font_ui.get_linesize())))
        action = "receive" if receiving and not state.received else state.available_action()
        if action:
            buttons[action] = rect(256, 531, 288, 45)
            title = "接下未來的回信" if action == "receive" else ACTIONS[action]
            ui.draw_button(screen, title, buttons[action], buttons[action].collidepoint(mouse_pos))
        return buttons
