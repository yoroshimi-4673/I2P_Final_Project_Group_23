"""把主迴圈事件轉為球場操作，離場時丟棄整場挑戰。"""
import pygame
from managers.basketball_manager import Match, COURT, BADGE, BGM
from managers.interaction_manager import achievement_notification
from managers.interaction_target_manager import court_available, court_revealed

KEYS = {
    pygame.K_a: "left", pygame.K_LEFT: "left", pygame.K_d: "right", pygame.K_RIGHT: "right",
    pygame.K_w: "up", pygame.K_UP: "up", pygame.K_s: "down", pygame.K_DOWN: "down",
    pygame.K_SPACE: "shoot", pygame.K_f: "defend", pygame.K_ESCAPE: "leave",
    pygame.K_RETURN: "next",
}


class BasketballController:
    def __init__(self, game, ui, story):
        self.game, self.ui, self.story = game, ui, story
        self.match = self.preset = None
        self.audio_sink = None
        self.keys = set()
        self.clear()

    def clear(self):
        self.keys.clear()
        self.mouse = None
        self.held = False
        self.tap = 0

    def open(self, player, viewport):
        if self.ui.is_open() or not court_revealed(self.game, player, viewport, self.ui.game_ui.ui_layout):
            return False
        self.story.dismiss_chapter2_entry()
        self.trial = self.game.egg_save_locked or self.game.chapter3_trial
        self.paused = self.resume = False
        self._restart()
        return True

    def _restart(self):
        self.clear()
        self.pending = self.checked = False
        self.match = Match()
        self.ui.current_object_id = COURT
        self.ui.mode = "basketball"
        self.ui.result = {"match": self.match, "bgm": BGM}
        self.game.egg_save_locked = True

    def close(self):
        self.preset = None
        self.clear()
        if self.match:
            self.match = None
            self.pending = False
            self.game.egg_save_locked = self.trial and self.game.chapter3_trial
            if self.ui.current_object_id == COURT:
                self.ui.close()

    def update(self, dt):
        m = self.match
        if not m:
            return
        if not court_available(self.game) or self.ui.current_object_id != COURT or not self.ui.is_open():
            self.close()
            return
        if self.paused or self.resume:
            self.resume = False
            return
        if dt:
            self.ui.result.pop("sound_events", None)
        directions = {KEYS[k] for k in self.keys}
        dt = min(dt, .25)
        while dt > 0:
            step = min(dt, self.tap) if self.tap else dt
            active = directions | {self.mouse}
            m.advance(step, ("right" in active) - ("left" in active), ("down" in active) - ("up" in active))
            dt -= step
            self.tap = max(0, self.tap - step)
            if not self.tap and not self.held:
                self.mouse = None
        # 成績落定即入袋，等過場結束才疊上共用通知。
        if m.champion and not self.checked:
            self.checked = True
            self.pending = self.game.grant_achievement(BADGE)
            if self.pending:
                m.events.append("basket_achievement")  # achievement_unlocked 由共用通知提供
        self.game.egg_save_locked = self.trial or not m.records
        if self.pending and m.records:
            self.pending = False
            self.ui.push_current()
            self.ui.notification = achievement_notification(BADGE, self.ui.objects)
            self.ui.mode = "item_notification"
        if m.events:
            self.ui.result["sound_events"] = tuple(m.events)
            if self.audio_sink:
                self.audio_sink(m, m.events)
            m.events.clear()

    def event(self, event, buttons):
        if event.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWFOCUSGAINED):
            self.clear()
            self.paused = event.type == pygame.WINDOWFOCUSLOST
            self.resume = not self.paused
        elif self.paused:
            return
        elif event.type == pygame.KEYUP:
            self.keys.discard(event.key)
        elif event.type == pygame.KEYDOWN and event.key in KEYS:
            if event.key not in self.keys and not getattr(event, "repeat", False):
                self.keys.add(event.key)
                action = KEYS[event.key]
                if action != "next" or "next" in buttons or self.ui.mode == "item_notification":
                    self.action(action)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.click(buttons, event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.held = False
            if not self.tap:
                self.mouse = None

    def click(self, buttons, pos):
        if self.paused:
            return
        for key, rect in buttons.items():
            if rect.collidepoint(pos):
                if key in ("left", "right", "up", "down"):
                    self.mouse, self.held, self.tap = key, True, .105
                else:
                    self.action(key)
                break

    def action(self, key):
        m = self.match
        if not m or not court_available(self.game):
            self.close()
            return
        if self.ui.mode == "item_notification":
            if key in ("next", "leave", "ok"):
                self.ui.go_back()
            return
        if key == "leave":
            self.close()
            return
        if key == "retry" and m.records:
            self._restart()
        elif key in ("next", "skip"):
            m.proceed(key == "skip")
        elif key == "shoot":
            m.shoot()
        elif key == "defend":
            m.defend()
        self.update(0)

    def place(self, player, viewport):
        preset, self.preset = self.preset, None
        if not (self.game.chapter3_trial and self.game.egg_save_locked and preset):
            return
        stage = preset.removeprefix("egg_basketball_")
        if stage == "entrance" or not self.open(player, viewport) or stage == "intro":
            return
        # GM 以固定出手時機和亂數重播前置場次，不直接填比分或發獎。
        m = self.match
        rng = m.rng
        m.rng = lambda: 0 if stage == "lost" else .999
        m.proceed(True)
        for _ in range(dict(jordan=0, kobe=1, james=2, won=3, lost=1)[stage]):
            for _ in range(500):
                if m.phase not in ("play", "flight"):
                    break
                if m.phase == "play" and not m.owner:
                    m.advance(.01 if stage == "lost" else .49)
                    m.shoot()
                m.advance(.04)
            if m.phase == "between":
                m.proceed(True)
        m.rng = rng
        m.events.clear()
        self.update(0)
