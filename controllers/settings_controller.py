import json
import logging
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


class SettingsController:
    def __init__(self):
        root = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local/share")
        self.path = root / "CountTo100" / "audio.json"
        self.dragging_volume = False
        self._volume = self.last_volume = 50
        self._dirty = False
        self._settings = {}
        try:
            data = json.loads(self.path.read_text(encoding="utf8"))
            if isinstance(data, dict):
                self._settings = data
                value = data.get("volume", 50)
                if type(value) is int and 1 <= value <= 100:
                    self.last_volume = value
                self._volume = 0 if data.get("muted") is True or value == 0 else self.last_volume
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as exc:
            logging.warning("Cannot read audio settings: %s", exc)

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
        self._dirty = False
        self._settings.update(volume=self.last_volume, muted=self.volume == 0)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile("w", dir=self.path.parent, encoding="utf8", delete=False) as file:
                json.dump(self._settings, file)
            Path(file.name).replace(self.path)
        except OSError as exc:
            logging.warning("Cannot save audio settings: %s", exc)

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
            "800"
        ].collidepoint(
            mouse_pos
        ):

            return "resolution_800"


        if settings_buttons[
            "1024"
        ].collidepoint(
            mouse_pos
        ):

            return "resolution_1024"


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
