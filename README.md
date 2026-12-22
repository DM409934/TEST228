# Forest Rivals

A satirical 2D medieval RTS (Python + Pygame). Two kingdoms race for resources in the forest, build up their
fortresses, go to the final war... and both collapse. Every war starts from zero. No permanent progression.

## Run
    pip install -r requirements.txt
    python main.py          (Windows: run.bat, Linux/macOS: ./run.sh)

Python 3.9+ and pygame 2.5+. All graphics and sounds are generated in code, no external assets required.

## Game cycle
Fortress (recruit/build) > Forest mission (race for wood + stone) > back to the Fortress > as many more forest missions as you like > declare the Final War when YOU feel ready > collapse > reset > new war.
The rival kingdom keeps developing between missions too; its workers are a bit slower than yours (config: ai_work_speed).

* **Forest:** deliver the quota (default 30 wood, 15 stone) to your camp before the AI. No timer. Only resources physically
  delivered count - cargo in transit or dropped on the ground does not. The AI follows the same rules.
* **Units:** Courier (very fast, carries 1), Carrier (slow, carries 6), Gatherer (fast gatherer, carries 3), Guard (fights, escorts, cannot gather).
* **Wolves** attack both kingdoms. Guards protect workers; guards can raid enemy workers. Dropped cargo can be picked up by anyone.
* **Fortress:** Wall (drag to paint), Gate, Watchtower, Barracks, upgrades (level 1-3), recruitment. Barracks and Castle upgrades raise the army limit.
  Tab = spy on the enemy fortress. The AI kingdom has its own fortress and uses the same costs.
* **Final War:** armies and towers fight, then both fortresses collapse. Everything is reset.

## Controls
Forest: left-drag select; right-click: tree/rock gather, enemy/wolf attack, ally worker = guard escort, camp = deliver, loot = pick up, ground = move.
A all units, 1-4 by type, H deliver, S stop, Space camera, arrows/edge scroll, Esc pause, M mute, F11 fullscreen.
Fortress: click buttons, 1-5 select build tool, right-click cancels. War: Space = x3 speed.

## Settings
Main menu > Settings: language (English / Українська), volume slider and mute, window resolution (1280x720 up to 1920x1080) and fullscreen (also F11). Everything is saved to config.json automatically.

## Configuration (config.json)
objective, start_stock, winner_bonus, start_roster, forest_size (default 2400x1600), wolves, ai_work_speed, language (en/uk), volume, resolution, ai_difficulty (easy/normal/hard), war_speed, fullscreen, sound, seed.

## Structure
main.py, config.json, fr/ (settings, settings_scene, i18n, uk, assets, ui, entities, world, ai, kingdom, forest, fortress, war, story, game).
