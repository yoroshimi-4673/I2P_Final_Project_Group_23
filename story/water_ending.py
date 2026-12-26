"""第三章彩蛋演出只保留目前鏡頭的起點，不序列化動畫。"""
from time import monotonic_ns

SCENE = "c3_water_ending"
END = "water_world_end"
FILTER = "d_seawater_filter"
ROOT = "assets/素材庫/彩蛋素材庫/04_瘋狂水世界啟動/"
BGM = "BGM_21_egg_water"
CUES = {"leak": "water_filter", "arrival": "water_captain_arrival",
        "surge": "water_surge", "shout": "water_launch_sting"}
DURATIONS = {"arrival": 850, "surge": 1000}
WAVES = (1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2)


def water_audio(scene, shot=None):
    if scene in (SCENE, END):
        return BGM, "water_ocean" if scene == END or shot in ("sea", "shout") else None
    return None, None


class WaterSequence:
    def __init__(self, clock=None):
        self.clock = clock or (lambda: monotonic_ns() // 1_000_000)
        self.shot = None
        self.enter("leak")

    def enter(self, shot):
        # 同一鏡頭換句時保留水面相位及音效狀態。
        if shot != self.shot:
            self.shot = shot
            self.start = self.clock()
            self.sound_event = CUES.get(shot)
            self.bgm, self.ambient = water_audio(SCENE, shot)

    @property
    def elapsed(self):
        return self.clock() - self.start

    @property
    def ready(self):
        return self.elapsed >= DURATIONS.get(self.shot, 0)

    @property
    def frame(self):
        if self.shot == "flood":
            return WAVES[self.elapsed % 3300 // 275]
        if self.shot in DURATIONS:
            count = 9 if self.shot == "arrival" else 7
            return min(count, 1 + self.elapsed * count // DURATIONS[self.shot])
        return None

    def draw(self, ui, screen):
        if self.shot in ("sea", "shout"):
            ui.draw_background_asset(screen, ROOT + "木筏出海與結局背景.png")
            return
        ui.draw_background_asset(screen, ROOT + "D2_機房背景.png")
        area = screen.get_rect()
        if self.shot == "leak":
            path = "水位特效_初漏.png"
        elif self.shot == "arrival":
            path = f"過場_船長跑進機房/{self.frame:02}.png"
        else:
            # 登場末幀已有角色，後續鏡頭才換成等位置的全身圖。
            rect = ui.scale_rect(screen, dict(x=360, y=102, width=340, height=414))
            ui.draw_asset(screen, ROOT + "漂流船長_全身.png", rect)
            folder = "特效_機房水面循環" if self.shot == "flood" else "特效_潮水湧起"
            path = f"{folder}/{self.frame:02}.png"
        ui.draw_asset(screen, ROOT + path, area)
