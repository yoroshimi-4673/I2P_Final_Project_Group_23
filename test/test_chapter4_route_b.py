import unittest
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DEV_PRESETS, DeveloperController
from controllers.navigation_controller import NavigationController
from controllers.save_controller import SaveController
from game_states import DAY_BOARD, DIALOGUE, SPACE, SUCCESS
from managers import save_manager
from story.chapter4_story import (
    B_ACTIVITIES, B_BOARD, B_COMPLETE, B_END, B_HALL, B_INTRO, B_LINK,
    B_PENDING, B_WAKE, B_WAX, B_WOOD, B_IMPRINTED,
)
from mechanisms.chapter4.day_cycle import ACTIVITIES, EMBLEMS, EXPLORE, WARD
from managers.ending_manager import EndingManager
from managers.game_manager import GameManager
from managers.interaction_target_manager import InteractionTargetManager
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from player import Player
from test import test_chapter2_flow as flow
from ui.developer_ui import DeveloperUI


pygame = flow.pygame


class Chapter4RouteBTests(unittest.TestCase):
    def test_dialogue_preserves_ward_viewport_and_scripted_blackouts(self):
        f = self.f
        player = Mock()
        draw = flow.home_function("draw_dialogue_background", {
            "game": self.game, "game_ui": f.game_ui, "player": player,
            "dialogue_controller": f.dialogue, "draw_t7_power_outage_overlay": Mock(),
        })
        # 用正式病房互動啟動各段對話
        for obj, stage in zip(ACTIVITIES, ("morning", "lunch", "draw", "diary"), strict=True):
            with self.subTest(activity=obj):
                self.dev.apply_preset("chapter4_b_" + stage)
                f.open(obj)
                with patch.object(f.game_ui, "draw_space", wraps=f.game_ui.draw_space) as room:
                    self.assertTrue(draw(self.screen, (0, 0)))
                viewport = room.call_args.args[0]
                self.assertIs(viewport.get_parent(), self.screen)
                player.draw.assert_called_with(viewport)
                self.assertEqual(self.game.current_space, WARD)

        for scene, index in ((B_END, 5), ("scene_19_c", 4)):
            f.dialogue.start(scene, f.dialogues[scene])
            f.dialogue.current_index = index
            self.assertTrue(f.dialogue.get_current_line()["blackout"])
            self.assertIsNone(draw(self.screen, (0, 0)))
            self.assertEqual(self.screen.get_at((0, 0))[:3], (0, 0, 0))
            self.assertEqual(self.screen.get_at(self.screen.get_rect().center)[:3], (0, 0, 0))

    @classmethod
    def setUpClass(cls):
        pygame.font.init()
        pygame.display.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = self.fixture()
        self.game, self.story = self.f.game, self.f.story
        self.dev = DeveloperController(self.game, self.story, self.f.interaction, enabled=True)

    def fixture(self):
        fixture = flow.Chapter2FlowTests()
        fixture.screen = self.screen
        fixture.setUp()
        return fixture

    def temp_saves(self):
        path = Path(gettempdir()) / f"i2p-route-b-{uuid4().hex}"
        path.mkdir()
        self.addCleanup(path.rmdir)
        for name in ("slot_1.json", "endings.json"):
            self.addCleanup((path / name).unlink, missing_ok=True)
        return path

    def test_formal_entry_and_four_activities(self):
        for route in ("A", "C", "B"):
            flow.prepare_developer_fixture(self.dev, f"chapter3_end_{route.lower()}")
            if route != "B":
                self.assertFalse(self.story.chapter4.start_route_b())
        self.game.complete_event("chapter_1_completed")
        self.game.learn_knowledge("chapter_1_clue")
        self.game.solve_puzzle("chapter_2_puzzle")
        self.game.collapse.start(23)
        self.assertTrue(self.story.chapter3.continue_to_chapter4())
        self.assertEqual((self.game.current_scene, self.game.game_state), (B_INTRO, DIALOGUE))
        self.story.finish_dialogue_action()
        self.assertEqual((self.game.current_space, self.game.game_state), (WARD, SPACE))
        for index, obj in enumerate(ACTIVITIES):
            self.assertFalse(self.story.chapter4.open_ward_object("b_white_door"))
            self.assertFalse(self.story.chapter4.open_ward_object(ACTIVITIES[(index + 1) % 4]))
            self.f.open(obj)
            self.assertEqual(self.game.current_scene, B_ACTIVITIES[obj])
            self.assertEqual(self.game.day_cycle.activity, index)
            self.assertFalse(self.story.chapter4.open_ward_object(obj))
            self.story.finish_dialogue_action()
        self.assertEqual(self.game.current_scene, B_WAKE)
        self.assertIsNone(self.game.current_space)
        self.story.finish_dialogue_action()
        self.assertEqual((self.game.current_scene, self.game.day_cycle.loop, self.game.day_cycle.activity),
                         (B_BOARD, 1, 0))
        self.assertFalse(self.game.collapse.update(24))
        self.assertIsNone(self.game.counting)
        self.assertTrue(self.game.has_knowledge("chapter_1_clue"))
        self.assertTrue(self.game.has_discovered_item("photo_1"))
        self.assertFalse(self.game.has_item("photo_1"))
        self.assertTrue(self.game.is_puzzle_solved("chapter_2_puzzle"))
        self.assertTrue(self.game.has_event("chapter_1_completed"))
        self.assertEqual(self.game.chapter, 3)

    def test_navigation_and_locked_targets(self):
        ui = self.f.game_ui
        maps = MapManager(self.f.layout, ui, self.game)
        targets = InteractionTargetManager(self.f.layout, ui, self.game)
        player = Player(0, 0)
        nav = NavigationController(PathfindingManager(ui), player, self.game, targets, self.f.interaction)
        vp = ui.get_space_viewport_surface(self.screen)
        runtime = maps.build_space_runtime_data(WARD, vp)
        objects = runtime["object_rects"]
        regions = runtime["interaction_rects"]
        polygon = runtime["walkable_polygon"]
        obstacles = list(runtime["collision_rects"].values())
        for suffix, obj in (
            ("morning", "b_book"), ("lunch", "b_meal"), ("draw", "b_draw"), ("diary", "b_diary"),
        ):
            with self.subTest(obj=obj):
                self.dev.apply_preset(f"chapter4_b_{suffix}")
                self.assertTrue(maps.place_player(player, WARD, vp))
                self.assertIsNotNone(targets.get_available_target(WARD, obj, objects, regions))
                self.assertEqual(set(objects), set(ACTIVITIES))
                nav.navigate_to_click(objects[obj].center, vp, obstacles, polygon, objects, regions)
                self.assertEqual(nav.pending_interaction, (WARD, obj))
                for _ in range(600):
                    if self.game.game_state != SPACE:
                        break
                    nav.update_player(1 / 60, set(), obstacles, polygon, vp, objects, regions)
                self.assertIn(self.game.game_state, (DIALOGUE, DAY_BOARD))
                if self.game.current_space == WARD:
                    self.story.chapter4._show_b()
                    target = targets.get_interaction_target(player, WARD, objects, regions, vp)
                    self.assertIsNotNone(target)
                    self.assertEqual(target["id"], obj)  # 驗證鍵盤共用的方向選取
                    nav.navigate_to_click(objects[obj].center, vp, obstacles, polygon, objects, regions)
                    self.assertIn(self.game.game_state, (DIALOGUE, DAY_BOARD))

    def test_panel_wait_and_automatic_white_door(self):
        self.dev.apply_preset("chapter4_b_wood")
        self.assertFalse(self.game.day_cycle.verified)
        self.assertTrue(self.story.chapter4.board_action("wait"))
        self.assertEqual(self.game.current_scene, B_WOOD)
        self.assertTrue(self.game.day_cycle.verified)
        self.story.finish_dialogue_action()
        self.assertEqual(self.game.current_scene, B_LINK)
        self.assertFalse(self.game.day_cycle.linked)
        self.story.finish_dialogue_action()
        self.assertEqual(self.game.current_scene, B_BOARD)
        chapter = self.story.chapter4
        for index, (wrong, right) in enumerate(zip(("meal", "book", "meal"), EMBLEMS)):
            chapter.board_action(wrong)
            self.assertTrue(chapter.board_error)
            self.assertEqual(self.game.day_cycle.prefix, list(EMBLEMS[:index]))
            chapter.board_action(right)
        self.assertEqual(self.game.current_scene, B_IMPRINTED)
        self.assertFalse(self.game.day_cycle.white_door)
        self.assertFalse(chapter.board_action("draw"))
        self.story.finish_dialogue_action()
        self.assertTrue(self.game.day_cycle.white_door)
        self.assertEqual(self.game.current_scene, B_HALL)
        self.assertIsNone(self.game.current_space)
        self.story.finish_dialogue_action()
        self.assertEqual(self.game.current_scene, B_END)
        self.assertEqual(self.game.chapter, 3)
        self.story.finish_dialogue_action()
        self.assertEqual((self.game.current_scene, self.game.game_state, self.game.chapter),
                         (B_COMPLETE, SUCCESS, 4))

    def test_wax_reset_and_legacy_white_door_save(self):
        self.dev.apply_preset("chapter4_b_marks")
        chapter = self.story.chapter4
        self.assertFalse(chapter.board_action("wait"))
        self.assertTrue(chapter.board_action("wax"))
        self.assertTrue(self.game.day_cycle.paper_mark)
        self.assertTrue(chapter.board_action("wait"))
        self.assertEqual(self.game.current_scene, B_WAX)
        self.assertFalse(self.game.day_cycle.paper_mark)
        self.story.finish_dialogue_action()
        self.assertEqual(self.game.current_scene, B_BOARD)
        self.dev.apply_preset("chapter4_b_hall")
        self.game.current_space, self.game.current_scene, self.game.game_state = WARD, EXPLORE, SPACE
        with patch.object(save_manager, "SAVE_DIR", self.temp_saves()):
            save_manager.save_game(self.game, 1)
            self.assertTrue(save_manager.load_game(self.game, 1))
            self.assertTrue(chapter.restore(None))
            self.assertEqual(self.game.current_scene, B_HALL)
            self.assertEqual(self.game.day_cycle.prefix, list(EMBLEMS))

    def test_ward_and_panel_render_at_supported_sizes(self):
        ui = self.f.game_ui
        for size in ((640, 480), (800, 600), (1200, 900)):
            with self.subTest(size=size):
                screen = pygame.Surface(size)
                self.dev.apply_preset("chapter4_b_morning")
                vp = ui.get_space_viewport_surface(screen)
                objects = ui.draw_space(vp, self.game, (-1, -1))
                self.assertEqual(set(objects), set(ACTIVITIES))
                self.dev.apply_preset("chapter4_b_marks")
                controls = ui.draw_day_board(screen, (-1, -1), self.game.day_cycle, "")
                self.assertEqual(set(controls), {"wax", "wood"})
                self.story.chapter4.board_action("wax")
                controls = ui.draw_day_board(screen, (-1, -1), self.game.day_cycle, "")
                self.assertIn("wait", controls)
                self.dev.apply_preset("chapter4_b_two")
                controls = ui.draw_day_board(screen, (-1, -1), self.game.day_cycle, "從這一格重試。")
                self.assertEqual(set(controls), set(EMBLEMS))
                self.assertTrue(all(screen.get_rect().contains(rect) for rect in controls.values()))
                self.assertEqual(set(ui.draw_good_end_01(screen, (-1, -1), "first_day")), {"menu"})

    def test_presets_and_slot_round_trips(self):
        self.dev.select_category("Chapter 4 B")
        self.dev.open()
        gm = self.f.game_ui.draw_gm_skip_screen(self.screen, (-1, -1), selected_chapter=5)
        f8 = DeveloperUI(self.f.game_ui).draw(self.screen, (-1, -1), self.dev, self.game, False)
        keys = [key for key, _ in DEV_PRESETS["Chapter 4 B"]]
        self.assertEqual([key for _, key in gm["stages"]], keys)
        self.assertEqual([key for key in f8 if key.startswith("chapter4_b_")], keys)
        with patch.object(save_manager, "SAVE_DIR", self.temp_saves()):
            player = Player(0, 0)
            player.rect.center = (123, 234)
            controller = SaveController(game=self.game, player=player, hotbar_controller=None,
                                        dialogue_controller=self.f.dialogue, story_manager=self.story)
            restore_player = Player(0, 0)
            for key in keys:
                with self.subTest(key=key):
                    self.assertTrue(self.dev.apply_preset(key, gm=True))
                    self.assertTrue(self.game.chapter3_trial)
                    self.assertTrue(self.game.has_event("chapter_3_completed"))
                    self.assertTrue(self.game.has_event("palm_evidence"))
                    self.assertFalse(self.game.has_item("d_palm"))
                    if self.game.current_scene == B_COMPLETE:
                        # 建立舊格式終止畫面，驗證舊檔仍可完整讀取；新回流另由主迴圈測試。
                        with self.assertRaises(ValueError):
                            controller._save(1, self.screen.get_size(), (640, 480), screenshot=None)
                        save_manager.save_game(self.game, 1, player)
                    else:
                        controller._save(1, self.screen.get_size(), (640, 480), screenshot=None)
                    clone, session = GameManager(), {}
                    self.assertTrue(save_manager.load_game(clone, 1, player=restore_player, restored_session=session))
                    fixture = self.fixture()
                    fixture.build(clone)
                    self.assertTrue(fixture.story.chapter4.restore(session.get("dialogue")))
                    self.assertIsNone(clone.memory_doors)
                    self.assertEqual(clone.day_cycle.to_dict(), self.game.day_cycle.to_dict())
                    self.assertEqual((clone.current_scene, clone.current_space, clone.game_state),
                                     (self.game.current_scene, self.game.current_space, self.game.game_state))
                    self.assertEqual(fixture.dialogue.current_index, self.f.dialogue.current_index)
                    self.assertEqual(restore_player.rect.center, player.rect.center)
            flow.prepare_developer_fixture(self.dev, "chapter3_end_b")
            self.game.current_scene = B_PENDING
            save_manager.save_game(self.game, 1)
            self.assertTrue(save_manager.load_game(self.game, 1))
            self.assertTrue(self.story.chapter4.restore(None))
            self.assertEqual(self.game.current_scene, B_INTRO)

    def test_normal_ending_archive_only_written_from_formal_completion(self):
        tmp = self.temp_saves()
        with patch.object(save_manager, "SAVE_DIR", tmp):
            path = tmp / "endings.json"
            endings = EndingManager(path)
            env = {"game": self.game, "story_manager": self.story, "interaction_controller": self.f.interaction,
                   "SPACE": SPACE, "gm_trial_mode": True, "ending_manager": endings}
            finish = flow.home_function("finish_dialogue_and_open_ready_puzzle", env)
            self.dev.apply_preset("chapter4_b_end")
            finish()
            self.assertFalse(path.exists())
            self.dev.apply_preset("chapter4_b_end")
            env["gm_trial_mode"] = False
            self.game.chapter3_trial = False
            self.assertFalse(path.exists())
            advance = flow.home_function("advance_current_dialogue", {
                "game": self.game,
                "dialogue_controller": self.f.dialogue,
                "interaction_controller": self.f.interaction,
                "finish_dialogue_and_open_ready_puzzle": finish,
            })
            skip = flow.home_function("skip_current_dialogue", {
                "dialogue_controller": self.f.dialogue,
                "finish_dialogue_and_open_ready_puzzle": finish,
            })
            skip()
            self.assertEqual(self.f.dialogue.current_index, 0)
            for _ in range(2 * len(self.f.dialogue.lines) - 1):
                advance()
                self.assertFalse(path.exists())
                self.assertEqual(self.game.chapter, 3)
            advance()
            self.assertEqual(EndingManager(path).unlocked(), {"first_day"})
            save_manager.save_game(GameManager(), 1)
            self.game.reset_game()
            self.assertTrue(save_manager.load_game(self.game, 1))
            save_manager.delete_save(1)
            self.assertEqual(EndingManager(path).unlocked(), {"first_day"})
