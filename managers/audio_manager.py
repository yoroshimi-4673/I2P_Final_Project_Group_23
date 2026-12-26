"""單一 music 串流，dt 以秒計。"""
import json
import logging
from pathlib import Path

import pygame

from managers.audio_events import ambience
from managers.audio_routes import track_number
from story.water_ending import water_audio

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "data/audio.json").read_text(encoding="utf8"))
TRACKS = CONFIG["tracks"]
BGM = {int(key[4:6]): key for key in TRACKS if key.startswith("BGM_")}
FADE = 0.3
MENU_VOICE = "VOICE_world_zero_count"
RESULTS = {"SFX_67_result_win", "SFX_67_result_retry", "SFX_basket_round_win", "SFX_basket_round_loss"}
FAST = {"SFX_67_key_6", "SFX_67_key_7", "SFX_67_penalty", "SFX_basket_bounce", "SFX_basket_squeak"}


def priority(key):
    if not key:
        return 0
    if key in RESULTS or key.endswith("_achievement"):
        return 3
    if key in FAST and key.startswith("SFX_basket_"):
        return 1
    return 2


CHANNELS = {"voice": (0,), "ambience": (1, 2, 3), "sfx": (4, 5, 6, 7)}
ERRORS = (pygame.error, OSError, ValueError, KeyError)


class MenuVoice:
    """One non-blocking cue per eligible menu visit, including a silent missing-file path."""
    def __init__(self):
        self.elapsed = 0.0
        self.consumed = False
        self.pending = False

    def update(self, dt, audio, *, enabled, idle, received=False):
        if not enabled:
            self.elapsed = 0.0
            self.pending = self.consumed = False
            return False
        if audio.previewing or audio.muted or not audio.volume:
            self.pending = False
            self.consumed = True
        if not idle or not audio.focused:
            self.pending = False
            return False
        if self.pending and received:
            self.pending = False
            if audio.available(MENU_VOICE):
                audio.play_voice(MENU_VOICE)
        if not self.consumed:
            self.elapsed += dt
            if self.elapsed >= 3.6 - 1e-9:
                self.pending = self.consumed = True
                return True
        return False


class AudioManager:
    def __init__(self, mixer=pygame.mixer, tracks=TRACKS):
        self.mixer = mixer
        self.tracks = tracks
        self.volume = 50
        self.muted = False
        self.focused = True
        self.current = self.target = None
        self.gain = 0.0
        self.cache = {}
        self.previewing = False
        self.owners = {}
        self.checked = {}
        self.ambient = {}
        self.failed = set()
        self.scene = None
        self.ready = False
        try:
            if not mixer.get_init():
                mixer.init()
            mixer.set_num_channels(8)
            mixer.set_reserved(8)
            self.music = mixer.music
            self.channels = [mixer.Channel(i) for i in range(8)]
            self._apply_volume()
            self.ready = True
        except ERRORS as exc:
            self._disable(exc)

    def _disable(self, exc):
        self.ready = False
        logging.warning("Audio unavailable: %s", exc)

    def _level(self, category):
        return 0 if self.muted else CONFIG["base_volume"][category] * self.volume / 100

    def _apply_volume(self):
        self.music.set_volume(self._level("bgm") * self.gain)
        for category, indices in CHANNELS.items():
            for index in indices:
                self.channels[index].set_volume(self._level(category))

    def set_volume(self, volume):
        volume = max(0, min(100, int(volume)))
        if self.volume != volume:
            self.volume = volume
            if self.ready:
                try:
                    self._apply_volume()
                except ERRORS as exc:
                    self._disable(exc)

    def set_muted(self, muted):
        self.muted = muted
        if self.ready:
            try:
                self._apply_volume()
            except ERRORS as exc:
                self._disable(exc)

    def available(self, key):
        if key not in self.tracks or key in self.failed:
            return False
        if key not in self.checked:
            try:
                self._path(key)
                self.checked[key] = True
            except ERRORS:
                self.checked[key] = False
        return self.checked[key]

    def sync(self, game, *, water_shot=None, **context):
        if self.previewing:
            return
        number = track_number(game, **context)
        scene = (number, game.current_space, game.current_scene)
        if self.scene is None or scene[:2] != self.scene[:2]:
            self._clear_channels()
        self.scene = scene
        if number == 21:
            _, ocean = water_audio(game.current_scene, water_shot)
            self.set_ambience(["SFX_" + ocean] if ocean else [])
        else:
            self.set_ambience([] if number in (None, 1, 20, 22) else ambience(game))
        self.set_bgm(BGM.get(number))

    def set_bgm(self, track_id):
        self.target = track_id if track_id not in self.failed else None

    def _path(self, key):
        entry = self.tracks[key]
        path = ROOT / entry["path"]
        if not entry["available"] or not path.is_file():
            raise FileNotFoundError(path)
        with path.open("rb") as stream:
            if stream.read(42).startswith(b"version https://git-lfs"):
                raise ValueError("Git LFS pointer")
        return str(path)

    def _reject(self, key, exc):
        self.failed.add(key)
        logging.warning("Audio %s (%s) unavailable at %s: %s", key,
                        self.tracks.get(key, {}).get("path"), self.scene, exc)

    def _start_target(self):
        key = self.target
        try:
            self.music.load(self._path(key))
            self.music.set_volume(0)
            self.music.play(-1 if self.tracks[key]["loop"] else 0)
            # 播畢仍保留 ID，直到離開結局才解除。
            self.current = key
        except ERRORS as exc:
            self._reject(key, exc)
            self.target = None

    def update(self, dt):
        if not self.ready or not self.focused:
            return
        step = max(dt, 0) / FADE
        try:
            if self.current != self.target and self.current:
                previous = self.gain
                self.gain = max(0, previous - step)
                if self.gain > 1e-9:
                    self.music.set_volume(self._level("bgm") * self.gain)
                    return
                self.gain = 0
                step = max(0, step - previous)
                self.music.stop()
                self.current = None
            if not self.current and self.target:
                self._start_target()
            if self.current and self.gain < 1:
                self.gain = min(1, self.gain + step)
                self.music.set_volume(self._level("bgm") * self.gain)
        except ERRORS as exc:
            self._disable(exc)

    def set_focus(self, focused):
        if not self.ready or focused == self.focused:
            return
        self.focused = focused
        try:
            if not focused:
                self.music.pause()
                for i, channel in enumerate(self.channels):
                    if i in self.ambient:
                        channel.pause()
                    else:
                        channel.stop()
            else:
                if self.current != self.target:
                    self.music.stop()
                    self.current = None
                    self.gain = 0
                elif self.current:
                    self.music.unpause()
                for i in self.ambient:
                    self.channels[i].unpause()
        except ERRORS as exc:
            self._disable(exc)

    def _play(self, key, index, loops=0):
        if key in self.failed:
            return False
        try:
            if key not in self.cache:
                self.cache[key] = self.mixer.Sound(self._path(key))
            self.channels[index].play(self.cache[key], loops=loops)
            return True
        except ERRORS as exc:
            self._reject(key, exc)
            return False

    def play_sfx(self, cue_id):
        if self.ready and self.focused and self._level("sfx"):
            try:
                # Reuse rapid cues and displace lower priority feedback, never queue it.
                slots = CHANNELS["sfx"]
                same = next((i for i in slots if self.owners.get(i) == cue_id), None)
                free = next((i for i in slots if not self.channels[i].get_busy()), None)
                index = same if cue_id in FAST and same is not None else free
                if index is None:
                    index = min(slots, key=lambda i: priority(self.owners.get(i, "")))
                    if priority(self.owners.get(index, "")) > priority(cue_id):
                        return False
                if self._play(cue_id, index):
                    self.owners[index] = cue_id
                    return True
            except ERRORS as exc:
                self._disable(exc)
        return False

    def play_voice(self, cue_id):
        if self.ready and self.focused and self._level("voice"):
            return self._play(cue_id, CHANNELS["voice"][0])
        return False

    def set_ambience(self, cue_ids):
        if not self.ready:
            return
        wanted = tuple(dict.fromkeys(cue_ids))
        try:
            for i, key in list(self.ambient.items()):
                if key not in wanted:
                    self.channels[i].stop()
                    del self.ambient[i]
            free = iter(i for i in CHANNELS["ambience"] if i not in self.ambient)
            for key in wanted:
                if key in self.ambient.values() or key in self.failed:
                    continue
                i = next(free, None)
                if i is not None and self._play(key, i, -1):
                    self.ambient[i] = key
                    if not self.focused:
                        self.channels[i].pause()
        except ERRORS as exc:
            self._disable(exc)

    def _clear_channels(self):
        self.owners.clear()
        if self.ready:
            try:
                for channel in self.channels:
                    channel.stop()
                self.ambient.clear()
            except ERRORS as exc:
                self._disable(exc)

    def stop_all(self):
        self._clear_channels()
        if self.ready:
            try:
                self.music.stop()
                self.music.unload()
            except ERRORS as exc:
                self._disable(exc)
        self.current = self.target = None
        self.gain = 0
        self.cache.clear()
