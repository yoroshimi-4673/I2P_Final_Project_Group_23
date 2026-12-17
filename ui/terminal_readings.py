from math import ceil

from managers.game_manager import T7_UNLOCK_MESSAGE
from mechanisms.chapter3.chapter3_mechanisms import ROOMS
from mechanisms.chapter4.echo_branch import ROOMS as ECHO_ROOMS


RELATIVE = {"T0": "T+0", "T7": "T+7", "T3": "T-3",
            "E2_NOW": "T+0", "E2_FUTURE": "T+7", "E2_PAST": "T-3"}
FACTS = {
    ("intro", 3): "intro_lock_failed",
    ("scene_13_success", 2): "loop_origin",
    ("scene_14", 1): "anchor_locked",
    ("scene_19_c", 2): "lab_deviation",
    ("scene_20_c", 1): "lab_clock",
    ("scene_20_c", 2): "lab_lock_failed",
    ("scene_22_c_merge", 7): "lab_anchor",
    ("scene_24_c", 1): "termination_released",
    ("scene_24_c", 2): "lab_lock_success",
    ("echo_enter", 2): "echo_time",
    ("scene_24_d", 2): "zero_observer",
}
MESSAGE_PREFIX = "terminal_message:"


def remember_terminal_line(game, scene, index, line):
    """只在原台詞正常推進後留下已知資訊。"""
    if fact := FACTS.get((scene, index)):
        game.learn_knowledge("terminal:" + fact)
    if line.get("speaker") not in ("終端機", "系統") or not line.get("text"):
        return
    if (scene, index) in {("scene_22_b", 4), ("scene_24_d", 1), ("scene_23_c", 3)}:
        return  # 排除迴圈次數與世界編號等讀數
    if scene == "intro":
        scope = "one"
    elif scene.startswith(("scene_09", "scene_10", "scene_11", "scene_12", "scene_13")):
        scope = "two"
    elif scene in ("scene_14", "scene_16"):
        scope = "three"
    elif scene.startswith("echo_"):
        scope = "echo"
    elif scene.startswith(("scene_20_c", "scene_22_c", "scene_23_c", "scene_24_c", "scene_19_c")):
        scope = "lab"
    elif scene == "scene_22_b":
        scope = "ward"
    elif scene == "scene_24_d":
        scope = "zero"
    else:
        return
    prefix = f"{MESSAGE_PREFIX}{scope}:"
    game.knowledge[:] = [item for item in game.knowledge if not item.startswith(prefix)]
    game.learn_knowledge(prefix + line["text"])


def terminal_readings(game):
    """依房間及已讀或已操作資訊建立 HUD 欄位。"""
    room = game.current_space
    if room in ("CH2_RETRO", "CH2_RETRO_CREDITS"):
        return {}
    event = game.has_event
    knowledge = getattr(game, "knowledge", ())

    def knows(fact):
        return "terminal:" + fact in knowledge

    rows = {"T01": "--:--"}
    scope = "one"
    if room in ("A", "B", "C"):
        rows.update(S02="∞" if knows("intro_lock_failed") else "未知",
                    S03="失敗" if knows("intro_lock_failed") else "未知")
    elif room == "CH2_CORRIDOR" or room in ("T0", "T7", "T3"):
        scope = "two"
        rows.update(T02="--:--", S04="不存在" if knows("loop_origin") or event("chapter_2_completed") else "未知",
                    S05="已驗證" if event("anchor_verified") else "未知")
    elif room in ROOMS:
        scope = "three"
        if game.collapse.remaining is not None:
            rows["M04"] = f"{ceil(game.collapse.remaining)} 秒"
        seen = set(game.inspected_objects)
        state = game.chapter3_mechanisms
        if (seen.intersection(("d_sink", "d_valve", "d_drain", "d_wheel", "d_ventilator"))
                or state.tank_drained or state.tap_open or event("d_first_power")):
            water = "排水中" if state.drain_open else "水流通過水車" if state.powered else "未流動"
            rows["M05"] = f"{water}／" + ("已供電" if state.powered else "未供電")
        if knows("anchor_locked") or event("chapter_2_completed"):
            rows["S05"] = "已鎖定"
    elif room == "C4_WARD":
        scope = "ward"
        day = game.day_cycle
        rows["T05"] = "時間迴圈已確認" if day and (day.linked or event("chapter4_b_mark_verified")) else "未知"
    elif room == "C4_LAB":
        scope = "lab"
        # 舊檔由已通過的必經劇情節點還原
        if knows("lab_clock") or game.lab_investigation is not None:
            rows["T01"] = "03:47"
        linked = game.time_link is not None
        rows["T02"] = "03:47" if knows("lab_anchor") or linked else "--:--"
        rows["S02"] = "0" if knows("termination_released") else "∞" if knows("lab_deviation") else "未知"
        rows["S03"] = ("成功" if knows("lab_lock_success") else
                       "失敗" if knows("lab_lock_failed") or game.lab_investigation is not None else "未知")
        rows["S04"] = "不存在" if knows("loop_origin") else "未知"
        if linked:
            rows.update(S05="三時點已連接", M09="已合併")
        timing = game.timing_calibration
        if timing is not None:
            rows["M11"] = "已完成" if timing.confirmation_dialogue_done else "未確認"
            rows["M12"] = "已完成" if timing.transferred else "尚未傳輸"
        if knows("termination_released"):
            rows["S06"] = "已解除"
    elif room in ECHO_ROOMS:
        scope = "echo"
        if knows("echo_time") or game.echo_branch is not None:
            rows["T04"] = "03:46"
        rows["M13"] = "已確認" if event("echo_anchor_unlocked") else "未確認"
        if event("echo_anchor_unlocked"):
            rows["S05"] = "已對齊"
    elif room == "C4_ZERO":
        scope = "zero"
        if game.zero_investigation and "d_clock" in game.zero_investigation.seen:
            rows["T01"] = "03:47"
            rows["T05"] = "秒針前進"
        if knows("zero_observer"):
            rows["S08"] = "身分未確認"
    else:
        return {}

    if room in RELATIVE:
        rows["T03"] = RELATIVE[room]
    prefix = f"{MESSAGE_PREFIX}{scope}:"
    message = next((item[len(prefix):] for item in knowledge if item.startswith(prefix)), "")
    if not message and scope == "echo" and "T04" in rows:
        message = "錨點重播。時間標記 03:46。"
    if scope == "two" and message == T7_UNLOCK_MESSAGE and not game.is_time_door_unlocked("T3"):
        message = ""  # 隱藏舊檔過早解鎖的終端機訊息
    if message:
        rows["S09"] = message
    return rows
