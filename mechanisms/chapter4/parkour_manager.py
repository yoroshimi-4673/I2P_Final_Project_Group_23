"""追上回音的世界座標、碰撞及區段檢查點。"""

import json
from pathlib import Path

import pygame


CONFIG = json.loads((Path(__file__).resolve().parents[2] / "data" / "parkour_levels.json").read_text(encoding="utf-8"))
PHYSICS = CONFIG["physics"]
SECTIONS = CONFIG["sections"]


class ParkourManager:
    def __init__(self):
        self.section = 0
        self.completed = []
        self.failures = [0] * len(SECTIONS)
        self.preview_seen = False
        self.reset_section()

    @property
    def level(self):
        return SECTIONS[self.section]

    @property
    def camera(self):
        return max(0, min(self.level["length"] - PHYSICS["width"], self.x - PHYSICS["camera_lead"]))

    @property
    def finished(self):
        return len(self.completed) == len(SECTIONS)

    def reset_section(self):
        self.x, self.y = float(PHYSICS["spawn_x"]), float(PHYSICS["ground"])
        self.vx = self.vy = self.time = self.accumulator = 0.0
        self.grounded = True
        self.sliding = False
        self.facing = 1
        self.slide_changed_at = None
        self.jump_requested = False
        self.preview_remaining = 0.0
        self.message = ""

    def _start_preview_if_due(self):
        paper = self.level.get("paper")
        if paper and self.failures[self.section] >= paper["preview_attempt"] and not self.preview_seen:
            self.preview_remaining = paper["preview_duration"]

    def next_section(self):
        if self.section not in self.completed or self.finished:
            return False
        self.section += 1
        self.reset_section()
        return True

    def body(self, *, sliding=None):
        sliding = self.sliding if sliding is None else sliding
        width = PHYSICS["body_width"]
        height = PHYSICS["slide_height"] if sliding else PHYSICS["body_height"]
        return pygame.FRect(self.x - width / 2, self.y - height, width, height)

    def paper_state(self):
        paper = self.level.get("paper")
        if not paper:
            return None
        cycle = self.time % paper["period"]
        if cycle < paper["opening"]:
            return "closed"
        if paper["opened"] <= cycle < paper["closing"]:
            return "flat"
        return "moving"

    def cart_rect(self):
        cart = self.level.get("cart")
        if not cart:
            return None
        cycle = self.time % cart["period"]
        if not cart["start"] <= cycle <= cart["end"]:
            return None
        x = cart["x"] - cart["travel"] * (cycle - cart["start"]) / (cart["end"] - cart["start"])
        return pygame.FRect(x - cart["width"] / 2, cart["top"], cart["width"], cart["bottom"] - cart["top"])

    def cart_warning(self):
        cart = self.level.get("cart")
        if not cart:
            return ""
        cycle = self.time % cart["period"]
        if any(lo <= cycle < hi for lo, hi in cart["warnings"]):
            return "門燈預警"
        if cart["shadow"][0] <= cycle < cart["shadow"][1]:
            return "輪影出現"
        return ""

    def platforms(self):
        """同時提供畫面位置及當前碰撞資格。"""
        ground, depth = PHYSICS["ground"], PHYSICS["floor_depth"]
        for index, (left, right) in enumerate(self.level["platforms"]):
            lift = self.level.get("lift")
            rect = pygame.FRect(left, ground, right - left, depth)
            if lift and index:
                ready = index * lift["interval"]
                warning = ready - lift["warning"]
                if self.time < warning:
                    yield rect, "hidden"
                    continue
                if self.time < ready:
                    rect.y += lift["travel"] * (ready - self.time) / lift["warning"]
                    yield rect, "warning"
                    continue
            yield rect, "solid"
        if (paper := self.level.get("paper")):
            yield pygame.FRect(paper["start"], ground, paper["end"] - paper["start"], depth), self.paper_state()

    def hazards(self):
        return {label: rect for label, rect in (
            ("推車", self.cart_rect()),
            ("掀起的地板", pygame.FRect(self.level["raised_floor"]) if "raised_floor" in self.level else None),
            ("捲簾", pygame.FRect(self.level["shutter"]) if "shutter" in self.level else None),
        ) if rect is not None}

    def _fail(self, message):
        self.failures[self.section] += 1
        self.reset_section()
        self.message = message
        self._start_preview_if_due()
        return "retry"

    def _step(self, dt, direction, slide):
        if self.preview_remaining > 0:
            paper = self.level["paper"]
            duration = paper["preview_duration"]
            self.preview_remaining = max(0, self.preview_remaining - dt)
            self.time = paper["period"] * (1 - self.preview_remaining / duration)
            if self.preview_remaining == 0:
                self.preview_seen = True
                self.time = 0
            self.jump_requested = False
            return None
        self.time += dt
        solids = [rect for rect, state in self.platforms() if state in ("solid", "flat")]
        hazards = self.hazards()
        overhead = [*solids, *hazards.values()]
        was_sliding = self.sliding
        if slide and self.grounded:
            self.sliding = True
        elif self.sliding and not any(self.body(sliding=False).colliderect(rect) for rect in overhead):
            self.sliding = False  # 頭頂淨空後才恢復站立判定
        if self.sliding != was_sliding:
            self.slide_changed_at = self.time - dt
        if direction:
            self.facing = 1 if direction > 0 else -1
        if self.jump_requested and self.grounded and not self.sliding:
            self.vy = -PHYSICS["jump"]
            self.grounded = False
            self.message = ""
        self.jump_requested = False

        # 先解水平側面，再用前後腳底判定落地
        self.vx = direction * PHYSICS["slide_speed" if self.sliding else "speed"]
        old_body = self.body()
        self.x = max(PHYSICS["min_x"], min(self.level["length"] - PHYSICS["right_margin"], self.x + self.vx * dt))
        half = PHYSICS["body_width"] / 2
        for rect in solids:
            if self.body().colliderect(rect):
                if self.vx > 0 and old_body.right <= rect.left:
                    self.x = rect.left - half
                    self.vx = 0
                elif self.vx < 0 and old_body.left >= rect.right:
                    self.x = rect.right + half
                    self.vx = 0
        if (paper := self.level.get("paper")) and self.y >= PHYSICS["ground"] and self.vy >= 0:
            if paper["start"] < self.x <= paper["end"] and self.paper_state() != "flat":
                return self._fail("紙頁尚未攤平。請觀察開合再前進。")

        before = self.body()
        self.vy += PHYSICS["gravity"] * dt
        self.y += self.vy * dt
        after = self.body()
        horizontal = [rect for rect in solids if after.left < rect.right and after.right > rect.left]
        self.grounded = False
        if self.vy >= 0:
            tops = [rect.top for rect in horizontal if before.bottom <= rect.top <= after.bottom]
            if tops:
                self.y = min(tops)
                self.vy = 0
                self.grounded = True
        else:
            bottoms = [rect.bottom for rect in horizontal if after.top <= rect.bottom <= before.top]
            if bottoms:
                self.y = max(bottoms) + after.height
                self.vy = 0
        if self.y > PHYSICS["height"] + PHYSICS["fall_margin"]:
            return self._fail("回到這一段的安全平台。")
        for label, rect in hazards.items():
            if self.body().colliderect(rect):
                return self._fail({"推車": "先等護理推車滑走。", "捲簾": "按住滑行鍵再通過。",
                                   "掀起的地板": "請跳過掀起的地板。"}[label])
        if self.x >= self.level["goal"] and self.grounded:
            self.completed.append(self.section)
            self.vx = self.vy = 0
            return "complete"
        return None

    def update(self, dt, *, direction=0, jump=False, slide=False):
        if self.section in self.completed:
            return None
        self.jump_requested |= jump
        self.accumulator += min(max(0, dt), PHYSICS["max_dt"])
        step = PHYSICS["step"]
        while self.accumulator >= step:
            self.accumulator -= step
            result = self._step(step, direction, slide)
            if result:
                return result
        return None

    def to_dict(self):
        return {"section": self.section, "completed": list(self.completed),
                "failures": list(self.failures), "preview_seen": self.preview_seen}

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("Invalid parkour checkpoint")
        section, completed = data.get("section"), data.get("completed")
        failures, preview = data.get("failures"), data.get("preview_seen")
        if (type(section) is not int or not 0 <= section < len(SECTIONS)
                or completed not in (list(range(section)), list(range(section + 1)))
                or any(type(index) is not int for index in completed)
                or not isinstance(failures, list) or len(failures) != len(SECTIONS)
                or any(type(count) is not int or count < 0 for count in failures)
                or type(preview) is not bool):
            raise ValueError("Invalid parkour checkpoint")
        run = cls()
        run.section, run.completed, run.failures, run.preview_seen = section, list(completed), list(failures), preview
        if section not in completed:
            run._start_preview_if_due()
        return run
