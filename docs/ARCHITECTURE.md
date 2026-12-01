# ARCHITECTURE.md

## I2P Final Project Group 23

本文件說明目前專案的正式架構、各模組責任、主要資料流與不可混淆的核心概念。

目標是讓後續開發、維護、除錯與功能擴充都能建立在同一套架構認知上，避免不同模組之間出現重複邏輯、狀態不同步或舊架構重新混入正式流程。

---

# 1. Architecture Overview

目前專案主要由四個層級組成：

```text
Data Layer
    ↓
Manager / Model Layer
    ↓
Controller Layer
    ↓
Presentation Layer
```

其中 `game_home.py` 位於最上層協調各系統。

整體關係大致如下：

```text
game_home.py
    │
    ├── GameManager
    ├── StoryManager
    ├── MapManager
    ├── PathfindingManager
    ├── InteractionTargetManager
    │
    ├── NavigationController
    ├── InteractionController
    ├── PuzzleController
    ├── HotbarController
    ├── SaveController
    │
    ├── GameUI
    ├── InteractionUI
    └── Player
```

核心原則：

> `game_home.py` 是 coordinator，不是所有 gameplay logic 的實作中心。

---

## 1.1 Python 套件與職責

先前 26 個功能模組集中在 managers/。現行套件如下，計數以功能模組為準。

```text
managers/                       9 個核心 Manager
  __init__.py
  game_manager.py
  story_manager.py
  interaction_manager.py
  interaction_target_manager.py
  map_manager.py
  pathfinding_manager.py
  puzzle_manager.py
  save_manager.py
  ending_manager.py
story/                          4 個劇情模組
  __init__.py
  chapter3_story.py
  chapter4_story.py
  echo_story.py
  final_story.py
mechanisms/
  __init__.py
  chapter3/                     3 個第三章機關
    __init__.py
    chapter3_mechanisms.py
    collapse_countdown.py
    counting_game.py
  chapter4/                     9 個第四章機關
    __init__.py
    day_cycle.py
    echo_branch.py
    lab_investigation.py
    memory_doors.py
    parkour_manager.py
    time_link.py
    timing_calibration.py
    world_coordinates.py
    zero_investigation.py
geometry/                       1 個幾何模組
  __init__.py
  polygon_obstacle.py
controllers/                    事件輸入、頁面控制及操作流程
ui/                             介面、地圖及過場繪製
data/                           JSON 場景、機關及設定資料
test/                           自動化回歸與互動測試工具
```

- game_home.py 主迴圈委派輸入給 Controller，使用 MapManager 準備地圖並由 UI 繪製。
- StoryManager 是統一劇情入口。它呼叫 Chapter3Story 與 Chapter4Story，後者再委派回聲支線與最終結局給 EchoStory 及 FinalStory。劇情模組依賴章節機關狀態與規則。
- GameManager 持有跨章節進度，並初始化對應的機關狀態。SaveManager 透過既有 JSON 欄位及各機關的序列化方法重建狀態，存檔無需保存 Python 模組路徑。
- MapManager 將配置轉為地圖座標及 PolygonObstacle，角色移動與 PathfindingManager 共用這些障礙與可行走多邊形。
- DeveloperController 繼續提供 GM 與 F8 所用的預設。存檔管理及物件互動轉送仍由既有 Controller 負責。
- SaveManager 為了還原場景同時引用劇情常數與狀態類別。後續若再分層，可評估如何集中場景還原資訊。game_home.py 仍集中多個輸入與繪製分支。

## 1.2 REF-01 搬移與引用索引

| 原路徑 | 現行路徑 |
|---|---|
| `managers/chapter3_story.py` | `story/chapter3_story.py` |
| `managers/chapter4_story.py` | `story/chapter4_story.py` |
| `managers/echo_story.py` | `story/echo_story.py` |
| `managers/final_story.py` | `story/final_story.py` |
| `managers/chapter3_mechanisms.py` | `mechanisms/chapter3/chapter3_mechanisms.py` |
| `managers/collapse_countdown.py` | `mechanisms/chapter3/collapse_countdown.py` |
| `managers/counting_game.py` | `mechanisms/chapter3/counting_game.py` |
| `managers/memory_doors.py` | `mechanisms/chapter4/memory_doors.py` |
| `managers/parkour_manager.py` | `mechanisms/chapter4/parkour_manager.py` |
| `managers/day_cycle.py` | `mechanisms/chapter4/day_cycle.py` |
| `managers/lab_investigation.py` | `mechanisms/chapter4/lab_investigation.py` |
| `managers/time_link.py` | `mechanisms/chapter4/time_link.py` |
| `managers/timing_calibration.py` | `mechanisms/chapter4/timing_calibration.py` |
| `managers/echo_branch.py` | `mechanisms/chapter4/echo_branch.py` |
| `managers/world_coordinates.py` | `mechanisms/chapter4/world_coordinates.py` |
| `managers/zero_investigation.py` | `mechanisms/chapter4/zero_investigation.py` |
| `managers/polygon_obstacle.py` | `geometry/polygon_obstacle.py` |

本次更新 import 的 39 個檔案如下，搬移的檔案以新路徑列出。

- `controllers/developer_controller.py`
- `controllers/interaction_controller.py`
- `game_home.py`
- `story/chapter3_story.py`
- `story/chapter4_story.py`
- `story/echo_story.py`
- `story/final_story.py`
- `managers/game_manager.py`
- `managers/interaction_target_manager.py`
- `managers/map_manager.py`
- `managers/save_manager.py`
- `managers/story_manager.py`
- `test/test_chapter2_flow.py`
- `test/test_chapter3_mechanisms.py`
- `test/test_chapter4_echo.py`
- `test/test_chapter4_flow.py`
- `test/test_chapter4_route_b.py`
- `test/test_chapter4_route_c.py`
- `test/test_chapter4_route_cd.py`
- `test/test_chapter4_time_link.py`
- `test/test_chapter4_timing.py`
- `test/test_counting_game.py`
- `test/test_day_cycle.py`
- `test/test_echo_branch.py`
- `test/test_full_game_routes.py`
- `test/test_lab_investigation.py`
- `test/test_memory_doors.py`
- `test/test_parkour.py`
- `test/test_qa_playtest.py`
- `test/test_time_link.py`
- `test/test_timing_calibration.py`
- `test/test_world_coordinates.py`
- `test/test_zero_investigation.py`
- `ui/echo_station_ui.py`
- `ui/game_ui.py`
- `ui/interaction_ui.py`
- `ui/parkour_ui.py`
- `ui/time_link_ui.py`
- `ui/timing_calibration_ui.py`

---

# 2. Architecture Invariants

以下規則是目前架構的核心 invariants。

1. 正常探索中的角色更新經由 `NavigationController` 協調。
2. `Player` 負責低階角色移動與碰撞，不保存 interaction intent。
3. `MapManager` 是 runtime world geometry 的集中入口。
4. `object_rects`、`collision_rects`、`interaction_rects`、`walkable_polygon` 代表不同概念。
5. WASD 與 A* 共用同一批實體 collision obstacles。
6. Player 使用腳部 collision，而不是整張 sprite。
7. `InteractionTargetManager` 統一處理 interaction target selection。
8. 世界 geometry 主要由 `ui_layout.json` 提供，不重複 hard-code。
9. Gameplay metadata 與 visual geometry 分離。
10. `render_mode="background"` 有既有特殊語意，不等同於 depth layer。
11. World coordinates 與 HUD / UI coordinates 在 viewport 架構下是不同座標空間。
12. 同一種 state 或 decision 應有單一主要 owner。
13. 新功能應延伸既有資料流，而不是建立平行流程。
14. 舊 prototype 不屬於正式 architecture。
15. Regression tests 是 architecture contract 的一部分。

---

# 3. game_home.py

`game_home.py` 主要負責：

- pygame 主迴圈
- 鍵盤與滑鼠事件 routing
- game state 協調
- 呼叫 Managers
- 呼叫 Controllers
- 呼叫 UI
- overlay 與 screen flow

它的責任是：

```text
Input
    ↓
Coordinate / State Routing
    ↓
Controller / Manager
    ↓
UI / World Update
```

它不應成為以下邏輯的主要實作位置：

- A* pathfinding
- interaction target selection
- world geometry generation
- puzzle state management
- save serialization
- item acquisition rules
- Player 底層 collision logic

---

# 4. Player

`Player` 是角色本身的 runtime entity。

主要負責：

- 角色位置
- WASD 位移
- path waypoint 移動
- sprite animation
- facing direction
- furniture collision
- walkable polygon 驗證

底層位置更新最終由：

```python
player.update(...)
```

處理。

但 `Player` 不負責：

- 目前正在前往哪個互動物件
- 抵達後是否應開啟 Interaction
- pending interaction
- target availability
- interaction range
- world object selection

這些責任屬於其他 Controller / Manager。

---

# 5. Player Collision Model

Player 不使用整張 sprite 作為實體 collision。

目前角色的 collision 位於 sprite 底部中央。

概念上：

```python
collision_width  ≈ sprite_width * 0.50
collision_height ≈ sprite_height * 0.15
```

主要 API：

```python
player.get_collision_rect()
```

這個 collision rect 用於：

- 家具碰撞
- movement obstacle detection
- 之後的 depth anchor

---

# 6. Feet Sampling and Walkable Polygon

Polygon 判定使用：

```python
player.get_feet_points()
```

取得三個取樣點：

```text
左腳底
中央腳底
右腳底
```

三個點都必須位於 `walkable_polygon` 中。

因此角色 sprite 本身可以視覺上延伸出地板邊緣，但角色腳部仍必須站在合法地面上。

---

# 7. NavigationController

`NavigationController` 是 Player movement 與 world interaction 之間的協調層。

它管理完整流程：

```text
玩家點擊世界
    ↓
建立 navigation intent
    ↓
PathfindingManager
    ↓
Player path
    ↓
pending_interaction
    ↓
Player 移動
    ↓
interaction range 判定
    ↓
InteractionController.open_object()
```

重要 state：

```python
pending_interaction
```

代表：

> Player 正在前往某個互動物件，而非單純走向一個座標。

---

# 8. navigate_to_click()

滑鼠點擊的主要入口是：

```python
NavigationController.navigate_to_click(...)
```

它負責：

1. 判斷點擊位置是否落在互動物件上。
2. 取得可用 target。
3. 若已在互動範圍內，直接開啟 Interaction。
4. 若尚未抵達，計算 interaction stop point。
5. 呼叫 `PathfindingManager`。
6. 將 path 設定給 Player。
7. 必要時建立 `pending_interaction`。

---

# 9. update_player()

每 frame 的 navigation 更新由：

```python
NavigationController.update_player(...)
```

協調。

它負責：

- 更新 Player
- 維持或取消 pending interaction
- 重新確認 target 是否有效
- 判斷 Player 是否進入 interaction range
- 抵達後自動開啟 object
- WASD 手動輸入時取消滑鼠 intent
- path 中斷時清除 pending state

因此：

```text
Player.update()
```

與：

```text
NavigationController.update_player()
```

不是同一層級的 abstraction。

---

# 10. InteractionTargetManager

`InteractionTargetManager` 統一處理：

- object 是否可互動
- interaction region
- 玩家 facing direction
- 多個 target 的 priority

正式 interaction target priority：

```text
玩家前方約 90° 範圍內的有效物件
    ↓
若沒有前方 target
    ↓
interaction range 內最近物件
```

因此 target selection 同時考慮：

- direction
- distance
- availability
- interaction region

鍵盤 `[E]` 與滑鼠導航共用相同 target model。

---

# 11. MapManager

`MapManager` 負責將 `ui_layout.json` 的 Base Resolution geometry 轉換成 runtime geometry。

主要入口：

```python
build_space_runtime_data(space_id, screen)
```

回傳：

```python
{
    "object_rects": ...,
    "collision_rects": ...,
    "walkable_polygon": ...,
    "interaction_rects": ...
}
```

這四種資料用途不同。

---

# 12. object_rects

`object_rects` 表示：

> 世界物件在目前 world surface 上的位置與尺寸。

主要用途：

- sprite render
- mouse hit test
- object center
- interaction target geometry

它不是實體 collision，也不是 interaction range。

---

# 13. collision_rects

`collision_rects` 表示：

> Player 實際不能穿越的局部世界障礙物。

例如：

- bed
- desk
- wardrobe
- safe
- terminal
- NPC body

同一批 collision rects 同時提供給：

```text
Player manual movement
+
A* Pathfinding
```

確保 WASD 與滑鼠導航對障礙物的理解一致。

---

# 14. interaction_rects

`interaction_rects` 表示：

> Player 可以與 object 互動的範圍。

概念上：

```text
collision_rect
    = 不能站進去

interaction_rect
    = 可以進行互動
```

因此：

```text
interaction_rect != collision_rect
```

interaction rect 通常會比 object / collision 外擴。

---

# 15. walkable_polygon

`walkable_polygon` 表示：

> 整體可行走地板區域。

它主要處理：

- 房間邊界
- 走廊形狀
- 透視地板
- 不規則地面

角色合法位置由：

```text
walkable_polygon
+
collision_rects
```

共同決定。

Polygon 處理整體地面；collision rects 處理局部障礙物。

---

# 16. PathfindingManager

Pathfinding 使用 A*。

主要輸入：

- walkable polygon
- collision obstacles
- Player footprint
- target position
- interaction stopping condition

Grid 約為 5 px。

互動物件的導航終點不是單純：

```text
object.center
```

而是：

> 一個合法、可行走、且位於 interaction region 的停靠位置。

---

# 17. Main Exploration Data Flow

探索模式的主要資料流：

```text
ui_layout.json
    ↓
MapManager
    ↓
Runtime Geometry
    │
    ├── Player collision
    ├── PathfindingManager
    └── InteractionTargetManager
```

輸入流程：

```text
Input
    ↓
game_home.py
    ↓
NavigationController
    ↓
Player
```

互動流程：

```text
World Object
    ↓
InteractionTargetManager
    ↓
InteractionController
    ├── StoryManager
    ├── PuzzleController
    └── InteractionUI
```

---

# 18. GameUI

`GameUI` 是主要 world / game presentation layer。

主要負責：

- background
- world object sprite
- decorations
- HUD
- buttons
- hotbar
- image loading
- scaling
- debug visualization

它不負責：

- movement intent
- pending interaction
- A*
- puzzle state
- save state

---

# 19. render_mode="background"

`ui_layout.json` 中：

```json
"render_mode": "background"
```

既有語意是：

> 該物件的視覺已經包含在 background image 中，因此不另外繪製 sprite，但仍可能保留 interaction geometry。

因此：

```text
render_mode="background"
```

不是一般的 render layer system。

它與未來的 Y-depth sorting 是不同概念。

---

# 20. Data Layer

主要資料檔：

```text
data/
├── ui_layout.json
├── objects.json
├── puzzles.json
├── dialogue.json
├── levels.json
└── characters.json
```

不同資料檔有不同責任。

---

# 21. ui_layout.json

`ui_layout.json` 主要保存：

- object x / y
- width / height
- asset
- background
- decorations
- collision zones
- walkable polygon
- entry spawn
- interaction polygon
- UI layout

它主要回答：

> 物件在哪裡、畫多大、碰撞在哪裡。

---

# 22. objects.json

`objects.json` 主要保存 gameplay metadata：

- name
- type
- description
- puzzle id
- contents
- reward
- item metadata
- unlock conditions

它主要回答：

> 這個 object 是什麼，以及 interaction 後會發生什麼。

因此：

```text
ui_layout.json
    → geometry / visual layout

objects.json
    → gameplay meaning
```

---

# 23. Puzzle Data

`puzzles.json` 保存：

- puzzle answer
- puzzle-specific state data
- success dialogue
- failure conditions
- reward information

Puzzle 邏輯由 PuzzleManager / PuzzleController 使用。

---

# 24. Dialogue Data

`dialogue.json` 保存：

- dialogue lines
- scene dialogue
- narrative sequence
- choice content
- completion dialogue

StoryManager 與 DialogueController 共同使用這些資料。

---

# 25. InteractionController

`InteractionController` 是 world object interaction 的主要協調層。

負責：

- `open_object()`
- object interaction flow
- item acquisition
- dialogue / message
- puzzle opening
- interaction result
- pending scene entry

它是 world exploration 與 UI / story / puzzle 之間的橋接層。

---

# 26. InteractionUI

`InteractionUI` 主要負責：

- interaction panel
- puzzle visual
- item message
- buttons
- overlay controls

InteractionUI 不保存主要 world navigation state。

---

# 27. Puzzle Architecture

Puzzle 系統主要關係：

```text
PuzzleManager
    ↓
PuzzleController
    ↓
InteractionController
    ↓
InteractionUI / StoryManager
```

PuzzleManager：

- puzzle state
- puzzle result

PuzzleController：

- puzzle-specific input

InteractionController：

- 世界物件與 puzzle 的銜接

---

# 28. GameManager

`GameManager` 保存主要遊戲狀態，例如：

- `game_state`
- `current_space`
- inventory
- events
- chapter
- progress

GameManager 是全域 gameplay state 的主要 owner。

---

# 29. StoryManager

`StoryManager` 負責：

- dialogue flow
- scene progression
- choice
- dialogue follow-up
- puzzle / story continuation
- narrative events

因此 scene transition 往往不只是修改：

```python
current_space
```

還包含其他 narrative state。

---

# 30. Scene Entry and Spawn

場景切換會使用：

- space id
- entry rift
- entry object
- entry spawn

InteractionController 暫存：

```python
pending_entry_rift
pending_entry_object
```

等場景真正切換後，再由 MapManager 套用正確出生點。

因此「從哪裡進入」與「房間本身的 geometry」是分離的。

---

# 31. Chapter 1 Spaces

第一章主要探索空間：

```text
A
B
C
```

目前已整合：

- first entry spawn
- rift transition
- collision
- interaction
- mouse navigation
- choice result flow

三個空間共用同一套探索 architecture。

---

# 32. Chapter 2 Spaces

第二章主要 world spaces：

```text
CH2_CORRIDOR
T0
T7
T3
```

時間房間已具備：

- walkable polygon
- furniture collision
- object geometry
- exit
- spawn
- interaction region

T0 / T7 / T3 共用相似 world geometry，但使用不同 gameplay data。

---

# 33. Viewport Architecture

近期 UI 架構將世界畫面與 HUD 分離。

概念上：

```text
Full Window
├── World Viewport
└── HUD / Hotbar / UI
```

因此存在兩種座標空間：

```text
World-local coordinates
Screen / UI coordinates
```

世界相關系統：

- Player
- MapManager
- PathfindingManager
- InteractionTargetManager

應使用一致的 world viewport coordinate system。

HUD 與 full-screen UI 則使用 screen coordinates。

---

# 34. Save Architecture

Save 系統保存的不只是 Player position。

主要包含：

- current space
- inventory
- events
- story progress
- puzzle state
- tutorial state
- chapter progress

因此 Save / Load 與 GameManager、StoryManager 有直接關係。

---

# 35. Developer Mode

Developer Mode 是正式開發輔助系統。

主要用途：

- 場景測試
- flow testing
- debug
- 快速進入指定狀態

它不構成另一套 gameplay architecture。

---

# 36. Prototype Boundary

版本整理後，正式架構與舊 prototype 已分離。

例如：

```text
game_extra.py
```

屬於舊 prototype。

正式 Player sprite：

```text
assets/素材庫/角色/main_character.png
```

根目錄舊素材：

```text
main_player.png
```

不屬於正式 runtime architecture。

Repository 歷史中曾存在的檔案，不代表目前仍屬於正式系統。

---

# 37. Regression Tests

Regression tests 是目前 architecture contract 的一部分。

重要測試領域：

- mouse navigation
- pending interaction
- Player movement
- pathfinding
- chapter flow
- scene transition
- puzzle
- save/load
- UI integration

歷史整理完成時的 baseline 約為：

```text
155 tests
3 skipped
其餘通過
```

核心 architecture 的變更應維持這些 contract。

---

# 38. Single Source of Truth

目前架構強調：

> 同一種 state 或 decision 只保有一個主要 owner。

例如：

```text
Player position
→ Player

Navigation intent
→ NavigationController

World geometry
→ ui_layout.json + MapManager

Interaction target
→ InteractionTargetManager

Gameplay state
→ GameManager

Narrative flow
→ StoryManager

Puzzle state
→ PuzzleManager
```

這能降低不同系統間的 state divergence。

---

# 39. Separation of Concerns

目前正式架構主要分離以下概念：

```text
Movement
Navigation Intent
Pathfinding
Collision
Interaction Range
Interaction Target
Story
Puzzle
Rendering
Save State
```

它們可以互相傳遞資料，但不應彼此重新實作對方的核心邏輯。

---

# 40. 2.5D Extension

後續 2.5D 第一版只處理：

> 世界物件與 Player / NPC 的 Y-depth sorting。

不是真正 3D。

基本 depth rule：

```text
較小 Y
→ 較遠
→ 先畫

較大 Y
→ 較近
→ 後畫
```

Player depth：

```python
player.get_collision_rect().bottom
```

家具 depth：

```text
對應 collision zone 的 bottom
```

---

# 41. depth_mode

未來 2.5D 預計使用類似：

```json
"depth_mode": "sortable",
"depth_collision": "t0_bed_body"
```

表示：

> 這個 sprite 是獨立 world object，且需要參與 Y-depth sorting。

這與：

```json
"render_mode": "background"
```

語意不同。

---

# 42. 2.5D and Existing Geometry

2.5D 不建立新的 world coordinate system。

它重用既有：

```text
collision rect
walkable polygon
Player foot position
```

作為 depth anchor。

因此：

```text
Physics geometry
```

與：

```text
Visual depth geometry
```

可以共享同一個 reference。

---

# 43. T-3 NPC Model

`young_li_nian` 是一個重要例子。

她可以同時屬於：

```text
Decoration
+
Sortable Entity
+
Collision Obstacle
```

但不一定是一般 interactive object。

這說明：

> Render category、Collision category、Interaction category 是彼此獨立的維度。

一個 entity 不需要只屬於單一分類。

---

# 44. Core Responsibility Map

```text
game_home.py
→ coordination / routing

Player
→ low-level character movement and collision

NavigationController
→ navigation intent and arrival behavior

PathfindingManager
→ A*

MapManager
→ runtime world geometry

InteractionTargetManager
→ interaction target selection

InteractionController
→ interaction flow

GameManager
→ global gameplay state

StoryManager
→ narrative progression

PuzzleManager
→ puzzle state

PuzzleController
→ puzzle input

GameUI
→ game presentation

InteractionUI
→ interaction presentation

SaveController / SaveManager
→ persistence flow
```

---

# 45. Architecture Summary

目前正式架構可以用以下一句話概括：

> `game_home.py` 接收輸入並協調流程，Manager 保存世界與遊戲規則，Controller 管理跨系統行為，Player 負責角色實體，UI 負責呈現，而所有世界幾何盡量由 `ui_layout.json → MapManager` 統一建立。

這套責任分離是目前專案後續功能擴充的基礎。
