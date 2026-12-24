"""T-3 搜尋、容器子道具、固定 NPC 與既有狀態持久化。"""
import copy
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame

import test_chapter2_flow as flow
from game_states import SPACE
from managers.game_manager import GameManager
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from managers.interaction_target_manager import InteractionTargetManager
from player import Player
import managers.save_manager as save_manager


class T3RoomTests(unittest.TestCase):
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
        self.f.game.enter_space("T3")
        self.f.game.current_scene = "scene_12_t3"

    def finish_reaction(self):
        self.f.expect_dialogue("scene_12_wrong_search")
        self.assertFalse(self.f.ui.is_open())
        count = self.f.dialogue.start.call_count
        self.f.finish()
        self.f.interaction.finish_interaction_sequence()
        self.assertEqual(self.f.dialogue.start.call_count, count)
        self.assertEqual(self.f.game.game_state, SPACE)
        self.assertFalse(self.f.ui.is_open())

    def search(self, object_id):
        self.f.open(object_id)
        self.assertEqual(self.f.game.game_state, SPACE)
        if object_id == "t3_desk" and not self.f.game.has_discovered_item("t3_knife"):
            self.f.click("t3_knife")
            self.assertEqual(self.f.ui.mode, "item_notification")
            self.f.click("ok")
        seen = self.f.game.has_event("scene_12_wrong_search_seen")
        count = self.f.dialogue.start.call_count
        self.f.click("back" if object_id == "t3_wardrobe" else "close")
        if seen:
            self.assertEqual(self.f.dialogue.start.call_count, count)
            self.assertEqual(self.f.game.game_state, SPACE)
            self.assertFalse(self.f.ui.is_open())
        else:
            self.finish_reaction()

    def test_bed_and_wardrobe_open_ui_before_reaction(self):
        for object_id, mode in (("t3_bed", "container"), ("t3_wardrobe", "inspectable")):
            with self.subTest(object_id=object_id):
                self.setUp()  # Each object must trigger the first reaction on its own.
                before = self.f.dialogue.start.call_count
                self.f.open(object_id)
                self.assertEqual(self.f.ui.mode, mode)
                self.assertEqual(self.f.game.game_state, SPACE)
                self.assertEqual(self.f.dialogue.start.call_count, before)
                if object_id == "t3_bed":
                    self.f.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
                else:
                    self.f.click("back")
                self.assertEqual(self.f.dialogue.start.call_count, before + 1)
                self.assertEqual(
                    self.f.dialogue.start.call_args.args[1],
                    [{"speaker": "旁白", "text": "搜尋了錯誤的位置。"},
                     {"speaker": "旁白", "text": "黎念感到困惑。"}],
                )
                self.finish_reaction()

    def test_desk_notifies_before_reaction_and_never_duplicates_knife(self):
        g = self.f.game
        self.f.open("t3_knife")
        self.assertFalse(g.has_item("t3_knife"))
        self.f.ui.close()
        self.f.open("t3_desk")
        self.assertEqual([child["object_id"] for child in self.f.ui.result["contents"]], ["t3_knife"])
        self.f.click("t3_knife")
        self.assertEqual(self.f.ui.mode, "item_notification")
        self.assertEqual(self.f.ui.notification["item_id"], "t3_knife")
        self.assertEqual(g.game_state, SPACE)
        self.f.dialogue.start.assert_not_called()
        self.assertTrue(g.has_item("t3_knife"))
        self.assertTrue(g.has_discovered_item("t3_knife"))
        self.assertFalse(g.has_event("t3_desk_searched"))
        self.f.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        self.assertEqual(self.f.ui.mode, "item_notification")
        self.f.click("ok")
        self.assertEqual(self.f.ui.mode, "container")
        self.assertEqual(self.f.ui.current_object_id, "t3_desk")
        self.f.dialogue.start.assert_not_called()
        self.f.click("close")
        self.assertTrue(g.has_event("t3_desk_searched"))
        self.finish_reaction()

        self.f.open("t3_desk")
        self.assertEqual(self.f.ui.mode, "container")
        self.assertEqual(self.f.ui.result["contents"], [])
        self.assertEqual(g.game_state, SPACE)
        count = self.f.dialogue.start.call_count
        self.f.click("close")
        self.assertEqual(self.f.dialogue.start.call_count, count)
        self.assertEqual(g.game_state, SPACE)
        self.assertFalse(self.f.ui.is_open())
        self.assertEqual(g.inventory.count("t3_knife"), 1)
        g.remove_item("t3_knife")
        self.f.open("t3_desk")
        self.f.interaction.open_container_child("t3_knife")
        self.assertEqual(self.f.ui.result["contents"], [])
        self.assertFalse(g.has_item("t3_knife"))

    def test_wrong_searches_never_change_attempts_and_window_reveals_box(self):
        self.f.game.puzzle_attempts = {"chapter1_password": 2, "t3_time_capsule": 1}
        before = copy.deepcopy(self.f.game.puzzle_attempts)
        for object_id in ("t3_bed", "t3_desk", "t3_wardrobe"):
            self.search(object_id)
            self.assertEqual(self.f.game.puzzle_attempts, before)
            self.assertTrue(self.f.game.has_event(object_id + "_searched"))
        self.f.open("t3_windowsill")
        self.assertTrue(self.f.game.has_event("t3_time_capsule_found"))
        self.assertTrue(self.f.game.has_event("t3_windowsill_searched"))
        self.assertEqual(self.f.game.puzzle_attempts, before)

    def test_bed_child_carving_needs_knife_capsule_and_knowledge(self):
        self.f.open("t3_bed")
        self.assertEqual(self.f.ui.mode, "container")
        for missing in ("capsule", "knife", "knowledge"):
            with self.subTest(missing=missing):
                self.f.click("t3_bed_board")
                self.assertEqual(self.f.ui.mode, "message")
                self.assertFalse(self.f.game.has_event("t3_0347_carved"))
                self.f.click("ok")
                self.assertEqual(self.f.ui.mode, "container")
                self.assertEqual(self.f.game.game_state, SPACE)
                if missing == "capsule":
                    self.f.game.complete_event("t3_capsule_opened")
                elif missing == "knife":
                    self.f.game.add_item("t3_knife")
                else:
                    self.f.game.learn_knowledge("number_0347")
        self.f.dialogue.start.assert_not_called()
        self.f.click("t3_bed_board")
        self.f.expect_dialogue("scene_12_carving")
        self.assertTrue(self.f.game.has_event("t3_0347_carved"))
        self.assertTrue(self.f.game.has_event("t3_completed"))
        self.assertTrue(self.f.game.has_item("t3_knife"))
        self.f.finish()
        self.assertEqual(self.f.game.game_state, SPACE)
        self.assertFalse(self.f.ui.is_open())

    def test_existing_save_state_retains_search_knife_carving_and_puzzle(self):
        self.search("t3_desk")
        g = self.f.game
        g.learn_knowledge("number_0347")
        g.complete_event("t3_capsule_opened")
        g.solve_puzzle("t3_time_capsule")
        g.add_item("past_fragment")
        self.f.open("t3_bed")
        self.f.click("t3_bed_board")
        self.f.finish()
        self.assertEqual(g.game_state, SPACE)
        with patch("managers.save_manager._write_slot") as write:
            save_manager.save_game(g, 1)
            payload = json.loads(json.dumps(write.call_args.args[1]))
        restored = GameManager()
        with patch("managers.save_manager._read_slot", return_value=payload):
            self.assertTrue(save_manager.load_game(restored, 1))
        self.f.build(restored)
        self.f.open("t3_desk")
        self.assertEqual(self.f.ui.mode, "container")
        self.assertFalse(self.f.ui.result["contents"])
        self.f.click("close")
        self.f.dialogue.start.assert_not_called()
        self.assertEqual(restored.inventory.count("t3_knife"), 1)
        self.assertTrue(restored.has_event("t3_0347_carved"))
        self.assertTrue(restored.is_puzzle_solved("t3_time_capsule"))
        self.assertTrue(restored.has_knowledge("number_0347"))
        self.assertTrue(restored.has_item("past_fragment"))


    def test_world_layout_assets_and_first_npc_frame(self):
        gui = self.f.game_ui
        room = self.f.layout["spaces"]["T3"]
        manager = MapManager(copy.deepcopy(self.f.layout), gui, self.f.game)
        furniture_bodies = {
            "desk_body": (138, 264, 109, 69),
            "safe_body": (300, 236, 69, 50),
            "bed_body": (407, 232, 79, 113),
            "bedside_table_body": (510, 248, 55, 76),
            "wardrobe_body": (604, 204, 95, 132),
        }
        for size in ((800, 600), (640, 480), (1280, 720)):
            surface = pygame.Surface(size)
            runtime = manager.build_space_runtime_data("T3", surface)
            self.assertNotIn("t3_knife", runtime["object_rects"])
            self.assertNotIn("t3_bed_board", runtime["object_rects"])
            self.assertNotIn("young_li_nian", runtime["interaction_rects"])
            self.assertIn("t3_windowsill", runtime["interaction_rects"])
            for space in ("T3", "T0", "T7"):
                with self.subTest(space=space, size=size):
                    expected = {
                        f"{space.lower()}_{suffix}": gui.scale_rect(
                            surface, dict(zip(("x", "y", "width", "height"), coords))
                        )
                        for suffix, coords in furniture_bodies.items()
                    }
                    if space == "T3":
                        target = gui.scale_rect(surface, room["decorations"]["young_li_nian"])
                        ratio = min(target.width / 313, target.height / 280)
                        rect = pygame.Rect(0, 0, round(313 * ratio), round(280 * ratio))
                        rect.center = target.center
                        expected["young_li_nian"] = rect
                    self.assertEqual(manager.get_collision_rects(space, surface), expected)
            self.assertEqual(
                runtime["interaction_rects"]["t3_windowsill"],
                gui.scale_rect(surface, dict(x=360, y=150, width=45, height=47)),
            )
            gui.draw_space(surface, self.f.game, (0, 0))
        npc = room["decorations"]["young_li_nian"]
        self.assertEqual((npc["x"], npc["y"], npc["width"], npc["height"]), (445, 280, 83, 113))
        sheet = gui.load_image(npc["asset"])
        self.assertEqual(sheet.get_size(), (1252, 1120))
        key = ("decoration_frame", npc["asset"], 4, 4, 0, 0)
        frame = gui.image_cache[key]
        self.assertEqual(frame.get_size(), (313, 280))
        expected = sheet.subsurface(pygame.Rect(0, 0, 313, 280))
        self.assertEqual(pygame.image.tobytes(frame, "RGBA"), pygame.image.tobytes(expected, "RGBA"))
        self.assertIs(frame, gui.image_cache[key])
        for obj in room["objects"].values():
            if obj.get("asset"):
                self.assertTrue((flow.ROOT / obj["asset"]).is_file())
        self.assertFalse(gui.draw_decoration(self.screen, {
            "asset": None, "sprite_sheet": {"columns": 4, "rows": 3}
        }, pygame.Rect(0, 0, 55, 75)))
        self.assertFalse(gui.draw_decoration(self.screen, {
            "asset": "missing_npc.png", "sprite_sheet": {"columns": 4, "rows": 3}
        }, pygame.Rect(0, 0, 55, 75)))

    def test_decoration_visibility_controls_both_drawing_and_collision(self):
        f = self.f
        npc = f.layout["spaces"]["T3"]["decorations"]["young_li_nian"]
        npc["visible_after_event"] = "test_nian_visible"
        manager = MapManager(copy.deepcopy(f.layout), f.game_ui, f.game)
        for visible in (False, True, False):
            if visible:
                f.game.complete_event("test_nian_visible")
            elif f.game.has_event("test_nian_visible"):
                f.game.story_events.remove("test_nian_visible")
            with patch.object(f.game_ui, "draw_decoration", wraps=f.game_ui.draw_decoration) as draw:
                f.game_ui.draw_space(self.screen, f.game, (0, 0))
                self.assertEqual(draw.called, visible)
            self.assertEqual("young_li_nian" in manager.get_collision_rects("T3", self.screen), visible)

    def test_nian_blocks_keyboard_and_mouse_path_detours_to_exit(self):
        f = self.f
        manager = MapManager(copy.deepcopy(f.layout), f.game_ui, f.game)
        runtime = manager.build_space_runtime_data("T3", self.screen)
        npc = runtime["collision_rects"]["young_li_nian"]
        walls = [*runtime["collision_rects"].values(), *runtime["collision_polygons"].values()]
        polygon = runtime["walkable_polygon"]
        player = Player(0, 0)
        manager.place_player(player, "T3", self.screen)
        self.assertTrue(player.is_footprint_walkable(player.rect.center, walls, polygon))
        player.rect.center = (395, 324)
        player.position.update(player.rect.topleft)
        for _ in range(60):
            player.update(1 / 60, {pygame.K_d}, walls, 800, 600, polygon)
        self.assertEqual(player.get_collision_rect().right, npc.left)
        planner = PathfindingManager(f.game_ui)
        route = planner.find_path("T3", self.screen, player, (570, 324), walls, polygon)
        self.assertGreater(len(route), 1)
        player.set_path(route)
        for _ in range(300):
            player.update(1 / 60, set(), walls, 800, 600, polygon)
            self.assertFalse(player.get_collision_rect().colliderect(npc))
            if not player.path_points:
                break
        self.assertEqual(player.rect.center, (570, 324))
        for name, region in runtime["interaction_rects"].items():
            with self.subTest(target=name):
                self.assertTrue(planner.find_path("T3", self.screen, player, region.center,
                                                  walls, polygon, region))

    def test_capsule_is_hidden_until_window_interaction(self):
        gui = self.f.game_ui
        g = self.f.game
        manager = MapManager(copy.deepcopy(self.f.layout), gui, self.f.game)
        runtime = manager.build_space_runtime_data("T3", self.screen)
        targets = InteractionTargetManager(self.f.layout, gui, g)
        player = Player(350, 130, width=20, height=20)
        self.assertNotIn("t3_time_capsule", runtime["object_rects"])
        rects = {"t3_time_capsule": gui.scale_rect(self.screen, self.f.layout["spaces"]["T3"]["objects"]["t3_time_capsule"])}
        # 即使呼叫端提供膠囊矩形也必須等解鎖
        self.assertIsNone(targets.get_interaction_target(player, "T3", rects, rects, self.screen))
        self.assertNotIn("t3_time_capsule", gui.draw_space(self.screen, g, (350, 130)))
        self.f.open("t3_windowsill")
        self.assertTrue(g.has_event("t3_time_capsule_found"))
        self.assertIn("t3_time_capsule", gui.draw_space(self.screen, g, (350, 130)))
        self.assertEqual(
            targets.get_interaction_target(player, "T3", rects, rects, self.screen)["id"], "t3_time_capsule"
        )


if __name__ == "__main__":
    unittest.main()
