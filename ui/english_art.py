"""English artwork for the display cache. Never draw on the Chinese originals."""
import logging
from functools import lru_cache
from pathlib import Path

import pygame

from localization import english
from ui.story_dialogue_box import wrapped_spans


ART = Path(__file__).resolve().parents[1] / "assets" / "en"
HAND = "segoeprint,comicsansms,dejavusans"
PRINT = "georgia,cambria,dejavuserif"
UI = "segoeui,arial,dejavusans"

# The bud must be watered in daylight before the curtains are closed.
CALENDARS = {
    "T-3_calendar_ui.png": (
        "A seed needs sunlight and water.\n"
        "Plant it in the pot first.\n"
        "Then open the curtains\n"
        "and water the seed."
    ),
    "T+0_calendar_ui.png": (
        "Dad says to be patient.\n"
        "Let the sunlight in, water the bud,\n"
        "then close the curtains.\n"
        "Will Dad be back by the time\n"
        "the Eternal Flower blooms?"
    ),
    "T+7_calendar_ui.png": (
        "If the seed I planted in the past\n"
        "really is an Eternal Flower,\n"
        "maybe I'll get to see it bloom\n"
        "when I reach the future."
    ),
}
# The drawer code comes from the dot counts on the first three lines.
LETTER = (
    "Dad, you always stop at the door   • • •\n"
    "If you don't come in, I'll pretend you never came.\n"
    "I can take my own medicine now   • • • • • • •\n"
    "I've counted every time you stopped at the door.\n"
    "This time, it's your turn to come in.\n"
    "— Nian-Nian, age 14"
)

SPREADS = {"1-2": "january_february", "3-4": "march_april", "5-6": "may"}
SCRAPS = {"2": "february_scrap", "4": "april_scrap", "5": "may_scrap"}
LEFT_PAGES = {"1": "1-2", "3": "3-4"}


@lru_cache(maxsize=3)
def _art(name):
    return pygame.image.load(str(ART / (name + ".png")))


def _fit(face, size, lines, width):
    font = pygame.font.SysFont(face, size, bold=True)
    longest = max(font.size(line)[0] for line in lines)
    while longest > width:
        size = min(size - 1, int(size * width / longest))
        font = pygame.font.SysFont(face, size, bold=True)
        longest = max(font.size(line)[0] for line in lines)
    return font


def _label(image, text, center, width, size, color, face=UI):
    font = _fit(face, size, [text], width)
    label = font.render(text, True, color)
    image.blit(label, label.get_rect(center=center))


def _diary(stem, original):
    if stem in SPREADS:
        return _art(SPREADS[stem]).copy()
    if stem in LEFT_PAGES:
        # The right page stays blank until its corresponding scrap is found.
        spread = _art(SPREADS[LEFT_PAGES[stem]])
        image = original.copy()
        image.fill((0, 0, 0, 0), (0, 0, 768, 1024))
        image.blit(spread, (0, 0), (0, 0, 768, 1024))
        return image
    if stem in SCRAPS:
        return pygame.transform.smoothscale(_art(SCRAPS[stem]), original.get_size())
    return original


def _calendar(text):
    image = _art("calendar").copy()
    lines = text.splitlines()
    font = _fit(PRINT, 48, lines, 775)
    for i, line in enumerate(lines):
        label = font.render(line, True, "#552d1a")
        y = 627 + (2*i - len(lines) + 1)*34
        image.blit(label, label.get_rect(center=(1000, y)))
    return image


def _letter():
    image = _art("stationery").copy()
    lines = LETTER.splitlines()
    font = _fit(HAND, 56, lines, 1160)
    for i, line in enumerate(lines):
        label = font.render(line, True, "#422113")
        rect = label.get_rect(midleft=(182, 219 + 106*i))
        if i == len(lines) - 1:
            rect.midright = (1330, 778)
        image.blit(label, rect)
    return image


# Centers of the two names follow the camera zoom. The ink fades in at the
# same rate as the lights, so it cannot flash over a dark frame.
COURT = (
    ((382, 99), (222, 181), 23),
    ((380, 100), (224, 180), 80),
    ((378, 102), (227, 180), 132),
    ((377, 103), (229, 179), 178),
    ((376, 104), (231, 179), 200),
    ((375, 105), (232, 178), 218),
    ((374, 106), (233, 178), 230),
    ((374, 106), (234, 178), 235),
)


def _court(original, frame):
    image = original.copy()
    jordan, chen, light = COURT[frame - 1]
    for name, center in (("喬丹", jordan), ("黎琛", chen)):
        plate = pygame.Rect(0, 0, 50, 15)
        plate.center = center
        ink = tuple(c * light // 235 for c in (255, 236, 186))
        shade = tuple(c * light // 235 for c in (16, 29, 41))
        pygame.draw.rect(image, shade, plate, border_radius=3)
        _label(image, english(name), center, 46, 11, ink)
    return image


def _ending_preview(original):
    # Save and chapter-select thumbnails use the whole card. Keep the door
    # and frame strips intact for the full-screen ending's nine-slice layout.
    image = original.copy()
    blank = original.subsurface((0, 124, original.get_width(), 18))
    image.blit(pygame.transform.smoothscale(blank, (original.get_width(), 166)), (0, 142))
    _label(image, english("數完了"), (439, 189), 740, 53, "#f3f9fa")
    _label(image, english("當她問你是不是真的，你可以留下來。"), (439, 256), 785, 24, "#def0eb")
    return image


PAGES = {
    1: ("January", "Dad spent just an hour with me today. He still had work to do, but I was so happy!", 2),
    2: ("February", "I drew a picture for Dad! The three of us are in the park. I hope we can all go together next time!", 3),
    3: ("March", "I asked Dad why he always works late. He patted my head and said, “Almost done.” How long is almost?", 5),
    4: ("April", "Dad gave me a new picture book! I love it. I stopped after the first page. I want to read the rest with him.", 8),
    5: ("May", "The nurse says I don't ask when Dad's coming anymore. I don't know why… Maybe I'm used to waiting.", 13),
}


def _panel(image, area, text, size, *, ink="#432818", paper="#ffe6b9", keep_lines=False):
    w, h = image.get_size()
    x, y, width, height = area
    rect = pygame.Rect(round(x*w), round(y*h), round(width*w), round(height*h))
    pygame.draw.rect(image, paper, rect, border_radius=rect.height // 14)
    for px in range(round(h*size), 3, -1):
        font = pygame.font.SysFont("arial", px)
        rows = wrapped_spans(text, 0, font, rect.width - 8)
        if keep_lines and len(rows) > text.count("\n") + 1:
            continue
        if font.get_linesize()*len(rows) <= rect.height:
            break
    top = rect.centery - len(rows)*font.get_linesize() // 2
    for a, b in rows:
        label = font.render(text[a:b].strip(), True, ink)
        image.blit(label, label.get_rect(midtop=(rect.centerx, top)))
        top += font.get_linesize()


def _page(image, month, single):
    title, body, count = PAGES[month]
    x, width = ((.215, .61) if single else (.09 if month % 2 else .54, .39))
    bottom = (.655 if single else .565) if month <= 2 else (.68 if single else .635)
    _panel(image, (x, .12, width, .13), title, .072)
    _panel(image, (x, .25, width, bottom-.30), body, .055)
    # Keep the numeric clue on its own row on the corresponding side of the book.
    _panel(image, (x, bottom-.05, width, .104), f"Dad's absences: {count}", .059,
           ink="#8b2417", paper="#ffcfaa")


def _fallback(path, original):
    """Use the EN-02 panels only for pages already revealed by the game."""
    image = original.copy()
    if path.parent.name == "日記内容":
        for month in path.stem.split("-"):
            if month.isdigit() and int(month) in PAGES:
                _page(image, int(month), path.stem in SCRAPS)
    elif path.name in CALENDARS:
        _panel(image, (.405, .40, .50, .395), CALENDARS[path.name], .061)
    elif path.name == "letter_inside.png":
        _panel(image, (.114, .158, .785, .68), LETTER, .061, keep_lines=True)
    elif path.name == "photo_back.png":
        _panel(image, (.20, .32, .60, .39), "This isn't your memory.\nIt belongs to Space D.", .06)
    elif path.parent.name == "序章" and path.name == "20.jpg":
        _panel(image, (.57, .16, .43, .56), "Visitor Pass\nPatient: Li Nian\nRoom: 307\nValid until: ...",
               .059, ink="#e2ecee", paper="#273248")
    else:
        return original
    return image


def reading_copy(path, original):
    try:
        return _reading_copy(path, original)
    except (OSError, pygame.error) as error:
        logging.warning("English artwork unavailable for %s: %s", path, error)
        return _fallback(Path(path), original)


def _reading_copy(path, original):
    path = Path(path)
    name = path.name
    folder = path.parent.name
    if folder == "序章" and name == "20.jpg":
        return pygame.transform.smoothscale(_art("visitor_pass"), original.get_size())
    if name == "photo_back.png":
        return _art("photo_back").copy()
    if folder == "日記内容":
        return _diary(path.stem, original)
    if name in CALENDARS:
        return _calendar(CALENDARS[name])
    if name == "letter_inside.png":
        return _letter()
    if name == "壞結局_數完了.png":
        return _ending_preview(original)
    if folder == "過場_球場亮燈" and path.stem.isdigit() and 1 <= int(path.stem) <= len(COURT):
        return _court(original, int(path.stem))
    if folder == "球場角色":
        image = original.copy()
        # The original name extends to row 14. Leave a gap above the hair at row 17.
        image.fill((0, 0, 0, 0), (0, 0, image.get_width(), 15))
        image.set_clip((0, 0, image.get_width(), 13))
        _label(image, english(name.split("_")[0]), (image.get_width()//2, 6), 62, 11, "#fff0bb")
        image.set_clip(None)
        return image
    if name == "床頭相片_過場背面.png":
        image = original.copy()
        # The triangle and two dots below the question are a separate live clue.
        image.fill(original.get_at((202, 145)), (64, 104, 214, 22))
        _label(image, "How do you know this is your memory?", (172, 115), 280, 16, "#50382c", PRINT)
        return image
    if name == "相差兩拍_背景板.png":
        image = original.copy()
        for rect, text, size, color in (
            ((256, 131, 480, 100), "Two Beats Apart", 59, "#edf6ff"),
            ((927, 141, 250, 82), "Receive on", 37, "#b1d4eb"),
            ((320, 410, 960, 72), "Signals move two spaces to the right.", 40, "#b1d4eb"),
        ):
            area = pygame.Rect(rect)
            image.fill(original.get_at(area.topleft), area)
            _label(image, text, area.center, area.width, size, color)
        return image
    return original
