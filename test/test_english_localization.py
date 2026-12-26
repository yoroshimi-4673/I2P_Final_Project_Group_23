import json
import re
import unittest
from string import Formatter

from localization import CATALOG_PATH, get_language, set_language, translate
from managers.sixty_seven_manager import PENALTY_MS, ROUND_TIMES


DATA = CATALOG_PATH.parents[1]


class EnglishLocalizationTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(set_language, get_language())
        set_language("en")

    def test_catalog_integrity(self):
        pairs = json.loads(CATALOG_PATH.read_text(encoding="utf-8"), object_pairs_hook=list)
        self.assertEqual(len(pairs), len(dict(pairs)))
        formatter = Formatter()

        def fields(text):
            return sorted((name, fmt, conv) for _, name, fmt, conv in formatter.parse(text)
                          if name is not None)

        for key, value in pairs:
            with self.subTest(key=key):
                self.assertTrue(key.strip() and value.strip())
                self.assertNotRegex(value, "[一-鿿]")
                self.assertEqual(fields(key), fields(value))
                for symbol in "↑↓←→∞①②③":
                    self.assertEqual(key.count(symbol), value.count(symbol))

    def test_game_data_coverage(self):
        def check(value):
            if isinstance(value, dict):
                for child in value.values():
                    check(child)
            elif isinstance(value, list):
                for child in value:
                    check(child)
            elif isinstance(value, str) and re.search("[一-鿿]", value):
                if not re.search(r"素材庫|\.png|\.jpg|\.mp3|assets/", value):
                    self.assertNotRegex(translate(value), "[一-鿿]", value)

        for name in ("characters", "codex", "dialogue", "endings", "levels",
                     "objects", "parkour_levels", "puzzles", "ui_layout"):
            with self.subTest(name=name):
                check(json.loads((DATA / (name + ".json")).read_text(encoding="utf-8-sig")))

    def test_names_items_and_easter_eggs(self):
        for key, expected in {
            "黎念": "Li Nian", "黎琛": "Li Chen", "奶龍玩偶": "Nailoong Plush",
            "缺失的像素": "Missing Pixel", "籃球天才": "Basketball Prodigy",
            "67王": "67 King", "海水過濾器": "Seawater Filter", "水槽": "Water Tank",
            "排水輪": "Drain Wheel", "拓印紙": "Rubbing Paper", "種子袋": "Seed Bag",
            "澆水壺": "Watering Can", "道具欄": "Inventory", "道具圖鑑": "Item Codex",
        }.items():
            with self.subTest(key=key):
                self.assertEqual(translate(key), expected)

    def test_endings(self):
        endings = json.loads((DATA / "endings.json").read_text(encoding="utf-8"))
        self.assertEqual({v["title"]: translate(v["title"]) for v in endings.values()}, {
            "明天見": "See You Tomorrow", "第一天": "The First Day",
            "一百零一": "One Hundred and One", "第零個世界": "World Zero",
            "瘋狂水世界 啟動！": "Crazy Water World: Activate!", "數完了": "Finished Counting",
        })

    def test_clues(self):
        for key, clue in {
            "今天陪她只有一小時。本月缺席：2 次。": "Absences this month: 2.",
            "二月的日記頁。本月缺席：3次。": "Absences this month: 3.",
            "她問我，爸爸為什麼總是在加班。本月缺席：5 次。": "Absences this month: 5.",
            "四月的日記頁。本月缺席：8次。": "Absences this month: 8.",
            "五月的日記頁。本月缺席：13次。": "Absences this month: 13.",
            "六月：本月缺席：＿＿ 次（還沒到）": "__",
            "白廊 · 可輸入 0346": "Enter 0346", "D3 · 可輸入 97": "Enter 97",
            "拓印完成的紙。上面微微地刻著「0347」四個數字，下面還有一行小字：「刻給還沒出生的我們。」": "0347",
            "請填寫三個時間的年齡。": "ages for all three time periods",
            "每回合數一至三個，跳過含 7 的數字。": "one to three numbers per turn, skipping any number containing 7",
            "回到 T+0，留意花苞與窗邊光線的變化。": "Watch the bud and the light",
            "進入過去前，請注意：來自未來與現在的物品將化為灰燼。": "Future and Present will turn to ash",
        }.items():
            with self.subTest(key=key):
                self.assertNotRegex(translate(key), "[一-鿿]")
                self.assertIn(clue, translate(key))

    def test_race(self):
        self.assertEqual(translate("挑戰67王，三輪全勝獲得「67王」徽章。"),
                         "Win all three rounds to earn the 67 King badge.")
        self.assertIn(f"{PENALTY_MS / 1000:.2f} s", translate("按錯不計次，每次加罰 0.67 秒。"))
        template = translate("第 {round}/3 輪　目標 {time:.2f} 秒")
        self.assertEqual([template.format(round=i, time=ms / 1000)
                          for i, ms in enumerate(ROUND_TIMES, 1)],
                         ["Round 1/3    Target 10.00 s", "Round 2/3    Target 8.00 s",
                          "Round 3/3    Target 6.70 s"])

    def test_assembled_prompts(self):
        for size in (2, 3, 4, 6):
            self.assertEqual(translate(f"請輸入完整{size}位內容。"), f"Enter all {size} digits.")
        for slot in (1, 2, 3):
            self.assertEqual(translate(f"確定要刪除 存檔 {slot} 嗎？"), f"Delete Save {slot}?")
            self.assertEqual(translate(f"存檔 {slot} 已刪除。"), f"Save {slot} deleted.")
        for beat in (3, 6, 8):
            self.assertEqual(translate(f"讓訊號在第 {beat} 拍抵達"),
                             f"Make the signal arrive on beat {beat}.")

    def test_letter_and_rubbing_clues(self):
        from ui.english_art import LETTER

        dots = [line.count("•") for line in LETTER.splitlines()[:3]]
        self.assertEqual(dots, [3, 0, 7])
        self.assertIn("14", LETTER)
        dialogue = json.loads((DATA / "dialogue.json").read_text(encoding="utf-8"))
        rubbing = translate(dialogue["scene_11_rubbing"][1]["text"])
        self.assertIn("0 3 4 7", rubbing)
        self.assertIn("Carved for us before we were born.", rubbing)

    def test_time_link_objectives_follow_the_actions(self):
        # These legacy objective keys mention 7, the separate palm scanner clue.
        for action, clue in (
            ("在過去頁刻下 7", "triangle"),
            ("在現在頁拓印 7", "rubbing"),
            ("在未來頁回覆訊號", "two dots"),
        ):
            objective = translate(f"在時間連結介面{action}。")
            self.assertIn(clue, objective)
            self.assertNotIn("7", objective)

    def test_puzzle_and_tutorial_wording(self):
        from mechanisms.chapter4.timing_calibration import RECEIVE_WINDOWS

        timing = translate("依照收到的回聲校準第八拍，讓兩座控制台同時確認。")
        self.assertEqual(tuple(map(int, re.findall(r"\d+", timing))), RECEIVE_WINDOWS)
        transfer = translate("在藍色控制台送出測試，確認後傳送樣本與實驗資料。")
        self.assertIn(translate("傳輸樣本與資料"), transfer)
        self.assertNotIn("test signal", transfer.lower())
        self.assertIn("nearby", translate("（關閉時靠近才顯示）"))
        self.assertIn(translate("互動標記"), translate("點擊上方「互動標記」可切換顯示所有可互動物件位置"))
        self.assertEqual(translate("1 件"), "1 item")
        self.assertEqual(translate("{count} 件").format(count=2), "2 items")

    def test_split_item_descriptions_match(self):
        objects = json.loads((DATA / "objects.json").read_text(encoding="utf-8"))
        description = objects["d_seawater_filter"]["description"]
        sentences = [part + "。" for part in description.rstrip("。").split("。")]
        self.assertEqual(translate(description), " ".join(map(translate, sentences)))
        self.assertIn(translate("水槽").lower(), translate(description).lower())

    def test_switch_languages(self):
        for language, expected in (("en", "Ending Gallery"), ("zh-TW", "結局圖鑑"),
                                   ("en", "Ending Gallery")):
            set_language(language)
            self.assertEqual(translate("結局圖鑑"), expected)
