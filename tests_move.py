import os, sys
os.environ["SDL_VIDEODRIVER"]="dummy"; os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,"/home/claude/forest_rivals")
import pygame
from fr import settings, i18n
settings.CFG["language"]="uk"; settings.save_user=lambda **kw: settings.CFG.update(kw)
import fr.game as gm; gm.save_user=settings.save_user
from fr.game import Game
from fr import fortress
g=Game(); g.start_new_game()
for _ in range(10): g.step(0,[pygame.event.Event(pygame.KEYDOWN,key=pygame.K_SPACE)])
fs=g.scene; k=g.player; k.stock.update(wood=50,stone=20)
k.build("barracks",4,6); k.build("tower",15,4); k.build("wall",15,5)
bar,tow,wall=k.buildings[1:4]
def click(gx,gy): g.step(0,[pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(fortress.OX+gx*30+5,fortress.OY+gy*30+5))])
# select tower, move onto wall tile (invalid), then onto free tile (valid)
click(15,4); assert fs.sel is tow; fs._start_move(); assert fs.moving is tow
click(15,5); print("invalid:",fs.msg[0], (tow.gx,tow.gy)); assert (tow.gx,tow.gy)==(15,4) and fs.moving is tow
fs.g.ensure_canvas(); fs.draw(g.canvas)
click(16,8); print("valid:",fs.msg[0],(tow.gx,tow.gy)); assert (tow.gx,tow.gy)==(16,8) and fs.moving is None
# 2x2 barracks can overlap its own old footprint
click(4,6); fs._start_move(); click(5,6); print("barracks:",(bar.gx,bar.gy)); assert (bar.gx,bar.gy)==(5,6)
# castle refuses
click(11,7); fs._start_move(); assert fs.moving is None
assert k.buildings[0].kind=="castle" and len(k.buildings)==4
# escape cancels
click(15,5); fs._start_move(); g.step(0,[pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE)]); assert fs.moving is None
fs.sel=tow; fs.g.ensure_canvas(); fs.draw(g.canvas); g.present()
pygame.image.save(g.screen,"/tmp/claude-0/-home-claude/91ffdc1c-7079-5aeb-a4a7-3cfceb301559/scratchpad/move.png")
print("MOVE OK; missed:",sorted(i18n.MISSED))
