"""AI controller for a kingdom in the forest. It obeys exactly the same rules as the player."""
import math
import random

from pygame.math import Vector2 as V

from .entities import DEPOSIT_RADIUS

DIFF = {"easy": dict(tick=1.1, raid=85, raid_min=4), "normal": dict(tick=0.6, raid=45, raid_min=3),
        "hard": dict(tick=0.35, raid=28, raid_min=2)}


class ForestAI:
    def __init__(self, team, world, difficulty="normal"):
        self.team, self.w = team, world
        self.cfg = DIFF.get(difficulty, DIFF["normal"])
        self.t = random.random()
        self.raid_clock = self.cfg["raid"] * 0.6
        self.raiders = {}

    def _need(self, kind):
        w = self.w
        have = w.delivered[self.team][kind] + sum(u.carry_n for u in w.team_units(self.team) if u.carry_kind == kind)
        return w.obj[kind] - have

    def _pick_node(self, u, kind, load):
        w, base = self.w, self.w.bases[self.team]
        best, bs = None, 1e18
        for n in w.nodes:
            if n.kind != kind or n.amount <= 0:
                continue
            s = (n.pos - u.pos).length() + (n.pos - base).length() * (1.6 if u.kind == "courier" else 0.6)
            s += 90 * load.get(id(n), 0)
            for wf in w.wolves:
                if (wf.pos - n.pos).length() < 190:
                    s += 700
            s += random.random() * 40
            if s < bs:
                best, bs = n, s
        return best

    def update(self, dt):
        w, team = self.w, self.team
        if w.winner is not None:
            return
        self.t += dt
        self.raid_clock -= dt
        if self.t < self.cfg["tick"]:
            return
        self.t = 0.0
        mine = w.team_units(team)
        workers = [u for u in mine if u.is_worker]
        guards = [u for u in mine if not u.is_worker]
        load = {}
        assigned = {"wood": 0, "stone": 0}
        for u in workers:
            if u.order == "gather" and u.target is not None:
                load[id(u.target)] = load.get(id(u.target), 0) + 1
                assigned[u.gkind] += 1
        for u in workers:
            if u.order == "gather" or u.order == "deliver" or u.order == "pickup":
                continue
            if u.carry_n > 0:
                u.cmd_deliver()
                continue
            # scavenge nearby dropped piles (rule-abiding: still has to be delivered)
            piles = [p for p in w.piles if (p.pos - u.pos).length() < 260 and p.alive]
            if piles and self._need(piles[0].kind) > 0:
                u.cmd_pickup(piles[0])
                continue
            nw, ns = self._need("wood"), self._need("stone")
            if nw <= 0 and ns <= 0:
                continue
            kind = "wood" if (nw / (1 + assigned["wood"])) >= (ns * 1.0 / (1 + assigned["stone"])) else "stone"
            if (nw if kind == "wood" else ns) <= 0:
                kind = "stone" if kind == "wood" else "wood"
            n = self._pick_node(u, kind, load)
            if n:
                u.cmd_gather(n)
                load[id(n)] = load.get(id(n), 0) + 1
                assigned[kind] += 1
        # guards: escort workers, occasionally raid
        for g in list(self.raiders):
            if g not in mine or g.order != "attack" or w.time > self.raiders[g]:
                del self.raiders[g]
                if g in mine:
                    g.stop()
        if self.raid_clock <= 0 and len(guards) >= self.cfg["raid_min"]:
            self.raid_clock = self.cfg["raid"] * random.uniform(0.8, 1.3)
            foes = [u for u in w.team_units(1 - team) if u.is_worker]
            if foes:
                for g in guards[: max(1, len(guards) // 2)]:
                    f = min(foes, key=lambda e: (e.pos - g.pos).length())
                    g.cmd_attack(f)
                    self.raiders[g] = w.time + 28
                w.event("%s guards are raiding your workers!" % w.kingdoms[team].name, team)
        if workers:
            esc = {}
            for g in guards:
                if g.order == "escort" and g.target in workers:
                    esc[id(g.target)] = esc.get(id(g.target), 0) + 1
            for g in guards:
                if g in self.raiders or g.order in ("attack", "escort"):
                    continue
                ward = min(workers, key=lambda u: esc.get(id(u), 0) * 400 + (u.pos - g.pos).length())
                g.cmd_escort(ward)
                esc[id(ward)] = esc.get(id(ward), 0) + 1
        else:
            for g in guards:
                if g.order is None and (g.pos - w.bases[team]).length() > 140:
                    g.cmd_move(w.bases[team] + V(random.uniform(-80, 80), random.uniform(-80, 80)))
