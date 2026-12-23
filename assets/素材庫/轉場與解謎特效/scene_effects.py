"""非阻塞式過場。沿用主迴圈的上一幀，不更動進度、對話或計時。"""
import math
import pygame as pg
from game_states import DIALOGUE, PARKOUR, COUNTING, ZERO_SILENCE


def smooth(t):
    t = min(1., max(0., t))
    return t*t*(3-2*t)


def curtain(size, t, warm=False):
    """0..1，前半遮住舊畫面，後半顯示下一幕。"""
    layer = pg.Surface(size,pg.SRCALPHA)
    opacity = smooth(1-abs(2*t-1))
    layer.fill((255,236,201,round(238*opacity)) if warm else (3,9,18,round(255*opacity)))
    return layer


def glints(size,t):
    """沿上下邊緣展開的光絲、亮點與餘暉。中間不遮蓋台詞。"""
    w,h=size
    s=pg.Surface(size,pg.SRCALPHA)
    if not 0<t<1:
        return s
    k=w/800
    a=math.sin(math.pi*t)**.7
    reach=smooth(min(1,t*1.6))
    def star(x,y,r,intensity):
        r=max(1,round(r))
        for radius in range(r,0,-1):
            amount=round(intensity*(1-radius/(r+1))**2)
            pg.draw.circle(s,(133,242,240,amount),(x,y),radius)
        pg.draw.line(s,(232,255,248,intensity),(x-r//2,y),(x+r//2,y),max(1,round(k)))
        pg.draw.line(s,(232,255,248,intensity),(x,y-r//3),(x,y+r//3),max(1,round(k)))
    for d in (-1,1):
        for sign in (-1,1):
            y=round(h*(.058 if d<0 else .942))
            x=round(w*(.5+sign*reach*.46))
            for b in range(max(1,round(k*12)),0,-1):
                value=round(135*a/(b**.8))
                pg.draw.line(s,(74,220,217,value),(w//2,y),(x,y),b)
            star(x,y,26*k,round(245*a))
            for i in range(17):
                f=(i*13%17)/17
                life=(t-f*.36)/.64
                if 0<life<1:
                    sx=round(w*(.5+sign*(.016+.44*f+.013*life)))
                    sy=round(y-d*k*(8+(14+i%4*12)*life))
                    star(sx,sy,(3+i%5)*k,round(244*math.sin(life*math.pi)))
    return s


ECHO_SCENE = "scene_22_c_timing_confirmed"
ECHO_DURATION = 1.44
PULSE_TIMES = (.12, .39)


def echoes(size, t):
    """兩道光波從第八拍 CG 的敲擊點展開，避開下方對話。"""
    w,h = size
    layer = pg.Surface(size,pg.SRCALPHA)
    if not 0<t<1:
        return layer
    cx,cy = round(w*.418),round(h*.727)
    unit = max(1, round(w/800))
    for delay, tint in zip(PULSE_TIMES, ((87,223,255), (186,153,255))):
        age = (t-delay)/(1-delay)
        if not 0<age<1:
            continue
        a = smooth(age*6) * (1-smooth(age))
        rx = round(w*(.024+.29*(1-(1-age)**2)))
        ry = max(1,round(h*.036*rx/(w*.314)))
        ring = pg.Rect(cx-rx,cy-ry,rx*2,ry*2)
        for span,brightness in ((4,15),(2,47),(0,188)):
            d=span*unit
            pg.draw.ellipse(layer, (*tint,round(brightness*a)),
                            ring.inflate(d*2,d*2),unit+d*2)
        for sign in (-1,1):
            pg.draw.circle(layer,(206,249,255,round(216*a)),(cx+sign*rx,cy),unit*2)
    return layer


class SceneEffects:
    def __init__(self, play_sound=None):
        self.play_sound=play_sound or (lambda cue: None)
        self.clear()

    def clear(self):
        self.previous_key=None
        self.source=None
        self.timer=0.
        self.duration=0.
        self.style=None
        self.shine=0.
        self.shine_duration=0.
        self.accent=glints

    def draw(self,screen,previous,dt,game,dialogue,interaction,story):
        line=(dialogue.get_current_line() or {}) if game.game_state==DIALOGUE else {}
        scene=dialogue.dialogue_id if game.game_state==DIALOGUE else None
        visual=line.get("illustration") or line.get("background") or line.get("blackout")
        mode=interaction.mode
        door=mode=="chapter_mechanism" and interaction.current_object_id=="d_white_door"
        modal=mode if mode in ("item_notification","message","story_evidence") else ("white_door" if door else None)
        key=(game.game_state,game.current_space,scene,visual,modal)
        prev=self.previous_key
        if previous is None or previous.get_size()!=screen.get_size() or prev is None:
            self.clear()
            self.previous_key=key
            return
        if key!=prev:
            self.previous_key=key
            # 須即時操作的場景不可被覆蓋。
            if game.game_state in (PARKOUR,COUNTING,ZERO_SILENCE):
                self.clear()
                self.previous_key=key
                return
            solved=((scene and scene!=prev[2] and
                     (story.dialogue_after_action=="complete_puzzle" or
                      scene in ("scene_21_b_imprinted","scene_22_c_merge")))
                    or (mode=="message" and (interaction.result or {}).get("status")=="correct"))
            if scene==ECHO_SCENE and scene!=prev[2]:
                self.accent,self.shine_duration=echoes,ECHO_DURATION
            else:
                self.accent=glints
                self.shine_duration=.96 if solved else (.64 if mode=="item_notification" else 0.)
            self.shine=self.shine_duration
            if solved:
                self.play_sound("clear")
            elif mode=="item_notification" and prev[-1]!=modal:
                self.play_sound("item")
            elif scene=="scene_22_c_transfer" and prev[2]!=scene:
                self.play_sound("transfer")
            self.source=previous
            self.timer=0.
            if prev[-1]=="white_door" and scene=="scene_17":
                self.duration,self.style=.64,"warm"
                self.play_sound("door")
            elif prev[1]!=key[1] and prev[1] and key[1]:
                self.duration,self.style=.42,"dark"
            elif visual or prev[3]:
                self.duration,self.style=.44,"blend"
            else:
                self.duration,self.style=(.25 if scene or prev[2] else .16),"blend"
        step=min(.05,max(0.,dt))
        if self.source is not None:
            self.timer+=step
            t=self.timer/self.duration
            if t>=1:
                self.source=None
            elif self.style=="blend":
                alpha=self.source.get_alpha()
                self.source.set_alpha(round(255*(1-smooth(t))))
                screen.blit(self.source,(0,0))
                self.source.set_alpha(alpha)
            else:
                if t<.5:
                    screen.blit(self.source,(0,0))
                screen.blit(curtain(screen.get_size(),t,self.style=="warm"),(0,0))
        if self.shine>0:
            self.shine=max(0.,self.shine-step)
            progress=1-self.shine/self.shine_duration
            if self.accent is echoes:
                for cue in PULSE_TIMES:
                    if progress-step/self.shine_duration < cue <= progress:
                        self.play_sound("pulse")
            screen.blit(self.accent(screen.get_size(),progress),(0,0))
