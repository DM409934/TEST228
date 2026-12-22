"""Game controller: scene flow for the whole war cycle."""
import random

import pygame

from . import hires, i18n, story, ui
from .assets import Audio
from .fortress import FortressScene
from .forest import ForestScene
from .kingdom import Kingdom
from .settings import CFG, FPS, H, KING_NAMES, RES, TEAM_NAMES, W, save_user
from .settings_scene import SettingsScene
from .story import MenuScene, StoryScene
from .war import WarScene


class Game:
    def __init__(self, headless=False):
        pygame.init()
        pygame.display.set_caption("Forest Rivals")
        i18n.set_lang(CFG.get("language", "en"))
        hires.install()
        self.view = (0, 0, 1.0)
        self.canvas = hires.HiCanvas((W, H), 1.0)
        self.apply_display()
        ui.set_mapper(self.map_mouse)
        self.audio = Audio()
        self.clock = pygame.time.Clock()
        self.player = Kingdom(0, TEAM_NAMES[0], KING_NAMES[0])
        self.enemy = Kingdom(1, TEAM_NAMES[1], KING_NAMES[1])
        self.cycle = 1
        self.missions = 0
        self.running = True
        self.in_game = False
        self.resume_scene = None
        self.scene = None
        self.to_menu()

    # ------------------------------------------------------------ display
    def apply_display(self):
        if CFG.get("fullscreen"):
            flags, size = pygame.FULLSCREEN, (0, 0)
        else:
            flags, size = pygame.RESIZABLE, tuple(CFG.get("resolution", (W, H)))
        try:
            self.screen = pygame.display.set_mode(size, flags)
        except pygame.error:
            self.screen = pygame.display.set_mode((W, H))
        self.ensure_canvas()

    def ensure_canvas(self):
        """Canvas always matches the window size, so everything is drawn natively (no blur)."""
        sw, sh = self.screen.get_size()
        sc = min(sw / W, sh / H)
        dw, dh = max(1, int(W * sc)), max(1, int(H * sc))
        self.view = ((sw - dw) // 2, (sh - dh) // 2, dw / W)
        if self.canvas.surf.get_size() != (dw, dh) or abs(self.canvas.k - dw / W) > 1e-6:
            self.canvas = hires.HiCanvas((dw, dh), dw / W)

    def set_fullscreen(self, on):
        save_user(fullscreen=bool(on))
        self.apply_display()

    def map_mouse(self, p):
        ox, oy, sc = self.view
        return (int((p[0] - ox) / sc), int((p[1] - oy) / sc))

    def present(self):
        ox, oy, _ = self.view
        if ox or oy:
            self.screen.fill((0, 0, 0))
        self.screen.blit(self.canvas.surf, (ox, oy))

    # ------------------------------------------------------------ flow
    def to_menu(self):
        if self.scene is not None and not isinstance(self.scene, (MenuScene, story.HelpScene, StoryScene, SettingsScene)):
            self.resume_scene = self.scene
            self.in_game = True
        self.scene = MenuScene(self)

    def start_new_game(self):
        self.cycle = 1
        self.in_game = False
        self.resume_scene = None
        self._begin_cycle(first=True)

    def _begin_cycle(self, first=False):
        self.player.reset()
        self.enemy.reset()
        self.missions = 0
        self.in_game = True
        if first:
            pages = story.INTRO
        else:
            pages = [("War #%d" % self.cycle, "The ruins have been cleared away, and nobody learned anything.\n\n"
                      "This time the war is about %s.\n\nBoth kingdoms start again from zero: a castle, two gatherers and a modest stockpile."
                      % random.choice(story.PRETEXTS))]
        self.scene = StoryScene(self, pages, self.to_fortress)

    def to_fortress(self):
        self.enemy.ai_develop("pre")
        if self.missions:
            self.enemy.ai_develop("post")
        self.scene = FortressScene(self)
        self.in_game = True

    def start_mission(self):
        if self.missions == 0:
            self.scene = StoryScene(self, story.mission_briefing(self), self.to_forest)
        else:
            self.to_forest()

    def to_forest(self):
        self.scene = ForestScene(self)

    def finish_mission(self, world):
        b = CFG["winner_bonus"]
        for t, k in enumerate((self.player, self.enemy)):
            for r in RES:
                k.stock[r] += world.delivered[t][r]
            k.roster = world.survivors(t)       # only survivors come home; cargo not delivered is lost
        w = world.winner
        kw = (self.player, self.enemy)[w]
        for r in RES:
            kw.stock[r] += b[r]
        self.missions += 1
        txt = ("%s delivered the quota first.\n\nWinner's bonus: +%d wood, +%d stone.\n\nYou return to the fortress with %d wood and %d stone. "
               "Units lost: you %d, enemy %d." % (TEAM_NAMES[w], b["wood"], b["stone"], self.player.stock["wood"], self.player.stock["stone"],
                                                  world.lost[0], world.lost[1]))
        self.scene = StoryScene(self, [("Back at the Fortress", txt)], self.to_fortress)

    def to_prewar(self):
        self.enemy.ai_develop("pre")
        self.enemy.ai_develop("post")
        pages = [("The Final War", "Scouts report that %s is marching. Both kings are completely confident.\n\n"
                  "Your walls look strong. Your architects say so. They have said so before." % TEAM_NAMES[1])]
        self.scene = StoryScene(self, pages, lambda: setattr(self, "scene", WarScene(self)))

    def finish_war(self, war):
        txt = ("Both fortresses collapsed. %d buildings fell to enemy action; %d fell to the quality of their own construction.\n\n"
               "%s blames %s. %s blames %s.\n\nInstead of ending the conflict, both kings begin preparing for another war.\n\n"
               "Nothing is carried over. Every resource, unit, building and upgrade is gone."
               % (war.stat["by_enemy"], war.stat["by_incompetence"], KING_NAMES[0], KING_NAMES[1], KING_NAMES[1], KING_NAMES[0]))

        def nxt():
            self.cycle += 1
            self._begin_cycle()
        self.scene = StoryScene(self, [("Ruins", txt)], nxt, title_color=(230, 120, 100))

    # ------------------------------------------------------------ loop
    def step(self, dt, events):
        for e in events:
            if e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                d = dict(e.dict)
                d["pos"] = self.map_mouse(e.pos)
                e = pygame.event.Event(e.type, d)
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                self.set_fullscreen(not CFG.get("fullscreen"))
            else:
                self.scene.handle_event(e)
        self.scene.update(dt)

    def run(self):
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.step(dt, pygame.event.get())
            self.ensure_canvas()
            self.scene.draw(self.canvas)
            self.present()
            pygame.display.flip()
        pygame.quit()
