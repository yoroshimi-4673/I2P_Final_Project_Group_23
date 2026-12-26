import pygame
from unittest import TestCase
from unittest.mock import patch

from controllers.developer_controller import DeveloperController
from managers import save_manager as saves
from managers.game_manager import GameManager, ANCHOR_FRAGMENT_TARGETS
from mechanisms.chapter4.echo_branch import PICKUPS
from test import test_chapter2_flow as flow
from ui.game_ui import MEMORY_SCENE_ROOMS


class FinalPolish02(TestCase):
    @classmethod
    def setUpClass(cls):
        flow.Chapter2FlowTests.setUpClass()
        cls.addClassCleanup(flow.Chapter2FlowTests.tearDownClass)

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.setUp()
        self.g = self.f.game
        self.ui = self.f.game_ui
        self.dev = DeveloperController(self.g, self.f.story, self.f.interaction, enabled=True)
        self.screen = pygame.Surface((800, 600))

    def test_static_projections_and_actors(self):
        layout = self.f.layout
        for room in ("T0", "T3", "T7"):
            scene = next(k for k, v in MEMORY_SCENE_ROOMS.items() if v == room)
            frames = []
            for opened in (False, True):
                self.g.chapter2_time.curtains[room] = opened
                self.g.chapter2_time.planted = opened
                self.ui.draw_memory_scene(self.screen, self.g, scene)
                frames.append(pygame.image.tostring(self.screen, "RGB"))
            self.assertEqual(frames[0], frames[1], room)
            projection = layout["memory_projections"][room]
            actor = projection["daughter"]
            expected = {"T0": (380, 196), "T3": (346, 130), "T7": (121, 272)}
            self.assertEqual((actor["x"], actor["y"]), expected[room])
            self.assertEqual(actor["sprite_sheet"]["column"], 2)
            self.assertNotIn(room.lower() + "_pot", projection["objects"])
            self.assertNotIn("t3_time_capsule", projection["objects"])
            echo = {"T3": "E2_PAST", "T0": "E2_NOW", "T7": "E2_FUTURE"}[room]
            self.assertEqual(layout["spaces"][echo]["background"]["asset"], projection["background"])
        ward = layout["spaces"]["C4_WARD"]
        child = ward["decorations"]["li_nian"]
        self.assertEqual(child["sprite_sheet"]["column"], 0)
        self.assertEqual(self.ui.scale_rect(self.screen, child), pygame.Rect(62, 115, 150, 156))
        book = self.ui.scale_rect(self.screen, ward["objects"]["b_book"])
        self.assertEqual((book.center, book.size), ((237, 179), (49, 35)))
        self.assertFalse(child.get("solid"))
        self.assertNotIn("li_nian", ward["objects"])

    def test_door_priority(self):
        bg = self.f.layout["spaces"]["D3"]["background"]
        for preset, expected in (("initial", bg["asset"]), ("ready", bg["variants"]["d_power_ready"])):
            self.assertTrue(self.dev.apply_preset("chapter3_d3_" + preset, gm=True))
            self.assertEqual(self.ui.get_space_background_asset(self.g, bg), expected)
        self.g.complete_event("d_white_door_opened")
        asset = self.ui.get_space_background_asset(self.g, bg)
        self.assertTrue(asset.endswith("/開門.png"))
        self.assertIsNotNone(self.ui.load_image(asset))

    def test_expiry_and_legacy_placements(self):
        g = self.g
        keep = ["t0_nailong_plush", "ch2_basketball_genius", "d67_medal"]
        g.inventory = ["photo_1", "fragment_1", "watering_can", *keep]
        g.prepare_inventory(2)
        self.assertEqual(g.inventory, ["photo_1", "watering_can", *keep])
        for item, slot in ANCHOR_FRAGMENT_TARGETS.items():
            g.add_item(item)
            self.assertFalse(g.place_fragment(item, "wrong"))
            self.assertTrue(g.place_fragment(item, slot))
            self.assertNotIn(item, g.inventory)
            self.assertFalse(g.add_item(item))
        old = dict(current_space="T0", scene13_anchor_slots=g.scene13_anchor_slots,
                   inventory=[*g.inventory, *ANCHOR_FRAGMENT_TARGETS, "d_palm"])
        with patch.object(saves, "_read_slot", return_value=old):
            restored = GameManager()
            self.assertTrue(saves.load_game(restored, 1))
        self.assertTrue(restored.anchor_fragments_are_placed())
        self.assertTrue(restored.has_event("palm_evidence"))
        self.assertNotIn("d_palm", restored.discovered_items)
        self.assertEqual(restored.inventory, g.inventory)
        restored.prepare_inventory(3)
        self.assertEqual(restored.inventory, ["photo_1", *keep])
        restored.prepare_inventory(4)
        self.assertEqual(restored.inventory, keep)
        self.assertTrue(set(ANCHOR_FRAGMENT_TARGETS).issubset(restored.discovered_items))
        with self.assertRaises(ValueError):
            saves._check_slots({"scene13_anchor_slots": {"past": "future_fragment"}})

    def test_echo_hitboxes(self):
        self.assertTrue(self.dev.apply_preset("chapter4_echo_hall2", gm=True))
        manager = flow.MapManager(self.f.layout, self.ui, self.g)
        echo = self.f.story.chapter4.echo
        for key, step in PICKUPS.items():
            room = next(r for r, config in self.f.layout["spaces"].items() if key in config.get("objects", {}))
            self.g.echo_branch.progress = step - 1
            echo.show_room(room)
            self.assertIn(key, manager.get_object_rects(room, self.screen))
            self.assertTrue(echo.available(key))
            self.g.echo_branch.progress = step
            self.assertFalse(echo.available(key))
            self.assertNotIn(key, manager.get_object_rects(room, self.screen))
            self.assertNotIn(key, self.ui.draw_space(self.screen, self.g, (-1, -1)))
