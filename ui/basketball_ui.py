"""球場使用獨立基準座標，所有按鈕與命中框共用同一縮放。"""
from math import ceil, pi, sin
import pygame
from managers.basketball_manager import AI, CLOCK

ROOT = "assets/素材庫/彩蛋素材庫/05_籃球天才/"
GOLD, MINT, WHITE = (255, 211, 118), (106, 237, 202), (233, 243, 244)
CLIPS = {"球場亮燈": (8, 1.5), "喬丹登場": (6, .8), "科比登場": (6, .8),
         "詹姆斯登場": (6, 1.), "徽章揭曉": (7, 1.)}
INTRO = (
    ("黎琛", "那顆球明明停了。怎麼還有運球聲？", "球場亮燈"),
    ("喬丹", "球給你。三球先到的人留下。你如果贏了，那邊還有兩個人在等。", "喬丹登場"),
)
BETWEEN = (
    (("喬丹", "最後那球你沒急著出手。好球。接下來換他，他可不會讓你站著瞄。", None),
     ("科比", "我打側翼。你想知道我會往哪走，就看我的腳，別跟著球跑。", "科比登場")),
    (("科比", "我以為那個空檔是我的。你比我早到一步。", None),
     ("詹姆斯", "前兩場你都守住了。這場我直接攻籃下，你還跟得上嗎？", "詹姆斯登場")),
)
WIN = (
    ("詹姆斯", "三場都拿下了。這顆球你留著，走廊外面的人得知道你來過。", None),
    ("黎琛", "燈滅了。球也不見了。掌心裡卻多了一枚徽章，還是熱的。", "徽章揭曉"),
)
LOSS = ("再來。下一次，等你的腳站穩了再出手。", "再打一場。這次跟著我的腳步，別被球騙走。",
        "球還在。下次先卡住籃下，再來試一次。")


def scene(m):
    if m.phase == "lost":
        return m.ai.name, LOSS[m.index], None
    if m.phase == "between":
        return BETWEEN[m.index][m.page]
    return (INTRO if m.phase == "intro" else WIN)[m.page]


def frame(clip, age):
    count, duration = CLIPS[clip]
    return f"過場_{clip}/{min(count, 1 + int(age * count / duration)):02}.png"


def sprite(name, actor):
    pose = f"跑步_{1 + int(actor.running / .10) % 4}" if actor.moving else "站立"
    return f"球場角色/{name}_{pose}.png"


def court(m, image):
    floor = image("半場籃球場背景.png").copy()
    actors = [(m.player, "黎琛", MINT), (m.rival, m.ai.name, GOLD)]
    for actor, name, color in sorted(actors, key=lambda row: row[0].y):
        x, y = round(actor.x), round(actor.y)
        pygame.draw.ellipse(floor, color, (x - 21, y - 6, 42, 12), 2)
        if actor is m.player and m.effect:
            pygame.draw.circle(floor, GOLD, (x, y - 22), round(47 - 60 * m.effect), 2)
        art = image(sprite(name, actor))
        floor.blit(art, (x - 32, y - 64))
    if m.flight:
        x, y = m.flight.position
    else:
        a = actors[m.owner][0]
        x = a.x + (-22 if a.left else 22)
        y = a.y - 54 if m.windup else a.y - 28 + 18 * sin(pi * m.elapsed / .4) ** 2
    floor.blit(image("比賽用籃球.png"), (round(x) - 12, round(y) - 12))
    return floor


def draw_basketball(panel, screen, mouse):
    m, ui = panel.result["match"], panel.game_ui
    s = min(screen.get_width() / 800, screen.get_height() / 600)
    modal = panel.draw_modal_base(screen, round(740 * s), round(548 * s))
    buttons = {}

    def image(path):
        return ui.load_image(ROOT + path)

    def box(x, y, w=0, h=0):
        return pygame.Rect(modal.x + round(x*s), modal.y + round(y*s), round(w*s), round(h*s))

    def label(text, x, y, color=WHITE, size=21, width=655):
        surface = ui.font_ui.render(text, True, color)
        ratio = min(size*s / surface.get_height(), width*s / surface.get_width())
        art = pygame.transform.smoothscale_by(surface, ratio)
        screen.blit(art, art.get_rect(center=box(x, y).center))

    def button(key, title, x, y, w, enabled=True, h=40):
        rect = box(x, y, w, h)
        ui.draw_button(screen, title, rect, rect.collidepoint(mouse), enabled=enabled)
        if enabled:
            buttons[key] = rect

    def show(art, y, height):
        scaled = pygame.transform.smoothscale_by(art, s * height / art.get_height())
        screen.blit(scaled, scaled.get_rect(center=box(370, y).center))

    for i, ai in enumerate(AI):
        done = i < len(m.results)
        stat = f"   {m.results[i][1]} : {m.results[i][2]}" if done else f"   #{ai.number}"
        label(ai.name + stat, 155 + i*215, 30, MINT if done else GOLD if m.index == i else WHITE)
    if m.records:
        label("籃球天才  ·  三場全勝" if m.champion else "挑戰結束", 370, 103, GOLD, 36)
        for i, (name, a, b) in enumerate(m.results):
            label(f"{name}      {a} : {b}      " + ("勝" if a > b else "敗"), 370, 200 + 72*i,
                  MINT if a > b else GOLD, 30)
        button("retry", "從喬丹重新挑戰", 110, 455, 290)
        button("leave", "回走廊", 425, 455, 200)
    elif m.phase not in ("play", "flight"):
        speaker, line, clip = scene(m)
        show(image(frame(clip, m.age) if clip else speaker + "_登場立繪.png"), 214, 306)
        label(speaker, 370, 388, GOLD, 24)
        label(line, 370, 430, size=23)
        last = m.page or m.phase == "lost"
        title = "繼續"
        if last:
            title = {"between": "對戰下一位對手", "won": "查看戰績", "lost": "查看戰績"}.get(m.phase, title)
        button("next", title, 52, 470, 260, not clip or m.age >= CLIPS[clip][1])
        button("skip", "跳過過場", 324, 470, 188)
        button("leave", "回走廊", 524, 470, 160)
    else:
        label(f"黎琛   {m.score[0]} : {m.score[1]}   {m.ai.name}", 170, 60, MINT, 24)
        label(m.ai.style, 432, 60, width=270)
        label(f"{max(0, ceil(CLOCK - m.elapsed))} 秒", 635, 60, GOLD, 24)
        show(court(m, image), 221, 288)
        label(m.message, 370, 383)
        if m.flight:
            label("球在空中", 370, 412, GOLD)
        elif m.owner:
            hint = {"steal": "抄截", "block": "封阻"}.get(m.window, "等待時機")
            label(f"冷卻 {m.cooldown:.1f} 秒" if m.cooldown else hint, 370, 412, MINT, 24)
        else:
            low, value, high = m.aim
            label("投籃時機", 130, 412, GOLD)
            pygame.draw.rect(screen, (69, 87, 97), box(188, 406, 420, 12))
            pygame.draw.rect(screen, MINT, box(188 + low*420, 406, (high-low)*420, 12))
            pygame.draw.rect(screen, GOLD, box(186 + value*420, 401, 4, 22))
        for key, title, x, y in (("left", "左", 36, 458), ("right", "右", 162, 458),
                                 ("up", "上", 99, 435), ("down", "下", 99, 480)):
            button(key, title, x, y, 60)
        button("shoot", "投籃 Space", 239, 451, 140, not m.owner and not m.flight, 52)
        button("defend", "抄截／封阻 F", 390, 451, 165, m.owner and not m.flight and not m.cooldown, 52)
        button("leave", "回走廊", 568, 451, 135, h=52)
    return buttons
