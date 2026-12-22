"""Procedurally drawn sprites and synthesized sound effects (no external files needed)."""
import math
import random
from array import array

import pygame

from . import hires
from .settings import CFG

TEAM_COL = {0: (64, 120, 230), 1: (214, 64, 64)}
TEAM_DARK = {0: (30, 62, 140), 1: (128, 28, 32)}
_cache = {}


def _c(key, fn):
    v = _cache.get(key)
    if v is None:
        v = _cache[key] = hires.keep(fn())
    return v


def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _surf(w, h):
    return pygame.Surface((int(w), int(h)), pygame.SRCALPHA)


# ----------------------------------------------------------------------------- terrain
def grass(w, h, seed=1):
    rng = random.Random(seed)
    s = pygame.Surface((w, h)).convert()
    s.fill((58, 108, 50))
    for _ in range(int(w * h / 900)):
        x, y = rng.randrange(w), rng.randrange(h)
        r = rng.randrange(14, 48)
        col = rng.choice([(52, 100, 46), (66, 120, 56), (60, 112, 52), (48, 94, 44)])
        pygame.draw.ellipse(s, col, (x - r, y - r // 2, r * 2, r))
    for _ in range(int(w * h / 260)):
        x, y = rng.randrange(w), rng.randrange(h)
        col = rng.choice([(40, 84, 38), (80, 136, 64), (74, 126, 58)])
        pygame.draw.line(s, col, (x, y), (x + rng.randint(-2, 2), y - rng.randint(3, 6)))
    for _ in range(int(w * h / 9000)):
        x, y = rng.randrange(w), rng.randrange(h)
        col = rng.choice([(240, 230, 120), (235, 235, 240), (220, 140, 200)])
        pygame.draw.circle(s, col, (x, y), 2)
    return s


def dirt_patch(surf, center, radius, seed=2):
    rng = random.Random(seed)
    for _ in range(60):
        a = rng.uniform(0, 6.28)
        d = rng.uniform(0, radius * 0.85)
        x, y = center[0] + math.cos(a) * d, center[1] + math.sin(a) * d * 0.8
        r = rng.randint(20, 46)
        pygame.draw.ellipse(surf, rng.choice([(128, 100, 66), (116, 90, 58), (138, 110, 74)]), (x - r, y - r * 0.6, r * 2, r * 1.2))


def ground(t, gw, gh, seed=5):
    def make():
        s = grass(gw * t, gh * t, seed)
        cx, cy = 12 * t, 8 * t
        rng = random.Random(seed)
        for _ in range(90):
            a = rng.uniform(0, 6.28)
            d = rng.uniform(0, 1)
            x, y = cx + math.cos(a) * d * 6.2 * t, cy + math.sin(a) * d * 4.2 * t
            r = rng.randint(int(t * 0.5), int(t * 1.1))
            pygame.draw.ellipse(s, rng.choice([(122, 98, 66), (132, 106, 72), (112, 90, 60)]), (x - r, y - r * 0.6, r * 2, r * 1.2))
        pygame.draw.rect(s, (126, 102, 68), (cx, 7 * t, gw * t - cx, 2 * t))
        return s
    return _c(("ground", t, gw, gh, seed), make)


# ----------------------------------------------------------------------------- nature
def tree(v=0):
    def make():
        s = _surf(70, 90)
        pygame.draw.ellipse(s, (0, 0, 0, 70), (8, 68, 54, 16))
        pygame.draw.rect(s, (96, 64, 34), (31, 50, 9, 28))
        pygame.draw.rect(s, (70, 46, 26), (36, 50, 4, 28))
        if v == 1:
            for i, (w, y) in enumerate([(46, 50), (38, 36), (28, 22), (18, 10)]):
                col = _mix((28, 84, 44), (60, 130, 66), i / 3)
                pygame.draw.polygon(s, col, [(35 - w // 2, y + 18), (35 + w // 2, y + 18), (35, y - 6)])
        else:
            base = (38, 100, 44) if v == 0 else (48, 118, 52)
            for i, (dx, dy, r) in enumerate([(-10, 4, 17), (11, 6, 16), (0, -6, 20), (-6, -16, 14), (9, -14, 13)]):
                pygame.draw.circle(s, _mix(base, (96, 160, 78), (i + 1) / 7), (35 + dx, 38 + dy), r)
            pygame.draw.circle(s, (110, 175, 90), (28, 22), 6)
        return s
    return _c(("tree", v), make)


def stump():
    def make():
        s = _surf(26, 20)
        pygame.draw.ellipse(s, (0, 0, 0, 60), (2, 10, 22, 8))
        pygame.draw.rect(s, (96, 64, 34), (7, 5, 12, 9))
        pygame.draw.ellipse(s, (170, 130, 80), (7, 2, 12, 6))
        return s
    return _c("stump", make)


def rock(v=0):
    def make():
        s = _surf(54, 42)
        pygame.draw.ellipse(s, (0, 0, 0, 70), (4, 28, 46, 12))
        pts = [[(6, 32), (10, 14), (24, 6), (40, 12), (48, 30), (30, 36)],
               [(4, 30), (14, 12), (30, 8), (46, 18), (50, 32), (26, 36)],
               [(8, 32), (8, 18), (22, 8), (36, 10), (46, 24), (44, 34)]][v % 3]
        pygame.draw.polygon(s, (118, 120, 128), pts)
        pygame.draw.polygon(s, (160, 162, 170), [pts[1], pts[2], pts[3], (30, 22)])
        pygame.draw.polygon(s, (82, 84, 92), [pts[3], pts[4], pts[5], (30, 22)])
        pygame.draw.polygon(s, (50, 52, 58), pts, 2)
        return s
    return _c(("rock", v), make)


def pile_icon(kind):
    def make():
        s = _surf(20, 16)
        if kind == "wood":
            for i in range(3):
                pygame.draw.rect(s, (150, 100, 52), (2, 2 + i * 4, 16, 4), border_radius=2)
                pygame.draw.circle(s, (210, 170, 110), (16, 4 + i * 4), 2)
        else:
            pygame.draw.polygon(s, (150, 152, 160), [(3, 14), (6, 5), (14, 3), (18, 14)])
            pygame.draw.polygon(s, (90, 92, 100), [(3, 14), (6, 5), (14, 3), (18, 14)], 1)
        return s
    return _c(("pile", kind), make)


def icon(kind, size=18):
    return _c(("icon", kind, size), lambda: pygame.transform.smoothscale(pile_icon(kind), (size, int(size * 0.8))))


# ----------------------------------------------------------------------------- units
def unit(kind, team, frame=0, flip=False):
    def make():
        s = _surf(34, 42)
        tc, td = TEAM_COL[team], TEAM_DARK[team]
        pygame.draw.ellipse(s, (0, 0, 0, 80), (5, 32, 24, 8))
        lo = [0, 2, 0, -2][frame % 4]
        skin = (236, 200, 160)
        if kind == "carrier":
            pygame.draw.rect(s, (128, 90, 50), (2, 12, 12, 18), border_radius=3)
            pygame.draw.rect(s, (96, 64, 34), (2, 12, 12, 18), 1, border_radius=3)
            pygame.draw.rect(s, (160, 120, 70), (4, 9, 8, 5), border_radius=2)
        pygame.draw.rect(s, (60, 50, 44), (11, 27 + max(0, lo), 4, 8 - max(0, lo)))
        pygame.draw.rect(s, (60, 50, 44), (19, 27 + max(0, -lo), 4, 8 - max(0, -lo)))
        body = {"courier": _mix(tc, (255, 255, 255), 0.35), "carrier": td, "gatherer": tc, "guard": (150, 154, 164)}[kind]
        pygame.draw.rect(s, body, (10, 14, 14, 15), border_radius=4)
        if kind == "guard":
            pygame.draw.rect(s, tc, (10, 14, 14, 4), border_radius=2)
        else:
            pygame.draw.rect(s, (70, 50, 30), (10, 24, 14, 2))
        pygame.draw.circle(s, skin, (17, 10), 6)
        pygame.draw.circle(s, (30, 30, 30), (20, 9), 1)
        if kind == "courier":
            pygame.draw.polygon(s, (60, 150, 80), [(10, 7), (24, 7), (20, 1), (13, 1)])
            pygame.draw.line(s, (250, 250, 250), (13, 2), (8, -1 + 2), 2)
            pygame.draw.line(s, (120, 80, 40), (11, 15), (23, 27), 2)
            pygame.draw.rect(s, (150, 100, 56), (20, 24, 7, 6), border_radius=2)
        elif kind == "carrier":
            pygame.draw.rect(s, (200, 190, 150), (11, 5, 12, 3))
        elif kind == "gatherer":
            pygame.draw.ellipse(s, (226, 196, 100), (9, 2, 16, 6))
            pygame.draw.ellipse(s, (200, 170, 80), (12, -1, 10, 6))
            pygame.draw.line(s, (110, 74, 40), (26, 30), (28, 14), 2)
            pygame.draw.polygon(s, (190, 192, 200), [(26, 14), (32, 12), (31, 19), (27, 18)])
        else:
            pygame.draw.circle(s, (170, 174, 186), (17, 8), 7)
            pygame.draw.rect(s, (170, 174, 186), (10, 8, 14, 3))
            pygame.draw.line(s, (60, 60, 70), (17, 9), (17, 13), 2)
            pygame.draw.line(s, (120, 84, 44), (28, 36), (28, 0), 2)
            pygame.draw.polygon(s, (220, 224, 232), [(26, 4), (30, 4), (28, -2)])
            pygame.draw.circle(s, tc, (9, 22), 6)
            pygame.draw.circle(s, (240, 240, 240), (9, 22), 2)
            pygame.draw.circle(s, (30, 30, 36), (9, 22), 6, 1)
        pygame.draw.circle(s, skin, (24, 21), 2)
        if flip:
            s = pygame.transform.flip(s, True, False)
        return s
    return _c(("unit", kind, team, frame % 4, flip), make)


def wolf(frame=0, flip=False, angry=False):
    def make():
        s = _surf(48, 34)
        pygame.draw.ellipse(s, (0, 0, 0, 70), (6, 24, 36, 8))
        lo = [0, 3, 0, -3][frame % 4]
        for x, o in [(12, lo), (16, -lo), (30, -lo), (34, lo)]:
            pygame.draw.line(s, (70, 70, 78), (x, 20), (x + o, 29), 3)
        pygame.draw.polygon(s, (100, 100, 110), [(6, 14), (2, 8), (12, 12)])
        pygame.draw.ellipse(s, (112, 112, 122), (8, 10, 28, 14))
        pygame.draw.ellipse(s, (140, 140, 150), (12, 10, 20, 7))
        pygame.draw.ellipse(s, (104, 104, 114), (30, 7, 14, 12))
        pygame.draw.polygon(s, (150, 150, 160), [(42, 12), (48, 15), (42, 18)])
        pygame.draw.polygon(s, (80, 80, 90), [(32, 8), (34, 1), (37, 8)])
        pygame.draw.circle(s, (255, 60, 40) if angry else (240, 200, 60), (38, 11), 2)
        if flip:
            s = pygame.transform.flip(s, True, False)
        return s
    return _c(("wolf", frame % 4, flip, angry), make)


def camp(team):
    def make():
        s = _surf(150, 130)
        tc, td = TEAM_COL[team], TEAM_DARK[team]
        pygame.draw.ellipse(s, (0, 0, 0, 60), (10, 80, 130, 44))
        for i in range(11):
            x = 14 + i * 12
            for y in (86, 112):
                pygame.draw.rect(s, (120, 84, 46), (x, y - 16, 7, 20))
                pygame.draw.polygon(s, (150, 108, 60), [(x, y - 16), (x + 7, y - 16), (x + 3, y - 22)])
        pygame.draw.polygon(s, tc, [(75, 30), (30, 96), (120, 96)])
        pygame.draw.polygon(s, td, [(75, 30), (75, 96), (120, 96)])
        pygame.draw.polygon(s, (30, 24, 20), [(75, 62), (64, 96), (86, 96)])
        pygame.draw.line(s, (90, 60, 30), (75, 30), (75, 4), 3)
        pygame.draw.polygon(s, tc, [(75, 4), (104, 10), (75, 18)])
        pygame.draw.rect(s, (130, 90, 50), (122, 100, 18, 12))
        pygame.draw.rect(s, (80, 56, 30), (122, 100, 18, 12), 1)
        return s
    return _c(("camp", team), make)


# ----------------------------------------------------------------------------- fortress buildings
STONE = (132, 134, 142)
STONE_D = (92, 94, 102)
STONE_L = (170, 172, 180)


def _bricks(s, rect, base=STONE, line=STONE_D):
    rect = tuple(int(v) for v in rect)
    pygame.draw.rect(s, base, rect)
    x, y, w, h = rect
    step = max(4, h // 4)
    for i, yy in enumerate(range(y, y + h, step)):
        pygame.draw.line(s, line, (x, yy), (x + w, yy))
        off = (i % 2) * step
        for xx in range(x + off, x + w, step * 2):
            pygame.draw.line(s, line, (xx, yy), (xx, min(yy + step, y + h)))
    pygame.draw.rect(s, line, rect, 1)


def _battle(s, x, y, w, t, col=STONE_L):
    n = max(2, int(w // (t * 0.3)))
    bw = w / (n * 2 - 1)
    for i in range(n):
        pygame.draw.rect(s, col, (x + i * 2 * bw, y - t * 0.14, bw, t * 0.14 + 1))


def building(kind, level, team, t, hurt=0.0):
    """Return (surface). Height may exceed footprint; blit anchored to footprint bottom-left."""
    def make():
        tc, td = TEAM_COL[team], TEAM_DARK[team]
        gold = (255, 205, 70)
        if kind == "wall":
            s = _surf(t, t + t * 0.3)
            _bricks(s, (0, t * 0.3, t, t))
            pygame.draw.rect(s, STONE_L, (0, t * 0.3, t, t * 0.2))
            _battle(s, 0, t * 0.3, t, t)
            if level > 1:
                pygame.draw.rect(s, gold if level > 2 else (205, 205, 215), (0, t * 0.55, t, max(2, t // 10)))
        elif kind == "gate":
            s = _surf(t, t + t * 0.5)
            _bricks(s, (0, t * 0.5, t, t))
            pygame.draw.rect(s, STONE_L, (0, t * 0.5, t, t * 0.15))
            _battle(s, 0, t * 0.5, t, t)
            pygame.draw.rect(s, (96, 62, 30), (t * 0.2, t * 0.85, t * 0.6, t * 0.65), border_top_left_radius=int(t * 0.3), border_top_right_radius=int(t * 0.3))
            pygame.draw.line(s, (50, 34, 20), (t * 0.5, t * 0.85), (t * 0.5, t * 1.5), 2)
            for yy in (1.05, 1.3):
                pygame.draw.line(s, (60, 60, 66), (t * 0.2, t * yy), (t * 0.8, t * yy), 2)
            pygame.draw.rect(s, gold if level > 1 else tc, (t * 0.4, t * 0.5, t * 0.2, t * 0.18))
        elif kind == "tower":
            s = _surf(t, t * 1.9)
            _bricks(s, (t * 0.08, t * 0.6, t * 0.84, t * 1.3))
            pygame.draw.rect(s, STONE_L, (0, t * 0.5, t, t * 0.2))
            _battle(s, 0, t * 0.5, t, t)
            pygame.draw.rect(s, (30, 30, 40), (t * 0.4, t * 1.0, t * 0.2, t * 0.35), border_radius=2)
            pygame.draw.line(s, (90, 60, 30), (t * 0.5, t * 0.5), (t * 0.5, t * 0.05), 2)
            pygame.draw.polygon(s, gold if level > 1 else tc, [(t * 0.5, t * 0.05), (t * (0.95 if level < 3 else 1.0), t * 0.17), (t * 0.5, t * 0.3)])
            if level > 2:
                pygame.draw.circle(s, gold, (int(t * 0.5), int(t * 1.6)), max(2, int(t * 0.1)))
        elif kind == "barracks":
            s = _surf(t * 2, t * 2.3)
            _bricks(s, (t * 0.1, t * 1.0, t * 1.8, t * 1.3), (150, 118, 80), (110, 82, 52))
            pygame.draw.polygon(s, td, [(0, t * 1.1), (t * 2, t * 1.1), (t * 1.7, t * 0.3), (t * 0.3, t * 0.3)])
            pygame.draw.polygon(s, tc, [(0, t * 1.1), (t * 1.0, t * 1.1), (t * 1.0, t * 0.3), (t * 0.3, t * 0.3)])
            pygame.draw.rect(s, (70, 46, 26), (t * 0.8, t * 1.5, t * 0.4, t * 0.8))
            pygame.draw.rect(s, (230, 220, 150), (t * 0.25, t * 1.45, t * 0.25, t * 0.25))
            pygame.draw.rect(s, (230, 220, 150), (t * 1.5, t * 1.45, t * 0.25, t * 0.25))
            if level > 1:
                pygame.draw.rect(s, gold if level > 2 else (205, 205, 215), (0, t * 1.1, t * 2, max(2, t // 9)))
            pygame.draw.polygon(s, (240, 240, 240), [(t * 1.0, t * 0.3), (t * 1.0, 0), (t * 1.3, t * 0.12)])
        else:  # castle
            h = t * 4.9
            s = _surf(t * 4, h)
            _bricks(s, (t * 0.15, t * 1.5, t * 3.7, t * 3.4))
            for cx in (0, 3):
                x = cx * t
                _bricks(s, (x, t * 0.9, t, t * 4.0), (146, 148, 156), STONE_D)
                _battle(s, x, t * 0.9, t, t)
                pygame.draw.polygon(s, tc, [(x - t * 0.1, t * 0.9), (x + t * 1.1, t * 0.9), (x + t * 0.5, t * 0.1)])
                pygame.draw.polygon(s, td, [(x + t * 0.5, t * 0.9), (x + t * 1.1, t * 0.9), (x + t * 0.5, t * 0.1)])
            _bricks(s, (t * 1.2, t * 0.4, t * 1.6, t * 3.6), (150, 152, 160), STONE_D)
            _battle(s, t * 1.2, t * 0.4, t * 1.6, t)
            pygame.draw.rect(s, (90, 58, 30), (t * 1.7, t * 3.3, t * 0.6, t * 1.6), border_top_left_radius=int(t * 0.3), border_top_right_radius=int(t * 0.3))
            for wx in (1.5, 2.2):
                pygame.draw.rect(s, (30, 30, 40), (t * wx, t * 1.3, t * 0.25, t * 0.5), border_radius=3)
                pygame.draw.rect(s, (30, 30, 40), (t * wx, t * 2.3, t * 0.25, t * 0.5), border_radius=3)
            pygame.draw.line(s, (90, 60, 30), (t * 2.0, t * 0.4), (t * 2.0, 0), 3)
            pygame.draw.polygon(s, gold if level > 1 else tc, [(t * 2.0, 0), (t * 2.0 + t * 0.9, t * 0.2), (t * 2.0, t * 0.4)])
            if level > 1:
                pygame.draw.rect(s, gold if level > 2 else (205, 205, 215), (t * 0.15, t * 1.5, t * 3.7, max(2, t // 8)))
            if level > 2:
                for cx in (0.5, 3.5):
                    pygame.draw.circle(s, gold, (int(t * cx), int(t * 0.5)), max(2, int(t * 0.12)))
        return s
    return _c(("bld", kind, level, team, t), make)


def rubble(w, h):
    def make():
        s = _surf(w, h)
        rng = random.Random(w * 31 + h)
        for _ in range(max(6, int(w * h / 60))):
            x, y = rng.uniform(0, w), rng.uniform(h * 0.3, h)
            r = rng.uniform(2, max(3, min(w, h) / 6))
            c = rng.choice([(90, 90, 98), (120, 120, 128), (70, 70, 78), (140, 110, 80)])
            pygame.draw.circle(s, c, (x, y), r)
        return s
    return _c(("rubble", int(w), int(h)), make)


# ----------------------------------------------------------------------------- audio
class Audio:
    def __init__(self):
        self.ok = False
        self.sounds = {}
        self.muted = not CFG.get("sound", True)
        self.volume = float(CFG.get("volume", 0.7))
        self.last = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            self.ok = True
            self._build()
        except Exception as exc:
            print("Audio disabled:", exc)

    def _mk(self, fn, dur, vol=0.4):
        sr = 22050
        n = int(sr * dur)
        a = array("h")
        for i in range(n):
            t = i / sr
            a.append(int(max(-1, min(1, fn(t, i / n))) * vol * 32000))
        return pygame.mixer.Sound(buffer=a.tobytes())

    def _build(self):
        rnd = random.Random(3)
        sin = math.sin
        tau = math.tau
        self.sounds = {
            "click": self._mk(lambda t, p: sin(tau * 880 * t) * (1 - p), 0.06, 0.25),
            "chop": self._mk(lambda t, p: (rnd.uniform(-1, 1) * 0.6 + sin(tau * 160 * t)) * (1 - p) ** 3, 0.1, 0.35),
            "mine": self._mk(lambda t, p: (rnd.uniform(-1, 1) * 0.4 + sin(tau * 620 * t) * 0.6) * (1 - p) ** 3, 0.09, 0.3),
            "pickup": self._mk(lambda t, p: sin(tau * (400 + 500 * p) * t) * (1 - p), 0.12, 0.3),
            "deliver": self._mk(lambda t, p: sin(tau * (660 if p < 0.45 else 990) * t) * (1 - p) ** 1.5, 0.22, 0.3),
            "hit": self._mk(lambda t, p: (rnd.uniform(-1, 1) + sin(tau * 90 * t)) * (1 - p) ** 2, 0.1, 0.4),
            "wolf": self._mk(lambda t, p: sin(tau * (300 + 260 * sin(p * 3.14) - 120 * p) * t) * sin(p * 3.14) ** 0.7, 0.7, 0.25),
            "horn": self._mk(lambda t, p: (sin(tau * 130 * t) + 0.5 * sin(tau * 195 * t) + 0.3 * sin(tau * 260 * t)) * min(1, p * 8) * (1 - p) ** 0.6, 0.9, 0.3),
            "collapse": self._mk(lambda t, p: rnd.uniform(-1, 1) * (1 - p) ** 2 * (0.5 + 0.5 * sin(tau * 22 * t)), 1.2, 0.5),
            "arrow": self._mk(lambda t, p: sin(tau * (1200 - 700 * p) * t) * (1 - p), 0.1, 0.15),
            "win": self._mk(lambda t, p: sin(tau * [523, 659, 784, 1047][min(3, int(p * 4))] * t) * (1 - (p * 4) % 1) ** 0.5, 0.8, 0.3),
            "lose": self._mk(lambda t, p: sin(tau * [392, 330, 262, 196][min(3, int(p * 4))] * t) * (1 - (p * 4) % 1) ** 0.5, 0.9, 0.3),
            "build": self._mk(lambda t, p: (rnd.uniform(-1, 1) * 0.5 + sin(tau * 240 * t)) * (1 - p) ** 2, 0.12, 0.3),
        }

    def play(self, name, vol=1.0):
        if not self.ok or self.muted:
            return
        import time
        now = time.time()
        if now - self.last.get(name, 0) < 0.06:
            return
        self.last[name] = now
        s = self.sounds.get(name)
        if s:
            s.set_volume(max(0.0, min(1.0, vol * self.volume)))
            s.play()

    def toggle(self):
        self.muted = not self.muted
