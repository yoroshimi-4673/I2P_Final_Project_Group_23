"""Integrated time-room routes, including real viewport hit tests and isolated migration."""
import json
from pathlib import Path
from tempfile import gettempdir
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from controllers.developer_controller import DeveloperController
from managers import save_manager as saves
from managers.game_manager import GameManager
from mechanisms.chapter2_time import PlantState, pot_asset
from test import test_chapter2_flow as flow, test_egg_integration as eggs


class FlowerStory(TestCase):
    @classmethod
    def setUpClass(cls):
        flow.Chapter2FlowTests.setUpClass()
        cls.addClassCleanup(flow.Chapter2FlowTests.tearDownClass)

    def setUp(self):
        self.f = flow.Chapter2FlowTests()
        self.f.setUp()
        self.g = self.f.game
        self.dev = DeveloperController(self.g, self.f.story, self.f.interaction, enabled=True)

    def stage(self, name):
        self.f.ui.close()
        self.assertTrue(self.dev.apply_preset("chapter2_flower_" + name))

    def act(self, key):
        self.f.open(key)
        self.f.click("operate")

    def test_room_targets(self):
        f, g = self.f, self.g
        screen = f.game_ui.get_space_viewport_surface(f.screen)
        manager = flow.MapManager(f.layout, f.game_ui, g)
        for name in ("empty", "seed", "bloomed"):
            self.stage(name)
            room = g.current_space
            if name == "bloomed":
                self.act("t7_curtain")
            self.assertTrue(g.chapter2_time.curtains[room])
            data = manager.build_space_runtime_data(room, screen)
            rects, regions = data["object_rects"], data["interaction_rects"]
            targets = flow.InteractionTargetManager(f.layout, f.game_ui, g)
            walls = [*data["collision_rects"].values(), *data["collision_polygons"].values()]
            poly = data["walkable_polygon"]
            player = flow.Player(0, 0)
            self.assertTrue(manager.place_player(player, room, screen))
            keys = [room.lower() + suffix for suffix in ("_pot", "_calendar", "_curtain")]
            if room == "T3":
                keys.append("watering_can")
            # 掃描站得住的座標與四個面向，確認 E 可以選到每個新增物件。
            remaining = set(keys)
            for x in range(70, 440, 5):
                for y in range(80, 260, 5):
                    if not remaining or not player.is_footprint_walkable((x, y), walls, poly):
                        continue
                    player.rect.center = (x, y)
                    for direction in range(4):
                        player.direction = direction
                        target = targets.get_interaction_target(player, room, rects, regions, screen)
                        if target:
                            remaining.discard(target["id"])
            self.assertFalse(remaining)
            for key in keys:
                with self.subTest(room=room, key=key):
                    for other in ("t0_windowsill", "t3_windowsill", "t3_time_capsule"):
                        if other in rects:
                            if key.endswith("_pot") and other.endswith("_windowsill"):
                                stand = f.game_ui.scale_rect(screen, f.layout["spaces"][room]["objects"][key]["stand"])
                                overlap = rects[key].clip(rects[other])
                                art = f.game_ui.scale_rect(screen, f.layout["spaces"][room]["objects"][key]["draw_rect"])
                                self.assertTrue(stand.union(art).contains(overlap))
                                self.assertFalse(overlap.collidepoint(rects[other].center))
                            else:
                                self.assertFalse(rects[key].colliderect(rects[other]))
                            self.assertFalse(regions[key].colliderect(regions[other]))
                    self.assertTrue(manager.place_player(player, room, screen))
                    nav = flow.NavigationController(flow.PathfindingManager(f.game_ui), player, g, targets, f.interaction)
                    nav.navigate_to_click(rects[key].center, screen, walls, poly, rects, regions)
                    for _ in range(400):
                        nav.update_player(.02, (), walls, poly, screen, rects, regions)
                        if nav.pending_interaction is None:
                            break
                    self.assertEqual(f.ui.current_object_id, key)
                    if key.endswith("_calendar"):
                        self.assertEqual(f.ui.mode, "readable")
                        self.assertTrue(f.ui.result["asset"].endswith("_calendar_ui.png"))
                        f.click("close")
                    else:
                        self.assertEqual(f.ui.mode, "flower")
                        f.click("back")

    def test_curtain_panel_uses_room_art(self):
        f = self.f
        for stage in ("seed", "empty", "wilted"):
            self.stage(stage)
            room = self.g.current_space
            asset = f.layout["spaces"][room]["background"]["curtain_asset"]
            self.assertIsNotNone(f.game_ui.load_image(asset))
            for opened in (True, False):
                with self.subTest(room=room, opened=opened):
                    self.g.chapter2_time.set_curtain(room, opened)
                    f.open(room.lower() + "_curtain")
                    with patch.object(f.game_ui, "draw_asset", wraps=f.game_ui.draw_asset) as draw:
                        buttons = f.ui.draw(f.screen, (-1, -1))
                    self.assertIn(asset, [call.args[1] for call in draw.call_args_list])
                    self.assertIn("operate", buttons)
                    self.assertEqual(f.ui.result["action"], "拉上窗簾" if opened else "拉開窗簾")
                    f.ui.close()

    def test_closed_curtain_blocks_window_objects(self):
        f, g = self.f, self.g
        manager = flow.MapManager(f.layout, f.game_ui, g)
        targets = flow.InteractionTargetManager(f.layout, f.game_ui, g)
        for stage, keys in (("seed", ("t3_windowsill", "t3_time_capsule")),
                            ("empty", ("t0_windowsill",)), ("wilted", ())):
            self.stage(stage)
            room = g.current_space
            curtain = room.lower() + "_curtain"
            data = manager.build_space_runtime_data(room, f.screen)
            self.act(curtain)
            closed = manager.build_space_runtime_data(room, f.screen)
            drawn = f.game_ui.draw_space(f.screen, g, (-1, -1))
            self.assertIn(curtain, drawn)
            self.assertIn(room.lower() + "_pot", drawn)
            for key in keys:
                with self.subTest(key=key):
                    self.assertIn(key, data["object_rects"])
                    self.assertNotIn(key, drawn)
                    self.assertNotIn(key, closed["interaction_rects"])
                    self.assertIsNone(targets.get_available_target(room, key, data["object_rects"],
                                                                  data["interaction_rects"]))
                    f.open(key)
                    self.assertFalse(f.ui.is_open())
            self.act(curtain)
            self.assertTrue(set(keys) <= manager.get_object_rects(room, f.screen).keys())

    def test_window_horizontal_bands(self):
        f, g = self.f, self.g
        manager = flow.MapManager(f.layout, f.game_ui, g)
        targets = flow.InteractionTargetManager(f.layout, f.game_ui, g)
        screen = f.game_ui.get_space_viewport_surface(f.screen)
        for stage in ("seed", "bud", "wilted"):
            self.stage(stage)
            room = g.current_space
            prefix = room.lower() + "_"
            data = manager.build_space_runtime_data(room, screen)
            rects, regions = data["object_rects"], data["interaction_rects"]
            player = flow.Player(0, 0)
            self.assertTrue(manager.place_player(player, room, screen))
            player.direction = 2
            keys = [prefix + k for k in ("curtain", "windowsill", "pot") if prefix + k in rects]
            for x in range(170, 360):
                player.rect.center = (x, 122)
                hits = [k for k in keys if targets.is_in_interaction_region(player, room, k, regions[k], screen)]
                self.assertLessEqual(len(hits), 1, (room, x, hits))
                if room == "T0" and 172 <= x < 356:
                    self.assertEqual(hits, [keys[0 if x < 235 else 1 if x < 265 else 2]])
            walls = [*data["collision_rects"].values(), *data["collision_polygons"].values()]
            for opened in (False, True):
                g.chapter2_time.set_curtain(room, opened)
                for position, direction in (((270, 120), 1), ((345, 120), 3), ((327, 138), 2)):
                    with self.subTest(room=room, opened=opened, position=position):
                        player.rect.center = position
                        player.direction = direction
                        self.assertTrue(player.is_footprint_walkable(position, walls, data["walkable_polygon"]))
                        target = targets.get_interaction_target(player, room, rects, regions, screen)
                        self.assertEqual(target["id"], prefix + "pot")
            for key in keys:
                with self.subTest(key=key):
                    marker = f.layout["spaces"][room]["objects"][key]["marker_center"]
                    player.rect.center = ((327, 138) if key.endswith("_pot")
                                          else (f.game_ui.scale_x(screen, marker[0]), 122))
                    target = targets.get_interaction_target(player, room, rects, regions, screen)
                    self.assertEqual(target["id"], key)
                    self.assertTrue(manager.place_player(player, room, screen))
                    walls = [*data["collision_rects"].values(), *data["collision_polygons"].values()]
                    nav = flow.NavigationController(flow.PathfindingManager(f.game_ui), player, g, targets, f.interaction)
                    nav.navigate_to_click(rects[key].center, screen, walls, data["walkable_polygon"], rects, regions)
                    for _ in range(400):
                        if nav.pending_interaction is None:
                            break
                        nav.update_player(.02, (), walls, data["walkable_polygon"], screen, rects, regions)
                    self.assertTrue(targets.is_in_interaction_region(player, room, key, regions[key], screen))
                    self.assertTrue(f.ui.is_open())
                    f.ui.close()

    def test_art_and_causality(self):
        f, g = self.f, self.g
        for stage, state in (("empty", "empty"), ("seed", "empty"), ("bud", "bud"),
                             ("wilted", "wilted"), ("bloomed", "bloomed"), ("done", "bloomed")):
            with self.subTest(stage=stage):
                self.stage(stage)
                with patch.object(f.game_ui, "draw_asset", wraps=f.game_ui.draw_asset) as draw:
                    f.game_ui.draw_space(f.screen, g, (-1, -1))
                    artwork = {c.args[1]: c.args[2] for c in draw.call_args_list}
                pot = next(rect for path, rect in artwork.items() if path and path.endswith(f"pot_{state}.png"))
                self.assertEqual(tuple(pot), (416, 90, 94, 94))
                gem = artwork.get(f.objects["future_fragment"]["ui_asset"])
                self.assertEqual(gem is not None, stage == "bloomed")
                if gem:
                    self.assertEqual(gem.center, (463, 123))
        self.stage("seed")
        self.act("t3_curtain")
        self.assertFalse(any(g.chapter2_time.curtains.values()))
        self.act("t3_curtain")
        for room in ("T0", "T3", "T7"):
            g.enter_space(room)
            bg = f.layout["spaces"][room]["background"]
            folder = {"T0": "T+0", "T3": "T-3", "T7": "T+7"}[room]
            filename = f"{folder}_open.png" if room != "T7" else "background_withblack.png"
            expected = f"assets/素材庫/第二章/{folder}/{filename}"
            self.assertEqual(f.game_ui.get_space_background_asset(g, bg), expected)
            self.assertEqual(f.game_ui.load_image(expected).get_size(), (1536, 1024))
        self.act("t7_curtain")
        self.assertEqual(g.chapter2_time.curtains, {"T3": True, "T0": True, "T7": False})
        self.assertEqual(f.game_ui.get_space_background_asset(g, bg), bg["asset"])

    def test_stand_click_and_curtain_layer(self):
        import pygame
        f, g = self.f, self.g
        ui = f.game_ui
        manager = flow.MapManager(f.layout, ui, g)
        targets = flow.InteractionTargetManager(f.layout, ui, g)
        for stage, room, bounds in (("seed", "T3", (537, 63, 468, 264)),
                                    ("bud", "T0", (537, 63, 468, 264)),
                                    ("bloomed", "T7", (524, 60, 490, 265))):
            self.stage(stage)
            t = g.chapter2_time
            pot = room.lower() + "_pot"
            bg = f.layout["spaces"][room]["background"]
            image = ui.load_image(bg["curtain_asset"])
            self.assertTrue(image.get_masks()[3])
            for screen in (f.screen, ui.get_space_viewport_surface(f.screen)):
                with self.subTest(room=room, size=screen.get_size()):
                    t.set_curtain(room, True)
                    data = manager.build_space_runtime_data(room, screen)
                    stand = ui.scale_rect(screen, f.layout["spaces"][room]["objects"][pot]["stand"])
                    if screen is f.screen:
                        self.assertEqual(tuple(stand), (431, 168, 64, 60))
                    self.assertNotIn(pot + "_stand", data["collision_rects"])
                    obstacle = data["collision_polygons"][pot + "_stand"]
                    points = ((434, 171), (434, 226), (492, 226), (492, 170))
                    self.assertEqual(obstacle.points, tuple(ui.base_to_viewport(pt, screen) for pt in points))
                    self.assertTrue(obstacle.colliderect(pygame.Rect(stand.center, (1, 1))))
                    walls = [*data["collision_rects"].values(), *data["collision_polygons"].values()]
                    poly = data["walkable_polygon"]
                    player = flow.Player(0, 0)
                    self.assertTrue(manager.place_player(player, room, screen))
                    self.assertFalse(player.is_footprint_walkable(stand.midtop, walls, poly))
                    screen.fill("black")
                    rects = ui.draw_space(screen, g, (-1, -1))
                    layout = f.layout["spaces"][room]
                    props = layout["objects"]
                    expected = screen.copy()
                    expected.fill("black")
                    # Compose the closed reference on the original background before adding the curtain.
                    with patch.dict(layout, objects={k: v for k, v in props.items() if k != pot}), \
                            patch.dict(bg, open_asset=bg["asset"]):
                        ui.draw_space(expected, g, (-1, -1))
                    nav = flow.NavigationController(flow.PathfindingManager(ui), player, g, targets, f.interaction)
                    nav.navigate_to_click(stand.center, screen, walls, poly, rects, data["interaction_rects"])
                    self.assertEqual(nav.pending_interaction, (room, pot))
                    t.set_curtain(room, False)
                    screen.fill("black")
                    self.assertEqual(ui.get_space_background_asset(g, bg), bg["asset"])
                    with patch.object(ui, "draw_curtain", wraps=ui.draw_curtain) as draw:
                        closed = ui.draw_space(screen, g, (-1, -1))
                        draw.assert_called_once()
                    self.assertIn(pot, closed)
                    self.assertIn(pot, manager.get_object_rects(room, screen))
                    x, y, w, h = bounds
                    sx, sy = screen.get_width()/1536, screen.get_height()/1024
                    expected.blit(pygame.transform.smoothscale(image, (round(w*sx), round(h*sy))),
                                  (round(x*sx), round(y*sy)))
                    source = ui.load_image(props[pot]["stand"]["asset"])
                    body = source.subsurface(source.get_bounding_rect(min_alpha=128))
                    expected.blit(pygame.transform.smoothscale(body, stand.size), stand)
                    art = ui.scale_rect(screen, props[pot]["draw_rect"])
                    ui.draw_asset(expected, pot_asset(t.plant_state(room)), art)
                    if room == "T7":
                        gem = pygame.Rect(0, 0, round(art.width * .26), round(art.height * .26))
                        gem.center = art.centerx, art.y + round(art.height * 178 / 512)
                        ui.draw_asset(expected, f.objects["future_fragment"]["ui_asset"], gem)
                    self.assertTrue(pygame.image.tobytes(expected, "RGB") == pygame.image.tobytes(screen, "RGB"))
                    for _ in range(400):
                        nav.update_player(.02, (), walls, poly, screen, closed, data["interaction_rects"])
                        if nav.pending_interaction is None:
                            break
                    self.assertEqual(f.ui.current_object_id, pot)
                    f.ui.close()
            if room == "T3":
                self.act(pot)
                self.assertTrue(t.planted)
                self.assertFalse(g.has_item("seed_bag"))
            elif room == "T0":
                self.act(pot)
                self.assertFalse(t.watered_t0)
            else:
                self.act(pot)
                f.acknowledge_rewards("future_fragment")
                self.assertFalse(g.flower_reward_ready())

    def test_retry_and_one_reward(self):
        f, g = self.f, self.g
        self.stage("wilted")
        f.story.enter_t0()
        self.act("t0_pot")
        self.act("t0_curtain")
        self.assertFalse(g.chapter2_time.curtains["T7"])
        f.story.enter_t7()
        self.act("t7_curtain")
        self.assertTrue(g.flower_reward_ready())
        self.act("t7_pot")
        f.acknowledge_rewards("future_fragment")
        self.assertTrue(g.ready_for_anchor())
        g.story_events.remove("t3_0347_carved")
        self.assertFalse(g.ready_for_anchor())
        g.complete_event("t3_0347_carved")
        g.scene13_anchor_slots["future"] = "future_fragment"
        g.remove_item("future_fragment")
        f.story.enter_t3()
        previous = g.chapter2_time.to_dict()
        self.act("t3_time_capsule")
        f.click("back")
        self.assertEqual(g.chapter2_time.to_dict(), previous)
        for attempt in range(2):
            if attempt:
                self.act("t3_curtain")
            self.act("t3_time_capsule")
            self.assertEqual(f.ui.mode, "flower_confirm")
            f.click("operate")
            self.assertEqual(g.inventory.count("seed_bag"), 1)
            self.assertEqual(g.inventory.count("watering_can"), 1)
            self.assertFalse(any(g.chapter2_time.curtains.values()))
            self.assertTrue(g.ready_for_anchor())
        self.act("t3_curtain")
        self.act("t3_pot")
        self.assertFalse(g.plant_seed())
        self.act("t3_pot")
        f.story.enter_t0()
        self.act("t0_pot")
        self.act("t0_curtain")
        self.assertFalse(g.chapter2_time.curtains["T7"])
        f.story.enter_t7()
        self.act("t7_curtain")
        self.assertEqual(g.chapter2_time.plant_state("T7"), PlantState.BLOOMED)
        f.open("t7_pot")
        self.assertEqual(f.ui.result["description"], "花已經盛開了，不需要再澆水了")
        self.assertNotIn("operate", f.ui.draw(f.screen, (-1, -1)))
        self.assertFalse(g.has_item("future_fragment"))
        self.assertEqual(g.scene13_anchor_slots["future"], "future_fragment")

    def test_slots_and_old_rewards(self):
        directory = Path(gettempdir()) / ("flower-story-" + uuid4().hex)
        directory.mkdir()
        self.addCleanup(directory.rmdir)
        path = directory / "slot_1.json"
        self.addCleanup(path.unlink, missing_ok=True)
        with patch.object(saves, "SAVE_DIR", directory):
            for stage in ("seed", "bud", "wilted", "bloomed", "done"):
                with self.subTest(stage=stage):
                    self.stage(stage)
                    self.g.chapter3_trial = False
                    saves.save_game(self.g, 1, validate=True)
                    restored = GameManager()
                    self.assertTrue(saves.load_game(restored, 1))
                    self.assertEqual(restored.chapter2_time, self.g.chapter2_time)
                    self.assertEqual(restored.inventory, self.g.inventory)
            for old in ("held", "ashed", "unclaimed", "placed"):
                with self.subTest(old=old):
                    game = GameManager()
                    game.enter_space("T0")
                    game.solve_puzzle("t0_child_safe")
                    game.add_item("rubbing_paper")
                    if old != "held":
                        game.enter_space("T3")
                    if old in ("unclaimed", "placed"):
                        game.solve_puzzle("t3_time_capsule")
                    if old == "placed":
                        game.scene13_anchor_slots["future"] = "future_fragment"
                    if old != "ashed":
                        game.solve_puzzle("t7_desk_drawer")
                    saves.save_game(game, 1)
                    data = json.loads(path.read_bytes())
                    del data["flower_version"]
                    path.write_text(json.dumps(data), encoding="utf8")
                    before = path.read_bytes()
                    restored = GameManager()
                    self.assertTrue(saves.load_game(restored, 1))
                    self.assertEqual(path.read_bytes(), before)
                    self.assertEqual(restored.t7_fragment_was_acquired(), old == "placed")
                    self.assertEqual(restored.has_item("seed_bag"), old == "unclaimed")
                    restored.enter_space("T7")
                    self.f.build(restored)
                    self.f.open("t7_desk_drawer")
                    if old == "ashed":
                        self.assertEqual(self.f.ui.mode, "dial_password")
                        self.f.set_dial_password("307")
                        self.f.click("confirm")
                        self.f.advance_puzzle_success("t7_desk_drawer")
                    if old != "held":
                        self.f.acknowledge_rewards("rubbing_paper")
                    self.assertEqual(restored.inventory.count("rubbing_paper"), 1)
                    self.assertNotIn("future_fragment", restored.inventory)


class FlowerLoop(TestCase):
    def test_gm_f8_focus_and_isolation(self):
        self.runner = eggs.MainLoopTests()
        self.addCleanup(self.runner.doCleanups)
        self.runner.run_loop(self.frames)

    def frames(self, d):
        yield []
        pygame = flow.pygame
        click, key = self.runner.click, self.runner.key
        yield click(self.runner.last["menu_buttons"]["gm_skip"])
        yield []
        yield click(d["gm_skip_buttons"]["chapters"][2])
        yield []
        cards = {k: r for r, k in d["gm_skip_buttons"]["stages"] if k.startswith("chapter2_flower_")}
        self.assertEqual(len(cards), 6)
        yield click(cards["chapter2_flower_seed"])
        yield []
        yield []
        self.assertTrue(d["gm_trial_mode"])
        d["interaction_controller"].open_object("t3_time_capsule")
        yield []
        yield key(pygame.K_RIGHT)
        yield key(pygame.K_RETURN)
        yield []
        self.assertEqual(d["interaction_ui"].mode, "flower_confirm")
        yield key(pygame.K_ESCAPE)
        yield []
        yield key(pygame.K_F8)
        yield click(d["developer_buttons"]["Chapter 2"])
        yield []
        self.assertTrue(cards.keys() <= d["developer_buttons"].keys())
        yield click(d["developer_buttons"]["chapter2_flower_bloomed"])
        yield []
        yield []
        self.assertTrue(d["game"].flower_reward_ready())
        self.assertFalse(d["game"].chapter2_time.curtains["T7"])
        # 使用前述站位掃描涵蓋的可行走點，由主迴圈處理 E。
        player = d["player"]
        player.rect.center = (327, 138)
        player.position.update(player.rect.topleft)
        player.direction = 2
        yield key(pygame.K_e)
        yield []
        self.assertEqual(d["interaction_ui"].current_object_id, "t7_pot")
        yield key(pygame.K_RIGHT)
        yield key(pygame.K_RETURN)
        yield []
        self.assertEqual(d["interaction_ui"].notification["item_id"], "future_fragment")
        self.assertTrue(d["gm_trial_mode"] and d["game"].chapter3_trial)
        self.assertFalse(d["ending_manager"].path.exists())
        self.assertFalse(any(saves.get_save_path(i).exists() for i in (1, 2, 3)))
