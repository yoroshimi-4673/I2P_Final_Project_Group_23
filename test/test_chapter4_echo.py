import ast
import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import gettempdir
from unittest.mock import Mock, patch
from uuid import uuid4

from controllers.developer_controller import DEV_PRESETS, DeveloperController
from controllers.navigation_controller import NavigationController
from controllers.save_controller import SaveController
from managers import save_manager
from mechanisms.chapter4.echo_branch import DESTINATIONS, ITEMS, ROOMS, Progress
from story.echo_story import ECHO_EXPLORE, ROOT as ECHO_ART
from managers.game_manager import GameManager
from managers.interaction_target_manager import InteractionTargetManager
from mechanisms.chapter4.lab_investigation import CROSSROADS
from managers.map_manager import MapManager
from managers.pathfinding_manager import PathfindingManager
from player import Player
from test import test_chapter2_flow as flow
from ui.developer_ui import DeveloperUI


pygame = flow.pygame
ROOM_PRESETS = ("hall2", "past", "now", "future", "ward", "machine", "hall3", "lab")


class Chapter4EchoTests(unittest.TestCase):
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
        self.echo = self.story.chapter4.echo
        self.dev = DeveloperController(self.game, self.story, self.f.interaction, enabled=True)

    def preset(self, suffix):
        self.assertTrue(self.dev.apply_preset(f"chapter4_echo_{suffix}", gm=True))

    def click(self, action):
        controls = self.f.ui.draw(self.screen, (-1, -1))
        self.f.interaction.handle_click(controls, controls[action].center)

    def dial(self, target, digits):
        for index, digit in enumerate(digits):
            for _ in range(int(digit)):
                self.echo.action(target, (index, 1))

    def press_key(self, key, text=""):
        # 透過正式鍵盤事件處理輸入
        event = pygame.event.Event(pygame.KEYDOWN, key=key, unicode=text)
        self.f.interaction.handle_key(event)

    def type_digits(self, digits):
        # 逐鍵輸入以保留讀數前導零
        for digit in digits:
            self.press_key(pygame.key.key_code(digit), digit)

    def test_layered_icons_use_original_artwork(self):
        targets = {k for k in self.f.ui.objects if k.startswith(("e2_", "e3_", "e4_")) and "ui_asset" in self.f.ui.objects[k]} | {"c4_echo_door", "c_terminal"} | {"e2_exit_past", "e2_exit_now", "e2_exit_future",
                                 "e3_ward_machine", "e3_ward_hall", "e3_machine_ward",
                                 "e3_machine_hall", "e3_hall_ward", "e3_hall_machine"}
        targets.update(("d_sink", "d_tank", "d_valve", "d_ventilator", "d_wheel",
                        "d_white_door", "d1_cabinet"))
        for target in targets:
            with self.subTest(target=target):
                path, crop = self.f.ui.interaction_icon(target)
                if path is None:
                    self.fail("Expected artwork for " + target)
                    continue
                self.assertTrue(path.startswith("assets/素材庫/"))
                image = self.f.game_ui.load_image(path)
                self.assertIsNotNone(image)
                if crop is not None:
                    self.assertTrue(image.get_rect().contains(pygame.Rect(crop)))
                elif target == "d1_cabinet":
                    self.assertEqual(path, "assets/素材庫/UI/互動標記ui.png")
                else:
                    self.assertTrue("/物件/" in path or path.endswith("/互動標記_裂隙.png") or crop is not None)

    def test_requested_object_art_and_reserved_previews(self):
        chapter_3 = "assets/素材庫/第三章/物件/"
        chapter_4 = "assets/素材庫/第四章/物件/"
        passage = 'assets/素材庫/UI/互動標記ui.png'
        for target in ("d1_cabinet", "d1_bed", "d2_cabinet", "d2_pipe", "d3_door_rift",
                       "d3_valve_rift"):
            self.assertEqual(self.f.ui.interaction_icon(target), (passage, None))
        self.assertEqual(self.f.ui.interaction_icon("e4_chute"), (chapter_4 + "掌上讀取終端.png", None))
        self.assertEqual(self.f.ui.interaction_icon("e3_gate"), (chapter_3 + "白門_獨立物件.png", None))
        for target in ("c4_echo_door", "e2_exit_past", "e2_exit_now", "e2_exit_future",
                       "e3_ward_machine", "e3_ward_hall", "e3_machine_ward",
                       "e3_machine_hall", "e3_hall_ward", "e3_hall_machine"):
            self.assertEqual(self.f.ui.interaction_icon(target), (chapter_4 + "時間門.png", None))

    def test_layered_panel_controls_close_without_progress(self):
        for size in ((640, 480), (800, 600), (1280, 960)):
            screen = pygame.Surface(size)
            for target, x, action in (("c_terminal", 368, "continue"), ("c4_echo_door", 400, "enter"),
                                      ("e2_now", 432, "travel"), ("e3_ward_machine", 416, "travel")):
                with self.subTest(size=size, target=target):
                    self.preset({"e2_now": "hall2", "e3_ward_machine": "ward"}.get(target, "entry"))
                    self.assertTrue(self.f.interaction.open_object(target))
                    scene = self.game.current_scene
                    controls = self.f.ui.draw(screen, (-1, -1))
                    panel = pygame.Rect(0, 0, min(590, size[0] - 40), min(420, size[1] - 40))
                    panel.center = screen.get_rect().center
                    self.assertTrue(all(panel.contains(rect) for rect in controls.values()))
                    self.assertIn(action, controls)
                    self.assertFalse(controls["back"].colliderect(controls[action]))
                    self.assertFalse(controls["panel_close"].colliderect(controls[action]))
                    self.f.interaction.handle_click(controls, controls["back"].midright)
                    self.assertTrue(self.f.ui.is_open())
                    self.f.interaction.handle_click(controls, controls["panel_close"].center)
                    self.assertFalse(self.f.ui.is_open())
                    self.assertEqual(self.game.current_scene, scene)

    def test_play_through_and_keep_mainline_state(self):
        self.preset("entry")
        progress = (self.game.chapter, list(self.game.solved_puzzles),
                    deepcopy(self.game.chapter3_mechanisms), set(self.game.inventory))
        self.game.chapter4_route = "A"
        self.assertFalse(self.f.interaction.open_object("c4_echo_door"))
        self.game.chapter4_route = "C"
        self.game.remove_item("c4_future_reply")
        self.assertFalse(self.f.interaction.open_object("c4_echo_door"))
        self.game.add_item("c4_future_reply")
        self.assertTrue(self.f.interaction.open_object("c_terminal"))
        self.assertIn("continue", self.f.ui.result["options"])
        self.f.ui.close()
        self.assertTrue(self.f.interaction.open_object("c4_echo_door"))
        self.assertIsNone(self.game.echo_branch)
        self.click("enter")
        self.assertEqual(self.game.current_scene, "echo_enter")
        self.assertIsNone(self.echo.action("c4_echo_door", "enter"))
        self.story.finish_dialogue_action()
        for door, exit_id in (("e2_future", "e2_exit_future"), ("e2_now", "e2_exit_now"), ("e2_past", "e2_exit_past")):
            self.assertEqual(self.echo.action(door, "travel"), "travel")
            self.assertEqual(self.game.current_space, DESTINATIONS[door])
            self.assertEqual(self.echo.action(exit_id, "travel"), "travel")
            self.assertEqual(self.game.current_space, "E2_HALL")
        self.assertIsNone(self.echo.action("e2_anchor", "submit"))
        self.echo.action("e2_past", "travel")
        self.f.interaction.open_object("e2_frame")
        self.click("circle")
        self.assertTrue(self.f.ui.result["error"])
        self.click("triangle")
        self.assertEqual(self.f.ui.mode, "item_notification")
        self.click("ok")
        self.assertFalse(self.f.ui.is_open())
        self.assertFalse(self.f.interaction.open_object("e2_frame"))
        self.assertIsNone(self.echo.action("e2_frame", "triangle"))
        self.echo.action("e2_exit_past", "travel")
        self.echo.action("e2_now", "travel")
        self.assertEqual(self.echo.action("e2_paper", "operate"), "echo_trace")
        self.echo.action("e2_exit_now", "travel")
        self.echo.action("e2_future", "travel")
        self.assertEqual(self.echo.action("e2_page", "operate"), "echo_reading")
        self.echo.action("e2_exit_future", "travel")
        self.assertEqual(self.echo.action("e2_anchor", "submit"), "bad_code")
        self.dial("e2_anchor", "0346")
        self.echo.action("e2_anchor", "submit")
        self.assertEqual(self.game.current_scene, "echo_third")
        self.story.finish_dialogue_action()
        for target in ("e3_ward_machine", "e3_machine_hall", "e3_hall_ward",
                       "e3_ward_hall", "e3_hall_machine"):
            self.assertEqual(self.echo.action(target, "travel"), "travel")
        self.echo.action("e3_valve", "operate")
        self.echo.action("e3_machine_ward", "travel")
        ui = self.f.game_ui
        background = self.f.layout["spaces"]["E3_WARD"]["background"]
        self.assertEqual(ui.get_space_background_asset(self.game, background), background["variants"]["echo_flow_ward"])
        self.echo.action("e3_monitor", "operate")
        self.assertEqual(self.game.current_scene, "echo_recording")
        self.assertEqual(self.game.echo_branch.progress, Progress.FLOW)
        self.story.finish_dialogue_action()
        self.echo.action("e3_ward_hall", "travel")
        self.assertEqual(self.echo.action("e3_gate", "submit"), "bad_code")
        self.dial("e3_gate", "97")
        self.echo.action("e3_gate", "submit")
        self.story.finish_dialogue_action()
        self.assertIsNone(self.echo.action("e4_chute", "operate"))
        self.assertIsNone(self.echo.action("e4_home", "operate"))
        self.echo.action("e4_clock", "operate")
        self.assertEqual(self.echo.action("e4_chute", "operate"), "echo_last_page")
        self.echo.action("e4_home", "operate")
        self.assertFalse(self.game.echo_branch.completed)
        self.story.finish_dialogue_action()
        self.assertEqual((self.game.current_scene, self.game.current_space), (CROSSROADS, "C4_LAB"))
        self.assertFalse(self.echo.available("c4_echo_door"))
        self.assertTrue(self.echo.available("c_terminal"))
        self.assertTrue(self.game.echo_branch.completed)
        self.assertTrue(self.game.collapse.paused)
        self.assertFalse(self.game.has_event("chapter_4_completed"))
        self.assertEqual((self.game.chapter, self.game.solved_puzzles, self.game.chapter3_mechanisms), progress[:3])
        self.assertEqual(set(self.game.inventory) - progress[3], set(ITEMS.values()))
        self.assertTrue(set(ITEMS.values()).issubset(self.game.discovered_items))

    def test_map_navigation_and_entry_spawns(self):
        ui = self.f.game_ui
        vp = ui.get_space_viewport_surface(self.screen)
        maps = MapManager(self.f.layout, ui, self.game)
        targets = InteractionTargetManager(self.f.layout, ui, self.game)
        player = Player(0, 0)
        nav = NavigationController(PathfindingManager(ui), player, self.game, targets, self.f.interaction)
        for room, preset in zip(ROOMS, ROOM_PRESETS, strict=True):
            self.preset(preset)
            self.assertEqual(room, self.game.current_space)
            size = (1536, 1024) if room in ("E2_PAST", "E2_NOW", "E2_FUTURE") else (800, 600)
            self.assertEqual(ui.load_image(self.f.layout["spaces"][room]["background"]["asset"]).get_size(), size)
            data = maps.build_space_runtime_data(room, vp)
            objects, regions = data["object_rects"], data["interaction_rects"]
            walls, poly = list(data["collision_rects"].values()), data["walkable_polygon"]
            for entry in (None, *self.f.layout["spaces"][room].get("entry_spawns", {})):
                self.assertTrue(maps.place_player(player, room, vp, entry_object_id=entry))
                self.assertTrue(player.point_in_polygon(player.rect.midbottom, poly))
                self.assertFalse(any(player.get_collision_rect().colliderect(wall) for wall in walls))
            for obj in ROOMS[room]:
                with self.subTest(room=room, obj=obj):
                    maps.place_player(player, room, vp)
                    nav.navigate_to_click(objects[obj].center, vp, walls, poly, objects, regions)
                    for _ in range(600):
                        if nav.pending_interaction is None:
                            break
                        nav.update_player(1 / 60, set(), walls, poly, vp, objects, regions)
                    self.assertEqual(self.f.ui.current_object_id, obj)
                    self.f.ui.close()

    def test_past_exit_round_trip_with_mouse_and_keyboard_at_four_sizes(self):
        # 取用主迴圈既有的按鍵判定與派發
        tree = ast.parse((flow.ROOT / "game_home.py").read_text(encoding="utf-8"))
        key_branch, dispatch_branch = (
            next(node for node in ast.walk(tree)
                 if isinstance(node, ast.If) and ast.unparse(node.test) == condition)
            for condition in ("event.key == pygame.K_e", "interact_pressed")
        )
        key_branch.orelse = []
        dispatch = compile(ast.Module(body=[key_branch, dispatch_branch], type_ignores=[]), "<game_home>", "exec")
        ui = self.f.game_ui
        maps = MapManager(self.f.layout, ui, self.game)
        targets = InteractionTargetManager(self.f.layout, ui, self.game)
        place = flow.home_function("place_player_on_space_change", {})
        room, hall, exit_id = "E2_PAST", "E2_HALL", "e2_exit_past"

        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            with self.subTest(size=size):
                self.preset("anchor")
                self.assertEqual(self.game.current_space, hall)
                screen = pygame.Surface(size)
                viewport = ui.get_space_viewport_surface(screen)
                player = Player(0, 0)
                nav = NavigationController(PathfindingManager(ui), player, self.game, targets, self.f.interaction)
                progress = self.game.echo_branch.to_dict()
                self.assertEqual(progress["progress"], Progress.READING)
                namespace = dict(
                    pygame=pygame, game=self.game, game_ui=ui, player=player,
                    ui_layout=self.f.layout, objects=self.f.objects, space_hud_buttons={},
                    navigation_controller=nav, interaction_target_manager=targets,
                    interaction_controller=self.f.interaction, vp_surface=viewport,
                    can_navigate_scene=lambda: not self.f.ui.is_open(),
                )
                flow.home_function("handle_hotbar_click", namespace)
                click = flow.home_function("handle_exploration_click", namespace)
                press_e = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)

                for method in ("mouse", "keyboard"):
                    with self.subTest(method=method):
                        # 走正式門口面板與跨房出生流程
                        self.assertTrue(self.f.interaction.open_object("e2_past"))
                        controls = self.f.ui.draw(screen, (-1, -1))
                        self.f.interaction.handle_click(controls, controls["travel"].center)
                        self.assertEqual(self.game.current_space, room)
                        self.assertTrue(place(room, hall, maps, player, viewport, self.f.interaction, set()))
                        spawn = player.rect.center
                        self.assertEqual(spawn, ui.base_to_viewport((321, 410), viewport))
                        data = maps.build_space_runtime_data(room, viewport)
                        objects, regions = data["object_rects"], data["interaction_rects"]
                        walls = [*data["collision_rects"].values(), *data["collision_polygons"].values()]
                        polygon = data["walkable_polygon"]
                        self.assertTrue(player.is_footprint_walkable(spawn, walls, polygon))
                        namespace.update(object_rects=objects, interaction_rects=regions,
                                         event=press_e, interact_pressed=False)
                        exec(dispatch, namespace)
                        self.assertIsNone(self.f.ui.current_object_id)

                        hitbox = ui.scale_rect(viewport, dict(x=400, y=490, width=40, height=30))
                        self.assertEqual(objects[exit_id], hitbox)
                        with patch.object(self.f.interaction, "open_object",
                                          wraps=self.f.interaction.open_object) as opened:
                            if method == "mouse":
                                # 以原熱區點擊並逐幀檢查腳底
                                offset = pygame.Vector2(ui.get_space_viewport_rect(screen).topleft)
                                event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
                                                           pos=tuple(offset + hitbox.center))
                                click(event.pos, screen, walls, polygon, objects, regions, None, False)
                                self.assertEqual(nav.pending_interaction, (room, exit_id))
                                self.assertTrue(player.path_points)
                                for _ in range(600):
                                    nav.update_player(1 / 60, set(), walls, polygon, viewport, objects, regions)
                                    self.assertTrue(player.is_footprint_walkable(player.rect.center, walls, polygon))
                                self.assertIsNone(nav.pending_interaction)
                            else:
                                # 先往上繞開凹口再朝南接近
                                for key, axis, coordinate, sign in (
                                    (pygame.K_w, 1, 380, -1), (pygame.K_d, 0, 417, 1), (pygame.K_s, 1, 397, 1),
                                ):
                                    goal = ui.base_to_viewport((coordinate, coordinate), viewport)[axis]
                                    for _ in range(120):
                                        if sign * (player.rect.center[axis] - goal) >= 0:
                                            break
                                        nav.update_player(1 / 120, {key}, walls, polygon, viewport, objects, regions)
                                        self.assertTrue(player.is_footprint_walkable(player.rect.center, walls, polygon))
                                    self.assertGreaterEqual(sign * (player.rect.center[axis] - goal), 0)
                                self.assertEqual(player.direction, 0)
                                target = targets.get_interaction_target(player, room, objects, regions, viewport)
                                self.assertIsNotNone(target)
                                self.assertEqual(target["id"], exit_id)
                                prompt = flow.home_function("draw_interaction_prompt", namespace)
                                with patch.object(ui, "font_small", Mock(wraps=ui.font_small)) as font:
                                    prompt(viewport, target)
                                    self.assertEqual(font.render.call_args.args[0], "[E] 互動：回白色通道")
                                namespace["interact_pressed"] = False
                                exec(dispatch, namespace)
                            opened.assert_called_once_with(exit_id)
                        self.assertNotEqual(player.rect.center, spawn)
                        self.assertEqual(self.f.ui.current_object_id, exit_id)
                        self.assertEqual(self.f.ui.mode, "echo_station")
                        controls = self.f.ui.draw(screen, (-1, -1))
                        self.f.interaction.handle_click(controls, controls["travel"].center)
                        self.assertEqual(self.game.current_space, hall)
                        self.assertEqual(self.f.interaction.pending_entry_object, exit_id)
                        self.assertTrue(place(hall, room, maps, player, viewport, self.f.interaction, set()))
                        self.assertIsNone(self.f.interaction.pending_entry_object)
                        self.assertEqual(player.rect.center, ui.base_to_viewport((170, 285), viewport))
                        self.assertEqual(player.direction, 0)
                        hall_data = maps.build_space_runtime_data(hall, viewport)
                        hall_walls = [*hall_data["collision_rects"].values(), *hall_data["collision_polygons"].values()]
                        self.assertTrue(player.is_footprint_walkable(
                            player.rect.center, hall_walls, hall_data["walkable_polygon"],
                        ))
                        self.assertEqual(self.game.echo_branch.to_dict(), progress)

    def test_saved_presets_dialogues_drafts_and_old_crossroads(self):
        temp = Path(gettempdir()) / f"i2p-echo-{uuid4().hex}"
        temp.mkdir()
        self.addCleanup(temp.rmdir)
        path = temp / "slot_1.json"
        self.addCleanup(path.unlink, missing_ok=True)
        player = Player(210, 200)
        player.direction = 3
        saves = SaveController(game=self.game, player=player, hotbar_controller=None,
                               dialogue_controller=self.f.dialogue, story_manager=self.story)
        with patch.object(save_manager, "SAVE_DIR", temp):
            displays = [key for key, _ in DEV_PRESETS["Chapter 4 Echo"]]
            for key in (*displays, "entry_dialogue", "third_dialogue", "recording", "fourth_dialogue"):
                with self.subTest(key=key):
                    self.f.ui.close()
                    transits = {"entry_dialogue": "entry", "third_dialogue": "anchor",
                                "recording": "power", "fourth_dialogue": "gate"}
                    self.preset(transits.get(key, key.removeprefix("chapter4_echo_")))
                    if key == "entry_dialogue":
                        self.echo.action("c4_echo_door", "enter")
                    elif key in ("third_dialogue", "chapter4_echo_anchor"):
                        self.dial("e2_anchor", "0346" if key == "third_dialogue" else "0123")
                        if key == "third_dialogue":
                            self.echo.action("e2_anchor", "submit")
                    elif key == "recording":
                        self.echo.action("e3_monitor", "operate")
                    elif key in ("fourth_dialogue", "chapter4_echo_gate"):
                        self.dial("e3_gate", "97" if key == "fourth_dialogue" else "09")
                        if key == "fourth_dialogue":
                            self.echo.action("e3_gate", "submit")
                    if self.f.dialogue.lines:
                        self.f.dialogue.current_index = 1
                    expected = (self.game.current_scene, self.game.current_space, self.game.echo_branch,
                                self.f.dialogue.current_index, player.rect.center, player.direction)
                    saves._save(1, (800, 600), None, screenshot=None)
                    data = {}
                    self.assertTrue(save_manager.load_game(self.game, 1, player=player, restored_session=data))
                    self.assertTrue(self.story.chapter4.restore(data.get("dialogue")))
                    self.assertEqual((self.game.current_scene, self.game.current_space, self.game.echo_branch,
                                      self.f.dialogue.current_index, player.rect.center, player.direction), expected)
                    if key == "chapter4_echo_entry":
                        self.assertTrue(self.echo.available("c4_echo_door"))
                    if key == "chapter4_echo_done":
                        self.assertFalse(self.echo.available("c4_echo_door"))
                        invalid = json.loads(path.read_text(encoding="utf-8"))
                        invalid["inventory"].remove("echo_last_page")
                        path.write_text(json.dumps(invalid), encoding="utf-8")
                        self.assertFalse(save_manager.load_game(GameManager(), 1))

    def test_ui_at_supported_sizes_and_shared_gm_presets(self):
        ui = self.f.game_ui
        entries = [key for key, _ in DEV_PRESETS["Chapter 4 Echo"]]
        self.dev.select_category("Chapter 4 Echo")
        for size in ((640, 480), (800, 600), (1024, 768), (1200, 900)):
            screen = pygame.Surface(size)
            gm = ui.draw_gm_skip_screen(screen, (-1, -1), 7)
            self.assertEqual([key for _, key in gm["stages"]], entries)
            f8 = DeveloperUI(ui).draw(screen, (-1, -1), self.dev, self.game, False)
            self.assertEqual([key for key in f8 if key.startswith("chapter4_echo_")], entries)
            for preset, target in (("anchor", "e2_anchor"), ("gate", "e3_gate"),
                                   ("past", "e2_frame"), ("entry", "c4_echo_door")):
                with self.subTest(size=size, target=target):
                    self.preset(preset)
                    self.assertTrue(self.f.interaction.open_object(target))
                    controls = self.f.ui.draw(screen, (-1, -1))
                    dials = {key for key in controls if isinstance(key, tuple)}
                    self.assertEqual(dials, {(0, 1), (0, -1), (1, 1), (1, -1)} if preset == "gate" else set())
                    self.assertTrue(all(screen.get_rect().contains(rect) for rect in controls.values()))
                    if preset in ("anchor", "gate"):
                        panel = pygame.Rect(0, 0, min(590, size[0] - 40), min(420, size[1] - 40))
                        panel.center = screen.get_rect().center
                        self.assertTrue(all(panel.contains(rect) for rect in controls.values()))

                    if preset == "anchor":
                        self.assertIn("anchor_input_box", controls)
                        self.assertIn("confirm", controls)
                        self.assertFalse(controls["anchor_input_box"].colliderect(controls["confirm"]))
                        # 每個尺寸皆驗證滑鼠與鍵盤確認
                        for method in ("confirm", "enter"):
                            self.preset("anchor")
                            self.assertTrue(self.f.interaction.open_object(target))
                            self.click_at_size(screen, "anchor_input_box")
                            self.type_digits("0346")
                            self.assertEqual(self.game.echo_branch.anchor_draft, "0346")
                            if method == "confirm":
                                self.click_at_size(screen, method)
                            else:
                                self.press_key(pygame.K_RETURN)
                            self.assertEqual(self.game.echo_branch.progress, Progress.ANCHOR)
                            self.assertEqual(self.game.current_scene, "echo_third")
                    elif preset == "gate":
                        self.assertNotIn("anchor_input_box", controls)
                        rects = list(controls.values())
                        self.assertFalse(any(a.colliderect(b) for i, a in enumerate(rects) for b in rects[i + 1:]))
                        for control in ((0, 1), (0, -1), (0, -1), (1, 1), (1, -1), (1, -1), (1, -1), (1, -1)):
                            self.click_at_size(screen, control)
                        self.assertEqual(self.game.echo_branch.gate_code, "97")
                        self.click_at_size(screen, "submit")
                        self.assertEqual(self.game.echo_branch.progress, Progress.GATE)
                        self.assertEqual(self.game.current_scene, "echo_fourth")
                    self.f.ui.close()

    def click_at_size(self, screen, action):
        # 以畫面命中座標送入滑鼠事件
        controls = self.f.ui.draw(screen, (-1, -1))
        event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=controls[action].center)
        self.f.interaction.handle_click(controls, event.pos)

    def test_anchor_input_validation_and_locked_station_controls(self):
        # 鎖定機關不接受鍵盤或偽造確認
        for preset, target, progress in (("hall2", "e2_anchor", Progress.START),
                                         ("hall3", "e3_gate", Progress.ANCHOR)):
            self.preset(preset)
            self.assertTrue(self.f.interaction.open_object(target))
            controls = self.f.ui.draw(self.screen, (-1, -1))
            self.assertTrue({"anchor_input_box", "confirm", "submit", (0, 1)}.isdisjoint(controls))
            self.type_digits("0346")
            self.press_key(pygame.K_RETURN)
            self.f.interaction.handle_click({"submit": pygame.Rect(0, 0, 10, 10)}, (5, 5))
            self.assertEqual(self.game.echo_branch.progress, progress)
            self.assertEqual((self.game.echo_branch.anchor_draft, self.game.echo_branch.gate_code), ("", "00"))
            self.press_key(pygame.K_ESCAPE)
            self.assertFalse(self.f.ui.is_open())

        self.preset("anchor")
        self.assertTrue(self.f.interaction.open_object("e2_anchor"))
        branch = self.game.echo_branch
        self.type_digits("0")
        self.assertEqual(branch.anchor_draft, "")
        self.click_at_size(self.screen, "anchor_input_box")
        self.type_digits("03")
        self.press_key(pygame.K_a, "a")
        self.press_key(pygame.K_1, "１")
        self.press_key(pygame.K_1, "!")
        self.assertEqual(branch.anchor_draft, "03")
        self.press_key(pygame.K_RETURN)
        self.assertEqual(branch.progress, Progress.READING)
        self.assertEqual(branch.anchor_code, "0000")
        self.assertIn("四位", self.f.ui.result["error"])
        self.type_digits("499")
        self.assertEqual(branch.anchor_draft, "0349")
        self.click_at_size(self.screen, "confirm")
        self.assertEqual((branch.progress, branch.anchor_code, branch.anchor_draft), (Progress.READING, "0349", "0349"))
        self.assertIn("不吻合", self.f.ui.result["error"])
        self.press_key(pygame.K_BACKSPACE)
        self.assertEqual(branch.anchor_draft, "034")
        self.type_digits("6")
        controls = self.f.ui.draw(self.screen, (-1, -1))
        # 同一組舊按鈕不可重複觸發劇情
        with (patch.object(self.echo, "play", wraps=self.echo.play) as play,
              patch.object(self.game, "complete_event", wraps=self.game.complete_event) as complete):
            self.press_key(pygame.K_KP_ENTER)
            self.f.interaction.handle_click(controls, controls["confirm"].center)
            self.press_key(pygame.K_RETURN)
            play.assert_called_once_with("echo_third")
            self.assertEqual(sum(call.args == ("echo_anchor_unlocked",) for call in complete.call_args_list), 1)
        self.assertEqual((branch.progress, branch.anchor_code), (Progress.ANCHOR, "0346"))
        self.assertFalse(self.f.interaction.open_object("e2_anchor"))

    def test_echo_drafts_survive_travel_reopening_and_save(self):
        self.preset("anchor")
        self.assertTrue(self.f.interaction.open_object("e2_anchor"))
        self.click_at_size(self.screen, "anchor_input_box")
        self.type_digits("03")
        self.click_at_size(self.screen, "back")
        for door in ("e2_past", "e2_exit_past"):
            self.assertTrue(self.f.interaction.open_object(door))
            self.click_at_size(self.screen, "travel")
        self.assertTrue(self.f.interaction.open_object("e2_anchor"))
        self.assertEqual(self.f.ui.result["anchor_draft"], "03")
        self.assertFalse(self.f.ui.result.get("anchor_focused"))
        self.press_key(pygame.K_ESCAPE)
        self.assertFalse(self.f.ui.is_open())

        temp = Path(gettempdir()) / f"i2p-echo-draft-{uuid4().hex}"
        temp.mkdir()
        self.addCleanup(temp.rmdir)
        path = temp / "slot_1.json"
        self.addCleanup(path.unlink, missing_ok=True)

        def reload_slot():
            # 使用正式存檔還原支線與場景
            data = {}
            self.assertTrue(save_manager.load_game(self.game, 1, restored_session=data))
            self.assertTrue(self.story.chapter4.restore(data.get("dialogue")))

        with patch.object(save_manager, "SAVE_DIR", temp):
            save_manager.save_game(self.game, 1)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["echo_branch"]["anchor_draft"], "03")
            reload_slot()
            self.assertTrue(self.f.interaction.open_object("e2_anchor"))
            self.assertEqual(self.f.ui.result["anchor_draft"], "03")
            self.click_at_size(self.screen, "anchor_input_box")
            self.type_digits("46")
            self.press_key(pygame.K_RETURN)
            self.story.finish_dialogue_action()
            for room, target in (("E3_MACHINE", "e3_valve"), ("E3_WARD", "e3_monitor")):
                self.assertTrue(self.echo.show_room(room))
                self.assertTrue(self.f.interaction.open_object(target))
                self.click_at_size(self.screen, "operate")
                if self.f.ui.is_open():
                    self.click_at_size(self.screen, "back")
            self.story.finish_dialogue_action()
            self.assertTrue(self.echo.show_room("E3_HALL"))
            self.assertTrue(self.f.interaction.open_object("e3_gate"))
            self.click_at_size(self.screen, (0, -1))
            self.click_at_size(self.screen, (1, -1))
            self.click_at_size(self.screen, "submit")
            self.assertIn("不吻合", self.f.ui.result["error"])
            self.assertEqual(self.game.echo_branch.progress, Progress.COUNT)
            self.click_at_size(self.screen, "panel_close")
            self.assertFalse(self.f.ui.is_open())
            self.assertTrue(self.f.interaction.open_object("e3_gate"))
            self.assertEqual(self.f.ui.result["digits"], "99")
            self.press_key(pygame.K_ESCAPE)
            save_manager.save_game(self.game, 1)
            reload_slot()
            self.assertEqual((self.game.echo_branch.anchor_draft, self.game.echo_branch.gate_code), ("0346", "99"))
            self.assertTrue(self.f.interaction.open_object("e3_gate"))
            self.assertEqual(self.f.ui.result["digits"], "99")
            self.press_key(pygame.K_ESCAPE)

            # 模擬舊存檔缺欄位並保留進度
            legacy = json.loads(path.read_text(encoding="utf-8"))
            del legacy["echo_branch"]["anchor_draft"]
            path.write_text(json.dumps(legacy), encoding="utf-8")
            reload_slot()
            self.assertEqual(self.game.echo_branch.progress, Progress.COUNT)
            self.assertEqual((self.game.echo_branch.anchor_draft, self.game.echo_branch.gate_code), ("0346", "99"))
            self.game.reset_game()
            self.assertIsNone(self.game.echo_branch)
            self.preset("hall2")
            self.assertEqual((self.game.echo_branch.anchor_draft, self.game.echo_branch.gate_code), ("", "00"))
