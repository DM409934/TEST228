"""Global constants, balance tables and user configuration (config.json)."""
import copy
import json
import os
import sys

if getattr(sys, "frozen", False):
    ROOT = os.path.dirname(sys.executable)
else:
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

W, H = 1280, 720
FPS = 60
GW, GH = 24, 16          # fortress grid size (tiles)

DEFAULT_CONFIG = {
    # Mission objective: resources that must be PHYSICALLY DELIVERED to the base.
    "objective": {"wood": 30, "stone": 15},
    "start_stock": {"wood": 16, "stone": 8},
    "winner_bonus": {"wood": 10, "stone": 5},
    "start_roster": {"gatherer": 2},
    "forest_size": [2400, 1600],
    "wolves": 7,
    "ai_difficulty": "normal",     # easy | normal | hard
    "ai_work_speed": None,         # AI worker speed/gather multiplier; null = by difficulty (easy .65, normal .8, hard 1.0)
    "war_speed": 1.0,
    "fullscreen": False,
    "resolution": [1280, 720],
    "language": "en",          # en | uk
    "volume": 0.7,
    "sound": True,
    "seed": None,
}


def _merge(dst, src):
    for k, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict):
            _merge(dst[k], v)
        else:
            dst[k] = v


def load_config():
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    path = os.path.join(ROOT, "config.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                _merge(cfg, json.load(f))
        except Exception as exc:  # broken config must never stop the game
            print("config.json ignored:", exc)
    return cfg


CFG = load_config()


def save_user(**kw):
    """Persist user-changeable options (language, volume, resolution...) into config.json."""
    CFG.update(kw)
    path = os.path.join(ROOT, "config.json")
    data = {}
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
    except Exception:
        data = {}
    data.update(kw)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except OSError as exc:
        print("could not save config:", exc)

AI_ECO = {"easy": 0.65, "normal": 0.8, "hard": 1.0}
RES = ("wood", "stone")

UNITS = {
    "courier": dict(label="Courier", speed=175, carry=1, gather=0.8, hp=16, dmg=1, rng=18, cd=1.2,
                    cost={"wood": 2, "stone": 0},
                    desc="Very fast. Carries only 1 resource. Perfect for quick deliveries."),
    "carrier": dict(label="Carrier", speed=52, carry=6, gather=0.8, hp=48, dmg=2, rng=18, cd=1.2,
                    cost={"wood": 3, "stone": 1},
                    desc="Slow and sturdy. Hauls 6 resources per trip."),
    "gatherer": dict(label="Gatherer", speed=72, carry=3, gather=0.7, hp=30, dmg=2, rng=18, cd=1.2,
                     cost={"wood": 2, "stone": 1},
                     desc="Balanced worker. Fastest at chopping and mining."),
    "guard": dict(label="Guard", speed=90, carry=0, gather=0, hp=70, dmg=9, rng=28, cd=0.7,
                  cost={"wood": 3, "stone": 2},
                  desc="Cannot gather. Escorts workers, fights wolves and raids."),
}
UNIT_ORDER = ["courier", "carrier", "gatherer", "guard"]

BUILDINGS = {
    "wall": dict(label="Wall", size=(1, 1), hp=60, cost={"wood": 1, "stone": 0}),
    "gate": dict(label="Gate", size=(1, 1), hp=50, cost={"wood": 2, "stone": 1}),
    "tower": dict(label="Watchtower", size=(1, 1), hp=90, cost={"wood": 4, "stone": 3}),
    "barracks": dict(label="Barracks", size=(2, 2), hp=120, cost={"wood": 5, "stone": 2}),
    "castle": dict(label="Main Castle", size=(4, 4), hp=320, cost={"wood": 0, "stone": 0}),
}
MAX_LEVEL = 3

TEAM_NAMES = ["Aldenmark", "Valdenburg"]
KING_NAMES = ["King Aldric", "King Berengar"]
TEAM_COLORS = {0: (64, 120, 230), 1: (214, 64, 64), -1: (200, 200, 200)}
