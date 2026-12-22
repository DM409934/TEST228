import os, sys
os.environ["SDL_VIDEODRIVER"]="dummy"; os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,"/home/claude/forest_rivals")
import pygame
from fr import settings, i18n
settings.CFG["language"]="uk"
settings.save_user=lambda **kw: settings.CFG.update(kw)
import fr.game as gm; gm.save_user=settings.save_user
from fr.game import Game
from fr.forest import ForestScene
from fr.ai import ForestAI
g=Game(); g.start_new_game()
def key(k): g.step(0,[pygame.event.Event(pygame.KEYDOWN,key=k)])
for _ in range(10): key(pygame.K_SPACE); key(pygame.K_SPACE)
wins=[0,0]
for m in range(4):
    fs=g.scene; assert type(fs).__name__=="FortressScene"
    fs.draw(g.canvas)
    g.player.ai_develop("pre")      # stand-in for the human: recruit with what we have
    fs._go_forest()
    for _ in range(4):
        if type(g.scene).__name__=="StoryScene": key(pygame.K_SPACE); key(pygame.K_SPACE)
    sc=g.scene; assert type(sc).__name__=="ForestScene", type(sc)
    pa=ForestAI(0,sc.world); t=0
    while sc.world.winner is None and t<9000: pa.update(1/30); g.step(1/30,[]); t+=1
    wins[sc.world.winner]+=1
    print("mission",m+1,"winner",sc.world.winner,"t=%.0fs"%sc.world.time,"stock",g.player.stock,"| enemy stock",g.enemy.stock)
    key(pygame.K_RETURN); key(pygame.K_SPACE); key(pygame.K_SPACE)
    print("  after: missions",g.missions,"enemy bld",len(g.enemy.buildings),"enemy roster",g.enemy.roster)
g.scene.draw(g.canvas)
g.scene._go_war(); print(type(g.scene).__name__)
print("wins",wins,"MISSED",sorted(i18n.MISSED))
