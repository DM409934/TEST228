"""Forest entities: resource nodes, piles, units and wolves."""
import math
import random

from pygame.math import Vector2 as V

from .settings import UNITS

DEPOSIT_RADIUS = 85


class Node:
    def __init__(self, kind, pos, amount, variant=0):
        self.kind = kind
        self.pos = V(pos)
        self.amount = amount
        self.max = amount
        self.variant = variant
        self.radius = 16

    @property
    def alive(self):
        return self.amount > 0


class Pile:
    """Resources left on the ground. They do NOT count as delivered."""
    def __init__(self, kind, pos, n):
        self.kind = kind
        self.pos = V(pos)
        self.n = n
        self.radius = 10

    @property
    def alive(self):
        return self.n > 0


class Unit:
    team_unit = True

    def __init__(self, kind, team, pos):
        s = UNITS[kind]
        self.kind = kind
        self.team = team
        self.pos = V(pos)
        self.hp = self.max_hp = s["hp"]
        self.speed = s["speed"]
        self.cap = s["carry"]
        self.gather_time = s["gather"]
        self.dmg = s["dmg"]
        self.range = s["rng"]
        self.cd_max = s["cd"]
        self.carry_kind = None
        self.carry_n = 0
        self.order = None
        self.target = None
        self.dest = None
        self.phase = ""
        self.timer = 0.0
        self.cd = 0.0
        self.flash = 0.0
        self.auto = False
        self.anim = random.random() * 4
        self.facing = 1
        self.moving = False
        self.radius = 10
        self.selected = False
        self.gkind = None
        self.escort_since = 0

    @property
    def alive(self):
        return self.hp > 0

    @property
    def is_worker(self):
        return self.cap > 0

    # --------------------------------------------------------------- commands
    def stop(self):
        self.order = None
        self.target = None
        self.auto = False

    def cmd_move(self, pos):
        self.order, self.dest, self.target, self.auto = "move", V(pos), None, False

    def cmd_gather(self, node):
        if not self.is_worker:
            return self.cmd_move(node.pos)
        if self.carry_kind and self.carry_kind != node.kind and self.carry_n > 0:
            self.order, self.target, self.phase, self.gkind = "gather", node, "return", node.kind
        else:
            self.order, self.target, self.phase, self.gkind = "gather", node, "go", node.kind
        self.auto = False

    def cmd_attack(self, e, auto=False):
        self.order, self.target, self.auto = "attack", e, auto

    def cmd_pickup(self, pile):
        if not self.is_worker:
            return self.cmd_move(pile.pos)
        self.order, self.target, self.auto = "pickup", pile, False

    def cmd_deliver(self):
        if self.carry_n > 0:
            self.order, self.target, self.auto = "deliver", None, False
        else:
            self.stop()

    def cmd_escort(self, ally):
        self.order, self.target, self.auto = "escort", ally, False

    def hurt(self, dmg, src=None):
        self.hp -= dmg
        self.flash = 0.14

    # --------------------------------------------------------------- movement
    def _go(self, dest, dt, stop=4.0):
        d = dest - self.pos
        dist = d.length()
        if dist <= stop:
            return True
        step = min(dist - stop * 0.5, self.speed * dt)
        self.pos += d * (step / dist)
        if abs(d.x) > 1:
            self.facing = 1 if d.x > 0 else -1
        self.moving = True
        self.anim += dt * (self.speed / 28.0)
        return dist - step <= stop

    # --------------------------------------------------------------- update
    def update(self, dt, w):
        self.cd = max(0.0, self.cd - dt)
        self.flash = max(0.0, self.flash - dt)
        self.moving = False
        o = self.order
        if o == "move":
            if self._go(self.dest, dt, 5):
                self.order = None
        elif o == "gather":
            self._gather(dt, w)
        elif o == "deliver":
            if self._go(w.bases[self.team], dt, DEPOSIT_RADIUS - 20):
                self._deposit(w)
                self.order = None
        elif o == "pickup":
            self._pickup(dt, w)
        elif o == "attack":
            self._attack(dt, w)
        elif o == "escort":
            self._escort(dt, w)
        if self.order is None and self.kind == "guard":
            e = w.nearest_enemy(self, 175)
            if e:
                self.cmd_attack(e, auto=True)

    def _deposit(self, w):
        if self.carry_n > 0:
            w.deposit(self.team, self.carry_kind, self.carry_n, self)
        self.carry_n = 0
        self.carry_kind = None

    def _retarget(self, w):
        n = w.nearest_node(self.pos, self.gkind, maxd=650)
        self.target = n
        return n

    def _gather(self, dt, w):
        node = self.target
        if self.phase == "go":
            if node is None or not node.alive:
                node = self._retarget(w)
                if node is None:
                    if self.carry_n > 0:
                        self.phase = "return"
                    else:
                        self.stop()
                    return
            if self._go(node.pos + V(0, 14), dt, 8):
                self.phase, self.timer = "work", 0.0
        elif self.phase == "work":
            if node is None or not node.alive:
                self.phase = "return" if self.carry_n > 0 else "go"
                return
            self.timer += dt
            if self.timer >= self.gather_time:
                self.timer = 0.0
                node.amount -= 1
                self.carry_n += 1
                self.carry_kind = node.kind
                w.sound("chop" if node.kind == "wood" else "mine", self.pos)
                if self.carry_n >= self.cap or node.amount <= 0:
                    self.phase = "return"
        elif self.phase == "return":
            if self.carry_n <= 0:
                self.phase = "go"
            elif self._go(w.bases[self.team], dt, DEPOSIT_RADIUS - 20):
                self._deposit(w)
                self.phase = "go"
                if self.target is not None and not self.target.alive:
                    self._retarget(w)

    def _pickup(self, dt, w):
        p = self.target
        if p is None or not p.alive:
            if self.carry_n > 0:
                self.cmd_deliver()
            else:
                self.stop()
            return
        if self.carry_kind not in (None, p.kind) and self.carry_n > 0:
            self.cmd_deliver()
            return
        if self._go(p.pos, dt, 10):
            take = min(p.n, self.cap - self.carry_n)
            if take > 0:
                p.n -= take
                self.carry_n += take
                self.carry_kind = p.kind
                w.sound("pickup", self.pos)
            self.cmd_deliver()

    def _attack(self, dt, w):
        t = self.target
        if t is None or not t.alive:
            self.stop()
            return
        d = (t.pos - self.pos).length()
        reach = self.range + t.radius
        if self.auto and d > 280:
            self.stop()
            return
        if d > reach:
            self._go(t.pos, dt, reach * 0.8)
        else:
            if t.pos.x != self.pos.x:
                self.facing = 1 if t.pos.x > self.pos.x else -1
            if self.cd <= 0:
                self.cd = self.cd_max
                t.hurt(self.dmg, self)
                w.sound("hit", self.pos)

    def _escort(self, dt, w):
        a = self.target
        if a is None or not a.alive:
            self.stop()
            return
        e = w.nearest_enemy(self, 190, near=a.pos)
        if e:
            d = (e.pos - self.pos).length()
            reach = self.range + e.radius
            if d > reach:
                self._go(e.pos, dt, reach * 0.8)
            elif self.cd <= 0:
                self.cd = self.cd_max
                e.hurt(self.dmg, self)
                w.sound("hit", self.pos)
            return
        if (a.pos - self.pos).length() > 60:
            self._go(a.pos, dt, 40)


class Wolf:
    team = -1
    radius = 12

    def __init__(self, pos):
        self.pos = V(pos)
        self.home = V(pos)
        self.hp = self.max_hp = 44
        self.speed = 105
        self.dmg = 7
        self.cd = 0.0
        self.flash = 0.0
        self.anim = random.random() * 4
        self.facing = 1
        self.wander = V(pos)
        self.wt = random.uniform(0, 3)
        self.angry = False
        self.moving = False
        self.grudge = None
        self.howl = random.uniform(8, 30)

    @property
    def alive(self):
        return self.hp > 0

    def hurt(self, dmg, src=None):
        self.hp -= dmg
        self.flash = 0.14
        if src is not None and getattr(src, "team_unit", False):
            self.grudge = src

    def _go(self, dest, dt, speed, stop=3):
        d = dest - self.pos
        dist = d.length()
        if dist <= stop:
            return True
        step = min(dist, speed * dt)
        self.pos += d * (step / dist)
        if abs(d.x) > 1:
            self.facing = 1 if d.x > 0 else -1
        self.moving = True
        self.anim += dt * speed / 26.0
        return False

    def update(self, dt, w):
        self.cd = max(0.0, self.cd - dt)
        self.flash = max(0.0, self.flash - dt)
        self.moving = False
        self.howl -= dt
        if self.howl <= 0:
            self.howl = random.uniform(20, 45)
            w.sound("wolf", self.pos)
        tgt = self.grudge if (self.grudge and self.grudge.alive and (self.grudge.pos - self.pos).length() < 300) else None
        if tgt is None:
            self.grudge = None
            best, bd = None, 210
            for u in w.units:
                d = (u.pos - self.pos).length()
                if d < bd and (u.pos - self.home).length() < 520:
                    best, bd = u, d
            tgt = best
        self.angry = tgt is not None
        if tgt is not None:
            d = (tgt.pos - self.pos).length()
            if d > 20:
                self._go(tgt.pos, dt, self.speed, 16)
            elif self.cd <= 0:
                self.cd = 1.0
                tgt.hurt(self.dmg, self)
                w.sound("hit", self.pos)
                w.wolf_bite(tgt)
        else:
            self.wt -= dt
            if self.wt <= 0:
                self.wt = random.uniform(2, 5)
                a = random.uniform(0, math.tau)
                self.wander = self.home + V(math.cos(a), math.sin(a)) * random.uniform(20, 170)
            self._go(self.wander, dt, self.speed * 0.35)
