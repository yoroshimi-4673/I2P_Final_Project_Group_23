"""開發者音訊試聽。只操作共用 AudioManager，不持有遊戲進度。"""
import pygame
from localization import translate

from managers.audio_manager import MENU_VOICE

MISSING = (MENU_VOICE, "zero_door_count", "zero_handle")
GROUPS = ("BGM", "主線音效", "彩蛋音效", "環境音", "語音／缺件")
EGGS = ("SFX_basket_", "SFX_67_", "SFX_water_", "SFX_retro_", "SFX_nailong_")
PAGE = 7


def group(key, entry):
    if entry["category"] == "bgm":
        return 0
    if entry["category"] == "ambience":
        return 3
    if entry["category"] == "voice":
        return 4
    return 2 if key.startswith(EGGS) else 1


class AudioPreview:
    def __init__(self, audio, ui):
        self.audio, self.ui = audio, ui
        self.groups = [[] for _ in GROUPS]
        for key, entry in sorted(audio.tracks.items()):
            self.groups[group(key, entry)].append(key)
        self.groups[4].extend(k for k in MISSING if k not in audio.tracks)
        self.tab = self.page = 0
        self.buttons = {}
        self.selected = None

    @property
    def active(self):
        return self.audio.previewing

    def open(self):
        self.audio.stop_all()
        self.audio.previewing = True
        self.tab = self.page = 0
        self.selected = None
        self.buttons.clear()

    def action(self, key):
        if not self.active:
            return
        if isinstance(key, int):
            self.tab, self.page = key, 0
        elif key in ("prev", "next"):
            pages = (len(self.groups[self.tab]) + PAGE - 1) // PAGE
            self.page = (self.page + (1 if key == "next" else -1)) % pages
        elif key in ("back", "stop"):
            self.audio.stop_all()
            self.selected = None
            if key == "back":
                self.audio.previewing = False
        elif key in self.audio.tracks and self.audio.available(key):
            self.audio.stop_all()
            self.selected = key
            kind = self.audio.tracks[key]["category"]
            if kind == "bgm":
                self.audio.set_bgm(key)
            elif kind == "ambience":
                self.audio.set_ambience([key])
            elif kind == "voice":
                self.audio.play_voice(key)
            else:
                self.audio.play_sfx(key)

    def event(self, event):
        if event.type == pygame.KEYDOWN and not getattr(event, "repeat", False):
            if event.key in (pygame.K_ESCAPE, pygame.K_F8):
                self.action("back")
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.action("prev" if event.key == pygame.K_LEFT else "next")
            elif event.key == pygame.K_SPACE:
                self.action("stop")
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for key, rect in self.buttons.items():
                if rect.collidepoint(event.pos):
                    self.action(key)
                    break

    def draw(self, screen, mouse):
        ui = self.ui
        self.buttons = {}
        screen.fill((12, 20, 28))

        def area(x, y, w, h):
            return ui.scale_rect(screen, dict(x=x, y=y, width=w, height=h))

        def label(text, rect, color=(225, 237, 244), large=False):
            image = (ui.font_large if large else ui.font_small).render(text, True, color)
            if not rect.contains(image.get_rect(center=rect.center)):
                image = ui.scale_image_to_fit(image, rect)
            screen.blit(image, image.get_rect(center=rect.center))

        def button(key, text, rect, active=False):
            self.buttons[key] = rect
            color = (44, 109, 116) if active else (39, 74, 95) if rect.collidepoint(mouse) else (25, 49, 67)
            pygame.draw.rect(screen, color, rect, border_radius=5)
            if active or rect.collidepoint(mouse):
                pygame.draw.rect(screen, (118, 211, 207), rect, 1, border_radius=5)
            label(text, rect.inflate(-8, -4))

        label("音訊測試", area(24, 14, 163, 46), large=True)
        label(f"總音量  {self.audio.volume}", area(557, 20, 105, 32))
        button("back", "返回", area(676, 16, 96, 40))
        for i, name in enumerate(GROUPS):
            button(i, f"{translate(name)}  {len(self.groups[i])}", area(28+i*150, 74, 144, 40), i == self.tab)
        for text, x, w in (("音訊 ID", 28, 319), ("分類", 351, 104), ("狀態", 459, 99), ("方式", 562, 94)):
            label(text, area(x, 123, w, 26), (133, 186, 198))
        keys = self.groups[self.tab]
        for i, key in enumerate(keys[self.page*PAGE:(self.page+1)*PAGE]):
            y = 156 + i*46
            available = self.audio.available(key)
            loop = self.audio.tracks.get(key, {}).get("loop")
            row = area(28, y, 744, 42)
            pygame.draw.rect(screen, (22, 37, 49) if i % 2 == 0 else (18, 31, 42), row)
            label(key, area(32, y, 311, 42))
            label(GROUPS[self.tab], area(351, y, 104, 42))
            label("可用" if available else "缺失", area(459, y, 99, 42),
                  (142, 220, 190) if available else (255, 180, 122))
            label("循環" if loop else "單次", area(562, y, 94, 42))
            if available:
                button(key, "播放", area(670, y+3, 96, 36), self.selected == key)
        label(self.selected or "選擇音訊試聽", area(28, 484, 740, 36), (147, 207, 204))
        button("prev", "上一頁", area(28, 535, 125, 40))
        label(f"{self.page+1} / {(len(keys)+PAGE-1)//PAGE}", area(158, 535, 90, 40))
        button("next", "下一頁", area(254, 535, 125, 40))
        button("stop", "停止", area(626, 535, 146, 40))

