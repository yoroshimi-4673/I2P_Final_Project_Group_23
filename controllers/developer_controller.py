from mechanisms.chapter2_time import DIARY_PAGES
from mechanisms.chapter3.counting_game import STEP_SECONDS
from mechanisms.chapter4.day_cycle import ACTIVITIES, EMBLEMS
from mechanisms.chapter4.lab_investigation import INVESTIGATIONS, PALM
from mechanisms.chapter4.parkour_manager import ParkourManager
from managers.interaction_manager import enter_door


DEV_PRESETS = {
    "Chapter 1": (
        ("chapter1_intro", "Chapter 1 - Intro"),
        ("chapter1_choice", "Scene 04 · A / B / C 選擇"),
        ("chapter1_space_a", "Space A · 初始探索"),
        ("chapter1_space_b", "Space B · 初始探索"),
        ("chapter1_space_c", "Space C · 出口密碼鎖"),
        ("chapter1_ending", "Chapter 1 - Ending"),
    ),
    "Chapter 2": (
        ("chapter2_corridor", "白色走廊 · 初次進入"),
        ("chapter2_t0", "T+0 · 初次進入"),
        ("chapter2_t7_power_off", "T+7 · 停電與修電"),
        ("chapter2_t7_power_on", "T+7 · 供電後探索"),
        ("chapter2_t7_entry_dialogue", "T+7 · 修復後台詞"),
        ("chapter2_t3", "T-3 · 初次進入"),
        ("chapter2_t3_capsule_found", "T-3 · 已找到時間膠囊"),
        ("chapter2_t3_before_carving", "T-3 · 刻字前"),
        ("chapter2_scene13_start", "Scene 13 · 進場對話"),
        ("chapter2_scene13_fragments", "Scene 13 · 碎片拼合"),
        ("chapter2_scene13_age", "Scene 13 · 年齡驗證"),
        ("chapter2_scene13_completed", "Scene 13 · 空間 D 已解鎖"),
        ("chapter2_scene14", "Scene 14 · 結尾對話"),
        ("chapter2_flower_empty", "T+0 · 空盆"),
        ("chapter2_flower_seed", "T-3 · 種植前"),
        ("chapter2_flower_bud", "T+0 · 健康花苞"),
        ("chapter2_flower_wilted", "T+7 · 枯萎花苞"),
        ("chapter2_flower_bloomed", "T+7 · 盛開未領"),
        ("chapter2_flower_done", "T+7 · 已領碎片"),
    ),
    "彩蛋": (
        ("chapter2_nailong", "T+0 · 我才是奶龍（未取得）"),
        ("chapter2_nailong_owned", "T+0 · 我才是奶龍（已取得）"),
        ("egg_retro_entrance", "白色通道 · 無編號的門"),
        ("egg_retro_unsolved", "像素房 · 尋找訊號"),
        ("egg_retro_solved", "像素房 · 訊號門已解鎖"),
        ("egg_retro_credits", "秘密署名 · 首次進入"),
        ("egg_67_entrance", "67王 · 走廊入口"),
        ("egg_67_intro", "67王 · 挑戰者登場"),
        ("egg_67_countdown", "67王 · 起跑倒數"),
        ("egg_67_result", "67王 · 比賽結果"),
        ("egg_67_owned", "67王 · 已取得徽章"),
        ("egg_water_entrance", "水世界 · 機房入口"),
        ("egg_water_inspect", "水世界 · 海水過濾器"),
        ("egg_water_arrival", "水世界 · 船長登場"),
        ("egg_water_surge", "水世界 · 潮水湧起"),
        ("egg_water_sea", "水世界 · 木筏出海"),
        ("egg_water_ending", "水世界 · 彩蛋結局"),
        ("egg_basketball_entrance", "籃球 · 走廊入口"),
        ("egg_basketball_intro", "籃球 · 球場亮燈"),
        ("egg_basketball_jordan", "籃球 · 喬丹"),
        ("egg_basketball_kobe", "籃球 · 科比"),
        ("egg_basketball_james", "籃球 · 詹姆斯"),
        ("egg_basketball_won", "籃球 · 三場全勝"),
        ("egg_basketball_lost", "籃球 · 挑戰失敗"),
    ),
    "Chapter 3": (
        ("chapter3_bridge", "數字橋"),
        ("chapter3_d1_free", "D1 · 病房"),
        ("chapter3_d2_initial", "D2 · 機房"),
        ("chapter3_d3_initial", "D3 · 走廊"),
        ("chapter3_choices", "病床前的選擇"),
        ("chapter3_c", "BAD END 01《數完了》"),
        ("chapter3_count_start", "共同數數"),
        ("chapter3_final_choice", "最後一個數字"),
        ("chapter3_d3_ready", "D3 · 白門可開啟"),
    ),
    "Chapter 4": (
        ("chapter4_a_intro", "Scene 20-A · 開場"),
        ("chapter4_a_doors", "三扇記憶門 · 初始"),
        ("chapter4_a_past", "T-3 · 過去"),
        ("chapter4_a_present", "T+0 · 現在"),
        ("chapter4_a_future", "T+7 · 未來"),
        ("chapter4_a_one", "已完成一扇門"),
        ("chapter4_a_two", "已完成兩扇門"),
        ("chapter4_a_all", "三扇門全部完成"),
        ("chapter4_a_link", "三角刻痕 · 時間聯動"),
        ("chapter4_a_run", "生日窗台 · 起點"),
        ("chapter4_a_lift", "生日窗台 · 平台"),
        ("chapter4_a_run_two", "307 病房 · 起點"),
        ("chapter4_a_cart", "307 病房 · 推車"),
        ("chapter4_a_shutter", "307 病房 · 捲簾"),
        ("chapter4_a_run_three", "空白頁 · 起點"),
        ("chapter4_a_paper", "空白頁 · 紙頁橋"),
        ("chapter4_a_paper_hint", "空白頁 · 第三次提示"),
        ("chapter4_a_anchors", "三處錨點完成"),
        ("chapter4_a_lab", "Scene 22-A"),
        ("chapter4_a_good_story", "明天見 · 劇情"),
        ("chapter4_a_good_complete", "明天見 · 完成"),
    ),
    "Chapter 4 B": (
        ("chapter4_b_intro", "Scene 20-B · 開場"),
        ("chapter4_b_morning", "第一天 · 上午"),
        ("chapter4_b_lunch", "第一天 · 午餐"),
        ("chapter4_b_draw", "第一天 · 畫畫"),
        ("chapter4_b_diary", "第一天 · 日記"),
        ("chapter4_b_last_line", "第一天 · 結束"),
        ("chapter4_b_wake", "第二天 · 醒來"),
        ("chapter4_b_marks", "留痕測試"),
        ("chapter4_b_wax", "蠟筆 · 尚未重置"),
        ("chapter4_b_wax_reset", "蠟筆 · 記號消失"),
        ("chapter4_b_wood", "木框 · 尚未驗證"),
        ("chapter4_b_wood_reset", "木框 · 刻痕驗證"),
        ("chapter4_b_link", "三角刻痕 · 時間聯動"),
        ("chapter4_b_board", "還原一天 · 初始"),
        ("chapter4_b_one", "還原一天 · 一格"),
        ("chapter4_b_two", "還原一天 · 兩格"),
        ("chapter4_b_imprinted", "還原一天 · 成功劇情"),
        ("chapter4_b_hall", "Scene 22-B"),
        ("chapter4_b_end", "第一天 · 結局劇情"),
        ("chapter4_b_complete", "第一天 · 完成介面"),
    ),
    "Chapter 4 C": (
        ("chapter4_c_intro", "Scene 20-C · 03:47"),
        ("chapter4_c_fathers", "Scene 21-C · 兩個父親"),
        ("chapter4_c_lab", "Scene 22-C · 實驗室"),
        ("chapter4_c_notes", "已調查實驗紀錄"),
        ("chapter4_c_palm", "三項調查完成 · 掌心可用"),
        ("chapter4_c_merge", "藍紫世界線合併"),
        ("chapter4_c_time", "時間聯動 · 初始"),
        ("chapter4_c_carved", "已刻下三角 · T+0"),
        ("chapter4_c_rubbed", "已完成拓印 · T+7"),
        ("chapter4_c_reply", "回信完成 · 劇情"),
        ("chapter4_c_timing", "雙向校準 · 初始"),
        ("chapter4_c_test", "單一訊號試送"),
        ("chapter4_c_error", "錯誤排程 · 兩窗對準"),
        ("chapter4_c_confirmed", "校準成功 · 敲門對話"),
        ("chapter4_c_transfer", "樣本傳輸 · 劇情"),
        ("chapter4_c_receive", "T+0 · 接下回訊"),
        ("chapter4_c_crossroads", "深層實驗室 · 分岔"),
    ),
    "Chapter 4 Echo": (
        ("chapter4_echo_entry", "回聲門 · 尚未進入"),
        ("chapter4_echo_hall2", "E2_HALL · 白廊"),
        ("chapter4_echo_past", "E2_PAST · 缺了一格"),
        ("chapter4_echo_now", "E2_NOW · 左右顛倒"),
        ("chapter4_echo_future", "E2_FUTURE · 時間停住"),
        ("chapter4_echo_anchor", "白廊 · 可輸入 0346"),
        ("chapter4_echo_ward", "E3_WARD · 尚未供電"),
        ("chapter4_echo_machine", "E3_MACHINE · 反流機房"),
        ("chapter4_echo_hall3", "E3_HALL · 白門"),
        ("chapter4_echo_power", "D1 · 已供電"),
        ("chapter4_echo_gate", "D3 · 可輸入 97"),
        ("chapter4_echo_lab", "E4_LAB · 尚未確認時鐘"),
        ("chapter4_echo_clock", "03:46 · 已確認時鐘"),
        ("chapter4_echo_page", "已取得改寫後的第六頁"),
        ("chapter4_echo_return", "返回原實驗室 · 劇情"),
        ("chapter4_echo_done", "支線完成 · 實驗室"),
    ),
    "Chapter 4 Final": (
        ("chapter4_final_lab", "實驗室 · 回聲門尚未進入"),
        ("chapter4_final_echo", "實驗室 · 回聲門已完成"),
        ("chapter4_final_intro", "Scene 23-C · 第九十九個數字"),
        ("chapter4_final_099", "座標 · 099"),
        ("chapter4_final_draft", "座標 · 已修改"),
        ("chapter4_final_return", "座標 · 返回實驗室"),
        ("chapter4_final_goodbye", "Scene 24-C · 告別"),
        ("chapter4_final_clock", "TRUE END · 實驗室時鐘"),
        ("chapter4_final_years", "TRUE END · 七年後"),
        ("chapter4_final_other", "TRUE END · 另一條世界線"),
        ("chapter4_final_count", "TRUE END · 黑屏數數"),
        ("chapter4_final_true", "TRUE END · 結局"),
        ("chapter4_final_zero", "Scene 24-D · 不存在的座標"),
        ("chapter4_final_wake", "Scene 25-D · 醒來"),
        ("chapter4_final_ward", "Scene 26-D · 初始探索"),
        ("chapter4_final_partial", "病房 · 部分調查"),
        ("chapter4_final_front", "照片 · 正面"),
        ("chapter4_final_back", "照片 · 背面及敲門"),
        ("chapter4_final_dents", "照片 · 凹痕"),
        ("chapter4_final_ready", "病房 · 可以推門"),
        ("chapter4_final_door", "Scene 27-D · 門外的人"),
        ("chapter4_final_silence", "黑屏 · 三秒沉默"),
        ("chapter4_final_hidden", "HIDDEN END · 結局"),
    ),
}


class DeveloperController:
    def __init__(self, game, story_manager, interaction_controller, *, enabled):
        self.game = game
        self.story = story_manager
        self.interaction = interaction_controller
        self.enabled = enabled
        self.is_open = False
        self.category = "Chapter 1"
        self.focused_index = 0

    @property
    def presets(self):
        return DEV_PRESETS[self.category]

    def open(self):
        self.is_open = self.enabled
        return self.is_open

    def close(self):
        self.is_open = False

    def toggle(self):
        if self.is_open:
            self.close()
            return False
        return self.open()

    def select_category(self, category):
        if category in DEV_PRESETS and category != self.category:
            self.category = category
            self.focused_index = 0

    def move_focus(self, delta):
        self.focused_index = (self.focused_index + delta) % len(self.presets)

    def handle_navigation(self, key):
        if not self.is_open:
            return None
        if key in ("up", "down"):
            self.move_focus(1 if key == "down" else -1)
        elif key in ("left", "right"):
            chapters = tuple(DEV_PRESETS)
            delta = 1 if key == "right" else -1
            self.select_category(chapters[(chapters.index(self.category) + delta) % len(chapters)])
        elif key == "enter":
            return self.presets[self.focused_index][0]
        elif key == "escape":
            self.close()
        return None

    def handle_click(self, control):
        if not self.is_open:
            return None
        if control in DEV_PRESETS:
            self.select_category(control)
        elif control == "close":
            self.close()
        elif control in {preset_id for preset_id, _ in self.presets}:
            return control
        return None

    def apply_preset(self, preset_id, *, gm=False):
        if self.game.demo_mode:  # 與 F8 入口一致，避免漏掉非 egg_ 前綴的彩蛋
            return False
        if not (self.enabled or gm) or preset_id not in {
            key for presets in DEV_PRESETS.values() for key, _ in presets
        }:
            return False

        self.interaction.basketball.close()
        if self.interaction.race is not None:
            self.interaction.close_race()
        if preset_id == "chapter1_intro":
            self.story.start_new_game()
            self.game.chapter3_trial = True
        else:
            self.game.reset_game()
            self.story.reset_story_state()
            self.game.chapter3_trial = True  # 測試點快照保留試玩識別
            self.game.egg_save_locked = any(key == preset_id for key, _ in DEV_PRESETS["彩蛋"])
            self.interaction.water_preset = None
            if preset_id.startswith("egg_basketball_"):
                self._chapter2_corridor()
                self.story.dismiss_chapter2_entry()
                self.interaction.pending_entry_object = "ch2_basketball_court"
                self.interaction.basketball.preset = preset_id
            elif preset_id.startswith("egg_water_"):
                self._chapter3_d2_initial()
                self.interaction.pending_entry_object = "d_seawater_filter"
                self.interaction.water_preset = preset_id
            elif preset_id.startswith("egg_67_"):
                self._chapter3_d3_initial()
                self.interaction.pending_entry_object = "d67_corner"
                self.interaction.race_preset = preset_id
            elif preset_id.startswith("egg_retro_"):
                self._retro_checkpoint(preset_id)
            elif preset_id.startswith("chapter2_flower_"):
                self._flower_checkpoint(preset_id.split("_")[-1])
            elif preset_id.startswith("chapter4_b_"):
                self._chapter4_b_checkpoint(preset_id)
            elif preset_id.startswith("chapter4_c_"):
                self._chapter4_c_checkpoint(preset_id)
            elif preset_id.startswith("chapter4_echo_"):
                self._chapter4_echo_checkpoint(preset_id)
            elif preset_id.startswith("chapter4_final_"):
                self._chapter4_final_checkpoint(preset_id)
            else:
                getattr(self, f"_{preset_id}")()
        self.close()
        return True

    def _progress(self, *, events=(), items=(), knowledge=(), puzzles=(), discovered=()):
        for event in events:
            self.game.complete_event(event)
        for item in items:
            self.game.add_item(item)
        for detail in knowledge:
            self.game.learn_knowledge(detail)
        for puzzle in puzzles:
            self.game.solve_puzzle(puzzle)
        for item in discovered:
            self.game.discover_item(item)

    def _chapter1_choice(self):
        self.story.start_first_choice()

    def _chapter1_space(self, space):
        self.game.chapter = 1
        self.game.current_scene = "exploration"
        self.game.enter_space(space)

    def _chapter1_space_a(self):
        self._chapter1_space("A")

    def _chapter1_space_b(self):
        self._chapter1_space("B")

    def _chapter1_space_c(self):
        self._chapter1_space("C")

    def _chapter1_complete(self):
        self._progress(
            events=("chapter1_password_solved", "photo_back_seen"),
            items=("photo_1",),
            puzzles=("chapter1_password",),
        )

    def _chapter1_ending(self):
        self._chapter1_space("C")
        self._chapter1_complete()
        result = enter_door(self.game, "exit_door", self.interaction.interaction_ui.objects)
        self.story.start_chapter_end(result)

    def _chapter2_corridor(self):
        self._chapter1_complete()
        self.story.start_chapter2()

    def _chapter2_t0(self):
        self.game.chapter = 2
        self._chapter1_complete()
        self._progress(events=("t0_unlocked",))
        self.story.enter_t0()

    def _retro_checkpoint(self, preset_id):
        self._chapter2_corridor()
        self.story.dismiss_chapter2_entry()
        if preset_id == "egg_retro_entrance":
            self.interaction.pending_entry_object = "ch2_retro_exit"
            return
        if preset_id in ("egg_retro_solved", "egg_retro_credits"):
            self.game.complete_event("retro_pixel_found")
        self.game.enter_space("CH2_RETRO_CREDITS" if preset_id == "egg_retro_credits" else "CH2_RETRO")

    def _chapter2_nailong(self):
        self._progress(events=("scene_10_entered_once",))
        self._chapter2_t0()

    def _chapter2_nailong_owned(self):
        self._chapter2_nailong()
        self.game.add_item("t0_nailong_plush")

    def _t0_complete(self):
        self.game.chapter = 2
        self._chapter1_complete()
        self._progress(
            events=("t0_unlocked", "t0_completed", "t7_unlocked"),
            items=("pencil", "t0_fixed_diary", "present_fragment"),
            puzzles=("t0_bedside_drawer", "t0_diary_restore", "t0_child_safe"),
            discovered=DIARY_PAGES,
        )
        self.game.chapter2_time.consumed.update(DIARY_PAGES)

    def _power_on(self):
        self._progress(events=("t7_circuit_completed",), puzzles=("t7_circuit",))

    def _chapter2_t7_power_off(self):
        self._t0_complete()
        self.story.enter_t7()

    def _chapter2_t7_power_on(self):
        self._t0_complete()
        self._power_on()
        self.story.enter_t7()

    def _chapter2_t7_entry_dialogue(self):
        self._chapter2_t7_power_on()
        self.story.start_dialogue("scene_11_entry", after_action="return_to_space")

    def _chapter2_t3(self):
        self._t0_complete()
        self._power_on()
        self._progress(
            events=("t7_rubbing_completed", "t7_letter_read", "t7_completed", "t3_unlocked"),
            items=("t7_letter", "rubbing_paper"),
            knowledge=("number_0347", "future_age_14"),
            puzzles=("t7_desk_drawer",),
        )
        self.story.enter_t3()

    def _chapter2_t3_capsule_found(self):
        self._chapter2_t3()
        self.story.finish_dialogue_action()
        self._progress(events=("t3_windowsill_searched", "t3_time_capsule_found"))

    def _chapter2_t3_before_carving(self):
        self._chapter2_t3_capsule_found()
        self._progress(
            events=("t3_capsule_opened",),
            items=("past_fragment", "t3_note", "seed_bag", "t3_knife"),
            puzzles=("t3_time_capsule",),
        )

    def _flower_checkpoint(self, stage):
        if stage == "empty":
            self._chapter2_t0()
            self.story.finish_dialogue_action()
            return
        self._chapter2_t3_before_carving()
        self._progress(events=("t3_0347_carved", "t3_completed", "scene_10_entered_once", "scene_11_entered_once"))
        if stage == "seed":
            return
        self.game.add_item("watering_can")
        t = self.game.chapter2_time
        t.set_curtain("T3", True)
        self.game.plant_seed()
        t.water("T3")
        self.story.enter_t0()
        if stage == "bud":
            return
        if stage != "wilted":
            t.water("T0")
            t.set_curtain("T0", False)
        self.story.enter_t7()
        if stage == "done":
            self.game.add_item("future_fragment")

    def _chapter2_scene13_start(self):
        self._flower_checkpoint("done")
        self.story.return_to_chapter2_corridor()

    def _chapter2_scene13_fragments(self):
        self._chapter2_scene13_start()
        self.story.finish_dialogue_action()

    def _anchor_fragments_placed(self):
        self._chapter2_scene13_fragments()
        self.game.scene13_anchor_slots.update({
            slot: f"{slot}_fragment" for slot in ("past", "present", "future")
        })
        self._progress(events=("anchor_fragments_placed", "anchor_age_puzzle_ready", "anchor_age_ui_opened"))

    def _chapter2_scene13_age(self):
        self._anchor_fragments_placed()
        self.interaction.open_anchor_age_verification()

    def _chapter2_scene13_completed(self):
        self._anchor_fragments_placed()
        self._progress(events=("anchor_verified", "space_d_unlocked"), puzzles=("anchor_age_verification",))

    def _chapter2_scene14(self):
        self._chapter2_scene13_completed()
        self.story.start_scene_14()

    def _chapter2_end(self):
        # 沿用Ｄ門測試點的完整前置狀態
        self._chapter2_scene13_completed()
        self.story.finish_chapter2()

    def _chapter3_bridge(self):
        self._chapter2_end()
        self.story.start_chapter3()

    def _chapter3_scene16(self):
        self._chapter2_end()
        self.story.start_scene_16()

    def _chapter3_d1_entry(self):
        self._chapter3_scene16()

    def _chapter3_d1_free(self):
        self._chapter3_scene16()
        self.story.finish_dialogue_action()

    def _chapter3_mechanism_checkpoint(self, stage, room):
        self._chapter3_d1_free()
        operations = (
            ("D3", "d_valve", "打開排水輪"),
            ("D2", "d_tank", "拾取金屬把手"),
            ("D1", "d_sink", "裝上把手"),
            ("D3", "d_valve", "關閉排水輪"),
            ("D1", "d_sink", "打開水龍頭"),
            ("D3", "d_white_door", "開啟白門"),
        )
        for space, object_id, action in operations[:stage]:
            # 測試點重播和正式遊玩相同的操作
            self.game.enter_space(space)
            self.game.chapter3_mechanisms.operate(self.game, object_id, action)
        self.game.enter_space(room)

    def _chapter3_d2_initial(self):
        self._chapter3_mechanism_checkpoint(0, "D2")

    def _chapter3_d3_initial(self):
        self._chapter3_mechanism_checkpoint(0, "D3")

    def _chapter3_d2_drained(self):
        self._chapter3_mechanism_checkpoint(1, "D2")

    def _chapter3_d2_handle(self):
        self._chapter3_mechanism_checkpoint(2, "D2")

    def _chapter3_d1_installed(self):
        self._chapter3_mechanism_checkpoint(3, "D1")

    def _chapter3_before_power(self):
        self._chapter3_mechanism_checkpoint(4, "D1")

    def _chapter3_powered(self):
        self._chapter3_mechanism_checkpoint(5, "D1")

    def _chapter3_d3_ready(self):
        self._chapter3_mechanism_checkpoint(5, "D3")

    def _chapter3_d3_open(self):
        self._chapter3_mechanism_checkpoint(6, "D3")

    def _chapter3_scene17(self):
        self._chapter3_d3_open()
        self.game.add_item("photo_1")
        self.story.chapter3.start_front_room()

    def _chapter3_photo(self):
        self._chapter3_scene17()
        self.story.finish_dialogue_action()

    def _chapter3_palm(self):
        self._chapter3_photo()
        self.story.chapter3.present_evidence("photo_1")
        self.story.finish_dialogue_action()

    def _chapter3_flicker(self):
        self._chapter3_palm()
        self.story.chapter3.present_evidence("d_palm")
        self.story.dialogue_controller.current_index = 2

    def _chapter3_scene18(self):
        self._chapter3_flicker()
        self.story.finish_dialogue_action()

    def _chapter3_choices(self):
        self._chapter3_scene18()
        self.story.finish_dialogue_action()

    def _chapter3_a(self):
        self._chapter3_choices()
        self.story.chapter3.select_branch("A")

    def _chapter3_b(self):
        self._chapter3_choices()
        self.story.chapter3.select_branch("B")

    def _chapter3_c(self):
        self._chapter3_choices()
        self.story.chapter3.select_branch("C")

    def _chapter3_count_start(self):
        self._chapter3_a()
        self.story.finish_dialogue_action()

    def _count_round(self, amount, dt=5):
        self.game.counting.submit(amount)
        self.story.chapter3.update_counting(dt, roll=lambda _low, _high: 3)

    def _chapter3_count_wait(self):
        self._chapter3_count_start()
        self._count_round(1)

    def _chapter3_count_nian(self):
        self._chapter3_count_start()
        self._count_round(1, STEP_SECONDS)

    def _chapter3_count_near(self):
        self._chapter3_count_start()
        # 以合法回合重播直到剩下最後數字
        for _ in range(3):
            self._count_round(1)

    def _chapter3_count_failed(self):
        self._chapter3_count_start()
        for amount in (2, 1, 1):
            self._count_round(amount)

    def _chapter3_final_choice(self):
        self._chapter3_count_near()
        self._count_round(1)
        self.story.finish_dialogue_action()

    def _chapter3_final_a(self):
        self._chapter3_final_choice()
        self.story.chapter3.select_final_branch("A")

    def _chapter3_final_b(self):
        self._chapter3_final_choice()
        self.story.chapter3.select_final_branch("B")

    def _chapter3_final_c(self):
        self._chapter3_final_choice()
        self.story.chapter3.select_final_branch("C")

    def _chapter3_end_a(self):
        self._chapter3_final_a()
        self.story.finish_dialogue_action()

    def _chapter3_end_b(self):
        self._chapter3_final_b()
        self.story.finish_dialogue_action()

    def _chapter3_end_c(self):
        self._chapter3_final_c()
        self.story.finish_dialogue_action()

    def _chapter4_a_intro(self):
        self._chapter3_end_a()
        self.game.complete_event("chapter_1_completed")  # 補齊第四章試玩用的前置完成旗標
        self.story.chapter3.continue_to_chapter4()

    def _chapter4_b_checkpoint(self, preset_id):
        index = [key for key, _ in DEV_PRESETS["Chapter 4 B"]].index(preset_id)
        self._chapter3_end_b()
        self.game.complete_event("chapter_1_completed")
        self.story.chapter3.continue_to_chapter4()
        finish = self.story.finish_dialogue_action
        chapter = self.story.chapter4
        # 循正式互動建立各測試點的前置狀態
        steps = [
            finish,
            *(lambda obj=obj: (chapter.open_ward_object(obj), finish()) for obj in ACTIVITIES[:3]),
            lambda: chapter.open_ward_object("b_diary"),
            finish,
            finish,
            lambda: chapter.board_action("wax"),
            lambda: chapter.board_action("wait"),
        ]
        # 正確工具可在沒有錯誤測試的情況下驗證
        if index >= 10:
            steps = steps[:7] + [
                lambda: chapter.board_action("wood"),
                lambda: chapter.board_action("wait"),
                finish,
                finish,
                *(lambda emblem=emblem: chapter.board_action(emblem) for emblem in EMBLEMS[:2]),
                lambda: chapter.board_action(EMBLEMS[2]),
                finish,
                finish,
                finish,
            ]
            index -= 2
        for step in steps[:index]:
            step()
        if preset_id.endswith("_last_line"):
            dialogue = self.story.dialogue_controller
            dialogue.current_index = len(dialogue.lines) - 1

    def _chapter4_c_checkpoint(self, preset_id):
        index = [key for key, _ in DEV_PRESETS["Chapter 4 C"]].index(preset_id)
        self._chapter3_end_c()
        self.game.complete_event("chapter_1_completed")
        self.story.chapter3.continue_to_chapter4()
        finish = self.story.finish_dialogue_action
        inspect = self.story.chapter4.inspect_lab_object
        action = self.story.chapter4.time_link_action
        # 以正式前置流程建立實驗室測試點
        steps = (finish, finish, lambda: inspect(INVESTIGATIONS[0]),
                 lambda: [inspect(key) for key in INVESTIGATIONS[1:]],
                 lambda: inspect(PALM), finish,
                 lambda: (action("carve"), action("present")),
                 lambda: (action("rub"), action("future")),
                 lambda: action("reply"))
        for step in steps[:index]:
            step()
        if index < len(steps) + 1:
            return
        finish()
        finish()
        stage = preset_id.removeprefix("chapter4_c_")
        timing = self.story.chapter4.timing_action
        if stage == "timing":
            return
        if stage == "test":
            timing(("test_beat", 4))
            timing("send_test")
            timing("blue")
            return
        # 以正式播放產生成功與失敗結果
        for beat in (1, 4, 7 if stage == "error" else 6):
            timing(("plan_beat", beat))
        timing("blue")
        timing(("play", "plan"))
        self.story.chapter4.update_timing(6.0)
        if stage in ("error", "confirmed"):
            return
        finish()
        timing("transfer")
        if stage == "transfer":
            return
        finish()
        if stage == "crossroads":
            action("receive")
            finish()

    def _chapter4_echo_checkpoint(self, preset_id):
        step = [key for key, _ in DEV_PRESETS["Chapter 4 Echo"]].index(preset_id)
        self._chapter4_c_checkpoint("chapter4_c_crossroads")
        if step == 0:
            return
        echo = self.story.chapter4.echo
        finish = self.story.finish_dialogue_action
        echo.action("c4_echo_door", "enter")
        finish()

        def station(room, target, action="operate"):
            echo.show_room(room)
            echo.action(target, action)

        def code(room, target, digits):
            echo.show_room(room)
            for index, digit in enumerate(digits):
                for _ in range(int(digit)):
                    echo.action(target, (index, 1))
            echo.action(target, "submit")
            finish()

        # 以同一組操作取得正式前置道具
        if step >= 3:
            station("E2_PAST", "e2_frame", "triangle")
        if step >= 4:
            station("E2_NOW", "e2_paper")
        if step >= 5:
            station("E2_FUTURE", "e2_page")
        if step >= 6:
            code("E2_HALL", "e2_anchor", "0346")
        if step >= 9:
            station("E3_MACHINE", "e3_valve")
        if step >= 10:
            station("E3_WARD", "e3_monitor")
            finish()
        if step >= 11:
            code("E3_HALL", "e3_gate", "97")
        if step >= 12:
            station("E4_LAB", "e4_clock")
        if step >= 13:
            station("E4_LAB", "e4_chute")
        if step >= 14:
            station("E4_LAB", "e4_home")
            if step == 15:
                finish()
            return
        echo.show_room({
            1: "E2_HALL", 2: "E2_PAST", 3: "E2_NOW", 4: "E2_FUTURE", 5: "E2_HALL",
            6: "E3_WARD", 7: "E3_MACHINE", 8: "E3_HALL", 9: "E3_WARD",
            10: "E3_HALL", 11: "E4_LAB", 12: "E4_LAB", 13: "E4_LAB",
        }[step])

    def _chapter4_final_checkpoint(self, preset_id):
        stage = preset_id.removeprefix("chapter4_final_")
        if stage == "echo":
            self._chapter4_echo_checkpoint("chapter4_echo_done")
            return
        self._chapter4_c_checkpoint("chapter4_c_crossroads")
        if stage == "lab":
            return
        final = self.story.chapter4.final
        finish = self.story.finish_dialogue_action
        final.start()
        if stage == "intro":
            return
        finish()
        if stage == "099":
            return
        if stage in ("draft", "return"):
            final.coordinate_action((0, 1))
            if stage == "return":
                final.coordinate_action("back")
            return
        true_stages = ("goodbye", "clock", "years", "other", "count", "true")
        if stage in true_stages:
            final.coordinate_action((0, 1))
        final.coordinate_action((1, 1))
        final.coordinate_action((2, 1))
        if stage in true_stages:
            final.coordinate_action((2, 1))
        final.coordinate_action("submit")
        if stage in ("goodbye", "zero"):
            return
        finish()
        dialogue = self.story.dialogue_controller
        if stage in true_stages:
            indices = {"clock": 0, "years": 4, "other": 9, "count": 12}
            if stage == "true":
                finish()
            else:
                dialogue.current_index = indices[stage]
            return
        if stage == "wake":
            return
        finish()
        if stage == "ward":
            return
        final.inspect("d_clock")
        if stage == "partial":
            self.game.zero_investigation.station = None
            return
        self.interaction.open_zero_station("d_photo")
        if stage == "front":
            return
        final.zero_action("d_photo", "flip")
        self.interaction.interaction_ui.close()
        if stage in ("back", "dents"):
            dialogue.current_index = 1 if stage == "back" else 3
            return
        finish()
        final.inspect("d_mirror")
        final.inspect("d_diary")
        final.inspect("d_door")
        if stage == "ready":
            self.game.zero_investigation.station = None
            return
        final.zero_action("d_door", "operate")
        if stage == "door":
            return
        finish()
        if stage == "hidden":
            final.update_silence(3.0)
            finish()

    def _chapter4_memory_checkpoint(self, completed=0, active=None):
        self._chapter4_a_intro()
        self.story.finish_dialogue_action()
        # 測試點使用正式門操作及完成流程
        for key in ("T-3", "T+0", "T+7")[:completed]:
            self.story.chapter4.open_memory(key)
            self.story.finish_dialogue_action()
        if active is not None:
            self.story.chapter4.open_memory(active)

    def _chapter4_a_doors(self):
        self._chapter4_memory_checkpoint()

    def _chapter4_a_past(self):
        self._chapter4_memory_checkpoint(active="T-3")

    def _chapter4_a_present(self):
        self._chapter4_memory_checkpoint(active="T+0")

    def _chapter4_a_future(self):
        self._chapter4_memory_checkpoint(active="T+7")

    def _chapter4_a_one(self):
        self._chapter4_memory_checkpoint(completed=1)

    def _chapter4_a_two(self):
        self._chapter4_memory_checkpoint(completed=2)

    def _chapter4_a_all(self):
        self._chapter4_memory_checkpoint(completed=3)

    def _chapter4_a_link(self):
        self._chapter4_a_all()
        self.story.chapter4.continue_memories()

    def _chapter4_a_run(self):
        self._chapter4_a_link()
        self.story.finish_dialogue_action()

    def _parkour_checkpoint(self, section, *, x=None, time=0, preview=False):
        self._chapter4_a_run()
        # 重用正式進場並建立已完成區段紀錄
        self.game.parkour = ParkourManager.from_dict({
            "section": section, "completed": list(range(section)),
            "failures": [0, 0, 3 if preview else 0], "preview_seen": False,
        })
        for index in range(section):
            self.game.complete_event(f"chapter4_a_anchor_{index + 1}")
        if x is not None:
            self.game.parkour.x = x
        self.game.parkour.time = time

    def _chapter4_a_lift(self):
        self._parkour_checkpoint(0, x=320, time=.33)

    def _chapter4_a_run_two(self):
        self._parkour_checkpoint(1)

    def _chapter4_a_cart(self):
        self._parkour_checkpoint(1, x=383, time=.24)

    def _chapter4_a_shutter(self):
        self._parkour_checkpoint(1, x=811, time=3.3)

    def _chapter4_a_run_three(self):
        self._parkour_checkpoint(2)

    def _chapter4_a_paper(self):
        self._parkour_checkpoint(2, x=349, time=1.9)

    def _chapter4_a_paper_hint(self):
        self._parkour_checkpoint(2, preview=True)

    def _chapter4_a_anchors(self):
        self._chapter4_a_run_three()
        self.game.parkour.completed.append(2)
        self.story.chapter4.finish_parkour_section()

    def _chapter4_a_lab(self):
        self._chapter4_a_anchors()
        self.story.finish_dialogue_action()

    def _chapter4_a_good_story(self):
        self._chapter4_a_lab()
        self.story.finish_dialogue_action()

    def _chapter4_a_good_complete(self):
        self._chapter4_a_good_story()
        self.story.finish_dialogue_action()
