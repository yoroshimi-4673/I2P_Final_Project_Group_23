import unittest
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DEV_PRESETS, DeveloperController
from controllers.navigation_controller import NavigationController
from controllers.save_controller import SaveController
from game_states import COORDINATES, SPACE, ZERO_SILENCE
from managers import save_manager
from managers.ending_manager import EndingManager
from managers.game_manager import GameManager
from story.final_story import (
    C_COMPLETE, C_COORDINATES, C_GOODBYE, C_NINETY, C_TRUE_END, D_COMPLETE, D_DOOR,
    D_HIDDEN_END, D_PHOTO, D_SILENCE,
)
from managers.interaction_target_manager import InteractionTargetManager
from mechanisms.chapter4.lab_investigation import CROSSROADS
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from mechanisms.chapter4.zero_investigation import PHOTO, ZERO_SCENE, ZERO_SPACE
from player import Player
from test import test_chapter2_flow as flow
from ui.coordinate_ui import draw_coordinates, draw_photo_back
from ui.developer_ui import DeveloperUI


pygame = flow.pygame


class Chapter4RouteCDTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.screen = self.screen
        self.f.setUp()
        self.game, self.story = self.f.game, self.f.story
        self.dev = DeveloperController(self.game, self.story, self.f.interaction, enabled=True)
        self.final = self.story.chapter4.final

    def preset(self, stage):
        self.f.ui.close()
        self.assertTrue(self.dev.apply_preset("chapter4_final_" + stage))

    def temp(self):
        path = Path(gettempdir()) / f"i2p-final-{uuid4().hex}"
        path.mkdir()
        self.addCleanup(path.rmdir)
        for name in ("slot_1.json", "endings.json"):
            self.addCleanup((path / name).unlink, missing_ok=True)
        return path

    def test_return_retains_draft_across_echo_and_console_reentry(self):
        self.preset("lab")
        self.game.chapter4_route = "B"
        self.assertFalse(self.final.start())
        self.game.chapter4_route = "C"
        self.game.timing_calibration.transferred = False
        self.assertFalse(self.final.start())
        self.game.timing_calibration.transferred = True
        self.assertEqual(self.story.chapter4.echo.action("c_terminal", "continue"), "close")
        self.assertEqual(self.game.current_scene, C_NINETY)
        self.story.finish_dialogue_action()
        state = self.game.world_coordinates
        self.assertEqual(state.coordinate, "099")
        self.assertFalse(self.final.coordinate_action("submit"))
        self.assertTrue(self.final.error)
        self.final.coordinate_action((0, 1))
        self.assertEqual(self.final.coordinate_action("back"), "chapter4_coordinate_return")
        self.assertEqual((self.game.current_scene, self.game.game_state), (CROSSROADS, SPACE))
        self.assertEqual(state.coordinate, "199")
        self.assertFalse(self.final.error)
        echo = self.story.chapter4.echo
        self.assertEqual(echo.action("c4_echo_door", "enter"), "close")
        self.story.finish_dialogue_action()
        self.assertIs(self.game.world_coordinates, state)
        self.assertEqual(state.coordinate, "199")
        for room, target, operation in (
            ("E2_PAST", "e2_frame", "triangle"), ("E2_NOW", "e2_paper", "operate"),
            ("E2_FUTURE", "e2_page", "operate"), ("E2_HALL", "e2_anchor", "0346"),
            ("E3_MACHINE", "e3_valve", "operate"), ("E3_WARD", "e3_monitor", "operate"),
            ("E3_HALL", "e3_gate", "97"), ("E4_LAB", "e4_clock", "operate"),
            ("E4_LAB", "e4_chute", "operate"), ("E4_LAB", "e4_home", "operate"),
        ):
            self.assertTrue(echo.show_room(room))
            if operation.isdigit():
                for index, digit in enumerate(operation):
                    for _ in range(int(digit)):
                        echo.action(target, (index, 1))
                operation = "submit"
            self.assertIsNotNone(echo.action(target, operation))
            if self.story.dialogue_after_action:
                self.story.finish_dialogue_action()
        self.assertFalse(self.story.chapter4.echo.available("c4_echo_door"))
        self.assertTrue(self.final.start())
        self.assertEqual(self.game.current_scene, C_COORDINATES)
        self.assertEqual(self.game.world_coordinates.coordinate, "199")

    def test_hidden_route_palm_photo_door_and_nonblocking_silence(self):
        self.preset("ward")
        self.assertEqual(self.game.world_coordinates.submitted_coordinate, "000")
        self.assertIsNone(self.game.echo_branch)
        self.assertFalse(self.game.has_item("d_palm"))
        self.assertFalse(self.game.has_discovered_item("d_palm"))
        self.assertTrue(self.game.lab_investigation.palm_read)
        self.final.inspect("d_photo")
        self.assertFalse(self.game.has_item(PHOTO))
        self.assertEqual(self.final.zero_action("d_photo", "flip"), "close")
        self.assertEqual(self.game.current_scene, D_PHOTO)
        self.assertFalse(self.f.dialogue.lines[0].get("photo_dents", False))
        self.assertTrue(self.f.dialogue.lines[-1]["photo_dents"])
        self.assertFalse(self.game.has_item(PHOTO))
        self.story.finish_dialogue_action()
        self.assertTrue(self.game.has_item(PHOTO))
        self.assertTrue(self.game.has_discovered_item(PHOTO))
        self.final.inspect("d_door")
        self.assertIsNone(self.final.zero_action("d_door", "operate"))
        for clue in ("d_diary", "d_mirror", "d_clock", "d_door"):
            self.assertTrue(self.final.inspect(clue))
        self.assertEqual(self.final.zero_action("d_door", "operate"), "close")
        self.assertEqual(self.game.current_scene, D_DOOR)
        self.story.finish_dialogue_action()
        self.assertEqual(self.game.game_state, ZERO_SILENCE)
        env = {"ui_screen": "game", "UI_GAME": "game", "ui_overlay": None, "game": self.game,
               "ZERO_SILENCE": ZERO_SILENCE, "story_manager": self.story}
        tick = flow.home_function("update_final_frame", env)
        tick(2.4)
        for overlay in ("settings", "save"):
            env["ui_overlay"] = overlay
            tick(5)
            self.assertEqual(self.game.zero_investigation.silence, 2.4)
        self.assertEqual(self.game.current_scene, D_SILENCE)
        env["ui_overlay"] = None
        tick(1)
        self.assertFalse(self.final.update_silence(10))
        self.assertEqual(self.game.current_scene, D_HIDDEN_END)
        self.assertFalse(self.game.has_event("chapter_4_completed"))

    def test_save_round_trip_for_all_gm_stages_and_final_silence(self):
        path = self.temp()
        player = Player(400, 471)
        player.direction = 1
        save = SaveController(game=self.game, player=player, hotbar_controller=None,
                              dialogue_controller=self.f.dialogue, story_manager=self.story)
        with patch.object(save_manager, "SAVE_DIR", path):
            for key, _ in DEV_PRESETS["Chapter 4 Final"]:
                stage = key.removeprefix("chapter4_final_")
                with self.subTest(stage=stage):
                    self.preset(stage)
                    if stage == "silence":
                        self.final.update_silence(1.25)
                    expected = (self.game.current_scene, self.game.current_space, self.game.world_coordinates,
                                self.game.zero_investigation, self.f.dialogue.current_index)
                    if self.game.current_scene in (C_COMPLETE, D_COMPLETE):
                        # 建立舊格式終止畫面，驗證舊檔仍可完整讀取；新回流另由主迴圈測試。
                        with self.assertRaises(ValueError):
                            save._save(1, (800, 600), None, screenshot=None)
                        save_manager.save_game(self.game, 1, player)
                    else:
                        save._save(1, (800, 600), None, screenshot=None)
                    session = {}
                    self.assertTrue(save_manager.load_game(self.game, 1, player=player, restored_session=session))
                    self.assertTrue(self.story.chapter4.restore(session.get("dialogue")))
                    self.assertEqual((self.game.current_scene, self.game.current_space, self.game.world_coordinates,
                                      self.game.zero_investigation, self.f.dialogue.current_index), expected)
                    if stage == "silence":
                        self.assertFalse(self.final.update_silence(1.5))
                        self.assertTrue(self.final.update_silence(.25))

    def test_permanent_endings_only_after_complete_formal_dialogue(self):
        path = self.temp() / "endings.json"
        ending_manager = EndingManager(path)
        env = {"game": self.game, "story_manager": self.story, "interaction_controller": self.f.interaction,
               "gm_trial_mode": True, "ending_manager": ending_manager, "SPACE": SPACE}
        finish = flow.home_function("finish_dialogue_and_open_ready_puzzle", env)
        advance = flow.home_function("advance_current_dialogue", {
            "game": self.game, "dialogue_controller": self.f.dialogue,
            "interaction_controller": self.f.interaction, "finish_dialogue_and_open_ready_puzzle": finish,
        })
        for stage, scene, end, complete in (
            ("goodbye", C_GOODBYE, "one_hundred_one", C_COMPLETE),
            ("silence", D_SILENCE, "world_zero", D_COMPLETE),
        ):
            for trial in (True, False):
                self.preset(stage)
                self.assertEqual(self.game.current_scene, scene)
                self.game.chapter3_trial = trial
                env["gm_trial_mode"] = trial
                if stage == "silence":
                    self.final.update_silence(3)
                else:
                    finish()
                    self.assertEqual(self.game.current_scene, C_TRUE_END)
                self.assertNotIn(end, ending_manager.unlocked())
                for _ in range(2 * len(self.f.dialogue.lines) - 1):
                    advance()
                    self.assertNotIn(end, ending_manager.unlocked())
                advance()
                self.assertEqual(self.game.current_scene, complete)
                self.assertEqual(end in ending_manager.unlocked(), not trial)
        self.assertEqual(EndingManager(path).unlocked(), {"one_hundred_one", "world_zero"})
        with patch.object(save_manager, "SAVE_DIR", path.parent):
            save_manager.save_game(GameManager(), 1)
            self.game.reset_game()
            self.assertTrue(save_manager.load_game(self.game, 1))
            save_manager.delete_save(1)
            self.assertEqual(self.game.unlocked_endings, {"one_hundred_one", "world_zero"})
        self.assertEqual(EndingManager(path).unlocked(), {"one_hundred_one", "world_zero"})

    def test_ward_navigation_and_ui_at_four_sizes(self):
        self.preset("ward")
        ui = self.f.game_ui
        player = Player(0, 0)
        maps = MapManager(self.f.layout, ui, self.game)
        targets = InteractionTargetManager(self.f.layout, ui, self.game)
        nav = NavigationController(PathfindingManager(ui), player, self.game, targets, self.f.interaction)
        vp = ui.get_space_viewport_surface(self.screen)
        data = maps.build_space_runtime_data(ZERO_SPACE, vp)
        objects, regions = data["object_rects"], data["interaction_rects"]
        walls, poly = list(data["collision_rects"].values()), data["walkable_polygon"]
        for target, rect in objects.items():
            self.assertTrue(maps.place_player(player, ZERO_SPACE, vp))
            self.assertFalse(any(player.get_collision_rect().colliderect(wall) for wall in walls))
            nav.navigate_to_click(rect.center, vp, walls, poly, objects, regions)
            for _ in range(600):
                if nav.pending_interaction is None:
                    break
                nav.update_player(1 / 60, set(), walls, poly, vp, objects, regions)
            self.assertEqual(self.f.ui.current_object_id, target)
            self.f.ui.close()
        self.preset("099")
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            screen = pygame.Surface(size)
            controls = draw_coordinates(ui, screen, (-1, -1), self.game.world_coordinates, "座標不符。請重新輸入三位數。")
            self.assertEqual(len(controls), 8)
            self.assertTrue(all(screen.get_rect().contains(rect) for rect in controls.values()))
            self.assertFalse(any(a.colliderect(b) for i, a in enumerate(controls.values())
                                 for b in list(controls.values())[i + 1:]))
            draw_photo_back(ui, screen, pygame.Rect(0, 0, 220, 170), dents=True)
            self.game.unlocked_endings = set()
            self.assertEqual(set(ui.draw_ending_codex_screen(screen, self.game, (-1, -1))), {"back"})
            self.game.unlocked_endings = {"tomorrow", "first_day", "one_hundred_one", "world_zero"}
            self.assertEqual(set(ui.draw_ending_codex_screen(screen, self.game, (-1, -1))),
                             {"back", *self.game.unlocked_endings})
            # 核對觀測按鈕的繪製與點擊範圍
            with patch.object(ui, "_draw_layered_button", wraps=ui._draw_layered_button) as draw:
                menu = ui.draw_main_menu(screen, (-1, -1), observation=True)
                self.assertEqual(
                    [call.args for call in draw.call_args_list if call.args[1] == "開始觀測"],
                    [(screen, "開始觀測", menu["start"])],
                )
                self.assertTrue(screen.get_rect().contains(menu["start"]))
            self.dev.select_category("Chapter 4 Final")
            gm = ui.draw_gm_skip_screen(screen, (-1, -1), 8)
            f8 = DeveloperUI(ui).draw(screen, (-1, -1), self.dev, self.game, False)
            keys = [key for key, _ in DEV_PRESETS["Chapter 4 Final"]]
            self.assertEqual([key for _, key in gm["stages"]], keys)
            self.assertEqual([key for key in f8 if key.startswith("chapter4_final_")], keys)
