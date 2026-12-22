"""Location A: the Forest (resource-gathering mission, real-time)."""
import math

import pygame
from pygame.math import Vector2 as V

from . import assets, hires, ui
from .ai import ForestAI
from .entities import DEPOSIT_RADIUS
from .settings import CFG, H, TEAM_COLORS, TEAM_NAMES, UNITS, UNIT_ORDER, W
from .world import ForestWorld

MM_W = 210


class ForestScene:
    def __init__(self, game, world=None, auto_player=False):
        self.g = game
        self.world = world or ForestWorld([game.player, game.enemy], CFG["seed"])
        self.world.sound = lambda n, p=None: self._sound(n, p)
        self.ai = ForestAI(1, self.world, CFG["ai_difficulty"])
        self.auto_player = ForestAI(0, self.world, "normal") if auto_player else None
        wd = self.world
        self.cam = V(wd.bases[0].x - W / 2 + 200, wd.bases[0].y - H / 2 - 120)
        self._clamp()
        self.bg = assets.grass(wd.W, wd.H, 11)
        for i, b in enumerate(wd.bases):
            assets.dirt_patch(self.bg, b, 230, 5 + i)
        hires.keep(self.bg)
        self.mm_h = int(MM_W * wd.H / wd.W)
        self.mm = self._make_minimap()
        self.sel = []
        self.drag = None
        self.pings = []
        self.ticker = []
        self.ev_idx = 0
        self.paused = False
        self.over_t = 0.0
        self.msg_wolf_t = 0
        self.clock = 0.0
        self.buttons_pause = [ui.Button((W // 2 - 110, 300, 220, 42), "Resume", self._resume),
                              ui.Button((W // 2 - 110, 350, 220, 42), "Quit to menu", lambda: self.g.to_menu(), color=(120, 60, 54))]
        self.btn_continue = ui.Button((W // 2 - 130, 470, 260, 48), "Return to the fortress", self._finish, color=(150, 110, 40))
        self.hint_t = 14.0
        wd.event("Race the %s to the quota: %d wood and %d stone DELIVERED to your camp." % (TEAM_NAMES[1], wd.obj["wood"], wd.obj["stone"]), 0)
        self.g.audio.play("horn", 0.6)

    # ------------------------------------------------------------ helpers
    def _sound(self, name, pos):
        if pos is not None:
            c = self.cam + V(W / 2, H / 2)
            if (V(pos) - c).length() > 1100:
                return
            vol = max(0.15, 1 - (V(pos) - c).length() / 1100)
        else:
            vol = 0.8
        self.g.audio.play(name, vol)

    def _clamp(self):
        self.cam.x = max(0, min(self.world.W - W, self.cam.x))
        self.cam.y = max(0, min(self.world.H - H, self.cam.y))

    def _make_minimap(self):
        wd = self.world
        s = pygame.Surface((MM_W, self.mm_h))
        s.fill((44, 86, 40))
        k = MM_W / wd.W
        for p, _ in wd.deco:
            s.set_at((int(p.x * k), int(p.y * k)), (30, 66, 34))
        return s

    def _resume(self):
        self.paused = False

    def _finish(self):
        self.g.finish_mission(self.world)

    def mm_rect(self):
        return pygame.Rect(W - MM_W - 12, H - self.mm_h - 12, MM_W, self.mm_h)

    def mm_to_world(self, pos):
        r = self.mm_rect()
        return V((pos[0] - r.x) / MM_W * self.world.W, (pos[1] - r.y) / self.mm_h * self.world.H)

    def own_units(self):
        return [u for u in self.world.units if u.team == 0 and u.alive]

    def screen_to_world(self, p):
        return V(p) + self.cam

    # ------------------------------------------------------------ input
    def handle_event(self, e):
        wd = self.world
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.paused = not self.paused
            elif e.key == pygame.K_m:
                self.g.audio.toggle()
            if self.paused or wd.winner is not None:
                if wd.winner is not None and e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._finish()
                return
            if e.key == pygame.K_a:
                self._select(self.own_units())
            elif e.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                kind = UNIT_ORDER[e.key - pygame.K_1]
                self._select([u for u in self.own_units() if u.kind == kind])
            elif e.key == pygame.K_h:
                for u in self.sel:
                    u.cmd_deliver()
            elif e.key == pygame.K_s:
                for u in self.sel:
                    u.stop()
            elif e.key == pygame.K_SPACE:
                if self.sel:
                    c = sum((u.pos for u in self.sel), V()) / len(self.sel)
                else:
                    c = wd.bases[0]
                self.cam = c - V(W / 2, H / 2)
                self._clamp()
            return
        mpos = ui.mouse()
        if self.paused:
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for b in self.buttons_pause:
                    b.click(e.pos)
            return
        if wd.winner is not None:
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                self.btn_continue.click(e.pos)
            return
        if e.type == pygame.MOUSEBUTTONDOWN:
            if e.button == 1:
                if self.mm_rect().collidepoint(e.pos):
                    self.cam = self.mm_to_world(e.pos) - V(W / 2, H / 2)
                    self._clamp()
                    self.drag = None
                else:
                    self.drag = [e.pos, e.pos]
            elif e.button == 3:
                if self.mm_rect().collidepoint(e.pos):
                    self.command(self.mm_to_world(e.pos), minimap=True)
                else:
                    self.command(self.screen_to_world(e.pos))
        elif e.type == pygame.MOUSEMOTION and self.drag:
            self.drag[1] = e.pos
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag:
            a, b = self.drag
            self.drag = None
            shift = pygame.key.get_mods() & pygame.KMOD_SHIFT
            if (V(a) - V(b)).length() > 8:
                r = pygame.Rect(min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]), abs(a[1] - b[1]))
                r.topleft = (r.x + int(self.cam.x), r.y + int(self.cam.y))
                found = [u for u in self.own_units() if r.collidepoint(u.pos.x, u.pos.y - 12)]
            else:
                p = self.screen_to_world(b)
                cand = [u for u in self.own_units() if (u.pos - p - V(0, 12)).length() < 22]
                found = [min(cand, key=lambda u: (u.pos - p).length())] if cand else []
            if shift:
                found = list({id(u): u for u in self.sel + found}.values())
            self._select(found)

    def _select(self, units):
        for u in self.sel:
            u.selected = False
        self.sel = [u for u in units if u.alive]
        for u in self.sel:
            u.selected = True
        if self.sel:
            self.g.audio.play("click", 0.5)

    def command(self, wp, minimap=False):
        wd = self.world
        if not self.sel:
            return
        order = None
        if not minimap:
            for e in wd.units + wd.wolves:
                if e.team != 0 and e.alive and (e.pos - wp - V(0, 10)).length() < 24:
                    order = ("attack", e)
                    break
            if not order:
                for n in wd.nodes:
                    if n.amount > 0 and (n.pos - wp - V(0, 18)).length() < 34:
                        order = ("gather", n)
                        break
            if not order:
                for p in wd.piles:
                    if (p.pos - wp).length() < 24:
                        order = ("pickup", p)
                        break
            if not order:
                for u in self.own_units():
                    if u not in self.sel and (u.pos - wp - V(0, 10)).length() < 22 and u.is_worker:
                        order = ("escort", u)
                        break
            if not order and (wd.bases[0] - wp).length() < DEPOSIT_RADIUS:
                order = ("deliver", None)
        if order:
            kind, tgt = order
            self.pings.append([wp if tgt is None else tgt.pos, 0.5, (240, 80, 70) if kind == "attack" else (250, 230, 120)])
            for u in self.sel:
                if kind == "attack":
                    u.cmd_attack(tgt)
                elif kind == "gather":
                    u.cmd_gather(tgt)
                elif kind == "pickup":
                    u.cmd_pickup(tgt)
                elif kind == "escort":
                    if u.kind == "guard":
                        u.cmd_escort(tgt)
                    else:
                        u.cmd_move(tgt.pos)
                elif kind == "deliver":
                    u.cmd_deliver() if u.carry_n else u.cmd_move(wd.bases[0] + V(0, 60))
        else:
            n = len(self.sel)
            cols = max(1, math.ceil(math.sqrt(n)))
            for i, u in enumerate(self.sel):
                off = V((i % cols - (cols - 1) / 2) * 28, (i // cols - (n // cols) / 2) * 26)
                u.cmd_move(wp + off)
            self.pings.append([wp, 0.5, (140, 220, 255)])

    # ------------------------------------------------------------ update
    def update(self, dt):
        wd = self.world
        self.clock += dt
        self.hint_t -= dt
        if self.paused:
            return
        if wd.winner is not None:
            self.over_t += dt
            return
        if self.auto_player:
            self.auto_player.update(dt)
        self.ai.update(dt)
        wd.update(dt)
        self.sel = [u for u in self.sel if u.alive]
        # camera scroll
        keys = pygame.key.get_pressed()
        mx, my = ui.mouse()
        d = V(0, 0)
        focused = pygame.mouse.get_focused()
        if keys[pygame.K_LEFT] or (focused and mx <= 3):
            d.x -= 1
        if keys[pygame.K_RIGHT] or (focused and mx >= W - 4):
            d.x += 1
        if keys[pygame.K_UP] or (focused and my <= 3):
            d.y -= 1
        if keys[pygame.K_DOWN] or (focused and my >= H - 4):
            d.y += 1
        if d.length() > 0:
            self.cam += d.normalize() * 760 * dt
            self._clamp()
        for p in self.pings:
            p[1] -= dt
        self.pings = [p for p in self.pings if p[1] > 0]
        while self.ev_idx < len(wd.events):
            t, txt, team = wd.events[self.ev_idx]
            self.ev_idx += 1
            col = (255, 230, 150) if team is None else TEAM_COLORS[team]
            self.ticker.append([txt, col, 7.0])
        for t in self.ticker:
            t[2] -= dt
        self.ticker = [t for t in self.ticker if t[2] > 0][-6:]
        if wd.winner is not None:
            self.g.audio.play("win" if wd.winner == 0 else "lose")

    # ------------------------------------------------------------ draw
    def draw(self, s):
        wd = self.world
        cx, cy = int(self.cam.x), int(self.cam.y)
        s.blit(self.bg, (0, 0), (cx, cy, W, H))
        view = pygame.Rect(cx - 90, cy - 90, W + 180, H + 220)
        # base rings
        for t, b in enumerate(wd.bases):
            if view.collidepoint(b.x, b.y):
                bx, by = int(b.x - cx), int(b.y - cy)
                pygame.draw.circle(s, TEAM_COLORS[t], (bx, by + 8), DEPOSIT_RADIUS, 2)
        items = []
        for p, v in wd.deco:
            if view.collidepoint(p.x, p.y):
                items.append((p.y, 0, ("deco", p, v)))
        for n in wd.nodes:
            if view.collidepoint(n.pos.x, n.pos.y):
                items.append((n.pos.y, 1, ("node", n)))
        for p in wd.piles:
            if view.collidepoint(p.pos.x, p.pos.y):
                items.append((p.pos.y, 1, ("pile", p)))
        for t, b in enumerate(wd.bases):
            if view.collidepoint(b.x, b.y):
                items.append((b.y + 40, 1, ("camp", t, b)))
        for u in wd.units:
            if u.alive and view.collidepoint(u.pos.x, u.pos.y):
                items.append((u.pos.y, 2, ("unit", u)))
        for w in wd.wolves:
            if w.alive and view.collidepoint(w.pos.x, w.pos.y):
                items.append((w.pos.y, 2, ("wolf", w)))
        items.sort(key=lambda i: (i[0], i[1]))
        for _, _, it in items:
            k = it[0]
            if k == "deco":
                img = assets.tree(it[2])
                s.blit(img, (it[1].x - cx - 35, it[1].y - cy - 78))
            elif k == "node":
                n = it[1]
                if n.kind == "wood":
                    img = assets.tree(n.variant)
                    sc = 0.75 + 0.25 * n.amount / n.max
                    if sc < 0.999:
                        img = pygame.transform.smoothscale(img, (int(70 * sc), int(90 * sc)))
                    s.blit(img, (n.pos.x - cx - img.get_width() / 2, n.pos.y - cy - img.get_height() * 0.87))
                else:
                    img = assets.rock(n.variant)
                    sc = 0.7 + 0.3 * n.amount / n.max
                    if sc < 0.999:
                        img = pygame.transform.smoothscale(img, (int(54 * sc), int(42 * sc)))
                    s.blit(img, (n.pos.x - cx - img.get_width() / 2, n.pos.y - cy - img.get_height() * 0.75))
            elif k == "pile":
                p = it[1]
                img = assets.pile_icon(p.kind)
                s.blit(img, (p.pos.x - cx - 10, p.pos.y - cy - 8))
                ui.text(s, p.n, (p.pos.x - cx + 12, p.pos.y - cy - 12), 13)
            elif k == "camp":
                img = assets.camp(it[1])
                s.blit(img, (it[2].x - cx - 75, it[2].y - cy - 100))
            elif k == "unit":
                self._draw_unit(s, it[1], cx, cy)
            elif k == "wolf":
                w = it[1]
                x, y = w.pos.x - cx, w.pos.y - cy
                img = assets.wolf(int(w.anim) if w.moving else 0, w.facing < 0, w.angry)
                if w.flash > 0:
                    img = img.copy()
                    img.fill((120, 60, 60, 0), special_flags=pygame.BLEND_RGB_ADD)
                s.blit(img, (x - 24, y - 26))
                if w.hp < w.max_hp:
                    ui.bar(s, (x - 14, y - 32, 28, 4), w.hp / w.max_hp, (220, 70, 60))
        for p in self.pings:
            r = int(26 * (1.2 - p[1]))
            pygame.draw.circle(s, p[2], (int(p[0].x - cx), int(p[0].y - cy)), max(4, r), 2)
        if self.drag and (V(self.drag[0]) - V(self.drag[1])).length() > 8:
            a, b = self.drag
            r = pygame.Rect(min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]), abs(a[1] - b[1]))
            pygame.draw.rect(s, (120, 255, 140), r, 1)
            sf = pygame.Surface(r.size, pygame.SRCALPHA)
            sf.fill((120, 255, 140, 36))
            s.blit(sf, r)
        self._hud(s)
        if self.paused:
            self._overlay(s, "PAUSED", "Esc to resume", self.buttons_pause)
        elif wd.winner is not None:
            self._result(s)

    def _draw_unit(self, s, u, cx, cy):
        x, y = u.pos.x - cx, u.pos.y - cy
        if u.selected:
            pygame.draw.ellipse(s, (120, 255, 140), (x - 14, y - 6, 28, 14), 2)
        img = assets.unit(u.kind, u.team, int(u.anim) if u.moving else 0, u.facing < 0)
        if u.flash > 0:
            img = img.copy()
            img.fill((140, 50, 50, 0), special_flags=pygame.BLEND_RGB_ADD)
        bob = -1 if u.moving and int(u.anim * 2) % 2 else 0
        s.blit(img, (x - 17, y - 36 + bob))
        if u.order == "gather" and u.phase == "work":
            a = u.timer / max(0.1, u.gather_time)
            ui.bar(s, (x - 12, y - 46, 24, 4), a, (240, 220, 120))
        if u.carry_n > 0:
            s.blit(assets.icon(u.carry_kind, 16), (x - 18, y - 56))
            ui.text(s, u.carry_n, (x - 1, y - 58), 14)
        if u.hp < u.max_hp or u.selected:
            ui.bar(s, (x - 14, y - 40, 28, 4), u.hp / u.max_hp, (90, 220, 90) if u.team == 0 else (230, 80, 70))

    def _hud(self, s):
        wd = self.world
        ui.panel(s, (0, 0, W, 50), fill=(20, 22, 30, 215))
        for t in (0, 1):
            x = 14 if t == 0 else W - 14
            anchor = "topleft" if t == 0 else "topright"
            d = wd.delivered[t]
            ui.text(s, TEAM_NAMES[t] + (" (you)" if t == 0 else " (AI)"), (x, 4), 16, TEAM_COLORS[t], anchor, bold=True)
            for i, r in enumerate(("wood", "stone")):
                bx = 14 + i * 160 if t == 0 else W - 14 - 150 - i * 160
                s.blit(assets.icon(r, 16), (bx, 27))
                ui.bar(s, (bx + 22, 29, 90, 12), d[r] / wd.obj[r], (200, 160, 70) if r == "wood" else (160, 164, 180))
                ui.text(s, "%d/%d" % (d[r], wd.obj[r]), (bx + 118, 25), 14)
        ui.text(s, "DELIVERED RESOURCES ONLY", (W // 2, 6), 14, (240, 205, 120), "midtop", bold=True)
        ui.text(s, "carried or dropped loot does not count", (W // 2, 24), 13, (190, 190, 190), "midtop")
        # ticker
        y = 60
        for txt, col, life in self.ticker:
            ui.text(s, txt, (14, y), 15, col)
            y += 19
        # selection panel
        px, py, pw, ph = 12, H - 128, 520, 116
        ui.panel(s, (px, py, pw, ph))
        if self.sel:
            cnt = {}
            for u in self.sel:
                cnt[u.kind] = cnt.get(u.kind, 0) + 1
            x = px + 12
            ui.text(s, "Selected: %d" % len(self.sel), (x, py + 6), 16, (240, 205, 120), bold=True)
            for i, k in enumerate(UNIT_ORDER):
                if k in cnt:
                    s.blit(assets.unit(k, 0), (x + i * 112 - 2, py + 28))
                    ui.text(s, "%s x%d" % (UNITS[k]["label"], cnt[k]), (x + i * 112 + 36, py + 38), 14)
            carry = sum(u.carry_n for u in self.sel)
            ui.text(s, "Carrying: %d    Right-click: tree/rock = gather, enemy/wolf = attack," % carry, (x, py + 72), 14, (210, 210, 200))
            ui.text(s, "ally worker = guard escort, camp = deliver, pile = pick up", (x, py + 90), 14, (210, 210, 200))
        else:
            ui.text(s, "Drag to select units.   A: all   1-4: courier/carrier/gatherer/guard", (px + 12, py + 10), 14, (220, 220, 210))
            ui.text(s, "H: deliver cargo   S: stop   Space: camera   Esc: pause   M: mute", (px + 12, py + 30), 14, (220, 220, 210))
            ui.text(s, "Arrow keys / screen edge: scroll   Minimap: click to jump", (px + 12, py + 50), 14, (220, 220, 210))
            ui.text(s, "Gatherers and Carriers work. Guards escort and fight wolves/raiders.", (px + 12, py + 72), 14, (240, 205, 120))
        # minimap
        r = self.mm_rect()
        pygame.draw.rect(s, (0, 0, 0), r.inflate(6, 6))
        s.blit(self.mm, r)
        k = MM_W / self.world.W
        for n in self.world.nodes:
            s.set_at((int(r.x + n.pos.x * k), int(r.y + n.pos.y * k)), (200, 170, 80) if n.kind == "wood" else (200, 204, 216))
        for w in self.world.wolves:
            pygame.draw.rect(s, (255, 230, 60), (r.x + w.pos.x * k - 1, r.y + w.pos.y * k - 1, 3, 3))
        for t, b in enumerate(self.world.bases):
            pygame.draw.rect(s, TEAM_COLORS[t], (r.x + b.x * k - 4, r.y + b.y * k - 4, 8, 8))
        for u in self.world.units:
            if u.alive:
                pygame.draw.rect(s, TEAM_COLORS[u.team], (r.x + u.pos.x * k - 1, r.y + u.pos.y * k - 1, 3, 3))
        pygame.draw.rect(s, (255, 255, 255), (r.x + self.cam.x * k, r.y + self.cam.y * k, W * k, H * k), 1)

    def _overlay(self, s, title, sub, buttons):
        o = pygame.Surface((W, H), pygame.SRCALPHA)
        o.fill((0, 0, 0, 150))
        s.blit(o, (0, 0))
        ui.text(s, title, (W // 2, 220), 54, (240, 205, 120), "center", bold=True)
        ui.text(s, sub, (W // 2, 268), 18, (220, 220, 220), "center")
        mp = ui.mouse()
        for b in buttons:
            b.draw(s, mp)

    def _result(self, s):
        wd = self.world
        o = pygame.Surface((W, H), pygame.SRCALPHA)
        o.fill((0, 0, 0, 150))
        s.blit(o, (0, 0))
        win = wd.winner == 0
        ui.panel(s, (W // 2 - 300, 160, 600, 380))
        ui.text(s, "THE QUOTA IS DELIVERED" if win else "THE RIVALS DELIVERED FIRST", (W // 2, 200), 30, (240, 205, 120), "center", bold=True)
        ui.text(s, ("%s wins the race!" if win else "%s wins the race.") % TEAM_NAMES[wd.winner], (W // 2, 244), 22, TEAM_COLORS[wd.winner], "center", bold=True)
        y = 290
        for t in (0, 1):
            d = wd.delivered[t]
            ui.text(s, "%s: delivered %d wood, %d stone   |   units lost: %d" % (TEAM_NAMES[t], d["wood"], d["stone"], wd.lost[t]), (W // 2, y), 17, TEAM_COLORS[t], "center")
            y += 28
        ui.text(s, "Wolves slain by you: %d" % wd.wolves_slain[0], (W // 2, y + 6), 16, (220, 220, 220), "center")
        b = CFG["winner_bonus"]
        ui.text(s, "The winner also receives a bonus: +%d wood, +%d stone" % (b["wood"], b["stone"]), (W // 2, y + 36), 16, (240, 205, 120), "center")
        ui.text(s, "Only survivors return home. Resources go to the fortress stockpile.", (W // 2, y + 62), 15, (190, 190, 190), "center")
        self.btn_continue.draw(s, ui.mouse())
