"""Forest simulation (independent from rendering so it can be tested headless)."""
import math
import random

from pygame.math import Vector2 as V

from .entities import Node, Pile, Unit, Wolf
from .settings import AI_ECO, CFG, UNITS


class ForestWorld:
    def __init__(self, kingdoms, seed=None):
        self.rng = random.Random(seed)
        random.seed(seed)
        self.kingdoms = kingdoms
        self.W, self.H = CFG["forest_size"]
        self.bases = [V(360, self.H - 360), V(self.W - 360, 360)]
        self.obj = CFG["objective"]
        self.units, self.wolves, self.nodes, self.piles, self.deco = [], [], [], [], []
        self.delivered = [{"wood": 0, "stone": 0}, {"wood": 0, "stone": 0}]
        self.winner = None
        self.time = 0.0
        self.events = []
        self.lost = [0, 0]
        self.kills = [0, 0]
        self.wolves_slain = [0, 0]
        self.sound = lambda name, pos=None: None
        self._gen()
        for t in (0, 1):
            self.spawn_roster(t)

    # ------------------------------------------------------------ setup
    def mirror(self, p):
        return V(self.W - p.x, self.H - p.y)

    def _gen(self):
        r, W, H = self.rng, self.W, self.H
        placed = []

        def ok(p):
            return 60 < p.x < W - 60 and 60 < p.y < H - 60 and all(p.distance_to(b) > 250 for b in self.bases)

        def free(p, d):
            return all(p.distance_to(q) > d for q in placed)

        def cluster(kind, c, n, spread, amount, mirrored=True):
            for _ in range(n):
                for _try in range(12):
                    p = c + V(r.uniform(-spread, spread), r.uniform(-spread, spread))
                    q = self.mirror(p)
                    d = 40 if kind == "wood" else 46
                    if ok(p) and free(p, d) and free(q, d) and p.distance_to(q) > d:
                        for pp in ((p, q) if mirrored else (p,)):
                            v = r.randrange(3)
                            self.nodes.append(Node(kind, pp, amount, v))
                            placed.append(pp)
                        break

        P = self.bases[0]
        cluster("wood", P + V(430, -150), 9, 120, 5)
        cluster("stone", P + V(170, -430), 5, 90, 7)
        cluster("wood", P + V(150, -650), 6, 110, 5)
        cluster("stone", P + V(700, -40), 4, 80, 7)
        cluster("wood", V(W / 2, H / 2) + V(-160, 80), 8, 150, 5)
        cluster("stone", V(W / 2, H / 2) + V(60, -100), 6, 110, 8)
        for _ in range(9):
            cluster("wood", V(r.uniform(150, W - 150), r.uniform(150, H - 150)), r.randint(5, 9), 130, 5)
        for _ in range(5):
            cluster("stone", V(r.uniform(150, W - 150), r.uniform(150, H - 150)), r.randint(3, 5), 90, 7)
        for _ in range(520):
            p = V(r.uniform(30, W - 30), r.uniform(30, H - 30))
            if all(p.distance_to(b) > 260 for b in self.bases) and free(p, 44):
                self.deco.append((p, r.randrange(3)))
                placed.append(p)
        # border forest
        for _ in range(160):
            side = r.randrange(4)
            p = [V(r.uniform(0, W), r.uniform(0, 70)), V(r.uniform(0, W), r.uniform(H - 70, H)),
                 V(r.uniform(0, 70), r.uniform(0, H)), V(r.uniform(W - 70, W), r.uniform(0, H))][side]
            if all(p.distance_to(b) > 200 for b in self.bases):
                self.deco.append((p, r.randrange(3)))
        # wolves
        for _ in range(CFG["wolves"]):
            for _try in range(40):
                p = V(r.uniform(300, W - 300), r.uniform(300, H - 300))
                if all(p.distance_to(b) > 700 for b in self.bases):
                    self.wolves.append(Wolf(p))
                    break

    def spawn_roster(self, team):
        k = self.kingdoms[team]
        base = self.bases[team]
        toward = (V(self.W / 2, self.H / 2) - base).normalize()
        i = 0
        for kind in UNITS:
            for _ in range(k.roster.get(kind, 0)):
                a = math.atan2(toward.y, toward.x) + (i - 5) * 0.32
                p = base + V(math.cos(a), math.sin(a)) * (95 + (i % 3) * 14)
                u = Unit(kind, team, p)
                if team == 1 and u.is_worker:        # the rival economy is a bit slower than the player's
                    f = CFG.get("ai_work_speed") or AI_ECO.get(CFG["ai_difficulty"], 0.8)
                    u.speed *= f
                    u.gather_time /= f
                self.units.append(u)
                i += 1

    # ------------------------------------------------------------ queries
    def event(self, text, team=None):
        self.events.append((self.time, text, team))

    def team_units(self, team):
        return [u for u in self.units if u.team == team and u.alive]

    def nearest_node(self, pos, kind, maxd=None, avoid_wolves=False):
        best, bd = None, maxd if maxd else 1e9
        for n in self.nodes:
            if n.kind == kind and n.amount > 0:
                d = (n.pos - pos).length()
                if d < bd:
                    best, bd = n, d
        return best

    def nearest_enemy(self, src, radius, near=None):
        c = near if near is not None else src.pos
        best, bd = None, radius
        for u in self.units:
            if u.team != src.team and u.alive:
                d = (u.pos - c).length()
                if d < bd:
                    best, bd = u, d
        for w in self.wolves:
            if w.alive:
                d = (w.pos - c).length()
                if d < bd:
                    best, bd = w, d
        return best

    def wolf_bite(self, unit):
        pass

    # ------------------------------------------------------------ rules
    def deposit(self, team, kind, n, unit=None):
        self.delivered[team][kind] += n
        self.sound("deliver", self.bases[team])
        if self.winner is None and self.complete(team):
            self.winner = team
            self.event("%s delivered the full quota!" % self.kingdoms[team].name, team)

    def complete(self, team):
        d = self.delivered[team]
        return d["wood"] >= self.obj["wood"] and d["stone"] >= self.obj["stone"]

    # ------------------------------------------------------------ update
    def update(self, dt):
        if self.winner is not None:
            return
        self.time += dt
        for u in self.units:
            if u.alive:
                u.update(dt, self)
        for w in self.wolves:
            if w.alive:
                w.update(dt, self)
        self._separate()
        self._cleanup()
        self.nodes = [n for n in self.nodes if n.amount > 0] if any(n.amount <= 0 for n in self.nodes) else self.nodes
        self.piles = [p for p in self.piles if p.n > 0]

    def _separate(self):
        us = [u for u in self.units if u.alive]
        for i, a in enumerate(us):
            for b in us[i + 1:]:
                d = a.pos - b.pos
                dist = d.length()
                if 0 < dist < 16:
                    push = d * ((16 - dist) / dist * 0.5)
                    a.pos += push
                    b.pos -= push

    def _cleanup(self):
        for u in [u for u in self.units if not u.alive]:
            if u.carry_n > 0:
                self.piles.append(Pile(u.carry_kind, u.pos, u.carry_n))
            self.lost[u.team] += 1
            self.units.remove(u)
            self.event("%s %s was lost." % (self.kingdoms[u.team].name, UNITS[u.kind]["label"].lower()), u.team)
            self.sound("hit", u.pos)
        for w in [w for w in self.wolves if not w.alive]:
            self.wolves.remove(w)
            g = w.grudge
            if g is not None:
                self.wolves_slain[g.team] += 1
            self.event("A wolf has been slain.", None)

    def survivors(self, team):
        r = {k: 0 for k in UNITS}
        for u in self.units:
            if u.team == team and u.alive:
                r[u.kind] += 1
        return r
