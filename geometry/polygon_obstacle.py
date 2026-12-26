import pygame


class PolygonObstacle:
    def __init__(self, points):
        self.points = tuple(points)
        self.edges = tuple(zip(self.points, self.points[1:] + self.points[:1]))
        xs, ys = zip(*self.points)
        self.bounds = pygame.Rect(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)

    def colliderect(self, rect):
        if not self.bounds.colliderect(rect):
            return False
        if any(rect.clipline(edge) for edge in self.edges):
            return True
        # 沒有穿越邊線時檢查矩形是否在內
        x, y = rect.center
        return sum(
            (y1 > y) != (y2 > y) and x < x1 + (x2 - x1) * (y - y1) / (y2 - y1)
            for (x1, y1), (x2, y2) in self.edges
        ) % 2 == 1
