"""Location B: the Fortress hub (construction, upgrades, recruitment, preparation)."""
import pygame

from . import assets, i18n, ui
from .settings import BUILDINGS, CFG, GH, GW, H, MAX_LEVEL, TEAM_COLORS, TEAM_NAMES, UNITS, UNIT_ORDER, W

T = 30
OX, OY = 24, 76
BUILD_KEYS = ["wall", "gate", "tower", "barracks"]


def draw_fortress(s, kingdom, t, ox, oy, mirror=False, hover=None, sel=None):
    g = assets.ground(t, GW, GH)
    if mirror:
        g = pygame.transform.flip(g, True, False)
    s.blit(g, (ox, oy))
    for b in sorted(kingdom.buildings, key=lambda b: b.gy + b.size[1]):
        w, h = b.size
        gx = GW - b.gx - w if mirror else b.gx
        img = assets.building(b.kind, b.level, kingdom.team, t)
        s.blit(img, (ox + gx * t, oy + (b.gy + h) * t - img.get_height()))
        if b is sel:
            pygame.draw.rect(s, (255, 230, 120), (ox + gx * t, oy + b.gy * t, w * t, h * t), 2)


class FortressScene:
    def __init__(self, game):
        self.g = game
        self.k = game.player
        self.mode = None
        self.sel = None
        self.spy = False
        self.msg = ("", 0.0)
        self.painting = False
        self.moving = None
        self.forest_btn = ui.Button((770, 616, 238, 62), "TO THE FOREST  >>", self._go_forest, color=(70, 120, 60),
                                    tip="Start another resource mission. You can gather as many times as you like.")
        self.war_btn = ui.Button((1018, 616, 238, 62), "FINAL WAR  >>", self._go_war, color=(150, 60, 50),
                                 tip="Declare the final war when you feel ready. Everything is lost afterwards.")
        self.spy_btn = ui.Button((770, 574, 238, 34), "Spy on enemy (Tab)", self._toggle_spy, color=(90, 60, 110))
        self.menu_btn = ui.Button((1018, 574, 238, 34), "Menu (Esc)", lambda: self.g.to_menu(), color=(100, 60, 54))
        self.recruit_btns = []
        for i, k in enumerate(UNIT_ORDER):
            self.recruit_btns.append(ui.Button((1156, 100 + i * 48, 92, 34), "Recruit", lambda k=k: self._recruit(k), tip=UNITS[k]["desc"]))
        self.build_btns = []
        for i, k in enumerate(BUILD_KEYS):
            b = ui.Button((782 + i * 92, 330, 88, 42), "%s\n" % BUILDINGS[k]["label"], lambda k=k: self._set_mode(k))
            self.build_btns.append((k, b))
        self.dem_btn = ui.Button((782 + 4 * 92, 330, 88, 42), "Demolish", lambda: self._set_mode("demolish"), color=(120, 60, 54))
        self.up_btn = ui.Button((782, 436, 170, 34), "Upgrade", self._upgrade, color=(70, 100, 130))
        self.move_btn = ui.Button((962, 436, 120, 34), "Move (V)", self._start_move, color=(90, 110, 70))
        self.del_btn = ui.Button((1092, 436, 150, 34), "Demolish", self._demolish_sel, color=(120, 60, 54))
        self.say("Welcome to %s. Recruit, build, then proceed." % self.k.name)

    def say(self, m):
        self.msg = (m, 5.0)

    # ---------------------------------------------------------------- actions
    def _start_move(self):
        if self.sel and self.sel.kind != "castle":
            self.moving = self.sel
            self.mode = None
            self.say("Click the new spot (Esc cancels).")
        elif self.sel:
            self.say("The castle cannot be moved.")

    def _set_mode(self, m):
        self.mode = None if self.mode == m else m
        self.sel = None
        self.moving = None
        self.g.audio.play("click", 0.5)

    def _toggle_spy(self):
        self.spy = not self.spy
        self.mode = None
        self.g.audio.play("click", 0.5)

    def _recruit(self, kind):
        ok, m = self.k.recruit(kind)
        self.say(m)
        self.g.audio.play("click" if ok else "hit", 0.6)

    def _upgrade(self):
        if self.sel:
            ok, m = self.k.upgrade(self.sel)
            self.say(m)
            self.g.audio.play("build" if ok else "hit", 0.7)

    def _demolish_sel(self):
        if self.sel:
            ok, m = self.k.demolish(self.sel)
            self.say(m)
            if ok:
                self.sel = None

    def _go_forest(self):
        if sum(self.k.roster[u] for u in ("courier", "carrier", "gatherer")) == 0:
            self.say("You need at least one worker (Courier, Carrier or Gatherer) for the forest.")
            return
        self.g.audio.play("horn", 0.7)
        self.g.start_mission()

    def _go_war(self):
        self.g.audio.play("horn", 0.7)
        self.g.to_prewar()

    def _tile(self, pos):
        gx, gy = (pos[0] - OX) // T, (pos[1] - OY) // T
        return (gx, gy) if 0 <= gx < GW and 0 <= gy < GH else None

    def _try_build(self, gx, gy, quiet=False):
        if self.mode == "demolish":
            b = self.k.building_at(gx, gy)
            if b:
                ok, m = self.k.demolish(b)
                self.say(m)
            return
        ok, m = self.k.build(self.mode, gx, gy)
        if ok:
            self.g.audio.play("build", 0.6)
        if not quiet or ok:
            self.say(m)

    # ---------------------------------------------------------------- input
    def handle_event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                if self.mode or self.sel or self.moving:
                    self.mode = self.sel = self.moving = None
                else:
                    self.g.to_menu()
            elif e.key == pygame.K_TAB:
                self._toggle_spy()
            elif e.key == pygame.K_RETURN:
                self._go_forest()
            elif e.key == pygame.K_m:
                self.g.audio.toggle()
            elif pygame.K_1 <= e.key <= pygame.K_4:
                self._set_mode(BUILD_KEYS[e.key - pygame.K_1])
            elif e.key == pygame.K_5:
                self._set_mode("demolish")
            elif e.key == pygame.K_v:
                self._start_move()
        elif e.type == pygame.MOUSEBUTTONDOWN:
            if e.button == 3:
                self.mode = self.sel = self.moving = None
                return
            if e.button != 1:
                return
            for b in [self.forest_btn, self.war_btn, self.spy_btn, self.menu_btn]:
                if b.click(e.pos):
                    return
            if self.spy:
                return
            for b in self.recruit_btns + [bb for _, bb in self.build_btns] + [self.dem_btn, self.up_btn, self.move_btn, self.del_btn]:
                if b.click(e.pos):
                    return
            tl = self._tile(e.pos)
            if tl and self.moving:
                ok, m = self.k.move(self.moving, *tl)
                self.say(m)
                if ok:
                    self.g.audio.play("build", 0.6)
                    self.moving = None
                return
            if tl:
                if self.mode:
                    self._try_build(*tl)
                    self.painting = self.mode == "wall"
                else:
                    self.sel = self.k.building_at(*tl)
        elif e.type == pygame.MOUSEBUTTONUP:
            self.painting = False
        elif e.type == pygame.MOUSEMOTION and self.painting and self.mode == "wall":
            tl = self._tile(e.pos)
            if tl and not self.k.building_at(*tl):
                self._try_build(*tl, quiet=True)

    def update(self, dt):
        m, t = self.msg
        self.msg = (m, max(0, t - dt))

    # ---------------------------------------------------------------- draw
    def draw(self, s):
        k = self.k
        s.fill((30, 34, 30))
        ui.panel(s, (0, 0, W, 62), fill=(24, 24, 32, 240))
        done = self.g.missions
        ui.text(s, "THE FORTRESS OF %s" % k.name.upper(), (16, 6), 22, (240, 205, 120), bold=True)
        ui.text(s, "War #%d  -  %s" % (self.g.cycle, "preparing for the forest mission" if done == 0 else "missions completed: %d. Keep gathering or start the war" % done), (16, 34), 15, (210, 210, 200))
        x = 640
        for r in ("wood", "stone"):
            s.blit(assets.icon(r, 24), (x, 18))
            ui.text(s, k.stock[r], (x + 30, 14), 26, (250, 240, 200), bold=True)
            x += 110
        ui.text(s, "Army %d/%d" % (k.total_units(), k.cap()), (900, 18), 20, (210, 235, 255), bold=True)
        ui.text(s, "Castle Lv.%d" % k.castle().level, (1040, 18), 20, (240, 205, 120), bold=True)
        mp = ui.mouse()
        # map
        if self.spy:
            en = self.g.enemy
            draw_fortress(s, en, T, OX, OY)
            ui.panel(s, (OX + 10, OY + 8, 380, 30), fill=(120, 30, 30, 220))
            ui.text(s, "SCOUTING REPORT: %s's fortress" % en.name, (OX + 20, OY + 12), 15, bold=True)
        else:
            draw_fortress(s, k, T, OX, OY, sel=self.sel)
            tl = self._tile(mp)
            if self.moving and tl:
                mb = self.moving
                idx = k.buildings.index(mb)
                k.buildings.remove(mb)
                okp = k.can_place(mb.kind, *tl)
                k.buildings.insert(idx, mb)
                gh = pygame.Surface((mb.size[0] * T, mb.size[1] * T), pygame.SRCALPHA)
                gh.fill((80, 255, 100, 110) if okp else (255, 80, 70, 110))
                s.blit(gh, (OX + tl[0] * T, OY + tl[1] * T))
            if self.mode and tl:
                if self.mode == "demolish":
                    pygame.draw.rect(s, (255, 90, 80), (OX + tl[0] * T, OY + tl[1] * T, T, T), 2)
                else:
                    w, h = BUILDINGS[self.mode]["size"]
                    okp = k.can_place(self.mode, *tl) and k.afford(BUILDINGS[self.mode]["cost"])
                    gh = pygame.Surface((w * T, h * T), pygame.SRCALPHA)
                    gh.fill((80, 255, 100, 90) if okp else (255, 80, 70, 90))
                    s.blit(gh, (OX + tl[0] * T, OY + tl[1] * T))
        pygame.draw.rect(s, (150, 120, 64), (OX - 2, OY - 2, GW * T + 4, GH * T + 4), 2)
        ui.text(s, "East gate faces the enemy", (OX + GW * T - 6, OY + GH * T + 4), 13, (180, 180, 170), "topright")
        # right panels
        ui.panel(s, (764, 70, 492, 230), "RECRUIT")
        for i, ku in enumerate(UNIT_ORDER):
            u = UNITS[ku]
            y = 100 + i * 48
            s.blit(assets.unit(ku, 0), (776, y - 4))
            ui.text(s, "%s  (have %d)" % (u["label"], k.roster[ku]), (816, y - 2), 16, bold=True)
            ui.text(s, "spd %d  carry %d  hp %d  dmg %d   cost %s" % (u["speed"], u["carry"], u["hp"], u["dmg"], ui.cost_str(u["cost"])), (816, y + 18), 13, (200, 200, 190))
            b = self.recruit_btns[i]
            b.enabled = (not self.spy) and k.afford(u["cost"]) and k.total_units() < k.cap()
            b.draw(s, mp)
        ui.panel(s, (764, 306, 492, 80), "BUILD  (keys 1-5)")
        for kk, b in self.build_btns:
            c = BUILDINGS[kk]["cost"]
            b.label = "%s\n%s" % (BUILDINGS[kk]["label"].replace("Watchtower", "Tower"), ui.cost_str(c))
            b.enabled = not self.spy and k.afford(c)
            b.active = self.mode == kk
            b.draw(s, mp, 13)
        self.dem_btn.active = self.mode == "demolish"
        self.dem_btn.enabled = not self.spy
        self.dem_btn.draw(s, mp, 13)
        ui.panel(s, (764, 392, 492, 84), "SELECTED BUILDING")
        b = self.sel
        if b and not self.spy:
            ui.text(s, "%s  Lv.%d   HP %d" % (BUILDINGS[b.kind]["label"], b.level, b.max_hp), (780, 414), 15)
            uc = k.upgrade_cost(b)
            self.up_btn.label = "Upgrade %s" % ui.cost_str(uc) if b.level < MAX_LEVEL else "Max level"
            self.up_btn.enabled = b.level < MAX_LEVEL and k.afford(uc)
            self.del_btn.enabled = b.kind != "castle"
            self.move_btn.enabled = b.kind != "castle"
            self.move_btn.active = self.moving is b
            self.up_btn.draw(s, mp, 14)
            self.move_btn.draw(s, mp, 14)
            self.del_btn.draw(s, mp, 14)
        else:
            ui.text(s, "Click a building to upgrade it. Castle upgrades raise the army limit.", (780, 424), 14, (200, 200, 190))
            ui.text(s, "Barracks: +2 army limit.  Towers shoot in the final war.", (780, 446), 14, (200, 200, 190))
        # intel
        en = self.g.enemy
        ui.panel(s, (764, 482, 492, 86), "INTELLIGENCE ON %s" % en.name.upper())
        ui.text(s, "Towers %d   Walls %d   Barracks %d   Castle Lv.%d" % (en.count("tower"), en.count("wall"), en.count("barracks"), en.castle().level), (780, 508), 15)
        ui.text(s, "Army: %s" % ", ".join("%d %s" % (v, i18n.t(UNITS[kk]["label"].lower())) for kk, v in en.roster.items() if v), (780, 530), 14, (210, 210, 200))
        self.spy_btn.active = self.spy
        self.spy_btn.draw(s, mp)
        self.menu_btn.draw(s, mp)
        self.forest_btn.draw(s, mp, 19)
        self.war_btn.draw(s, mp, 19)
        # bottom-left info
        ui.panel(s, (OX - 12, OY + GH * T + 24, GW * T + 24, 124))
        txt = ("MISSION: deliver %d wood and %d stone to your forest camp before %s does. Only delivered resources count; "
               "cargo in transit or on the ground does not." % (CFG["objective"]["wood"], CFG["objective"]["stone"], en.name))
        y = ui.draw_wrapped(s, txt, (OX + 2, OY + GH * T + 32), 14, GW * T - 6, (230, 225, 200))
        if done:
            ui.draw_wrapped(s, "Spend what you brought home, or go back for more. Declare the final war only when you are ready. (W = wood, S = stone)",
                            (OX + 2, y + 4), 14, GW * T - 6, (190, 215, 190))
        m, t = self.msg
        if t > 0:
            ui.text(s, m, (OX + 2, OY + GH * T + 106), 16, (255, 220, 120), bold=True)
        for b in self.recruit_btns:
            if b.tip and b.enabled and b.rect.collidepoint(mp):
                ui.tooltip(s, b.tip, mp)
        for b in (self.forest_btn, self.war_btn):
            if b.tip and b.rect.collidepoint(mp):
                ui.tooltip(s, b.tip, mp)
