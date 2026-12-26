class CollapseCountdown:
    """管理倒數數值，畫面只讀取狀態。"""

    def __init__(self):
        self.remaining = None
        self.paused = True

    def start(self, seconds, *, paused=False):
        self.remaining = seconds
        self.paused = paused

    def update(self, dt):
        if self.paused or not self.remaining:
            return False
        # 只在首次抵達零秒時回報完成
        self.remaining = max(0, self.remaining - dt)
        return self.remaining == 0
