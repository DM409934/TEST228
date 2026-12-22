import os, sys, random
os.environ["SDL_VIDEODRIVER"]="dummy"; os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,"/home/claude/forest_rivals")
import pygame
from fr.game import Game
from fr import forest, fortress, war, story
g=Game()
OUT="/tmp/claude-0/-home-claude/91ffdc1c-7079-5aeb-a4a7-3cfceb301559/scratchpad"
os.makedirs(OUT,exist_ok=True)
def shot(name):
    g.ensure_canvas(); g.scene.draw(g.canvas); pygame.image.save(g.canvas.surf, f"{OUT}/{name}.png")
def key(k): g.step(0,[pygame.event.Event(pygame.KEYDOWN,key=k)])
def click(pos): g.step(0,[pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=pos)])
def upd(n,dt=1/30):
    for _ in range(n): g.step(dt,[])
shot("menu")
g.start_new_game(); shot("story")
for _ in range(10): key(pygame.K_SPACE); key(pygame.K_SPACE)
print("scene after intro:", type(g.scene).__name__)
assert isinstance(g.scene, fortress.FortressScene)
fs=g.scene
fs._recruit("guard"); fs._recruit("courier"); fs._set_mode("barracks"); fs._try_build(4,6)
fs._set_mode("tower"); fs._try_build(15,4); fs._set_mode("wall")
for y in range(4,12): fs._try_build(15,y,True)
fs.sel=g.player.castle(); shot("fortress")
fs.spy=True; shot("fortress_spy"); fs.spy=False
print("stock",g.player.stock,"roster",g.player.roster,"cap",g.player.cap())
fs._go_forest(); print(type(g.scene).__name__)
for _ in range(3): key(pygame.K_SPACE); key(pygame.K_SPACE)
assert isinstance(g.scene, forest.ForestScene), g.scene
fsc=g.scene
upd(60)
key(pygame.K_a); print("selected",len(fsc.sel))
# player commands: gather nearest tree/rock
for u in fsc.sel:
    if u.is_worker:
        n=fsc.world.nearest_node(u.pos,"wood"); u.cmd_gather(n)
upd(400); shot("forest")
# click handling checks
click((600,300)); key(pygame.K_1)
g.step(0,[pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=3,pos=(700,400))])
fsc.paused=True; shot("paused"); fsc.paused=False
# let the player AI-help to finish
from fr.ai import ForestAI
pa=ForestAI(0,fsc.world)
t=0
while fsc.world.winner is None and t<4000:
    pa.update(1/30); g.step(1/30,[]); t+=1
print("winner",fsc.world.winner,"delivered",fsc.world.delivered,"t",fsc.world.time)
shot("forest_result")
key(pygame.K_RETURN); print(type(g.scene).__name__)
key(pygame.K_SPACE); key(pygame.K_SPACE); print(type(g.scene).__name__, g.missions, g.player.stock, g.player.roster)
fs=g.scene; shot("fortress_post")
g.enemy.ai_develop("post"); fs._set_mode("tower"); fs._try_build(8,4); fs._try_build(8,11)
fs._set_mode("wall")
for x in range(8,16): fs._try_build(x,4,True)
fs.sel=g.player.castle(); fs._upgrade(); shot("fortress_post2")
print("enemy bld",len(g.enemy.buildings),g.enemy.stock)
fs._go_war(); key(pygame.K_SPACE); key(pygame.K_SPACE); print(type(g.scene).__name__)
ws=g.scene; assert isinstance(ws, war.WarScene)
upd(150); shot("war1"); upd(300); shot("war2")
upd(700); print("phase",ws.phase, ws.stat); shot("war3")
assert ws.phase=="ruin"
upd(60); shot("war_ruin")
ws._done(); print(type(g.scene).__name__)
key(pygame.K_SPACE); key(pygame.K_SPACE); print(type(g.scene).__name__)
key(pygame.K_SPACE); key(pygame.K_SPACE)
print("cycle",g.cycle,"missions",g.missions,"stock",g.player.stock,"roster",g.player.roster,"bld",len(g.player.buildings), type(g.scene).__name__)
assert g.cycle==2 and len(g.player.buildings)==1
print("ALL OK")
