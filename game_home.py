import json
import sys
from pathlib import Path

import pygame
from localization import translate
from controllers.button_focus import ARROWS, ENTER, ButtonFocus, rectangles

from ui.codex_ui import CodexUI
from mechanisms.chapter3.chapter3_mechanisms import ROOMS
from story.chapter3_story import EVIDENCE, BAD_END
from story.chapter4_story import (
    B_COMPLETE, B_DIALOGUES, C_DIALOGUES, C_TIME_RETURN, C_TIME_REPLY, C_RECEIVED, COMPLETE, GOOD_END,
    ROUTE_A_SCENES, ROUTE_B_SCENES, ROUTE_C_SCENES,
)
from mechanisms.chapter4.day_cycle import WARD
from managers.ending_manager import EndingManager
from ui.parkour_ui import ParkourUI
from ui.time_link_ui import TimeLinkUI
from ui.timing_calibration_ui import TimingCalibrationUI
from story.echo_story import ECHO_BACKGROUNDS, ECHO_SCENES
from story.final_story import D_PHOTO, D_WAKE, D_DOOR, ENDINGS_BY_SCENE, FINAL_SCENES
from mechanisms.chapter4.zero_investigation import PHOTO as ZERO_PHOTO, ZERO_SCENE
from ui.coordinate_ui import draw_coordinates, draw_photo_back
from game_states import COORDINATES, ZERO_SILENCE
from controllers.frame_sequence import BRIDGE_BACKGROUND, make_bridge_sequence

from ui.terminal_readings import remember_terminal_line
from ui.dialogue_ui import (
    DialogueController,
    ChoiceController,
    draw_dialogue_box,
    draw_choice_panel
)

from managers.game_manager import GameManager, OBJECTS
from managers.puzzle_manager import PuzzleManager
from controllers.puzzle_controller import PuzzleController
from managers.map_manager import MapManager
from managers.interaction_target_manager import InteractionTargetManager
from managers.pathfinding_manager import PathfindingManager
from managers.story_manager import StoryManager

from player import Player #匯入角色移動模組

from controllers.interaction_controller import InteractionController
from controllers.hotbar_controller import HotbarController
from controllers.navigation_controller import NavigationController
from controllers.polygon_editor_controller import PolygonEditorController
from ui.polygon_editor_ui import PolygonEditorUI
from controllers.codex_controller import CodexController
from controllers.settings_controller import SettingsController
from managers.audio_manager import AudioManager, MenuVoice
from ui.audio_preview import AudioPreview
from managers.audio_events import AudioEvents
from ui.scene_effects import SceneEffects, illustration
from controllers.save_controller import SaveController
from ui.demo_ending import DemoEnding
from controllers.developer_controller import DeveloperController
from ui.developer_ui import DeveloperUI
from ui.save_ui import SaveUI

from game_states import (
    DIALOGUE,
    CHOICE,
    SPACE,
    PASSWORD,
    SUCCESS,
    COUNTING,
    DAY_BOARD,
    TIME_LINK,
    TIMING_CALIBRATION,
    MEMORY_DOORS,
    PARKOUR,
    GAME_OVER
)

from ui.game_ui import GameUI

from ui.interaction_ui import InteractionUI


# ============================================================
# 初始化
# ============================================================

pygame.init()
pygame.key.stop_text_input()

DEBUG_COLLISION = True  # 正式遊玩預設隱藏碰撞校正圖層
POLYGON_EDITOR_ENABLED = True  # Enable mouse and keyboard polygon editing
DEVELOPER_MODE_ENABLED = True
DEMO_BUTTON_ENABLED = True
BASE_DIR = Path(__file__).resolve().parent  # 取得目前專案根目錄位置

LEVELS_PATH = (
    BASE_DIR
    / "data"
    / "levels.json"
)

DIALOGUE_PATH = (
    BASE_DIR
    / "data"
    / "dialogue.json"
)

UI_LAYOUT_PATH = (
    BASE_DIR
    / "data"
    / "ui_layout.json"
)

CODEX_PATH = (
    BASE_DIR
    / "data"
    / "codex.json"
)


def load_json(path):
    """讀取指定JSON資料檔案。"""

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file)


levels = load_json(
    LEVELS_PATH
)

objects = OBJECTS

puzzles = load_json(BASE_DIR / "data" / "puzzles.json")

dialogues = load_json(
    DIALOGUE_PATH
)

ui_layout = load_json(
    UI_LAYOUT_PATH
)

codex_data = load_json(
    CODEX_PATH
)

# ============================================================
# Pygame Window
# ============================================================

base_resolution = ui_layout["base_resolution"]
FIXED_WINDOW_SIZE = (base_resolution["width"], base_resolution["height"])
screen = pygame.display.set_mode(FIXED_WINDOW_SIZE)


def ensure_fixed_window():
    """忽略過期的事件尺寸，只有原生視窗或畫布確實偏離才重建。"""
    global screen
    if screen.get_size() != FIXED_WINDOW_SIZE or pygame.display.get_window_size() != FIXED_WINDOW_SIZE:
        screen = pygame.display.set_mode(FIXED_WINDOW_SIZE)


pygame.display.set_caption(
    "數到100"
)

clock = pygame.time.Clock()


# ============================================================
# Managers
# ============================================================

game = GameManager()
ending_manager = EndingManager()
try:
    game.unlocked_endings = ending_manager.unlocked()
except (OSError, ValueError) as error:
    print(f"[Endings] {error}")
    game.unlocked_endings = set()
puzzle_manager = PuzzleManager(game, puzzles, objects)
puzzle_controller = PuzzleController(puzzle_manager)  # 所有謎題共用單一輸入控制器

game_ui = GameUI(
    ui_layout,
    levels,
    objects
)

# 集中管理Space版面、碰撞、互動範圍與出生點
map_manager = MapManager(
    ui_layout,
    game_ui,
    game
)
polygon_editor_controller = PolygonEditorController(ui_layout, game_ui)
polygon_editor_ui = PolygonEditorUI(game_ui.font_ui, game_ui.font_small)
pathfinding_manager = PathfindingManager(game_ui)
interaction_target_manager = InteractionTargetManager(ui_layout, game_ui, game)  # 提示與按鍵共用同一套目標選擇

dialogue_controller = DialogueController(
    typing_speed=ui_layout["story_dialogue"]["typing_speed"],
)
story_dialogue_box = game_ui.story_dialogue_box

choice_controller = ChoiceController()

# 集中管理第一章劇情流程與Dialogue後續動作
story_manager = StoryManager(
    game,
    dialogue_controller,
    choice_controller,
    dialogues
)

interaction_ui = InteractionUI(
    game_ui,
    game,
    objects,
    levels,
    puzzle_controller
)

codex_ui = CodexUI(
    game_ui,
    codex_data,
    objects
)

interaction_controller = InteractionController(
    interaction_ui,
    story_manager,
    game,
    puzzle_controller
)

hotbar_controller = HotbarController(
    game,
    game_ui,
    interaction_ui,
    interaction_controller
)

# 集中管理Codex導覽與輸入
codex_controller = CodexController(
    codex_ui
)

# 集中管理音量與Settings輸入
settings_controller = SettingsController()

# ============================================================
# Player
# ============================================================

# 建立正式遊戲使用的玩家物件
PLAYER_VISUAL_SCALE = 1.5
player = Player(
    x=100,
    y=100,
    width=40,
    height=40,
    speed=200,
    sprite_path=BASE_DIR / "assets" / "素材庫" / "角色" / "main_character.png",
    visual_scale=PLAYER_VISUAL_SCALE
)
navigation_controller = NavigationController(
    pathfinding_manager, player, game, interaction_target_manager, interaction_controller
)

# 儲存目前玩家持續按住的移動按鍵
pressed_keys = set()
parkour_keys = set()
parkour_jump = False
parkour_focused = True

# 記錄Player目前已套用出生點的空間
last_player_space = None

def draw_dashed_line(
    surface,
    color,
    start_pos,
    end_pos,
    width=2,
    dash_length=12,
    space_length=14
):
    """繪製滑鼠導航使用的虛線路徑。"""

    start = pygame.Vector2(
        start_pos
    )

    end = pygame.Vector2(
        end_pos
    )

    difference = end - start
    distance = difference.length()

    if distance == 0:
        return

    direction = difference.normalize()
    current_distance = 0.0

    while current_distance < distance:

        dash_start = (
            start
            + direction
            * current_distance
        )

        dash_end_distance = min(
            current_distance
            + dash_length,
            distance
        )

        dash_end = (
            start
            + direction
            * dash_end_distance
        )

        pygame.draw.line(
            surface,
            color,
            dash_start,
            dash_end,
            width
        )

        current_distance += (
            dash_length
            + space_length
        )


def draw_player_navigation_guide(
    surface
):
    """顯示滑鼠自動移動的虛線與終點標記。"""

    remaining_points = player.path_points[player.path_index:]
    if not remaining_points:
        return

    target_color = (
        255,
        215,
        0
    )

    start = player.rect.center
    for point in remaining_points:
        draw_dashed_line(surface, target_color, start, point, width=2, dash_length=12, space_length=14)
        start = point

    # 使用空心圓標示角色真正導航終點
    pygame.draw.circle(
        surface,
        target_color,
        (round(start.x), round(start.y)),
        15,
        width=2
    )


def handle_hotbar_click(hotbar_data, mouse_pos):
    if hotbar_data is None:
        return False

    for index, rect in enumerate(hotbar_data["slots"]):
        if rect.collidepoint(mouse_pos):
            if hotbar_controller.select_slot(index):
                navigation_controller.cancel()
            return True  # 空格也攔截點擊避免觸發移動

    left = hotbar_data["left"]
    right = hotbar_data["right"]
    if left is not None and left.collidepoint(mouse_pos):
        moved = hotbar_controller.move_page_left()
    elif right is not None and right.collidepoint(mouse_pos):
        moved = hotbar_controller.move_page_right()
    else:
        return False

    if moved:
        navigation_controller.cancel()
    return True


def can_navigate_scene():
    return (
        ui_screen == UI_GAME
        and game.game_state == SPACE
        and ui_overlay is None
        and not interaction_ui.is_open()
        and not polygon_editor_controller.active
    )


def handle_exploration_click(
    position, surface, obstacles, walkable_polygon, object_rects, interaction_rects,
    hotbar_data, hide_player_this_frame,
):
    global show_interaction_markers

    # 1. 優先處理頂部導覽列按鈕（互動標記、道具圖鑑、音效開關）
    if space_hud_buttons.get("toggle_markers") and space_hud_buttons["toggle_markers"].collidepoint(position):
        show_interaction_markers = not show_interaction_markers
        if not game.has_event("tutorial_marker_done"):
            game.complete_event("tutorial_marker_done")
        return
    if space_hud_buttons.get("codex") and space_hud_buttons["codex"].collidepoint(position):
        open_codex(from_settings=False)
        return
    if space_hud_buttons.get("sound") and space_hud_buttons["sound"].collidepoint(position):
        settings_controller.volume = 0 if settings_controller.volume > 0 else settings_controller.last_volume
        return

    if hide_player_this_frame or not can_navigate_scene():
        return

    # 2. 處理右側面板「查看 [道具名]」按鈕與道具格點擊
    if handle_hotbar_click(hotbar_data, position):
        return

    # 3. 僅當點擊落在左側探索視窗框內時，換算成視窗內相對座標進行尋路移動
    vp_position = game_ui.screen_to_viewport(position, surface)
    if vp_position is None:
        return
    vp_surface = game_ui.get_space_viewport_surface(surface)
    # 偏移的標記可能疊在另一個物件上，點擊時沿用原物件的尋路與距離判定。
    for key, box in game_ui.visible_offset_markers.items():
        if key in object_rects and box.collidepoint(vp_position):
            vp_position = object_rects[key].center
            break
    navigation_controller.navigate_to_click(
        vp_position, vp_surface, obstacles, walkable_polygon, object_rects, interaction_rects
    )


def place_player_on_space_change(
    current_space, last_space, map_manager, player, screen, interaction_controller, pressed_keys
):
    """完成本幀的出生點配置，回傳是否應隱藏角色。"""
    if current_space is None or current_space == last_space:
        return False

    map_manager.place_player(
        player,
        current_space,
        screen,
        interaction_controller.pending_entry_rift,
        interaction_controller.pending_entry_object,
    )
    interaction_controller.pending_entry_rift = None  # 套用後清除一次性的裂隙入口
    interaction_controller.pending_entry_object = None  # 套用後清除一次性的房門入口
    if current_space == "D2" and interaction_controller.water_preset:
        interaction_controller.place_water_preset(player, screen)
    if current_space == "CH2_CORRIDOR" and interaction_controller.basketball.preset:
        interaction_controller.basketball.place(player, screen)
    if current_space == "D3" and interaction_controller.race_preset:
        interaction_controller.place_race_preset(player, screen)
    if current_space == "CH2_RETRO_CREDITS":
        interaction_controller.on_credits_entered()
    pressed_keys.clear()  # 清除切換前殘留的方向鍵狀態
    return True


def draw_t7_power_outage_overlay(surface):
    if (
        game.current_space == "T7"
        and not game.has_event("t7_circuit_completed")
        and story_manager.pending_puzzle_id != "t7_circuit"
    ):
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 204))
        surface.blit(overlay, (0, 0))


def draw_dialogue_background(
    surface,
    mouse_pos,
    draw_player=True,
    flicker_elapsed=None
):
    """依目前場景繪製背景，Dialogue Box再獨立疊上。"""

    dialogue_id = (
        dialogue_controller.dialogue_id
    )

    cg = illustration(dialogue_controller)
    if cg and dialogue_id not in C_DIALOGUES:
        game_ui.draw_background_asset(surface, cg)
        return False

    if dialogue_id == "c3_water_ending":
        if story_manager.water and not game.demo_mode:
            story_manager.water.draw(game_ui, surface)
        return False

    if dialogue_id in ECHO_BACKGROUNDS:
        surface.fill((12, 18, 24))
        game_ui.draw_background_asset(surface, ECHO_BACKGROUNDS[dialogue_id])
        return

    if dialogue_id in C_DIALOGUES:
        line = dialogue_controller.get_current_line() or {}
        if line.get("blackout"):
            surface.fill((0, 0, 0))
            return
        surface.fill((12, 18, 24))
        default = ("三〇七病房_白天過場.png" if dialogue_id in (D_WAKE, D_DOOR, D_PHOTO)
                   else "原始實驗室_過場.png")
        game_ui.draw_background_asset(surface, cg or line.get("background", "assets/素材庫/第四章/原始場景/" + default))
        if time := line.get("clock"):
            area = game_ui.scale_rect(surface, dict(x=18, y=16, width=70, height=122))
            pygame.draw.rect(surface, (20, 27, 34), area)
            label = game_ui.font_ui.render(time, True, (230, 244, 243))
            surface.blit(label, label.get_rect(center=area.center))
        if dialogue_id == D_PHOTO:
            area = game_ui.scale_rect(surface, dict(x=221, y=52, width=358, height=280))
            draw_photo_back(game_ui, surface, area, dents=line.get("photo_dents", False))
        if dialogue_id in (C_TIME_REPLY, C_RECEIVED):
            area = game_ui.scale_rect(surface, dict(x=533, y=85, width=224, height=188))
            time_link_ui.draw_evidence(surface, game.time_link, area, receiving=dialogue_id == C_RECEIVED)
        return

    if dialogue_id in B_DIALOGUES:
        line = dialogue_controller.get_current_line() or {}
        if line.get("blackout"):
            surface.fill((0, 0, 0))
            return
        # 病房活動接回既有探索對話分支
        if game.current_space is None or line.get("background"):
            default = (
                "assets/素材庫/第三章/地圖/D3_走廊_通電.png"
                if dialogue_id in ("scene_21_b_imprinted", "scene_22_b")
                else "assets/素材庫/第四章/原始場景/三〇七病房_白天過場.png"
            )
            surface.fill((29, 32, 39))
            game_ui.draw_background_asset(surface, line.get("background") or default)
            return

    if dialogue_id and (dialogue_id.startswith(("scene_20_a", "scene_21_a", "scene_22_a"))
                        or dialogue_id == GOOD_END):
        game_ui.draw_memory_scene(surface, game, dialogue_id)
        return

    if dialogue_id and dialogue_id.startswith(("scene_17", "scene_18", "scene_19")):
        line = dialogue_controller.get_current_line() or {}
        game_ui.draw_chapter3_cinematic(surface, dialogue_id, flicker_elapsed)
        if line.get("blackout"):
            surface.fill((0, 0, 0))
        if dialogue_id.startswith("scene_19") and not line.get("blackout"):
            game_ui.draw_chapter3_final_status(surface, game.collapse.remaining, line.get("status"))
        return

    if dialogue_id == "scene_15":
        surface.fill((12, 18, 25))
        background = game_ui.load_image(BRIDGE_BACKGROUND)
        if background is not None:
            bridge_rect = game_ui.get_fitted_image_rect(background, surface.get_rect())
            game_ui.draw_asset(surface, BRIDGE_BACKGROUND, bridge_rect)
            if 1 <= dialogue_controller.current_index < 6:
                frame = bridge_animation.frame if dialogue_controller.current_index == 1 else bridge_animation.frames[-1]
                game_ui.draw_asset(surface, frame, bridge_rect)
        return

    if dialogue_id == "scene_14":
        surface.fill((12, 22, 48))
        return

    # 第一章開場仍保留原本特殊背景
    if dialogue_id == "intro":

        game_ui.draw_intro_background(
            surface,
            dialogue_controller
        )

        return

    # 第一章各選項的結果對話使用純黑背景
    if dialogue_id == "scene_04_choice_result":

        surface.fill((0, 0, 0))

        return

    # 第一章結尾尚未正式切入第二章
    if dialogue_id == "chapter_1_end":

        surface.fill(
            (255, 255, 255)
        )

        return

    if game.current_space is not None:
        # 有地圖的對話保留角色原始畫布座標
        surface.fill((14, 22, 24))
        viewport = game_ui.get_space_viewport_surface(surface)
        viewport_mouse = game_ui.screen_to_viewport(mouse_pos, surface)
        game_ui.draw_space(viewport, game, viewport_mouse or (-1, -1))
        if draw_player:
            player.draw(viewport)
        draw_t7_power_outage_overlay(viewport)
        return True  # 地圖對話同時保留探索介面

    # 沒有Space資料時才使用第一章307備援
    game_ui.draw_room_307(
        surface
    )


def draw_interaction_prompt(surface, target, animation=None):
    """依提示位置背景亮度自動產生高反差E鍵文字。"""

    if target is None:
        if animation:
            animation.draw_prompt(surface)
        return

    object_id = target[
        "id"
    ]

    object_data = objects.get(object_id, {})
    object_layout = (
        ui_layout
        .get(
            "spaces",
            {}
        )
        .get(
            game.current_space,
            {}
        )
        .get(
            "objects",
            {}
        )
        .get(
            object_id,
            {}
        )
    )

    if object_layout.get("interactive") is False:
        return

    object_name = object_data.get("name") or object_layout.get("label")
    # 第二章時間門直接顯示門名
    if game.current_space in ("T0", "T7", "T3") and object_data.get("type") == "time_exit":
        prompt_text = translate("[E]：離開房間")

    elif game.current_space == "CH2_CORRIDOR" and object_data.get("type") == "time_door":

        prompt_text = (
            f"[E] {translate(object_name or '')}"
        )

    elif (interaction_label := object_layout.get("interaction_label")):
        prompt_text = translate("[E] 互動：{name}").format(name=translate(interaction_label))

    elif object_id in ("t0_height_marks", "t7_height_marks", "t3_height_marks"):
        prompt_text = translate("[E] 互動：{name}").format(name=translate("門框"))

    else:
        prompt_text = (translate("[E] 互動：{name}").format(name=translate(object_name))
                       if object_name else translate("[E] 互動"))

    # 先用暫時文字取得真正尺寸
    measurement_surface = (
        game_ui.font_small.render(
            prompt_text,
            True,
            (255, 255, 255)
        )
    )

    prompt_x = (
        player.rect.centerx
        - measurement_surface.get_width()
        // 2
    )

    prompt_y = (
        player.rect.top
        - measurement_surface.get_height()
        - 10
    )

    prompt_x = max(
        8,
        min(
            prompt_x,
            surface.get_width()
            - measurement_surface.get_width()
            - 8
        )
    )

    prompt_y = max(
        8,
        prompt_y
    )

    sample_rect = pygame.Rect(
        prompt_x - 5,
        prompt_y - 4,
        measurement_surface.get_width() + 10,
        measurement_surface.get_height() + 8
    )

    # 避免取樣範圍超出螢幕
    sample_rect = sample_rect.clip(surface.get_rect())
    if sample_rect.width <= 0 or sample_rect.height <= 0:
        return

    # 讀取提示文字後方的平均背景顏色
    average_color = (
        pygame.transform.average_color(
            surface.subsurface(
                sample_rect
            )
        )
    )

    red = average_color[0]
    green = average_color[1]
    blue = average_color[2]

    # 使用感知亮度，而不是單純RGB平均
    luminance = (
        0.2126 * red
        + 0.7152 * green
        + 0.0722 * blue
    )

    # 亮背景→黑字；暗背景→白字
    if luminance >= 145:

        text_color = (
            20,
            20,
            25
        )

        outline_color = (
            245,
            245,
            245
        )

        backing_color = (
            255,
            255,
            255,
            80
        )

    else:

        text_color = (
            245,
            245,
            245
        )

        outline_color = (
            15,
            15,
            20
        )

        backing_color = (
            0,
            0,
            0,
            90
        )

    # 加一層半透明底框，處理花紋複雜背景
    backing = pygame.Surface(
        sample_rect.size,
        pygame.SRCALPHA
    )

    backing.fill(
        backing_color
    )

    prompt_x -= sample_rect.x
    prompt_y -= sample_rect.y

    # 先畫反色外框
    outline_surface = (
        game_ui.font_small.render(
            prompt_text,
            True,
            outline_color
        )
    )

    for offset_x, offset_y in (
        (-1, 0),
        (1, 0),
        (0, -1),
        (0, 1),
        (-1, -1),
        (1, -1),
        (-1, 1),
        (1, 1)
    ):

        backing.blit(
            outline_surface,
            (
                prompt_x + offset_x,
                prompt_y + offset_y
            )
        )

    # 最後畫真正文字
    prompt_surface = (
        game_ui.font_small.render(
            prompt_text,
            True,
            text_color
        )
    )

    backing.blit(prompt_surface, (prompt_x, prompt_y))
    if animation:
        animation.draw_prompt(surface, object_id, backing, sample_rect.topleft)
    else:
        surface.blit(backing, sample_rect.topleft)


# ============================================================
# Polygon Editor Debug Tools
# ============================================================


# ============================================================
# UI State
#
# 注意：
# 這些不是game_states.py的核心遊戲狀態。
# ============================================================

UI_MENU = "menu"
UI_GAME = "game"
UI_CODEX = "codex"
UI_GM_SKIP = "gm_skip"
UI_ENDING_CODEX = "ending_codex"

ui_screen = UI_MENU  # 記錄目前主要顯示的UI頁面
gm_selected_chapter = 1  # 記錄 GM 跳關目前選擇的章節頁籤
gm_trial_mode = False  # 試玩模式旗標（不寫入存檔）
demo_ending = DemoEnding()
bridge_animation = make_bridge_sequence()
flicker_elapsed = None
gm_skip_buttons = {}
ending_codex_buttons = {}
ending_codex_selection = None
ending_codex_return_screen = None
ending_codex_from_settings = False
menu_voice = MenuVoice()
OBSERVATION_MENU_CUE = pygame.event.custom_type()

ui_overlay = None  # 記錄Settings等覆蓋式介面

show_interaction_markers = False  # 預設隱藏，可由 HUD 手動開啟
space_hud_buttons = {}
save_controller = SaveController(
    settings=settings_controller, formal_play=lambda: ui_screen == UI_GAME and not gm_trial_mode,
    game=game, player=player, hotbar_controller=hotbar_controller,
    dialogue_controller=dialogue_controller, story_manager=story_manager,
)
story_manager.before_water = lambda size: save_controller.autosave_active_slot(
    screen.get_size(), player_viewport_size=size
)
save_ui = SaveUI(game_ui)
developer_controller = DeveloperController(
    game, story_manager, interaction_controller, enabled=DEVELOPER_MODE_ENABLED
)
developer_ui = DeveloperUI(game_ui)
parkour_ui = ParkourUI(game_ui)
time_link_ui = TimeLinkUI(game_ui)
timing_ui = TimingCalibrationUI(game_ui)
developer_buttons = {}
MENU_NAVIGATION_KEYS = {
    pygame.K_UP: "up", pygame.K_DOWN: "down",
    pygame.K_LEFT: "left", pygame.K_RIGHT: "right",
    pygame.K_RETURN: "enter", pygame.K_KP_ENTER: "enter",
    pygame.K_ESCAPE: "escape",
}
last_gameplay_frame = None

tutorial_guide_open = False  # 記錄是否開啟新手教學總覽視窗
tutorial_guide_buttons = {}

# ============================================================
# Game Flow
# ============================================================

def advance_current_dialogue():
    line = dialogue_controller.get_current_line() or {}  # 保留剛讀完的節點資料
    scene, index = dialogue_controller.dialogue_id, dialogue_controller.current_index
    if scene == "c3_water_ending":
        if story_manager.advance_water() == "dialogue_finished":
            finish_dialogue_and_open_ready_puzzle()
        return
    result = dialogue_controller.advance()
    if scene and result in ("next_line", "dialogue_finished"):
        remember_terminal_line(game, scene, index, line)
    if result in ("next_line", "dialogue_finished") and line.get("cue"):
        game.complete_event(line["cue"])  # 保留各幕獨立的音效觸發點
    if result == "dialogue_finished":
        finish_dialogue_and_open_ready_puzzle()
    elif result == "next_line" and line.get("item_notification"):
        interaction_controller.show_dialogue_item_notification(line["item_notification"])


def skip_current_dialogue():
    """直接跳過目前整段對話，保留該段最後的道具提示並銜接後續劇情或謎題。"""
    if dialogue_controller.dialogue_id in ("scene_09_terminal", "c3_water_ending", "scene_18_c"):
        return  # 首次規則禁止整段略過
    if dialogue_controller.dialogue_id == "scene_14" and game.demo_mode:
        return  # 試玩結尾須完整播完四句
    if dialogue_controller.dialogue_id in B_DIALOGUES | C_DIALOGUES or dialogue_controller.dialogue_id in ECHO_BACKGROUNDS:
        return  # 陪伴及結局必須播放到段落結束
    lines = getattr(dialogue_controller, "lines", [])
    start_idx = getattr(dialogue_controller, "current_index", 0)
    last_notification = None
    for line in lines[start_idx:]:
        if line.get("item_notification"):
            last_notification = line["item_notification"]

    if lines:
        dialogue_controller.current_index = len(lines) - 1

    result = dialogue_controller.advance(skip_pages=True)
    if result == "dialogue_finished":
        finish_dialogue_and_open_ready_puzzle()
        if last_notification and not interaction_ui.is_open():
            interaction_controller.show_dialogue_item_notification(last_notification)


def finish_dialogue_and_open_ready_puzzle():
    """對話結束後開啟已準備好的謎題介面。"""

    global last_player_space
    pending_puzzle_id = story_manager.pending_puzzle_id
    action = story_manager.finish_dialogue_action()
    if action == "dialogue_checkpoint":
        save_controller.dialogue_checkpoint(screen.get_size())
    if action == "demo_end":
        background = pygame.Surface(screen.get_size())
        draw_dialogue_background(background, (-1, -1), draw_player=False)
        demo_ending.start(background)  # 只擷取場景背景供結尾淡出
    if action == "chapter3_evidence":
        interaction_controller.sync_chapter3_evidence()
    if action == "open_anchor_terminal":
        interaction_controller.open_anchor_terminal()
    if action in ("chapter_2_end", "chapter_3_end"):
        if not (gm_trial_mode or game.demo_mode):
            save_controller.autosave_active_slot(screen.get_size())
        story_manager.resume_chapter_boundary()
    if action == "chapter4_b_respawn":
        last_player_space = None  # 下一輪醒來從病房門口開始
    if action == "chapter4_zero_photo":
        interaction_controller.show_dialogue_item_notification(ZERO_PHOTO)
        interaction_controller.interaction_ui.notification["zero_photo"] = True
    ending = {"bad_end_01": "bad_end_01", "chapter4_good_end": "tomorrow", "chapter4_normal_end": "first_day",
              "one_hundred_one": "one_hundred_one", "world_zero": "world_zero"}.get(action)
    if ending and not (gm_trial_mode or game.chapter3_trial or game.demo_mode or game.egg_save_locked):
        # 正式結局只在最後一句播完後解鎖
        try:
            ending_manager.unlock(ending)
            game.unlocked_endings = ending_manager.unlocked()
        except (OSError, ValueError) as error:
            print(f"[Endings] {error}")
    if action == "complete_puzzle":
        interaction_controller.finish_puzzle_success_dialogue(pending_puzzle_id)
    if action in ("first_choice_a", "first_choice_b", "first_choice_c"):
        interaction_controller.pending_entry_rift = action  # 沿用一次性的入口出生配置
    if (
        action == "open_t7_circuit"
        and game.current_space == "T7"
        and game.game_state == SPACE
        and not game.has_event("t7_circuit_completed")
    ):
        interaction_controller.open_t7_circuit()
    if (
        game.game_state == SPACE
        and game.anchor_age_is_ready()
        and not game.is_puzzle_solved("anchor_age_verification")
        and not game.has_event("anchor_age_ui_opened")
    ):
        result = interaction_controller.open_anchor_age_verification()
        if result.get("status") == "input_required":
            game.complete_event("anchor_age_ui_opened")
    interaction_controller.finish_interaction_sequence()  # 強制互動先於獎勵與事後反應


def reset_gameplay_ui():
    global parkour_jump
    save_controller.reset_autosave_ui()
    effects.reset()
    vfx.clear()
    parkour_keys.clear()
    parkour_jump = False
    interaction_controller.basketball.close()
    interaction_controller.close_race()
    interaction_controller.water_preset = None
    if story_manager.water or story_manager.water_pending:
        story_manager.reset_story_state()
    interaction_ui.close()
    interaction_controller.reset_puzzle_completion()
    interaction_ui.wall_transition = None
    interaction_controller.pending_post_interaction_dialogue = None
    interaction_controller.reset_interaction_focus()
    puzzle_controller.reset_anchor_drag_state()
    puzzle_controller.anchor_selected_fragment = None
    codex_ui.close_item()
    pressed_keys.clear()
    navigation_controller.cancel()
    interaction_controller.pending_entry_rift = None
    interaction_controller.pending_entry_object = None


def toggle_developer_menu():
    global ui_overlay, developer_buttons, tutorial_guide_open
    if not developer_controller.enabled or game.demo_mode:
        return
    interaction_controller.basketball.close()
    interaction_controller.close_race()
    if not developer_controller.toggle():
        ui_overlay = None
        return
    if ui_screen == UI_CODEX:
        codex_controller.stop_dragging()
        close_codex()
    if ui_overlay == "save":
        save_controller.close()
    tutorial_guide_open = False
    settings_controller.stop_volume_drag()
    polygon_editor_controller.close()
    pressed_keys.clear()
    navigation_controller.cancel()
    developer_buttons = {}
    ui_overlay = "developer"


def apply_developer_preset(preset_id):
    global ui_screen, ui_overlay, last_player_space, last_gameplay_frame, gm_trial_mode
    if preset_id is None or not developer_controller.enabled or developer_controller.game.demo_mode:
        return
    reset_gameplay_ui()
    hotbar_controller.reset()
    if developer_controller.apply_preset(preset_id):
        gm_trial_mode = True  # 開發測試點沿用試玩存檔限制
        scene = developer_controller.game.current_scene
        if scene and scene.startswith(("scene_17", "scene_18")):
            interaction_controller.sync_chapter3_evidence()
        last_player_space = None
        last_gameplay_frame = None
        ui_screen = UI_GAME
        ui_overlay = None


def start_new_game():
    """重設UI暫存狀態並交由StoryManager開始新遊戲。"""
    global ui_screen, ui_overlay, last_player_space, last_gameplay_frame, gm_trial_mode
    gm_trial_mode = False
    demo_ending.reset()
    reset_gameplay_ui()
    last_player_space = None
    last_gameplay_frame = None
    hotbar_controller.reset()
    story_manager.start_new_game()

    ui_screen = UI_GAME
    ui_overlay = None


def reset_demo_ui():
    global ui_overlay, last_player_space, last_gameplay_frame, tutorial_guide_open
    reset_gameplay_ui()
    demo_ending.reset()
    hotbar_controller.reset()
    save_controller.close()
    save_controller.active_save_slot = None
    settings_controller.stop_volume_drag()
    polygon_editor_controller.close()
    tutorial_guide_open = False
    last_player_space = None
    last_gameplay_frame = None
    ui_overlay = None


def start_chapter2_demo():
    global ui_screen, gm_trial_mode
    gm_trial_mode = False
    reset_demo_ui()
    story_manager.start_chapter2_demo()
    ui_screen = UI_GAME


def leave_chapter2_demo():
    global ui_screen
    reset_demo_ui()
    game.reset_game()
    story_manager.reset_story_state()
    dialogue_controller.start(None, [])
    choice_controller.start(None, {})
    ui_screen = UI_MENU


def jump_to_gm_stage(stage_id):
    """從 GM 跳關進入指定關卡（試玩模式不開放存檔）。"""
    global ui_screen, ui_overlay, last_player_space, last_gameplay_frame, gm_trial_mode

    if game.demo_mode:
        return
    start_new_game()
    gm_trial_mode = True
    game.chapter3_trial = True  # 早期章節試玩也沿用重試限制

    stage_id = {"ch2_corridor": "chapter2_corridor", "ch2_t0": "chapter2_t0",
                "ch2_t7": "chapter2_t7_power_off", "ch2_t3": "chapter2_t3"}.get(stage_id, stage_id)
    if stage_id.startswith(("egg_basketball_", "egg_water_", "egg_67_", "egg_retro_", "chapter2_", "chapter3_", "chapter4_")):
        # 選單與開發工具共用章節前置狀態
        developer_controller.apply_preset(stage_id, gm=True)
        interaction_controller.sync_chapter3_evidence()
        return
    if stage_id == "ch1_intro":
        return

    # 跳過序章直接進入指定探索空間
    dialogue_controller.lines = []
    dialogue_controller.current_index = 0
    story_manager.dialogue_after_action = None
    game.game_state = SPACE
    last_player_space = None

    space_map = {
        "ch1_space_a": "A",
        "ch1_space_b": "B",
        "ch1_space_c": "C",
    }
    target_space = space_map.get(stage_id, "A")
    game.current_space = target_space

    # 進入空間 C 試玩時，自動補上兩塊密碼碎片
    if stage_id == "ch1_space_c":
        for item_id in ("fragment_1", "fragment_2"):
            game.add_item(item_id)
        game.complete_event("tutorial_closed")


def open_game_save(return_after_save=False):
    global ui_overlay
    if game.demo_mode:
        if return_after_save:
            leave_chapter2_demo()
        return
    if gm_trial_mode:
        if return_after_save:
            handle_save_action(("menu", None))  # 試玩返回主選單時略過存檔
        return
    if game.game_state == GAME_OVER:
        if return_after_save:
            handle_save_action(("menu", None))
        return
    if game.egg_save_locked:
        if return_after_save and story_manager.water:
            handle_save_action(("menu", None))
        return
    save_controller.open_ingame(last_gameplay_frame, return_after_save)
    settings_controller.stop_volume_drag()
    ui_overlay = "save"


def handle_time_link_click(buttons, position):
    if ui_screen != UI_GAME or ui_overlay is not None or game.game_state != TIME_LINK:
        return False  # 設定及存檔介面攔截底層點擊
    for action, rect in buttons.items():
        if rect.collidepoint(position):
            return story_manager.chapter4.time_link_action(action)
    return False


def update_timing_frame(dt):
    if game.game_state != TIMING_CALIBRATION:
        return
    if ui_screen == UI_GAME and ui_overlay is None:
        story_manager.chapter4.update_timing(dt)


def update_final_frame(dt):
    if ui_screen == UI_GAME and ui_overlay is None and game.game_state == ZERO_SILENCE:
        story_manager.chapter4.final.update_silence(dt)  # 遮罩時間不計入三秒沉默


def handle_timing_click(buttons, position):
    if ui_screen != UI_GAME or ui_overlay is not None or game.game_state != TIMING_CALIBRATION:
        return False
    for action, rect in buttons.items():
        if rect.collidepoint(position):
            return story_manager.chapter4.timing_action(action)
    return False


def scale_player_for_window(old_viewport_size, new_viewport_size, *, has_position):
    # 速度與角色碰撞尺寸皆依畫布縮放
    player.speed = player.base_speed * game_ui.get_exploration_scale(new_viewport_size[0])
    if has_position:
        player.resize_for_surface(old_viewport_size, new_viewport_size)


def restore_loaded_session(session):
    global ui_screen, ui_overlay, last_player_space, last_gameplay_frame, gm_trial_mode

    gm_trial_mode = False  # 正式存檔讀取後結束試玩狀態
    reset_gameplay_ui()
    story_manager.reset_story_state()
    dialogue_controller.start(None, [])
    # 視窗尺寸只用於辨識舊座標系。非地圖存檔可能仍留有上一間房的角色資料。
    has_map_position = (session["has_player_position"] and game.current_space is not None
                        and map_manager.player_layouts.get(game.current_space) is not None
                        and game.game_state in (SPACE, DIALOGUE, PASSWORD))
    if has_map_position:
        saved_viewport = session.get("player_viewport_size")
        if not saved_viewport:
            size = session.get("screen_size")
            saved_viewport = (game_ui.get_legacy_space_viewport_size(size) if size
                              else (game_ui.base_width, game_ui.base_height))
        viewport = game_ui.get_space_viewport_surface(screen)
        player.set_geometry_size(player.rect.size)
        scale_player_for_window(tuple(saved_viewport), viewport.get_size(), has_position=True)
        map_manager.restore_saved_player(player, game.current_space, viewport, saved_viewport[0])
    last_player_space = game.current_space if has_map_position else None
    last_gameplay_frame = None

    if story_manager.resume_chapter_boundary():
        pass
    elif game.current_scene in ROUTE_A_SCENES | ROUTE_B_SCENES | ROUTE_C_SCENES and story_manager.chapter4.restore(session.get("dialogue")):
        pass
    elif game.current_scene == BAD_END:
        story_manager.chapter3.show_bad_end()
    elif game.current_scene in EVIDENCE:
        story_manager.chapter3.set_node(game.current_scene)
        interaction_controller.sync_chapter3_evidence()
    elif game.current_scene == "chapter_3_count_pending" or (game.game_state == COUNTING and game.counting is None):
        story_manager.chapter3.start_counting()
    elif game.current_scene == "chapter_3_front_room_pending":
        story_manager.chapter3.start_front_room()
    elif game.game_state == DIALOGUE or (
        game.game_state == SPACE and (session.get("dialogue") or {}).get("id") == "scene_09_entry"
    ):
        dialogue = session.get("dialogue")
        if dialogue and dialogue["id"] == "scene_15":
            story_manager.start_scene_15()  # 讀取數字橋時由起點重新播放
        elif dialogue:
            lines = dialogue["lines"]
            if dialogue["id"] == "scene_17_truth":
                # 舊存檔缺演出標記時依原句補上
                lines = [dict(line, effect="front_room_flicker")
                         if line.get("text") == "男人的輪廓閃了一下。" else line for line in lines]
            dialogue_controller.start(dialogue["id"], lines)
            dialogue_controller.current_index = dialogue["index"]
            dialogue_controller.visible_characters = dialogue["visible_characters"]
            dialogue_controller.page_start = dialogue.get("page_start", 0)
            story_manager.dialogue_after_action = dialogue.get("after_action")
            story_manager.pending_target_space = dialogue.get("target_space")
            if dialogue["id"] == "scene_09_entry" and game.current_space == "CH2_CORRIDOR":
                game.game_state = SPACE
            elif dialogue["id"] == "scene_09_terminal" and not game.has_event("ch2_terminal_rules_seen"):
                story_manager.dialogue_after_action = "open_anchor_terminal"
        elif game.current_space is not None:
            game.game_state = SPACE
        else:
            story_manager.start_dialogue("intro", after_action="start_first_choice")
    elif game.game_state == CHOICE:
        if game.current_scene == "scene_18_choice":
            story_manager.chapter3.show_choice()
        elif game.current_scene == "scene_19_choice":
            story_manager.chapter3.show_final_choice()
        else:
            story_manager.start_first_choice()

    ui_screen = UI_GAME
    ui_overlay = None
    if (session.get("checkpoint_id") == "AS-03" and game.game_state == SPACE
            and game.anchor_age_is_ready() and not game.is_puzzle_solved("anchor_age_verification")):
        interaction_controller.open_anchor_age_verification()
    if game.current_scene == ZERO_SCENE and game.zero_investigation and game.zero_investigation.station:
        interaction_controller.open_zero_station(game.zero_investigation.station)


def retry_chapter3():
    global gm_trial_mode, ui_overlay
    if story_manager.chapter3.restore_retry():
        reset_gameplay_ui()
        hotbar_controller.reset()
        gm_trial_mode = game.chapter3_trial  # 重試保留試玩模式的存檔限制
        ui_overlay = None


def handle_save_action(action):
    global ui_screen, ui_overlay, last_gameplay_frame, gm_trial_mode
    destination = save_controller.execute_action(  # 存讀操作由控制器執行與回報
        action, screen_size=screen.get_size(),
        player_viewport_size=(game_ui.get_space_viewport_rect(screen).size
                              if game.current_space is not None and last_player_space == game.current_space else None),
        restore_loaded_session=restore_loaded_session, start_new_game=start_new_game,
    )
    if destination is None:
        if action and action[0] in ("load", "new") and save_controller.mode is None and ui_overlay is None:
            effects.select()
        return
    ui_overlay = "settings" if destination == "settings" else None
    if destination == "menu":
        reset_gameplay_ui()
        if gm_trial_mode or game.chapter3_trial:
            game.reset_game()  # 所有試玩離場都清除暫存及存檔鎖，保留永久圖鑑
            gm_trial_mode = False
        last_gameplay_frame = None
        ui_screen = UI_MENU
        effects.pending.append("ui_back")


# ============================================================
# Choice Keyboard
# ============================================================

def handle_choice_key(event, *, overlay=None):
    """使用原選擇控制器處理鍵盤輸入。"""
    if overlay is not None or choice_controller.finished or getattr(event, "repeat", False):
        return
    if event.key in (pygame.K_UP, pygame.K_LEFT):
        choice_controller.move_up()
    elif event.key in (pygame.K_DOWN, pygame.K_RIGHT):
        choice_controller.move_down()
    else:
        shortcuts = {pygame.K_a: "A", pygame.K_b: "B", pygame.K_c: "C"}
        option = None
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            option = choice_controller.select_current()
        elif event.key in shortcuts:
            option = choice_controller.select_by_id(shortcuts[event.key])
        if option is not None:
            story_manager.start_choice_result(option)


def handle_choice_click(buttons, position, *, overlay=None):
    if overlay is not None or choice_controller.finished:
        return
    for rect, option in buttons:
        if rect.collidepoint(position):
            # 滑鼠和鍵盤共用同一次確認
            selected = choice_controller.select_by_id(option["id"])
            if selected is not None:
                story_manager.start_choice_result(selected)
            return


# ============================================================
# Codex Navigation
# ============================================================

def open_codex(
    from_settings=False
):
    """進入Codex並記錄正確返回位置。"""

    global ui_screen
    global ui_overlay

    # 將返回來源交由CodexController保存
    codex_controller.open(
        ui_screen,
        from_settings
    )

    ui_screen = UI_CODEX
    ui_overlay = None


def close_codex():
    """離開Codex並返回原本畫面。"""

    global ui_screen
    global ui_overlay

    result = codex_controller.close()

    ui_screen = result[
        "ui_screen"
    ]

    if result[
        "open_settings"
    ]:
        ui_overlay = "settings"


# ============================================================
# Game Over UI
# ============================================================

def draw_game_over(
    mouse_pos
):
    """繪製GAME OVER畫面。"""

    screen.fill(
        (25, 15, 18)
    )

    width, height = (
        screen.get_size()
    )

    title = game_ui.font_title.render(
        "GAME OVER",
        True,
        (235, 90, 90)
    )

    screen.blit(
        title,
        title.get_rect(
            center=(
                width // 2,
                height // 2 - 120
            )
        )
    )

    if (
        game.game_over_reason
        == "space_c_locked"
    ):

        message_lines = [
            "空間 C 已永久封鎖。",
            "你將永遠被困在這個空間。"
        ]

    else:

        message_lines = [
            "遊戲結束。"
        ]

    y = (
        height // 2 - 45
    )

    for line in message_lines:

        surface = (
            game_ui.font_ui.render(
                line,
                True,
                (235, 225, 225)
            )
        )

        screen.blit(
            surface,
            surface.get_rect(
                center=(
                    width // 2,
                    y
                )
            )
        )

        y += 30

    button_width = 160
    button_height = 42

    buttons = {
        "restart": pygame.Rect(
            width // 2
            - button_width // 2,

            height // 2 + 45,

            button_width,
            button_height
        ),

        "menu": pygame.Rect(
            width // 2
            - button_width // 2,

            height // 2 + 100,

            button_width,
            button_height
        ),

        "settings": pygame.Rect(
            width // 2
            - button_width // 2,

            height // 2 + 155,

            button_width,
            button_height
        )
    }

    game_ui.draw_button(
        screen,
        "重新挑戰",
        buttons["restart"],
        buttons["restart"].collidepoint(
            mouse_pos
        )
    )

    game_ui.draw_button(
        screen,
        "回主選單",
        buttons["menu"],
        buttons["menu"].collidepoint(
            mouse_pos
        )
    )

    game_ui.draw_button(
        screen,
        "設定",
        buttons["settings"],
        buttons["settings"].collidepoint(
            mouse_pos
        )
    )

    return buttons


# ============================================================
# Interaction Keyboard
# ============================================================


# ============================================================
# Interaction Mouse
# ============================================================


# ============================================================
# Main Loop
# ============================================================

def story_dialogue_page_end(line, dialogue_id, start):
    # 以繪製所用的探索視窗計算分頁
    full_screen = (
        illustration(dialogue_controller) or dialogue_id in ECHO_BACKGROUNDS or dialogue_id in C_DIALOGUES
        or dialogue_id in (GOOD_END, "intro", "scene_14", "scene_15", "scene_04_choice_result", "chapter_1_end")
        or (dialogue_id or "").startswith(("scene_17", "scene_18", "scene_19",
                                           "scene_20_a", "scene_21_a", "scene_22_a"))
        or (dialogue_id in B_DIALOGUES and (line.get("blackout") or line.get("background")))
    )
    area = (game_ui.get_space_viewport_rect(screen)
            if game.current_space is not None and not full_screen else None)
    return story_dialogue_box.page_end(line, dialogue_id, start, screen.get_size(), area)


dialogue_controller.page_limit = story_dialogue_page_end
terminal_rect = None
running = True


def observe_audio(interactive):
    timing = game.timing_calibration
    controls = (
        codex_ui.selected_item or ending_codex_selection,
        codex_ui.selected_chapter_id, gm_selected_chapter, tutorial_guide_open,
        show_interaction_markers, choice_controller.selected_index,
        hotbar_controller.selected_slot, hotbar_controller.offset,
        save_controller.focused_slot, save_controller.focused_action,
        developer_controller.is_open, developer_controller.category, developer_controller.focused_index,
        settings_controller.volume, screen.get_size(),
        getattr(game.counting, "hints", None),
        tuple(puzzle_controller.password_dial_states.get(puzzle_controller.current_puzzle_id, ())),
        puzzle_controller.active_field_id, puzzle_controller.anchor_selected_fragment,
        tuple(tile["rotation"] for tile in puzzle_controller.circuit_tiles.values()),
        getattr(game.time_link, "era", None), getattr(game.world_coordinates, "coordinate", None),
        (tuple(game.day_cycle.prefix), game.day_cycle.mark_tool) if game.day_cycle else (),
        timing.attempts if timing else None,
        settings_controller.autosave_enabled,
    )
    effects.observe(ui_screen, ui_overlay, controls, interactive=interactive,
                    board_error=story_manager.chapter4.board_error)


def focus_controls():
    """Only the topmost input layer contributes targets."""
    if ui_overlay == "save":
        mode = save_controller.mode
        default = save_controller.focused_action or save_controller.focused_slot
        buttons = rectangles(save_buttons)
        if mode == "delete_select":
            for slot, info in save_controller.slots.items():
                if info["status"] == "NO DATA":
                    buttons.pop(slot, None)
        return ("save", mode, save_controller.operation), buttons, default
    if ui_overlay == "settings":
        controls = tutorial_guide_buttons if tutorial_guide_open else settings_buttons
        buttons = rectangles(controls)
        buttons.pop("slider", None)  # continuous drag, not a button
        return ("settings", tutorial_guide_open), buttons, "close" if tutorial_guide_open else "autosave"
    if ui_screen == UI_MENU:
        return ui_screen, rectangles(menu_buttons), "start"
    if ui_screen == UI_CODEX:
        buttons = rectangles(codex_buttons.get("modal") or codex_buttons)
        buttons.pop("scrollbar", None)
        return (ui_screen, codex_ui.selected_item), buttons, None
    if ui_screen == UI_GM_SKIP:
        return ui_screen, rectangles(gm_skip_buttons), None
    if ui_screen == UI_ENDING_CODEX:
        return (ui_screen, ending_codex_selection), rectangles(ending_codex_buttons), None
    if interaction_ui.is_open():
        mode = interaction_ui.mode
        buttons = interaction_controller.focus_targets(interaction_buttons)
        if mode in ("story_evidence", "echo_station") and settings_button_rect:
            buttons["settings"] = settings_button_rect
        default = "start" if mode == "sixty_seven" else "next" if mode == "basketball" else None
        phase = getattr(interaction_controller.race or basketball.match, "phase", None)
        return (mode, interaction_ui.current_object_id, phase), buttons, default

    state = game.game_state
    default = None
    if state == DIALOGUE or story_manager.chapter2_entry_playing:
        buttons = rectangles(dialogue_buttons)
        default = "continue"
    elif state == CHOICE:
        buttons = {option["id"]: rect for rect, option in choice_rects if option.get("enabled", True)}
        if choice_controller.options:
            default = choice_controller.options[choice_controller.selected_index]["id"]
    elif state == SPACE:
        buttons = rectangles(space_hud_buttons)
        if hotbar_data and not hide_player_this_frame:
            buttons.update(rectangles(hotbar_data))
            for i, rect in enumerate(hotbar_data["slots"][:len(hotbar_data["visible_items"])]):
                buttons[("slot", i)] = rect
            if hotbar_data["visible_items"]:
                default = ("slot", hotbar_controller.selected_slot)
    else:
        groups = {GAME_OVER: game_over_buttons, SUCCESS: ending_buttons, DAY_BOARD: day_buttons,
                  MEMORY_DOORS: memory_buttons, TIME_LINK: time_link_buttons, COORDINATES: coordinate_buttons,
                  TIMING_CALIBRATION: timing_buttons, COUNTING: counting_buttons}
        buttons = rectangles(groups.get(state, {}))
    if settings_button_rect:
        buttons["settings"] = settings_button_rect
    if state == COUNTING:
        return (state, game.counting.phase), buttons, default
    if state == TIMING_CALIBRATION:
        # The only enabled control during flight is settings. Restore beat focus on arrival.
        return (state, game.timing_calibration.playing), buttons, default
    return (state, game.current_scene), buttons, default


def route_focus_key(event):
    if event.type != pygame.KEYDOWN or event.key not in ARROWS + ENTER:
        return False
    if not (preview.active or developer_controller.is_open or ui_overlay) and ui_screen == UI_GAME:
        if polygon_editor_controller.active:
            return False
        if basketball.match and basketball.match.phase in ("play", "flight"):
            # Preserve continuous movement. Shift+arrows navigate the on-screen controls.
            if event.key in ARROWS and not getattr(event, "mod", 0) & pygame.KMOD_SHIFT:
                return False
            if event.key in ENTER and not (focus.explicit or focus.moves):
                return False
        if not interaction_ui.is_open():
            if game.game_state == PARKOUR:
                if event.key in ARROWS and not getattr(event, "mod", 0) & pygame.KMOD_SHIFT:
                    return False
                if event.key in ENTER and not (focus.explicit or focus.moves):
                    return False
            # Keep ordinary dialogue advance and direct inventory shortcuts until
            # the player navigates to a specific control.
            if game.game_state in (SPACE, DIALOGUE) and not focus.moves:
                if focus.scope != (game.game_state, game.current_scene) or not focus.explicit:
                    if event.key in ENTER or (game.game_state == SPACE and event.key in (pygame.K_LEFT, pygame.K_RIGHT)):
                        return False
    focus.press(event)
    return True


def focused_click():
    scope, buttons, default = focus_controls()
    previous_key = focus.key
    navigating = bool(focus.moves)
    action = focus.resolve(screen, scope, buttons, default)
    if navigating and action is None and focus.key != previous_key and focus.key is not None:
        effects.select()
    key = focus.key
    if ui_overlay == "save":
        if isinstance(key, int):
            if save_controller.focused_slot != key:
                save_controller.delete_click_slot = None
            save_controller.focused_slot = key
        elif save_controller.action_choices():
            save_controller.focused_action = key
        if action is not None and save_controller.mode == "delete_select":
            handle_save_action(save_controller.activate(action))
            return None
    elif ui_screen == UI_GAME and ui_overlay is None:
        if interaction_ui.is_open():
            interaction_controller.focus_id = key
            if basketball.match and action in ("up", "down", "left", "right"):
                basketball.click(buttons, buttons[action].center)
                basketball.held = False
                return None
            if action is not None and interaction_controller.activate_drag_focus(action, buttons):
                return None
        elif game.game_state == CHOICE:
            for i, option in enumerate(choice_controller.options):
                if option["id"] == key:
                    choice_controller.selected_index = i
    return buttons[action].center if action is not None else None


def preview_allowed():
    return (DEVELOPER_MODE_ENABLED and not game.demo_mode and not interaction_controller.race
            and not interaction_controller.basketball.match and not story_manager.water
            and game.game_state not in (PARKOUR, COUNTING, TIMING_CALIBRATION, ZERO_SILENCE))


def preview_entry(buttons, rect):
    buttons["audio_preview"] = rect
    game_ui.draw_button(screen, "音訊測試", rect, hovered=rect.collidepoint(mouse_pos))


def draw_preview():
    preview.draw(screen, (-1, -1) if focus.keyboard else mouse_pos)
    selected = focus.resolve(screen, ("preview", preview.tab, preview.page), rectangles(preview.buttons))
    if selected is not None:
        preview.action(selected)
        if not preview.active:
            effects.reset()
    pygame.display.flip()


def open_preview():
    if preview_allowed():
        effects.reset()
        preview.open()
        menu_voice.update(0, audio, enabled=ui_screen == UI_MENU, idle=False)


vfx = SceneEffects(game_ui.load_image)
story_manager.room_effect = vfx.travel
effects = AudioEvents(game, dialogue_controller, interaction_ui, puzzle_controller, save_controller,
                      interaction_controller, feedback=vfx.play)
audio = AudioManager()
preview = AudioPreview(audio, game_ui)
preview_allowed_on_open = False
audio_focused = True
audio_minimized = False
focus = ButtonFocus()

while running:

    dt = (
        clock.tick(60)
        / 1000.0
    )

    mouse_pos = (
        pygame.mouse.get_pos()
    )

    click_pos = None
    audio_moved = False
    menu_voice_event = False
    if ui_screen != UI_GAME or game.game_state not in (SPACE, DIALOGUE):
        terminal_rect = None

    # 記錄本幀是否按下E鍵要求互動
    interact_pressed = False

    # 每一幀重新建立目前畫面Hitbox資料
    menu_buttons = {}

    settings_buttons = {}

    object_rects = {}

    collision_rects = {}

    interaction_rects = {}

    walkable_polygon = []

    choice_rects = []

    hotbar_data = None

    settings_button_rect = None

    skip_dialogue_button_rect = None
    dialogue_buttons = {}
    counting_buttons = {}
    memory_buttons = {}
    day_buttons = {}
    time_link_buttons = {}
    coordinate_buttons = {}
    timing_buttons = {}
    counting_input_ready = bool(game.game_state == COUNTING and game.counting is not None and game.counting.phase == "waiting")
    dialogue_has_hud = False

    codex_buttons = {}

    interaction_buttons = {}

    game_over_buttons = {}

    ending_buttons = {}


    # ========================================================
    # Events
    # ========================================================

    if ui_screen == UI_GAME and ui_overlay is None and not preview.active:
        vfx.update(dt, effects.pending.append)
    elif ui_screen != UI_GAME or not (vfx.accent and vfx.accent.name == "echo"):
        vfx.clear()
    interaction_controller.update_race()
    basketball = interaction_controller.basketball
    basketball.update(dt)
    observe_audio(False)
    audio_input = False
    for event in pygame.event.get():
        if audio_input:
            observe_audio(True)
        audio_input = event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP) and not getattr(event, "repeat", False)
        if event.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWFOCUSGAINED):
            audio_focused = event.type == pygame.WINDOWFOCUSGAINED
        elif event.type in (pygame.WINDOWMINIMIZED, pygame.WINDOWRESTORED, pygame.WINDOWMAXIMIZED):
            audio_minimized = event.type == pygame.WINDOWMINIMIZED

        # 在試聽、開發者選單及競賽取得輸入前處理系統尺寸通知。
        if event.type in (pygame.VIDEORESIZE, pygame.WINDOWRESIZED, pygame.WINDOWSIZECHANGED,
                          pygame.WINDOWMAXIMIZED, pygame.WINDOWRESTORED):
            if not audio_minimized:
                ensure_fixed_window()
            if event.type not in (pygame.WINDOWMAXIMIZED, pygame.WINDOWRESTORED):
                continue

        if event.type == pygame.KEYDOWN and event.key in ENTER and getattr(event, "repeat", False):
            continue
        if vfx.blocked and event.type in (pygame.KEYDOWN, pygame.KEYUP, pygame.MOUSEBUTTONDOWN,
                                          pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION, pygame.MOUSEWHEEL):
            continue
        focus.point(event)
        if route_focus_key(event):
            continue
        if event.type == OBSERVATION_MENU_CUE:
            menu_voice_event = True
            continue
        if preview.active and event.type != pygame.QUIT:
            audio.set_focus(audio_focused and not audio_minimized)
            preview.event(event)
            if not preview.active:
                effects.reset()
            continue
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F8:
            if DEVELOPER_MODE_ENABLED:
                preview_allowed_on_open = preview_allowed()
                toggle_developer_menu()
                click_pos = None
                interact_pressed = False
            continue
        if developer_controller.is_open and event.type != pygame.QUIT:
            if event.type == pygame.KEYDOWN:
                apply_developer_preset(developer_controller.handle_navigation(MENU_NAVIGATION_KEYS.get(event.key)))
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for control, rect in developer_buttons.items():
                    if rect.collidepoint(event.pos):
                        if control == "audio_preview":
                            open_preview()
                        else:
                            apply_developer_preset(developer_controller.handle_click(control))
                        break
            if not developer_controller.is_open:
                ui_overlay = None
            continue

        # 比賽獨占輸入，保留關閉與開發者切換。
        if basketball.match and event.type != pygame.QUIT:
            pressed_keys.clear()
            basketball.event(event, interaction_controller.last_buttons)
            continue
        if interaction_controller.race is not None and event.type != pygame.QUIT:
            if event.type in (pygame.KEYDOWN, pygame.KEYUP):
                interaction_controller.handle_key(event)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                interaction_controller.handle_click(interaction_controller.last_buttons, event.pos)
            elif event.type == pygame.WINDOWFOCUSLOST:
                interaction_controller.race.held.clear()
            continue

        if event.type == pygame.QUIT:

            running = False


        # ====================================================
        # Mouse
        # ====================================================

        # 日記拖放直接使用上幀的頁面與槽位
        elif (
            interaction_ui.mode in ("diary_drag", "anchor_fragments")
            and ui_overlay is None
            and ui_screen == UI_GAME
            and event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)
        ):
            if interaction_ui.mode == "anchor_fragments":
                if event.type == pygame.MOUSEMOTION:
                    interaction_controller.update_anchor_drag(event.pos)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    interaction_controller.start_anchor_drag(interaction_controller.last_buttons, event.pos)
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    interaction_controller.finish_anchor_drag(interaction_controller.last_buttons, event.pos)
            else:
                if event.type == pygame.MOUSEMOTION:
                    interaction_controller.update_diary_drag(event.pos)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    interaction_controller.handle_click(
                        interaction_controller.last_buttons, event.pos
                    )
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    interaction_controller.update_diary_drag(event.pos)
                    interaction_controller.finish_diary_drag(
                        interaction_controller.last_buttons, event.pos
                    )
        elif (
            event.type == pygame.MOUSEMOTION
            and polygon_editor_controller.active
            and event.rel != (0, 0)
        ):
            polygon_editor_controller.handle_mouse_motion(event.pos, screen)

        elif (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and ui_overlay is None
            and ui_screen == UI_GAME
            and interaction_ui.mode == "dial_password"
        ):
            interaction_controller.handle_click(interaction_ui.dial_password_controls(screen), event.pos)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if polygon_editor_controller.active:
                polygon_editor_controller.add_point_from_screen(event.pos, screen)
            else:
                click_pos = event.pos

        elif (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 3
            and polygon_editor_controller.active
        ):
            polygon_editor_controller.undo_point()

        elif (
            event.type
            == pygame.MOUSEBUTTONUP
            and event.button == 1
        ):

            settings_controller.stop_volume_drag()

            codex_controller.stop_dragging()


        # ====================================================
        # Mouse Wheel
        # ====================================================

        elif event.type == pygame.MOUSEWHEEL:

            if ui_screen == UI_CODEX:

                codex_controller.handle_wheel(
                    event,
                    mouse_pos
                )

            elif (
                ui_screen == UI_GAME
                and (game.game_state == SPACE or (game.game_state == DIALOGUE and terminal_rect is not None))
                and ui_overlay is None
                and not interaction_ui.is_open()
            ):

                scrolled = terminal_rect is not None and game_ui.terminal_panel.scroll(mouse_pos, event.y)
                if not scrolled and game.game_state == SPACE:
                    hotbar_controller.handle_wheel(event)

        # ====================================================
        # Keyboard
        # ====================================================

        elif event.type == pygame.KEYDOWN:

            if ui_overlay == "save":
                key = "reset" if event.key == pygame.K_r else MENU_NAVIGATION_KEYS.get(event.key)
                if key is not None:
                    handle_save_action(save_controller.handle_navigation(key))
                continue

            # Polygon編輯器優先攔截探索模式鍵盤事件
            if (
                POLYGON_EDITOR_ENABLED
                and ui_screen == UI_GAME
                and game.game_state == SPACE
                and ui_overlay is None
                and not interaction_ui.is_open()
            ):

                if event.key == pygame.K_F2:
                    if polygon_editor_controller.toggle(game.current_space):
                        pressed_keys.clear()
                        navigation_controller.cancel()
                    continue

                if polygon_editor_controller.active:
                    polygon_editor_controller.handle_keydown(event.key, pygame.time.get_ticks())
                    continue

            # 正常探索時才記錄WASD移動按鍵
            if (
                ui_screen == UI_GAME
                and game.game_state == SPACE
                and ui_overlay is None
                and not interaction_ui.is_open()
                and event.key in (
                    pygame.K_w,
                    pygame.K_a,
                    pygame.K_s,
                    pygame.K_d
                )
            ):

                pressed_keys.add(
                    event.key
                )
                navigation_controller.cancel()

            # ------------------------------------------------
            # Settings優先
            # ------------------------------------------------

            if ui_overlay == "settings":

                if tutorial_guide_open:
                    if event.key == pygame.K_ESCAPE:
                        tutorial_guide_open = False
                    continue

                result = (
                    settings_controller.handle_key(
                        event
                    )
                )

                if result == "close_settings":
                    ui_overlay = None

                continue


            # ------------------------------------------------
            # Codex
            # ------------------------------------------------

            if ui_screen == UI_CODEX:

                result = (
                    codex_controller.handle_key(
                        event
                    )
                )

                if result == "close_codex":
                    close_codex()

                continue

            if ui_screen in (UI_ENDING_CODEX, UI_GM_SKIP):
                if event.key == pygame.K_ESCAPE:
                    if ui_screen == UI_ENDING_CODEX and ending_codex_selection:
                        ending_codex_selection = None
                    elif ui_screen == UI_ENDING_CODEX and ending_codex_from_settings:
                        ui_screen = ending_codex_return_screen or UI_MENU
                        ui_overlay = "settings"
                        ending_codex_from_settings = False
                    elif ui_screen == UI_ENDING_CODEX:
                        ui_screen = ending_codex_return_screen or UI_MENU
                    else:
                        ui_screen = UI_MENU
                continue


            # ------------------------------------------------
            # Interaction
            # ------------------------------------------------

            if (
                ui_screen == UI_GAME
                and interaction_ui.is_open()
            ):

                interaction_controller.handle_key(
                    event
                )

                continue


            # ------------------------------------------------
            # Dialogue
            # ------------------------------------------------

            if ui_screen == UI_GAME and game.game_state == PARKOUR:
                if event.key == pygame.K_ESCAPE:
                    ui_overlay = "settings"
                    parkour_keys.clear()
                    parkour_jump = False
                elif parkour_focused and event.key in (
                    pygame.K_a, pygame.K_d, pygame.K_LEFT, pygame.K_RIGHT,
                    pygame.K_s, pygame.K_DOWN, pygame.K_SPACE,
                ):
                    if event.key == pygame.K_SPACE and event.key not in parkour_keys:
                        parkour_jump = True
                    parkour_keys.add(event.key)
                continue

            if ui_screen == UI_GAME and game.game_state in (DAY_BOARD, TIME_LINK, TIMING_CALIBRATION, COORDINATES, ZERO_SILENCE):
                if event.key == pygame.K_ESCAPE:
                    ui_overlay = "settings"
                continue

            if ui_screen == UI_GAME and game.game_state == MEMORY_DOORS:
                if event.key == pygame.K_ESCAPE:
                    ui_overlay = "settings"
                continue

            if ui_screen == UI_GAME and game.game_state == COUNTING:
                amount = {pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3,
                          pygame.K_KP1: 1, pygame.K_KP2: 2, pygame.K_KP3: 3}.get(event.key)
                if amount is not None:
                    game.counting.submit(amount)
                elif event.key == pygame.K_ESCAPE:
                    ui_overlay = "settings"
                elif event.key == pygame.K_RETURN and game.counting.phase == "failed":
                    retry_chapter3()
                continue

            if (
                ui_screen == UI_GAME
                and game.game_state
                == DIALOGUE
            ):

                if event.key in (
                    pygame.K_RETURN,
                    pygame.K_SPACE
                ):

                    advance_current_dialogue()  # 鍵盤與滑鼠共用同一個前進流程

                continue


            # ------------------------------------------------
            # Choice
            # ------------------------------------------------

            if (
                ui_screen == UI_GAME
                and game.game_state
                == CHOICE
            ):

                handle_choice_key(event, overlay=ui_overlay)

                continue


            # ------------------------------------------------
            # Exploration
            # ------------------------------------------------

            if (
                ui_screen == UI_GAME
                and game.game_state
                == SPACE
            ):

                if story_manager.chapter2_entry_playing and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    advance_current_dialogue()

                elif event.key == pygame.K_ESCAPE:

                    ui_overlay = "settings"

                elif event.key == pygame.K_e:

                    # E鍵會在本幀Space資料建立後尋找最近物件
                    interact_pressed = True

                elif event.key in (
                    pygame.K_LEFT,
                    pygame.K_RIGHT,
                    pygame.K_1,
                    pygame.K_2,
                    pygame.K_3,
                    pygame.K_4,
                    pygame.K_5,
                    pygame.K_RETURN
                ):
                    hotbar_controller.handle_key(
                        event
                    )

                continue


            # ------------------------------------------------
            # GAME OVER
            # ------------------------------------------------

            if (
                ui_screen == UI_GAME
                and game.game_state
                == GAME_OVER
            ):

                if event.key == pygame.K_ESCAPE:

                    ui_overlay = "settings"

                continue


            # ------------------------------------------------
            # SUCCESS
            # ------------------------------------------------

            if (
                ui_screen == UI_GAME
                and game.game_state
                == SUCCESS
            ):

                if event.key == pygame.K_ESCAPE and (game.current_scene != "demo_end" or demo_ending.ready):

                    ui_overlay = "settings"

                continue



        # ====================================================
        # Keyboard Release
        # ====================================================

        elif event.type == pygame.KEYUP:

            parkour_keys.discard(event.key)
            polygon_editor_controller.handle_keyup(event.key)

            # WASD放開時移除玩家移動狀態
            if event.key in (
                pygame.K_w,
                pygame.K_a,
                pygame.K_s,
                pygame.K_d
            ):

                pressed_keys.discard(
                    event.key
                )


        # ====================================================
        # Window Focus
        # ====================================================

        elif event.type == pygame.WINDOWFOCUSGAINED:
            parkour_focused = True

        elif event.type == pygame.WINDOWFOCUSLOST:
            parkour_focused = False
            parkour_keys.clear()
            parkour_jump = False
            if game.parkour is not None:
                game.parkour.jump_requested = False

            polygon_editor_controller.clear_held_keys()

            # 視窗失焦時清除殘留的移動按鍵
            pressed_keys.clear()
            navigation_controller.cancel()


    # ========================================================
    # Update
    # ========================================================
    if preview.active:
        audio.update(dt)
        draw_preview()
        continue
    observe_audio(audio_input)

    if ui_screen == UI_GAME and game.current_scene == "demo_end" and ui_overlay is None:
        demo_ending.update(dt)  # 逐幀更新以維持視窗回應

    if (
        ui_screen == UI_GAME
        and (game.game_state == DIALOGUE or story_manager.chapter2_entry_playing)
        and ui_overlay is None
        and interaction_ui.mode != "item_notification"
    ):

        if not vfx.blocked:
            dialogue_controller.update(dt)
        if dialogue_controller.dialogue_id == "scene_15" and dialogue_controller.current_index == 1:
            bridge_animation.update(dt)

    if game.game_state != DIALOGUE or dialogue_controller.dialogue_id != "scene_15" or dialogue_controller.current_index == 0:
        bridge_animation.reset()
    if ui_screen == UI_GAME and game.current_scene == "scene_17_truth":
        line = dialogue_controller.get_current_line() or {}
        if flicker_elapsed is None and line.get("effect") == "front_room_flicker":
            flicker_elapsed = 0.0  # 依演出標記觸發前室圖閃爍
        elif flicker_elapsed is not None and ui_overlay is None:
            flicker_elapsed += dt
    else:
        flicker_elapsed = None
    update_timing_frame(dt)
    update_final_frame(dt)
    if ui_screen == UI_GAME and ui_overlay is None:
        if game.game_state == PARKOUR and parkour_focused:
            direction = int(bool(parkour_keys & {pygame.K_d, pygame.K_RIGHT})) - int(
                bool(parkour_keys & {pygame.K_a, pygame.K_LEFT}))
            result = game.parkour.update(dt, direction=direction, jump=parkour_jump,
                                        slide=bool(parkour_keys & {pygame.K_s, pygame.K_DOWN}))
            parkour_jump = False
            if result:
                parkour_keys.clear()
            if result == "complete" and story_manager.chapter4.finish_parkour_section():
                if not gm_trial_mode and not game.chapter3_trial and not game.demo_mode:
                    save_controller.autosave_active_slot(screen.get_size())
        elif game.game_state == COUNTING:
            story_manager.chapter3.update_counting(dt)
        elif game.game_state == DIALOGUE and game.current_scene in ("scene_19_a", "scene_19_b", "scene_19_c"):
            story_manager.chapter3.update_finale()
    if game.game_state != PARKOUR or ui_overlay is not None:
        parkour_keys.clear()
        parkour_jump = False
        if game.parkour is not None:
            game.parkour.jump_requested = False
    if not vfx.blocked and can_navigate_scene() and game.current_space in ROOMS:
        game.chapter3_mechanisms.update_exploration(game, dt)
        if game.collapse.update(dt):
            game.complete_event("collapse_countdown_expired")

    if ui_screen == UI_GAME and ui_overlay is None:
        interaction_controller.finish_interaction_sequence()

    # 非正常探索狀態時清除殘留移動按鍵
    if not can_navigate_scene():

        pressed_keys.clear()

        # 離開自由探索時取消滑鼠自動移動
        navigation_controller.cancel()


    # ========================================================
    # Polygon Editor Cursor
    # ========================================================

    polygon_editor_controller.update(dt, pygame.time.get_ticks(), pygame.key.get_focused())

    # ========================================================
    # Render Main Menu
    # ========================================================

    hide_player_this_frame = False  # 每幀預設允許顯示玩家角色
    if ui_screen == UI_GAME:
        # 第四章探索放大角色圖像並保留腳底
        chapter4_exploration = (game.current_space or "").startswith(("C4_", "E2_", "E3_", "E4_"))
        player.visual_scale = PLAYER_VISUAL_SCALE * (1.5 if chapter4_exploration else 1)
        if last_player_space == WARD and game.current_space is None:
            last_player_space = None  # 離開本輪後清除出生點快取
        vp_surface = game_ui.get_space_viewport_surface(screen)
        staging_egg = (interaction_controller.race_preset or basketball.preset
                       or interaction_controller.water_preset)
        hide_player_this_frame = place_player_on_space_change(
            game.current_space, last_player_space, map_manager, player,
            vp_surface, interaction_controller, pressed_keys,
        )
        if hide_player_this_frame:
            if staging_egg:
                # Presets simulate earlier rounds during placement. Discard their historical events.
                effects.reset()
                effects.shot = getattr(story_manager.water, "shot", None)
                if interaction_controller.race and interaction_controller.race.phase == "countdown":
                    effects.countdown = 3
            if last_player_space is not None:
                game.complete_event("tutorial_closed")
            last_player_space = game.current_space  # 記錄已放置角色的目前空間

    # GM 直接跳至章末也不顯示舊版過場選單。
    if ui_screen == UI_GAME and game.game_state == SUCCESS:
        story_manager.resume_chapter_boundary()
    if save_controller.pending_checkpoint_id:
        ready = (ui_screen == UI_GAME and ui_overlay is None and last_player_space == game.current_space
                 and not interaction_ui.notification and not interaction_controller.race
                 and not basketball.match)
        if save_controller.pending_checkpoint_id == "AS-03":
            ready = (ready and interaction_ui.mode == "multi_input"
                     and puzzle_manager.get_failure_stage("anchor_age_verification") == "far")
        save_controller.finish_map_checkpoint(screen.get_size(), vp_surface.get_size() if ready else None)

    if focus.keyboard and not settings_controller.dragging_volume:
        mouse_pos = (-1, -1)
    elif focus.hover is not None:
        mouse_pos = focus.hover
    if ui_screen == UI_MENU:
        player.set_pixel_style(False)

        menu_buttons = (
            game_ui.draw_main_menu(
                screen,
                mouse_pos,
                sound_enabled=(settings_controller.volume > 0),
                observation="world_zero" in game.unlocked_endings,
                developer_mode_enabled=DEVELOPER_MODE_ENABLED,
                demo_button_enabled=DEMO_BUTTON_ENABLED,
            )
        )


    # ========================================================
    # Render Codex
    # ========================================================

    elif ui_screen == UI_CODEX:

        codex_buttons = (
            codex_ui.draw(
                screen,
                game,
                mouse_pos
            )
        )

    elif ui_screen == UI_ENDING_CODEX:

        if ending_codex_selection and not (game.demo_mode and ending_codex_selection == "water_world"):
            detail = game_ui.draw_good_end_01(screen, mouse_pos, ending_codex_selection, from_codex=True)
            ending_codex_buttons = {"back": detail["menu"]}
        else:
            ending_codex_buttons = game_ui.draw_ending_codex_screen(screen, game, mouse_pos)

    elif ui_screen == UI_GM_SKIP:

        gm_skip_buttons = (
            game_ui.draw_gm_skip_screen(
                screen,
                mouse_pos,
                selected_chapter=gm_selected_chapter
            )
        )

        if DEVELOPER_MODE_ENABLED and not game.demo_mode:
            preview_entry(gm_skip_buttons, game_ui.scale_rect(screen, dict(x=575, y=54, width=148, height=42)))

    # ========================================================
    # Render Game
    # ========================================================

    elif ui_screen == UI_GAME:

        # ----------------------------------------------------
        # Dialogue
        # ----------------------------------------------------

        if game.game_state == DIALOGUE:

            dialogue_has_hud = draw_dialogue_background(
                screen, mouse_pos, draw_player=not hide_player_this_frame,
                flicker_elapsed=flicker_elapsed,
            )


        # ----------------------------------------------------
        # Choice
        # ----------------------------------------------------

        elif game.game_state == PARKOUR:
            parkour_ui.draw(screen, game.parkour)
            settings_button_rect = game_ui.draw_settings_button(screen, mouse_pos)

        elif game.game_state in (COORDINATES, ZERO_SILENCE):
            if game.game_state == COORDINATES:
                coordinate_buttons = draw_coordinates(
                    game_ui, screen, mouse_pos, game.world_coordinates, story_manager.chapter4.final.error)
            else:
                screen.fill((0, 0, 0))
            settings_button_rect = game_ui.draw_settings_button(screen, mouse_pos)

        elif game.game_state == TIME_LINK:
            time_link_buttons = time_link_ui.draw(screen, mouse_pos, game, receiving=game.current_scene == C_TIME_RETURN)
            settings_button_rect = game_ui.draw_settings_button(screen, mouse_pos)

        elif game.game_state == TIMING_CALIBRATION:
            timing_buttons = timing_ui.draw(screen, mouse_pos, game.timing_calibration)
            settings_button_rect = game_ui.draw_settings_button(screen, mouse_pos)

        elif game.game_state == DAY_BOARD:
            day_buttons = game_ui.draw_day_board(screen, mouse_pos, game.day_cycle, story_manager.chapter4.board_error)
            settings_button_rect = game_ui.draw_settings_button(screen, mouse_pos)

        elif game.game_state == MEMORY_DOORS:
            memory_buttons = game_ui.draw_memory_doors(screen, mouse_pos, game.memory_doors, game.current_scene)
            settings_button_rect = game_ui.draw_settings_button(screen, mouse_pos)

        elif game.game_state == COUNTING:
            counting_buttons = game_ui.draw_counting_game(screen, mouse_pos, game.counting)
            settings_button_rect = game_ui.draw_settings_button(screen, mouse_pos)

        elif game.game_state == CHOICE:

            if choice_controller.choice_id in ("scene_18_choice", "scene_19_choice"):
                game_ui.draw_chapter3_cinematic(screen, choice_controller.choice_id)
                if choice_controller.choice_id == "scene_19_choice":
                    game_ui.draw_chapter3_final_status(screen, game.collapse.remaining)
                choice_rects = game_ui.draw_chapter3_choices(
                    screen, click_pos or mouse_pos, choice_controller, pressed=click_pos is not None and ui_overlay is None,
                )
            else:
                choice_data = story_manager.dialogues.get(choice_controller.choice_id, {})
                if not game_ui.draw_background_asset(screen, choice_data.get("background")):
                    game_ui.draw_room_307(screen)
                choice_rects = draw_choice_panel(
                    screen, choice_controller, game_ui.font_large, game_ui.font_ui,
                    click_pos or mouse_pos, dialogue_box=story_dialogue_box,
                    pressed=click_pos is not None and ui_overlay is None,
                )

            settings_button_rect = (
                game_ui.draw_settings_button(
                    screen,
                    mouse_pos
                )
            )


        # ----------------------------------------------------
        # SPACE
        # ----------------------------------------------------

        elif game.game_state == SPACE:

            screen.fill((14, 22, 24))
            vp_surface = game_ui.get_space_viewport_surface(screen)
            vp_mouse_pos = game_ui.screen_to_viewport(mouse_pos, screen) or (-1, -1)

            game_ui.draw_space(
                vp_surface,
                game,
                vp_mouse_pos, player=player
            )

            space_data = (
                map_manager.build_space_runtime_data(
                    game.current_space,
                    vp_surface
                )
            )

            object_rects = space_data["object_rects"]
            collision_rects = space_data["collision_rects"]
            interaction_rects = space_data["interaction_rects"]
            walkable_polygon = space_data["walkable_polygon"]
            collision_polygons = space_data["collision_polygons"]
            obstacles = [*collision_rects.values(), *collision_polygons.values()]

            if not vfx.blocked and can_navigate_scene() and not hide_player_this_frame:

                if interact_pressed:

                    nearest_target = interaction_target_manager.get_interaction_target(
                        player,
                        game.current_space,
                        object_rects,
                        interaction_rects,
                        vp_surface
                    )

                    if nearest_target is not None:

                        navigation_controller.cancel()
                        interaction_controller.reset_interaction_focus()
                        if nearest_target["id"] in ("ch2_retro_pixel", "ch2_retro_door", "ch2_basketball_court", "d67_corner", "d_seawater_filter"):
                            interaction_controller.open_object(nearest_target["id"], player, vp_surface)
                        else:
                            interaction_controller.open_object(nearest_target["id"])

                if not interaction_ui.is_open():

                    before_move = player.position.copy()
                    navigation_controller.update_player(
                        dt,
                        pressed_keys,
                        obstacles,
                        walkable_polygon,
                        vp_surface,
                        object_rects,
                        interaction_rects,
                    )
                    audio_moved = player.position != before_move
                    keys = pygame.key.get_pressed()
                    is_moving = (
                        keys[pygame.K_w]
                        or keys[pygame.K_a]
                        or keys[pygame.K_s]
                        or keys[pygame.K_d]
                        or getattr(player, "mouse_target", None) is not None
                    )
                    if not game.has_event("tutorial_move_done") and is_moving:
                        game.complete_event("tutorial_move_done")
            else:

                pressed_keys.clear()
                navigation_controller.cancel()

            game_ui.draw_interaction_markers(
                vp_surface,
                game,
                object_rects,
                player=player,
                interaction_rects=interaction_rects,
                show_all=show_interaction_markers
            )

            if not hide_player_this_frame:
                draw_player_navigation_guide(vp_surface)

            if DEBUG_COLLISION:
                game_ui.draw_debug_collision(
                    vp_surface,
                    walkable_polygon,
                    collision_rects,
                    collision_polygons,
                )

            if polygon_editor_controller.active:
                polygon_editor_ui.draw(vp_surface, polygon_editor_controller)

            if not hide_player_this_frame:
                player.draw(vp_surface)
                if DEBUG_COLLISION:
                    pygame.draw.rect(vp_surface, (0, 220, 255), player.get_collision_rect(), 2)

                if can_navigate_scene():
                    nearby_target = interaction_target_manager.get_interaction_target(
                        player,
                        game.current_space,
                        object_rects,
                        interaction_rects,
                        vp_surface
                    )
                    draw_interaction_prompt(vp_surface, nearby_target, vfx)

            draw_t7_power_outage_overlay(vp_surface)

            settings_button_rect = (
                game_ui.draw_settings_button(
                    screen,
                    mouse_pos
                )
            )


        # ----------------------------------------------------
        # PASSWORD
        #
        # Password本身由InteractionUI顯示，
        # 底層仍保留目前Space畫面。
        # ----------------------------------------------------

        elif game.game_state == PASSWORD:

            screen.fill((14, 22, 24))
            vp_surface = game_ui.get_space_viewport_surface(screen)
            vp_mouse_pos = game_ui.screen_to_viewport(mouse_pos, screen) or (-1, -1)

            object_rects = (
                game_ui.draw_space(
                    vp_surface,
                    game,
                    vp_mouse_pos, player=player
                )
            )

            if not hide_player_this_frame:
                player.draw(vp_surface)  # 謎題開啟時保留角色所在位置

            draw_t7_power_outage_overlay(vp_surface)


        # ----------------------------------------------------
        # GAME OVER
        # ----------------------------------------------------

        elif game.game_state == GAME_OVER:

            game_over_buttons = (
                draw_game_over(
                    mouse_pos
                )
            )


        # ----------------------------------------------------
        # SUCCESS
        # ----------------------------------------------------

        elif game.game_state == SUCCESS:

            if game.current_scene == "water_world_end" and not game.demo_mode:
                ending_buttons = game_ui.draw_good_end_01(
                    screen, mouse_pos, "water_world", allow_save=not (gm_trial_mode or game.chapter3_trial))
                story_manager.register_water_ending(ending_manager, save_controller, screen.get_size(), trial=gm_trial_mode)
            elif game.current_scene == BAD_END:
                ending_buttons = game_ui.draw_good_end_01(screen, mouse_pos, "bad_end_01")
            elif game.current_scene in (COMPLETE, B_COMPLETE) or game.current_scene in ENDINGS_BY_SCENE:
                ending_id = ENDINGS_BY_SCENE.get(game.current_scene, "first_day" if game.current_scene == B_COMPLETE else "tomorrow")
                ending_buttons = game_ui.draw_good_end_01(screen, mouse_pos, ending_id)
            elif game.current_scene == "demo_end":
                ending_buttons = demo_ending.draw(screen, mouse_pos, game_ui)
            elif game.current_scene in ("chapter_4_a_pending", "chapter_4_b_pending", "chapter_4_c_pending"):
                ending_buttons = game_ui.draw_chapter2_end(
                    screen, mouse_pos, allow_save=not gm_trial_mode, chapter=3, route=game.chapter4_route,
                    pending=True,
                )
            else:
                ending_buttons = game_ui.draw_success_end(screen, mouse_pos)


        # ====================================================
        # Space HUD & Hotbar（先畫外框與右側面板，再疊上道具格）
        # ====================================================

        terminal_rect = None
        if (
            game.current_space is not None
            and (game.game_state in (SPACE, PASSWORD) or dialogue_has_hud)
        ):
            space_hud_buttons = game_ui.draw_space_hud(
                screen,
                game,
                mouse_pos=mouse_pos,
                sound_enabled=(settings_controller.volume > 0),
                show_markers=show_interaction_markers,
                show_terminal=False,
                terminal_dt=dt,
            )

            if "_terminal_top" in space_hud_buttons:
                terminal_rect = game_ui.terminal_panel.target_rect(screen, game_ui.get_sidebar_rect(screen))

            if game.game_state == SPACE or dialogue_has_hud or (
                game.game_state == PASSWORD
                and interaction_ui.mode not in ("circuit", "circuit_exit_confirmation")
            ):
                hotbar_controller.sync_inventory()  # 先校正增減道具後的頁面
                hotbar_data = game_ui.draw_hotbar(
                    screen,
                    game,
                    hotbar_controller.selected_slot,
                    hotbar_controller.offset,
                    mouse_pos,
                    top=space_hud_buttons["_sidebar_hotbar_top"] if terminal_rect or game.current_space in ROOMS else None,
                    terminal_top=terminal_rect.top if terminal_rect else None,
                )


        if story_manager.chapter2_entry_playing or game.game_state == DIALOGUE:
            # 對話最後疊在左欄以保留道具欄
            entry_playing = story_manager.chapter2_entry_playing
            dialogue_area = game_ui.get_space_viewport_rect(screen) if dialogue_has_hud or entry_playing else None
            if (
                game.current_scene not in EVIDENCE
                and interaction_ui.mode != "item_notification"
            ):
                dialogue_buttons = draw_dialogue_box(
                    screen, dialogue_controller, game_ui.font_ui, game_ui.font_ui, area=dialogue_area,
                    renderer=story_dialogue_box, mouse_pos=mouse_pos,
                )
                skip_dialogue_button_rect = dialogue_buttons.get("skip")

            if dialogue_has_hud:
                settings_button_rect = space_hud_buttons["settings"]
            elif not entry_playing and dialogue_controller.dialogue_id != "scene_14":
                settings_button_rect = game_ui.draw_settings_button(screen, mouse_pos)


        # ====================================================
        # 最後一次失敗的確認框需蓋在白牆上，其他謎題則在白牆下。
        final_wall = (interaction_ui.mode == "multi_input"
                      and (puzzle_controller.last_result or {}).get("status") == "final_failure_pending")
        if final_wall:
            interaction_ui.draw_white_wall(screen)
        # Interaction Overlay
        # ====================================================

        if (
            interaction_ui.is_open()
            and ui_overlay in (None, "developer")
        ):

            interaction_buttons = (
                interaction_ui.draw(
                    screen,
                    mouse_pos
                )
            )

            # 保存本幀控制項供下一幀鍵盤操作使用
            if interaction_ui.mode == "water_filter":
                interaction_ui.result["viewport"] = game_ui.get_space_viewport_surface(screen)
            interaction_controller.last_buttons = dict(
                interaction_buttons
            )

        else:
            interaction_controller.last_buttons = {}

        if not final_wall and game.game_state != GAME_OVER:
            interaction_ui.draw_white_wall(screen)

    # ========================================================
    # Settings Overlay
    # ========================================================

    if ui_screen == UI_GAME and (
        ui_overlay is None
        or (
            ui_overlay == "settings"
            and (last_gameplay_frame is None or last_gameplay_frame.get_size() != screen.get_size())
        )
    ):
        last_gameplay_frame = screen.copy()
        if ui_overlay is None:
            vfx.draw(screen, game, dialogue_controller, interaction_controller,
                     entry=story_manager.chapter2_entry_playing)

    if ui_overlay == "save":
        save_buttons = save_ui.draw(screen, mouse_pos, save_controller, external_focus=True)

    if ui_overlay == "settings":

        settings_buttons = (
            game_ui.draw_settings_overlay(
                screen,
                mouse_pos,
                settings_controller.volume,
                autosave_enabled=settings_controller.autosave_enabled,
                allow_save=(
                    ui_screen == UI_GAME
                    and game.game_state != GAME_OVER
                    and not (gm_trial_mode or game.demo_mode or game.egg_save_locked)
                ),
                language=settings_controller.language,
                trial_mode=(ui_screen == UI_GAME and (gm_trial_mode or game.demo_mode)),
                allow_load=(ui_screen == UI_GAME and not game.demo_mode and (
                    (game.current_scene in ("c3_water_ending", "water_world_end") and not gm_trial_mode)
                    or game.game_state in (TIME_LINK, TIMING_CALIBRATION) or game.current_scene in C_DIALOGUES | ECHO_SCENES | FINAL_SCENES
                )),
            )
        )

        if tutorial_guide_open:
            tutorial_guide_buttons = (
                game_ui.draw_tutorial_guide_overlay(
                    screen,
                    mouse_pos
                )
            )


    # ========================================================
    # Mouse Click
    # ========================================================

    if vfx.blocked:
        click_pos = None
        pressed_keys.clear()
        navigation_controller.cancel()
    elif not (developer_controller.is_open or preview.active):
        keyboard_click = focused_click()
        if keyboard_click is not None:
            click_pos = keyboard_click
    observe_audio(audio_moved or interact_pressed or focus.keyboard and audio_input)
    if click_pos is not None:
        mouse_pos = click_pos

        # ----------------------------------------------------
        # Settings Overlay
        # ----------------------------------------------------

        if ui_overlay == "save":
            for control, rect in save_buttons.items():
                if rect.collidepoint(mouse_pos):
                    handle_save_action(save_controller.handle_click(control))
                    break

        elif ui_overlay == "settings":

            result = None
            if tutorial_guide_open:
                close_rect = tutorial_guide_buttons.get("close")
                if close_rect and close_rect.collidepoint(mouse_pos):
                    tutorial_guide_open = False
            elif settings_buttons.get("tutorial") and settings_buttons["tutorial"].collidepoint(mouse_pos):
                tutorial_guide_open = True
            else:
                result = settings_controller.handle_click(settings_buttons, mouse_pos)

            if result == "toggle_language" and not dialogue_controller.finished:
                dialogue_controller.refresh_language()

            if result == "toggle_autosave" and not settings_controller.autosave_enabled:
                save_controller.cancel_map_checkpoint()

            if result == "open_codex":

                ending_codex_selection = None
                ending_codex_return_screen = ui_screen
                ending_codex_from_settings = True
                ui_screen = UI_ENDING_CODEX
                ui_overlay = None

            elif result == "go_menu":

                if ui_screen == UI_GAME:
                    open_game_save(return_after_save=True)
                else:
                    ui_overlay = None

            elif result == "open_save":

                open_game_save()

            elif result == "open_load" and not game.demo_mode:
                save_controller.open_start()
                save_controller.open_slots("load")
                ui_overlay = "save"

            elif result == "close_settings":

                ui_overlay = None


        # ----------------------------------------------------
        # Main Menu
        # ----------------------------------------------------

        elif ui_screen == UI_MENU:

            if menu_buttons.get("start") and menu_buttons["start"].collidepoint(mouse_pos):
                save_controller.open_start()
                ui_overlay = "save"

            elif (
                DEMO_BUTTON_ENABLED
                and menu_buttons.get("demo")
                and menu_buttons["demo"].collidepoint(mouse_pos)
            ):
                start_chapter2_demo()
                effects.select()

            elif menu_buttons.get("codex") and menu_buttons["codex"].collidepoint(mouse_pos):
                ending_codex_selection = None
                ending_codex_return_screen = UI_MENU
                ending_codex_from_settings = False
                ui_screen = UI_ENDING_CODEX

            elif menu_buttons.get("settings") and menu_buttons["settings"].collidepoint(mouse_pos):
                ui_overlay = "settings"

            elif menu_buttons.get("sound") and menu_buttons["sound"].collidepoint(mouse_pos):
                settings_controller.volume = 0 if settings_controller.volume > 0 else settings_controller.last_volume

            elif (
                DEVELOPER_MODE_ENABLED
                and menu_buttons.get("gm_skip")
                and menu_buttons["gm_skip"].collidepoint(mouse_pos)
            ):
                gm_selected_chapter = 1
                ui_screen = UI_GM_SKIP


        # ----------------------------------------------------
        # Codex
        # ----------------------------------------------------

        elif ui_screen == UI_CODEX:

            result = (
                codex_controller.handle_click(
                    codex_buttons,
                    mouse_pos
                )
            )

            if result == "close_codex":
                close_codex()

        elif ui_screen == UI_GM_SKIP:

            if "audio_preview" in gm_skip_buttons and gm_skip_buttons["audio_preview"].collidepoint(mouse_pos):
                open_preview()
            elif gm_skip_buttons.get("back") and gm_skip_buttons["back"].collidepoint(mouse_pos):
                ui_screen = UI_MENU
            else:
                for ch, tab_rect in gm_skip_buttons.get("chapters", {}).items():
                    if tab_rect.collidepoint(mouse_pos):
                        gm_selected_chapter = ch
                        break
                for card_rect, stage_id in gm_skip_buttons.get("stages", []):
                    if card_rect.collidepoint(mouse_pos):
                        jump_to_gm_stage(stage_id)
                        break

        elif ui_screen == UI_ENDING_CODEX:

            if ending_codex_buttons.get("back") and ending_codex_buttons["back"].collidepoint(mouse_pos):
                if ending_codex_selection:
                    ending_codex_selection = None
                elif ending_codex_from_settings:
                    ui_screen = ending_codex_return_screen or UI_MENU
                    ui_overlay = "settings"
                    ending_codex_from_settings = False
                else:
                    ui_screen = ending_codex_return_screen or UI_MENU
            else:
                for key, rect in ending_codex_buttons.items():
                    if key in game.unlocked_endings and rect.collidepoint(mouse_pos):
                        ending_codex_selection = key
                        break

        # ----------------------------------------------------
        # Game
        # ----------------------------------------------------

        elif ui_screen == UI_GAME:

            # =================================================
            # Interaction優先於所有底層遊戲點擊
            # =================================================

            if (interaction_ui.mode in ("story_evidence", "echo_station") and settings_button_rect
                    and settings_button_rect.collidepoint(mouse_pos)):
                ui_overlay = "settings"  # 可讀取其他進度但不略過證據
            elif interaction_ui.is_open():
                # 回音面板沿用共用滑鼠事件派發
                interaction_controller.handle_click(interaction_buttons, mouse_pos)
                if game.current_scene == "scene_17":
                    pressed_keys.clear()
                    navigation_controller.cancel()


            # =================================================
            # Settings Button
            # =================================================

            elif (
                settings_button_rect
                is not None
                and settings_button_rect
                .collidepoint(
                    mouse_pos
                )
            ):

                ui_overlay = (
                    "settings"
                )


            # =================================================
            # Dialogue
            # =================================================

            elif game.game_state == DIALOGUE:

                if (
                    skip_dialogue_button_rect is not None
                    and skip_dialogue_button_rect.collidepoint(mouse_pos)
                ):
                    skip_current_dialogue()
                elif not dialogue_has_hud or dialogue_area.collidepoint(mouse_pos):
                    advance_current_dialogue()  # 只接受左欄內的對話前進點擊


            # =================================================
            # Choice
            # =================================================

            elif game.game_state == TIME_LINK:
                handle_time_link_click(time_link_buttons, mouse_pos)

            elif game.game_state == COORDINATES:
                for action, rect in coordinate_buttons.items():
                    if rect.collidepoint(mouse_pos):
                        if story_manager.chapter4.final.coordinate_action(action) == "chapter4_coordinate_return":
                            last_player_space = None
                            interaction_controller.pending_entry_object = "coordinates_return"
                        break

            elif game.game_state == TIMING_CALIBRATION:
                handle_timing_click(timing_buttons, mouse_pos)

            elif game.game_state == DAY_BOARD:
                for action, rect in day_buttons.items():
                    if rect.collidepoint(mouse_pos):
                        if story_manager.chapter4.board_action(action) and game.day_cycle.complete:
                            story_manager.mark_checkpoint("AS-B04")
                            save_controller.autosave_active_slot(screen.get_size())
                        break

            elif game.game_state == MEMORY_DOORS:
                for action, rect in memory_buttons.items():
                    if rect.collidepoint(mouse_pos):
                        if action == "continue":
                            story_manager.chapter4.continue_memories()
                        elif action == "menu":
                            open_game_save(return_after_save=True)
                        else:
                            story_manager.chapter4.open_memory(action)
                        break

            elif game.game_state == COUNTING:
                for action, rect in counting_buttons.items():
                    if rect.collidepoint(mouse_pos):
                        if action == "retry":
                            retry_chapter3()
                        elif counting_input_ready:
                            if action == "hint":
                                game.counting.reveal_hint()
                            else:
                                game.counting.submit(action)
                        break

            elif game.game_state == CHOICE:

                handle_choice_click(choice_rects, mouse_pos, overlay=ui_overlay)

            # =================================================
            # Space
            # =================================================

            elif game.game_state == SPACE:
                if story_manager.chapter2_entry_playing and any(
                    rect.collidepoint(mouse_pos) for rect in dialogue_buttons.values()
                ):
                    if skip_dialogue_button_rect and skip_dialogue_button_rect.collidepoint(mouse_pos):
                        skip_current_dialogue()
                    else:
                        advance_current_dialogue()
                else:
                    handle_exploration_click(
                        mouse_pos, screen, obstacles, walkable_polygon, object_rects, interaction_rects,
                        hotbar_data, hide_player_this_frame,
                    )


            # =================================================
            # GAME OVER
            # =================================================

            elif game.game_state == GAME_OVER:

                if game_over_buttons[
                    "restart"
                ].collidepoint(
                    mouse_pos
                ):

                    if interaction_controller.retry_challenge():
                        navigation_controller.cancel()
                        pressed_keys.clear()
                        vfx.clear()


                elif game_over_buttons[
                    "menu"
                ].collidepoint(
                    mouse_pos
                ):

                    open_game_save(return_after_save=True)


                elif game_over_buttons[
                    "settings"
                ].collidepoint(
                    mouse_pos
                ):

                    ui_overlay = (
                        "settings"
                    )


            # =================================================
            # SUCCESS
            # =================================================

            elif game.game_state == SUCCESS:

                if ending_buttons.get("retry") and ending_buttons["retry"].collidepoint(mouse_pos):
                    retry_chapter3()
                elif ending_buttons.get("continue") and ending_buttons["continue"].collidepoint(mouse_pos):
                    story_manager.chapter3.continue_to_chapter4()
                elif ending_buttons.get("save") and ending_buttons["save"].collidepoint(mouse_pos):
                    open_game_save()
                elif not game.demo_mode and ending_buttons.get("load") and ending_buttons["load"].collidepoint(mouse_pos):
                    save_controller.open_start()
                    save_controller.open_slots("load")
                    ui_overlay = "save"
                elif ending_buttons.get("archive") and ending_buttons["archive"].collidepoint(mouse_pos):
                    ending_codex_selection = None
                    ending_codex_return_screen = UI_GAME
                    ending_codex_from_settings = False
                    ui_screen = UI_ENDING_CODEX
                elif ending_buttons.get("codex") and ending_buttons["codex"].collidepoint(mouse_pos):
                    open_codex()
                elif ending_buttons.get("settings") and ending_buttons["settings"].collidepoint(mouse_pos):

                    ui_overlay = (
                        "settings"
                    )


                elif ending_buttons.get("menu") and ending_buttons["menu"].collidepoint(mouse_pos):

                    if game.current_scene in (B_COMPLETE, "water_world_end") or game.current_scene in ENDINGS_BY_SCENE:
                        handle_save_action(("menu", None))
                    else:
                        open_game_save(return_after_save=True)


    # ========================================================
    # Volume Slider Drag
    # ========================================================

    if (
        settings_controller.dragging_volume
        and ui_overlay == "settings"
        and settings_buttons
    ):

        settings_controller.update_volume(
            settings_buttons[
                "slider"
            ],
            mouse_pos
        )


    if developer_controller.is_open:
        developer_buttons = developer_ui.draw(screen, mouse_pos, developer_controller, game, DEBUG_COLLISION)

        if preview_allowed_on_open and preview_allowed():
            preview_entry(developer_buttons, game_ui.scale_rect(screen, dict(x=486, y=21, width=153, height=40)))

        if not preview.active:
            default = developer_controller.presets[developer_controller.focused_index][0]
            selected = focus.resolve(screen, ("developer", developer_controller.category),
                                     rectangles(developer_buttons), default)
            for index, (preset_id, _) in enumerate(developer_controller.presets):
                if focus.key == preset_id:
                    developer_controller.focused_index = index
                    break
            if selected == "audio_preview":
                open_preview()
            elif selected is not None:
                apply_developer_preset(developer_controller.handle_click(selected))

    if preview.active:
        draw_preview()
        continue
    observe_audio(click_pos is not None)
    audio_screen = ui_screen
    if ui_screen == UI_CODEX:
        audio_screen = codex_controller.previous_ui_screen
    elif ui_screen == UI_ENDING_CODEX:
        audio_screen = ending_codex_return_screen
    audio.set_volume(settings_controller.volume)
    audio.sync(game, menu=audio_screen != UI_GAME, water_shot=effects.shot,
               basketball=basketball.match is not None, race=interaction_controller.race is not None)
    audio.set_focus(audio_focused and not audio_minimized)
    if menu_voice.update(dt, audio, enabled=ui_screen == UI_MENU and "world_zero" in game.unlocked_endings,
                         idle=ui_overlay is None and not developer_controller.is_open, received=menu_voice_event):
        pygame.event.post(pygame.event.Event(OBSERVATION_MENU_CUE))
    audio.update(dt)
    effects.walk(dt, audio_moved and audio.focused and can_navigate_scene())
    effects.flush(audio)
    notice = save_controller.notice_lines()
    if notice and ui_screen == UI_GAME and ui_overlay is None and not interaction_ui.notification:
        has_hud = game.current_space is not None and (game.game_state in (SPACE, PASSWORD) or dialogue_has_hud)
        game_ui.draw_autosave_notice(screen, notice, has_hud, save_controller.notice_alpha())
    pygame.display.flip()


# ============================================================
# Quit
# ============================================================

settings_controller.save_audio()
audio.stop_all()
pygame.quit()

sys.exit()
