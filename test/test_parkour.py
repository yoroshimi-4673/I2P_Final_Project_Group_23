import os
import unittest
from copy import deepcopy
from math import ceil
from unittest.mock import patch

import pygame

from mechanisms.chapter4.parkour_manager import PHYSICS, ParkourManager
from ui.game_ui import GameUI
from ui.parkour_ui import ParkourUI


def step(run, frames=1, **inputs):
    for _ in range(frames):
        if result := run.update(PHYSICS["step"], **inputs):
            return result
    return None


def walk_to(run, target, *, slide=False):
    for _ in range(800):
        if run.x >= target:
            return None
        if result := step(run, direction=1, slide=slide):
            return result
    raise AssertionError(f"Could not reach {target}")


def traverse(run):
    """以一般移動、跳躍、等待與滑行跨過當前區段。"""
    if run.section == 0:
        # 在兩個缺口前保留起跳安全距離
        for _, right in run.level["platforms"][:-1]:
            assert walk_to(run, right - 32) is None
            assert run.grounded, "Expected to reach the next takeoff on solid ground"
            assert step(run, direction=1, jump=True) is None
    elif run.section == 1:
        # 趁推車未出場先走到捲門之前
        shutter_left, _, shutter_width, _ = run.level["shutter"]
        cart = run.level["cart"]
        assert walk_to(run, shutter_left - 45) is None
        assert run.time < cart["start"] and run.body().left > cart["x"] + cart["width"] / 2
        assert run.grounded
        assert walk_to(run, shutter_left + shutter_width + 40, slide=True) is None
        assert run.sliding and run.body().left > shutter_left + shutter_width
    else:
        # 等紙橋完全攤平再走到橋尾起跳
        paper = run.level["paper"]
        assert walk_to(run, paper["start"] - 15) is None
        frames = ceil((paper["opened"] + .15 - run.time) / PHYSICS["step"])
        assert step(run, frames) is None
        assert run.paper_state() == "flat"
        assert walk_to(run, paper["end"] - 28) is None
        assert run.grounded and run.paper_state() == "flat"
        assert step(run, direction=1, jump=True) is None
    return walk_to(run, run.level["goal"] + 1)


class ParkourTests(unittest.TestCase):
    def test_full_three_segment_playthrough(self):
        run = ParkourManager()
        for section in range(3):
            self.assertEqual(run.section, section)
            # 每段都從正式檢查點出生位置開始
            self.assertEqual((run.x, run.y), (PHYSICS["spawn_x"], PHYSICS["ground"]))
            self.assertTrue(run.grounded)
            self.assertEqual(traverse(run), "complete")
            self.assertEqual(run.completed, list(range(section + 1)))
            self.assertTrue(run.grounded)
            self.assertGreaterEqual(run.x, run.level["goal"])
            self.assertIsNone(step(run, 150, direction=1))
            self.assertEqual(run.failures, [0, 0, 0])
            self.assertEqual(run.next_section(), section < 2)
        self.assertTrue(run.finished)

    def test_walk_stop_jump_no_air_jump_gravity_and_dt(self):
        run = ParkourManager()
        start = run.x
        step(run, 10, direction=1)
        self.assertGreater(run.x, start)
        step(run, 10, direction=-1)
        self.assertAlmostEqual(run.x, start)
        step(run, 5)
        self.assertAlmostEqual(run.x, start)
        step(run, jump=True)
        self.assertLess(run.y, PHYSICS["ground"])
        old_vy = run.vy
        step(run, jump=True)
        self.assertGreater(run.vy, old_vy)
        step(run, 110)
        self.assertTrue(run.grounded)
        self.assertEqual(run.y, PHYSICS["ground"])

        other = ParkourManager()
        for _ in range(20):
            other.update(1 / 60, direction=1)
        run = ParkourManager()
        step(run, 40, direction=1)
        self.assertAlmostEqual(run.x, other.x)
        self.assertGreater(run.camera + PHYSICS["width"], run.x)
        x = run.x
        run.update(10, direction=1)
        self.assertLessEqual(run.x - x, PHYSICS["speed"] * PHYSICS["max_dt"] + 1e-6)
        self.assertEqual(run.y, PHYSICS["ground"])

    def test_lift_warning_has_no_collision_then_becomes_solid(self):
        run = ParkourManager()
        self.assertEqual([state for _, state in run.platforms()], ["solid", "hidden", "hidden"])
        # 在第二平台實際範圍內測試落地
        left, right = run.level["platforms"][1]
        lift = run.level["lift"]
        run.time = lift["interval"] - lift["warning"] / 2
        rect, state = list(run.platforms())[1]
        self.assertEqual(state, "warning")
        self.assertGreater(rect.top, PHYSICS["ground"])
        run.x, run.y, run.vy = (left + right) / 2, rect.top - 2, 300
        self.assertIsNone(step(run))
        self.assertFalse(run.grounded)
        self.assertGreater(run.body().bottom, rect.top)

        run.time = lift["interval"] + .05
        rect, state = list(run.platforms())[1]
        self.assertEqual(state, "solid")
        self.assertEqual((rect.left, rect.right, rect.top), (left, right, PHYSICS["ground"]))
        run.y, run.vy = PHYSICS["ground"] - 1, 200
        self.assertIsNone(step(run, 4))
        self.assertTrue(run.grounded)
        self.assertEqual((run.body().bottom, run.vy), (PHYSICS["ground"], 0))

    def test_fall_and_hazard_retry_keep_prior_checkpoint(self):
        run = ParkourManager.from_dict({
            "section": 1, "completed": [0], "failures": [0, 0, 0], "preview_seen": False,
        })
        # 分別觀察推車預警與實體碰撞
        cart = run.level["cart"]
        run.time = sum(cart["warnings"][0]) / 2
        self.assertEqual(run.cart_warning(), "門燈預警")
        self.assertIsNone(run.cart_rect())
        shadow_start, shadow_end = cart["shadow"]
        run.time = (max(shadow_start, cart["warnings"][-1][1]) + shadow_end) / 2
        self.assertEqual(run.cart_warning(), "輪影出現")
        self.assertIsNone(run.cart_rect())
        run.time = cart["start"] + .25
        first = run.cart_rect()
        self.assertIsNotNone(first)
        self.assertEqual((first.width, first.top, first.bottom), (cart["width"], cart["top"], cart["bottom"]))
        run.time += .12
        moving = run.cart_rect()
        self.assertIsNotNone(moving)
        self.assertLess(moving.x, first.x)
        run.x = moving.centerx
        self.assertTrue(run.body().colliderect(moving))
        self.assertEqual(step(run), "retry")
        self.assertIn("護理推車", run.message)
        self.assertEqual(run.completed, [0])
        self.assertEqual(run.failures, [0, 1, 0])
        self.assertEqual((run.x, run.y, run.vx, run.vy, run.time),
                         (PHYSICS["spawn_x"], PHYSICS["ground"], 0, 0, 0))
        self.assertTrue(run.grounded)
        self.assertIsNone(run.cart_rect())
        # 獨立模擬跌出關卡下方的重試
        run.y = PHYSICS["height"] + PHYSICS["fall_margin"] - 1
        run.grounded = False
        run.vy = 250
        self.assertEqual(step(run), "retry")
        self.assertIn("安全平台", run.message)
        self.assertEqual(run.completed, [0])
        self.assertEqual(run.failures[1], 2)
        self.assertEqual((run.x, run.y, run.time), (PHYSICS["spawn_x"], PHYSICS["ground"], 0))

    def test_shutter_collision_and_head_clearance(self):
        values = {"section": 1, "completed": [0], "failures": [0, 0, 0], "preview_seen": False}
        run = ParkourManager.from_dict(values)
        # 由同一側分別站立與滑行通過
        shutter = pygame.FRect(run.level["shutter"])
        approach = shutter.left - 2 * PHYSICS["body_width"]
        run.x = approach
        self.assertFalse(run.body().colliderect(shutter))
        self.assertEqual(walk_to(run, shutter.centerx), "retry")
        self.assertIn("滑行", run.message)
        run = ParkourManager.from_dict(values)
        run.x = approach
        ground = run.body().bottom
        self.assertIsNone(walk_to(run, shutter.centerx, slide=True))
        self.assertEqual(run.body().bottom, ground)
        self.assertEqual(run.body().height, PHYSICS["slide_height"])
        self.assertTrue(run.body(sliding=False).colliderect(shutter))
        self.assertFalse(run.body().colliderect(shutter))
        self.assertIsNone(step(run, 6))
        self.assertTrue(run.sliding)
        self.assertFalse(run.body().colliderect(shutter))
        self.assertIsNone(walk_to(run, shutter.right + PHYSICS["body_width"], slide=True))
        self.assertIsNone(step(run))
        self.assertFalse(run.sliding)
        self.assertEqual(run.body().height, PHYSICS["body_height"])
        self.assertFalse(run.body().colliderect(shutter))
        self.assertEqual(run.body().bottom, ground)
        self.assertEqual(run.failures, [0, 0, 0])

    def test_paper_collisions_and_third_failure_preview_only_once(self):
        run = ParkourManager.from_dict({
            "section": 2, "completed": [0, 1], "failures": [0, 0, 0], "preview_seen": False,
        })
        # 以同一落點比較動態與平放支撐
        paper = run.level["paper"]
        ground = PHYSICS["ground"]
        center = (paper["start"] + paper["end"]) / 2
        self.assertEqual(run.paper_state(), "closed")
        run.time = (paper["opening"] + paper["opened"]) / 2
        self.assertEqual(run.paper_state(), "moving")
        run.x, run.y, run.vy = center, ground - 1, 200
        self.assertIsNone(step(run))
        self.assertFalse(run.grounded)
        self.assertGreater(run.body().bottom, ground)

        run.time = (paper["opened"] + paper["closing"]) / 2
        self.assertEqual(run.paper_state(), "flat")
        run.y, run.vy = ground - 1, 200
        self.assertIsNone(step(run))
        self.assertTrue(run.grounded)
        self.assertEqual((run.body().bottom, run.vy), (ground, 0))
        run.time = (paper["closing"] + paper["period"]) / 2
        self.assertEqual(run.paper_state(), "moving")
        self.assertEqual(step(run), "retry")
        self.assertEqual(run.failures, [0, 0, 1])
        self.assertEqual(run.preview_remaining, 0)

        # 從岸邊踏入尚未攤平的紙橋
        bank_edge = paper["start"] - PHYSICS["speed"] * PHYSICS["step"] / 2
        for failure in (2, 3):
            run.x = bank_edge
            self.assertEqual(step(run, direction=1), "retry")
            self.assertEqual(run.failures, [0, 0, failure])
            self.assertEqual(run.preview_remaining, paper["preview_duration"] if failure == 3 else 0)
        states = {run.paper_state()}
        frames = ceil(paper["preview_duration"] / PHYSICS["step"]) + 1
        for _ in range(frames):
            if not run.preview_remaining:
                break
            self.assertIsNone(step(run, direction=1))
            states.add(run.paper_state())
        self.assertEqual(states, {"closed", "moving", "flat"})
        self.assertEqual((run.x, run.time, run.preview_remaining), (PHYSICS["spawn_x"], 0, 0))
        self.assertTrue(run.preview_seen)
        run.x = bank_edge
        self.assertEqual(step(run, direction=1), "retry")
        self.assertEqual(run.preview_remaining, 0)
        self.assertEqual(run.completed, [0, 1])
        self.assertEqual(run.failures, [0, 0, 4])
        restored = ParkourManager.from_dict(run.to_dict())
        self.assertEqual((restored.completed, restored.failures), ([0, 1], [0, 0, 4]))
        self.assertTrue(restored.preview_seen)
        self.assertEqual(restored.preview_remaining, 0)

    def test_platform_side_and_underside_collision(self):
        run = ParkourManager()
        # 按正式邊界建立側撞與底撞場景
        left, right = run.level["platforms"][1]
        platform_bottom = PHYSICS["ground"] + PHYSICS["floor_depth"]
        run.time = run.level["lift"]["interval"] + .1
        half_step = PHYSICS["speed"] * PHYSICS["step"] / 2
        run.x, run.y = left - PHYSICS["body_width"] / 2 - half_step, platform_bottom - 4
        self.assertLess(run.body().right, left)
        self.assertIsNone(step(run, direction=1))
        self.assertEqual(run.body().right, left)
        self.assertEqual(run.vx, 0)
        run.x, run.y, run.vy = (left + right) / 2, platform_bottom + PHYSICS["body_height"] + 1, -210
        self.assertGreater(run.body().top, platform_bottom)
        self.assertIsNone(step(run))
        self.assertEqual(run.body().top, platform_bottom)
        self.assertEqual(run.vy, 0)


class ParkourPaperRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # 使用正式素材與離屏畫面驗證
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        pygame.display.init()
        pygame.font.init()
        cls.addClassCleanup(pygame.quit)
        pygame.display.set_mode((640, 480))
        cls.game_ui = GameUI({"base_resolution": {"width": 800, "height": 600}}, {}, {})
        cls.ui = ParkourUI(cls.game_ui)

    def setUp(self):
        self.run = ParkourManager.from_dict({
            "section": 2, "completed": [0, 1], "failures": [0, 0, 0], "preview_seen": False,
        })

    def test_slide_frames_and_recovery(self):
        for direction in (-1, 1):
            run = ParkourManager()
            step(run, direction=direction, slide=True)
            for ticks, index in ((0, 0), (7, 0), (1, 1), (8, 1), (1, 2), (30, 2)):
                with self.subTest(direction=direction, index=index):
                    step(run, ticks, slide=True)
                    frame = self.ui._slide_frames[direction, index]
                    self.assertIs(self.ui._slide_frame(run), frame)
                    canvas = pygame.Surface((800, 600), pygame.SRCALPHA)
                    body = pygame.Rect(run.body())
                    self.ui._draw_player(canvas, run, body)
                    self.assertAlmostEqual(canvas.get_bounding_rect().bottom, body.bottom, delta=1)
            step(run, 10)
            self.assertIs(self.ui._slide_frame(run), self.ui._slide_frames[direction, 3])
            step(run)
            self.assertIsNone(self.ui._slide_frame(run))
            step(run, jump=True)
            step(run, slide=True)
            self.assertIsNone(self.ui._slide_frame(run))

    def test_slide_stays_low_under_shutter(self):
        run = ParkourManager()
        run.completed.append(0)
        run.next_section()
        run.x = pygame.FRect(run.level["shutter"]).centerx
        step(run, slide=True)
        step(run, 30)
        self.assertIs(self.ui._slide_frame(run), self.ui._slide_frames[1, 2])
        run.reset_section()
        self.assertIsNone(self.ui._slide_frame(run))

    def test_paper_frame_selection_matches_physical_boundaries(self):
        frames = self.ui._section_frames[2]
        self.assertEqual(len(frames), 19)
        # 以目視確認的影格驗證時序邊界
        for time, state, index in (
            (0, "closed", 0), (1.49, "closed", 2),
            (1.50, "moving", 3), (1.90, "moving", 4), (2.249, "moving", 5),
            (2.25, "flat", 6), (3, "flat", 8), (5.299, "flat", 14),
            (5.30, "moving", 15), (5.35, "moving", 15), (5.41, "moving", 16),
            (6.25, "moving", 17), (7.199, "moving", 18), (7.20, "closed", 0),
        ):
            with self.subTest(time=time):
                self.run.time = time
                self.assertEqual(self.run.paper_state(), state)
                self.assertIs(self.ui._get_section_background(self.run), frames[index])

    def test_paper_draw_preserves_state_and_retry_resets_animation(self):
        self.run.x = 510
        # 四種解析度皆保持完整物理狀態
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            screen = pygame.Surface(size)
            for time in (0, 1.75, 3, 5.41):
                with self.subTest(size=size, time=time):
                    self.run.time = time
                    before = deepcopy(vars(self.run))
                    self.ui.draw(screen, self.run)
                    self.assertEqual(vars(self.run), before)
                    self.assertNotEqual(screen.get_at(screen.get_rect().center)[:3], (10, 15, 24))

        # 以正式重試與檢查點重置動畫
        self.assertEqual(step(self.run), "retry")
        self.assertEqual((self.run.time, self.run.completed, self.run.failures), (0, [0, 1], [0, 0, 1]))
        restored = ParkourManager.from_dict(self.run.to_dict())
        first = self.ui._section_frames[2][0]
        self.assertIs(self.ui._get_section_background(self.run), first)
        self.assertIs(self.ui._get_section_background(restored), first)

    def test_missing_paper_frame_preserves_programmatic_fallback(self):
        load = self.game_ui.load_image

        # 模擬一張影格無法載入的情況
        def missing_frame(asset):
            if asset.endswith("第六頁攤開與收合/影格_015.png"):
                return None
            return load(asset)

        with patch.object(self.game_ui, "load_image", side_effect=missing_frame):
            ui = ParkourUI(self.game_ui)
        self.assertIsNone(ui._get_section_background(self.run))
        self.assertTrue(ui._section_frames[0])
        self.assertTrue(ui._section_frames[1])
        screen = pygame.Surface((960, 400))
        ui.draw(screen, self.run)
        self.assertEqual(screen.get_at((550, 313))[:3], (16, 27, 44))
        self.run.time = 3
        ui.draw(screen, self.run)
        self.assertEqual(screen.get_at((550, 313))[:3], (159, 212, 198))
