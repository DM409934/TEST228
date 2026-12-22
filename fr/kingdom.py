"""Kingdom state: stock, roster, fortress buildings, construction and the AI's development logic.
The player and the AI use exactly the same rules and the same costs."""
import math

from .settings import BUILDINGS, CFG, GW, GH, MAX_LEVEL, UNITS

CASTLE_POS = (10, 6)
GATE_POS = (15, 7)
RING = (8, 4, 15, 11)          # x0, y0, x1, y1 of the wall ring around the castle
TOWER_SPOTS = [(15, 4), (15, 11), (8, 4), (8, 11), (15, 6), (15, 9), (8, 7), (11, 4)]
BARRACKS_SPOTS = [(4, 6), (4, 9), (18, 6), (18, 9), (4, 3), (4, 12)]


class Building:
    def __init__(self, kind, gx, gy, level=1):
        self.kind, self.gx, self.gy, self.level = kind, gx, gy, level
        self.hp = self.max_hp

    @property
    def size(self):
        return BUILDINGS[self.kind]["size"]

    @property
    def max_hp(self):
        return int(BUILDINGS[self.kind]["hp"] * (1 + 0.6 * (self.level - 1)))

    def tiles(self):
        w, h = self.size
        return [(self.gx + i, self.gy + j) for i in range(w) for j in range(h)]


class Kingdom:
    def __init__(self, team, name, king):
        self.team, self.name, self.king = team, name, king
        self.reset()

    def reset(self):
        self.stock = dict(CFG["start_stock"])
        self.roster = {k: 0 for k in UNITS}
        self.roster.update(CFG["start_roster"])
        self.buildings = [Building("castle", *CASTLE_POS)]
        self.stats = {"built": 0, "units": 0}

    # ------------------------------------------------------------ economy
    def afford(self, cost):
        return all(self.stock.get(r, 0) >= cost.get(r, 0) for r in ("wood", "stone"))

    def pay(self, cost):
        for r in ("wood", "stone"):
            self.stock[r] -= cost.get(r, 0)

    def refund(self, cost, frac=0.5):
        for r in ("wood", "stone"):
            self.stock[r] += int(cost.get(r, 0) * frac)

    def count(self, kind):
        return sum(1 for b in self.buildings if b.kind == kind)

    def castle(self):
        return self.buildings[0]

    def total_units(self):
        return sum(self.roster.values())

    def cap(self):
        return min(20, 6 + 2 * self.count("barracks") + 2 * (self.castle().level - 1))

    # ------------------------------------------------------------ recruiting
    def recruit(self, kind):
        c = UNITS[kind]["cost"]
        if self.total_units() >= self.cap():
            return False, "Army is at its limit. Build a Barracks or upgrade the Castle."
        if not self.afford(c):
            return False, "Not enough resources."
        self.pay(c)
        self.roster[kind] += 1
        self.stats["units"] += 1
        return True, "%s recruited." % UNITS[kind]["label"]

    def dismiss(self, kind):
        if self.roster.get(kind, 0) > 0:
            self.roster[kind] -= 1
            self.refund(UNITS[kind]["cost"], 0.5)
            return True
        return False

    # ------------------------------------------------------------ building
    def building_at(self, gx, gy):
        for b in self.buildings:
            if (gx, gy) in b.tiles():
                return b
        return None

    def can_place(self, kind, gx, gy):
        w, h = BUILDINGS[kind]["size"]
        if gx < 0 or gy < 0 or gx + w > GW or gy + h > GH:
            return False
        for i in range(w):
            for j in range(h):
                if self.building_at(gx + i, gy + j):
                    return False
        return True

    def build(self, kind, gx, gy):
        c = BUILDINGS[kind]["cost"]
        if not self.can_place(kind, gx, gy):
            return False, "Cannot build here."
        if not self.afford(c):
            return False, "Not enough resources."
        self.pay(c)
        self.buildings.append(Building(kind, gx, gy))
        self.stats["built"] += 1
        return True, "%s built." % BUILDINGS[kind]["label"]

    def upgrade_cost(self, b):
        base = BUILDINGS[b.kind]["cost"]
        if b.kind == "castle":
            return {"wood": 6 * b.level, "stone": 4 * b.level}
        return {"wood": max(1, int(math.ceil(base["wood"] * 1.5 * b.level))),
                "stone": int(math.ceil(base["stone"] * 1.5 * b.level)) + (1 if b.kind != "wall" else 0)}

    def upgrade(self, b):
        if b.level >= MAX_LEVEL:
            return False, "Already at maximum level."
        c = self.upgrade_cost(b)
        if not self.afford(c):
            return False, "Not enough resources."
        self.pay(c)
        b.level += 1
        b.hp = b.max_hp
        return True, "%s upgraded to level %d." % (BUILDINGS[b.kind]["label"], b.level)

    def move(self, b, gx, gy):
        """Relocate a building (free, keeps level and hp)."""
        if b.kind == "castle":
            return False, "The castle cannot be moved."
        idx = self.buildings.index(b)
        self.buildings.remove(b)             # otherwise the building would block its own new spot
        ok = self.can_place(b.kind, gx, gy)
        if ok:
            b.gx, b.gy = gx, gy
        self.buildings.insert(idx, b)
        return (True, "Moved.") if ok else (False, "Cannot build here.")

    def demolish(self, b):
        if b.kind == "castle":
            return False, "The castle cannot be demolished."
        self.buildings.remove(b)
        self.refund(BUILDINGS[b.kind]["cost"], 0.5)
        return True, "Demolished (50% refunded)."

    # ------------------------------------------------------------ AI development
    def _ring_tiles(self):
        x0, y0, x1, y1 = RING
        t = []
        for x in range(x0, x1 + 1):
            t += [(x, y0), (x, y1)]
        for y in range(y0 + 1, y1):
            t += [(x0, y), (x1, y)]
        t.sort(key=lambda p: (-p[0], abs(p[1] - 7)))     # east side (facing the enemy) first
        return [p for p in t if p != GATE_POS]

    def _build_first(self, kind, spots):
        for gx, gy in spots:
            if self.can_place(kind, gx, gy):
                return self.build(kind, gx, gy)[0]
        return False

    def ai_develop(self, phase):
        """Spend this kingdom's stock the way the king's advisors would."""
        want = {"gatherer": 3, "guard": 2, "courier": 1, "carrier": 1}
        for _ in range(80):
            if phase == "pre":
                if self.total_units() < self.cap():
                    kinds = sorted(want, key=lambda k: self.roster[k] / want[k])
                    done = False
                    for k in kinds:
                        if self.recruit(k)[0]:
                            done = True
                            break
                    if done:
                        continue
                    break
                if self.count("barracks") < 1 and self._build_first("barracks", BARRACKS_SPOTS):
                    continue
                break
            else:
                if self.count("tower") < 2 and self._build_first("tower", TOWER_SPOTS):
                    continue
                if self.count("gate") < 1 and self._build_first("gate", [GATE_POS]):
                    continue
                if self.count("wall") < 12 and self._build_first("wall", self._ring_tiles()):
                    continue
                if self.castle().level < 2 and self.upgrade(self.castle())[0]:
                    continue
                if self.total_units() < self.cap() and self.recruit("guard")[0]:
                    continue
                if self.count("tower") < 4 and self._build_first("tower", TOWER_SPOTS):
                    continue
                if self.count("wall") < 27 and self._build_first("wall", self._ring_tiles()):
                    continue
                if self.count("barracks") < 2 and self._build_first("barracks", BARRACKS_SPOTS):
                    continue
                break
