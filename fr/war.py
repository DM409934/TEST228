"""The Final War: both fortresses clash, then collapse. Nothing carries over."""
import math
import random

import pygame
from pygame.math import Vector2 as V

from . import assets, hires, ui
from .fortress import draw_fortress
from .settings import BUILDINGS, CFG, GH, GW, H, TEAM_COLORS, TEAM_NAMES, KING_NAMES, UNITS, W

T = 22
OY = 190
OX = [24, W - 24 - GW * T]
T_BATTLE = 30.0

FAILS = [
    "{k} praised the wall's foundations. There were none.",
    "A committee voted to remove one support beam. Passed unanimously.",
    "The tower was finished ahead of schedule. It shows.",
    "Gate opened outward. It was supposed to open inward. It is now elsewhere.",
    "Mortar was diluted to save budget. It saved the budget.",
    "{k}'s architect blames the enemy. The enemy blames the architect.",
    "An advisor leaned on a wall to look confident.",
    "The castle's second floor was added without consulting the first.",
]


class WBuilding:
    def __init__(self, team, b):
        self.team, self.kind, self.level = team, b.kind, b.level
        w, h = b.size
        gx = GW - b.gx - w if team == 1 else b.gx
        self.rect = pygame.Rect(OX[team] + gx * T, OY + b.gy * T, w * T, h * T)
        self.hp = self.max = b.max_hp
        self.alive = True
        self.cd = random.random()
        self.shake = 0.0

    @property
    def pos(self):
        return V(self.rect.center)


class WUnit:
    def __init__(self, team, kind, pos):
        s = UNITS[kind]
        self.team, self.kind, self.pos = team, kind, V(pos)
        self.hp = self.max_hp = s["hp"]
        self.speed = s["speed"] * 0.8
        self.dmg = s["dmg"] * (1.3 if kind == "guard" else 1)
        self.range = s["rng"]
        self.cd = random.random()
        self.cdm = s["cd"]
        self.anim = random.random() * 4
        self.facing = 1 if team == 0 else -1
        self.moving = False
        self.radius = 10
        self.flash = 0.0

    @property
    def alive(self):
        return self.hp > 0


class WarScene:
    def __init__(self, game, ks=None):
        self.g = game
        self.ks = ks or [game.player, game.enemy]
        self.bld = [[WBuilding(t, b) for b in k.buildings] for t, k in enumerate(self.ks)]
        self.units = []
        for t, k in enumerate(self.ks):
            i = 0
            for kind in UNITS:
                for _ in range(k.roster.get(kind, 0)):
                    gx = (OX[0] + 17 * T) if t == 0 else (OX[1] + 7 * T)
                    self.units.append(WUnit(t, kind, (gx + random.uniform(-24, 24), OY + 7.6 * T + (i - 6) * 14)))
                    i += 1
        self.initial = [sum(k.roster.values()) for k in self.ks]
        self.time = 0.0
        self.phase = "battle"
        self.shots = []
        self.parts = []
        self.log = []
        self.events_done = 0
        self.fast = False
        self.collapse_t = 0.0
        self.ruin_t = 0.0
        self.stat = {"by_enemy": 0, "by_incompetence": 0, "lost": [0, 0]}
        self.bg = hires.keep(assets.grass(W, H, 21))
        self.ground = [assets.ground(T, GW, GH), hires.keep(pygame.transform.flip(assets.ground(T, GW, GH), True, False))]
        self.btn = ui.Button((W // 2 - 150, 600, 300, 52), "Continue", self._done, color=(150, 100, 36))
        self.done = False
        self.ev_times = [5, 10, 14.5, 19, 23]
        self.g.audio.play("horn", 1.0)
        self.say("The armies march. Each king is sure of victory.")

    def say(self, t, team=None):
        self.log.append([t, team, 8.0])
        self.log = self.log[-5:]

    def _done(self):
        if self.phase == "ruin":
            self.g.finish_war(self)

    # ------------------------------------------------------------ logic
    def _targets(self, u):
        foes = [e for e in self.units if e.team != u.team and e.alive]
        best, bd = None, 150 if u.kind != "courier" else 70
        for e in foes:
            d = (e.pos - u.pos).length()
            if d < bd:
                best, bd = e, d
        if best:
            return best
        bl = [b for b in self.bld[1 - u.team] if b.alive]
        if bl:
            return min(bl, key=lambda b: (b.pos - u.pos).length())
        return None

    def _damage_building(self, b, dmg, by_enemy=True):
        b.hp -= dmg
        b.shake = 0.15
        if b.hp <= 0 and b.alive:
            self._destroy(b, "enemy" if by_enemy else "incompetence")

    def _destroy(self, b, why):
        b.alive = False
        self.stat["by_enemy" if why == "enemy" else "by_incompetence"] += 1
        self.g.audio.play("collapse", 0.5 if why != "event" else 0.9)
        c = V(b.rect.center)
        n = max(8, b.rect.w * b.rect.h // 40)
        for _ in range(min(n, 40)):
            a = random.uniform(0, math.tau)
            sp = random.uniform(15, 90)
            self.parts.append([V(c) + V(random.uniform(-b.rect.w / 2, b.rect.w / 2), random.uniform(-b.rect.h / 2, b.rect.h / 2)),
                               V(math.cos(a), math.sin(a) - 0.6) * sp, random.uniform(0.6, 1.6), random.uniform(2, 6),
                               random.choice([(130, 130, 138), (170, 160, 150), (96, 96, 104), (150, 120, 80)])])

    def _fail_event(self):
        alive = [b for t in (0, 1) for b in self.bld[t] if b.alive]
        if not alive:
            return
        n = random.randint(1, 3)
        for b in random.sample(alive, min(n, len(alive))):
            self._destroy(b, "incompetence")
        k = random.choice(KING_NAMES)
        self.say(random.choice(FAILS).format(k=k))
        self.g.audio.play("collapse", 0.8)

    def update(self, dt):
        if self.phase == "ruin":
            self.ruin_t += dt
        dt *= CFG.get("war_speed", 1.0) * (3.0 if self.fast else 1.0)
        for p in self.parts:
            p[0] += p[1] * dt
            p[1].y += 140 * dt
            p[2] -= dt
        self.parts = [p for p in self.parts if p[2] > 0]
        for l in self.log:
            l[2] -= dt
        self.log = [l for l in self.log if l[2] > 0]
        self.shots = [[a, b, life - dt, c] for a, b, life, c in self.shots if life - dt > 0]
        for t in (0, 1):
            for b in self.bld[t]:
                b.shake = max(0, b.shake - dt)
        if self.phase == "ruin":
            return
        self.time += dt
        if self.phase == "battle":
            self._battle(dt)
            if self.events_done < len(self.ev_times) and self.time >= self.ev_times[self.events_done]:
                self.events_done += 1
                self._fail_event()
            if self.time >= T_BATTLE:
                self.phase = "collapse"
                self.say("The final collapse begins. Both fortresses fail at the same moment.")
                self.g.audio.play("collapse", 1.0)
        elif self.phase == "collapse":
            self.collapse_t += dt
            for u in self.units:
                u.hp -= 30 * dt
            self._battle_units_only(dt)
            left = [b for t in (0, 1) for b in self.bld[t] if b.alive]
            if left and int(self.collapse_t / 0.1) > int((self.collapse_t - dt) / 0.1):
                self._destroy(random.choice(left), "incompetence")
            if not left:
                self._cleanup()
                self.phase = "ruin"
                self.units = []
                self.say("%s: 'This is %s's fault.'  %s: 'No, %s's.'" % (KING_NAMES[0], KING_NAMES[1], KING_NAMES[1], KING_NAMES[0]))
                self.g.audio.play("lose", 0.6)

    def _cleanup(self):
        for u in [u for u in self.units if not u.alive]:
            self.stat["lost"][u.team] += 1
            self.units.remove(u)

    def _battle_units_only(self, dt):
        self._cleanup()

    def _battle(self, dt):
        for u in self.units:
            u.cd -= dt
            u.flash = max(0, u.flash - dt)
            u.moving = False
            if not u.alive:
                continue
            if u.kind == "courier" and random.random() < 0.004:
                u.pos.y += random.choice([-40, 40])
            tg = self._targets(u)
            if tg is None:
                continue
            isb = isinstance(tg, WBuilding)
            tp = tg.pos
            reach = u.range + (14 if isb else tg.radius)
            d = (tp - u.pos).length()
            if d > reach:
                step = u.pos + (tp - u.pos).normalize() * u.speed * dt
                u.facing = 1 if tp.x > u.pos.x else -1
                u.pos = step
                u.moving = True
                u.anim += dt * 4
            elif u.cd <= 0:
                u.cd = u.cdm
                if isb:
                    self._damage_building(tg, u.dmg * 1.6)
                else:
                    tg.hp -= u.dmg
                    tg.flash = 0.12
                self.g.audio.play("hit", 0.3)
        for t in (0, 1):
            for b in self.bld[t]:
                if not b.alive or b.kind not in ("tower", "castle"):
                    continue
                b.cd -= dt
                rng, per, dmg = (200, 1.3, 7 + 3 * b.level) if b.kind == "tower" else (180, 1.8, 6 + 3 * b.level)
                if b.cd <= 0:
                    foes = [e for e in self.units if e.team != t and e.alive and (e.pos - b.pos).length() < rng]
                    if foes:
                        e = min(foes, key=lambda e: (e.pos - b.pos).length())
                        e.hp -= dmg
                        e.flash = 0.12
                        b.cd = per
                        self.shots.append([V(b.pos.x, b.rect.top), V(e.pos), 0.18, TEAM_COLORS[t]])
                        self.g.audio.play("arrow", 0.25)
                    else:
                        b.cd = 0.3
        self._cleanup()

    # ------------------------------------------------------------ input
    def handle_event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_SPACE:
                self.fast = not self.fast
            elif e.key == pygame.K_m:
                self.g.audio.toggle()
            elif e.key == pygame.K_ESCAPE:
                self.g.to_menu()
            elif e.key == pygame.K_RETURN and self.phase == "ruin":
                self._done()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.phase == "ruin" and self.ruin_t > 0.8:
            self.btn.click(e.pos)

    # ------------------------------------------------------------ draw
    def draw(self, s):
        s.blit(self.bg, (0, 0))
        for t in (0, 1):
            s.blit(self.ground[t], (OX[t], OY))
            pygame.draw.rect(s, (60, 50, 34), (OX[t] - 2, OY - 2, GW * T + 4, GH * T + 4), 2)
        items = []
        for t in (0, 1):
            for b in self.bld[t]:
                items.append((b.rect.bottom, 0, b))
        for u in self.units:
            items.append((u.pos.y, 1, u))
        items.sort(key=lambda i: (i[0], i[1]))
        for _, _, o in items:
            if isinstance(o, WBuilding):
                if o.alive:
                    img = assets.building(o.kind, o.level, o.team, T)
                    ox = random.randint(-1, 1) if o.shake > 0 else 0
                    s.blit(img, (o.rect.x + ox, o.rect.bottom - img.get_height()))
                    if o.hp < o.max:
                        ui.bar(s, (o.rect.x, o.rect.y - 4, o.rect.w, 3), o.hp / o.max, (230, 80, 70))
                else:
                    s.blit(assets.rubble(o.rect.w, max(8, o.rect.h)), o.rect.topleft)
            else:
                img = assets.unit(o.kind, o.team, int(o.anim) if o.moving else 0, o.facing < 0)
                if o.flash > 0:
                    img = img.copy()
                    img.fill((140, 50, 50, 0), special_flags=pygame.BLEND_RGB_ADD)
                s.blit(img, (o.pos.x - 17, o.pos.y - 36))
        for a, b, life, c in self.shots:
            pygame.draw.line(s, c, a, b, 2)
        for p in self.parts:
            pygame.draw.circle(s, p[4], (int(p[0].x), int(p[0].y)), max(1, int(p[3] * min(1, p[2]))))
        if self.phase == "collapse":
            dust = pygame.Surface((W, H), pygame.SRCALPHA)
            dust.fill((150, 130, 100, min(90, int(self.collapse_t * 40))))
            s.blit(dust, (0, 0))
        # header
        ui.panel(s, (0, 0, W, 120), fill=(20, 20, 28, 235))
        ui.text(s, "THE FINAL WAR", (W // 2, 8), 30, (240, 205, 120), "midtop", bold=True)
        for t in (0, 1):
            x = 20 if t == 0 else W - 20
            an = "topleft" if t == 0 else "topright"
            nb = sum(1 for b in self.bld[t] if b.alive)
            nu = sum(1 for u in self.units if u.team == t)
            ui.text(s, "%s - %s" % (TEAM_NAMES[t], KING_NAMES[t]), (x, 10), 20, TEAM_COLORS[t], an, bold=True)
            ui.text(s, "Buildings %d   Soldiers %d" % (nb, nu), (x, 38), 16, (220, 220, 220), an)
        frac = min(1.0, self.time / T_BATTLE)
        ui.text(s, "STRUCTURAL INTEGRITY OF THE REALMS", (W // 2, 50), 13, (200, 200, 200), "midtop")
        ui.bar(s, (W // 2 - 220, 68, 440, 14), 1 - frac, (110, 200, 110) if frac < 0.6 else (230, 160, 60) if frac < 0.85 else (230, 70, 60))
        ui.text(s, "Space: x3 speed   M: mute", (W // 2, 90), 13, (170, 170, 170), "midtop")
        y = 128
        for t, team, life in self.log:
            ui.text(s, t, (W // 2, y), 17, TEAM_COLORS[team] if team is not None else (255, 235, 170), "midtop", bold=True)
            y += 22
        if self.phase == "ruin":
            self._summary(s)

    def _summary(self, s):
        o = pygame.Surface((W, H), pygame.SRCALPHA)
        o.fill((0, 0, 0, 120))
        s.blit(o, (0, 0))
        ui.panel(s, (W // 2 - 330, 230, 660, 340))
        ui.text(s, "BOTH KINGDOMS LIE IN RUINS", (W // 2, 252), 30, (240, 205, 120), "center", bold=True)
        ui.text(s, "Buildings destroyed by the enemy: %d" % self.stat["by_enemy"], (W // 2, 304), 18, (230, 230, 230), "center")
        ui.text(s, "Buildings destroyed by their own construction quality: %d" % self.stat["by_incompetence"], (W // 2, 332), 18, (230, 200, 160), "center")
        ui.text(s, "Soldiers fielded: %d vs %d" % tuple(self.initial), (W // 2, 360), 18, (230, 230, 230), "center")
        ui.text(s, "%s: \"This is clearly %s's fault.\"" % (KING_NAMES[0], KING_NAMES[1]), (W // 2, 410), 18, TEAM_COLORS[0], "center")
        ui.text(s, "%s: \"Nonsense. It is %s's fault.\"" % (KING_NAMES[1], KING_NAMES[0]), (W // 2, 438), 18, TEAM_COLORS[1], "center")
        ui.text(s, "Resources, units, buildings and upgrades: all lost.", (W // 2, 480), 16, (200, 200, 200), "center")
        if self.ruin_t > 0.8:
            self.btn.draw(s, ui.mouse())
