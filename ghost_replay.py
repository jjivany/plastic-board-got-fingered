"""15 Hz Ghost Run recorder, atomic JSON storage, and interpolator for Hologram & Replay Theatre."""

import json
import math
import os
import tempfile

from board_customizer import normalize_board_config
from ui_helpers import IS_ANDROID, IS_WEB

SAMPLE_DT = 1.0 / 15.0
MAX_FRAMES = 2700  # up to 3 minutes at 15 Hz


def get_ghost_dir():
    if IS_WEB:
        return None
    if IS_ANDROID:
        base = os.environ.get("ANDROID_PRIVATE", os.path.dirname(os.path.abspath(__file__)))
    else:
        base = os.path.join(os.path.expanduser("~"), ".config", "plastic_board_got_fingered")
    return os.path.join(base, "ghosts")


def get_ghost_path(level_id):
    gdir = get_ghost_dir()
    if not gdir:
        return None
    safe = "".join(c if (c.isalnum() or c == "_") else "_" for c in str(level_id or "park"))[:32]
    return os.path.join(gdir, f"ghost_best_{safe}.json")


def load_ghost(level_id):
    path = get_ghost_path(level_id)
    try:
        if path and os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict) and data.get("frames"):
                return data
    except Exception:
        pass
    return None


def ghost_summary(level_id):
    data = load_ghost(level_id)
    if not data:
        return None
    return {
        "level_id": str(data.get("level_id", level_id)),
        "score": int(data.get("score", 0)),
        "duration": float(data.get("duration", 0.0)),
        "frames": len(data.get("frames", [])),
    }


def save_ghost(level_id, payload, force=False):
    if not isinstance(payload, dict) or not payload.get("frames"):
        return False
    prev = None if force else load_ghost(level_id)
    if prev and int(prev.get("score", 0)) > int(payload.get("score", 0)):
        return False
    path = get_ghost_path(level_id)
    if not path:
        return False
    gdir = os.path.dirname(path)
    try:
        os.makedirs(gdir, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".ghost_", suffix=".json", dir=gdir)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, separators=(",", ":"))
        os.replace(tmp, path)
        return True
    except Exception:
        return False


class GhostRecorder:
    """Captures board poses at ~15 Hz during skate runs."""

    def __init__(self, level_id, board_cfg=None):
        self.level_id = str(level_id or "park")
        self.board_cfg = normalize_board_config(board_cfg)
        self.frames = []
        self.next_t = 0.0
        self.elapsed = 0.0

    def reset(self, level_id=None, board_cfg=None):
        if level_id is not None:
            self.level_id = str(level_id)
        if board_cfg is not None:
            self.board_cfg = normalize_board_config(board_cfg)
        self.frames = []
        self.next_t = 0.0
        self.elapsed = 0.0

    def record(self, dt, board, trick_label=""):
        self.elapsed += dt
        if len(self.frames) >= MAX_FRAMES:
            return
        if self.elapsed + 1e-6 >= self.next_t or not self.frames:
            self.next_t = self.elapsed + SAMPLE_DT
            self.frames.append([
                round(self.elapsed, 3),
                round(float(board.x), 2),
                round(float(board.y), 2),
                round(float(board.z), 2),
                round(float(board.yaw + board.visual_yaw_off), 4),
                round(float(board.pitch), 4),
                round(float(board.roll), 4),
                str(trick_label or "")[:24],
            ])

    def export_payload(self, score):
        if len(self.frames) < 2:
            return None
        return {
            "v": 6,
            "level_id": self.level_id,
            "score": int(score),
            "duration": round(float(self.frames[-1][0]), 2),
            "board_cfg": self.board_cfg,
            "frames": self.frames,
        }


class GhostBoardProxy:
    """Minimal pose object accepted by ParkRenderer3D._board_faces()."""

    def __init__(self, custom_cfg):
        self.x = 0.0
        self.y = 0.0
        self.z = 2.0
        self.yaw = 0.0
        self.visual_yaw_off = 0.0
        self.pitch = 0.0
        self.roll = 0.0
        self.custom = normalize_board_config(custom_cfg)
        self.name = "GHOST"
        self.last_trick = ""


def _lerp_angle(a0, a1, u):
    da = a1 - a0
    while da > math.pi:
        da -= 2.0 * math.pi
    while da < -math.pi:
        da += 2.0 * math.pi
    return a0 + da * u


class GhostPlayback:
    """Time-indexed interpolator for recorded Ghost runs."""

    def __init__(self, payload):
        self.level_id = str(payload.get("level_id", "park"))
        self.score = int(payload.get("score", 0))
        self.frames = list(payload.get("frames", []))
        self.duration = float(payload.get("duration", self.frames[-1][0] if self.frames else 0.0))
        self.proxy = GhostBoardProxy(payload.get("board_cfg"))
        self._cursor = 0

    def sample_at(self, t_sec, loop=False):
        if not self.frames:
            return self.proxy
        dur = max(0.05, self.duration)
        t = (t_sec % dur) if loop else max(0.0, min(dur, t_sec))
        if t < self.frames[self._cursor][0]:
            self._cursor = 0
        while self._cursor + 1 < len(self.frames) and self.frames[self._cursor + 1][0] <= t:
            self._cursor += 1
        f0 = self.frames[self._cursor]
        if self._cursor + 1 >= len(self.frames):
            f1 = f0
            u = 0.0
        else:
            f1 = self.frames[self._cursor + 1]
            span = max(1e-4, float(f1[0]) - float(f0[0]))
            u = max(0.0, min(1.0, (t - float(f0[0])) / span))

        p = self.proxy
        p.x = float(f0[1]) + (float(f1[1]) - float(f0[1])) * u
        p.y = float(f0[2]) + (float(f1[2]) - float(f0[2])) * u
        p.z = float(f0[3]) + (float(f1[3]) - float(f0[3])) * u
        p.yaw = _lerp_angle(float(f0[4]), float(f1[4]), u)
        p.pitch = float(f0[5]) + (float(f1[5]) - float(f0[5])) * u
        p.roll = _lerp_angle(float(f0[6]), float(f1[6]), u)
        p.last_trick = str(f0[7]) if len(f0) > 7 else ""
        return p
