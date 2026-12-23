"""依現有劇情節點選曲，避免將已完成章數視為目前章節。"""
from game_states import COUNTING, GAME_OVER, PARKOUR
from story import chapter4_story as ch4, final_story, water_ending
from story.echo_story import ECHO_SCENES

ROOMS = {
    "CH2_CORRIDOR": 3, "T3": 4, "T0": 5, "T7": 6,
    "E2_PAST": 4, "E2_NOW": 5, "E2_FUTURE": 6,
    "D1": 8, "D2": 8, "D3": 8, "C4_LAB": 10, "C4_WARD": 11,
    "E2_HALL": 13, "E3_WARD": 13, "E3_MACHINE": 13, "E3_HALL": 13,
    "E4_LAB": 13, "C4_ZERO": 14, "CH2_RETRO": 19, "CH2_RETRO_CREDITS": 19,
}
ENDINGS = {
    ch4.GOOD_END: 15, ch4.COMPLETE: 15,
    ch4.B_END: 16, ch4.B_COMPLETE: 16,
    final_story.C_TRUE_END: 17, final_story.C_COMPLETE: 17,
    final_story.D_HIDDEN_END: 18, final_story.D_COMPLETE: 18,
}


def track_number(game, *, menu=False, basketball=False, race=False):
    if menu:
        return 1
    scene, room = game.current_scene or "", game.current_space
    if game.demo_mode:
        return {"T3": 4, "T0": 5, "T7": 6}.get(room, 3)
    if game.game_state == GAME_OVER or scene in ("scene_18_c", "chapter_3_bad_end_pending"):
        return None
    if basketball:
        return 22
    if race:
        return 20
    if scene in (water_ending.SCENE, water_ending.END):
        return 21
    if scene in ENDINGS:
        return ENDINGS[scene]
    if game.game_state == PARKOUR or scene in (ch4.RUN_PENDING, ch4.RUN, *ch4.CHECKPOINT_SCENES):
        return 12
    if game.game_state == COUNTING or scene.startswith(("chapter_3_count", "scene_19")):
        return 9
    if scene == "scene_15":
        return 7
    if room in ROOMS:
        return ROOMS[room]
    if scene in ECHO_SCENES:
        return 13
    if scene in final_story.ZERO_SCENES:
        return 14
    if scene in ch4.ROUTE_B_SCENES:
        return 11
    if scene in ch4.ROUTE_A_SCENES or scene in ch4.ROUTE_C_SCENES:
        return 10
    if scene.startswith(("scene_16", "scene_17", "scene_18", "chapter_3")):
        return 8
    if scene.startswith(("scene_09", "scene_13", "scene_14", "chapter_2")):
        return 3
    return {0: 2, 1: 2, 2: 8, 3: 10, 4: 10}.get(game.chapter)
