"""半場挑戰。只保存本次比賽，時間單位為秒。"""
from dataclasses import dataclass
from math import cos, hypot, pi, sin
from random import random
from typing import NamedTuple

WIDTH, HEIGHT = 640, 360
HOOP = (320, 84)
TARGET, CLOCK, PLAYER_SPEED = 3, 12., 194
FLIGHT = .66
COURT = "ch2_basketball_court"
BADGE = "ch2_basketball_genius"
BGM = "BGM_22_egg_basketball"


class Opponent(NamedTuple):
    name: str
    number: int
    speed: int
    lane: int
    depth: int
    release: float
    accuracy: float
    style: str


AI = (
    Opponent("喬丹", 23, 126, 66, 71, .86, .73, "切入後停下來跳投"),
    Opponent("科比", 24, 139, 113, 102, .67, .78, "拉到側翼快速出手"),
    Opponent("詹姆斯", 6, 153, 32, 50, .64, .87, "直攻籃下，抄截窗口較短"),
)
ENTRANCES = ("basket_intro_jordan", "basket_intro_kobe", "basket_intro_james")


@dataclass
class Actor:
    x: float
    y: float
    moving: bool = False
    left: bool = False
    running: float = 0

    def move(self, dx, dy, speed, dt):
        length = hypot(dx, dy)
        x, y = self.x, self.y
        if length:
            self.x = min(585, max(55, x + dx / length * speed * dt))
            self.y = min(318, max(101, y + dy / length * speed * dt))
        if x != self.x:
            self.left = self.x < x
        self.moving = (x, y) != (self.x, self.y)
        self.running = self.running + dt if self.moving else 0

    def chase(self, x, y, speed, dt):
        dx, dy = x - self.x, y - self.y
        self.move(dx, dy, 0 if hypot(dx, dy) < 5 else speed, dt)


@dataclass
class Flight:
    x: float
    y: float
    made: bool
    time: float = 0

    @property
    def position(self):
        t = min(1, self.time / FLIGHT)
        return (self.x + ((320 if self.made else 344) - self.x) * t,
                self.y + (84 - self.y) * t - sin(pi * t) * 66)


class Match:
    def __init__(self, rng=random):
        self.rng = rng
        self.index = self.page = self.possession = self.owner = 0
        self.results = []
        self.score = [0, 0]
        self.phase = "intro"
        self.records = False
        self.events = []
        self.age = self.elapsed = self.windup = self.cooldown = self.effect = 0
        self.bounce = self.squeak = 0
        self.flight = self.player = self.rival = None
        self.message = ""

    @property
    def ai(self):
        return AI[self.index]

    @property
    def champion(self):
        return (self.phase == "won" and len(self.results) == len(AI)
                and all(name == ai.name and a == TARGET and 0 <= b < TARGET
                        for (name, a, b), ai in zip(self.results, AI)))

    def proceed(self, skip=False):
        if self.records or self.phase in ("play", "flight"):
            return
        self.age = 0
        if not skip and not self.page and self.phase != "lost":
            self.page = 1
            if self.phase in ("intro", "between"):
                self.events.append(ENTRANCES[self.index + int(self.phase == "between")])
            return
        if self.phase in ("won", "lost"):
            self.records = True
            return
        if self.phase == "between":
            self.index += 1
        self.page = self.possession = 0
        self.score = [0, 0]
        self.events.append("basket_whistle")
        self.start(0, "三球先到。移動後在亮區出手！")

    @property
    def side(self):
        return -1 if self.possession % 4 < 2 else 1

    def start(self, owner, message):
        self.phase, self.owner, self.message = "play", owner, message
        self.elapsed = self.windup = self.cooldown = self.effect = 0
        self.flight = None
        self.possession += 1
        s = self.side
        if owner:
            self.player, self.rival = Actor(320 + s * 26, 207), Actor(320 + s * 76, 246)
        else:
            self.player, self.rival = Actor(320 + s * 85, 250), Actor(320 - s * 35, 163)
        self.rival.left = self.rival.x > self.player.x
        self.player.left = not self.rival.left

    @property
    def gap(self):
        return hypot(self.player.x - self.rival.x, self.player.y - self.rival.y)

    @property
    def reach(self):
        return hypot(self.player.x - HOOP[0], self.player.y - HOOP[1])

    @property
    def aim(self):
        half = min(.22, max(.072, .26 - self.reach / 2300 - (.065 if self.gap < 54 else 0)))
        return .64 - half, .5 - .5 * cos(self.elapsed * 2 * pi / 1.65), .64 + half

    def shoot(self):
        if self.phase != "play" or self.owner:
            return
        if self.reach > 273:
            self.message = "離籃框太遠，再往內一步。"
            return
        low, value, high = self.aim
        self.message = "出手太早。" if value < low else "力道太大。" if value > high else "好出手！"
        self._launch(low <= value <= high)

    def _launch(self, made):
        shooter = self.rival if self.owner else self.player
        self.flight = Flight(shooter.x, shooter.y - 25, made)
        self.phase = "flight"
        self.player.moving = self.rival.moving = False
        self.events.append("basket_shot")

    def _land(self):
        made = self.flight.made
        self.flight = None
        self.events.append("basket_score" if made else "basket_miss")
        if made:
            self.score[self.owner] += 1
        if self.score[self.owner] < TARGET:
            self.start(1 - self.owner, ("進球！" if made else "沒進！") + ("換你進攻。" if self.owner else "換你防守。"))
            return
        self.results.append((self.ai.name, *self.score))
        self.age = self.page = 0
        self.phase = "lost" if self.owner else "won" if self.index == 2 else "between"
        self.events.append("basket_round_loss" if self.owner else "basket_round_win")

    @property
    def window(self):
        if self.windup > 0:
            return "block"
        if .18 < self.elapsed % 1.12 < (.46 if self.index == 2 else .56):
            return "steal"

    def defend(self):
        if self.phase != "play" or not self.owner or self.cooldown:
            return
        window = self.window
        if (window == "block" and self.gap <= 67) or (window == "steal" and self.gap <= 47):
            self.events.append("basket_" + window)
            self.start(0, ("封阻" if window == "block" else "抄截") + "成功！換你進攻。")
        else:
            self.cooldown, self.effect = .64, .32
            self.message = "再靠近一點。" if self.gap > 67 else "抓準運球或起手的那一刻。"

    def _opponent(self, dt):
        ai, p, r = self.ai, self.player, self.rival
        if not self.owner:
            r.chase(p.x + (320 - p.x) * .2, max(104, p.y - 27), ai.speed, dt)
        elif self.windup:
            self.windup = max(0, self.windup - dt)
            if self.windup < 1e-10:
                self.windup = 0
                pressure = .47 if self.gap < 43 else .22 if self.gap < 79 else 0
                self.message = ai.name + "出手！"
                self._launch(self.rng() < ai.accuracy - pressure)
        else:
            y = 84 + ai.depth
            r.chase(320 + self.side * ai.lane + sin(self.elapsed * 4) * 18, y, ai.speed, dt)
            if (self.elapsed > .8 and abs(r.y - y) < 16) or self.elapsed > 2.2:
                self.windup = ai.release
                r.moving = False
                self.message = ai.name + "準備出手。靠近後封阻！"

    def separate(self, dt):
        p, r, gap = self.player, self.rival, self.gap
        if gap < 25:
            dx, dy = r.x - p.x, r.y - p.y
            if not gap:
                dx = 1 if r.x < 320 else -1
            r.move(dx, dy, (25 - gap) * 9, dt)
            if self.windup:
                r.moving = False

    def advance(self, seconds, dx=0, dy=0):
        # 分段消化掉幀時間，飛行與進攻倒數互斥。
        while seconds > 1e-10:
            if self.phase not in ("play", "flight"):
                self.age += seconds
                return
            remaining = FLIGHT - self.flight.time if self.flight else CLOCK - self.elapsed
            dt = min(seconds, .045, remaining)
            seconds -= dt
            self.cooldown = 0 if self.cooldown <= dt + 1e-10 else self.cooldown - dt
            self.effect = 0 if self.effect <= dt + 1e-10 else self.effect - dt
            if self.flight:
                self.flight.time += dt
                if self.flight.time >= FLIGHT - 1e-10:
                    self._land()
                continue
            self.elapsed += dt
            if self.elapsed >= CLOCK - 1e-10:
                self.start(1 - self.owner, "守到時間到，換你進攻。" if self.owner else "進攻時間到，換你防守。")
                continue
            self.player.move(dx, dy, PLAYER_SPEED, dt)
            self._opponent(dt)
            if self.flight:
                continue
            self.separate(dt)
            self.bounce -= dt
            self.squeak -= dt
            if self.bounce <= 0 and not self.windup:
                self.events.append("basket_bounce")
                self.bounce = .4
            if self.squeak <= 0 and (self.player.moving or self.rival.moving):
                self.events.append("basket_squeak")
                self.squeak = .28
