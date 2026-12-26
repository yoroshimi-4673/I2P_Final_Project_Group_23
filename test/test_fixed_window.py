import json
import unittest
from itertools import combinations
from unittest.mock import patch

import pygame

from controllers.settings_controller import SettingsController
from managers import save_manager as saves
from test import test_egg_integration, test_save_slots, test_viewport_coordinates


FIXED = (800, 600)


def size_events():
    return [pygame.event.Event(kind, w=1200, h=900, x=1200, y=900, size=(1200, 900))
            for kind in (pygame.VIDEORESIZE, pygame.WINDOWRESIZED, pygame.WINDOWSIZECHANGED,
                         pygame.WINDOWMAXIMIZED)]


class FixedWindowTests(unittest.TestCase):
    def test_game_home(self):
        runner = test_egg_integration.MainLoopTests()
        self.addCleanup(runner.doCleanups)
        with patch.object(pygame.display, "set_mode", wraps=pygame.display.set_mode) as create:
            runner.run_loop(lambda d: self.frames(d, runner))
            create.assert_called_once_with(FIXED)

    def frames(self, d, r):
        yield []
        screen, audio = d["screen"], d["audio"]
        self.assertFalse(screen.get_flags() & pygame.RESIZABLE)
        self.assertEqual(pygame.display.get_caption()[0], "數到100")
        self.assertEqual(screen.get_size(), FIXED)
        with patch.object(pygame.mixer.music, "play", wraps=pygame.mixer.music.play) as music:
            yield size_events() * 3
            for event, active in ((pygame.WINDOWMINIMIZED, False), (pygame.WINDOWRESTORED, True),
                                  (pygame.WINDOWFOCUSLOST, False), (pygame.WINDOWFOCUSGAINED, True)):
                yield [pygame.event.Event(event)]
                self.assertEqual(audio.focused, active)
                self.assertEqual(pygame.display.get_window_size(), FIXED)
            music.assert_not_called()
        yield r.click(r.last["menu_buttons"]["settings"])
        yield []
        self.assertEqual(d["ui_overlay"], "settings")
        buttons = d["game_ui"].draw_settings_overlay(screen.copy(), (-1, -1), 50, allow_save=False)
        self.assertEqual(set(buttons), {"language", "tutorial", "autosave", "slider", "menu", "close", "codex"})
        slider = buttons["slider"]
        yield [pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=slider.center, button=1),
               pygame.event.Event(pygame.MOUSEBUTTONUP, pos=slider.midright, button=1)]
        self.assertFalse(d["settings_controller"].dragging_volume)
        self.assertEqual(d["settings_controller"].volume, 100)
        yield []
        self.assertEqual(d["settings_controller"].volume, 100)
        for title in ("Count to 100", "數到100"):
            with patch.object(audio, "play_sfx", wraps=audio.play_sfx) as play:
                yield r.click(r.last["settings_buttons"]["language"])
                yield []
                play.assert_called_once_with("SFX_ui_select")
            self.assertEqual(pygame.display.get_caption()[0], title)
        yield r.click(buttons["tutorial"])
        self.assertTrue(d["tutorial_guide_open"])
        yield r.key(pygame.K_ESCAPE)
        yield [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, repeat=True)]
        self.assertEqual(d["ui_overlay"], "settings")
        yield r.click(buttons["codex"])
        self.assertEqual(d["ui_screen"], d["UI_ENDING_CODEX"])
        yield r.key(pygame.K_ESCAPE)
        yield r.key(pygame.K_ESCAPE)
        # 透過正式入口讀取大尺寸舊檔，主動存檔後才更新尺寸。
        game, player = d["game"], d["player"]
        game.enter_space("A")
        game.current_scene = "exploration"
        d["map_manager"].place_player(player, "A", pygame.Surface((784, 588)))
        player.direction = 3
        saves.save_game(game, 1, player, session={"screen_size": [1200, 900], "player_viewport_size": [784, 588]})
        path = saves.get_save_path(1)
        old = path.read_bytes()
        d["handle_save_action"](("load", 1))
        yield []
        yield []
        self.assertEqual(path.read_bytes(), old)
        self.assertEqual(d["last_player_space"], "A")
        self.assertEqual(player.direction, 3)
        self.assertEqual(screen.get_size(), FIXED)
        d["open_game_save"]()
        self.addCleanup(saves.get_thumbnail_path(1).unlink, missing_ok=True)
        for _ in range(3):
            yield r.key(pygame.K_RETURN)
        self.assertEqual(d["save_controller"].mode, "saved")
        session = json.loads(path.read_text(encoding="utf8"))["session"]
        self.assertEqual(session["screen_size"], list(FIXED))
        self.assertEqual(session["player_viewport_size"], [524, 393])
        yield r.key(pygame.K_RETURN)
        d["apply_developer_preset"]("chapter1_space_a")
        yield []
        yield []
        player = d["player"]
        before = player.rect.copy()
        nav = d["navigation_controller"]
        with patch.object(nav, "cancel", wraps=nav.cancel) as cancel:
            yield size_events()
            cancel.assert_not_called()
            self.assertEqual(player.rect, before)
        yield r.key(pygame.K_F8)
        yield size_events()
        yield r.click(d["developer_buttons"]["audio_preview"])
        yield size_events()
        self.assertTrue(d["preview"].active)
        yield r.key(pygame.K_ESCAPE)
        yield r.key(pygame.K_F8)
        for preset in ("egg_basketball_jordan", "egg_67_countdown", "chapter4_a_run"):
            d["apply_developer_preset"](preset)
            yield []
            yield size_events()
            if preset == "egg_basketball_jordan":
                self.assertIsNotNone(d["interaction_controller"].basketball.match)
            elif preset == "egg_67_countdown":
                self.assertIsNotNone(d["interaction_controller"].race)
            else:
                self.assertEqual(d["game"].game_state, d["PARKOUR"])
            self.assertIs(screen, d["screen"])
            self.assertEqual(screen.get_size(), FIXED)
            self.assertTrue(d["running"])
        d["start_chapter2_demo"]()
        yield size_events()
        self.assertTrue(d["game"].demo_mode)
        self.assertEqual(screen.get_size(), FIXED)

    def setUp(self):
        self.files = test_save_slots.SaveSlotTests()
        self.files.setUp()
        self.addCleanup(self.files.doCleanups)
        self.v = test_viewport_coordinates.ViewportCoordinateTests()
        self.v.setUp()
        self.addCleanup(self.v.doCleanups)

    def test_settings(self):
        v = self.v
        from localization import get_language, set_language
        self.addCleanup(set_language, get_language())
        settings = SettingsController()
        with patch.object(settings, "save_audio"):
            for save, load, trial in ((False, False, False), (True, False, False), (True, True, False),
                                      (False, True, False), (False, False, True), (False, True, True)):
                buttons = v.game_ui.draw_settings_overlay(v.screen, (-1, -1), 100, save, trial, load)
                expected = {"language", "autosave", "slider", "menu", "close", "codex", "tutorial"}
                if save:
                    expected.add("save")
                if load:
                    expected.add("load")
                self.assertEqual(set(buttons), expected)
                for a, b in combinations(buttons.values(), 2):
                    self.assertFalse(a.colliderect(b))
                for k, rect in buttons.items():
                    self.assertTrue(v.screen.get_rect().contains(rect))
                    action = settings.handle_click(buttons, rect.center)
                    self.assertEqual(action, {"slider": "volume", "menu": "go_menu", "close": "close_settings",
                                              "language": "toggle_language", "autosave": "toggle_autosave", "tutorial": None}.get(k, "open_" + k))
                for x in (467, 545):
                    point = (x, 206)
                    expected_action = None
                    if buttons["slider"].collidepoint(point):
                        expected_action = "volume"
                    elif buttons["autosave"].collidepoint(point):
                        expected_action = "toggle_autosave"
                    self.assertEqual(settings.handle_click(buttons, point), expected_action)
                    self.assertIsNone(settings.handle_click(buttons, (x, buttons["language"].top - 5)))
                slider = buttons["slider"]
                settings.update_volume(slider, slider.midleft)
                self.assertEqual(settings.volume, 0)
                settings.update_volume(slider, slider.midright)
                self.assertEqual(settings.volume, 100)
                settings.stop_volume_drag()

    def assert_legal(self, room):
        v = self.v
        viewport = v.game_ui.get_space_viewport_surface(v.screen)
        obstacles = [*v.maps.get_collision_rects(room, viewport).values(),
                     *v.maps.get_collision_polygons(room, viewport).values()]
        self.assertTrue(v.player.is_footprint_walkable(v.player.rect.center, obstacles,
                                                       v.maps.get_walkable_polygon(room, viewport)), room)
        self.assertEqual(v.player.direction, 3)
        self.assertEqual(tuple(round(x) for x in v.player.position), v.player.rect.topleft)
        self.assertEqual(v.player.speed, v.player.base_speed)
        self.assertEqual(pygame.display.get_window_size(), FIXED)

    def test_legacy_files(self):
        v = self.v
        g, p, ui = v.game, v.player, v.game_ui
        g.current_scene = "exploration"
        for size in ((640, 480), FIXED, (1024, 768), (1200, 900), (1000, 600), None):
            for explicit in (False, True):
                if size is None and explicit:
                    continue
                with self.subTest(size=size, explicit=explicit):
                    session = {"screen_size": list(size)} if size else {}
                    source = ui.get_legacy_space_viewport_size(size) if size else FIXED
                    if explicit:
                        source = ui.get_space_viewport_rect_for_size(size).size
                        session["player_viewport_size"] = list(source)
                    v.maps.place_player(p, "A", pygame.Surface(source))
                    p.direction = 3
                    original = p.rect.copy()
                    saves.save_game(g, 1, p, session=session)
                    path = saves.get_save_path(1)
                    before = path.read_bytes(), path.stat().st_mtime_ns
                    p.direction = 1
                    restored = {}
                    self.assertTrue(saves.load_game(g, 1, p, restored_session=restored))
                    v.state["restore_loaded_session"](restored)
                    self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), before)
                    self.assertEqual(g.current_space, "A")
                    self.assert_legal("A")
                    for axis, length in enumerate((524, 393)):
                        ratio = length / source[axis]
                        self.assertAlmostEqual(p.rect.center[axis], original.center[axis] * ratio, delta=.5)
                        self.assertEqual(p.rect.size[axis], round(original.size[axis] * ratio))
                    if source == (524, 393):
                        self.assertEqual(p.rect, original)

    def test_special_rooms_and_fallback(self):
        v = self.v
        p = v.player
        target = v.game_ui.get_space_viewport_surface(v.screen)
        for room in v.maps.player_layouts:
            if not room.startswith(("CH2_RETRO", "C4_", "E2_", "E3_", "E4_")):
                continue
            v.game.current_space = room
            v.maps.place_player(p, room, pygame.Surface((672, 504)))
            p.direction = 3
            p.set_pixel_style(not p.pixel_style)
            v.state["restore_loaded_session"]({"has_player_position": True, "player_viewport_size": (672, 504)})
            self.assert_legal(room)
            layout = v.maps.player_layouts[room]
            self.assertEqual(p.pixel_style, layout.get("style") == "pixel")
            self.assertEqual(p.rect.size, v.maps.get_player_size(target, layout))
        v.game.current_space = "T7"
        p.rect = pygame.Rect(120, 200, 40, 40)
        p.position.update(p.rect.topleft)
        p.direction = 3
        with patch.object(v.maps, "place_player", wraps=v.maps.place_player) as spawn:
            v.state["restore_loaded_session"]({"has_player_position": True, "player_viewport_size": (672, 504)})
            spawn.assert_called_once()
        self.assert_legal("T7")
        self.assertFalse(p.pixel_style)
