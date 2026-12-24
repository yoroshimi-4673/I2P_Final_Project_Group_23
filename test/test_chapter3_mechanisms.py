import unittest
from dataclasses import asdict
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DEV_PRESETS, DeveloperController
from controllers.navigation_controller import NavigationController
from managers import save_manager
from mechanisms.chapter3.chapter3_mechanisms import ROOMS
from managers.game_manager import GameManager
from managers.interaction_target_manager import InteractionTargetManager
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from player import Player
from test import test_chapter2_flow as flow

pygame = flow.pygame


class Chapter3MechanismTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()
        pygame.display.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.screen = self.screen
        self.f.setUp()
        self.f.story.start_scene_16()
        self.f.finish()
        self.game = self.f.game
        self.state = self.game.chapter3_mechanisms
        self.maps = MapManager(self.f.layout, self.f.game_ui, self.game)
        self.viewport = self.f.game_ui.get_space_viewport_surface(self.screen)

    def operate(self, room, object_id, label, expected=True):
        self.game.enter_space(room)
        self.assertEqual(self.state.operate(self.game, object_id, label), expected)

    def background(self, room):
        self.game.enter_space(room)
        config = self.f.layout["spaces"][room]["background"]
        asset = self.f.game_ui.get_space_background_asset(self.game, config)
        self.assertIsNotNone(self.f.game_ui.load_image(asset))
        return Path(asset).stem

    def test_directed_rifts_map_to_valid_spawn_centers_and_keep_shared_state(self):
        destinations = {
            "D1": {"d1_cabinet": "D2", "d1_bed": "D3"},
            "D2": {"d2_cabinet": "D1", "d2_pipe": "D3"},
            "D3": {"d3_door_rift": "D1", "d3_valve_rift": "D2"},
        }
        for source, routes in destinations.items():
            for rift, room in routes.items():
                with self.subTest(rift=rift):
                    self.game.enter_space(source)
                    self.f.interaction.open_object(rift)
                    buttons = self.f.ui.draw(self.screen, (-1, -1))
                    self.f.interaction.handle_click(buttons, buttons["enter"].center)
                    self.assertEqual(self.game.current_space, room)
                    self.assertIs(self.game.chapter3_mechanisms, self.state)
                    self.assertEqual(self.game.collapse.remaining, 36)
                    player = Player(0, 0)
                    self.assertTrue(self.maps.place_player(player, room, self.viewport, rift))
                    spawn = self.f.layout["spaces"][room]["entry_spawns"][rift]
                    self.assertEqual(player.direction, spawn["direction"])
                    self.assertEqual(player.rect.center,
                                     self.f.game_ui.base_to_viewport(spawn["center"], self.viewport))
                    runtime = self.maps.build_space_runtime_data(room, self.viewport)
                    self.assertTrue(player.is_footprint_walkable(
                        player.rect.center, list(runtime["collision_rects"].values()), runtime["walkable_polygon"],
                    ))

    def test_all_room_objects_can_be_reached_by_click_from_every_spawn(self):
        for size in ((640, 480), (800, 600), (1200, 900), (1600, 1200)):
            viewport = self.f.game_ui.get_space_viewport_surface(pygame.Surface(size))
            for room in sorted(ROOMS):
                self.game.enter_space(room)
                runtime = self.maps.build_space_runtime_data(room, viewport)
                obstacles = list(runtime["collision_rects"].values())
                targets = InteractionTargetManager(self.f.layout, self.f.game_ui, self.game)
                polygon = runtime["walkable_polygon"]
                rects = runtime["object_rects"]
                regions = runtime["interaction_rects"]
                for entry in (None, *self.f.layout["spaces"][room]["entry_spawns"]):
                    for object_id, rect in rects.items():
                        with self.subTest(size=size, room=room, entry=entry, object_id=object_id):
                            player = Player(0, 0, speed=450)
                            self.maps.place_player(player, room, viewport, entry)
                            ui = Mock()
                            nav = NavigationController(PathfindingManager(self.f.game_ui), player, self.game, targets, ui)
                            nav.navigate_to_click(rect.center, viewport, obstacles, polygon, rects, regions)
                            for _ in range(180):
                                if ui.open_object.called:
                                    break
                                nav.update_player(.02, set(), obstacles, polygon, viewport, rects, regions)
                            ui.open_object.assert_called_once_with(object_id)

    def test_full_mechanism_sequence_and_all_backgrounds(self):
        self.assertEqual(self.background("D1"), "D1_病房")
        self.assertEqual(self.background("D2"), "D2_機房")
        self.assertEqual(self.background("D3"), "D3_走廊")
        self.operate("D2", "d_tank", "拾取金屬把手", False)
        self.operate("D1", "d_sink", "裝上把手", False)
        self.operate("D1", "d_sink", "打開水龍頭", False)
        self.operate("D3", "d_white_door", "開啟白門", False)

        self.operate("D3", "d_valve", "打開排水輪")
        self.assertEqual(self.background("D2"), "D2_機房_排空")
        self.operate("D3", "d_valve", "關閉排水輪")
        self.assertTrue(self.state.tank_drained)
        self.operate("D2", "d_tank", "拾取金屬把手")
        self.assertEqual(self.background("D2"), "D2_機房_排空取走把手")
        self.operate("D2", "d_tank", "拾取金屬把手", False)
        self.operate("D1", "d_sink", "裝上把手")
        self.assertFalse(self.game.has_item("d_handle"))
        self.assertTrue(self.game.has_discovered_item("d_handle"))
        self.operate("D1", "d_sink", "裝上把手", False)
        self.operate("D3", "d_valve", "打開排水輪")
        self.operate("D1", "d_sink", "打開水龍頭")
        self.assertFalse(self.state.powered)
        self.operate("D3", "d_valve", "關閉排水輪")
        self.assertTrue(self.state.powered)
        self.assertFalse(self.state.tank_drained)
        self.assertEqual(self.game.collapse.remaining, 15)
        self.assertEqual(self.background("D1"), "D1_病房_通電")
        self.assertEqual(self.background("D2"), "D2_機房_空水槽通電")
        self.assertEqual(self.background("D3"), "D3_走廊_通電")
        self.assertIn("85", self.state.view(self.game, "d_ventilator")[0])
        self.assertFalse(self.game.has_event("d_white_door_opened"))
        self.game.collapse.remaining = 11
        self.operate("D1", "d_sink", "關閉水龍頭")
        self.assertEqual(self.background("D1"), "D1_病房")
        self.assertEqual(self.background("D2"), "D2_機房")
        self.assertEqual(self.background("D3"), "D3_走廊")
        self.operate("D3", "d_white_door", "開啟白門", False)
        self.operate("D1", "d_sink", "打開水龍頭")
        self.assertEqual(self.game.collapse.remaining, 11)
        self.operate("D3", "d_white_door", "開啟白門")
        self.assertTrue(self.game.has_event("d_white_door_opened"))
        self.assertTrue(self.game.collapse.paused)
        self.assertEqual(self.game.current_scene, "chapter_3_front_room_pending")
        self.operate("D3", "d_white_door", "開啟白門", False)

    def test_hint_follows_cumulative_exploration_and_countdown_is_one_shot(self):
        self.state.update_exploration(self.game, 30)
        self.assertFalse(self.game.has_event("d_tank_hint"))
        self.game.enter_space("D2")
        self.state.update_exploration(self.game, .01)
        self.assertTrue(self.game.has_event("d_tank_hint"))
        self.state.update_exploration(self.game, 31)
        self.assertEqual(self.game.story_events.count("d_tank_hint"), 1)
        self.assertFalse(self.game.collapse.update(100))
        self.game.collapse.paused = False
        self.assertTrue(self.game.collapse.update(36))
        self.assertFalse(self.game.collapse.update(100))

    def test_mechanism_panels_dispatch_and_refresh_actions(self):
        self.game.enter_space("D3")
        self.f.interaction.open_object("d_valve")
        for expected in (True, False, True):
            controls = self.f.ui.draw(self.screen, (-1, -1))
            self.f.interaction.handle_click(controls, controls["operate"].center)
            self.assertEqual(self.state.drain_open, expected)
        self.game.enter_space("D2")
        self.f.interaction.open_object("d_tank")
        controls = self.f.ui.draw(self.screen, (-1, -1))
        self.f.interaction.handle_click(controls, controls["operate"].center)
        self.assertTrue(self.game.has_item("d_handle"))
        self.assertEqual(self.f.ui.current_object_id, "d_handle")

    def test_gm_checkpoints_and_controls_fit_at_minimum_size(self):
        developer = DeveloperController(self.game, self.f.story, self.f.interaction, enabled=False)
        expectations = {
            "d2_initial": ("D2", False, False, False, False, False),
            "d2_drained": ("D2", True, True, False, False, False),
            "d2_handle": ("D2", True, True, True, False, False),
            "d1_installed": ("D1", True, True, False, True, False),
            "before_power": ("D1", False, True, False, True, False),
            "powered": ("D1", False, False, False, True, True),
            "d3_ready": ("D3", False, False, False, True, True),
            "d3_open": ("D3", False, False, False, True, True),
        }
        buttons = self.f.game_ui.draw_gm_skip_screen(pygame.Surface((640, 480)), (-1, -1), selected_chapter=3)
        self.assertEqual(len(buttons["stages"]), len(DEV_PRESETS["Chapter 3"]))
        for rect, _ in buttons["stages"]:
            self.assertLessEqual(rect.bottom, buttons["back"].top)
        for key, expected in expectations.items():
            flow.prepare_developer_fixture(developer, "chapter3_" + key)
            state = self.game.chapter3_mechanisms
            self.assertEqual((self.game.current_space, state.drain_open, state.tank_drained,
                              self.game.has_item("d_handle"), self.game.has_event("d_handle_installed"),
                              state.powered), expected)
            self.assertEqual(self.game.has_event("d_white_door_opened"), key == "d3_open")
            self.assertEqual(self.game.chapter, 2)

    def test_gm_and_f8_share_eight_public_chapter_three_nodes(self):
        from ui.developer_ui import DeveloperUI
        from ui.dialogue_ui import ChoiceController

        self.f.story.choice_controller = ChoiceController()
        developer = DeveloperController(self.game, self.f.story, self.f.interaction, enabled=True)
        developer.open()
        developer.select_category("Chapter 3")
        expected = ["chapter3_bridge", "chapter3_d1_free", "chapter3_d2_initial",
                    "chapter3_d3_initial", "chapter3_choices", "chapter3_c", "chapter3_count_start",
                    "chapter3_final_choice", "chapter3_d3_ready"]
        screen = pygame.Surface((640, 480))
        gm = self.f.game_ui.draw_gm_skip_screen(screen, (-1, -1), selected_chapter=3)
        f8 = DeveloperUI(self.f.game_ui).draw(screen, (-1, -1), developer, self.game, False)
        self.assertEqual([key for _, key in gm["stages"]], expected)
        self.assertEqual([key for key in f8 if key.startswith("chapter3_")], expected)
        self.assertIsNone(developer.handle_click("chapter3_d3_open"))
        self.assertFalse(developer.apply_preset("chapter3_d3_open", gm=True))
        for key, room in zip(expected[1:4], ("D1", "D2", "D3")):
            self.assertTrue(developer.apply_preset(key, gm=True))
            self.assertEqual(self.game.current_space, room)
            for field in ("drain_open", "tank_drained", "tap_open", "powered"):
                self.assertFalse(getattr(self.game.chapter3_mechanisms, field))
            self.assertFalse(self.game.has_item("d_handle"))
        self.assertTrue(developer.apply_preset("chapter3_choices"))
        self.assertEqual(self.game.current_scene, "scene_18_choice")
        self.assertEqual(len(self.f.story.choice_controller.options), 3)
        self.assertTrue(developer.apply_preset("chapter3_d3_ready"))
        self.assertTrue(self.game.chapter3_mechanisms.powered)
        self.assertFalse(self.game.has_event("d_white_door_opened"))

    def test_old_d1_and_new_mechanism_save_round_trip(self):
        temp = Path(gettempdir()) / f"i2p-mechanism-{uuid4().hex}"
        temp.mkdir()
        self.addCleanup(temp.rmdir)
        self.enterContext(patch.object(save_manager, "SAVE_DIR", temp))
        self.enterContext(patch.object(save_manager, "LEGACY_SAVE_PATH", temp / "legacy.json"))
        self.addCleanup((temp / "slot_1.json").unlink, missing_ok=True)
        self.addCleanup((temp / "slot_2.json").unlink, missing_ok=True)
        with patch.object(save_manager, "_read_slot", return_value={
            "game_state": self.game.game_state, "current_space": "D1",
            "inventory": ["d_palm"], "story_events": ["chapter_2_completed"],
            "collapse": {"remaining": 36, "paused": True},
        }):
            old = GameManager()
            self.assertTrue(save_manager.load_game(old, 1))
            self.assertTrue(old.has_event("palm_evidence"))
            self.assertFalse(old.has_item("d_palm"))
            self.assertFalse(old.chapter3_mechanisms.powered)
            self.assertEqual(old.collapse.remaining, 36)
        dev = DeveloperController(self.game, self.f.story, self.f.interaction, enabled=True)
        flow.prepare_developer_fixture(dev, "chapter3_d3_open")
        self.game.chapter3_mechanisms.explore_seconds = 42.5
        player = Player(120, 240)
        player.direction = 2
        save_manager.save_game(self.game, 2, player, session={"player_viewport_size": [524, 393]})
        clone = GameManager()
        restored = Player(0, 0)
        session = {}
        self.assertTrue(save_manager.load_game(clone, 2, restored, restored_session=session))
        self.assertEqual(asdict(clone.chapter3_mechanisms), asdict(self.game.chapter3_mechanisms))
        self.assertEqual(clone.current_space, "D3")
        self.assertEqual(restored.rect, player.rect)
        self.assertEqual(restored.direction, 2)
        self.assertEqual(session["player_viewport_size"], [524, 393])
        self.assertEqual(clone.collapse.remaining, 15)
        self.assertTrue(clone.collapse.paused)
        self.assertTrue(clone.has_event("d_first_power"))
        self.assertTrue(clone.has_event("d_white_door_opened"))
