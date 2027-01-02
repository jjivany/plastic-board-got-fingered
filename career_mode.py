"""5-Stop Story Career Tour featuring original PBGF bosses (and brief WinCurl 3 cameos)."""

import json
import os
import tempfile

from ui_helpers import IS_ANDROID, IS_WEB

TOUR_STOPS = [
    {
        "idx": 0,
        "title": "STOP 1: OTTOMAN HEAT",
        "level_idx": 0,
        "mode": "FREE_SKATE",
        "target_score": 1800,
        "boss": "Griptape Gord",
        "taunt": "Score 1,800 points across the 24-pack tray — mind my spare hanger!",
        "reward": "OTTOMAN GOLD TAPE",
        "color": (255, 206, 86),
    },
    {
        "idx": 1,
        "title": "STOP 2: LEFTIER'S SHED DUEL",
        "level_idx": 1,
        "mode": "BOARD_MATCH",
        "target_score": 0,
        "boss": "Lefty Vic",
        "taunt": "Beat my trick callouts in Leftier's Shed Bar — IPAs on the winner!",
        "reward": "SOUTHPAW TAP HANDLE",
        "color": (255, 86, 178),
    },
    {
        "idx": 2,
        "title": "STOP 3: ESCALATOR DROP",
        "level_idx": 2,
        "mode": "FREE_SKATE",
        "target_score": 3200,
        "boss": "Roxanne Velvet",
        "taunt": "Hit 3,200 points bombing my Glass Mall Escalator past the cones!",
        "reward": "GLASS SPINE KEY",
        "color": (72, 232, 255),
    },
    {
        "idx": 3,
        "title": "STOP 4: SANDY HEAT FINALS",
        "level_idx": 3,
        "mode": "HEAT_COMP",
        "target_score": 0,
        "boss": "Sunny Slick & The Tool Shed Guy",
        "taunt": "Win the 3-Heat Bikini & Oil-Slick Comp (WinCurl cameo guest judging)!",
        "reward": "SPF-87 SANDY CUP",
        "color": (255, 138, 86),
    },
    {
        "idx": 4,
        "title": "STOP 5: VELVET ROCK FINALE",
        "level_idx": 4,
        "mode": "MK_BATTLE",
        "target_score": 0,
        "boss": "DJ Vinyl Tap (ft. Ashburn Cameo)",
        "taunt": "4-Skater Curling Rock Battle Championship! Last board rolling wins 2027!",
        "reward": "2027 SHED CROWN",
        "color": (212, 128, 255),
    },
]


def get_career_save_path():
    if IS_WEB:
        return None
    if IS_ANDROID:
        cfg_dir = os.environ.get("ANDROID_PRIVATE", os.path.dirname(os.path.abspath(__file__)))
    else:
        cfg_dir = os.path.join(os.path.expanduser("~"), ".config", "plastic_board_got_fingered")
    return os.path.join(cfg_dir, "career_save.json")


class CareerTourManager:
    """Manages Story Career progression & trophy persistence."""

    def __init__(self):
        self.completed = {}  # str(idx) -> best_score
        self.unlocked_idx = 0
        self.selected_idx = 0
        self.load()

    def load(self):
        path = get_career_save_path()
        try:
            if path and os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as fh:
                    raw = json.load(fh)
                if isinstance(raw, dict):
                    self.unlocked_idx = max(0, min(len(TOUR_STOPS) - 1, int(raw.get("unlocked_idx", 0))))
                    comp = raw.get("completed", {})
                    if isinstance(comp, dict):
                        self.completed = {str(k): int(v) for k, v in comp.items()}
                    self.selected_idx = max(0, min(self.unlocked_idx, int(raw.get("selected_idx", self.unlocked_idx))))
        except Exception:
            pass

    def save(self):
        path = get_career_save_path()
        if not path:
            return
        cdir = os.path.dirname(path)
        payload = {
            "unlocked_idx": self.unlocked_idx,
            "selected_idx": self.selected_idx,
            "completed": self.completed,
        }
        try:
            os.makedirs(cdir, exist_ok=True)
            fd, tmp = tempfile.mkstemp(prefix=".career_", suffix=".json", dir=cdir)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2)
            os.replace(tmp, path)
        except Exception:
            pass

    def is_completed(self, stop_idx):
        return str(stop_idx) in self.completed

    def total_trophies(self):
        return len(self.completed)

    def complete_stop(self, stop_idx, score=0):
        key = str(stop_idx)
        first_clear = key not in self.completed
        self.completed[key] = max(int(score), self.completed.get(key, 0))
        if stop_idx + 1 < len(TOUR_STOPS) and self.unlocked_idx < stop_idx + 1:
            self.unlocked_idx = stop_idx + 1
        self.save()
        return first_clear

    def check_goal(self, stop_idx, board, battle_mgr=None, board_mgr=None, heat_mgr=None):
        """Return (won: bool, score_val: int) for the active career stop."""
        if not (0 <= stop_idx < len(TOUR_STOPS)):
            return False, 0
        stop = TOUR_STOPS[stop_idx]
        mode = stop["mode"]
        board_pts = int(getattr(board, "total_score", 0) + getattr(board, "combo_score", 0) * getattr(board, "combo_mult", 1))
        if mode == "FREE_SKATE":
            return board_pts >= stop["target_score"], board_pts
        if mode == "BOARD_MATCH" and board_mgr is not None and board_mgr.finished:
            return board_mgr.opp_letters >= 5, int(getattr(board, "total_score", 0) + 2000)
        if mode == "HEAT_COMP" and heat_mgr is not None and heat_mgr.heat_idx >= 3:
            winner = heat_mgr.standings()[0][0]
            return winner == "YOU", int(sum(heat_mgr.player_heats))
        if mode == "MK_BATTLE" and battle_mgr is not None and battle_mgr.finished:
            won = ("CHAMPION" in battle_mgr.winner_text) or ("YOU WIN" in battle_mgr.winner_text)
            return won, int(battle_mgr.player_score + getattr(board, "total_score", 0))
        return False, 0
