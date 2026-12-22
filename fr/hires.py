"""Resolution-independent rendering.

Scenes draw in logical 1280x720 coordinates onto a HiCanvas. The canvas is backed by a surface
of the real window size, so text, lines, panels and buttons are drawn natively (crisp) at any
resolution instead of being up-scaled from 1280x720 (blurry)."""
import pygame

_keep = {}          # id(surface) -> surface   (persistent sprites whose scaled copy may be cached)
_scaled = {}        # (id, k) -> scaled surface


def keep(surf):
    _keep[id(surf)] = surf
    return surf


def _sr(rect, k):
    """Scale a rect-like to an integer pygame.Rect without gaps."""
    if isinstance(rect, pygame.Rect):
        x, y, w, h = rect.x, rect.y, rect.w, rect.h
    else:
        x, y, w, h = rect
    x0, y0 = round(x * k), round(y * k)
    return pygame.Rect(x0, y0, max(1, round((x + w) * k) - x0) if w else 0, max(1, round((y + h) * k) - y0) if h else 0)


def _sw(w, k):
    return max(1, round(w * k)) if w else 0


def _sp(p, k):
    return (round(p[0] * k), round(p[1] * k))


class HiCanvas:
    def __init__(self, size, k):
        self.surf = pygame.Surface(size)
        self.k = k

    # --- minimal Surface API used by the scenes
    def get_width(self):
        return round(self.surf.get_width() / self.k)

    def get_height(self):
        return round(self.surf.get_height() / self.k)

    def get_size(self):
        return (self.get_width(), self.get_height())

    def fill(self, color, rect=None, special_flags=0):
        if rect is None:
            self.surf.fill(color)
        else:
            self.surf.fill(color, _sr(rect, self.k), special_flags)

    def set_at(self, pos, color):
        self.surf.fill(color, _sr((pos[0], pos[1], 1, 1), self.k))

    def blit(self, src, dest=(0, 0), area=None, special_flags=0):
        k = self.k
        if area is not None:
            area = pygame.Rect(area).clip(src.get_rect())
            if area.w <= 0 or area.h <= 0:
                return
            if id(src) in _keep and src.get_width() * src.get_height() * k * k < 80e6:
                # big persistent surface (world map): scale it once, then blit areas of the scaled copy
                big = self._scaled_whole(src)
                a = _sr(area, k)
                self.surf.blit(big, (round(dest[0] * k), round(dest[1] * k)), a, special_flags)
                return
            src = src.subsurface(area)
            cacheable = False
        else:
            cacheable = id(src) in _keep
        w, h = src.get_size()
        dx, dy = dest[0], dest[1]
        r = _sr((dx, dy, w, h), k)
        if (r.w, r.h) == (w, h):
            scaled = src
        else:
            key = (id(src), round(k, 4))
            scaled = _scaled.get(key) if cacheable else None
            if scaled is None:
                try:
                    scaled = pygame.transform.smoothscale(src, (r.w, r.h))
                except ValueError:
                    scaled = pygame.transform.scale(src, (r.w, r.h))
                if cacheable:
                    if len(_scaled) > 700:
                        _scaled.clear()
                    _scaled[key] = scaled
        self.surf.blit(scaled, r.topleft, None, special_flags)

    def _scaled_whole(self, src):
        key = (id(src), round(self.k, 4), "whole")
        big = _scaled.get(key)
        if big is None:
            for kk in [x for x in _scaled if len(x) == 3 and x[0] == id(src)]:
                del _scaled[kk]
            size = (round(src.get_width() * self.k), round(src.get_height() * self.k))
            try:
                big = pygame.transform.smoothscale(src, size)
            except ValueError:
                big = pygame.transform.scale(src, size)
            _scaled[key] = big
        return big


_installed = False


def install():
    """Make pygame.draw.* accept a HiCanvas (coordinates are scaled automatically)."""
    global _installed
    if _installed:
        return
    _installed = True
    d = pygame.draw
    o_rect, o_circle, o_line, o_ellipse, o_polygon = d.rect, d.circle, d.line, d.ellipse, d.polygon

    def rect(surf, color, r, width=0, *a, **kw):
        if isinstance(surf, HiCanvas):
            k = surf.k
            for key in list(kw):
                if key.startswith("border") and kw[key] > 0:
                    kw[key] = max(1, round(kw[key] * k))
            return o_rect(surf.surf, color, _sr(r, k), _sw(width, k), *a, **kw)
        return o_rect(surf, color, r, width, *a, **kw)

    def circle(surf, color, center, radius, width=0, *a, **kw):
        if isinstance(surf, HiCanvas):
            k = surf.k
            return o_circle(surf.surf, color, _sp(center, k), max(1, round(radius * k)), _sw(width, k), *a, **kw)
        return o_circle(surf, color, center, radius, width, *a, **kw)

    def line(surf, color, start, end, width=1):
        if isinstance(surf, HiCanvas):
            k = surf.k
            return o_line(surf.surf, color, _sp(start, k), _sp(end, k), _sw(width, k) or 1)
        return o_line(surf, color, start, end, width)

    def ellipse(surf, color, r, width=0):
        if isinstance(surf, HiCanvas):
            k = surf.k
            return o_ellipse(surf.surf, color, _sr(r, k), _sw(width, k))
        return o_ellipse(surf, color, r, width)

    def polygon(surf, color, points, width=0):
        if isinstance(surf, HiCanvas):
            k = surf.k
            return o_polygon(surf.surf, color, [_sp(p, k) for p in points], _sw(width, k))
        return o_polygon(surf, color, points, width)

    d.rect, d.circle, d.line, d.ellipse, d.polygon = rect, circle, line, ellipse, polygon
