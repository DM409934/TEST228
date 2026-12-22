"""Story screens, main menu and help."""
import math
import random

import pygame

from . import assets, hires, i18n, ui
from .settings_scene import SettingsScene
from .settings import CFG, H, KING_NAMES, TEAM_COLORS, TEAM_NAMES, W

INTRO = [
    ("Prologue: Two Kingdoms", "Once, in a dense forest, two mighty kingdoms stood: %s and %s.\n\n"
     "Only a river divided them, but the political gulf between them was far wider.\n\n"
     "Both kings considered themselves the rightful rulers of the surrounding lands. Each accused the other of stealing resources, "
     "violating borders and spying. Every dispute became a pretext for a new feud.\n\n"
     "Over the years of conflict the kingdoms spent vast stores of wood, stone and gold on fortifications and armies. "
     "Yet neither could ever win a final victory." % tuple(TEAM_NAMES)),
    ("The Intelligence Report", "One morning, scouts report to %s that the rival kingdom is preparing an invasion.\n\n"
     "The king immediately orders the whole kingdom to prepare for war.\n\nAcross the border, %s receives a very similar report. About %s." % (KING_NAMES[0], KING_NAMES[1], KING_NAMES[0])),
    ("The Plan", "Both kingdoms gather wood and stone. Both recruit workers and guards. Both build walls, gates and towers.\n\n"
     "Meanwhile the wolves of the forest, who were not consulted about any of this, are growing hungry."),
]

PRETEXTS = [
    "a disputed border cow", "an insulting hat worn at the harvest festival", "a map that was drawn upside down",
    "whose turn it was to apologise", "a bridge that both kingdoms claim to have not built", "a rumour about a rumour",
    "an unpaid toll of one (1) goose", "a poem considered rude in two dialects",
]


def mission_briefing(g):
    o = CFG["objective"]
    return [("Into the Forest", "Scouts have confirmed it: %s is gathering resources too.\n\nDeliver %d wood and %d stone to your camp before they do. "
             "Only resources physically DELIVERED count; cargo in transit or left on the ground does not.\n\n"
             "Beware the wolves. They attack both kingdoms equally, and they have no political views." % (TEAM_NAMES[1], o["wood"], o["stone"]))]


class StoryScene:
    def __init__(self, game, pages, on_done, title_color=(240, 205, 120)):
        self.g, self.pages, self.on_done = game, pages, on_done
        self.i = 0
        self.t = 0.0
        self.col = title_color
        self.bg = self._bg()

    def _bg(self):
        s = pygame.Surface((W, H))
        for y in range(H):
            c = (int(24 + 40 * y / H), int(22 + 26 * y / H), int(46 - 8 * y / H))
            pygame.draw.line(s, c, (0, y), (W, y))
        rng = random.Random(4)
        for _ in range(90):
            pygame.draw.circle(s, (220, 220, 240), (rng.randrange(W), rng.randrange(int(H * 0.55))), rng.choice([1, 1, 2]))
        pygame.draw.circle(s, (240, 235, 200), (W - 220, 110), 44)
        pygame.draw.polygon(s, (20, 30, 24), [(0, H), (0, H - 120), (200, H - 160), (500, H - 100), (900, H - 150), (W, H - 110), (W, H)])
        for t, x in ((0, 70), (1, W - 70 - 160)):
            img = assets.building("castle", 1, t, 40)
            s.blit(img, (x, H - 70 - img.get_height() + 30))
        o = pygame.Surface((W, H), pygame.SRCALPHA)
        o.fill((0, 0, 0, 40))
        s.blit(o, (0, 0))
        return hires.keep(s)

    def handle_event(self, e):
        adv = (e.type == pygame.KEYDOWN and e.key in (pygame.K_SPACE, pygame.K_RETURN)) or \
              (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1)
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.i = len(self.pages)
            return self.on_done()
        if not adv:
            return
        txt = i18n.t(self.pages[self.i][1])
        if self.t * 70 < len(txt):
            self.t = 1e6
            return
        self.i += 1
        self.t = 0.0
        self.g.audio.play("click", 0.4)
        if self.i >= len(self.pages):
            self.on_done()

    def update(self, dt):
        self.t += dt

    LINE, GAP = 28, 12

    def _layout(self, txt):
        """Wrapped lines per paragraph; blank paragraphs are dropped (no empty gaps)."""
        paras = [p for p in txt.split("\n") if p.strip()]
        return [ui.wrap(p, 22, 740) for p in paras]

    def draw(self, s):
        s.blit(self.bg, (0, 0))
        if self.i >= len(self.pages):
            return
        title, txt = (i18n.t(x) for x in self.pages[self.i])
        paras = self._layout(txt)
        body_h = sum(len(p) * self.LINE for p in paras) + self.GAP * (len(paras) - 1)
        ph = 62 + body_h + 52 + 30
        py = max(40, (H - ph) // 2 - 20)
        ui.panel(s, (W // 2 - 400, py, 800, ph), fill=(22, 20, 30, 225))
        ui.text(s, title, (W // 2, py + 16), 36, self.col, "midtop", bold=True)
        left = int(self.t * 70)
        y = py + 78
        for lines in paras:
            for ln in lines:
                if left <= 0:
                    break
                ui.text(s, ln[:left], (W // 2 - 370, y), 22, (235, 230, 215))
                left -= len(ln) + 1
                y += self.LINE
            else:
                y += self.GAP
                continue
            break
        ui.text(s, "Click / Space to continue   (Esc to skip)   -   page %d/%d" % (self.i + 1, len(self.pages)),
                (W // 2, py + ph - 30), 14, (160, 160, 170), "midtop")


class MenuScene:
    def __init__(self, game):
        self.g = game
        self.bg = StoryScene(game, [("", "")], lambda: None)._bg()
        items = []
        if self.g.in_game:
            items.append(("Resume", self._resume, (70, 120, 70)))
        items += [("New War", self._new, (150, 100, 36)), ("How to play", self._help, (70, 100, 130)),
                  ("Settings", self._settings, (90, 80, 120)), ("Quit", self._quit, (120, 60, 54))]
        self.btns = []
        y = 280
        for label, cb, col in items:
            self.btns.append(ui.Button((W // 2 - 140, y, 280, 50), label, cb, color=col))
            y += 58
        self.t = 0

    def _resume(self):
        self.g.scene = self.g.resume_scene

    def _new(self):
        self.g.start_new_game()

    def _help(self):
        self.g.scene = HelpScene(self.g, self)

    def _settings(self):
        self.g.scene = SettingsScene(self.g, self)

    def _quit(self):
        self.g.running = False

    def handle_event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in self.btns:
                if b.click(e.pos):
                    return
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_m:
                self.g.audio.toggle()
            elif e.key == pygame.K_RETURN:
                (self._resume if self.g.in_game else self._new)()

    def update(self, dt):
        self.t += dt

    def draw(self, s):
        s.blit(self.bg, (0, 0))
        bob = math.sin(self.t * 1.5) * 4
        ui.text(s, "FOREST RIVALS", (W // 2, 90 + bob), 80, (240, 205, 120), "midtop", bold=True)
        ui.text(s, "Every war starts from zero and ends in ruins.", (W // 2, 190), 22, (220, 215, 200), "midtop")
        ui.text(s, "War #%d" % self.g.cycle if self.g.in_game else "A satirical medieval RTS", (W // 2, 230), 18, (170, 170, 190), "midtop")
        mp = ui.mouse()
        for b in self.btns:
            b.draw(s, mp, 20)


class HelpScene:
    def __init__(self, game, back):
        self.g, self.back = game, back
        self.btn = ui.Button((W // 2 - 100, 640, 200, 44), "Back", self._back)

    def _back(self):
        self.g.scene = self.back

    def handle_event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.btn.click(e.pos)
        elif e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_RETURN):
            self._back()

    def update(self, dt):
        pass

    def draw(self, s):
        s.blit(self.back.bg, (0, 0))
        ui.panel(s, (60, 40, W - 120, 580), fill=(22, 20, 30, 235))
        ui.text(s, "HOW TO PLAY", (W // 2, 54), 34, (240, 205, 120), "midtop", bold=True)
        lines = [
            ("The cycle", "Fortress (recruit + build)  >  Forest (race for resources)  >  Fortress (spend the haul)  >  Final War  >  everything collapses  >  repeat."),
            ("Forest goal", "Deliver the quota of wood and stone to your camp before the AI kingdom. Only delivered resources count. No timer."),
            ("Units", "Courier: very fast, carries 1.   Carrier: slow, carries 6.   Gatherer: fastest at gathering, carries 3.   Guard: cannot gather, fights and escorts."),
            ("Forest controls", "Left-drag: select.  Right-click: tree/rock = gather, enemy or wolf = attack, ally worker = guard escort, camp = deliver, loot pile = pick up, ground = move."),
            ("Hotkeys", "A: all units.  1-4: courier / carrier / gatherer / guard.  H: deliver cargo.  S: stop.  Space: center camera.  Arrows or screen edge: scroll.  Esc: pause.  M: mute."),
            ("Fortress", "Recruit units, build Walls (drag to paint), Gates, Watchtowers and Barracks, click buildings to upgrade. Barracks and Castle upgrades raise the army limit. Tab: spy on the enemy."),
            ("Tips", "Wolves attack everyone. Guards protect workers and can raid enemy workers. Dropped cargo can be stolen. Survivors return home; the dead do not."),
            ("Config", "Edit config.json to change the quota, starting resources, AI difficulty (easy/normal/hard), wolves, map size and more."),
        ]
        y = 108
        for h, t in lines:
            ui.text(s, h, (90, y), 18, (240, 205, 120), bold=True)
            y = ui.draw_wrapped(s, t, (250, y), 16, W - 360, (225, 222, 210)) + 10
        self.btn.draw(s, ui.mouse())
