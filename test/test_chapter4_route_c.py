from pathlib import Path
from tempfile import gettempdir
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DEV_PRESETS, DeveloperController
from controllers.navigation_controller import NavigationController
from controllers.save_controller import SaveController
from game_states import DIALOGUE, SPACE, TIME_LINK
from managers import save_manager
from story.chapter4_story import C_FATHERS, C_INTRO, C_MERGE, C_PENDING, C_TIME_LINK, C_TIME_REPLY
from managers.game_manager import GameManager
from managers.interaction_target_manager import InteractionTargetManager
from mechanisms.chapter4.lab_investigation import INVESTIGATIONS, LAB_SCENE, LAB_SPACE, PALM
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from player import Player
from test import test_chapter2_flow as flow
from ui.developer_ui import DeveloperUI


pygame = flow.pygame


class Chapter4RouteCTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()
        pygame.display.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def fixture(self):
        f = flow.Chapter2FlowTests()
        f.screen = self.screen
        f.setUp()
        return f

    def setUp(self):
        self.f = self.fixture()
        self.game, self.story = self.f.game, self.f.story
        self.dev = DeveloperController(self.game, self.story, self.f.interaction, enabled=True)

    def test_formal_progress_and_palm_preserved(self):
        for route in ("a", "b"):
            flow.prepare_developer_fixture(self.dev, f"chapter3_end_{route}")
            self.assertFalse(self.story.chapter4.start_route_c())
        self.game.reset_game()
        self.game.current_scene, self.game.chapter4_route = "chapter_3_end", "C"
        self.assertFalse(self.story.chapter4.start_route_c())
        flow.prepare_developer_fixture(self.dev, "chapter3_end_c")
        self.game.chapter3_trial = False
        self.game.current_scene = "scene_19_choice"
        self.assertFalse(self.story.chapter4.start_route_c())
        self.game.current_scene = "chapter_3_end"
        self.game.collapse.start(30)
        inventory = list(self.game.inventory)
        events = list(self.game.story_events)
        knowledge = list(self.game.knowledge)
        puzzles = list(self.game.solved_puzzles)
        self.assertNotIn("d_palm", inventory)
        self.assertTrue(self.game.has_event("palm_evidence"))
        self.assertTrue(self.story.chapter3.continue_to_chapter4())
        self.assertTrue(self.game.collapse.paused)
        self.assertIsNone(self.game.counting)
        self.assertEqual((self.game.current_scene, self.game.game_state), (C_INTRO, DIALOGUE))
        endings = Mock()
        finish = flow.home_function("finish_dialogue_and_open_ready_puzzle", {
            "game": self.game, "story_manager": self.story, "interaction_controller": self.f.interaction,
            "gm_trial_mode": False, "ending_manager": endings, "SPACE": SPACE,
        })
        finish()
        self.assertEqual(self.game.current_scene, C_FATHERS)
        self.story.finish_dialogue_action()
        self.assertEqual((self.game.current_scene, self.game.current_space, self.game.game_state),
                         (LAB_SCENE, LAB_SPACE, SPACE))
        self.assertFalse(self.f.interaction.open_object(PALM))
        for key in reversed(INVESTIGATIONS):
            self.assertTrue(self.f.interaction.open_object(key))
            self.assertEqual(self.f.ui.mode, "inspectable")
            self.f.ui.close()
        self.assertTrue(self.f.interaction.open_object(PALM))
        self.assertEqual(self.game.current_scene, C_MERGE)
        self.assertFalse(self.story.chapter4.inspect_lab_object(PALM))
        finish()
        self.assertEqual((self.game.current_scene, self.game.game_state), (C_TIME_LINK, TIME_LINK))
        self.assertEqual(self.game.chapter, 3)
        self.assertEqual(self.game.inventory, [i for i in inventory if i != "photo_1"])
        self.assertEqual(self.game.story_events, events)
        self.assertEqual(self.game.knowledge, knowledge)
        self.assertEqual(self.game.solved_puzzles, puzzles)
        endings.unlock.assert_not_called()

    def test_hotspots_reachable_at_supported_sizes(self):
        ui = self.f.game_ui
        maps = MapManager(self.f.layout, ui, self.game)
        targets = InteractionTargetManager(self.f.layout, ui, self.game)
        player = Player(0, 0)
        nav = NavigationController(PathfindingManager(ui), player, self.game, targets, self.f.interaction)
        for size in ((640, 480), (800, 600), (1200, 900)):
            screen = pygame.Surface(size)
            buttons = ui.draw_chapter2_end(screen, (-1, -1), pending=True, allow_load=True,
                                           pending_title="時間聯動 · 開發中")
            self.assertEqual(set(buttons), {"settings", "save", "load", "menu"})
            self.assertTrue(all(screen.get_rect().contains(rect) for rect in buttons.values()))
            vp = ui.get_space_viewport_surface(screen)
            d = maps.build_space_runtime_data(LAB_SPACE, vp)
            objects, regions = d["object_rects"], d["interaction_rects"]
            obstacles, polygon = list(d["collision_rects"].values()), d["walkable_polygon"]
            for obj in (*INVESTIGATIONS, PALM):
                with self.subTest(size=size, obj=obj):
                    self.dev.apply_preset("chapter4_c_lab")
                    self.assertIsNone(targets.get_available_target(LAB_SPACE, PALM, objects, regions))
                    self.assertNotIn(PALM, ui.draw_space(vp, self.game, (-1, -1)))
                    if obj == PALM:
                        for key in INVESTIGATIONS:
                            self.story.chapter4.inspect_lab_object(key)
                    self.assertTrue(maps.place_player(player, LAB_SPACE, vp))
                    nav.navigate_to_click(objects[obj].center, vp, obstacles, polygon, objects, regions)
                    self.assertEqual(nav.pending_interaction, (LAB_SPACE, obj))
                    for _ in range(600):
                        if nav.pending_interaction is None:
                            break
                        nav.update_player(1 / 60, set(), obstacles, polygon, vp, objects, regions)
                    if obj == PALM:
                        self.assertEqual(self.game.current_scene, C_MERGE)
                    else:
                        self.assertIn(obj, self.game.lab_investigation.seen)
                        self.assertEqual(targets.get_interaction_target(player, LAB_SPACE, objects, regions, vp)["id"], obj)
                        self.assertIn("back", self.f.ui.draw(screen, (-1, -1)))

    def test_gm_and_save_round_trips(self):
        self.dev.select_category("Chapter 4 C")
        self.dev.open()
        keys = [key for key, _ in DEV_PRESETS["Chapter 4 C"]]
        gm = self.f.game_ui.draw_gm_skip_screen(self.screen, (-1, -1), 6)
        f8 = DeveloperUI(self.f.game_ui).draw(self.screen, (-1, -1), self.dev, self.game, False)
        self.assertEqual([key for _, key in gm["stages"]], keys)
        self.assertEqual([key for key in f8 if key.startswith("chapter4_c_")], keys)
        tmp = Path(gettempdir()) / f"i2p-route-c-{uuid4().hex}"
        tmp.mkdir()
        self.addCleanup(tmp.rmdir)
        self.addCleanup((tmp / "slot_1.json").unlink, missing_ok=True)
        with patch.object(save_manager, "SAVE_DIR", tmp):
            player, restored_player = Player(123, 234), Player(0, 0)
            player.direction = 3
            saves = SaveController(game=self.game, player=player, hotbar_controller=None,
                                   dialogue_controller=self.f.dialogue, story_manager=self.story)
            scenes = (C_INTRO, C_FATHERS, LAB_SCENE, LAB_SCENE, LAB_SCENE, C_MERGE,
                      C_TIME_LINK, C_TIME_LINK, C_TIME_LINK, C_TIME_REPLY)
            for key, scene in zip(keys[:len(scenes)], scenes, strict=True):
                with self.subTest(key=key):
                    self.assertTrue(self.dev.apply_preset(key, gm=True))
                    self.assertEqual(self.game.current_scene, scene)
                    self.assertTrue(self.game.chapter3_trial)
                    self.assertTrue(self.game.has_event("chapter_3_completed"))
                    self.assertTrue(self.game.has_event("palm_evidence"))
                    self.assertFalse(self.game.has_item("d_palm"))
                    if self.game.game_state == DIALOGUE:
                        self.f.dialogue.current_index = 1
                    saves._save(1, self.screen.get_size(), (640, 480), screenshot=None)
                    clone, session = GameManager(), {}
                    self.assertTrue(save_manager.load_game(clone, 1, player=restored_player, restored_session=session))
                    f = self.fixture()
                    f.build(clone)
                    self.assertTrue(f.story.chapter4.restore(session.get("dialogue")))
                    self.assertEqual(clone.lab_investigation, self.game.lab_investigation)
                    self.assertEqual(clone.time_link, self.game.time_link)
                    self.assertEqual((clone.current_scene, clone.current_space, clone.game_state),
                                     (scene, self.game.current_space, self.game.game_state))
                    self.assertEqual(f.dialogue.current_index, self.f.dialogue.current_index)
                    self.assertEqual((restored_player.rect.center, restored_player.direction),
                                     (player.rect.center, player.direction))
            flow.prepare_developer_fixture(self.dev, "chapter3_end_c")
            self.game.current_scene = C_PENDING
            save_manager.save_game(self.game, 1)
            self.assertTrue(save_manager.load_game(self.game, 1))
            self.assertIsNone(self.game.lab_investigation)
            self.assertTrue(self.story.chapter4.restore(None))
            self.assertEqual(self.game.current_scene, C_INTRO)
