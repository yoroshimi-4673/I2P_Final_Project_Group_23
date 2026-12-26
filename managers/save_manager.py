"""Save, load, and play-time management."""

from dataclasses import asdict
import json
import math
import time
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from managers.game_manager import ANCHOR_FRAGMENT_TARGETS, T3_ASH_ITEMS, reconcile_inventory
from mechanisms.chapter2_time import Chapter2Time, DIARY_PAGES
from mechanisms.chapter3.chapter3_mechanisms import Chapter3Mechanisms, ROOMS
from story.chapter3_story import BAD_END, SNAPSHOT_DICTS, SNAPSHOT_LISTS
from mechanisms.chapter3.counting_game import CountingGame
from story.chapter4_story import (
    B_PENDING, C_MERGE, C_PENDING, C_TIME_LINK, C_TIME_PENDING, C_TIME_REPLY,
    C_TIME_SCENES, C_TIMING_PENDING, C_TIMING_SCENES, C_TIMING, C_TIMING_INTRO,
    C_TIMING_CONFIRMED, C_TRANSFER, C_TIME_RETURN, C_RECEIVED, CROSSROADS,
    LAST_RECORD, FUTURE_REPLY, CALIBRATED_EVENT, TRANSFER_EVENT, REPLY_EVENT,
    ROUTE_A_SCENES, ROUTE_B_SCENES, ROUTE_C_SCENES,
)
from mechanisms.chapter4.lab_investigation import LabInvestigation
from mechanisms.chapter4.echo_branch import EVENTS as ECHO_EVENTS, ITEMS as ECHO_ITEMS, ROOMS as ECHO_ROOMS, EchoBranch
from story.echo_story import DIALOGUE_PROGRESS, ECHO_EXPLORE, ECHO_SCENES
from story.final_story import (C_COORDINATES, C_NINETY, D_PHOTO, D_DOOR, D_SILENCE, D_HIDDEN_END,
                                  D_COMPLETE, ENDINGS_BY_SCENE, FINAL_SCENES, TRUE_SCENES, ZERO_SCENES)
from mechanisms.chapter4.world_coordinates import WorldCoordinates
from mechanisms.chapter4.zero_investigation import PHOTO, ZERO_SCENE, ZERO_SPACE, ZeroInvestigation
from game_states import COORDINATES, ZERO_SILENCE
from mechanisms.chapter4.time_link import TimeLink
from mechanisms.chapter4.timing_calibration import TimingCalibration
from mechanisms.chapter4.day_cycle import DayCycle
from mechanisms.chapter4.memory_doors import MemoryDoors
from mechanisms.chapter4.parkour_manager import ParkourManager
from game_states import CHOICE, COUNTING, DAY_BOARD, DIALOGUE, GAME_OVER, MEMORY_DOORS, PARKOUR, PASSWORD, SPACE, SUCCESS, TIME_LINK, TIMING_CALIBRATION


BASE_DIR = Path(__file__).resolve().parent  # 取得save_manager.py所在的專案根目錄
SAVE_DIR = BASE_DIR / "data" / "saves"
LEGACY_SAVE_PATH = BASE_DIR / "data" / "save.json"
VALID_SAVE_SLOTS = (1, 2, 3)


def get_save_path(slot):
    if type(slot) is not int or slot not in VALID_SAVE_SLOTS:
        raise ValueError("Save slot must be 1, 2, or 3")
    return SAVE_DIR / f"slot_{slot}.json"


def get_thumbnail_path(slot):
    return get_save_path(slot).with_suffix(".png")


def _slot_source(slot):
    path = get_save_path(slot)
    return LEGACY_SAVE_PATH if slot == 1 and not path.exists() else path


def _validate_final(data, scene):
    raw_coords, raw_zero = data.get("world_coordinates"), data.get("zero_investigation")
    if raw_coords is None and raw_zero is None and scene not in FINAL_SCENES:
        if data.get("game_state") in (COORDINATES, ZERO_SILENCE) or data.get("current_space") == ZERO_SPACE:
            raise ValueError("Missing final route progress")
        return
    coords = WorldCoordinates.from_dict(raw_coords)
    if (data.get("chapter4_route") != "C" or scene not in FINAL_SCENES | ECHO_SCENES | {CROSSROADS}
            or coords.intro_completed != (scene != C_NINETY)
            or coords.submitted_coordinate != ("101" if scene in TRUE_SCENES else "000" if scene in ZERO_SCENES else None)):
        raise ValueError("Coordinates do not match the scene")
    if scene in FINAL_SCENES:
        mode = {C_COORDINATES: COORDINATES, ZERO_SCENE: SPACE, D_SILENCE: ZERO_SILENCE}.get(
            scene, SUCCESS if scene in ENDINGS_BY_SCENE else DIALOGUE)
        if data.get("game_state") != mode or data.get("current_space") != (
                ZERO_SPACE if scene in (ZERO_SCENE, D_PHOTO) else None):
            raise ValueError("Invalid final scene state")
        complete = scene in ENDINGS_BY_SCENE
        if (complete != ("chapter_4_completed" in data.get("story_events", []))
                or complete != (data.get("chapter", 0) == 4)):
            raise ValueError("Invalid final ending completion")
    late_zero = {ZERO_SCENE, D_PHOTO, D_DOOR, D_SILENCE, D_HIDDEN_END, D_COMPLETE}
    if scene not in late_zero:
        if raw_zero is not None:
            raise ValueError("Unexpected ward progress")
        return
    state = ZeroInvestigation.from_dict(raw_zero)
    inventory, discovered, events = (data.get(key, []) for key in ("inventory", "discovered_items", "story_events"))
    photo_done = state.photo_phase == "complete"
    silence_done = scene in (D_HIDDEN_END, D_COMPLETE)
    # 照片、開門與沉默均需對應正式節點
    if ((state.photo_phase == "playing") != (scene == D_PHOTO)
            or state.door_opened != (scene in late_zero - {ZERO_SCENE, D_PHOTO})
            or any((PHOTO in values) != photo_done for values in (inventory, discovered))
            or ("zero_photo_obtained" in events) != photo_done
            or ("zero_observation_cue" in events) != silence_done
            or (state.silence == 3) != silence_done
            or (state.silence and scene not in (D_SILENCE, D_HIDDEN_END, D_COMPLETE))):
        raise ValueError("Ward progress does not match the scene")


def _validate_echo(data, scene):
    saved = data.get("echo_branch")
    inventory, discovered, events = (data.get(key, []) for key in ("inventory", "discovered_items", "story_events"))
    if saved is None:
        if (scene in ECHO_SCENES or data.get("current_space") in ECHO_ROOMS
                or any(value in inventory or value in discovered or value + "_obtained" in events
                       for value in ECHO_ITEMS.values()) or any(value in events for value in ECHO_EVENTS.values())):
            raise ValueError("Missing echo branch progress")
        return
    echo = EchoBranch.from_dict(saved)
    space = data.get("current_space")
    if scene == ECHO_EXPLORE:
        valid_scene = space in ECHO_ROOMS and echo.contains(space, ECHO_ROOMS[space][0])
    elif scene == CROSSROADS:
        valid_scene = echo.completed
    else:
        valid_scene = DIALOGUE_PROGRESS.get(scene) == echo.progress
    # 道具與事件必須符合已完成的因果節點
    if (data.get("chapter4_route") != "C" or not valid_scene
            or any((item in inventory) != (echo.progress >= step)
                   or (item in discovered) != (echo.progress >= step)
                   or (item + "_obtained" in events) != (echo.progress >= step)
                   for step, item in ECHO_ITEMS.items())
            or any((event in events) != (echo.progress >= step) for step, event in ECHO_EVENTS.items())):
        raise ValueError("Echo branch does not match the scene")


def _validate_t7_board(board):
    if board is None:
        return
    if not isinstance(board, list) or len(board) != 28:
        raise ValueError("Invalid T7 board size")
    endpoints = {(4, 0): ("start", 1), (0, 9): ("end", 3)}
    seen = set()
    for tile in board:
        if not isinstance(tile, dict):
            raise ValueError("Invalid T7 tile")
        row, col, rotation = tile.get("row"), tile.get("col"), tile.get("rotation")
        if (type(row) is not int or not 0 <= row < 5 or type(col) is not int or not 0 <= col < 10
                or type(rotation) is not int or not 0 <= rotation < 4 or (row, col) in seen):
            raise ValueError("Invalid T7 position or rotation")
        seen.add((row, col))
        kind = tile.get("type")
        if (row, col) in endpoints:
            if (kind, rotation) != endpoints[row, col]:
                raise ValueError("Invalid T7 endpoint")
        elif kind not in ("straight", "corner", "T", "cross"):
            raise ValueError("Invalid T7 tile type")
        if tile.get("rotatable", True) is not (kind not in ("start", "end", "cross")):
            raise ValueError("Invalid T7 rotation lock")
    if not seen.issuperset(endpoints):
        raise ValueError("Missing T7 endpoint")


def _check_slots(progress):
    slots = progress.get("scene13_anchor_slots", {})
    if not isinstance(slots, dict) or any(slot not in ANCHOR_FRAGMENT_TARGETS.values() or
           (item is not None and ANCHOR_FRAGMENT_TARGETS.get(item) != slot)
           for slot, item in slots.items()):
        raise ValueError("Invalid fragment placement")


def _restore_inventory(progress, chapter, palm=False):
    _check_slots(progress)
    inventory = progress.setdefault("inventory", [])
    found = progress.setdefault("discovered_items", inventory.copy())
    events = progress.setdefault("story_events", [])
    if (palm or "d_palm" in inventory or "d_palm" in found) and "palm_evidence" not in events:
        events.append("palm_evidence")
    reconcile_inventory(inventory, found, progress.get("scene13_anchor_slots", {}), chapter)


def _migrate_inventory(data):
    scene = data.get("current_scene") or ""
    room = data.get("current_space")
    events = data.get("story_events", [])
    if scene != "chapter_3_end" and (scene.startswith("chapter_4_") or data.get("chapter4_route")
                                     or "chapter_3_completed" in events):
        chapter = 4
    elif (room in ROOMS or scene.startswith(("scene_15", "scene_16", "scene_17", "scene_18", "scene_19", "chapter_3_"))
          or (room not in ("T3", "T0", "T7", "CH2_CORRIDOR") and "chapter_2_completed" in events
              and scene != "chapter_2_end")):
        chapter = 3
    elif room in ("T3", "T0", "T7", "CH2_CORRIDOR") or "t0_unlocked" in events:
        chapter = 2
    else:
        chapter = 1
    _restore_inventory(data, 1, chapter >= 3 and scene != "scene_15")
    if data.get("chapter3_retry"):
        _restore_inventory(data["chapter3_retry"]["progress"], 3, True)
    return chapter


def _read_slot(path):
    with path.open(encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, dict) or not data.keys() & {"game_state", "current_scene", "solved_puzzles"}:
        raise ValueError("Invalid save data")
    _validate_t7_board(data.get("t7_circuit_board"))
    if "chapter2_time" in data:
        Chapter2Time.from_dict(data["chapter2_time"])
    for key in ("inventory", "discovered_items", "knowledge", "unlocked_objects",
                "inspected_objects", "solved_puzzles", "story_events"):
        if key in data and not isinstance(data[key], list):
            raise ValueError(f"Invalid save field: {key}")
    for key in ("puzzle_attempts", "scene13_anchor_slots", "player", "hotbar", "session", "save_metadata"):
        if key in data and not isinstance(data[key], dict):
            raise ValueError(f"Invalid save field: {key}")
    if "game_state" in data and data["game_state"] not in (SPACE, PASSWORD, DIALOGUE, CHOICE, COUNTING, MEMORY_DOORS, PARKOUR, GAME_OVER, SUCCESS, DAY_BOARD, TIME_LINK, TIMING_CALIBRATION, COORDINATES, ZERO_SILENCE):
        raise ValueError("Invalid saved game state")
    for key in ("current_scene", "current_space"):
        if data.get(key) is not None and not isinstance(data[key], str):
            raise ValueError(f"Invalid save field: {key}")
    if type(data.get("chapter", 0)) is not int:
        raise ValueError("Invalid chapter")
    if any(type(value) is not int for value in data.get("puzzle_attempts", {}).values()):
        raise ValueError("Invalid puzzle attempts")
    for key in ("x", "y", "width", "height"):
        value = data.get("player", {}).get(key)
        if value is not None and (type(value) is not int or not -(2**31) <= value < 2**31):
            raise ValueError("Invalid player rectangle")
    direction = data.get("player", {}).get("direction")
    if direction is not None and (type(direction) is not int or not 0 <= direction <= 3):
        raise ValueError("Invalid saved player direction")
    if any(type(data.get("hotbar", {}).get(key, 0)) is not int for key in ("selected_slot", "offset")):
        raise ValueError("Invalid hotbar state")
    for value in (data.get("play_time", 0), data.get("save_metadata", {}).get("play_time", 0)):
        if type(value) not in (int, float) or not 0 <= value <= 2**53 or not math.isfinite(value):
            raise ValueError("Invalid play time")
    parkour = data.get("parkour")
    if parkour is not None:
        ParkourManager.from_dict(parkour)
    doors = data.get("memory_doors")
    if doors is not None:
        MemoryDoors.from_dict(doors)
    counting = data.get("counting")
    if counting is not None:
        CountingGame.from_save(counting)
    route = data.get("chapter4_route")
    if route is not None and route not in ("A", "B", "C"):
        raise ValueError("Invalid chapter four route")
    day = data.get("day_cycle")
    if day is not None:
        if route != "B":
            raise ValueError("Day cycle requires route B")
        DayCycle.from_dict(day)
    elif data.get("current_scene") in ROUTE_B_SCENES - {B_PENDING} or data.get("game_state") == DAY_BOARD:
        raise ValueError("Missing day cycle progress")
    lab = data.get("lab_investigation")
    scene = data.get("current_scene")
    # 水世界屬第三章終止場景，不需要第四章的路線資料。
    water = "ending_water_world" in data.get("story_events", [])
    if (scene == "c3_water_ending" or water != (scene == "water_world_end")
            or water and (data.get("game_state") != SUCCESS or data.get("current_space") is not None
                          or route is not None or data.get("chapter") not in (2, 3)
                          or "chapter_4_completed" in data["story_events"])):
        raise ValueError("Invalid water ending")
    _check_slots(data)
    _validate_final(data, scene)
    final_scene = scene in FINAL_SCENES
    if final_scene:
        scene = CROSSROADS  # 最終分支沿用分岔前的完整前置驗證
    if lab is not None:
        if route != "C" or scene not in ROUTE_C_SCENES - {C_PENDING}:
            raise ValueError("Lab investigation requires route C")
        state = LabInvestigation.from_dict(lab)
        if state.palm_read != (scene in C_TIME_SCENES | ECHO_SCENES | {C_MERGE, C_TIME_PENDING}):
            raise ValueError("Lab investigation does not match the scene")
    elif scene in ROUTE_C_SCENES - {C_PENDING}:
        raise ValueError("Missing lab investigation")
    time_link = data.get("time_link")
    link = None
    if time_link is not None:
        if route != "C" or scene not in C_TIME_SCENES | ECHO_SCENES:
            raise ValueError("Time link requires route C")
        link = TimeLink.from_dict(time_link)
        expected_state = {
            C_TIME_LINK: TIME_LINK, C_TIME_REPLY: DIALOGUE, C_TIMING_PENDING: SUCCESS,
            C_TIMING_INTRO: DIALOGUE, C_TIMING: TIMING_CALIBRATION, C_TIMING_CONFIRMED: DIALOGUE,
            C_TRANSFER: DIALOGUE, C_TIME_RETURN: TIME_LINK, C_RECEIVED: DIALOGUE, CROSSROADS: SPACE,
        }.get(scene, SPACE if scene == ECHO_EXPLORE else DIALOGUE)
        # 跨日回信階段須對應存檔旗標
        received = scene in (C_RECEIVED, CROSSROADS) or scene in ECHO_SCENES
        expected_era = "present" if scene in (C_TIME_RETURN, C_RECEIVED, CROSSROADS) else "future"
        if scene in ECHO_SCENES:
            expected_era = "present"
        space = data.get("current_space")
        if scene == ECHO_EXPLORE:
            valid_space = space in ECHO_ROOMS
        else:
            valid_space = space == {"echo_recording": "E3_WARD", CROSSROADS: "C4_LAB"}.get(scene)
        if (link.queued != (scene != C_TIME_LINK) or link.received != received
                or (link.queued and link.era != expected_era)
                or (not final_scene and (data.get("game_state") != expected_state or not valid_space))
                or data.get("chapter", 0) < 3 or "chapter_3_completed" not in data.get("story_events", [])):
            raise ValueError("Time link does not match the scene")
    elif scene in C_TIME_SCENES | ECHO_SCENES or data.get("game_state") == TIME_LINK:
        raise ValueError("Missing time link progress")
    calibration = data.get("timing_calibration")
    if scene in C_TIMING_SCENES | ECHO_SCENES:
        timing = TimingCalibration.from_dict(calibration)
        transferred = scene in (C_TRANSFER, C_TIME_RETURN, C_RECEIVED, CROSSROADS) or scene in ECHO_SCENES
        inventory, discovered, events = (data.get(key, []) for key in ("inventory", "discovered_items", "story_events"))
        # 劇情、所得道具與機關進度須一致
        if (timing.transferred != transferred or (transferred and link is None)
                or (scene == C_TIMING_INTRO and timing.to_dict() != TimingCalibration().to_dict())
                or (scene == C_TIMING_CONFIRMED and (not timing.confirmed or timing.confirmation_dialogue_done))
                or (scene == C_TIMING and timing.confirmed != timing.confirmation_dialogue_done)
                or any((item in inventory) != expected or (item in discovered) != expected
                       for item, expected in ((LAST_RECORD, transferred), (FUTURE_REPLY, link.received)))
                or any((event in events) != expected for event, expected in
                       ((CALIBRATED_EVENT, timing.confirmed), (TRANSFER_EVENT, transferred), (REPLY_EVENT, link.received)))):
            raise ValueError("Calibration does not match the scene")
    elif calibration is not None or data.get("game_state") == TIMING_CALIBRATION:
        raise ValueError("Unexpected calibration progress")
    _validate_echo(data, scene)
    retry = data.get("chapter3_retry")
    if retry is not None:
        if not isinstance(retry, dict):
            raise ValueError("Invalid chapter three checkpoint")
        progress, timer, state = retry.get("progress"), retry.get("collapse"), retry.get("mechanisms")
        if (retry.get("scene") != "scene_18_choice" or retry.get("choice_id") != "scene_18_choice"
                or type(retry.get("gm_trial")) is not bool or not isinstance(progress, dict)
                or any(not isinstance(progress.get(key), list) for key in SNAPSHOT_LISTS)
                or any(not isinstance(progress.get(key), dict) for key in SNAPSHOT_DICTS)
                or not isinstance(timer, dict) or type(timer.get("paused")) is not bool
                or type(timer.get("remaining")) not in (int, float) or not 0 <= timer["remaining"] <= 2**31
                or not isinstance(state, dict) or set(state) != set(asdict(Chapter3Mechanisms()))
                or any(type(state[key]) is not bool for key in ("drain_open", "tank_drained", "tap_open"))
                or type(state.get("explore_seconds")) not in (int, float)
                or not 0 <= state["explore_seconds"] <= 2**53):
            raise ValueError("Invalid chapter three checkpoint")
        _check_slots(progress)
    mechanisms = data.get("chapter3_mechanisms")
    if mechanisms is not None:
        keys = ("drain_open", "tank_drained", "tap_open")
        if (not isinstance(mechanisms, dict)
                or any(type(mechanisms.get(key)) is not bool for key in keys)
                or type(mechanisms.get("explore_seconds")) not in (int, float)
                or not 0 <= mechanisms["explore_seconds"] <= 2**53):
            raise ValueError("Invalid chapter three mechanisms")
    collapse = data.get("collapse")
    if collapse is not None and (
        not isinstance(collapse, dict)
        or type(collapse.get("remaining")) not in (int, float)
        or not 0 <= collapse["remaining"] <= 2**31
        or type(collapse.get("paused")) is not bool
    ):
        raise ValueError("Invalid collapse countdown")
    session = data.get("session", {})
    for field, label in (("screen_size", "screen size"), ("player_viewport_size", "player viewport size")):
        size = session.get(field)
        if size is not None and (
            not isinstance(size, list) or len(size) != 2
            or any(type(value) is not int or not 1 <= value <= 16384 for value in size)
        ):
            raise ValueError(f"Invalid saved {label}")
    dialogue = session.get("dialogue")
    if dialogue is not None and (
        not isinstance(dialogue, dict)
        or not isinstance(dialogue.get("id"), str)
        or not isinstance(dialogue.get("lines"), list)
        or not dialogue["lines"]
        or any(not isinstance(line, dict) for line in dialogue["lines"])
        or type(dialogue.get("index")) is not int
        or not 0 <= dialogue["index"] < len(dialogue["lines"])
        or type(dialogue.get("visible_characters")) is not int
    ):
        raise ValueError("Invalid saved dialogue")
    if dialogue is not None and "display_length" in dialogue:
        if type(dialogue["display_length"]) is not int or not 0 <= dialogue["display_length"] <= 100000:
            raise ValueError("Invalid saved dialogue length")
    if dialogue is not None and "page_start" in dialogue:
        start = dialogue["page_start"]
        text = dialogue["lines"][dialogue["index"]].get("text", "")
        # EN-01 saved translated offsets alongside source lines, without a length.
        if (type(start) is int and isinstance(text, str) and start > len(text)
                and "display_length" not in dialogue):
            from localization import english
            dialogue["display_length"] = len(english(text))
        if (type(start) is not int or not isinstance(text, str)
                or not 0 <= start <= min(dialogue.get("display_length", len(text)), dialogue["visible_characters"])):
            raise ValueError("Invalid saved dialogue page")
    return data


def _metadata(data, slot, saved_at, thumbnail=None):
    space = data.get("current_space")
    data_dir = BASE_DIR.parent / "data"
    try:
        levels = json.loads((data_dir / "levels.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        levels = {}
    space_name = levels.get(space, {}).get("name")
    if space and not space_name:
        try:
            layout = json.loads((data_dir / "ui_layout.json").read_text(encoding="utf-8"))
            space_name = layout["spaces"].get(space, {}).get("background", {}).get("label")
        except (OSError, ValueError):
            pass
    chapter = data.get("chapter", 0)
    return {
        "slot": slot,
        "saved_at": saved_at,
        "chapter": chapter,
        "chapter_name": "Chapter 2" if chapter >= 2 else "Chapter 1",
        "space": space,
        "space_name": space_name or space or data.get("current_scene") or "未知區域",
        "play_time": data.get("play_time", 0),
        "thumbnail": thumbnail,
    }


def _slot_metadata(data, slot, path):
    metadata = data.get("save_metadata")
    if metadata and metadata.get("saved_at"):
        return metadata
    saved_at = datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds")
    return {**metadata, "saved_at": saved_at} if metadata else _metadata(data, slot, saved_at)


def get_save_slot_info(slot):
    path = _slot_source(slot)
    info = {"slot": slot, "exists": False, "status": "NO DATA",
            "metadata": None, "thumbnail_path": None}
    try:
        data = _read_slot(path)
        metadata = _slot_metadata(data, slot, path)
    except FileNotFoundError:
        return info
    except (OSError, ValueError, TypeError):
        return {**info, "status": "CORRUPTED"}

    thumbnail = get_thumbnail_path(slot)
    return {**info, "exists": True, "status": "DATA", "metadata": metadata,
            "current_scene": data.get("current_scene"), "current_space": data.get("current_space"),
            "chapter": data.get("chapter"), "game_state": data.get("game_state"),
            "chapter2_time": data.get("chapter2_time"),
            "story_events": data.get("story_events", []), "inventory": data.get("inventory", []),
            "chapter3_mechanisms": data.get("chapter3_mechanisms"),
            "thumbnail_path": thumbnail if metadata.get("thumbnail") == thumbnail.name and thumbnail.is_file() else None}


def _write_slot(path, data, screenshot_surface, *, validate=False):
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=SAVE_DIR, suffix=".json.tmp", delete=False) as file:
        staged_json = Path(file.name)
    staged_png = None
    thumbnail_path = path.with_suffix(".png")
    previous_thumbnail = None
    try:
        staged_json.write_text(json.dumps(data, ensure_ascii=False, indent=4), encoding="utf-8")
        if validate:
            _read_slot(staged_json)
        if screenshot_surface is not None:
            import pygame

            width, height = screenshot_surface.get_size()
            ratio = min(320 / width, 240 / height, 1)
            thumbnail = pygame.transform.smoothscale(
                screenshot_surface, (max(1, round(width * ratio)), max(1, round(height * ratio)))
            )
            with NamedTemporaryFile(dir=SAVE_DIR, suffix=".png", delete=False) as file:
                staged_png = Path(file.name)
            pygame.image.save(thumbnail, staged_png)
            try:
                previous_thumbnail = thumbnail_path.read_bytes()
            except FileNotFoundError:
                pass
            staged_png.replace(thumbnail_path)
        try:
            staged_json.replace(path)
        except OSError:
            if screenshot_surface is not None:
                if previous_thumbnail is None:
                    thumbnail_path.unlink(missing_ok=True)
                else:
                    staged_png.write_bytes(previous_thumbnail)
                    staged_png.replace(thumbnail_path)
            raise
    finally:
        staged_json.unlink(missing_ok=True)
        if staged_png is not None:
            staged_png.unlink(missing_ok=True)


LEGACY_PUZZLE_ID_MAP = {
    "password_panel": (
        "chapter1_password"
    )
}


def migrate_legacy_puzzle_state(
    save_data
):
    """將舊版Puzzle物件編號轉成新的Puzzle編號。"""

    solved_puzzles = list(
        save_data.get(
            "solved_puzzles",
            []
        )
    )

    migrated_solved = []

    for puzzle_id in solved_puzzles:

        new_id = (
            LEGACY_PUZZLE_ID_MAP.get(
                puzzle_id,
                puzzle_id
            )
        )

        if new_id not in migrated_solved:

            migrated_solved.append(
                new_id
            )

    puzzle_attempts = dict(
        save_data.get(
            "puzzle_attempts",
            {}
        )
    )

    migrated_attempts = {}

    for puzzle_id, remaining in (
        puzzle_attempts.items()
    ):

        new_id = (
            LEGACY_PUZZLE_ID_MAP.get(
                puzzle_id,
                puzzle_id
            )
        )

        if new_id in migrated_attempts:

            migrated_attempts[
                new_id
            ] = min(
                migrated_attempts[
                    new_id
                ],
                remaining
            )

        else:

            migrated_attempts[
                new_id
            ] = remaining

    save_data[
        "solved_puzzles"
    ] = migrated_solved

    save_data[
        "puzzle_attempts"
    ] = migrated_attempts

    return save_data


def save_game(
    game,
    slot,
    player=None,
    hotbar_controller=None,
    screenshot_surface=None,
    *,
    session=None,
    validate=False,
    autosave_enabled=None,
):  # 將目前所有重要遊戲狀態寫入JSON存檔
    if getattr(game, "demo_mode", False):
        raise ValueError("Demo sessions cannot be saved")
    if game.game_state == GAME_OVER or (game.game_state == PASSWORD
            and game.puzzle_attempts.get("anchor_age_verification") == 0
            and not game.anchor_verification_complete()):
        raise ValueError("Cannot overwrite a checkpoint with a failed challenge")
    if getattr(game, "egg_save_locked", False):
        raise ValueError("Saving is disabled for this Easter egg session")
    path = get_save_path(slot)
    save_data = {
    "game_state": game.game_state,
    "current_scene": game.current_scene,
    "current_space": game.current_space,

    "inventory": game.inventory,
    "chapter2_time": game.chapter2_time.to_dict(),
    "flower_version": 2,
    "discovered_items": game.discovered_items,
    "knowledge": game.knowledge,

    "unlocked_objects": game.unlocked_objects,
    "inspected_objects": game.inspected_objects,
    "solved_puzzles": game.solved_puzzles,
    "t7_circuit_board": game.t7_circuit_board,

    "story_events": game.story_events,

    "puzzle_attempts": game.puzzle_attempts,
    "scene13_anchor_slots": game.scene13_anchor_slots,  # 保存已固定於時間凹槽的碎片

    "chapter": game.chapter,
    "game_over_reason": game.game_over_reason,

    "play_time": game.get_play_time(),

    "player": {
        "x": player.rect.x if player else None,
        "y": player.rect.y if player else None,
        "width": player.rect.width if player else None,
        "height": player.rect.height if player else None,
        "direction": getattr(player, "direction", None)  # 記錄角色離開場景前的面向
    },

    "hotbar": {
        "selected_slot": (
            hotbar_controller.selected_slot
            if hotbar_controller
            else 0
        ),
        "offset": (
            hotbar_controller.offset
            if hotbar_controller
            else 0
        )
    }
}
    if game.parkour is not None:
        save_data["parkour"] = game.parkour.to_dict()  # 儲存區段檢查點而非即時座標
    if game.current_scene in ROUTE_A_SCENES:
        save_data["memory_doors"] = game.memory_doors.to_dict()  # 記憶門進度以識別碼保存
    if game.day_cycle is not None:
        save_data["day_cycle"] = game.day_cycle.to_dict()  # 保存重置前後的病房狀態
    if game.lab_investigation is not None:
        save_data["lab_investigation"] = game.lab_investigation.to_dict()  # 只保存調查識別碼與掌心進度
    if game.time_link is not None:
        save_data["time_link"] = game.time_link.to_dict()
    if game.timing_calibration is not None:
        save_data["timing_calibration"] = game.timing_calibration.to_dict()
    if game.echo_branch is not None:
        save_data["echo_branch"] = game.echo_branch.to_dict()
    if game.world_coordinates is not None:
        save_data["world_coordinates"] = game.world_coordinates.to_dict()
    if game.zero_investigation is not None:
        save_data["zero_investigation"] = game.zero_investigation.to_dict()
    if game.counting is not None:
        save_data["counting"] = asdict(game.counting)
    if game.chapter4_route is not None:
        save_data["chapter4_route"] = game.chapter4_route
    if game.chapter3_retry is not None:
        save_data["chapter3_retry"] = game.chapter3_retry
    if game.current_space in ROOMS or game.current_scene == "water_world_end" or game.has_event("d_white_door_opened"):
        save_data["chapter3_mechanisms"] = asdict(game.chapter3_mechanisms)
    if game.collapse.remaining is not None:
        save_data["collapse"] = {"remaining": game.collapse.remaining, "paused": game.collapse.paused}
    if session is not None:
        save_data["session"] = session
    if game.current_scene == BAD_END:
        # 只改寫序列化副本，取消或寫入失敗時保留結局畫面。
        retry = game.chapter3_retry
        if not retry or retry["gm_trial"] or game.chapter3_trial or game.demo_mode:
            raise ValueError("無法儲存分支點")
        save_data.update({key: retry["progress"][key] for key in (*SNAPSHOT_LISTS, *SNAPSHOT_DICTS)})
        save_data.update(game_state=CHOICE, current_scene=retry["scene"], current_space=None,
                         chapter3_mechanisms=retry["mechanisms"], collapse=retry["collapse"],
                         player=dict.fromkeys(save_data["player"]), hotbar={"offset": 0, "selected_slot": 0})
        for key in ("counting", "chapter4_route", "session"):
            save_data.pop(key, None)
        screenshot_surface = None
        validate = True
    thumbnail = get_thumbnail_path(slot).name if screenshot_surface is not None else None
    save_data["save_metadata"] = _metadata(
        save_data, slot, datetime.now().isoformat(timespec="microseconds"), thumbnail
    )
    if type(autosave_enabled) is bool:
        save_data["save_metadata"]["autosave_enabled"] = autosave_enabled
    _write_slot(path, save_data, screenshot_surface, validate=validate)
    return save_data["save_metadata"]


def restore_time_items(game, *, legacy, old_rewards):
    """讀檔不是進房。先完成舊版提前解鎖修復，再推斷缺少的來源紀錄。"""
    state = game.chapter2_time
    if game.has_event("t3_capsule_opened") or game.is_puzzle_solved("t3_time_capsule"):
        state.capsule_open = True
    if (game.has_discovered_item("future_fragment") or game.has_item("future_fragment")
            or game.scene13_anchor_slots.get("future") == "future_fragment"):
        state.future_fragment_acquired = True
    if game.is_puzzle_solved("t0_diary_restore"):
        state.consumed.update(DIARY_PAGES)
    if legacy and game.has_event("t3_items_turned_to_ash"):
        state.ashed.update(item for item in T3_ASH_ITEMS if game.has_discovered_item(item))
    if old_rewards and not game.chapter2_is_complete():
        # 舊抽屜已開啟時僅提供重取，不發第二張紙或重跑密碼。
        if game.is_puzzle_solved("t7_desk_drawer") and not game.has_item("rubbing_paper"):
            state.ashed.add("rubbing_paper")
        if state.capsule_open:
            game.complete_event("t3_time_capsule_found")
            game.complete_event("t3_capsule_opened")
            if not state.planted and not state.future_fragment_acquired:
                game.add_item("seed_bag")
        if state.future_fragment_acquired and not game.has_item("future_fragment") and not game.scene13_anchor_slots["future"]:
            game.add_item("future_fragment")
    state.consumed.difference_update(game.inventory)
    state.ashed.difference_update(game.inventory, state.consumed)


def repair_chapter2_progress(game, session, *, old_rewards=True):
    """修復舊版提前開啟過去房門造成的道具損失。"""
    if game.chapter2_is_complete():
        return session

    unlock_events = ("t7_completed", "t3_unlocked")
    legacy_unlock = any(game.has_event(event) for event in unlock_events)

    if game.t7_requirements_met():
        if legacy_unlock:
            for event in unlock_events:
                game.complete_event(event)
        return session

    game.story_events[:] = [event for event in game.story_events if event not in unlock_events]
    if game.has_event("t3_items_turned_to_ash") and not game.has_event("t3_ash_repair_pending"):
        recovery_evidence = {
            "rubbing_paper": not game.t7_rubbing_is_complete() and (
                game.has_discovered_item("rubbing_paper") or game.is_puzzle_solved(
                    "t0_child_safe" if old_rewards else "t7_desk_drawer")),
            "pencil": not game.t7_rubbing_is_complete() and (
                game.has_discovered_item("pencil") or game.is_puzzle_solved("t0_bedside_drawer")),
            "t7_letter": not game.t7_letter_is_read() and game.has_discovered_item("t7_letter"),
        }
        for item in T3_ASH_ITEMS:
            if (recovery_evidence[item] and not game.has_item(item)
                    and item not in game.chapter2_time.consumed and item not in game.chapter2_time.ashed):
                game.add_item(item)  # 僅補回曾合法取得的必要物品
        game.complete_event("t3_ash_repair_pending")  # 下次合法進房補做化灰流程

    dialogue = session.get("dialogue") or {}
    if dialogue.get("id") in ("scene_11_fragment", "time_door_T3", "scene_12_warning"):
        if dialogue.get("id") != "time_door_T3" or dialogue.get("after_action") == "request_t3_from_door":
            session = dict(session)
            session.pop("dialogue")  # 移除舊檔排定的過早解鎖對話
            if game.game_state == DIALOGUE and game.current_space is not None:
                game.game_state = SPACE
    return session


def load_game(
    game,
    slot,
    player=None,
    hotbar_controller=None,
    *,
    restored_session=None,
    restored_metadata=None,
):  # 從存檔讀取資料並恢復GameManager狀態
    if getattr(game, "demo_mode", False):
        return False
    path = _slot_source(slot)
    try:
        save_data = migrate_legacy_puzzle_state(_read_slot(path))
        inventory_chapter = _migrate_inventory(save_data)
        if restored_metadata is not None:
            restored_metadata.update(_slot_metadata(save_data, slot, path))

    except (OSError, ValueError, TypeError):  # 沒有存檔或JSON損壞時視為無有效存檔
        return False

    game.game_state = save_data.get(
        "game_state",
        game.game_state
    )

    game.current_scene = save_data.get(
        "current_scene",
        "intro"
    )  # 恢復目前進行到的劇情場景

    game.current_space = save_data.get(
        "current_space",
        None
    )

    # 謎題介面暫存不存檔，讀取後回探索重新開啟
    if game.game_state == PASSWORD and game.current_space is not None:
        game.game_state = SPACE

    game.inventory = save_data.get(
        "inventory",
        []
    )

    game.discovered_items = save_data.get(
        "discovered_items",
        game.inventory.copy()
    )  # 舊存檔沒有此欄時直接由背包補建圖鑑

    game.knowledge = save_data.get(
        "knowledge",
        []
    )  # 舊存檔沒有knowledge時自動使用空清單

    game.unlocked_objects = save_data.get(
        "unlocked_objects",
        []
    )

    game.inspected_objects = save_data.get(
        "inspected_objects",
        []
    )

    game.t7_circuit_board = save_data.get("t7_circuit_board")
    game.solved_puzzles = save_data.get(
        "solved_puzzles",
        []
    )

    game.puzzle_attempts = save_data.get(
        "puzzle_attempts",
        {}
    )  # 恢復各個謎題自己的剩餘嘗試次數

    loaded_anchor_slots = save_data.get("scene13_anchor_slots", {})  # 舊存檔缺少此欄位仍可正常載入
    game.scene13_anchor_slots.clear()
    game.scene13_anchor_slots.update({"past": None, "present": None, "future": None})
    game.scene13_anchor_slots.update(loaded_anchor_slots)  # 保留原字典參照供控制器使用

    game.story_events = save_data.get(
        "story_events",
        []
    )  # 恢復已經發生的重要劇情事件紀錄

    # 舊存檔可能只有解謎紀錄，出口門現在也需要完成事件。
    if game.is_puzzle_solved("chapter1_password"):
        game.complete_event("chapter1_password_solved")
    elif game.has_event("chapter1_password_solved"):
        game.solve_puzzle("chapter1_password")  # 保留僅記錄解鎖事件的舊檔進度

    game.chapter = save_data.get(
        "chapter",
        0
    )
    game.chapter2_time = (Chapter2Time.from_dict(save_data["chapter2_time"])
                          if "chapter2_time" in save_data else Chapter2Time())
    old_rewards = save_data.get("flower_version") != 2
    session = repair_chapter2_progress(game, save_data.get("session", {}), old_rewards=old_rewards)
    restore_time_items(game, legacy="chapter2_time" not in save_data, old_rewards=old_rewards)
    game.prepare_inventory(inventory_chapter)

    game.game_over_reason = save_data.get(
        "game_over_reason",
        None
    )

    # 舊檔可能存到最後白牆確認前，不能回到零次機會的輸入框。
    if (game.game_state == SPACE and game.puzzle_attempts.get("anchor_age_verification") == 0
            and not game.anchor_verification_complete() and game.current_space == "CH2_CORRIDOR"):
        game.game_state = GAME_OVER
        game.game_over_reason = "white_wall_consumed_corridor"

    game.play_time = save_data.get(
        "play_time",
        0
    )

    player_data = save_data.get(
        "player",
        {}
    )

    if player is not None:

        player_x = player_data.get("x")
        player_y = player_data.get("y")

        player_width = player_data.get(
            "width"
        )

        player_height = player_data.get(
            "height"
        )

        if (
            player_width is not None
            and player_height is not None
        ):
            # 恢復存檔時的角色碰撞尺寸
            player.rect.size = (
                player_width,
                player_height
            )

        if (
            player_x is not None
            and player_y is not None
        ):
            # 恢復角色當時所在的位置
            player.rect.topleft = (
                player_x,
                player_y
            )

            # 同步角色移動使用的浮點座標
            player.position.update(
                player_x,
                player_y
            )

        direction = player_data.get("direction")
        if direction is not None:
            player.direction = direction  # 先還原面向再重設走路動畫
        player.cancel_mouse_movement()

    hotbar_data = save_data.get(
        "hotbar",
        {}
    )

    if hotbar_controller is not None:

        hotbar_controller.selected_slot = (
            hotbar_data.get(
                "selected_slot",
                0
            )
        )

        hotbar_controller.offset = (
            hotbar_data.get(
                "offset",
                0
            )
        )

        # selected_item可由目前格子重新取得
        hotbar_controller.selected_item = None

    # 舊病房存檔沿用未操作的安全初始狀態
    parkour = save_data.get("parkour")
    game.parkour = ParkourManager.from_dict(parkour) if parkour is not None else None
    doors = save_data.get("memory_doors")
    day = save_data.get("day_cycle")
    game.day_cycle = DayCycle.from_dict(day) if day is not None else None
    lab = save_data.get("lab_investigation")
    game.lab_investigation = LabInvestigation.from_dict(lab) if lab is not None else None
    link = save_data.get("time_link")
    game.time_link = TimeLink.from_dict(link) if link is not None else None
    timing = save_data.get("timing_calibration")
    game.timing_calibration = TimingCalibration.from_dict(timing) if timing is not None else None
    echo = save_data.get("echo_branch")
    game.echo_branch = EchoBranch.from_dict(echo) if echo is not None else None
    coordinates = save_data.get("world_coordinates")
    zero = save_data.get("zero_investigation")
    game.world_coordinates = WorldCoordinates.from_dict(coordinates) if coordinates is not None else None
    game.zero_investigation = ZeroInvestigation.from_dict(zero) if zero is not None else None
    game.memory_doors = (None if save_data.get("chapter4_route") in ("B", "C") else
                         MemoryDoors.from_dict(doors) if doors is not None else MemoryDoors())
    saved_counting = save_data.get("counting")
    game.counting = CountingGame.from_save(saved_counting) if saved_counting is not None else None
    game.chapter4_route = save_data.get("chapter4_route")
    game.chapter3_retry = save_data.get("chapter3_retry")
    game.chapter3_trial = False
    game.egg_save_locked = False
    mechanisms = save_data.get("chapter3_mechanisms", {})
    game.chapter3_mechanisms = Chapter3Mechanisms(
        **{key: mechanisms[key] for key in asdict(Chapter3Mechanisms()) if key in mechanisms}
    )
    collapse = save_data.get("collapse")
    game.collapse.remaining = None
    game.collapse.paused = True
    if collapse is not None:
        game.collapse.start(collapse["remaining"], paused=collapse["paused"])

    game.session_start = time.time()  # 重新開始計算本次啟動後新增的遊玩時間

    if restored_session is not None:
        restored_session.update(session)
        restored_session["has_player_position"] = all(
            player_data.get(key) is not None for key in ("x", "y")
        )

    return True


def delete_save(slot):
    get_save_path(slot).unlink(missing_ok=True)
    get_thumbnail_path(slot).unlink(missing_ok=True)


def reset_save(slot):
    path = get_save_path(slot)
    get_thumbnail_path(slot).unlink(missing_ok=True)
    if slot == 1:
        LEGACY_SAVE_PATH.unlink(missing_ok=True)
    path.unlink(missing_ok=True)
