"""UI-01C: exercise real slot files and the fixed-window event loop together."""
from datetime import datetime
import unittest
from unittest.mock import Mock, patch

import pygame

from controllers.navigation_controller import NavigationController
from controllers.save_controller import SaveController
from managers import save_manager as saves
from managers.audio_manager import BGM
from managers.pathfinding_manager import PathfindingManager
from test import test_egg_integration as eggs, test_save_slots, test_viewport_coordinates as coords
from test.test_fixed_window import FIXED, size_events
from ui.save_ui import ENDING_SCENES, SaveUI, saved_time


class SlotIntegration(unittest.TestCase):
    def setUp(self):
        files = test_save_slots.SaveSlotTests()
        files.setUp()
        self.addCleanup(files.doCleanups)
        self.v = coords.ViewportCoordinateTests()
        self.v.setUp()
        self.addCleanup(self.v.doCleanups)
        self.ui = SaveUI(self.v.game_ui)
        self.c = SaveController(game=self.v.game, player=self.v.player)
        self.v.game.current_scene = "exploration"

    def snapshot(self):
        return {f.name: (f.read_bytes(), f.stat().st_mtime_ns) for f in saves.SAVE_DIR.glob("*")}

    def click(self, key):
        screen = self.v.screen
        buttons = self.ui.draw(screen, (-1, -1), self.c)
        pos = buttons[key].center
        hits = [k for k, rect in self.ui.draw(screen, pos, self.c).items() if rect.collidepoint(pos)]
        self.assertEqual(hits, [key])
        return self.c.handle_click(hits[0])

    def manual(self, slot):
        self.c.open_ingame(self.v.screen)
        self.click(slot)
        action = self.click("yes")
        if self.c.mode == "overwrite":
            action = self.click("yes")
        self.assertEqual(action, ("save", slot))
        viewport = self.v.game_ui.get_space_viewport_rect(self.v.screen)
        self.c.execute_action(action, screen_size=FIXED, player_viewport_size=viewport.size)
        self.assertEqual(self.c.mode, "saved")

    def load(self, slot):
        before = self.snapshot()
        self.c.open_slots("load")
        self.click(slot)
        action = self.click("yes")
        self.assertEqual(action, ("load", slot))
        self.c.execute_action(action, restore_loaded_session=self.v.state["restore_loaded_session"])
        self.assertIsNone(self.c.mode)
        self.assertEqual(before, self.snapshot())

    def test_three_files_confirm_and_cancel(self):
        g = self.v.game
        self.c.open_slots("load")
        self.assertEqual([i["status"] for i in self.c.slots.values()], ["NO DATA"] * 3)
        self.click(3)
        self.assertEqual(self.click("yes"), ("new", 3))
        self.assertFalse(self.snapshot())
        saves.SAVE_DIR.mkdir()
        saves.get_save_path(3).write_bytes(b"{")
        g.chapter = 1
        self.manual(1)
        self.c.open_slots("load")
        self.assertEqual([i["status"] for i in self.c.slots.values()], ["DATA", "NO DATA", "CORRUPTED"])
        before = self.snapshot()
        self.click(3)
        self.assertEqual(self.c.mode, "error")
        self.click("yes")
        self.assertEqual(before, self.snapshot())
        for slot, room, badge in ((2, "T0", "t0_nailong_badge"), (3, "D1", "d67_medal")):
            g.chapter = slot
            g.enter_space(room)
            self.v.maps.place_player(self.v.player, room, self.v.game_ui.get_space_viewport_surface(self.v.screen))
            self.assertTrue(g.grant_achievement(badge))
            self.manual(slot)
        self.assertEqual(len(self.snapshot()), 6)
        for slot, room in enumerate(("A", "T0", "D1"), 1):
            self.load(slot)
            self.assertEqual((g.chapter, g.current_space), (slot, room))
            self.assertEqual(g.discovered_items, ["t0_nailong_badge", "d67_medal"][:slot-1])
        before = self.snapshot()
        self.c.open_ingame(self.v.screen)
        self.click(2)
        self.click("yes")
        self.assertEqual(self.c.mode, "overwrite")
        self.c.handle_navigation("escape")
        self.assertEqual(self.snapshot(), before)
        self.manual(2)
        self.load(2)
        self.assertEqual(g.current_space, "D1")
        after = self.snapshot()
        self.assertNotEqual(before["slot_2.json"], after["slot_2.json"])
        for key in before:
            if not key.startswith("slot_2"):
                self.assertEqual(before[key], after[key])
        self.c.open_slots("load")
        for cancel in (True, False):
            self.click("reset")
            self.click(2)
            self.click(2)
            self.click("delete")
            self.assertEqual(self.c.mode, "delete_confirm_2")
            self.assertEqual(self.snapshot(), after)
            if cancel:
                self.click("cancel")
                self.c.handle_navigation("escape")
                self.click("back")
                self.assertEqual(self.snapshot(), after)
        self.c.execute_action(self.click("delete"))
        self.assertEqual(self.c.mode, "deleted")
        self.assertEqual(self.snapshot(), {k: v for k, v in after.items() if not k.startswith("slot_2")})

    def test_two_resaves_without_drift(self):
        v = self.v
        g, p = v.game, v.player
        g.chapter = 2
        g.enter_space("T7")
        g.complete_event("scene_11_entered_once")
        g.add_item("t0_nailong_plush")
        self.assertIn("t0_nailong_badge", g.inventory)
        expected = (g.story_events[:], g.inventory[:], g.discovered_items[:])
        for size in ((640, 480), FIXED, (1024, 768), (1200, 900), (1000, 600), None):
            for explicit in (True, False):
                with self.subTest(size=size, explicit=explicit):
                    session = {"screen_size": list(size)} if size else {}
                    if explicit:
                        source = v.game_ui.get_space_viewport_rect_for_size(size or (1024, 768)).size
                        session["player_viewport_size"] = list(source)
                    else:
                        source = v.game_ui.get_legacy_space_viewport_size(size) if size else FIXED
                    v.maps.place_player(p, "T7", pygame.Surface(source))
                    p.rect.move_ip(10, 0)
                    p.position.update(p.rect.topleft)
                    p.direction = 3
                    saves.save_game(g, 1, p, session=session)
                    for step in range(3):
                        g.reset_game()
                        p.direction = 0
                        with patch.object(v.maps, "place_player", side_effect=AssertionError("unexpected spawn")):
                            self.load(1)
                        self.assertEqual((g.story_events, g.inventory, g.discovered_items), expected)
                        self.assertEqual((g.current_space, g.chapter, p.direction), ("T7", 2, 3))
                        geometry = p.rect.copy(), p.get_collision_rect()
                        if not step:
                            initial = geometry
                        self.assertEqual(geometry, initial)
                        self.assertEqual(tuple(round(n) for n in p.position), p.rect.topleft)
                        if step < 2:
                            self.manual(1)
                            info = saves.get_save_slot_info(1)
                            self.assertEqual(self.ui.location(info)[0], "第二章 · T+7 未來")
                            stamp = datetime.fromisoformat(info["metadata"]["saved_at"])
                            self.assertEqual(saved_time(info["metadata"]), stamp.strftime("%m/%d %H:%M"))

    def test_room_navigation_after_conversion(self):
        v = self.v
        g, p = v.game, v.player
        viewport = v.game_ui.get_space_viewport_surface(v.screen)
        nav = NavigationController(PathfindingManager(v.game_ui), p, g, None, None)
        self.assertEqual(len(v.maps.player_layouts), 23)
        for room, layout in v.maps.player_layouts.items():
            with self.subTest(room=room):
                g.current_space = room
                v.maps.place_player(p, room, pygame.Surface((672, 504)))
                original = p.rect.center
                p.direction = 3
                v.state["restore_loaded_session"]({"has_player_position": True, "player_viewport_size": [672, 504]})
                self.assertEqual(p.direction, 3)
                self.assertEqual(p.pixel_style, layout.get("style") == "pixel")
                for actual, old in zip(p.rect.center, original):
                    self.assertAlmostEqual(actual, old * 524 / 672, delta=2)
                obstacles = [*v.maps.get_collision_rects(room, viewport).values(),
                             *v.maps.get_collision_polygons(room, viewport).values()]
                polygon = v.maps.get_walkable_polygon(room, viewport)
                self.assertTrue(p.is_footprint_walkable(p.rect.center, obstacles, polygon))
                start = p.rect.center
                for dx, dy in ((30, 0), (-30, 0), (0, 30), (0, -30)):
                    target = start[0] + dx, start[1] + dy
                    if p.is_footprint_walkable(target, obstacles, polygon):
                        nav.navigate_to_click(target, viewport, obstacles, polygon, {}, {})
                        if p.path_points:
                            break
                self.assertTrue(p.path_points)
                destination = p.path_points[-1].copy()
                for _ in range(120):
                    p.update(1/60, set(), obstacles, *viewport.get_size(), polygon)
                    self.assertTrue(p.is_footprint_walkable(p.rect.center, obstacles, polygon))
                    if not p.path_points:
                        break
                self.assertNotEqual(start, p.rect.center)
                self.assertFalse(p.path_points)
                self.assertLessEqual(destination.distance_to(p.rect.center), 1)

    def test_preview_crop_and_missing_image(self):
        v = self.v
        box = pygame.Rect(10, 10, 90, 60)
        info = dict(metadata={}, exists=True, status="DATA")
        paths = [self.ui.location(dict(info, current_space=k))[1] for k in v.maps.player_layouts]
        paths.extend(self.ui.location(dict(info, current_scene=k))[1] for k in set(ENDING_SCENES))
        for path in paths:
            image = v.game_ui.load_image(path)
            self.assertIsNotNone(image)
            self.ui._preview(v.screen, box, info, path)
            thumb = self.ui.thumbnails[path, (74, 44)]
            self.assertEqual(thumb.get_size(), (74, 44))
            crop = box.inflate(-16, -16).fit(image.get_rect())
            crop.center = image.get_rect().center
            self.assertLess(abs(crop.width - crop.height * 74 / 44), 2)
            expected = pygame.transform.smoothscale(image.subsurface(crop), (74, 44))
            self.assertEqual(pygame.image.tobytes(thumb, "RGB"), pygame.image.tobytes(expected, "RGB"))
        broken = saves.SAVE_DIR.parent / "broken.png"
        self.addCleanup(broken.unlink, missing_ok=True)
        broken.write_bytes(b"invalid")
        with self.assertLogs(level="WARNING") as logs:
            for path in (broken, broken.with_name("absent.png")):
                v.screen.fill("black")
                self.ui._preview(v.screen, box, info, path)
                actual = pygame.image.tobytes(v.screen, "RGB")
                v.screen.fill("black")
                self.ui._preview(v.screen, box, dict(info, exists=False), None)
                self.assertEqual(actual, pygame.image.tobytes(v.screen, "RGB"))
        self.assertEqual(len(logs.output), 2)


class MainLoopIntegration(unittest.TestCase):
    def test_slot_audio_and_external_resize(self):
        runner = eggs.MainLoopTests()
        self.addCleanup(runner.doCleanups)
        runner.run_loop(lambda d: self.frames(d, runner))

    def frames(self, d, r):
        yield []
        g, p, c, audio = d["game"], d["player"], d["save_controller"], d["audio"]
        audio.play_sfx = Mock(wraps=audio.play_sfx)
        d["clock"] = Mock(tick=Mock(return_value=100))

        def action(events, mode, cue):
            audio.play_sfx.reset_mock()
            yield events
            yield []
            self.assertEqual(c.mode, mode)
            audio.play_sfx.assert_called_once_with("SFX_ui_" + cue)
            self.assertEqual(d["screen"].get_size(), FIXED)

        def resize():
            # Change the actual SDL size externally, then send duplicate notifications.
            pygame.display.set_mode((1024, 768))
            with (patch.object(pygame.display, "set_mode", wraps=pygame.display.set_mode) as create,
                  patch.object(pygame.mixer, "init") as init,
                  patch.object(pygame.mixer.music, "play", wraps=pygame.mixer.music.play) as play,
                  patch.object(pygame.display, "flip", wraps=pygame.display.flip) as flip):
                yield size_events() * 3
                self.assertEqual(flip.call_count, 1)
                yield []
                self.assertEqual(d["screen"].get_size(), FIXED)
                self.assertEqual(pygame.display.get_window_size(), FIXED)
                create.assert_called_once_with(FIXED)
                init.assert_not_called()
                play.assert_not_called()

        g.current_scene = "exploration"
        g.chapter = 1
        g.enter_space("A")
        d["map_manager"].place_player(p, "A", pygame.Surface((672, 504)))
        saves.save_game(g, 1, p, session={"screen_size": [1024, 768], "player_viewport_size": [672, 504]})
        enter, escape = r.key(pygame.K_RETURN), r.key(pygame.K_ESCAPE)
        with patch.object(pygame.mixer.music, "play", wraps=pygame.mixer.music.play) as play:
            yield from action(r.click(r.last["menu_buttons"]["start"]), "start", "select")
            yield from action(r.click(d["save_buttons"]["load"]), "slots", "select")
            yield from action(r.click(d["save_buttons"]["reset"]), "delete_select", "select")
            yield from action(enter, "delete_confirm_1", "select")
            yield from action(r.key(pygame.K_LEFT), "delete_confirm_1", "select")
            yield from action(enter, "delete_confirm_2", "select")
            yield from action(escape, "delete_confirm_1", "back")
            yield from action(escape, "delete_select", "back")
            yield from action(escape, "slots", "back")
            yield from action(enter, "confirm", "select")
            play.assert_not_called()
        yield enter
        for _ in range(8):
            yield []
        self.assertEqual(audio.current, BGM[2])
        self.assertEqual(g.current_space, "A")
        d["open_game_save"]()
        yield []
        with patch.object(pygame.mixer.music, "play", wraps=pygame.mixer.music.play) as play:
            yield from action(enter, "confirm", "select")
            yield from action(enter, "overwrite", "select")
            before = p.rect.copy()
            yield from resize()
            self.assertEqual((p.rect, c.mode, c.selected_slot), (before, "overwrite", 1))
            yield from action(escape, "slots", "back")
            self.addCleanup(saves.get_thumbnail_path(1).unlink, missing_ok=True)
            yield from action(enter, "confirm", "select")
            yield from action(enter, "overwrite", "select")
            yield from action(enter, "saved", "save")
            yield enter
            yield []
            self.assertIsNone(d["ui_overlay"])
            play.assert_not_called()
        d["interaction_controller"].open_object("mirror")
        yield []
        panel = d["interaction_ui"]
        previous = panel.mode, panel.current_object_id, p.rect.copy()
        self.assertTrue(panel.is_open())
        yield from resize()
        self.assertEqual((panel.mode, panel.current_object_id, p.rect), previous)
        for preset in ("egg_67_countdown", "egg_basketball_jordan"):
            d["apply_developer_preset"](preset)
            for _ in range(6):
                yield []
            controller = d["interaction_controller"]
            match = controller.race or controller.basketball.match
            self.assertIsNotNone(match)
            phase = match.phase
            yield from resize()
            self.assertIs(match, controller.race or controller.basketball.match)
            self.assertEqual(match.phase, phase)
            self.assertTrue(g.egg_save_locked)
