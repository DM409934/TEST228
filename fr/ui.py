"""Small UI toolkit: fonts, text, panels, buttons."""
import pygame

from . import hires, i18n

_fonts = {}
_mapper = [lambda p: p]


def set_mapper(fn):
    _mapper[0] = fn


def mouse():
    """Mouse position in logical (1280x720) coordinates."""
    return _mapper[0](pygame.mouse.get_pos())


def font(size, bold=False):
    k = (size, bold)
    if k not in _fonts:
        path = None
        for name in ("segoeui", "dejavusans", "liberationsans", "arial", "freesans", "ubuntu"):
            path = pygame.font.match_font(name, bold=bold)
            if path:
                break
        _fonts[k] = pygame.font.Font(path, size) if path else pygame.font.Font(None, int(size * 1.3))
    return _fonts[k]


def text(surf, s, pos, size=18, color=(240, 236, 224), anchor="topleft", bold=False, shadow=True):
    s = i18n.t(str(s))
    if isinstance(surf, hires.HiCanvas):
        k = surf.k
        f = font(max(6, round(size * k)), bold)
        img = f.render(s, True, color)
        r = img.get_rect()
        setattr(r, anchor, (round(pos[0] * k), round(pos[1] * k)))
        if shadow:
            sh = f.render(s, True, (10, 10, 14))
            o = max(1, round(k))
            surf.surf.blit(sh, r.move(o, o))
        surf.surf.blit(img, r)
        return pygame.Rect(r.x / k, r.y / k, r.w / k, r.h / k)
    f = font(size, bold)
    img = f.render(s, True, color)
    r = img.get_rect()
    setattr(r, anchor, pos)
    if shadow:
        sh = f.render(s, True, (10, 10, 14))
        surf.blit(sh, r.move(1, 1))
    surf.blit(img, r)
    return r


def wrap(s, size, width, bold=False):
    s = i18n.t(str(s))
    f = font(size, bold)
    lines = []
    for para in str(s).split("\n"):
        cur = ""
        for word in para.split(" "):
            t = (cur + " " + word).strip()
            if f.size(t)[0] <= width or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def draw_wrapped(surf, s, pos, size, width, color=(240, 236, 224), gap=3, bold=False):
    y = pos[1]
    for line in wrap(s, size, width, bold):
        text(surf, line, (pos[0], y), size, color, bold=bold)
        y += size + gap
    return y


def panel(surf, rect, title=None, fill=(26, 28, 36, 225), border=(150, 120, 64)):
    rect = pygame.Rect(rect)
    k = surf.k if isinstance(surf, hires.HiCanvas) else 1.0
    r = hires._sr(rect, k) if k != 1.0 else rect
    sf = pygame.Surface(r.size, pygame.SRCALPHA)
    rad = max(1, round(8 * k))
    pygame.draw.rect(sf, fill, sf.get_rect(), border_radius=rad)
    pygame.draw.rect(sf, border, sf.get_rect(), max(1, round(2 * k)), border_radius=rad)
    if k != 1.0:
        surf.surf.blit(sf, r.topleft)
    else:
        surf.blit(sf, rect)
    if title:
        text(surf, title, (rect.x + 12, rect.y + 6), 17, (240, 205, 120), bold=True)


def bar(surf, rect, frac, color, bg=(20, 20, 24), border=(0, 0, 0)):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, bg, rect)
    frac = max(0.0, min(1.0, frac))
    if frac > 0:
        pygame.draw.rect(surf, color, (rect.x, rect.y, max(1, int(rect.w * frac)), rect.h))
    pygame.draw.rect(surf, border, rect, 1)


class Button:
    def __init__(self, rect, label, cb, tip=None, color=(82, 104, 64)):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.cb = cb
        self.tip = tip
        self.color = color
        self.enabled = True
        self.active = False

    def draw(self, surf, mouse, size=17):
        hov = self.enabled and self.rect.collidepoint(mouse)
        c = self.color if self.enabled else (60, 60, 64)
        if hov:
            c = tuple(min(255, v + 28) for v in c)
        if self.active:
            c = (190, 150, 50)
        pygame.draw.rect(surf, c, self.rect, border_radius=6)
        pygame.draw.rect(surf, (225, 200, 130) if hov or self.active else (20, 20, 24), self.rect, 2, border_radius=6)
        col = (245, 242, 232) if self.enabled else (140, 140, 140)
        lines = str(self.label).split("\n")
        for i, ln in enumerate(lines):
            dy = (i - (len(lines) - 1) / 2) * (size + 2)
            text(surf, ln, (self.rect.centerx, self.rect.centery + dy), size, col, anchor="center", bold=True)

    def click(self, pos):
        if self.enabled and self.rect.collidepoint(pos):
            self.cb()
            return True
        return False


def tooltip(surf, s, mouse):
    lines = wrap(s, 15, 300)
    w = max(font(15).size(l)[0] for l in lines) + 16
    h = len(lines) * 18 + 10
    x = min(mouse[0] + 14, surf.get_width() - w - 4)
    y = min(mouse[1] + 18, surf.get_height() - h - 4)
    pygame.draw.rect(surf, (18, 18, 24), (x, y, w, h), border_radius=5)
    pygame.draw.rect(surf, (200, 170, 90), (x, y, w, h), 1, border_radius=5)
    for i, l in enumerate(lines):
        text(surf, l, (x + 8, y + 5 + i * 18), 15, shadow=False)


def cost_str(cost):
    parts = []
    w, st = ("\u0414", "\u041a") if i18n.lang == "uk" else ("W", "S")
    if cost.get("wood"):
        parts.append("%d%s" % (cost["wood"], w))
    if cost.get("stone"):
        parts.append("%d%s" % (cost["stone"], st))
    return " ".join(parts) or i18n.t("free")
