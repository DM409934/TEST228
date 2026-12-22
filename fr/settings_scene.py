"""Settings screen: language, volume, resolution, fullscreen."""
import pygame

from . import i18n, ui
from .settings import CFG, H, W, save_user

RESOLUTIONS = [(1280, 720), (1366, 768), (1600, 900), (1920, 1080)]


class SettingsScene:
    def __init__(self, game, back):
        self.g, self.back = game, back
        self.slider = pygame.Rect(400, 322, 420, 14)
        self.drag = False
        self.btn_lang = [("en", ui.Button((330, 196, 300, 46), "English", lambda: self._lang("en"))),
                         ("uk", ui.Button((650, 196, 300, 46), "Українська", lambda: self._lang("uk")))]
        self.vol_minus = ui.Button((330, 306, 48, 44), "-", lambda: self._vol(-0.1))
        self.vol_plus = ui.Button((842, 306, 48, 44), "+", lambda: self._vol(0.1))
        self.mute = ui.Button((330, 364, 300, 42), "", self._toggle_mute)
        self.res_btns = []
        for i, r in enumerate(RESOLUTIONS):
            self.res_btns.append((r, ui.Button((330 + i * 156, 452, 148, 42), "%dx%d" % r, lambda r=r: self._res(r))))
        self.full = ui.Button((330, 504, 300, 42), "", self._toggle_full)
        self.back_btn = ui.Button((540, 590, 200, 46), "Back", self._back, color=(120, 60, 54))

    # ---------------------------------------------------------- actions
    def _lang(self, code):
        i18n.set_lang(code)
        save_user(language=code)
        self.g.audio.play("click", 0.5)

    def _vol(self, d):
        v = round(max(0.0, min(1.0, self.g.audio.volume + d)), 2)
        self._set_vol(v)

    def _set_vol(self, v):
        self.g.audio.volume = v
        save_user(volume=v)
        self.g.audio.play("click", 1.0)

    def _toggle_mute(self):
        self.g.audio.toggle()
        save_user(sound=not self.g.audio.muted)
        self.g.audio.play("click", 0.6)

    def _res(self, r):
        save_user(resolution=list(r), fullscreen=False)
        self.g.apply_display()

    def _toggle_full(self):
        self.g.set_fullscreen(not CFG.get("fullscreen"))

    def _back(self):
        self.g.scene = self.back

    # ---------------------------------------------------------- scene API
    def _slider_set(self, x):
        v = (x - self.slider.x) / self.slider.w
        self._set_vol(round(max(0.0, min(1.0, v)) * 20) / 20)

    def handle_event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                self._back()
            elif e.key == pygame.K_LEFT:
                self._vol(-0.05)
            elif e.key == pygame.K_RIGHT:
                self._vol(0.05)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.slider.inflate(20, 30).collidepoint(e.pos):
                self.drag = True
                self._slider_set(e.pos[0])
                return
            for b in [b for _, b in self.btn_lang] + [self.vol_minus, self.vol_plus, self.mute, self.full, self.back_btn] + [b for _, b in self.res_btns]:
                if b.click(e.pos):
                    return
        elif e.type == pygame.MOUSEMOTION and self.drag:
            self._slider_set(e.pos[0])
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.drag = False

    def update(self, dt):
        pass

    def draw(self, s):
        s.blit(self.back.bg, (0, 0))
        ui.panel(s, (290, 70, 700, 580), fill=(22, 20, 30, 238))
        ui.text(s, "SETTINGS", (W // 2, 90), 36, (240, 205, 120), "midtop", bold=True)
        mp = ui.mouse()
        ui.text(s, "Language", (330, 160), 20, (240, 205, 120), bold=True)
        for code, b in self.btn_lang:
            b.active = i18n.lang == code
            b.draw(s, mp, 19)
        ui.text(s, "Sound", (330, 268), 20, (240, 205, 120), bold=True)
        v = self.g.audio.volume
        pygame.draw.rect(s, (20, 20, 26), self.slider, border_radius=7)
        pygame.draw.rect(s, (200, 160, 70), (self.slider.x, self.slider.y, int(self.slider.w * v), self.slider.h), border_radius=7)
        pygame.draw.circle(s, (250, 235, 190), (self.slider.x + int(self.slider.w * v), self.slider.centery), 12)
        ui.text(s, "%s: %d%%" % (i18n.t("Volume"), round(v * 100)), (self.slider.centerx, 288), 16, (225, 225, 215), "midtop")
        self.vol_minus.draw(s, mp, 24)
        self.vol_plus.draw(s, mp, 24)
        self.mute.label = "Sound: OFF" if self.g.audio.muted else "Sound: ON"
        self.mute.draw(s, mp, 18)
        ui.text(s, "Resolution", (330, 416), 20, (240, 205, 120), bold=True)
        for r, b in self.res_btns:
            b.active = (not CFG.get("fullscreen")) and tuple(CFG.get("resolution", (1280, 720))) == r
            b.draw(s, mp, 17)
        self.full.label = "Fullscreen: ON" if CFG.get("fullscreen") else "Fullscreen: OFF"
        self.full.active = bool(CFG.get("fullscreen"))
        self.full.draw(s, mp, 18)
        ui.text(s, "Changes are saved automatically.", (W // 2, 562), 15, (170, 170, 180), "midtop")
        self.back_btn.draw(s, mp, 19)
