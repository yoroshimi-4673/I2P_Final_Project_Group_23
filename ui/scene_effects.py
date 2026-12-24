"""Presentation-only animations driven by the existing game clock and image cache."""
from dataclasses import dataclass

from game_states import COUNTING, DIALOGUE, PARKOUR, TIMING_CALIBRATION, ZERO_SILENCE
from story.water_ending import SCENE as WATER

CG_ROOT = "assets/素材庫/第四章/CG/"
# Inclusive, one-based script lines. Pagination does not change the line index.
CG = {
    "scene_20_a": ((4, 10, "A1_水中的三扇門"),),
    "scene_21_a_t_plus_0": ((1, 4, "A2_空椅子"),),
    "good_end_01": ((6, 8, "B1_晨讀"), (9, 10, "A3_明天見")),
    "scene_21_b_book": ((2, 3, "B1_晨讀"),),
    "scene_21_b_diary": ((2, 3, "B2_陪伴日記"),),
    "normal_end_first_day": ((1, 1, "B1_晨讀"), (2, 4, "B2_陪伴日記")),
    "scene_21_c": ((1, 2, "C1_兩個爸爸"),),
    "scene_22_c_timing_confirmed": ((1, 3, "C1b_第八拍的回音"),),
    "scene_23_c": ((2, 10, "C1_兩個爸爸"),),
    "true_end_01": ((10, 12, "C2_十四歲的刻度"),),
    "scene_25_d": ((1, 3, "D0_病床上的黎琛"),),
    "scene_27_d": ((4, 8, "D1_門外的聲音"),),
}


def illustration(dialogue):
    ranges = CG.get(dialogue.dialogue_id)
    if ranges:
        number = dialogue.current_index + 1
        for first, last, name in ranges:
            if first <= number <= last and not (dialogue.get_current_line() or {}).get("blackout"):
                return CG_ROOT + name + ".png"


ROOT = "assets/素材庫/轉場與解謎特效/"
SEQUENCES = {
    "room": ("01_換房暗場", 12, 420),
    "door": ("02_白門暖光", 16, 640),
    "clear": ("03_解謎完成", 24, 960),
    "item": ("03_解謎完成", 24, 640),
    "echo": ("04_第八拍回音", 36, 1440),
}


@dataclass
class Clip:
    name: str
    elapsed: float = 0

    @property
    def duration(self):
        return SEQUENCES[self.name][2]

    @property
    def index(self):
        last = SEQUENCES[self.name][1]
        return min(last, int((self.elapsed * last + 1e-6) / self.duration))

    @property
    def path(self):
        return f"{ROOT}{SEQUENCES[self.name][0]}/{self.index:03}.png"


def immediate(game, interaction):
    return (game.game_state in (COUNTING, PARKOUR, ZERO_SILENCE, TIMING_CALIBRATION)
            or game.current_scene == WATER or interaction.race is not None
            or interaction.basketball.match is not None
            or (game.collapse.remaining is not None and not game.collapse.paused))


class SceneEffects:
    def __init__(self, load_image):
        self.load = load_image
        self.clear()

    def clear(self):
        self.cover = self.callback = self.accent = None
        self.key = self.previous = self.source = None
        self.elapsed = self.duration = 0
        self.reset_prompt()

    def reset_prompt(self):
        self.prompt_key = self.prompt_layer = self.outgoing = None
        self.prompt_ms = 0

    def draw_prompt(self, surface, key=None, image=None, position=None):
        # Only blend the small transparent label, never the moving world beneath it.
        if key != self.prompt_key:
            self.outgoing = self.prompt_layer
            self.prompt_key = key
            self.prompt_ms = 0
        self.prompt_layer = (image, position) if image is not None else None
        t = min(1., self.prompt_ms / 160)
        alpha = round(255 * t*t*(3-2*t))
        if self.outgoing:
            old, pos = self.outgoing
            old.set_alpha(255 - alpha)
            surface.blit(old, pos)
        if image is not None:
            image.set_alpha(alpha)
            surface.blit(image, position)

    @property
    def blocked(self):
        return self.cover is not None

    def travel(self, switch, warm=False):
        if self.blocked:
            return
        self.source = self.accent = None
        self.cover = Clip("door" if warm else "room")
        self.callback = switch

    def play(self, name):
        if name == "item" and self.accent and self.accent.name == "clear":
            return  # An active success burst already highlights its rewards.
        self.accent = Clip(name)

    def update(self, dt, sound=None):
        ms = max(0, dt) * 1000
        self.prompt_ms += ms
        if self.prompt_ms >= 160:
            self.outgoing = None
        if self.accent:
            if self.accent.name == "echo" and sound:
                for pulse in (170, 560):
                    if self.accent.elapsed < pulse <= self.accent.elapsed + ms:
                        sound("c4_beat_window")
            self.accent.elapsed += ms
            if self.accent.elapsed > self.accent.duration:
                self.accent = None
        if self.source is not None:
            self.elapsed += ms
            if self.elapsed >= self.duration:
                self.source = None
        if self.cover:
            self.cover.elapsed += ms
            if self.callback and self.cover.elapsed >= self.cover.duration / 2:
                switch, self.callback = self.callback, None
                switch()
            if self.cover.elapsed >= self.cover.duration:
                self.cover = None

    def draw(self, screen, game, dialogue, interaction, entry=False):
        if not self.cover and immediate(game, interaction):
            self.clear()
            return
        talking = game.game_state == DIALOGUE or entry
        scene = dialogue.dialogue_id if talking else None
        line = (dialogue.get_current_line() or {}) if talking else {}
        visual = (illustration(dialogue) or line.get("background")) if talking else None
        if self.accent and self.accent.name == "echo" and scene != "scene_22_c_timing_confirmed":
            self.accent = None
        ui = interaction.interaction_ui
        modal = (ui.mode, ui.current_object_id) if ui.mode else None
        if self.cover or talking or modal:
            self.reset_prompt()
        key = (scene, visual, modal)
        if self.previous is not None and self.previous.get_size() != screen.get_size():
            self.previous = self.source = None
        if self.cover:
            if self.callback and self.cover.name == "room" and self.previous is not None:
                screen.blit(self.previous, (0, 0))
            self._frame(screen, self.cover)
            self.key = None
        else:
            if self.key and key != self.key:
                old_scene, old_visual, old_modal = self.key
                if visual != old_visual:
                    self.duration = 440
                elif scene != old_scene and not visual:
                    self.duration = 250
                elif modal != old_modal:
                    self.duration = 160
                else:
                    self.duration = 0
                self.elapsed = 0
                self.source = self.previous if self.duration else None
            self.key = key
            # Keep an uncomposited frame. A fast skip replaces, never nests, the blend.
            self.previous = screen.copy()
            if line.get("blackout"):
                self.source = None
            if self.source is not None:
                t = self.elapsed / self.duration
                self.source.set_alpha(round(255 * (1 - t*t*(3-2*t))))
                screen.blit(self.source, (0, 0))
        if self.accent:
            self._frame(screen, self.accent)

    def _frame(self, screen, clip):
        frame = self.load(clip.path)
        if frame is not None:
            screen.blit(frame, (0, 0))
