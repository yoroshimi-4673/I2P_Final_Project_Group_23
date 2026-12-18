"""Read-only observations of successful operations, sampled at input/update boundaries."""
from math import ceil

from game_states import CHOICE, DIALOGUE, GAME_OVER, PARKOUR, PASSWORD, SPACE, TIMING_CALIBRATION
from mechanisms.chapter4.timing_calibration import RECEIVE_WINDOWS, SIGNAL_DELAY
from story.chapter4_story import B_WAKE, B_WAX, B_WOOD

ZERO = {
    "zero_photo_knock_1": "c4_zero_knock",
    "zero_photo_knock_2": "c4_zero_knock",
    "zero_footsteps": "world_step_a",
    "zero_door_open": "world_door_open",
}
SPECIAL = {
    "t7_circuit_completed": "ch2_electric_panel",
    "t7_rubbing_completed": "ch2_rubbing",
    "t3_capsule_opened": "ch2_time_capsule",
    "d_handle_installed": "ch3_handle_fit",
    "d_white_door_opened": "world_door_open",
    "c4_calibrated": "c4_link_delivered",
    "anchor_fragments_placed": "ui_puzzle_clear",
    "echo_flow_ward": "c4_reverse_water",
}


def ambience(game):
    room = game.current_space
    m = game.chapter3_mechanisms
    if room == "A" and game.game_state in (SPACE, PASSWORD):
        return ["SFX_ch1_room_tone"]
    if room == "D1":
        return [key for key, active in (("SFX_ch3_tap_water", m.tap_open),
                                        ("SFX_ch3_ventilator", m.powered)) if active]
    if room == "D2" and m.powered:
        return ["SFX_ch3_d2_machine"]
    return []


class Snapshot:
    def __init__(self, game, dialogue, ui, puzzle, save, screen, overlay, controls):
        self.room, self.scene = game.current_space, game.current_scene
        self.state = game.game_state
        self.events = frozenset(game.story_events)
        self.items = frozenset(game.discovered_items)
        self.solved = frozenset(game.solved_puzzles)
        self.screen, self.overlay = screen, overlay
        self.controls = controls
        self.save = save.mode
        self.mode, self.obj = ui.mode, ui.current_object_id
        self.depth = len(ui.parent_stack)
        result = ui.result or {}
        self.locked = result.get("status") == "door_locked" or (
            self.obj == "d_white_door" and not game.chapter3_mechanisms.powered
            and "d_white_door_opened" not in self.events) or (
            self.obj == "d_door" and "operate" not in result.get("options", {}))
        self.error = (getattr(game.timing_calibration, "error", "") or result.get("error")
                      or result.get("status") == "wrong_slot"
                      or getattr(game.world_coordinates, "invalid_attempt", False))
        self.panel = ui.result
        self.input = (puzzle.input_text, tuple(puzzle.sequence_input), tuple(puzzle.multi_input.items()))
        self.slots = tuple(game.scene13_anchor_slots.values())
        self.answer = puzzle.last_result
        self.page = (puzzle.diary_reader_page, getattr(puzzle, "diary_spread_index", 0))
        self.side = ui.photo_side
        self.zero_side = getattr(game.zero_investigation, "photo_side", None)
        self.line = (dialogue.dialogue_id, dialogue.current_index)
        self.cue = (dialogue.get_current_line() or {}).get("cue") if not dialogue.finished else None
        self.finished = dialogue.finished
        m = game.chapter3_mechanisms
        self.tap, self.drain, self.empty, self.power = m.tap_open, m.drain_open, m.tank_drained, m.powered
        self.seconds = ceil(game.collapse.remaining or 0)
        self.phase = getattr(game.counting, "phase", None)
        self.timing = game.timing_calibration
        self.test_signal = self.timing.test_signal if self.timing else None
        self.cursor = self.timing.cursor if self.timing else 0
        self.preview = self.timing.preview if self.timing else None
        self.run = game.parkour
        if self.run:
            r = self.run
            self.section, self.failures, self.completed = r.section, sum(r.failures), len(r.completed)
            self.ground, self.slide = r.grounded, r.sliding
            self.paper, self.cart = r.paper_state(), r.cart_rect() is not None


def simulation(old, new):
    if (old.room == new.room and new.room in ("D1", "D2", "D3")) or (
            old.scene == new.scene and new.scene in ("chapter_3_count", "scene_19_a", "scene_19_b", "scene_19_c")):
        if new.seconds < old.seconds and old.power == new.power:
            yield "ch3_timer_critical" if new.seconds <= 3 else "ch3_timer_tick"
    # Follow actual beat crossings, including manual steps and the last confirmation frame.
    t = new.timing
    if t and old.timing is t and old.state == TIMING_CALIBRATION and (
            new.state == TIMING_CALIBRATION or "c4_calibrated" in new.events - old.events):
        start = old.cursor if old.preview == new.preview and new.cursor >= old.cursor else 0
        for beat in range(start + 1, new.cursor + 1):
            if beat in t.sent:
                yield "c4_signal_send"
            if beat - SIGNAL_DELAY // 2 in t.sent:
                yield "c4_beat_tick"
            if beat - SIGNAL_DELAY in t.sent:
                if beat in RECEIVE_WINDOWS:
                    yield "c4_signal_receive"
                    yield "c4_beat_window"
                else:
                    yield "c4_signal_miss"
    r = new.run
    if not r or old.run is not r or old.state != PARKOUR or old.section != new.section:
        return
    if new.completed > old.completed:
        yield "c4_echo_anchor"
    elif new.state == PARKOUR:
        if new.failures > old.failures:
            yield "c4_echo_reset"
            return
        if old.ground and not new.ground and r.vy < 0:
            yield "c4_echo_jump"
        if not old.ground and new.ground:
            yield "c4_echo_land"
        if new.slide and not old.slide:
            yield "c4_echo_slide"
        if new.paper == "flat" and old.paper != "flat":
            yield "c4_echo_page_open"
        if new.cart and not old.cart:
            yield "c4_echo_cart"


def operation(old, new, game, objects):
    """Return only the highest priority feedback for this operation."""
    added = new.events - old.events
    items = new.items - old.items
    solved = new.solved - old.solved
    if old.save != new.save and new.save == "saved":
        return "ui_save"
    if new.test_signal is not None and new.test_signal != old.test_signal and new.state == TIMING_CALIBRATION:
        return "c4_signal_send"
    if old.scene != new.scene:
        if new.scene == "scene_18_c":
            return "ch3_bad_ending"
        if new.scene in (B_WAKE, B_WAX, B_WOOD):
            return "c4_day_reset"
        if new.scene in ("scene_15", "scene_20_a", "scene_20_b", "scene_20_c") or (
                new.scene == "scene_09_corridor" and old.scene == "chapter_1_end"):
            return "world_chapter_bridge"
        if new.scene in ("chapter_1_end", "scene_14"):
            return "world_door_open"
    if new.state == DIALOGUE and new.line != old.line and new.cue:
        return ZERO.get(new.cue)
    for event, cue in SPECIAL.items():
        if event in added:
            if event == "t7_circuit_completed" and "t7_circuit" in old.solved:
                continue
            if event == "t3_capsule_opened" and "t3_time_capsule" in old.solved:
                continue
            return cue
    if "t7_circuit" in solved:
        return "ch2_electric_panel"
    if "t3_time_capsule" in solved:
        return "ch2_time_capsule"
    if "echo_trace" in items:
        return "ch2_rubbing"
    if old.room == new.room and new.room in ("D1", "D2", "D3"):
        if new.power and not old.power:
            return "ch3_power_ready"
        if new.drain and not old.drain:
            return "ch3_drain_chain"
        if new.empty and not old.empty:
            return "ch3_drain_empty"
    if old.phase == "waiting" and new.phase == "player":
        return "ch3_count_turn"
    if old.room and new.room and old.room != new.room:
        if old.mode == "rift":
            return "world_rift"
        return "world_door_open"
    if (new.line != old.line or old.finished) and not new.finished and (new.line[0] or "").startswith("time_door_") and not new.line[1]:
        if not game.is_time_door_unlocked(new.line[0].removeprefix("time_door_")):
            return "world_door_locked"
    if (new.mode, new.obj) != (old.mode, old.obj) and new.mode:
        if new.locked:
            return "world_door_locked"
        if new.obj == "c4_echo_door":
            return "c4_zero_knock"
        if new.obj in ("mirror", "d_mirror"):
            return "ch1_mirror_glitch"
        if new.mode == "container" and (old.mode is None or new.depth > old.depth):
            return "world_cabinet_open"
    if new.state == GAME_OVER and old.state == PASSWORD:
        return "ui_invalid"
    if new.answer is not old.answer and (new.answer or {}).get("status") in (
            "wrong", "game_over", "final_failure_pending", "invalid_input", "incomplete_input"):
        return "ui_invalid"
    if new.error and (new.error != old.error or new.panel is not old.panel):
        return "ui_invalid"
    if solved:
        return "ui_puzzle_clear"
    if items:
        if any(not (objects.get(k, {}).get("achievement") or objects.get(k, {}).get("easter_egg"))
               for k in items):
            return "ui_item_get"
        return None
    if (new.mode == old.mode and new.mode and (new.page != old.page or new.side != old.side)
            or old.zero_side and new.zero_side and old.zero_side != new.zero_side):
        return "ui_book_page"
    if new.line[0] == old.line[0] and new.line[1] > old.line[1] and not new.finished:
        return "ui_dialogue_next"
    if new.state == DIALOGUE and new.line[0] != old.line[0] and old.mode in (
            "circuit", "password", "dial_password"):
        # The story grants these rewards only after the success line.
        return None
    if ((old.overlay and not new.overlay) or new.depth < old.depth or (old.mode and not new.mode and new.state == old.state)
            or (old.screen in ("codex", "ending_codex", "gm_skip") and new.screen != old.screen)
            or (old.controls[0] and not new.controls[0])):
        return "ui_back"
    if old.state != new.state and (old.state == CHOICE or new.state == DIALOGUE):
        return "ui_select"
    if old.input != new.input or old.slots != new.slots:
        return "ui_select"
    if (new.screen, new.overlay, new.mode, new.obj, new.save, new.controls, new.tap, new.drain) != (
            old.screen, old.overlay, old.mode, old.obj, old.save, old.controls, old.tap, old.drain):
        return "ui_select"


class AudioEvents:
    """Transient comparisons only. Never serialized with a game or a save."""
    def __init__(self, game, dialogue, ui, puzzle, save):
        self.sources = game, dialogue, ui, puzzle, save
        self.reset()

    def reset(self):
        self.previous = None
        self.pending = []
        self.step_elapsed = 0
        self.next_step = "world_step_a"

    def observe(self, screen, overlay, controls, *, interactive=True, board_error=""):
        game, _, ui, _, _ = self.sources
        old = self.previous
        new = self.previous = Snapshot(*self.sources, screen, overlay, controls)
        new.error = new.error or board_error
        if not old or new.mode in ("basketball", "sixty_seven") or new.scene in (
                "c3_water_ending", "water_world_end"):
            return
        timed = list(simulation(old, new))
        self.pending.extend(timed)
        cue = operation(old, new, game, ui.objects)
        if timed and cue == "ui_select":
            return
        if cue and (interactive or cue not in ("ui_select", "ui_back", "ui_dialogue_next")):
            self.pending.append(cue)
        # Opening the valve and emptying the tank can occur in the same simulation step.
        if cue == "ch3_drain_chain" and new.empty and not old.empty:
            self.pending.append("ch3_drain_empty")

    def walk(self, dt, moved):
        if not moved:
            self.step_elapsed = 0
            return
        self.step_elapsed += dt
        if self.step_elapsed >= .32 - 1e-9:
            self.step_elapsed = max(0, self.step_elapsed - .32) % .32
            self.pending.append(self.next_step)
            self.next_step = "world_step_b" if self.next_step == "world_step_a" else "world_step_a"

    def flush(self, audio):
        for cue in self.pending:
            audio.play_sfx("SFX_" + cue)
        self.pending.clear()
