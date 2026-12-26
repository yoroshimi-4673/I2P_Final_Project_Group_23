"""Read-only observations of successful operations, sampled at input/update boundaries."""
from math import ceil

from story.water_ending import SCENE as WATER, END as WATER_END

from game_states import CHOICE, DIALOGUE, GAME_OVER, PARKOUR, PASSWORD, SPACE, TIMING_CALIBRATION
from story.chapter4_story import B_WAKE, B_WAX, B_WOOD, B_IMPRINTED, C_MERGE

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
    "c4_transferred": "c4_link_delivered",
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
        self.held = frozenset(game.inventory)
        self.solved = frozenset(game.solved_puzzles)
        self.screen, self.overlay = screen, overlay
        self.controls = controls
        self.save = save.mode
        self.mode, self.obj = ui.mode, ui.current_object_id
        note = ui.notification or {}
        self.reward = note.get("item_id") if ui.mode == "item_notification" else None
        self.reward_status = note.get("status")
        self.badge = note.get("item_id") if ui.mode == "item_notification" and note.get(
            "sound_event") == "achievement_unlocked" else None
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
        self.page_start = dialogue.page_start
        self.guide = len(controls) > 3 and controls[3]
        self.cue = (dialogue.get_current_line() or {}).get("cue") if not dialogue.finished else None
        self.finished = dialogue.finished
        m = game.chapter3_mechanisms
        self.tap, self.drain, self.empty, self.power = m.tap_open, m.drain_open, m.tank_drained, m.powered
        self.seconds = ceil(game.collapse.remaining or 0)
        self.phase = getattr(game.counting, "phase", None)
        self.timing = game.timing_calibration
        self.attempts = self.timing.attempts if self.timing else 0
        self.arrivals = self.timing.arrivals if self.timing else 0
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
    t = new.timing
    if t and old.timing is t and old.state == TIMING_CALIBRATION and (
            new.state == TIMING_CALIBRATION or "c4_calibrated" in new.events - old.events):
        if new.attempts > old.attempts:
            yield "c4_signal_send"
        if new.arrivals > old.arrivals:
            yield "c4_signal_receive" if t.hit else "c4_signal_miss"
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
    if old.save != new.save and new.save in ("error", "delete_error"):
        return "ui_invalid"
    if (old.save, new.save) in {
        ("slots", "start"), ("confirm", "slots"), ("overwrite", "slots"),
        ("delete_select", "slots"), ("delete_confirm_1", "delete_select"),
        ("delete_confirm_2", "delete_confirm_1"),
    }:
        return "ui_back"
    if "c4_calibrated" in added:
        return None
    if old.scene != new.scene:
        if new.scene in (B_IMPRINTED, C_MERGE) and new.state == DIALOGUE:
            return "ui_puzzle_clear"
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
    if new.line == old.line and new.page_start > old.page_start and new.state == DIALOGUE:
        return "ui_dialogue_next"
    if new.line[0] == old.line[0] and new.line[1] > old.line[1] and not new.finished:
        return "ui_dialogue_next"
    if new.state == DIALOGUE and new.line[0] != old.line[0] and old.mode in (
            "circuit", "password", "dial_password"):
        # The story grants these rewards only after the success line.
        return None
    if old.overlay == "settings" and new.screen == "ending_codex" and old.screen != new.screen:
        return "ui_select"
    if (old.mode, new.mode) in {
        ("diary_exit_confirmation", "diary_drag"),
        ("circuit_exit_confirmation", "circuit"),
    }:
        return "ui_back"
    if new.screen == old.screen == "codex" and old.controls[1:2] != new.controls[1:2]:
        return "ui_book_page"
    if ((old.guide and not new.guide) or (old.overlay and not new.overlay)
            or (old.overlay == "save" and new.overlay == "settings")
            or new.depth < old.depth or (old.mode and not new.mode and new.state == old.state)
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
    def __init__(self, game, dialogue, ui, puzzle, save, interaction=None, *, feedback=None):
        self.feedback = feedback
        self.interaction = interaction
        if interaction:
            interaction.audio_sink = interaction.basketball.audio_sink = self.capture
        self.sources = game, dialogue, ui, puzzle, save
        self.reset()

    def reset(self):
        self.deferred_success = None
        self.round_events = []
        self.countdown = None
        self.shot = None
        self.awards = set()
        self.entered_credits = False
        self.previous = None
        self.pending = []
        self.step_elapsed = 0
        self.next_step = "world_step_a"

    def capture(self, owner, events):
        # The controllers clear these lists immediately after publishing the UI tuple.
        self.round_events.extend((owner, key.removeprefix("SFX_")) for key in events)

    def egg_feedback(self, old, new):
        controller = self.interaction
        race = controller.race if controller else None
        count = 3 - race.elapsed_ms // 1000 if race and race.phase == "countdown" else None
        if count in (2, 1) and count != self.countdown:
            self.capture(race, ["67_countdown"])
        self.countdown = count
        if controller and (race or controller.basketball.match):
            return True
        water = controller.story_manager.water if controller else None
        shot = water.shot if new.scene == WATER and water else None
        if shot != self.shot:
            self.shot = shot
            if shot and water.sound_event:
                self.pending.append(water.sound_event)
        # 水世界結局仍可開啟存檔視窗，保留其獨立操作回饋。
        if new.scene == WATER_END and old and old.scene == WATER_END and (old.save or new.save):
            return False
        if new.scene in (WATER, WATER_END):
            return True
        if not old:
            return False

        added = new.items - old.items
        if "t0_nailong_badge" in added:
            self.awards.add("t0_nailong_badge")
        special = []
        if "retro_pixel_found" in new.events - old.events:
            special.append("retro_pickup")
        if old.room == "CH2_RETRO" and new.room == "CH2_RETRO_CREDITS":
            special.append("retro_secret_door")
            self.entered_credits = True
        if new.room != "CH2_RETRO_CREDITS":
            self.entered_credits = False
        if self.entered_credits and "ch2_first_easter_egg" in added:
            self.awards.add("ch2_first_easter_egg")
        if new.badge in self.awards:
            self.awards.remove(new.badge)
            special.append("nailong_achievement" if new.badge == "t0_nailong_badge" else "retro_achievement")
        self.pending.extend(special)
        return bool(special)

    def observe(self, screen, overlay, controls, *, interactive=True, board_error=""):
        game, _, ui, _, _ = self.sources
        old = self.previous
        new = self.previous = Snapshot(*self.sources, screen, overlay, controls)
        new.error = new.error or board_error
        egg = self.egg_feedback(old, new)
        if not old:
            return
        solved = new.solved - old.solved
        awarded = new.reward and new.reward != old.reward
        pending = self.interaction.story_manager.pending_puzzle_id if self.interaction else None
        start = (pending and new.state == DIALOGUE and new.line[0] == pending
                 and (old.state != DIALOGUE or old.line[0] != pending))
        if start:
            self.deferred_success = pending
        applied = self.deferred_success in solved
        if applied:
            self.deferred_success = None
        success = (start or (solved and not applied)
                   or (new.state == DIALOGUE and new.scene != old.scene and new.scene in (B_IMPRINTED, C_MERGE))
                   or "anchor_fragments_placed" in new.events - old.events)
        if self.feedback and screen == "game" and not overlay:
            if "c4_calibrated" in new.events - old.events:
                self.feedback("echo")
            elif success:
                self.feedback("clear")
            elif awarded or (new.items - old.items and not applied):
                self.feedback("item")
        if egg:
            return
        timed = list(simulation(old, new))
        self.pending.extend(timed)
        cue = operation(old, new, game, ui.objects)
        if start and pending not in ("t7_circuit", "t3_time_capsule"):
            cue = "ui_puzzle_clear"
        elif applied and cue == "ui_puzzle_clear":
            cue = None
        elif (awarded and new.reward_status == "item_found" and not new.badge
              and new.reward in new.held - old.held and cue in (None, "ui_select")):
            cue = "ui_item_get"
        if cue == "ui_select":
            if interactive and not timed:
                self.select()
            return
        if cue and (interactive or cue not in ("ui_back", "ui_dialogue_next")):
            self.pending.append(cue)
        # Opening the valve and emptying the tank can occur in the same simulation step.
        if cue == "ch3_drain_chain" and new.empty and not old.empty:
            self.pending.append("ch3_drain_empty")

    def select(self):
        # Keyboard focus and the underlying control can report the same action.
        if "ui_select" not in self.pending:
            self.pending.append("ui_select")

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
        if self.interaction:
            for owner, cue in self.round_events:
                if owner is self.interaction.race or owner is self.interaction.basketball.match:
                    self.pending.append(cue)
        # Prefer a specific response over generic confirmation for this input frame.
        if "ui_select" in self.pending and any(
                cue != "ui_select" and not cue.startswith("world_step_") for cue in self.pending):
            self.pending.remove("ui_select")
        for cue in self.pending:
            audio.play_sfx("SFX_" + cue.removeprefix("SFX_"))
        self.round_events.clear()
        self.pending.clear()
