"""English reading panels on display copies, selected by the already revealed asset."""
from pathlib import Path

import pygame

from localization import english
from ui.story_dialogue_box import wrapped_spans


CALENDARS = {
    "T-3_calendar_ui.png": "A seed needs sunlight and water. Plant it first. Then open the curtains and water it.",
    "T+0_calendar_ui.png": "Dad says it takes patience to grow an Eternal Flower. Once it buds, water it again, then close the curtains. Will Dad be back by the time it blooms?",
    "T+7_calendar_ui.png": "If that seed from the past really does grow into an Eternal Flower, maybe I'll get to see it bloom someday.",
}
PAGES = {
    1: ("January", "Dad spent just an hour with me today. He still had work to do, but I was so happy!", 2),
    2: ("February", "I drew a picture for Dad! The three of us are in the park. I hope we can all go together next time!", 3),
    3: ("March", "I asked Dad why he always works late. He patted my head and said, “Almost done.” How long is almost?", 5),
    4: ("April", "Dad gave me a new picture book! I love it. I stopped after the first page. I want to read the rest with him.", 8),
    5: ("May", "The nurse says I don't ask when Dad's coming anymore. I don't know why… Maybe I'm used to waiting.", 13),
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


def reading_copy(path, original):
    path = Path(path)
    name = path.name
    if name == "相差兩拍_背景板.png":
        image = original.copy()
        for box, text, size in (
            ((.16, .103, .36, .085), "Two Beats Apart", .054),
            ((.57, .114, .157, .069), "Receive on", .032),
            ((.19, .332, .62, .064), "Signals always move two spaces to the right.", .032),
        ):
            _panel(image, box, text, size, ink="#c8def6", paper="#03081a")
        return image
    if name in CALENDARS:
        area, text = (.405, .40, .50, .395), CALENDARS[name]
    elif name == "letter_inside.png":
        image = original.copy()
        _panel(image, (.114, .158, .785, .68), LETTER, .061, keep_lines=True)
        return image
    elif name == "photo_back.png":
        area, text = (.20, .32, .60, .39), "This isn't your memory.\nIt belongs to Space D."
    elif name == "床頭相片_過場背面.png":
        area, text = (.055, .34, .89, .17), "How do you know this is your memory?"
    elif path.parent.name == "日記内容" and path.stem in ("1", "2", "3", "4", "5", "1-2", "3-4", "5-6"):
        image = original.copy()
        for digit in path.stem.split("-"):
            if int(digit) in PAGES:
                _page(image, int(digit), path.stem in ("2", "4", "5"))
        return image
    elif path.parent.name == "球場角色":
        image = original.copy()
        image.fill((0, 0, 0, 0), (0, 0, image.get_width(), 13))
        font = pygame.font.SysFont("arial", 11, bold=True)
        label = font.render(english(name.split("_")[0]), True, "#fff0bb")
        image.blit(label, label.get_rect(midtop=(image.get_width()//2, 0)))
        return image
    elif path.parent.name == "序章" and name == "20.jpg":
        image = original.copy()
        _panel(image, (.57, .16, .43, .56), "Visitor Pass\nPatient: Li Nian\nRoom: 307\nValid until: ...",
               .059, ink="#e2ecee", paper="#273248")
        return image
    else:
        return original
    image = original.copy()
    _panel(image, area, text, .061)
    return image
