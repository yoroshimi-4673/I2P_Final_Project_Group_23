"""T+0 衣櫃、共用成就及存檔隔離回歸。"""
import ast
import json
from pathlib import Path
from tempfile import gettempdir
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DeveloperController
from controllers.hotbar_controller import HotbarController
from controllers.navigation_controller import NavigationController
from controllers.save_controller import SaveController
from game_states import SPACE
from managers import save_manager
from managers.game_manager import GameManager
from managers.interaction_manager import collect_item
from managers.interaction_target_manager import InteractionTargetManager
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from player import Player
from test import test_chapter2_flow as flow
from ui.codex_ui import CodexUI
from ui.developer_ui import DeveloperUI

pygame = flow.pygame
PLUSH = "t0_nailong_plush"
BADGE = "t0_nailong_badge"
WARDROBE = "t0_wardrobe"
SIZES = ((640, 480), (800, 600), (1024, 768), (1200, 900))


class NailongTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((800, 600))

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.f = f = flow.Chapter2FlowTests()
        f.screen = self.screen
        f.setUp()
        self.game = f.game
        self.enter_room()

    def enter_room(self):
        self.game.chapter = 2
        self.game.complete_event("t0_unlocked")
        self.game.complete_event("scene_10_entered_once")
        self.game.complete_event("tutorial_interact_done")
        self.assertTrue(self.f.story.enter_t0())

    def test_first_pickup_notifications_and_empty_wardrobe(self):
        f, g = self.f, self.game
        events = g.story_events.copy()
        f.open(WARDROBE)
        self.assertEqual(f.ui.mode, "container")
        self.assertEqual(f.ui.result["description"], "衣櫃下層疊著一條小毛毯。毯子旁露出一張圓圓的黃色笑臉。")
        self.assertEqual([entry["object_id"] for entry in f.ui.result["contents"]], [PLUSH])
        f.click(PLUSH)
        self.assertEqual(g.inventory, [PLUSH, BADGE])
        self.assertEqual(g.discovered_items, [PLUSH, BADGE])
        self.assertEqual(f.ui.notification["item_id"], PLUSH)
        f.click("ok")
        self.assertEqual(f.ui.notification["item_id"], BADGE)
        self.assertEqual(f.ui.notification["sound_event"], "achievement_unlocked")
        f.click("ok")
        for _ in range(2):
            self.assertEqual(f.ui.mode, "container")
            self.assertEqual(f.ui.result["contents"], [])
            self.assertEqual(f.ui.result["description"], "衣櫃下層只剩那條疊好的小毛毯。")
            f.interaction.open_container_child(PLUSH)
            f.click("close")
            self.assertFalse(f.ui.is_open())
            self.assertEqual((g.current_space, g.game_state), ("T0", SPACE))
            f.open(WARDROBE)
        self.assertEqual(g.story_events, events)
        self.assertFalse(g.puzzle_attempts)
        self.assertFalse(g.solved_puzzles)
        for key in (PLUSH, BADGE):
            self.assertFalse(g.remove_item(key))
            self.assertFalse(g.add_item(key))
        self.assertEqual(g.inventory, [PLUSH, BADGE])

    def test_shared_reward_once_with_discovered_badge(self):
        objects = {"source": dict(name="source", description="", achievement_reward="award"),
                   "award": dict(name="award", description="", achievement=True)}
        g = self.game
        self.assertEqual(collect_item(g, "award", objects)["status"], "not_collectable")
        result = collect_item(g, "source", objects)
        self.assertEqual(result["achievement"]["item_id"], "award")
        self.assertEqual(g.discovered_items, ["source", "award"])
        g.remove_item("source")
        self.assertNotIn("achievement", collect_item(g, "source", objects))
        self.assertEqual(g.inventory.count("award"), 1)

    def test_hotbar_codex_assets_and_descriptions(self):
        f, g = self.f, self.game
        g.add_item(PLUSH)
        hotbar = HotbarController(g, f.game_ui, f.ui, f.interaction)
        codex = CodexUI(f.game_ui, flow.load_data("codex"), f.objects)
        codex.select_chapter("chapter_2")
        for key, file, description in (
            (PLUSH, "奶龍玩偶.png", "奶龍睜著圓圓的綠眼睛，張嘴笑著，肚子上有一塊奶白色的布。"),
            (BADGE, "我才是奶龍_徽章.png", "一枚奶龍徽章。你從 T+0 病房的衣櫃帶走了那隻笑得很開心的奶龍玩偶。"),
        ):
            asset = f.objects[key]["ui_asset"]
            self.assertEqual(asset, "assets/素材庫/彩蛋素材庫/02_我才是奶龍/" + file)
            self.assertIsNotNone(f.game_ui.load_image(asset))
            hotbar.open_item(key)
            self.assertEqual(f.ui.result["description"], description)
            f.click("close")
            self.assertTrue(codex.is_unlocked(g, key))
            for size in SIZES:
                screen = pygame.Surface(size)
                codex.right_scroll_y = -1000
                buttons = codex.draw(screen, g, (-1, -1))
                self.assertTrue(screen.get_rect().contains(buttons["items"][key]))
                codex.select_item(key)
                self.assertTrue(codex.draw(screen, g, (-1, -1))["modal"])
                codex.close_item()

    def test_mouse_navigation_and_hitboxes(self):
        f, g = self.f, self.game
        maps = MapManager(f.layout, f.game_ui, g)
        targets = InteractionTargetManager(f.layout, f.game_ui, g)
        for size in SIZES:
            with self.subTest(size=size):
                g.reset_game()
                self.enter_room()
                screen = pygame.Surface(size)
                viewport = f.game_ui.get_space_viewport_surface(screen)
                player = Player(0, 0)
                maps.place_player(player, "T0", viewport)
                data = maps.build_space_runtime_data("T0", viewport)
                walls = [*data["collision_rects"].values(), *data["collision_polygons"].values()]
                polygon = data["walkable_polygon"]
                objects, areas = data["object_rects"], data["interaction_rects"]
                nav = NavigationController(PathfindingManager(f.game_ui), player, g, targets, f.interaction)
                env = dict(space_hud_buttons={}, game_ui=f.game_ui, navigation_controller=nav,
                           handle_hotbar_click=Mock(return_value=False), can_navigate_scene=lambda: True)
                click = flow.home_function("handle_exploration_click", env)
                offset = pygame.Vector2(f.game_ui.get_space_viewport_rect(screen).topleft)
                click(tuple(offset + objects[WARDROBE].center), screen, walls, polygon, objects, areas, None, False)
                self.assertEqual(nav.pending_interaction, ("T0", WARDROBE))
                for _ in range(600):
                    nav.update_player(1/60, set(), walls, polygon, viewport, objects, areas)
                    self.assertTrue(player.is_footprint_walkable(player.rect.center, walls, polygon))
                    if not nav.pending_interaction:
                        break
                self.assertEqual(f.ui.current_object_id, WARDROBE)
                before = player.rect.copy(), player.direction
                for key in (PLUSH, "ok", "ok", "close"):
                    buttons = f.ui.draw(screen, (-1, -1))
                    rect = buttons[key]
                    self.assertTrue(screen.get_rect().contains(rect))
                    self.assertFalse(any(rect.colliderect(b) for k, b in buttons.items() if k != key))
                    f.interaction.handle_click(buttons, rect.center)
                self.assertFalse(f.ui.is_open())
                self.assertEqual((player.rect, player.direction), before)
                self.assertEqual(g.inventory, [PLUSH, BADGE])

    def test_wasd_and_e(self):
        f, g = self.f, self.game
        maps = MapManager(f.layout, f.game_ui, g)
        viewport = f.game_ui.get_space_viewport_surface(self.screen)
        player = Player(0, 0)
        maps.place_player(player, "T0", viewport)
        data = maps.build_space_runtime_data("T0", viewport)
        objects, regions = data["object_rects"], data["interaction_rects"]
        targets = InteractionTargetManager(f.layout, f.game_ui, g)
        walls = list(data["collision_rects"].values())
        for key in (pygame.K_d, pygame.K_w):
            for _ in range(120):
                player.update(1/60, {key}, walls, *viewport.get_size(), data["walkable_polygon"])
                target = targets.get_interaction_target(player, "T0", objects, regions, viewport)
                if target and target["id"] == WARDROBE:
                    break
        tree = ast.parse((flow.ROOT / "game_home.py").read_text(encoding="utf8"))
        branches = [next(n for n in ast.walk(tree) if isinstance(n, ast.If) and ast.unparse(n.test) == cond)
                    for cond in ("event.key == pygame.K_e", "interact_pressed")]
        branches[0].orelse = []
        env = dict(pygame=pygame, game=g, player=player, interaction_target_manager=targets,
                   event=pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e), object_rects=objects,
                   interaction_rects=regions, vp_surface=viewport, navigation_controller=Mock(),
                   interaction_controller=f.interaction, interact_pressed=False)
        exec(compile(ast.Module(body=branches, type_ignores=[]), "<game_home>", "exec"), env)
        self.assertEqual((f.ui.current_object_id, f.ui.mode), (WARDROBE, "container"))
        f.click(PLUSH)
        for expected in (PLUSH, BADGE):
            self.assertEqual(f.ui.notification["item_id"], expected)
            f.interaction.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        self.assertEqual(f.ui.mode, "container")

    def test_slots_legacy_and_realtime_guard(self):
        folder = Path(gettempdir()) / ("nailong-" + uuid4().hex)
        folder.mkdir()
        self.addCleanup(folder.rmdir)
        with patch.object(save_manager, "SAVE_DIR", folder):
            for slot in (1, 2):
                self.addCleanup(save_manager.get_save_path(slot).unlink, missing_ok=True)
            g = self.game
            save_manager.save_game(g, 2)
            path = save_manager.get_save_path(2)
            old = json.loads(path.read_text(encoding="utf8"))
            old.pop("t7_circuit_board", None)
            path.write_text(json.dumps(old), encoding="utf8")
            g.egg_save_locked = True
            with self.assertRaises(ValueError):
                save_manager.save_game(g, 1)
            g.egg_save_locked = False
            g.add_item(PLUSH)
            save_manager.save_game(g, 1)
            for slot in (2, 1, 2):
                self.assertTrue(save_manager.load_game(g, slot))
                self.f.open(WARDROBE)
                self.assertEqual(bool(self.f.ui.result["contents"]), slot == 2)
                for key in (PLUSH, BADGE):
                    self.assertEqual(g.has_item(key), slot == 1)
                    self.assertEqual(g.has_discovered_item(key), slot == 1)
                self.f.ui.close()

    def test_demo_has_only_original_inspection(self):
        f, g = self.f, self.game
        f.story.start_chapter2_demo()
        self.enter_room()
        f.open(WARDROBE)
        self.assertEqual(f.ui.mode, "inspectable")
        self.assertEqual(f.ui.result["description"], "這就是一個普通衣櫃。")
        f.interaction.open_container_child(PLUSH)
        codex = CodexUI(f.game_ui, flow.load_data("codex"), f.objects)
        codex.select_chapter("chapter_2")
        buttons = codex.draw(self.screen, g, (-1, -1))
        for key in (PLUSH, BADGE):
            self.assertEqual(collect_item(g, key, f.objects)["status"], "not_collectable")
            self.assertFalse(g.add_item(key))
            self.assertFalse(g.discover_item(key))
            self.assertNotIn(key, buttons["items"])
            self.assertFalse(g.has_item(key))
            self.assertFalse(g.has_discovered_item(key))

    def test_gm_and_f8_presets(self):
        f, g = self.f, self.game
        dev = DeveloperController(g, f.story, f.interaction, enabled=True)
        dev.open()
        dev.select_category("彩蛋")
        ids = ["chapter2_nailong", "chapter2_nailong_owned"]
        for size in SIZES:
            screen = pygame.Surface(size)
            buttons = DeveloperUI(f.game_ui).draw(screen, (-1, -1), dev, g, False)
            gm = f.game_ui.draw_gm_skip_screen(screen, (-1, -1), 9)
            self.assertEqual([key for _, key in gm["stages"]], ids + [
                "egg_retro_entrance", "egg_retro_unsolved", "egg_retro_solved", "egg_retro_credits",
                "egg_67_entrance", "egg_67_intro", "egg_67_countdown", "egg_67_result", "egg_67_owned",
                "egg_water_entrance", "egg_water_inspect", "egg_water_arrival",
                "egg_water_surge", "egg_water_sea", "egg_water_ending",
                "egg_basketball_entrance", "egg_basketball_intro", "egg_basketball_jordan", "egg_basketball_kobe",
                "egg_basketball_james", "egg_basketball_won", "egg_basketball_lost",
            ])
            for rect, key in gm["stages"]:
                self.assertTrue(screen.get_rect().contains(rect))
                self.assertTrue(screen.get_rect().contains(buttons[key]))
        save = SaveController(game=g)
        save.active_save_slot = 1
        with patch.object(save_manager, "save_game") as write:
            for gm in (True, False):
                for key in ids:
                    self.assertTrue(dev.apply_preset(key, gm=gm))
                    self.assertEqual((g.current_space, g.game_state), ("T0", SPACE))
                    self.assertTrue(g.chapter3_trial)
                    self.assertTrue(g.egg_save_locked)
                    self.assertEqual(g.has_item(PLUSH), key == ids[1])
                    self.assertEqual(g.has_item(BADGE), key == ids[1])
                    f.open(WARDROBE)
                    self.assertEqual(bool(f.ui.result["contents"]), key == ids[0])
                    f.ui.close()
                    save.execute_action(("save", 1))
                    self.assertFalse(save.autosave_active_slot(self.screen.get_size()))
            write.assert_not_called()
