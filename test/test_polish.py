"""POLISH-01: isolated navigation, input ownership, and render timing."""
import unittest
from unittest.mock import Mock, patch

import pygame

from controllers.button_focus import ARROWS, ButtonFocus, neighbor, rectangles
from controllers.developer_controller import DEV_PRESETS
from controllers.save_controller import SaveController
from managers.interaction_target_manager import _within_radius
from test import test_egg_integration as eggs, test_retro
from ui.save_ui import SaveUI


def reachable(buttons):
    if not buttons:
        return set()
    pending = [next(iter(buttons))]
    seen = set()
    while pending:
        current = pending.pop()
        if current not in seen:
            seen.add(current)
            pending.extend(neighbor(buttons, current, key) for key in ARROWS)
    return seen


class PolishTests(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        pygame.display.set_mode((800, 600))
        self.world = test_retro.RetroTests()
        self.world.setUp()
        self.screen = self.world.f.screen

    def test_entrances(self):
        f = self.world
        for room, key in (("CH2_CORRIDOR", "ch2_retro_door"), ("CH2_CORRIDOR", "ch2_basketball_court"),
                          ("D3", "d67_corner"), ("D2", "d_seawater_filter")):
            with self.subTest(key=key):
                f.g.chapter = 2 if room == "CH2_CORRIDOR" else 3
                f.g.current_scene = "exploration"
                f.g.enter_space(room)
                f.spawn()
                obj = f.f.layout["spaces"][room]["objects"][key]
                self.assertEqual(obj["reveal_radius"], 20)
                base = pygame.Surface((1600, 1200))
                original = f.p.rect.center
                for dx in (-41, -40, -39, 39, 40, 41):
                    f.p.rect.center = 2 * obj["x"] + obj["width"] + dx, 2 * obj["y"] + obj["height"]
                    self.assertEqual(_within_radius(f.p, base, obj), abs(dx) <= 40)
                f.p.rect.center = original
                with patch.object(f.nav.pathfinding_manager, "find_path") as find:
                    f.mouse(key)
                    find.assert_not_called()
                self.assertFalse(f.f.ui.is_open())
                f.maps.place_player(f.p, room, f.v, entry_object_id=key)
                goal = f.p.rect.center
                self.assertTrue(f.p.is_footprint_walkable(goal, f.walls, f.poly))
                self.assertEqual(f.targets.get_interaction_target(f.p, room, f.objects, f.areas, f.v)["id"], key)
                f.maps.place_player(f.p, room, f.v)
                path = f.nav.pathfinding_manager.find_path(room, f.v, f.p, goal, f.walls, f.poly)
                self.assertEqual(path[-1], goal)
                if room == "CH2_CORRIDOR":
                    for position in (original, goal, original):
                        f.p.rect.center = position
                        with patch.object(f.ui, "draw_asset", wraps=f.ui.draw_asset) as draw:
                            f.ui.draw_space(f.v, f.g, (-1, -1), player=f.p)
                            shown = any(call.args[1] == obj["asset"] for call in draw.call_args_list)
                            self.assertEqual(shown, position == goal)

    def test_wall_interpolation(self):
        f = self.world.f
        f.puzzle.current_puzzle_id = "anchor_age_verification"
        with patch.object(pygame.time, "get_ticks") as clock, patch.object(f.manager, "get_failure_stage") as stage:
            previous = 0
            for i, (name, height) in enumerate((("far", 45), ("middle", 105), ("near", 180), ("consumed", 300))):
                stage.return_value = name
                for ms, expected in ((0, previous), (150, (previous + height) / 2), (300, height)):
                    clock.return_value = i * 400 + ms
                    self.screen.fill("black")
                    f.ui.draw_white_wall(self.screen)
                    pixels = [self.screen.get_at((400, y)).r > 0 for y in range(600)]
                    self.assertEqual(pixels, pixels[::-1])
                    self.assertAlmostEqual(sum(pixels), 2 * expected, delta=1)
                previous = height

    def test_notice_and_return(self):
        c = SaveController(settings=Mock(autosave_enabled=False))
        c.open_ingame(None, return_after_save=True)
        ui = SaveUI(self.world.ui)
        for enabled in (False, True):
            c.settings.autosave_enabled = enabled
            with patch.object(ui, "_text", wraps=ui._text) as draw:
                self.assertEqual(set(ui.draw(self.screen, (-1, -1), c)), {"save", "discard", "no"})
                self.assertEqual("自動存檔僅於指定章節事件觸發，尚未儲存的進度可能遺失。" in str(draw.call_args_list), enabled)
        for status in ("saved", "failed"):
            c.notice = Mock(status=status, slot=1), 0
            for time, alpha in ((0, 0), (75, 128), (150, 255), (1750, 255), (1875, 128), (1999, 1), (2000, 0)):
                with patch.object(pygame.time, "get_ticks", return_value=time):
                    self.assertEqual(c.notice_alpha(), alpha)
                    lines = c.notice_lines()
                    self.assertEqual(bool(lines), time < 2000)
                    if lines:
                        for hud in (True, False):
                            rect = self.world.ui.draw_autosave_notice(self.screen, lines, hud, alpha)
                            self.assertFalse(rect.colliderect(self.world.ui.get_settings_button_rect(self.screen)))
                            self.assertFalse(rect.colliderect(self.world.ui.get_hud_sound_button_rect(self.screen)))

    def test_spatial_navigation(self):
        for count in (1, 3, 7, 18, 42):
            buttons = {i: pygame.Rect(20 + i % 5 * 80, 20 + i // 5 * 50 + i % 3, 60, 27) for i in range(count)}
            self.assertEqual(reachable(buttons), set(buttons))
            self.assertEqual(neighbor(buttons, 0, pygame.K_LEFT), min(count, 5) - 1)
        for group in ("_tiles", "_dial_regions", "items", "chapters"):
            nested = rectangles({group: buttons, "hidden": None, "close": buttons[0], "allow_close": False})
            self.assertEqual(reachable(nested), {(group, i) for i in buttons})

    def test_focus_input(self):
        focus = ButtonFocus()
        controls = {"a": pygame.Rect(10, 10, 50, 30), "b": pygame.Rect(70, 10, 50, 30)}
        pos = controls["a"].center
        focus.point(pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(1, 0)))
        focus.resolve(self.screen, "menu", controls)
        focus.press(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT))
        focus.resolve(self.screen, "menu", controls)
        focus.point(pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0)))
        focus.press(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
        self.assertEqual(focus.resolve(self.screen, "menu", controls), "b")
        focus.press(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, repeat=True))
        self.assertIsNone(focus.resolve(self.screen, "menu", controls))
        focus.point(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
        focus.resolve(self.screen, "menu", controls)
        self.assertEqual(focus.key, "a")

    def test_preset_navigation(self):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)

        def frames(d):
            yield []
            for presets in DEV_PRESETS.values():
                for key, _ in presets:
                    d["apply_developer_preset"](key)
                    yield []
                    yield []
                    scope, controls, _ = d["focus_controls"]()
                    self.assertEqual(reachable(controls), set(controls), (key, scope))

        runner.run_loop(frames)

    def test_live_menu(self):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)

        def frames(d):
            yield []
            focus = d["focus"]
            self.assertEqual(focus.key, "start")
            pos = runner.last["menu_buttons"]["settings"].center
            yield [pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(1, 2))]
            self.assertEqual(focus.key, "settings")
            yield runner.key(pygame.K_RETURN)
            yield []
            self.assertEqual(d["ui_overlay"], "settings")
            self.assertEqual(focus.key, "autosave")
            runner.addCleanup(d["settings_controller"].path.unlink, missing_ok=True)
            yield runner.key(pygame.K_RETURN)
            self.assertTrue(d["settings_controller"].autosave_enabled)
            yield runner.key(pygame.K_DOWN)
            current = focus.key
            yield []
            self.assertEqual(focus.key, current)
            yield runner.click(runner.last["settings_buttons"]["close"])
            self.assertIsNone(d["ui_overlay"])
            yield runner.key(pygame.K_F8)
            yield []
            self.assertTrue(d["developer_controller"].is_open)
            controls = rectangles(d["developer_buttons"])
            self.assertEqual(reachable(controls), set(controls))

        runner.run_loop(frames)
