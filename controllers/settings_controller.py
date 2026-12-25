import json
import logging
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from localization import LANGUAGES, set_language


class SettingsController:
    def __init__(self):
        root = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local/share")
        self.path = root / "CountTo100" / "audio.json"
        self.dragging_volume = False
        self._volume = self.last_volume = 50
        self._dirty = False
        self.default_autosave = False
        self._slot = self._saved_at = None
        self.can_edit_slot = None
        self._current_autosave = False
        self._settings = {}
        try:
            data = json.loads(self.path.read_text(encoding="utf8"))
            if isinstance(data, dict):
                self._settings = data
                self.default_autosave = data.get("autosave_enabled") is True
                value = data.get("volume", 50)
                if type(value) is int and 1 <= value <= 100:
                    self.last_volume = value
                self._volume = 0 if data.get("muted") is True or value == 0 else self.last_volume
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as exc:
            logging.warning("Cannot read audio settings: %s", exc)
        self.language = self._settings.get("language", "zh-TW")
        if self.language not in LANGUAGES:
            self.language = "zh-TW"
        set_language(self.language)

    def toggle_language(self):
        self.language = "en" if self.language == "zh-TW" else "zh-TW"
        set_language(self.language)
        self._dirty = True
        self.save_audio()

    @property
    def volume(self):
        return self._volume

    @volume.setter
    def volume(self, value):
        value = max(0, min(100, int(value)))
        if self._volume != value:
            self._volume = value
            if value:
                self.last_volume = value
            self._dirty = True
            if not self.dragging_volume:
                self.save_audio()

    def save_audio(self):
        if not self._dirty:
            return
        self._settings.update(volume=self.last_volume, muted=self.volume == 0,
                              autosave_enabled=self.default_autosave, language=self.language)
        temp = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile("w", dir=self.path.parent, encoding="utf8", delete=False) as file:
                temp = Path(file.name)
                json.dump(self._settings, file)
            temp.replace(self.path)
            self._dirty = False
        except OSError as exc:
            logging.warning("Cannot save user settings: %s", exc)
            if temp is not None:
                try:
                    temp.unlink(missing_ok=True)
                except OSError as cleanup_error:
                    logging.warning("Cannot remove temporary settings: %s", cleanup_error)

    @property
    def autosave_enabled(self):
        return self.default_autosave if self._slot is None else self._current_autosave

    @autosave_enabled.setter
    def autosave_enabled(self, enabled):
        if self._slot is None:
            self.default_autosave = enabled
        else:
            self._current_autosave = enabled

    def slot_autosave(self, slot, metadata):
        # 設定覆寫只適用於當時的進度版本，避免覆蓋存檔後套回舊開關。
        override = self._settings.get(f"autosave_slot_{slot}")
        if (isinstance(override, dict) and override.get("saved_at") == metadata.get("saved_at")
                and type(override.get("enabled")) is bool):
            return override["enabled"]
        value = metadata.get("autosave_enabled")
        if type(value) is bool:
            return value
        return self._settings.get("legacy_autosave", self.default_autosave) is True

    def use_slot(self, slot=None, metadata=None):
        self._slot = slot
        self._saved_at = metadata.get("saved_at") if metadata else None
        self._current_autosave = self.slot_autosave(slot, metadata) if metadata else self.default_autosave

    def forget_override(self, slot):
        if self._settings.pop(f"autosave_slot_{slot}", None) is not None:
            self._dirty = True
            self.save_audio()

    def toggle_autosave(self):
        if self._slot is not None and self.can_edit_slot and not self.can_edit_slot():
            return
        if self._slot is None and "legacy_autosave" not in self._settings:
            # 在首次變更預設值之前凍結舊版存檔的繼承值，無須改寫舊檔。
            from managers.save_manager import VALID_SAVE_SLOTS, get_save_slot_info
            for slot in VALID_SAVE_SLOTS:
                info = get_save_slot_info(slot)
                if info["exists"] and "autosave_enabled" not in info["metadata"]:
                    self._settings["legacy_autosave"] = self.default_autosave
                    break
        self.autosave_enabled = not self.autosave_enabled
        if self._slot is not None:
            if self._saved_at is None:
                # 尚未首次存檔的新遊戲不可改動該欄原有進度或設定。
                return
            self._settings[f"autosave_slot_{self._slot}"] = {
                "saved_at": self._saved_at, "enabled": self.autosave_enabled,
            }
        self._dirty = True
        self.save_audio()

    def start_volume_drag(self):
        """開始拖曳音量Slider。"""

        self.dragging_volume = True


    def stop_volume_drag(self):
        """停止拖曳音量Slider。"""

        self.dragging_volume = False
        self.save_audio()

    def update_volume(
        self,
        slider_rect,
        mouse_pos
    ):
        """依滑鼠位置更新音量百分比。"""

        relative_x = (
            mouse_pos[0]
            - slider_rect.x
        )

        relative_x = max(
            0,
            min(
                relative_x,
                slider_rect.width
            )
        )

        self.volume = int(
            relative_x
            / slider_rect.width
            * 100
        )


    def handle_click(
        self,
        settings_buttons,
        mouse_pos
    ):
        """處理Settings內各按鈕點擊。"""

        if not settings_buttons:
            return None

        if "language" in settings_buttons and settings_buttons["language"].collidepoint(mouse_pos):
            self.toggle_language()
            return "toggle_language"

        if "autosave" in settings_buttons and settings_buttons["autosave"].collidepoint(mouse_pos):
            self.toggle_autosave()
            return "toggle_autosave"
        if "save" in settings_buttons and settings_buttons["save"].collidepoint(mouse_pos):
            return "open_save"
        if "load" in settings_buttons and settings_buttons["load"].collidepoint(mouse_pos):
            return "open_load"

        if settings_buttons[
            "slider"
        ].collidepoint(
            mouse_pos
        ):

            self.start_volume_drag()

            return "volume"


        if settings_buttons[
            "codex"
        ].collidepoint(
            mouse_pos
        ):

            return "open_codex"


        if settings_buttons[
            "menu"
        ].collidepoint(
            mouse_pos
        ):

            return "go_menu"


        if settings_buttons[
            "close"
        ].collidepoint(
            mouse_pos
        ):

            return "close_settings"

        return None
    def handle_key(
        self,
        event
    ):
        """處理Settings畫面的鍵盤輸入。"""

        import pygame

        if event.key == pygame.K_ESCAPE:
            return "close_settings"

        return None
