"""四項更新用到的現有短音效。無音訊裝置時不阻斷遊戲。"""
from pathlib import Path
import pygame as pg
from mechanisms.chapter4.timing_calibration import SIGNAL_DELAY

SOUND_ROOT = Path(__file__).resolve().parents[1] / "assets" / "sounds"
SOUNDS = {
    "door": "00-shared/SFX_world_door_open.mp3",
    "clear": "00-shared/SFX_ui_puzzle_clear.mp3",
    "item": "00-shared/SFX_ui_item_get.mp3",
    "send": "04-chapter-four/SFX_c4_signal_send.mp3",
    "receive": "04-chapter-four/SFX_c4_signal_receive.mp3",
    "miss": "04-chapter-four/SFX_c4_signal_miss.mp3",
    "pulse": "04-chapter-four/SFX_c4_beat_window.mp3",
    "transfer": "04-chapter-four/SFX_c4_link_delivered.mp3",
}


class SceneSounds:
    def __init__(self):
        self.clips = {}
        self.phase = None
        self.volume = None
        if pg.mixer.get_init():
            for cue, filename in SOUNDS.items():
                try:
                    self.clips[cue] = pg.mixer.Sound(str(SOUND_ROOT / filename))
                except (OSError, pg.error) as err:
                    print(f"[SFX] {filename} {err}")

    def set_volume(self, percent):
        if self.volume == percent:
            return
        self.volume = percent
        for clip in self.clips.values():
            clip.set_volume(max(0,min(100,percent))/100)
            if not percent:
                clip.stop()

    def play(self, cue):
        if self.volume and cue in self.clips and pg.mixer.get_init():
            self.clips[cue].play()

    def follow_signal(self, state):
        # 在抵達時播放一次。失誤訊息停留或重開設定都不會重複響起。
        if state is None or state.sending is None:
            self.phase = None
            return
        phase = (state.sending, state.signal_offset >= SIGNAL_DELAY)
        if phase != self.phase:
            self.phase = phase
            if phase[1]:
                self.play("receive" if state.sending+SIGNAL_DELAY == state.target else "miss")
            else:
                self.play("send")
