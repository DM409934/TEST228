import os, sys
os.environ["SDL_VIDEODRIVER"]="dummy"; os.environ["SDL_AUDIODRIVER"]="dummy"
sys.path.insert(0,"/home/claude/forest_rivals")
from fr.game import Game
from fr.forest import ForestScene
from fr.war import WarScene
g=Game(); g.start_new_game(); g.player.roster["guard"]=2; g.enemy.roster["guard"]=2
fs=ForestScene(g); g.scene=fs
for u in fs.world.units[:4]: u.hurt(1)
for w in fs.world.wolves[:3]: w.hurt(1); w.pos=fs.world.units[0].pos+__import__("pygame").math.Vector2(30,0)
fs.draw(g.canvas)
ws=WarScene(g)
for _ in range(400): ws.update(1/30); 
for u in ws.units: u.flash=0.1
ws.draw(g.canvas); print("flash paths OK")
