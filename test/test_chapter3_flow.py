import unittest
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DEV_PRESETS, DeveloperController
from controllers.frame_sequence import BRIDGE_BACKGROUND, make_bridge_sequence
from controllers.navigation_controller import NavigationController
from controllers.save_controller import SaveController
from game_states import CHOICE, DIALOGUE, SPACE, SUCCESS
from managers import save_manager
from managers.game_manager import GameManager
from managers.interaction_target_manager import InteractionTargetManager
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from player import Player
from test import test_chapter2_flow as flow

pygame = flow.pygame


class Chapter3FlowTests(unittest.TestCase):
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
        self.game = self.f.game

    def test_scene14_chapter_end_bridge_split_and_free_exploration(self):
        f = self.f
        self.game.complete_event("photo_back_seen")
        self.game.add_item("photo_1")
        self.game.learn_knowledge("old_clue")
        self.game.solve_puzzle("chapter1_password")
        f.story.start_scene_14()
        f.finish()
        self.assertEqual((self.game.current_scene, self.game.game_state), ("scene_15", DIALOGUE))
        self.assertEqual(set(f.game_ui.draw_chapter2_end(self.screen, (-1, -1))),
                         {"continue", "save", "menu", "settings"})
        self.assertTrue(self.game.has_event("chapter_2_completed"))
        self.assertFalse(f.story.start_chapter3())
        self.assertEqual((f.dialogue.dialogue_id, self.game.collapse.remaining), ("scene_15", 37))
        self.assertEqual(len(f.dialogue.lines), 7)
        f.finish()
        self.assertEqual((f.dialogue.dialogue_id, self.game.current_space), ("scene_16", "D1"))
        self.assertEqual(self.game.inventory.count("d_palm"), 0)
        f.finish()
        f.finish()
        self.assertEqual((self.game.game_state, self.game.current_space, self.game.chapter), (SPACE, "D1", 2))
        self.assertEqual(self.game.collapse.remaining, 36)
        self.assertTrue(self.game.has_event("photo_back_seen"))
        self.assertTrue(self.game.has_item("photo_1"))
        self.assertTrue(self.game.has_discovered_item("photo_1"))
        self.assertTrue(self.game.has_knowledge("old_clue"))
        self.assertTrue(self.game.is_puzzle_solved("chapter1_password"))
        self.assertFalse(self.game.has_item("d_handle"))
        self.assertFalse(self.game.has_event("d_power_ready"))

    def test_bridge_frames_update_to_final_and_load_with_alpha(self):
        sequence = make_bridge_sequence()
        self.assertTrue(sequence.frame.endswith("001.png"))
        sequence.update(.11)
        self.assertTrue(sequence.frame.endswith("002.png"))
        sequence.update(1)
        final = sequence.frame
        self.assertTrue(final.endswith("011.png"))
        sequence.update(10)
        self.assertEqual(final, sequence.frame)
        self.assertIsNotNone(self.f.game_ui.load_image(BRIDGE_BACKGROUND))
        for frame in sequence.frames:
            self.assertEqual(self.f.game_ui.load_image(frame).get_size(), (935, 534))

    def test_d1_movement_can_reach_every_interaction(self):
        f = self.f
        f.story.start_scene_16()
        f.finish()
        viewport = f.game_ui.get_space_viewport_surface(self.screen)
        maps = MapManager(f.layout, f.game_ui, self.game)
        data = maps.build_space_runtime_data("D1", viewport)
        self.assertEqual(set(data["object_rects"]), {"d_sink", "d_ventilator", "d1_cabinet", "d1_bed"})
        for object_id, rect in data["object_rects"].items():
            with self.subTest(object_id=object_id):
                player = Player(0, 0)
                maps.place_player(player, "D1", viewport)
                self.assertEqual(player.direction, 2)
                targets = InteractionTargetManager(f.layout, f.game_ui, self.game)
                ui_controller = Mock()
                nav = NavigationController(PathfindingManager(f.game_ui), player, self.game, targets, ui_controller)
                obstacles = list(data["collision_rects"].values())
                polygon = data["walkable_polygon"]
                regions = data["interaction_rects"]
                self.assertTrue(player.is_footprint_walkable(player.rect.center, obstacles, polygon))
                nav.navigate_to_click(rect.center, viewport, obstacles, polygon, data["object_rects"], regions)
                for _ in range(200):
                    if ui_controller.open_object.called:
                        break
                    nav.update_player(.02, set(), obstacles, polygon, viewport, data["object_rects"], regions)
                ui_controller.open_object.assert_called_once_with(object_id)

    def test_d1_panels_and_two_way_rifts(self):
        f = self.f
        f.story.start_scene_16()
        f.finish()
        for key, text in (("d_sink", "水龍頭少了一個把手。水管通往 D2。"),
                          ("d_ventilator", "呼吸器的螢幕全黑，貼紙寫著「需供電」。")):
            f.interaction.open_object(key)
            self.assertEqual(f.ui.result["description"], text)
            self.assertIn("back", f.ui.draw(self.screen, (-1, -1)))
            f.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
            self.assertFalse(f.ui.is_open())
        for key, target, reverse in (("d1_cabinet", "D2", "d2_cabinet"), ("d1_bed", "D3", "d3_door_rift")):
            f.interaction.open_object(key)
            self.assertEqual(f.ui.result["target_space"], target)
            self.assertEqual(f.ui.result["status"], "rift_available")
            buttons = f.ui.draw(self.screen, (-1, -1))
            f.interaction.handle_click(buttons, buttons["enter"].center)
            self.assertEqual(self.game.current_space, target)
            self.assertEqual(f.interaction.pending_entry_rift, key)

            f.interaction.open_object(reverse)
            buttons = f.ui.draw(self.screen, (-1, -1))
            f.interaction.handle_click(buttons, buttons["enter"].center)
            self.assertEqual(self.game.current_space, "D1")
            self.assertEqual(f.interaction.pending_entry_rift, reverse)
        self.assertNotIn("d_palm", f.ui.objects)

    def test_countdown_is_d1_only_and_expiration_is_one_shot(self):
        f = self.f
        f.story.start_scene_16()
        with patch.object(f.game_ui, "draw_shared_ui_asset", wraps=f.game_ui.draw_shared_ui_asset) as draw:
            f.game_ui.draw_space_hud(self.screen, self.game)
            self.assertIn("icons.time", [call.args[1] for call in draw.call_args_list])
            draw.reset_mock()
            self.game.enter_space("T0")
            f.game_ui.draw_space_hud(self.screen, self.game)
            self.assertNotIn("icons.time", [call.args[1] for call in draw.call_args_list])
        clock = self.game.collapse
        self.assertFalse(clock.update(50))
        self.assertEqual(clock.remaining, 36)
        clock.paused = False
        self.assertTrue(clock.update(36))
        self.assertFalse(clock.update(1))

    def test_gm_presets_and_chapter_end_autosave_guard(self):
        f = self.f
        dev = DeveloperController(self.game, f.story, f.interaction, enabled=True)
        dev.open()
        dev.handle_navigation("left")
        self.assertEqual(dev.category, "Chapter 4 Final")
        dev.handle_navigation("left")
        self.assertEqual(dev.category, "Chapter 4 Echo")
        dev.handle_navigation("left")
        self.assertEqual(dev.category, "Chapter 4 C")
        dev.handle_navigation("left")
        self.assertEqual(dev.category, "Chapter 4 B")
        dev.handle_navigation("left")
        self.assertEqual(dev.category, "Chapter 4")
        dev.handle_navigation("left")
        self.assertEqual(dev.category, "Chapter 3")
        dev.enabled = False
        for key, _ in DEV_PRESETS["Chapter 3"]:
            self.assertTrue(dev.apply_preset(key, gm=True))
            chapter_ended = key in ("chapter3_end_a", "chapter3_end_b", "chapter3_end_c")
            self.assertEqual(self.game.chapter, 3 if chapter_ended else 2)
            self.assertTrue(self.game.has_event("anchor_verified"))
            self.assertEqual(self.game.has_event("chapter_3_completed"), chapter_ended)
            self.assertFalse(any(event.endswith("_unlocked") and event.startswith("ending_")
                                 for event in self.game.story_events))
        self.assertNotIn("save", f.game_ui.draw_chapter2_end(self.screen, (-1, -1), allow_save=False))
        saves = Mock()
        state = {"game": self.game, "story_manager": f.story, "interaction_controller": f.interaction,
                 "SPACE": SPACE, "gm_trial_mode": True, "save_controller": saves, "screen": self.screen}
        finish = flow.home_function("finish_dialogue_and_open_ready_puzzle", state)
        f.story.start_scene_14()
        finish()
        saves.autosave_active_slot.assert_not_called()
        state["gm_trial_mode"] = False
        f.story.start_scene_14()
        finish()
        finish()
        saves.autosave_active_slot.assert_called_once_with((800, 600))

    def test_restore_bridge_restarts_instead_of_loading_a_partial_cutscene(self):
        f = self.f
        state = {
            "game": self.game, "game_ui": f.game_ui, "story_manager": f.story,
            "dialogue_controller": f.dialogue, "reset_gameplay_ui": Mock(),
            "screen": self.screen, "DIALOGUE": DIALOGUE, "SPACE": SPACE, "CHOICE": CHOICE,
            "scale_player_for_window": Mock(), "UI_GAME": "game",
        }
        f.story.start_scene_14()
        f.story.finish_chapter2()
        f.story.start_chapter3()
        restore = flow.home_function("restore_loaded_session", state)
        restore({"has_player_position": False, "dialogue": {
            "id": "scene_15", "index": 5, "visible_characters": 99,
        }})
        self.assertEqual((f.dialogue.dialogue_id, f.dialogue.current_index), ("scene_15", 0))
        self.assertEqual(f.story.dialogue_after_action, "start_scene_16")

    def test_chapter_end_and_d1_save_round_trip(self):
        f = self.f
        root = Path(gettempdir()) / f"i2p-chapter3-test-{uuid4().hex}"
        root.mkdir()
        self.addCleanup(root.rmdir)
        self.enterContext(patch.object(save_manager, "SAVE_DIR", root))
        self.enterContext(patch.object(save_manager, "LEGACY_SAVE_PATH", root / "legacy.json"))
        self.addCleanup((root / "slot_1.json").unlink, missing_ok=True)
        self.addCleanup((root / "slot_2.json").unlink, missing_ok=True)
        controller = SaveController(game=self.game, dialogue_controller=f.dialogue, story_manager=f.story)
        save_manager.save_game(self.game, 2)
        unrelated = (root / "slot_2.json").read_bytes()
        controller.settings = Mock(autosave_enabled=True)
        f.story.start_scene_14()
        f.story.finish_chapter2()
        self.assertFalse(controller.autosave_active_slot((800, 600)))
        controller.active_save_slot = 1
        controller.settings.autosave_enabled = False
        f.story.start_scene_14()
        f.story.finish_chapter2()
        self.assertFalse(controller.autosave_active_slot((800, 600)))
        self.assertFalse(save_manager.get_save_path(1).exists())
        controller.settings.autosave_enabled = True
        f.story.start_scene_14()
        f.story.finish_chapter2()
        self.assertTrue(controller.autosave_active_slot((800, 600)))
        self.assertEqual((root / "slot_2.json").read_bytes(), unrelated)
        restored = GameManager()
        self.assertTrue(save_manager.load_game(restored, 1))
        self.assertEqual((restored.current_scene, restored.game_state), ("chapter_2_end", SUCCESS))
        f.story.start_chapter3()
        f.finish()
        f.finish()
        player = Player(225, 260)
        player.direction = 3
        save_manager.save_game(self.game, 1, player, session={"player_viewport_size": [524, 393]})
        session = {}
        clone = Player(0, 0)
        self.assertTrue(save_manager.load_game(restored, 1, clone, restored_session=session))
        self.assertEqual((restored.current_space, restored.chapter, restored.collapse.remaining), ("D1", 2, 36))
        self.assertTrue(restored.collapse.paused)
        self.assertTrue(restored.has_event("palm_evidence"))
        self.assertFalse(restored.has_item("d_palm"))
        self.assertEqual((clone.rect, clone.direction), (player.rect, 3))
        self.assertEqual(session["player_viewport_size"], [524, 393])
