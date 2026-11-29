from bisect import bisect_right


class FrameSequence:
    """依毫秒時間點播放一系列透明影格。"""

    def __init__(self, frames, starts_ms):
        self.frames = tuple(frames)
        self.starts_ms = tuple(starts_ms)
        self.reset()

    def reset(self):
        self.elapsed_ms = 0

    def update(self, dt):
        # 停在末幀以便繼續顯示對話
        self.elapsed_ms = min(self.starts_ms[-1], self.elapsed_ms + dt * 1000)

    @property
    def frame(self):
        index = bisect_right(self.starts_ms, self.elapsed_ms) - 1
        return self.frames[index] if index >= 0 else None


BRIDGE_ROOT = "assets/素材庫/第三章/過場動畫/數字橋/"
BRIDGE_BACKGROUND = BRIDGE_ROOT + "數字橋.png"


def make_bridge_sequence():
    # 七塊橋板每隔一百一十毫秒亮起
    return FrameSequence(
        (BRIDGE_ROOT + f"影格_{index:03d}.png" for index in range(1, 12)),
        (0, 110, 220, 330, 440, 550, 660, 770, 880, 990, 1080),
    )
