"""Spatial navigation for the currently visible Pygame controls."""
import pygame

ARROWS = (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN)
ENTER = (pygame.K_RETURN, pygame.K_KP_ENTER)


def rectangles(buttons, bounds=None):
    """Flatten just interactive regions, excluding layout and drag metadata."""
    if bounds is None:
        display = pygame.display.get_surface()
        bounds = display.get_rect() if display is not None else pygame.Rect(0, 0, 800, 600)
    result = {}
    for key, rect in buttons.items():
        if isinstance(rect, pygame.Rect) and rect.width > 0 and rect.height > 0:
            if rect.colliderect(bounds):
                result[key] = rect.clip(bounds)
        elif key in ("_tiles", "_dial_regions", "items", "chapters") and isinstance(rect, dict):
            result.update({(key, k): r for k, r in rectangles(rect, bounds).items()})
        elif key == "stages":
            result.update({("stage", stage): area.clip(bounds) for area, stage in rect
                           if area.colliderect(bounds)})
    for flag, action in (("allow_close", "close"), ("can_previous", "previous"), ("can_next", "next")):
        if buttons.get(flag) is False:
            result.pop(action, None)
    return result


def neighbor(buttons, current, direction):
    # Each row is a ring. Up/down visit every row, including irregular grids.
    rows = []
    for key in sorted(buttons, key=lambda k: buttons[k].centery):
        rect = buttons[key]
        if not rows or rect.centery - buttons[rows[-1][0]].centery > 12:
            rows.append([])
        rows[-1].append(key)
    index = next(i for i, row in enumerate(rows) if current in row)
    row = sorted(rows[index], key=lambda k: buttons[k].centerx)
    step = 1 if direction in (pygame.K_RIGHT, pygame.K_DOWN) else -1
    if direction in (pygame.K_LEFT, pygame.K_RIGHT) or len(rows) == 1:
        return row[(row.index(current) + step) % len(row)]
    target = rows[(index + step) % len(rows)]
    return min(target, key=lambda k: abs(buttons[k].centerx - buttons[current].centerx))


class ButtonFocus:
    def __init__(self):
        self.scope = self.key = self.pointer = None
        self.explicit = False
        self.keyboard = False
        self.moves = []
        self.enter = False
        self.hover = None

    def point(self, event):
        if event.type == pygame.MOUSEMOTION:
            if event.pos == self.pointer or getattr(event, "rel", None) == (0, 0):
                return
        elif event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        self.pointer = self.hover = event.pos
        self.keyboard = False
        self.moves.clear()
        self.enter = False

    def press(self, event):
        if getattr(event, "repeat", False) or self.enter:
            return
        self.keyboard = True
        if event.key in ARROWS:
            self.moves.append(event.key)
        elif event.key in ENTER:
            self.enter = True

    def resolve(self, screen, scope, buttons, default=None):
        if self.scope != scope or self.key not in buttons:
            self.explicit = False
            self.scope = scope
            self.key = default if default in buttons else next(iter(buttons), None)
        if self.hover is not None:
            hovered = next((k for k, r in buttons.items() if r.collidepoint(self.hover)), None)
            self.explicit = hovered is not None
            if self.explicit:
                self.key = hovered
        if buttons:
            for direction in self.moves:
                self.explicit = True
                self.key = neighbor(buttons, self.key, direction)
            if self.keyboard and (self.explicit or default is None or default in buttons):
                pygame.draw.rect(screen, (255, 225, 120), buttons[self.key].inflate(4, 4), 2, border_radius=5)
        activated = self.key if self.enter else None
        self.hover = None
        self.moves.clear()
        self.enter = False
        return activated
