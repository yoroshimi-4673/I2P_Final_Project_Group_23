from collections import OrderedDict

import pygame


class FrameRenderer:
    """快取可重複使用的透明九宮格。"""

    def __init__(self, limit=32):
        self.cache = OrderedDict()
        self.limit = limit

    def draw_nine_slice(self, target, source, rect, source_insets, destination_insets):
        if source is None or rect.width <= 0 or rect.height <= 0:
            return False
        key = source, rect.size, tuple(source_insets), tuple(destination_insets)
        if key not in self.cache:
            rendered = self._scale(source, rect.size, source_insets, destination_insets)
            if rendered is None:
                return False
            self.cache[key] = rendered
            if len(self.cache) > self.limit:
                self.cache.popitem(last=False)
        self.cache.move_to_end(key)
        target.blit(self.cache[key], rect.topleft)
        return True

    @staticmethod
    def _scale(source, size, source_insets, destination_insets):
        sl, st, sr, sb = source_insets
        dl, dt, dr, db = destination_insets
        sw, sh = source.get_size()
        dw, dh = size
        if min(*source_insets, *destination_insets) < 0 or sl + sr >= sw or st + sb >= sh:
            return None
        # 空間不足時四角共用縮放比例
        ratio = min(1, dw / max(1, dl + dr), dh / max(1, dt + db))
        dl, dt, dr, db = (int(edge * ratio) for edge in (dl, dt, dr, db))
        sx, sy = (0, sl, sw - sr, sw), (0, st, sh - sb, sh)
        dx, dy = (0, dl, dw - dr, dw), (0, dt, dh - db, dh)
        rendered = pygame.Surface(size, pygame.SRCALPHA)
        for row in range(3):
            for col in range(3):
                origin = pygame.Rect(sx[col], sy[row], sx[col + 1] - sx[col], sy[row + 1] - sy[row])
                dest = pygame.Rect(dx[col], dy[row], dx[col + 1] - dx[col], dy[row + 1] - dy[row])
                if origin.width and origin.height and dest.width and dest.height:
                    part = source.subsurface(origin)
                    if origin.size != dest.size:
                        part = pygame.transform.smoothscale(part, dest.size)
                    rendered.blit(part, dest)
        return rendered
