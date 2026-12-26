import pygame

from ui.dialogue_ui import wrap_text
from localization import get_language, translate


def enter_target_label(target_name):
    return translate("進入{name}").format(name=translate(target_name))
from ui.echo_station_ui import draw_station
from ui.coordinate_ui import draw_photo_back
from mechanisms.chapter4.zero_investigation import PHOTO as ZERO_PHOTO


class InteractionUI:
    """管理所有場景物件互動Popup與特殊UI。"""

    def __init__(
        self,
        game_ui,
        game,
        objects,
        levels,
        puzzle_controller
    ):
        self.game_ui = game_ui

        self.game = game

        self.objects = objects

        self.levels = levels

        self.mode = None

        self.current_object_id = None

        self.parent_stack = []

        self.result = None

        self.puzzle_controller = puzzle_controller

        self.photo_id = None

        self.photo_mode = "inventory"

        self.photo_side = "front"

        self.notification = None
        self.dial_digit_images = {}
        self.wall_transition = None

    # ========================================================
    # State
    # ========================================================

    def is_open(self):
        """判斷目前是否存在互動UI。"""

        return (
            self.mode is not None
        )


    def close(self):
        """關閉目前整個互動流程。"""

        self.mode = None

        self.current_object_id = None

        self.parent_stack = []

        self.result = None

        self.puzzle_controller.close_puzzle()

        self.photo_id = None

        self.notification = None


    def go_back(self):
        """返回上一層互動。"""

        if not self.parent_stack:

            self.close()

            return

        previous = (
            self.parent_stack.pop()
        )

        self.mode = previous[
            "mode"
        ]

        self.current_object_id = (
            previous[
                "object_id"
            ]
        )

        self.result = previous.get(
            "result"
        )
        if self.mode == "container":
            from managers.interaction_manager import get_container_info

            self.result = get_container_info(self.game, self.current_object_id, self.objects)


    def push_current(self):
        """記錄目前互動供返回使用。"""

        self.parent_stack.append(
            {
                "mode": self.mode,

                "object_id": (
                    self.current_object_id
                ),

                "result": self.result
            }
        )


    # ========================================================
    # Open Interaction
    # ========================================================

    def open_message(
        self,
        message,
        object_id=None
    ):
        """開啟單純訊息視窗。"""

        self.current_object_id = (
            object_id
        )

        self.result = {
            "status": "message",
            "description": message
        }

        self.mode = "message"


    def open_readable(
        self,
        object_id
    ):
        """開啟可閱讀圖片。"""

        self.current_object_id = (
            object_id
        )

        current_object = (
            self.objects[
                object_id
            ]
        )

        self.result = {
            "status": "readable",
            "object_id": object_id,
            "name": current_object.get(
                "name",
                object_id
            ),
            "description": current_object.get(
                "description",
                ""
            ),
            "asset": current_object.get(
                "reader_asset",
                current_object.get("ui_asset")
            )
        }

        self.mode = "readable"


    def draw_readable(
        self,
        screen,
        mouse_pos
    ):
        """繪製置中的可閱讀文件。"""

        calendar = self.current_object_id in ("t3_calendar", "t0_calendar", "t7_calendar")
        modal = self.draw_modal_base(
            screen, width=760 if calendar else 600, height=560 if calendar else 500,
            show_panel=not calendar and self.current_object_id != "t7_letter",
        )
        image_rect = pygame.Rect(modal.x + 60, modal.y + 40, modal.width - 120, modal.height - 120)
        if calendar:
            image_rect = pygame.Rect(modal.x + 20, modal.y + 12, modal.width - 40, modal.height - 116)
            image_rect = self.game_ui.get_fitted_image_rect(self.game_ui.load_image(self.result["asset"]), image_rect)

        self.game_ui.draw_asset(
            screen,
            self.result.get(
                "asset"
            ),
            image_rect
        )

        close_rect = pygame.Rect(
            modal.centerx - 55,
            modal.bottom - 60,
            110,
            36
        )

        self.game_ui.draw_button(
            screen,
            "關閉",
            close_rect,
            close_rect.collidepoint(
                mouse_pos
            )
        )

        return {
            "close": close_rect
        }


    def open_object(
        self,
        object_id
    ):
        """依物件type決定要開啟哪一種UI。"""

        from managers.interaction_manager import (
            get_container_info,
            interaction_object,
            inspect_object,
            get_rift_info,
            get_door_info
        )

        current_object = interaction_object(self.game, object_id, self.objects)
        if self.game.demo_mode and current_object.get("easter_egg"):
            return
        self.current_object_id = object_id
        object_type = current_object["type"]

        if current_object.get("reader_type") == "diary":
            self.puzzle_controller.diary_reader_page = 0
            self.open_diary_reader(object_id)
            return

        if object_type == "container":

            self.mode = "container"

            self.result = (
                get_container_info(
                    self.game,
                    object_id,
                    self.objects
                )
            )

        elif object_type == "searchable":

            self.mode = "searchable"

            self.result = {
                "status": "searchable",
                "object_id": object_id,
                "name": current_object["name"],
                "description": current_object.get(
                    "description",
                    ""
                ),
                "search_prompt": current_object.get(
                    "search_prompt",
                    "要繼續搜索嗎？"
                )
            }

        elif object_type == "readable":

            self.open_readable(object_id)

        elif object_type == "inspectable":

            self.mode = "inspectable"

            self.result = (
                inspect_object(
                    self.game,
                    object_id,
                    self.objects
                )
            )

        elif object_type == "rift":

            self.mode = "rift"

            self.result = (
                get_rift_info(
                    self.game,
                    object_id,
                    self.objects,
                    self.levels
                )
            )

        elif object_type == "door":

            self.mode = "door"

            self.result = (
                get_door_info(
                    self.game,
                    object_id,
                    self.objects
                )
            )

        elif object_type == "item":

            self.mode = "item"

            self.result = {
                "object_id": object_id,

                "name": current_object.get(
                    "name",
                    object_id
                ),

                "description": (
                    self.game_ui.get_item_display_value(
                        object_id, "description", self.game, default=""
                    )
                )
            }


    # ========================================================
    # Child Object
    # ========================================================

    def open_child(
        self,
        child_id
    ):
        """從Container進入子物件。"""

        child = self.objects[
            child_id
        ]

        child_type = child[
            "type"
        ]

        self.push_current()

        self.current_object_id = (
            child_id
        )

        if child_type == "searchable":

            self.mode = "searchable"

            self.result = {
                "name": child[
                    "name"
                ],

                "description": child[
                    "description"
                ],

                "search_prompt": child[
                    "search_prompt"
                ]
            }

        elif child_type == "inspectable":

            from managers.interaction_manager import (
                inspect_object
            )

            self.mode = (
                "inspectable"
            )

            self.result = (
                inspect_object(
                    self.game,
                    child_id,
                    self.objects
                )
            )

        elif child_type == "item":

            self.mode = "item"

            self.result = {
                "object_id": child_id,  # 保留子道具編號供圖片查詢
                "name": child[
                    "name"
                ],

                "description": child[
                    "description"
                ]
            }


    # ========================================================
    # Search
    # ========================================================

    def confirm_search(self):
        """正式執行Searchable搜尋。"""

        from managers.interaction_manager import (
            search_object
        )

        result = search_object(
            self.game,
            self.current_object_id,
            self.objects
        )

        self.result = result

        if (
            result["status"]
            == "item_found"
        ):

            self.mode = (
                "item_notification"
            )

            self.notification = (
                result
            )

        else:

            self.mode = (
                "message"
            )


    # ========================================================
    # Rift
    # ========================================================

    def confirm_rift(self):
        """玩家確認後正式切換空間。"""

        from managers.interaction_manager import (
            enter_rift
        )

        result = enter_rift(
            self.game,
            self.current_object_id,
            self.objects,
            self.levels
        )

        self.result = result

        if (
            result["status"]
            == "space_changed"
        ):

            self.close()


    # ========================================================
    # Photo
    # ========================================================

    def open_photo(
        self,
        photo_id,
        mode="inventory"
    ):
        """開啟照片檢視模式。"""

        self.photo_id = photo_id

        self.photo_mode = mode

        self.photo_side = "front"

        self.mode = "photo"


    def view_photo_front(self):
        """切換照片正面。"""

        self.photo_side = "front"


    def view_photo_back(self):
        """切換照片背面並處理Story事件。"""

        from managers.interaction_manager import (
            view_photo_back
        )

        self.photo_side = "back"

        result = view_photo_back(
            self.game,
            self.photo_id,
            self.objects,
            self.photo_mode
        )

        self.result = result

        return result


    # ========================================================
    # Door
    # ========================================================

    def confirm_door(self):
        """確認進入出口門。"""

        from managers.interaction_manager import (
            enter_door
        )

        result = enter_door(
            self.game,
            self.current_object_id,
            self.objects
        )

        self.result = result

        return result


    # ========================================================
    # Drawing Helpers
    # ========================================================

    def draw_modal_base(
        self,
        screen,
        width=460,
        height=300,
        *,
        show_panel=True
    ):
        """繪製互動Popup共同底板。"""

        screen_width, screen_height = (
            screen.get_size()
        )

        overlay = pygame.Surface(
            (
                screen_width,
                screen_height
            ),
            pygame.SRCALPHA
        )

        overlay.fill(
            (0, 0, 0, 150)
        )

        screen.blit(
            overlay,
            (0, 0)
        )

        width = min(
            width,
            screen_width - 40
        )

        height = min(
            height,
            screen_height - 40
        )

        rect = pygame.Rect(
            (
                screen_width - width
            ) // 2,

            (
                screen_height - height
            ) // 2,

            width,
            height
        )

        if show_panel:
            pygame.draw.rect(screen, (16, 24, 28), rect.inflate(-16, -16), border_radius=8)
            if not self.game_ui.draw_console_frame(
                screen,
                rect,
                asset_path="assets/素材庫/UI/UI框/控制台框.png",
                corner_ratio=0.22,
                draw_center=False,
                max_border=22,
            ):
                pygame.draw.rect(screen, (42, 44, 56), rect, border_radius=12)
                pygame.draw.rect(screen, (220, 220, 230), rect, width=2, border_radius=12)

        return rect


    def draw_multiline_text(
        self,
        screen,
        text,
        x,
        y,
        width,
        font=None,
        color=(235, 235, 240)
    ):
        """繪製自動換行文字。"""

        if font is None:

            font = (
                self.game_ui.font_ui
            )

        lines = wrap_text(
            text,
            font,
            width
        )

        line_y = y

        for line in lines:

            surface = font.render(
                line,
                True,
                color
            )

            screen.blit(
                surface,
                (
                    x,
                    line_y
                )
            )

            line_y += (
                font.get_linesize()
                + 3
            )

        return line_y


    # ========================================================
    # Draw
    # ========================================================

    def draw(
        self,
        screen,
        mouse_pos
    ):
        """依照目前Interaction mode繪製UI。"""

        if not self.is_open():

            return {}

        if self.mode == "basketball":
            from ui.basketball_ui import draw_basketball
            return draw_basketball(self, screen, mouse_pos)
        if self.mode == "sixty_seven":
            from ui.sixty_seven_ui import draw_race
            return draw_race(self, screen, mouse_pos)
        if self.mode == "echo_station":
            return draw_station(self, screen, mouse_pos)

        handlers = {
            "water_filter": self.draw_water_filter,
            "container": self.draw_container,
            "searchable": self.draw_searchable,
            "inspectable": self.draw_inspectable,
            "chapter_mechanism": self.draw_chapter_mechanism,
            "flower": self.draw_chapter_mechanism,
            "flower_confirm": self.draw_chapter_mechanism,
            "story_evidence": self.draw_story_evidence,
            "rift": self.draw_rift,
            "password": self.draw_password,
            "dial_password": self.draw_dial_password,
            "sequence": self.draw_sequence,
            "exit_confirmation": self.draw_exit_confirmation,
            "diary_drag": self.draw_diary_drag,
            "diary_exit_confirmation": self.draw_diary_exit_confirmation,
            "circuit": self.draw_circuit,
            "circuit_exit_confirmation": self.draw_circuit_exit_confirmation,
            "diary_reader": self.draw_diary_reader,
            "anchor_fragments": self.draw_anchor_fragments,
            "multi_input": self.draw_multi_input,
            "photo": self.draw_photo,
            "door": self.draw_door,
            "item": self.draw_item,
            "item_notification": self.draw_item_notification,
            "readable": self.draw_readable,
            "message": self.draw_message
        }

        handler = handlers.get(
            self.mode
        )

        if handler is None:

            return {}

        return handler(
            screen,
            mouse_pos
        )


    # ========================================================
    # Container UI
    # ========================================================

    def draw_water_filter(self, screen, mouse_pos):
        obj = self.objects["d_seawater_filter"]
        ui = self.game_ui
        scale = screen.get_width() / 800
        modal = self.draw_modal_base(screen, round(620 * scale), round(420 * scale))

        def rect(x, y, w, h):
            return ui.scale_rect(screen, dict(x=x, y=y, width=w, height=h)).move(modal.topleft)

        ui.draw_asset(screen, obj["ui_asset"], rect(250, 30, 120, 132))
        font = ui.story_dialogue_box.font
        for y, text, size, color in (
            (185, obj["name"], 28, (255, 221, 145)),
            (227, obj["description"].split("。")[0] + "。", 20, (235, 241, 240)),
            (257, obj["description"].split("。", 1)[1], 20, (235, 241, 240)),
            (304, obj["warning"], 20, (255, 174, 128)),
        ):
            label = font(round(size * scale)).render(text, True, color)
            if label.get_width() > modal.width - 46:
                label = ui.scale_image_to_fit(label, pygame.Rect(0, 0, modal.width-46, 28))
            screen.blit(label, label.get_rect(center=(modal.centerx, modal.y + round(y * scale))))
        buttons = {"back": rect(110, 341, 180, 46), "activate": rect(330, 341, 180, 46)}
        for key, title in (("back", "放回去"), ("activate", "啟動過濾器")):
            ui.draw_button(screen, title, buttons[key], buttons[key].collidepoint(mouse_pos))
        return buttons

    def draw_container(
        self,
        screen,
        mouse_pos
    ):
        """繪製Container Popup。"""

        modal = self.draw_modal_base(screen, show_panel=self.current_object_id != "t7_letter")

        title = self.game_ui.font_large.render(
            self.result["name"],
            True,
            (255, 220, 140)
        )

        screen.blit(
            title,
            (
                modal.x + 25,
                modal.y + 20
            )
        )

        y = self.draw_multiline_text(
            screen,
            self.result[
                "description"
            ],
            modal.x + 25,
            modal.y + 65,
            modal.width - 50
        )

        buttons = {}

        for (
            index,
            child
        ) in enumerate(
            self.result[
                "contents"
            ]
        ):

            rect = pygame.Rect(
                modal.x + 40,
                y + 20
                + index * 48,
                modal.width - 80,
                38
            )

            self.game_ui.draw_button(
                screen,
                child["name"],
                rect,
                rect.collidepoint(
                    mouse_pos
                )
            )

            # 容器內道具共用相同圖片入口
            self.game_ui.draw_item_asset(
                screen, child["object_id"],
                pygame.Rect(rect.x + 4, rect.y + 2, 34, 34), padding=2
            )

            buttons[
                child["object_id"]
            ] = rect

        buttons["close"] = pygame.Rect(
            modal.right - 45,
            modal.y + 12,
            30,
            30
        )

        self.game_ui.draw_button(
            screen,
            "X",
            buttons["close"],
            buttons["close"].collidepoint(
                mouse_pos
            ),
            bg_color=(110, 60, 60)
        )

        return buttons


    # ========================================================
    # Searchable
    # ========================================================

    def draw_searchable(
        self,
        screen,
        mouse_pos
    ):
        """繪製Searchable確認Popup。"""

        modal = self.draw_modal_base(
            screen
        )

        title = self.game_ui.font_large.render(
            self.result["name"],
            True,
            (255, 220, 140)
        )

        screen.blit(
            title,
            (
                modal.x + 25,
                modal.y + 20
            )
        )

        self.draw_multiline_text(
            screen,
            self.result[
                "search_prompt"
            ],
            modal.x + 25,
            modal.y + 80,
            modal.width - 50
        )

        yes_rect = pygame.Rect(
            modal.centerx - 130,
            modal.bottom - 70,
            110,
            40
        )

        no_rect = pygame.Rect(
            modal.centerx + 20,
            modal.bottom - 70,
            110,
            40
        )

        self.game_ui.draw_button(
            screen,
            "是",
            yes_rect,
            yes_rect.collidepoint(
                mouse_pos
            )
        )

        self.game_ui.draw_button(
            screen,
            "否",
            no_rect,
            no_rect.collidepoint(
                mouse_pos
            )
        )

        return {
            "yes": yes_rect,
            "no": no_rect
        }


    # ========================================================
    # Inspectable
    # ========================================================

    def open_story_evidence(self, item_id):
        self.mode = "story_evidence"
        self.current_object_id = item_id
        self.photo_side = "front"

    def draw_story_evidence(self, screen, mouse_pos):
        item = self.current_object_id
        palm = item == "palm_evidence"
        owned = self.game.has_event(item) if palm else self.game.has_item(item)
        root = "assets/素材庫/第三章/UI/"
        modal = self.draw_modal_base(screen, width=540, height=350, show_panel=palm)
        if not owned:
            self.draw_multiline_text(screen, "缺少必要證據，請讀取備有該道具的進度。",
                                     modal.x + 25, modal.y + 30, modal.width - 50)
            return {}

        if palm:
            self.game_ui.draw_asset(screen, "assets/素材庫/第四章/物件/掌心的7.png", pygame.Rect(modal.x + 25, modal.y + 80, 110, 110))
            self.draw_multiline_text(screen, "汗水暈開了其餘墨跡。只有七還看得清楚。",
                                     modal.x + 150, modal.y + 80, modal.width - 175)
        else:
            asset_key = "ui_asset" if self.photo_side == "front" else "ui_back_asset"
            self.game_ui.draw_item_asset(screen, item, modal.inflate(-48, -86).move(0, -24), asset_key=asset_key)
        area = pygame.Rect(modal.x + 25 if palm else modal.right - 195, modal.bottom - 64, 170, 48)
        label = "給他看掌心" if palm else "給他看照片"
        if palm:
            path = root + f"獨立元件/chapter-evidence_{label}.png"
            art = self.game_ui.load_image(path)
            if art is not None:
                present = self.game_ui.get_fitted_image_rect(art, area)
                if get_language() == "en":
                    self.game_ui.draw_button(screen, label, present, present.collidepoint(mouse_pos))
                else:
                    self.game_ui.draw_asset(screen, path, present)
            else:
                present = area
                self.game_ui.draw_button(screen, label, present, present.collidepoint(mouse_pos))
        else:
            present = area
            self.game_ui.draw_button(screen, label, present, present.collidepoint(mouse_pos))
        buttons = {"present": present}
        if not palm:
            flip = pygame.Rect(modal.x + 25, present.y, 115, present.height)
            self.game_ui.draw_button(screen, "翻面", flip, flip.collidepoint(mouse_pos))
            buttons["flip"] = flip
        return buttons

    def open_chapter_mechanism(self, object_id):
        self.current_object_id = object_id
        self.mode = "chapter_mechanism"
        text, action, full_panel = self.game.chapter3_mechanisms.view(self.game, object_id)
        self.result = {"name": self.objects[object_id]["name"], "description": text,
                       "action": action, "full_panel": full_panel}

    def draw_layered_object_content(self, screen, modal, title, description, *, icon_path=None, icon_crop=None, photo_back=False):
        """分別繪製標題、物件圖與文字。"""
        heading = self.game_ui.font_large.render(title, True, (255, 220, 140))
        screen.blit(heading, (modal.x + 25, modal.y + 20))
        preview = pygame.Rect(modal.x + 25, modal.y + 70, 110, 110)
        if photo_back:
            draw_photo_back(self.game_ui, screen, preview, dents=True)
        elif icon_path and icon_crop:
            image = self.game_ui.load_image(icon_path)
            if image is not None:
                crop = pygame.Rect(icon_crop).clip(image.get_rect())
                if crop.width and crop.height:
                    part = image.subsurface(crop)
                    fitted = self.game_ui.scale_image_to_fit(part, preview)
                    screen.blit(fitted, fitted.get_rect(center=preview.center))
        elif icon_path:
            self.game_ui.draw_asset(screen, icon_path, preview)
        else:
            pygame.draw.rect(screen, (70, 91, 99), preview, width=1, border_radius=4)
        self.draw_multiline_text(screen, description, modal.x + 150, modal.y + 75, modal.width - 175)

    def interaction_icon(self, object_id):
        """Read the object image configured in data/objects.json."""
        obj = self.objects.get(object_id, {})
        if "ui_asset" in obj:
            return obj["ui_asset"] or None, obj.get("ui_asset_crop")
        if obj.get("panel_asset"):
            return obj["panel_asset"], (130, 193, 157, 156)
        return None, None

    def draw_layered_object_panel(self, screen, mouse_pos):
        modal = self.draw_modal_base(screen, width=590, height=330)
        icon, crop = self.interaction_icon(self.current_object_id)
        flower_icon = self.result.get("flower_icon")
        if flower_icon:
            icon, crop = flower_icon, None
        self.draw_layered_object_content(screen, modal, self.result["name"], self.result["description"],
                                         icon_path=icon, icon_crop=crop)
        if flower_icon and self.current_object_id == "t7_pot" and self.game.flower_reward_ready():
            preview = pygame.Rect(modal.x + 25, modal.y + 70, 110, 110)
            gem = pygame.Rect(0, 0, 32, 32)
            gem.center = preview.centerx, preview.y + 42
            self.game_ui.draw_asset(screen, self.objects["future_fragment"]["ui_asset"], gem)
        buttons = {}
        if self.mode == "rift":
            available = self.result["status"] == "rift_available"
            actions = (("cancel", "返回"), ("enter", enter_target_label(self.result["target_name"]) if available else "無法進入"))
        elif self.mode in ("chapter_mechanism", "flower", "flower_confirm") and self.result.get("action"):
            available = True
            actions = (("back", "返回"), ("operate", self.result["action"]))
        else:
            available = True
            actions = (("back", "返回"),)
        for index, (key, label) in enumerate(actions):
            area = pygame.Rect(0, modal.bottom - 60, 150, 38)
            area.right = modal.right - 25 - (len(actions) - 1 - index) * 165
            self.game_ui.draw_button(screen, label, area, area.collidepoint(mouse_pos),
                                     enabled=available if key == "enter" else True)
            buttons[key] = area
        return buttons

    def draw_chapter_mechanism(self, screen, mouse_pos):
        return self.draw_layered_object_panel(screen, mouse_pos)

    def draw_object_panel_asset(self, screen, mouse_pos):
        obj = self.objects.get(self.current_object_id, {})
        if not obj.get("panel_asset"):
            return None
        return self.draw_layered_object_panel(screen, mouse_pos)

    def draw_inspectable(
        self,
        screen,
        mouse_pos
    ):
        """繪製一般調查Popup。"""
        obj = self.objects.get(self.current_object_id, {})
        if obj.get("inspection_layout") == "image":
            asset = obj["ui_asset"]
            image = self.game_ui.load_image(asset)
            width, height = screen.get_size()
            modal = self.draw_modal_base(screen, width, height, show_panel=False)
            button_height = self.game_ui.scale_y(screen, 42)
            gap = self.game_ui.scale_y(screen, 16)
            # 預留按鈕高度後等比放大原圖
            area = pygame.Rect(modal.x, modal.y, modal.width, modal.height - button_height - gap)
            picture = self.game_ui.get_fitted_image_rect(image, area) if image is not None else area
            self.game_ui.draw_asset(screen, asset, picture)
            back = pygame.Rect(0, picture.bottom + gap, self.game_ui.scale_x(screen, 140), button_height)
            back.centerx = modal.centerx
            drawn = self.game_ui.draw_button(screen, "返回", back, back.collidepoint(mouse_pos))
            return {"back": drawn or back}

        buttons = self.draw_object_panel_asset(screen, mouse_pos)
        if buttons is not None:
            return buttons

        modal = self.draw_modal_base(
            screen
        )

        title = self.game_ui.font_large.render(
            self.result["name"],
            True,
            (255, 220, 140)
        )

        screen.blit(
            title,
            (
                modal.x + 25,
                modal.y + 20
            )
        )

        # 實驗室調查沿用視窗並顯示道具圖
        art = obj.get("ui_asset") if obj.get("space") == "C4_LAB" else None
        preview = pygame.Rect(modal.x + 25, modal.y + 72, 105, 105)
        inset = 120 if art and self.game_ui.draw_asset(screen, art, preview) else 0
        self.draw_multiline_text(
            screen,
            self.result[
                "description"
            ],
            modal.x + 25 + inset,
            modal.y + 75,
            modal.width - 50 - inset
        )

        back_rect = pygame.Rect(
            modal.centerx - 60,
            modal.bottom - 65,
            120,
            38
        )

        self.game_ui.draw_button(
            screen,
            "返回",
            back_rect,
            back_rect.collidepoint(
                mouse_pos
            )
        )

        return {
            "back": back_rect
        }


    # ========================================================
    # Rift
    # ========================================================

    def draw_rift(
        self,
        screen,
        mouse_pos
    ):
        """繪製Rift確認Popup。"""
        if "ui_asset" in self.objects.get(self.current_object_id, {}):
            return self.draw_layered_object_panel(screen, mouse_pos)

        buttons = self.draw_object_panel_asset(screen, mouse_pos)
        if buttons is not None:
            return buttons

        modal = self.draw_modal_base(
            screen
        )

        title = self.game_ui.font_large.render(
            self.result[
                "name"
            ],
            True,
            (180, 210, 255)
        )

        screen.blit(
            title,
            (
                modal.x + 25,
                modal.y + 20
            )
        )

        self.draw_multiline_text(
            screen,
            self.result[
                "description"
            ],
            modal.x + 25,
            modal.y + 70,
            modal.width - 50
        )

        enter_rect = pygame.Rect(
            modal.centerx - 150,
            modal.bottom - 70,
            135,
            40
        )

        cancel_rect = pygame.Rect(
            modal.centerx + 15,
            modal.bottom - 70,
            135,
            40
        )

        if (
            self.result[
                "status"
            ]
            == "rift_available"
        ):

            enter_text = enter_target_label(self.result["target_name"])

        else:

            enter_text = "無法進入"

        self.game_ui.draw_button(
            screen,
            enter_text,
            enter_rect,
            enter_rect.collidepoint(
                mouse_pos
            ),
            enabled=(
                self.result[
                    "status"
                ]
                == "rift_available"
            )
        )

        self.game_ui.draw_button(
            screen,
            "取消",
            cancel_rect,
            cancel_rect.collidepoint(
                mouse_pos
            )
        )

        return {
            "enter": enter_rect,
            "cancel": cancel_rect
        }


    # ========================================================
    # Password
    # ========================================================

    def draw_sequence(self, screen, mouse_pos):
        """依控制器目前順序繪製日記頁卡片。"""

        modal = self.draw_modal_base(screen, width=700, height=500)
        title = self.game_ui.font_large.render("陪伴日記", True, (255, 220, 140))
        screen.blit(title, title.get_rect(center=(modal.centerx, modal.y + 35)))
        page_ids = self.puzzle_controller.puzzle.get("answer", [])
        selected = self.puzzle_controller.sequence_input
        buttons = {}
        card_width = (modal.width - 80) // max(1, len(page_ids))

        for index, item_id in enumerate(page_ids):
            rect = pygame.Rect(modal.x + 40 + index * card_width, modal.y + 85,
                               card_width - 15, 145)
            label = self.objects.get(item_id, {}).get("name", item_id)
            self.game_ui.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))
            image_rect = rect.inflate(-12, -36)
            if self.objects.get(item_id, {}).get("ui_asset"):
                pygame.draw.rect(screen, (55, 58, 72), rect, border_radius=6)
                self.game_ui.draw_item_asset(screen, item_id, image_rect)
                text = self.game_ui.font_small.render(label, True, (240, 240, 245))
                screen.blit(text, text.get_rect(center=(rect.centerx, rect.bottom - 14)))
            if item_id in selected:
                pygame.draw.rect(screen, (255, 220, 140), rect, 3, border_radius=6)
            buttons["page:" + item_id] = rect

        order = [self.objects.get(item, {}).get("name", item) for item in selected]
        order_text = translate("目前順序：") + " → ".join(
            f"{index + 1}. {translate(name)}" for index, name in enumerate(order)
        )
        self.draw_multiline_text(screen, order_text, modal.x + 35, modal.y + 250,
                                 modal.width - 70)
        message = (self.result or {}).get("message", "")
        self.draw_multiline_text(screen, message, modal.x + 35, modal.y + 320,
                                 modal.width - 70, font=self.game_ui.font_small)
        for index, (key, label) in enumerate((("clear", "清除"), ("submit", "確認"),
                                               ("back", "返回"))):
            rect = pygame.Rect(modal.x + 35 + index * (modal.width - 70) // 3,
                               modal.bottom - 60, (modal.width - 100) // 3, 36)
            self.game_ui.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))
            buttons[key] = rect
        return buttons


    def draw_u_groove(self, screen, rect, label, filled=False):
        """沿用原型上方開口與三面槽牆造型。"""

        wall_x = max(1, self.game_ui.scale_x(screen, 25))
        wall_y = max(1, self.game_ui.scale_y(screen, 25))
        fill = (100, 105, 115) if filled else (78, 81, 94)
        border = (180, 185, 198)
        # 三面牆直接畫成凹形，保留透明的上方開口
        points = [(rect.left, rect.top), (rect.left + wall_x, rect.top),
                  (rect.left + wall_x, rect.bottom - wall_y),
                  (rect.right - wall_x, rect.bottom - wall_y),
                  (rect.right - wall_x, rect.top), (rect.right, rect.top),
                  (rect.right, rect.bottom), (rect.left, rect.bottom)]
        pygame.draw.polygon(screen, fill, points)
        pygame.draw.polygon(screen, border, points, width=2)
        text = self.game_ui.font_ui.render(label, True, (205, 210, 220))
        screen.blit(text, text.get_rect(center=(rect.centerx,
                    rect.bottom + self.game_ui.scale_y(screen, 25))))


    def draw_chapter2_terminal_art(self, screen, *, full=False):
        """Draw the corridor terminal and return its image bounds."""
        asset = self.objects.get("ch2_terminal", {}).get("terminal_ui_asset")
        image = self.game_ui.load_image(asset) if asset else None
        if image is None:
            return None
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((20, 20, 25, 210))
        screen.blit(overlay, (0, 0))
        area = screen.get_rect().inflate(-16, -16)
        origin_bounds = self.game_ui.get_fitted_image_rect(image, area)
        if full:
            self._terminal_art_origin_bounds = origin_bounds
            self.game_ui.draw_asset(screen, asset, origin_bounds)
            return origin_bounds
        bounds = origin_bounds.move(0, -max(1, round(screen.get_height() * 0.04)))
        bounds.top = max(6, bounds.top)
        self._terminal_art_origin_bounds = origin_bounds
        cache_key = (asset, bounds.size)
        if getattr(self, "_terminal_art_key", None) != cache_key:
            self._terminal_art_image = pygame.transform.smoothscale(image, bounds.size)
            self._terminal_art_key = cache_key
        footer_height = min(self.game_ui.scale_y(screen, 138), screen.get_height() // 3)
        footer_top = screen.get_height() - footer_height - self.game_ui.scale_y(screen, 8)
        visible_bottom = max(bounds.top + 1, footer_top - self.game_ui.scale_y(screen, 6))
        old_clip = screen.get_clip()
        art_clip = pygame.Rect(bounds.left, bounds.top, bounds.width, visible_bottom - bounds.top)
        screen.set_clip(old_clip.clip(art_clip))
        screen.blit(self._terminal_art_image, bounds)
        screen.set_clip(old_clip)
        return bounds

    @staticmethod
    def terminal_art_rect(bounds, x, y, width, height):
        """Map coordinates on the 1536 by 1024 terminal artwork to the screen."""
        return pygame.Rect(bounds.x + round(x * bounds.width / 1536),
                           bounds.y + round(y * bounds.height / 1024),
                           max(1, round(width * bounds.width / 1536)),
                           max(1, round(height * bounds.height / 1024)))

    def draw_terminal_footer(self, screen, bounds):
        height = min(self.game_ui.scale_y(screen, 138), screen.get_height() // 3)
        footer = pygame.Rect(bounds.x, screen.get_height() - height - self.game_ui.scale_y(screen, 8),
                             bounds.width, height)
        self.game_ui.draw_console_frame(
            screen, footer, asset_path="assets/素材庫/UI/UI框/控制台框.png",
            corner_ratio=0.22, draw_center=False, max_border=22
        )
        return footer

    def draw_terminal_fragments(self, screen, mouse_pos, bounds):
        layout = self.game_ui.ui_layout["puzzle_layouts"]["anchor_fragment_slots"]
        slots = self.puzzle_controller.anchor_slots
        completed = self.game.anchor_verification_complete()
        buttons = {}
        for index, (slot_id, data) in enumerate(layout["slots"].items()):
            rect = self.terminal_art_rect(bounds, (204, 646, 1086)[index], 364, 246, 244)
            label = self.game_ui.font_ui.render(data["label"], True, (168, 246, 218))
            screen.blit(label, label.get_rect(midtop=(rect.centerx, rect.top + 3)))
            item = slots.get(slot_id)
            if item:
                icon = rect.inflate(-rect.width // 3, -rect.height // 3)
                icon.top += 8
                self.game_ui.draw_item_asset(screen, item, icon)
            if not completed and not item:
                buttons["slot:" + slot_id] = rect

        footer = self.draw_terminal_footer(screen, bounds)
        loose_items = ("past_fragment", "present_fragment", "future_fragment")
        for index, item in enumerate(loose_items):
            if completed or not self.game.has_item(item) or item in slots.values():
                continue
            width = min(self.game_ui.scale_x(screen, 150), footer.width // 4)
            height = max(1, footer.height - self.game_ui.scale_y(screen, 38))
            rect = pygame.Rect(0, footer.top + self.game_ui.scale_y(screen, 8), width, height)
            rect.centerx = footer.left + round(footer.width * (index + 1) / 4)
            position = self.puzzle_controller.anchor_fragment_positions.get(item)
            if position is not None:
                rect.topleft = position
            if not self.game_ui.draw_item_asset(screen, item, rect):
                self.game_ui.draw_button(screen, self.objects[item]["name"], rect,
                                         rect.collidepoint(mouse_pos))
            buttons["fragment:" + item] = rect

        close = self.terminal_art_rect(bounds, 1265, 65, 180, 60)
        self.game_ui.draw_button(screen, "返回" if completed else "關閉",
                                 close, close.collidepoint(mouse_pos))
        buttons["close"] = close
        message = (self.result or {}).get("message", "")
        if completed:
            message = "錨點驗證通過。"
            if self.game.has_event("space_d_unlocked"):
                message += " D 空間已解鎖。"
        if message:
            area = pygame.Rect(footer.left + self.game_ui.scale_x(screen, 18),
                               footer.bottom - self.game_ui.scale_y(screen, 26),
                               footer.width - self.game_ui.scale_x(screen, 36),
                               self.game_ui.scale_y(screen, 20))
            self.draw_multiline_text(screen, message, area.x, area.y, area.width,
                                     font=self.game_ui.font_small)
        return buttons

    def draw_terminal_age_fields(self, screen, mouse_pos, bounds):
        layout = self.game_ui.ui_layout["puzzle_layouts"]["anchor_age_verification"]
        buttons = {}
        for index, (field_id, data) in enumerate(layout["fields"].items()):
            panel = self.terminal_art_rect(bounds, (204, 646, 1086)[index], 364, 246, 244)
            label = self.game_ui.font_ui.render(data["label"], True, (168, 246, 218))
            screen.blit(label, label.get_rect(midtop=(panel.centerx, panel.top + 3)))
            rect = panel.inflate(-max(2, panel.width // 5), -max(2, panel.height // 3))
            rect.centery += panel.height // 8
            active = self.puzzle_controller.active_field_id == field_id
            pygame.draw.rect(screen, (168, 246, 218) if active else (85, 125, 120), rect, 2, border_radius=4)
            value = self.game_ui.font_large.render(self.puzzle_controller.multi_input.get(field_id, ""), True, (245, 245, 245))
            screen.blit(value, value.get_rect(center=rect.center))
            buttons["field:" + field_id] = panel
        for digit in range(10):
            rect = self.terminal_art_rect(bounds, 220 + digit * 110, 708, 95, 65)
            self.game_ui.draw_button(screen, str(digit), rect, rect.collidepoint(mouse_pos))
            buttons[str(digit)] = rect
        for index, (key, label) in enumerate((("clear", "清除此欄"), ("submit", layout["submit"]["label"]), ("back", "返回"))):
            rect = self.terminal_art_rect(bounds, 260 + index * 350, 802, 260, 65)
            self.game_ui.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))
            buttons[key] = rect
        area = pygame.Rect(bounds.left + self.game_ui.scale_x(screen, 18),
                           bounds.bottom - self.game_ui.scale_y(screen, 42),
                           bounds.width - self.game_ui.scale_x(screen, 36),
                           self.game_ui.scale_y(screen, 20))
        self.draw_multiline_text(screen, (self.result or {}).get("message", ""),
                                 area.x, area.y, area.width, font=self.game_ui.font_small)
        return buttons

    def draw_anchor_fragments(self, screen, mouse_pos):
        """繪製持續保存狀態的三枚錨點凹槽。"""

        bounds = self.draw_chapter2_terminal_art(screen)
        if bounds is not None:
            return self.draw_terminal_fragments(screen, mouse_pos, bounds)

        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((20, 20, 25, 210))
        screen.blit(overlay, (0, 0))
        layout = self.game_ui.ui_layout["puzzle_layouts"]["anchor_fragment_slots"]
        title = self.game_ui.font_large.render(layout["title"], True, (255, 220, 140))
        screen.blit(title, title.get_rect(center=(screen.get_width() // 2,
                    self.game_ui.scale_y(screen, 55))))
        buttons = {}
        slots = self.puzzle_controller.anchor_slots
        completed = self.game.anchor_verification_complete()  # 完成畫面以唯讀方式展示碎片
        for slot_id, data in layout["slots"].items():
            rect = self.game_ui.scale_rect(screen, data)
            item_id = slots.get(slot_id)
            self.draw_u_groove(screen, rect, data["label"], filled=item_id is not None)
            if item_id:
                icon = rect.inflate(-self.game_ui.scale_x(screen, 60),
                                    -self.game_ui.scale_y(screen, 70))
                if not self.game_ui.draw_item_asset(screen, item_id, icon):
                    self.draw_multiline_text(screen, self.objects[item_id]["name"],
                                             icon.x, icon.centery, icon.width,
                                             font=self.game_ui.font_small)
            if not completed and not item_id:
                buttons["slot:" + slot_id] = rect

        for index, item_id in enumerate(("past_fragment", "present_fragment", "future_fragment")):
            if completed or not self.game.has_item(item_id) or item_id in slots.values():
                continue
            rect = self.game_ui.scale_rect(screen, {
                "x": 90 + index * 220, "y": 500, "width": 180, "height": 48
            })
            position = self.puzzle_controller.anchor_fragment_positions.get(item_id)
            if position is not None:
                rect.topleft = position  # 拖曳碎片依滑鼠位置即時繪製
            pygame.draw.rect(screen, (65, 68, 85), rect, border_radius=5)
            if not self.game_ui.draw_item_asset(screen, item_id, rect):
                self.game_ui.draw_button(screen, self.objects[item_id]["name"], rect,
                                         rect.collidepoint(mouse_pos))
            buttons["fragment:" + item_id] = rect

        close = self.game_ui.scale_rect(screen, {
            "x": 700, "y": 20, "width": 80, "height": 36
        })
        self.game_ui.draw_button(screen, "返回" if completed else "關閉", close, close.collidepoint(mouse_pos))
        buttons["close"] = close
        message = (self.result or {}).get("message", "")
        if completed:
            message = "錨點驗證通過。"
            if self.game.has_event("space_d_unlocked"):
                message += " D 空間已解鎖。"
        self.draw_multiline_text(screen, message,
                                 self.game_ui.scale_x(screen, 100),
                                 self.game_ui.scale_y(screen, 565),
                                 self.game_ui.scale_x(screen, 600),
                                 font=self.game_ui.font_small)
        return buttons


    def draw_white_wall(self, screen):
        """由剩餘次數與版面設定推導白牆範圍。"""

        puzzle = "anchor_age_verification"
        if self.game.anchor_verification_complete():
            self.wall_transition = None
            return
        if self.game.current_space not in ("CH2_CORRIDOR", "T0", "T7", "T3"):
            return
        stage = self.puzzle_controller.puzzle_manager.get_failure_stage(puzzle)
        if self.puzzle_controller.current_puzzle_id != puzzle and stage == "far":
            self.wall_transition = None
            return
        config = self.game_ui.ui_layout["chapter2_effects"]["white_wall"]
        now = pygame.time.get_ticks()
        target = config["stages"].get(stage, 0)
        if self.wall_transition is None:
            # 讀檔後直接呈現既有遮蔽，首次開啟終端機才從零開始。
            initial = target if stage != "far" and puzzle in self.game.puzzle_attempts else 0
            self.wall_transition = (now, initial, target)
        start, initial, previous = self.wall_transition
        t = min(1, max(0, (now - start) / 300))
        ratio = initial + (previous - initial) * t * t * (3 - 2 * t)
        if previous != target:
            # 快速連續作答時從當下可見的位置接續。
            self.wall_transition = (now, ratio, target)
        height = round(screen.get_height() * ratio / 2)
        if height:
            wall = pygame.Surface((screen.get_width(), height), pygame.SRCALPHA)
            wall.fill((*config["color"], config["alpha"]))
            screen.blit(wall, (0, 0))
            screen.blit(wall, (0, screen.get_height() - height))

    def draw_multi_input(self, screen, mouse_pos):
        """分別顯示三個時間年齡及共用數字輸入。"""

        if (self.puzzle_controller.last_result or {}).get("status") == "final_failure_pending":
            # 白牆吞沒後先保留畫面等待玩家確認
            overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            overlay.fill((20, 20, 25, 80))
            screen.blit(overlay, (0, 0))
            message = self.puzzle_controller.last_result.get("message", "白牆吞沒了整條走廊。")
            self.draw_multiline_text(screen, message, self.game_ui.scale_x(screen, 100),
                                     self.game_ui.scale_y(screen, 240),
                                     self.game_ui.scale_x(screen, 600), color=(45, 45, 50))
            rect = self.game_ui.scale_rect(screen, {"x": 320, "y": 380, "width": 160, "height": 60})
            self.game_ui.draw_button(screen, "確定", rect, rect.collidepoint(mouse_pos))
            return {"ack_failure": rect}
        if self.puzzle_controller.current_puzzle_id == "anchor_age_verification":
            bounds = self.draw_chapter2_terminal_art(screen, full=True)
            if bounds is not None:
                buttons = self.draw_terminal_age_fields(screen, mouse_pos, bounds)
                return buttons

        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((20, 20, 25, 150))
        screen.blit(overlay, (0, 0))
        layout = self.game_ui.ui_layout["puzzle_layouts"]["anchor_age_verification"]
        title = self.game_ui.font_large.render(layout["title"], True, (255, 220, 140))
        screen.blit(title, title.get_rect(center=(screen.get_width() // 2,
                    self.game_ui.scale_y(screen, 100))))
        buttons = {}
        for field_id, data in layout["fields"].items():
            rect = self.game_ui.scale_rect(screen, data)
            label = self.game_ui.font_ui.render(data["label"], True, (235, 235, 240))
            screen.blit(label, label.get_rect(midbottom=(rect.centerx, rect.top - 8)))
            pygame.draw.rect(screen, (42, 44, 56), rect, border_radius=6)
            active = self.puzzle_controller.active_field_id == field_id
            pygame.draw.rect(screen, (255, 220, 140) if active else (160, 165, 180),
                             rect, 3 if active else 2, border_radius=6)
            text = self.game_ui.font_large.render(
                self.puzzle_controller.multi_input.get(field_id, ""), True, (245, 245, 245)
            )
            screen.blit(text, text.get_rect(center=rect.center))
            buttons["field:" + field_id] = rect

        for index in range(10):
            rect = self.game_ui.scale_rect(screen, {
                "x": 140 + index * 52, "y": 325, "width": 44, "height": 36
            })
            self.game_ui.draw_button(screen, str(index), rect, rect.collidepoint(mouse_pos))
            buttons[str(index)] = rect
        for key, label, data in (
            ("clear", "清除此欄", {"x": 80, "y": 380, "width": 160, "height": 60}),
            ("submit", layout["submit"]["label"], layout["submit"]),
            ("back", "返回", {"x": 560, "y": 380, "width": 160, "height": 60})
        ):
            rect = self.game_ui.scale_rect(screen, data)
            self.game_ui.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))
            buttons[key] = rect
        self.draw_multiline_text(screen, (self.result or {}).get("message", ""),
                                 self.game_ui.scale_x(screen, 100),
                                 self.game_ui.scale_y(screen, 465),
                                 self.game_ui.scale_x(screen, 600),
                                 font=self.game_ui.font_small)
        return buttons


    def draw_binary_lock(self, screen):
        """繪製 C 空間的鎖面與圖片按鍵。"""
        layout = self.game_ui.ui_layout["puzzle_layouts"]["chapter1_binary_lock"]
        modal = self.draw_modal_base(screen, width=520, height=480)
        lock = layout["lock_rect"]
        scale_x = modal.width / 520
        scale_y = modal.height / 480
        target = pygame.Rect(
            modal.x + round(lock["x"] * scale_x),
            modal.y + round(lock["y"] * scale_y),
            round(lock["width"] * scale_x),
            round(lock["height"] * scale_y),
        )
        title = self.game_ui.font_large.render(
            self.objects[self.current_object_id]["name"], True, (255, 220, 140)
        )
        screen.blit(title, title.get_rect(center=(modal.centerx, modal.y + round(30 * scale_y))))
        attempts = self.puzzle_controller.remaining_attempts
        if attempts is not None:
            label = self.game_ui.font_small.render(f"剩餘嘗試次數：{attempts}", True, (235, 190, 160))
            screen.blit(label, label.get_rect(center=(modal.centerx, modal.y + round(61 * scale_y))))

        buttons = {}
        asset = layout["asset"]
        if self.game_ui.draw_asset(screen, asset, target):
            image_rect = self.game_ui.get_fitted_image_rect(self.game_ui.load_image(asset), target)
            slots = layout["input_slots"]
            for index, digit in enumerate(self.puzzle_controller.input_text):
                text = self.game_ui.font_large.render(digit, True, (225, 255, 255))
                x_ratio = slots["first_x_ratio"] + index * slots["step_ratio"]
                center = (
                    image_rect.x + round(image_rect.width * x_ratio),
                    image_rect.y + round(image_rect.height * slots["y_ratio"]),
                )
                screen.blit(text, text.get_rect(center=center))
            for digit in ("1", "0"):
                data = layout["buttons"][digit]
                buttons[digit] = pygame.Rect(
                    image_rect.x + round(image_rect.width * data["x_ratio"]),
                    image_rect.y + round(image_rect.height * data["y_ratio"]),
                    round(image_rect.width * data["width_ratio"]),
                    round(image_rect.height * data["height_ratio"]),
                )
            if layout.get("debug_hitboxes", False):
                pygame.draw.rect(screen, (255, 80, 80), buttons["1"], width=2)
                pygame.draw.rect(screen, (80, 220, 120), buttons["0"], width=2)

        hint = self.game_ui.font_small.render("Esc 返回", True, (210, 210, 220))
        screen.blit(hint, hint.get_rect(center=(modal.centerx, modal.bottom - 25)))
        return buttons

    def dial_password_controls(self, screen):
        layout = self.game_ui.ui_layout["chapter2_password_locks"][self.puzzle_controller.current_puzzle_id]
        regions = {}
        for index, slot in enumerate(layout["digit_slots"]):
            rect = self.game_ui.scale_rect(screen, slot)
            half = rect.height // 2
            regions[index, 1] = pygame.Rect(rect.x, rect.y, rect.width, half)
            regions[index, -1] = pygame.Rect(rect.x, rect.y + half, rect.width, rect.height - half)
        return {
            "_dial_regions": regions,
            "confirm": self.game_ui.scale_rect(screen, layout["confirm_button"]),
            "back": self.game_ui.scale_rect(screen, layout["back_button"]),
        }

    def get_dial_digit_images(self, asset):
        if asset not in self.dial_digit_images:
            sheet = self.game_ui.load_image(asset)
            if sheet is None:
                return []
            sprites = self.game_ui.ui_layout["chapter2_password_digit_sprites"]
            reference_width, reference_height = sprites["reference_size"]
            scale_x = sheet.get_width() / reference_width
            scale_y = sheet.get_height() / reference_height
            digits = []
            for x, y, width, height in sprites["rects"]:
                left, top = round(x * scale_x), round(y * scale_y)
                right, bottom = round((x + width) * scale_x), round((y + height) * scale_y)
                digits.append(sheet.subsurface((left, top, right - left, bottom - top)))
            self.dial_digit_images[asset] = digits
        return self.dial_digit_images[asset]

    def draw_dial_password(self, screen, mouse_pos):
        layout = self.game_ui.ui_layout["chapter2_password_locks"][self.puzzle_controller.current_puzzle_id]
        self.draw_modal_base(screen, show_panel=False)
        lock = self.game_ui.load_image(layout["asset"])
        lock_rect = self.game_ui.scale_rect(screen, layout["lock_rect"])
        if lock is not None:
            screen.blit(pygame.transform.smoothscale(lock, lock_rect.size), lock_rect)

        buttons = self.dial_password_controls(screen)
        regions = buttons["_dial_regions"]
        for rect in regions.values():
            if rect.collidepoint(mouse_pos):
                highlight = pygame.Surface(rect.size, pygame.SRCALPHA)
                highlight.fill((255, 240, 200, 32))
                screen.blit(highlight, rect)

        sprites = self.get_dial_digit_images(layout["number_asset"])
        if sprites:
            for index, digit in enumerate(self.puzzle_controller.dial_digits):
                slot = regions[index, 1].union(regions[index, -1])
                sprite = sprites[digit]
                height = max(1, round(slot.height * 0.38))
                width = max(1, round(height * sprite.get_width() / sprite.get_height()))
                glyph = pygame.transform.smoothscale(sprite, (width, height))
                screen.blit(glyph, glyph.get_rect(center=slot.center))

        for key, label in (("confirm", "確認"), ("back", "返回")):
            rect = buttons[key]
            self.game_ui.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))
        position = self.game_ui.scale_rect(screen, layout["message_position"])
        message = (self.result or {}).get("message", "")
        attempts = self.puzzle_controller.remaining_attempts
        if not message and attempts is not None:
            message = f"剩餘嘗試次數：{attempts}"
        if message:
            self.draw_multiline_text(
                screen, message, position.x, position.y, position.width, font=self.game_ui.font_small
            )
        return buttons

    def draw_password(
        self,
        screen,
        mouse_pos
    ):
        """沿用密碼版面並讀取謎題控制器狀態。"""

        if self.puzzle_controller.current_puzzle_id == "chapter1_password":
            return self.draw_binary_lock(screen)

        modal = self.draw_modal_base(screen, width=520, height=500)

        title = self.game_ui.font_large.render(
            self.objects[self.current_object_id]["name"],
            True,
            (255, 220, 140)
        )

        screen.blit(
            title,
            title.get_rect(
                center=(
                    modal.centerx,
                    modal.y + 35
                )
            )
        )

        attempts = self.puzzle_controller.remaining_attempts

        if attempts is not None:  # 不限次數的謎題不顯示次數文字
            attempts_surface = self.game_ui.font_small.render(
                f"剩餘嘗試次數：{attempts}",
                True,
                (235, 190, 160)
            )

            screen.blit(
                attempts_surface,
                attempts_surface.get_rect(
                    center=(
                        modal.centerx,
                        modal.y + 70
                    )
                )
            )

        box_size = 48
        gap = 10

        puzzle = self.puzzle_controller.puzzle
        input_length = puzzle.get("length", 0)
        input_text = self.puzzle_controller.input_text
        total_width = input_length * box_size + max(0, input_length - 1) * gap

        start_x = (
            modal.centerx
            - total_width // 2
        )

        box_y = modal.y + 105

        for index in range(input_length):

            rect = pygame.Rect(
                start_x
                + index
                * (
                    box_size
                    + gap
                ),
                box_y,
                box_size,
                box_size
            )

            pygame.draw.rect(
                screen,
                (30, 32, 40),
                rect,
                border_radius=5
            )

            pygame.draw.rect(
                screen,
                (210, 210, 220),
                rect,
                width=2,
                border_radius=5
            )

            if (
                index
                < len(
                    input_text
                )
            ):

                digit = input_text[
                    index
                ]

                surface = self.game_ui.font_large.render(
                    digit,
                    True,
                    (245, 245, 245)
                )

                screen.blit(
                    surface,
                    surface.get_rect(
                        center=rect.center
                    )
                )

        buttons = {}

        keypad_y = modal.y + 190

        button_width = 65
        button_height = 42
        button_gap = 10

        digits = [
            "1", "2", "3",
            "4", "5", "6",
            "7", "8", "9"
        ]

        for index, digit in enumerate(
            digits
        ):

            row = index // 3
            col = index % 3

            rect = pygame.Rect(
                modal.centerx
                - (
                    button_width
                    * 3
                    + button_gap
                    * 2
                ) // 2
                + col
                * (
                    button_width
                    + button_gap
                ),

                keypad_y
                + row
                * (
                    button_height
                    + button_gap
                ),

                button_width,
                button_height
            )

            self.game_ui.draw_button(
                screen,
                digit,
                rect,
                rect.collidepoint(
                    mouse_pos
                )
            )

            buttons[
                digit
            ] = rect

        zero_rect = pygame.Rect(
            modal.centerx
            - button_width // 2,

            keypad_y
            + 3
            * (
                button_height
                + button_gap
            ),

            button_width,
            button_height
        )

        self.game_ui.draw_button(
            screen,
            "0",
            zero_rect,
            zero_rect.collidepoint(
                mouse_pos
            )
        )

        buttons["0"] = zero_rect

        clear_rect = pygame.Rect(
            modal.x + 45,
            modal.bottom - 65,
            100,
            38
        )

        submit_rect = pygame.Rect(
            modal.centerx - 50,
            modal.bottom - 65,
            100,
            38
        )

        back_rect = pygame.Rect(
            modal.right - 145,
            modal.bottom - 65,
            100,
            38
        )

        self.game_ui.draw_button(
            screen,
            "清除",
            clear_rect,
            clear_rect.collidepoint(
                mouse_pos
            )
        )

        self.game_ui.draw_button(
            screen,
            "確認",
            submit_rect,
            submit_rect.collidepoint(
                mouse_pos
            )
        )

        self.game_ui.draw_button(
            screen,
            "返回",
            back_rect,
            back_rect.collidepoint(
                mouse_pos
            )
        )

        buttons["clear"] = clear_rect
        buttons["submit"] = submit_rect
        buttons["back"] = back_rect

        if (
            self.puzzle_controller.last_result is not None
            and self.puzzle_controller.last_result.get(
                "message"
            )
        ):

            message = self.puzzle_controller.last_result[
                "message"
            ]

            surface = self.game_ui.font_small.render(
                message,
                True,
                (255, 170, 150)
            )

            screen.blit(
                surface,
                surface.get_rect(
                    center=(
                        modal.centerx,
                        modal.bottom - 100
                    )
                )
            )

        return buttons


    # ========================================================
    # Photo
    # ========================================================

    def draw_photo(
        self,
        screen,
        mouse_pos
    ):
        """繪製照片正反面。"""

        modal = self.draw_modal_base(
            screen,
            width=560,
            height=420
        )

        photo = self.objects[
            self.photo_id
        ]

        title = self.game_ui.font_large.render(
            photo.get(
                "name",
                "照片"
            ),
            True,
            (255, 220, 140)
        )

        screen.blit(
            title,
            title.get_rect(
                center=(
                    modal.centerx,
                    modal.y + 35
                )
            )
        )

        picture_rect = pygame.Rect(
            modal.centerx - 100,
            modal.y + 75,
            200,
            140
        )

        # 照片正反面沿用同一圖片繪製入口
        asset_key = "ui_asset" if self.photo_side == "front" else "ui_back_asset"
        picture_drawn = self.game_ui.draw_item_asset(
            screen,
            self.photo_id,
            picture_rect,
            asset_key=asset_key
        )

        if not picture_drawn:
            self.game_ui.draw_placeholder_rect(
                screen,
                picture_rect,
                (
                    "照片正面 Placeholder"
                    if self.photo_side
                    == "front"
                    else
                    "照片背面 Placeholder"
                ),
                color=(115, 105, 95)
            )

        if self.photo_side == "front":

            text = photo.get(
                "description",
                ""
            )

        else:

            text = photo.get(
                "back_text",
                ""
            )

        self.draw_multiline_text(
            screen,
            text,
            modal.x + 40,
            modal.y + 235,
            modal.width - 80
        )

        front_rect = pygame.Rect(
            modal.x + 50,
            modal.bottom - 65,
            130,
            38
        )

        back_rect = pygame.Rect(
            modal.centerx - 65,
            modal.bottom - 65,
            130,
            38
        )

        close_rect = pygame.Rect(
            modal.right - 180,
            modal.bottom - 65,
            130,
            38
        )

        self.game_ui.draw_button(
            screen,
            "查看正面",
            front_rect,
            front_rect.collidepoint(
                mouse_pos
            )
        )

        self.game_ui.draw_button(
            screen,
            "查看背面",
            back_rect,
            back_rect.collidepoint(
                mouse_pos
            )
        )

        # Story模式尚未看背面前禁止離開。
        allow_close = (
            self.photo_mode
            != "story"
            or self.photo_side
            == "back"
        )

        self.game_ui.draw_button(
            screen,
            "返回",
            close_rect,
            close_rect.collidepoint(
                mouse_pos
            ),
            enabled=allow_close
        )

        return {
            "front": front_rect,
            "back": back_rect,
            "close": close_rect,
            "allow_close": allow_close
        }


    # ========================================================
    # Door
    # ========================================================

    def draw_door(
        self,
        screen,
        mouse_pos
    ):
        """繪製出口門確認UI。"""

        modal = self.draw_modal_base(
            screen
        )

        title = self.game_ui.font_large.render(
            self.result[
                "name"
            ],
            True,
            (255, 220, 140)
        )

        screen.blit(
            title,
            (
                modal.x + 25,
                modal.y + 20
            )
        )

        self.draw_multiline_text(
            screen,
            self.result[
                "description"
            ],
            modal.x + 25,
            modal.y + 80,
            modal.width - 50
        )

        buttons = {}

        if (
            self.result[
                "status"
            ]
            == "door_available"
        ):

            enter_rect = pygame.Rect(
                modal.centerx - 130,
                modal.bottom - 70,
                110,
                40
            )

            cancel_rect = pygame.Rect(
                modal.centerx + 20,
                modal.bottom - 70,
                110,
                40
            )

            self.game_ui.draw_button(
                screen,
                "進入",
                enter_rect,
                enter_rect.collidepoint(
                    mouse_pos
                )
            )

            self.game_ui.draw_button(
                screen,
                "取消",
                cancel_rect,
                cancel_rect.collidepoint(
                    mouse_pos
                )
            )

            buttons["enter"] = (
                enter_rect
            )

            buttons["cancel"] = (
                cancel_rect
            )

        else:

            close_rect = pygame.Rect(
                modal.centerx - 60,
                modal.bottom - 70,
                120,
                40
            )

            self.game_ui.draw_button(
                screen,
                "返回",
                close_rect,
                close_rect.collidepoint(
                    mouse_pos
                )
            )

            buttons["close"] = (
                close_rect
            )

        return buttons


    # ========================================================
    # Item Popup
    # ========================================================

    def draw_item(
        self,
        screen,
        mouse_pos
    ):
        """繪製Hotbar物品詳細資料。"""

        width = min(460, screen.get_width() - 40)
        font = self.game_ui.font_ui
        description = self.result["description"]
        rows = wrap_text(description, font, width - 195)
        # Reserve the title area, a gap below the text and the button row.
        text_height = len(rows) * (font.get_linesize() + 3)
        height = max(300, 80 + text_height + 5 + 65)
        modal = self.draw_modal_base(screen, width=width, height=height)

        title = self.game_ui.font_large.render(
            self.result[
                "name"
            ],
            True,
            (255, 220, 140)
        )

        screen.blit(
            title,
            (
                modal.x + 25,
                modal.y + 20
            )
        )

        icon_rect = pygame.Rect(
            modal.x + 30,
            modal.y + 75,
            110,
            110
        )

        # 依道具編號繪圖並保留缺圖備援
        is_anomalous_photo = self.current_object_id == ZERO_PHOTO
        if is_anomalous_photo and self.result.get("photo_back"):
            draw_photo_back(self.game_ui, screen, icon_rect, dents=True)
        elif not self.game_ui.draw_item_asset(
            screen, self.result.get("object_id", self.current_object_id), icon_rect, game=self.game, detail=True
        ):
            self.game_ui.draw_placeholder_rect(
                screen,
                icon_rect,
                "Item Placeholder"
            )

        self.draw_multiline_text(
            screen,
            description,
            modal.x + 165,
            modal.y + 80,
            modal.width - 195
        )

        close_rect = pygame.Rect(
            modal.centerx - 60,
            modal.bottom - 65,
            120,
            38
        )

        self.game_ui.draw_button(
            screen,
            "關閉",
            close_rect,
            close_rect.collidepoint(
                mouse_pos
            )
        )

        return {
            "close": close_rect,
            **({"flip": self._draw_anomalous_photo_flip(screen, mouse_pos, modal)}
               if is_anomalous_photo else {}),
        }

    def _draw_anomalous_photo_flip(self, screen, mouse_pos, modal):
        rect = pygame.Rect(modal.x + 22, modal.bottom - 65, 100, 38)
        label = "翻回正面" if self.result.get("photo_back") else "翻至背面"
        self.game_ui.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))
        return rect


    # ========================================================
    # Item Notification
    # ========================================================

    def draw_item_notification(
        self,
        screen,
        mouse_pos
    ):
        """繪製新物品取得通知。"""

        description = self.notification.get(
            "display_description", self.notification.get("description")
        )
        modal = self.draw_modal_base(
            screen,
            width=460 if description else 380,
            height=420 if description else 340
        )

        title = self.game_ui.font_large.render(
            "獲得成就！" if self.objects.get(self.notification.get("item_id"), {}).get("achievement") else "獲得新物品！",
            True,
            (255, 220, 120)
        )

        screen.blit(
            title,
            title.get_rect(
                center=(
                    modal.centerx,
                    modal.y + 45
                )
            )
        )

        # 通知依道具編號顯示共用圖片
        icon_rect = pygame.Rect(modal.centerx - 60, modal.y + 75, 120, 120)
        if not self.game_ui.draw_item_asset(
            screen, self.notification.get("item_id"), icon_rect, game=self.game
        ):
            self.game_ui.draw_placeholder_rect(screen, icon_rect, "Item Placeholder")

        item_name = self.notification[
            "name"
        ]

        name_surface = self.game_ui.font_ui.render(
            item_name,
            True,
            (245, 245, 245)
        )

        screen.blit(
            name_surface,
            name_surface.get_rect(
                center=(
                    modal.centerx,
                    modal.y + 225
                )
            )
        )

        if description:
            self.draw_multiline_text(
                screen, description, modal.x + 30, modal.y + 255,
                modal.width - 60, font=self.game_ui.font_small,
            )

        ok_rect = pygame.Rect(
            modal.centerx - 55,
            modal.bottom - 60,
            110,
            36
        )

        self.game_ui.draw_button(
            screen,
            "確定",
            ok_rect,
            ok_rect.collidepoint(
                mouse_pos
            )
        )

        return {
            "ok": ok_rect
        }


    # ========================================================
    # Message
    # ========================================================

    def draw_message(
        self,
        screen,
        mouse_pos
    ):
        """繪製單純訊息Popup。"""

        modal = self.draw_modal_base(
            screen,
            width=420,
            height=220
        )

        text = self.result.get(
            "description",
            self.result.get(
                "message",
                ""
            )
        )

        self.draw_multiline_text(
            screen,
            text,
            modal.x + 30,
            modal.y + 45,
            modal.width - 60
        )

        ok_rect = pygame.Rect(
            modal.centerx - 55,
            modal.bottom - 60,
            110,
            36
        )

        self.game_ui.draw_button(
            screen,
            "確定",
            ok_rect,
            ok_rect.collidepoint(
                mouse_pos
            )
        )

        return {
            "ok": ok_rect
        }


    def open_exit_confirmation(
        self,
        object_id
    ):
        """開啟時間房出口確認視窗。"""

        self.current_object_id = (
            object_id
        )

        self.result = {
            "status": "exit_confirmation",
            "message": "確定要離開這個房間嗎？"
        }

        self.mode = (
            "exit_confirmation"
        )


    def draw_exit_confirmation(
        self,
        screen,
        mouse_pos
    ):
        """繪製時間房出口確認視窗。"""

        modal = self.draw_modal_base(
            screen,
            width=460,
            height=230
        )

        message = (
            "確定要離開這個房間嗎？"
        )

        self.draw_multiline_text(
            screen,
            message,
            modal.x + 35,
            modal.y + 55,
            modal.width - 70,
            font=self.game_ui.font_ui
        )

        leave_rect = pygame.Rect(
            modal.x + 55,
            modal.bottom - 70,
            140,
            40
        )

        cancel_rect = pygame.Rect(
            modal.right - 195,
            modal.bottom - 70,
            140,
            40
        )

        self.game_ui.draw_button(
            screen,
            "離開",
            leave_rect,
            leave_rect.collidepoint(
                mouse_pos
            )
        )

        self.game_ui.draw_button(
            screen,
            "取消",
            cancel_rect,
            cancel_rect.collidepoint(
                mouse_pos
            )
        )

        return {
            "leave": leave_rect,
            "cancel": cancel_rect
        }


    def _get_scaled_diary_surface(self, asset_path, max_size):
        raw = self.game_ui.load_image(asset_path)
        if raw is None:
            return None
        orig_w, orig_h = raw.get_size()
        max_w, max_h = max_size
        if orig_w <= 0 or orig_h <= 0 or max_w <= 0 or max_h <= 0:
            return None
        ratio = min(max_w / orig_w, max_h / orig_h)
        new_size = (max(1, int(orig_w * ratio)), max(1, int(orig_h * ratio)))
        return pygame.transform.smoothscale(raw, new_size)

    def draw_diary_drag(
        self,
        screen,
        mouse_pos
    ):
        """繪製雙頁翻頁版陪伴日記拖放謎題（沿用主程式槽位與判定）。"""
        layout = self.game_ui.ui_layout["puzzle_layouts"]["diary_drag"]
        spreads = self.puzzle_controller.diary_spreads
        spread_index = self.puzzle_controller.diary_spread_index
        spread = spreads[spread_index]

        overlay = pygame.Surface(
            screen.get_size(),
            pygame.SRCALPHA
        )
        overlay.fill((20, 20, 25, 235))
        screen.blit(overlay, (0, 0))

        width = screen.get_width()

        # 標題（不顯示頁數）
        title = self.game_ui.font_large.render(
            "《陪伴日記》",
            True,
            (245, 245, 245)
        )
        screen.blit(
            title,
            title.get_rect(
                center=(width // 2, self.game_ui.scale_y(screen, layout["title_y"]))
            )
        )

        active_slot_id = spread["slot_id"]
        max_book_rect = self.game_ui.scale_rect(screen, layout["book_area"])
        bg_surf = self._get_scaled_diary_surface(
            spread["background_asset"], max_book_rect.size
        )
        if bg_surf is not None:
            book_rect = bg_surf.get_rect(center=max_book_rect.center)
            screen.blit(bg_surf, book_rect.topleft)
        else:
            book_rect = max_book_rect
            pygame.draw.rect(screen, (62, 56, 52), book_rect, border_radius=10)

        # 計算目前畫面的左半或右半感應區（無放置框線與提示文字）
        half_w = book_rect.width // 2
        if spread["side"] == "left":
            target_slot_rect = pygame.Rect(book_rect.left, book_rect.top, half_w, book_rect.height)
        else:
            target_slot_rect = pygame.Rect(book_rect.left + half_w, book_rect.top, book_rect.width - half_w, book_rect.height)

        buttons = {
            "diary_slot:" + active_slot_id: target_slot_rect
        }

        # 左右翻頁按鈕 (< / >)
        prev_rect = self.game_ui.scale_rect(screen, layout["navigation"]["previous"])
        next_rect = self.game_ui.scale_rect(screen, layout["navigation"]["next"])
        self.game_ui.draw_button(
            screen, "<", prev_rect,
            prev_rect.collidepoint(mouse_pos),
            enabled=(spread_index > 0)
        )
        self.game_ui.draw_button(
            screen, ">", next_rect,
            next_rect.collidepoint(mouse_pos),
            enabled=(spread_index < len(spreads) - 1)
        )
        buttons["diary_prev_page"] = prev_rect
        buttons["diary_next_page"] = next_rect

        # 下方待選碎片列座標
        home_layout = layout["page_home_positions"]
        available_pages = self.puzzle_controller.get_available_diary_pages()
        drag_rects = {}
        placed_page_in_current_spread = self.puzzle_controller.diary_slots.get(active_slot_id)
        dragging_page = self.puzzle_controller.diary_dragging_page

        for page_id in available_pages:
            placed_slot = None
            for s_id, occ in self.puzzle_controller.diary_slots.items():
                if occ == page_id:
                    placed_slot = s_id
                    break

            if page_id == dragging_page:
                rect = target_slot_rect.copy()
                drag_pos = self.puzzle_controller.diary_page_positions.get(page_id)
                if drag_pos is not None:
                    rect.topleft = drag_pos
                drag_rects[page_id] = rect

            elif placed_slot == active_slot_id:
                drag_rects[page_id] = target_slot_rect.copy()

            elif placed_slot is None:
                rect = self.game_ui.scale_rect(screen, home_layout[page_id])
                drag_rects[page_id] = rect

        # 繪製非拖曳中的碎片
        for page_id, rect in drag_rects.items():
            if page_id == dragging_page:
                continue

            asset_path = self.objects.get(page_id, {}).get("ui_asset")
            if page_id == placed_page_in_current_spread:
                piece_surf = self._get_scaled_diary_surface(asset_path, rect.size)
                if piece_surf is not None:
                    screen.blit(piece_surf, piece_surf.get_rect(center=rect.center))
            else:
                pygame.draw.rect(screen, (45, 48, 56), rect, border_radius=6)
                pygame.draw.rect(screen, (180, 185, 198), rect, width=2, border_radius=6)
                thumb_surf = self._get_scaled_diary_surface(asset_path, (rect.width - 10, rect.height - 10))
                if thumb_surf is not None:
                    screen.blit(thumb_surf, thumb_surf.get_rect(center=rect.center))
                else:
                    label = self.objects.get(page_id, {}).get("name", page_id)
                    text = self.game_ui.font_small.render(label, True, (240, 240, 240))
                    screen.blit(text, text.get_rect(center=rect.center))

            buttons["diary_page:" + page_id] = rect

        # 拖曳中的碎片最後畫
        if dragging_page is not None and dragging_page in drag_rects:
            rect = drag_rects[dragging_page]
            asset_path = self.objects.get(dragging_page, {}).get("ui_asset")
            drag_surf = self._get_scaled_diary_surface(asset_path, target_slot_rect.size)
            if drag_surf is not None:
                ghost = drag_surf.copy()
                ghost.set_alpha(220)
                screen.blit(ghost, ghost.get_rect(center=rect.center))
            buttons["diary_page:" + dragging_page] = rect

        # 右下角：確認、重設、退出按鈕
        confirm_rect = self.game_ui.scale_rect(screen, layout["buttons"]["confirm"])
        reset_rect = self.game_ui.scale_rect(screen, layout["buttons"]["reset"])
        exit_rect = self.game_ui.scale_rect(screen, layout["buttons"]["exit"])

        self.game_ui.draw_button(screen, "確認", confirm_rect, confirm_rect.collidepoint(mouse_pos))
        self.game_ui.draw_button(screen, "重設", reset_rect, reset_rect.collidepoint(mouse_pos))
        self.game_ui.draw_button(screen, "退出", exit_rect, exit_rect.collidepoint(mouse_pos))

        buttons["confirm"] = confirm_rect
        buttons["reset"] = reset_rect
        buttons["exit"] = exit_rect
        buttons["_drag_rects"] = drag_rects

        message = (self.result or {}).get("message", "")
        if message:
            message_layout = layout["message"]
            self.draw_multiline_text(
                screen,
                message,
                self.game_ui.scale_x(screen, message_layout["x"]),
                self.game_ui.scale_y(screen, message_layout["y"]),
                self.game_ui.scale_x(screen, message_layout["width"]),
                font=self.game_ui.font_small
            )

        return buttons


    def get_circuit_asset_spec(self, tile_type, rotation, powered):
        """回傳素材名稱與素材應旋轉的角度。"""
        if tile_type == "corner":
            name, angle = (("left", 180), ("right", 0), ("left", 0), ("right", 180))[rotation]
        elif tile_type == "T":
            name, angle = "T", (180, 90, 0, -90)[rotation]
        elif tile_type == "straight":
            name, angle = "straight", -90 * (rotation % 2)
        else:
            name, angle = ("+" if tile_type == "cross" else tile_type), 0
        prefix = "activated" if powered or tile_type == "start" else "unactivated"
        return f"{prefix}_{name}.png", angle

    def draw_circuit(self, screen, mouse_pos):
        layout = self.game_ui.ui_layout["puzzle_layouts"]["t7_circuit"]
        background = layout["background_asset"]
        source = layout["source_size"]
        grid = layout["grid"]
        controls = {
            key: self.game_ui.scale_rect(screen, rect)
            for key, rect in layout["controls"].items()
        }
        margin = self.game_ui.scale_x(screen, layout["screen_margin"])
        available_width = max(1, screen.get_width() - 2 * margin)
        available_height = max(1, min(rect.top for rect in controls.values()) - 2 * margin)
        image = self.game_ui.load_image(background)
        target = pygame.Rect(0, 0, available_width, available_height)
        back_rect = self.game_ui.get_fitted_image_rect(image, target) if image is not None else target
        back_rect.midtop = (screen.get_width() // 2, margin)
        if image is not None:
            screen.blit(pygame.transform.smoothscale(image, back_rect.size), back_rect)

        scale_x = back_rect.width / source["width"]
        scale_y = back_rect.height / source["height"]
        folder = background.rsplit("/", 1)[0]
        tile_rects = {}
        for position, tile in self.puzzle_controller.circuit_tiles.items():
            row, col = position
            x = grid["x"] + col * grid["tile_width"]
            y = grid["y"] + row * grid["tile_height"]
            left, top = round(x * scale_x), round(y * scale_y)
            right = round((x + grid["tile_width"]) * scale_x)
            bottom = round((y + grid["tile_height"]) * scale_y)
            rect = pygame.Rect(back_rect.x + left, back_rect.y + top, right - left, bottom - top)
            tile_rects[position] = rect
            filename, angle = self.get_circuit_asset_spec(
                tile["type"], tile["rotation"], position in self.puzzle_controller.circuit_powered_tiles
            )
            image = self.game_ui.load_image(f"{folder}/{filename}")
            if image is not None and rect.width > 0 and rect.height > 0:
                if angle:
                    image = pygame.transform.rotate(image, angle)
                screen.blit(pygame.transform.smoothscale(image, rect.size), rect)

        for key, label in (("reset", "重設"), ("leave", "離開")):
            rect = controls[key]
            self.game_ui.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))
        hint = layout["hint"]
        self.draw_multiline_text(
            screen, "滑鼠左鍵：旋轉電線　R：重設　Esc：離開",
            self.game_ui.scale_x(screen, hint["x"]),
            self.game_ui.scale_y(screen, hint["y"]),
            self.game_ui.scale_x(screen, hint["width"]),
            font=self.game_ui.font_small,
        )
        return {"_tiles": tile_rects, **controls}

    def open_circuit_exit_confirmation(self):
        self.mode = "circuit_exit_confirmation"

    def draw_circuit_exit_confirmation(self, screen, mouse_pos):
        self.draw_circuit(screen, mouse_pos)
        modal = self.draw_modal_base(screen, width=560, height=240)
        self.draw_multiline_text(
            screen, "要放棄修理並離開 T+7 空間嗎？\n目前的電路進度將不會保留。",
            modal.x + 40, modal.y + 45, modal.width - 80, font=self.game_ui.font_ui,
        )
        width = min(160, (modal.width - 60) // 2)
        buttons = {
            "continue": pygame.Rect(modal.centerx - width - 10, modal.bottom - 65, width, 40),
            "leave": pygame.Rect(modal.centerx + 10, modal.bottom - 65, width, 40),
        }
        for key, label in (("continue", "繼續修理"), ("leave", "離開 T+7")):
            rect = buttons[key]
            self.game_ui.draw_button(screen, label, rect, rect.collidepoint(mouse_pos))
        return buttons

    def open_diary_exit_confirmation(
        self
    ):
        """詢問是否清空目前日記排列並離開。"""

        self.mode = (
            "diary_exit_confirmation"
        )


    def draw_diary_exit_confirmation(
        self,
        screen,
        mouse_pos
    ):
        """繪製日記整理退出確認。"""

        modal = self.draw_modal_base(
            screen,
            width=560,
            height=260
        )

        message = (
            "要退出日記整理嗎？\n"
            "若退出將會清空排列，"
            "並將全部的日記紙返回道具欄"
        )

        self.draw_multiline_text(
            screen,
            message,
            modal.x + 40,
            modal.y + 55,
            modal.width - 80,
            font=self.game_ui.font_ui
        )

        confirm_rect = pygame.Rect(
            modal.x + 70,
            modal.bottom - 70,
            160,
            40
        )

        cancel_rect = pygame.Rect(
            modal.right - 230,
            modal.bottom - 70,
            160,
            40
        )

        self.game_ui.draw_button(
            screen,
            "確定退出",
            confirm_rect,
            confirm_rect.collidepoint(
                mouse_pos
            )
        )

        self.game_ui.draw_button(
            screen,
            "取消",
            cancel_rect,
            cancel_rect.collidepoint(
                mouse_pos
            )
        )

        return {
            "confirm": confirm_rect,
            "cancel": cancel_rect
        }


    def open_diary_reader(
        self,
        object_id
    ):
        """開啟完整日記閱讀器。"""

        self.current_object_id = (
            object_id
        )

        self.mode = (
            "diary_reader"
        )

        self.result = {
            "status": "diary_reader"
        }


    def draw_diary_reader(
        self,
        screen,
        mouse_pos
    ):
        """顯示完整陪伴日記目前跨頁圖片。"""

        diary = self.objects.get(
            self.current_object_id,
            {}
        )

        pages = diary.get(
            "pages",
            []
        )

        if not pages:
            return {}

        index = max(
            0,
            min(
                self.puzzle_controller.diary_reader_page,
                len(pages) - 1
            )
        )

        self.puzzle_controller.diary_reader_page = index
        page = pages[index]

        modal = self.draw_modal_base(
            screen,
            width=730,
            height=530,
            show_panel=False
        )

        title = self.game_ui.font_large.render(
            "《陪伴日記》",
            True,
            (255, 220, 140)
        )
        screen.blit(
            title,
            title.get_rect(
                center=(modal.centerx, modal.y + 32)
            )
        )

        page_number = self.game_ui.font_small.render(
            f"{page.get('month', '')}（{index + 1} / {len(pages)}）",
            True,
            (200, 205, 220)
        )
        screen.blit(
            page_number,
            page_number.get_rect(
                center=(modal.centerx, modal.y + 62)
            )
        )

        image_area = pygame.Rect(
            modal.x + 28,
            modal.y + 82,
            modal.width - 56,
            modal.height - 160
        )

        asset_path = page.get("ui_asset")
        page_surf = (
            self._get_scaled_diary_surface(asset_path, image_area.size)
            if asset_path
            else None
        )

        if page_surf is not None:
            screen.blit(
                page_surf,
                page_surf.get_rect(center=image_area.center)
            )
        else:
            # 若圖片尚未載入則退回顯示文字
            self.draw_multiline_text(
                screen,
                page.get("text", ""),
                image_area.x + 20,
                image_area.y + 20,
                image_area.width - 40,
                font=self.game_ui.font_ui
            )

        previous_rect = pygame.Rect(
            modal.x + 55,
            modal.bottom - 58,
            120,
            38
        )

        next_rect = pygame.Rect(
            modal.right - 175,
            modal.bottom - 58,
            120,
            38
        )

        close_rect = pygame.Rect(
            modal.centerx - 60,
            modal.bottom - 58,
            120,
            38
        )

        self.game_ui.draw_button(
            screen,
            "上一頁",
            previous_rect,
            previous_rect.collidepoint(mouse_pos),
            enabled=index > 0
        )

        self.game_ui.draw_button(
            screen,
            "關閉",
            close_rect,
            close_rect.collidepoint(mouse_pos)
        )

        self.game_ui.draw_button(
            screen,
            "下一頁",
            next_rect,
            next_rect.collidepoint(mouse_pos),
            enabled=index < len(pages) - 1
        )

        return {
            "previous": previous_rect,
            "close": close_rect,
            "next": next_rect,
            "can_previous": index > 0,
            "can_next": index < len(pages) - 1
        }
