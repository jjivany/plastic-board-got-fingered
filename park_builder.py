"""Modular Custom Park Builder, 7x9 snap grid, atomic JSON persistence, and IRC park sharing."""

import json
import math
import os
import tempfile

from ui_helpers import IS_ANDROID, IS_WEB
from park_snaking_hangers import (
    GrindRail,
    build_sculpted_bikini_faces,
    make_box_faces,
    make_cylinder_faces,
    rot_z,
)

GRID_COLS = 7
GRID_ROWS = 9
CELL_W = 78.0
CELL_H = 80.0
MAX_PIECES = 18

PIECE_ORDER = ("KICKER", "FUNBOX", "RAIL", "BIKINI_PAD", "IPA_CAN", "HOUSE_RING", "OIL_SLICK")

PIECE_TYPES = {
    "KICKER": {
        "label": "Kicker Ramp",
        "short": "KICK",
        "color": (255, 198, 72),
        "accent": (218, 78, 42),
    },
    "FUNBOX": {
        "label": "Shed Funbox",
        "short": "BOX",
        "color": (68, 224, 248),
        "accent": (36, 98, 176),
    },
    "RAIL": {
        "label": "Coping Rail",
        "short": "RAIL",
        "color": (232, 236, 246),
        "accent": (255, 86, 178),
    },
    "BIKINI_PAD": {
        "label": "Bikini Pop-Pad",
        "short": "BIKINI",
        "color": (255, 58, 152),
        "accent": (255, 224, 96),
    },
    "IPA_CAN": {
        "label": "24oz IPA Pylon",
        "short": "IPA",
        "color": (42, 168, 86),
        "accent": (224, 52, 62),
    },
    "HOUSE_RING": {
        "label": "Curling House",
        "short": "HOUSE",
        "color": (225, 42, 62),
        "accent": (52, 138, 245),
    },
    "OIL_SLICK": {
        "label": "Suntan Oil Pool",
        "short": "OIL",
        "color": (232, 158, 38),
        "accent": (255, 228, 118),
    },
}

PARK_TEMPLATES = [
    {
        "name": "MY SHED BAR",
        "pieces": [
            {"type": "KICKER", "col": 3, "row": 6, "rot": 0},
            {"type": "FUNBOX", "col": 3, "row": 4, "rot": 0},
            {"type": "RAIL", "col": 1, "row": 4, "rot": 0},
            {"type": "RAIL", "col": 5, "row": 4, "rot": 0},
            {"type": "BIKINI_PAD", "col": 3, "row": 2, "rot": 0},
            {"type": "IPA_CAN", "col": 1, "row": 2, "rot": 0},
            {"type": "IPA_CAN", "col": 5, "row": 2, "rot": 0},
            {"type": "HOUSE_RING", "col": 3, "row": 5, "rot": 0},
            {"type": "OIL_SLICK", "col": 2, "row": 6, "rot": 0},
        ],
    },
    {
        "name": "CURLING HOUSE JAM",
        "pieces": [
            {"type": "HOUSE_RING", "col": 3, "row": 4, "rot": 0},
            {"type": "KICKER", "col": 1, "row": 6, "rot": 0},
            {"type": "KICKER", "col": 5, "row": 2, "rot": 2},
            {"type": "RAIL", "col": 2, "row": 3, "rot": 1},
            {"type": "RAIL", "col": 4, "row": 5, "rot": 1},
            {"type": "IPA_CAN", "col": 1, "row": 1, "rot": 0},
            {"type": "IPA_CAN", "col": 5, "row": 7, "rot": 0},
            {"type": "OIL_SLICK", "col": 3, "row": 6, "rot": 0},
        ],
    },
    {
        "name": "BIKINI QUARTERBOWL",
        "pieces": [
            {"type": "BIKINI_PAD", "col": 3, "row": 4, "rot": 0},
            {"type": "KICKER", "col": 3, "row": 2, "rot": 2},
            {"type": "KICKER", "col": 3, "row": 6, "rot": 0},
            {"type": "KICKER", "col": 1, "row": 4, "rot": 1},
            {"type": "KICKER", "col": 5, "row": 4, "rot": 3},
            {"type": "FUNBOX", "col": 1, "row": 2, "rot": 0},
            {"type": "FUNBOX", "col": 5, "row": 6, "rot": 0},
            {"type": "RAIL", "col": 1, "row": 6, "rot": 0},
        ],
    },
]


def cell_to_world(col, row):
    """Map integer (col, row) on 7x9 builder grid into park world (x, y)."""
    wx = (float(col) - (GRID_COLS - 1) * 0.5) * CELL_W
    wy = (float(row) - (GRID_ROWS - 1) * 0.5) * CELL_H
    return wx, wy


def get_park_save_path():
    if IS_WEB:
        return None
    if IS_ANDROID:
        cfg_dir = os.environ.get("ANDROID_PRIVATE", os.path.dirname(os.path.abspath(__file__)))
    else:
        cfg_dir = os.path.join(os.path.expanduser("~"), ".config", "plastic_board_got_fingered")
    return os.path.join(cfg_dir, "custom_park.json")


def default_park_data():
    tpl = PARK_TEMPLATES[0]
    return {"name": tpl["name"], "pieces": [dict(p) for p in tpl["pieces"]]}


def normalize_park_data(raw):
    """Validate and sanitize a custom park dictionary."""
    if not isinstance(raw, dict):
        return default_park_data()
    raw_name = str(raw.get("name", "MY SHED BAR")).strip()[:20] or "MY SHED BAR"
    seen_cells = set()
    clean_pieces = []
    for item in raw.get("pieces", []):
        if not isinstance(item, dict):
            continue
        ptype = str(item.get("type", "")).upper()
        if ptype not in PIECE_TYPES:
            continue
        try:
            col = max(0, min(GRID_COLS - 1, int(item.get("col", 0))))
            row = max(0, min(GRID_ROWS - 1, int(item.get("row", 0))))
            rot = int(item.get("rot", 0)) % 4
        except (TypeError, ValueError):
            continue
        if (col, row) in seen_cells:
            continue
        seen_cells.add((col, row))
        clean_pieces.append({"type": ptype, "col": col, "row": row, "rot": rot})
        if len(clean_pieces) >= MAX_PIECES:
            break
    return {"name": raw_name, "pieces": clean_pieces}


def load_custom_park_data():
    path = get_park_save_path()
    try:
        if path and os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as fh:
                return normalize_park_data(json.load(fh))
    except Exception:
        pass
    return default_park_data()


def save_custom_park_data(data):
    clean = normalize_park_data(data)
    path = get_park_save_path()
    if not path:
        return clean
    cfg_dir = os.path.dirname(path)
    try:
        os.makedirs(cfg_dir, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".park_", suffix=".json", dir=cfg_dir)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(clean, fh, indent=2)
        os.replace(tmp, path)
    except Exception:
        pass
    return clean


def pack_custom_park(data):
    """Pack custom park compactly for IRC `custom_park` sharing."""
    clean = normalize_park_data(data)
    compact = [[PIECE_ORDER.index(p["type"]), p["col"], p["row"], p["rot"]] for p in clean["pieces"]]
    return {"n": clean["name"], "p": compact}


def unpack_custom_park(payload):
    """Decode compact IRC custom park payload safely."""
    if not isinstance(payload, dict):
        return default_park_data()
    pieces = []
    for row_data in payload.get("p", []):
        if not isinstance(row_data, (list, tuple)) or len(row_data) < 4:
            continue
        try:
            idx = int(row_data[0])
            if 0 <= idx < len(PIECE_ORDER):
                pieces.append({"type": PIECE_ORDER[idx], "col": int(row_data[1]), "row": int(row_data[2]), "rot": int(row_data[3])})
        except (TypeError, ValueError):
            continue
    return normalize_park_data({"name": payload.get("n", "IRC SHARED PARK"), "pieces": pieces})


def _make_wedge_faces(cx, cy, half_w, half_l, top_h, rot, main_col, side_col):
    """Build directional 3D kicker ramp wedge sloping UP toward local -Y (rot=0 faces South -> launches North)."""
    ang = rot * (math.pi * 0.5)
    # Local coords: low edge at +half_l (z=0), peak edge at -half_l (z=top_h)
    corners_2d = [(-half_w, -half_l), (half_w, -half_l), (half_w, half_l), (-half_w, half_l)]
    w2d = []
    for lx, ly in corners_2d:
        rx, ry = rot_z(lx, ly, ang)
        w2d.append((cx + rx, cy + ry))
    bl, br, fr, fl = w2d  # back-left/right (high), front-right/left (low)
    faces = [
        ([(bl[0], bl[1], top_h), (br[0], br[1], top_h), (fr[0], fr[1], 1.5), (fl[0], fl[1], 1.5)], main_col, True),
        ([(bl[0], bl[1], 0.0), (br[0], br[1], 0.0), (br[0], br[1], top_h), (bl[0], bl[1], top_h)], side_col, True),
        ([(fl[0], fl[1], 0.0), (fl[0], fl[1], 1.5), (bl[0], bl[1], top_h), (bl[0], bl[1], 0.0)], side_col, True),
        ([(fr[0], fr[1], 0.0), (br[0], br[1], 0.0), (br[0], br[1], top_h), (fr[0], fr[1], 1.5)], side_col, True),
    ]
    return faces


class CustomBuilderPark:
    """User-editable 3D skatepark powered by modular JSON blueprints."""

    LEVEL_ID = "custom_park"
    TITLE = "Custom Shed Park"
    SHORT_NAME = "CUSTOM PARK"
    BACKDROP_COLORS = ((24, 18, 42), (48, 86, 132))
    SPAWN_POSE = (0.0, 215.0, 1.0, -math.pi * 0.5)
    SHADOW_IN_SORT = True

    OBJECTIVES_SPEC = [
        ("builder_rail", "Custom Coping Grind"),
        ("builder_air", "Builder Launch Air"),
        ("builder_house", "Curling House Bullseye"),
    ]

    TRAY_HALF_W = 345.0
    TRAY_HALF_H = 445.0
    WALL_H = 44.0
    WALL_T = 20.0

    def __init__(self, park_data=None):
        self.park_data = normalize_park_data(park_data or default_park_data())
        self.grind_rails = []
        self._piece_faces = []
        self._piece_rails = []
        self.snake_gates = []
        self.static_labels = []
        self.battle_crate_spots = [(-175.0, -100.0, 26.0), (175.0, -100.0, 26.0), (-175.0, 140.0, 26.0), (175.0, 140.0, 26.0), (0.0, -240.0, 26.0), (0.0, 230.0, 26.0)]
        self.battle_spawns = [
            (0.0, 290.0, 2.0, -math.pi * 0.5),
            (-200.0, -240.0, 2.0, math.pi * 0.35),
            (200.0, -240.0, 2.0, math.pi * 0.65),
            (0.0, -320.0, 2.0, math.pi * 0.5),
        ]
        self.set_park_data(self.park_data)

    def reset_surprises(self):
        pass

    def step_park(self, dt, board):
        pass

    def set_park_data(self, raw_data):
        """Update builder blueprint and immediately rebuild live pieces & rails."""
        self.park_data = normalize_park_data(raw_data)
        self.TITLE = self.park_data["name"]
        self.SHORT_NAME = "LVL 6: CUSTOM PARK"

        faces = []
        rails = []
        gates = []
        labels = [
            {"pos": (0.0, -395.0, 3.0), "dir": (1.0, 0.0, 0.0), "text": self.park_data["name"], "color": (72, 238, 255), "size": 22},
        ]

        for idx, pc in enumerate(self.park_data["pieces"]):
            ptype = pc["type"]
            wx, wy = cell_to_world(pc["col"], pc["row"])
            rot = pc["rot"]
            ang = rot * (math.pi * 0.5)
            gates.append({"id": idx, "pos": (wx, wy, 36.0), "r": 54.0, "name": PIECE_TYPES[ptype]["label"]})

            if ptype == "KICKER":
                faces.extend(_make_wedge_faces(wx, wy, 35.0, 36.0, 46.0, rot, (255, 198, 72), (198, 92, 38)))
                lx0, ly0 = rot_z(-34.0, -35.0, ang)
                lx1, ly1 = rot_z(34.0, -35.0, ang)
                rails.append(GrindRail(f"Kicker Lip {idx+1}", (wx + lx0, wy + ly0, 47.0), (wx + lx1, wy + ly1, 47.0), radius=16.0, material="wood", bonus=260, obj_key="builder_rail"))
            elif ptype == "FUNBOX":
                faces.extend(make_box_faces(wx, wy, 17.0, 72.0, 72.0, 34.0, (44, 108, 176), top_color=(72, 224, 248)))
                lx0, ly0 = rot_z(-36.0, -34.0, ang)
                lx1, ly1 = rot_z(36.0, -34.0, ang)
                rails.append(GrindRail(f"Funbox Ledge {idx+1}", (wx + lx0, wy + ly0, 35.5), (wx + lx1, wy + ly1, 35.5), radius=18.0, material="chrome", bonus=280, obj_key="builder_rail"))
            elif ptype == "RAIL":
                lx0, ly0 = rot_z(-60.0, 0.0, ang)
                lx1, ly1 = rot_z(60.0, 0.0, ang)
                faces.extend(make_box_faces(wx, wy, 28.0, 122.0, 8.0, 8.0, (236, 242, 252), yaw=ang, top_color=(255, 96, 188)))
                for sign in (-0.82, 0.82):
                    sx, sy = wx + lx1 * sign, wy + ly1 * sign
                    faces.extend(make_box_faces(sx, sy, 13.0, 10.0, 10.0, 26.0, (148, 156, 172)))
                rails.append(GrindRail(f"Builder Rail {idx+1}", (wx + lx0, wy + ly0, 32.0), (wx + lx1, wy + ly1, 32.0), radius=19.0, material="chrome", bonus=310, obj_key="builder_rail"))
            elif ptype == "BIKINI_PAD":
                faces.extend(build_sculpted_bikini_faces(wx, wy, 2.0, scale=0.68, main_c=(255, 58, 152), shade_c=(198, 32, 108), trim_c=(255, 224, 96), include_bottoms=True))
                rails.append(GrindRail(f"Bikini Strap {idx+1}", (wx - 36.0, wy, 18.0), (wx + 36.0, wy, 18.0), radius=17.0, material="plastic", bonus=300, obj_key="builder_rail"))
            elif ptype == "IPA_CAN":
                is_red = (idx % 2 == 1)
                body_c = (198, 42, 54) if is_red else (36, 148, 76)
                band_c = (244, 212, 92) if is_red else (228, 242, 232)
                faces.extend(make_cylinder_faces(wx, wy, 0.0, 62.0, 29.0, 10, body_c, (214, 222, 234), label_band=(18.0, 44.0, band_c), shade="chrome"))
                rails.append(GrindRail(f"IPA Rim {idx+1}", (wx - 28.0, wy, 63.0), (wx + 28.0, wy, 63.0), radius=17.0, material="chrome", bonus=340, obj_key="builder_rail"))
            elif ptype == "HOUSE_RING":
                rings = [(38.0, (42, 118, 232)), (26.0, (244, 246, 252)), (14.0, (225, 42, 62))]
                for r_idx, (rad, rcol) in enumerate(rings):
                    pts = [(wx + math.cos(2.0 * math.pi * k / 10.0) * rad, wy + math.sin(2.0 * math.pi * k / 10.0) * rad, 1.4 + r_idx * 0.4) for k in range(10)]
                    faces.append((pts, rcol, False))
            elif ptype == "OIL_SLICK":
                pts = [(wx + math.cos(2.0 * math.pi * k / 10.0) * 38.0, wy + math.sin(2.0 * math.pi * k / 10.0) * 32.0, 1.6) for k in range(10)]
                faces.append((pts, (228, 152, 34), "gloss"))

        self._piece_faces = faces
        self._piece_rails = rails
        self.snake_gates = gates or [{"id": 0, "pos": (0.0, 0.0, 28.0), "r": 60.0, "name": "Center Pad"}]
        self.static_labels = labels

    def build_static_geometry(self):
        ground = []
        floor_lines = []
        base = []
        mid_lines = []
        decals = []
        decal_lines = []
        lid_decals = []
        glass = []
        fg = []
        raised_lines = []

        ground.append(([(-1500.0, -1500.0, -76.0), (1500.0, -1500.0, -76.0), (1500.0, 1500.0, -76.0), (-1500.0, 1500.0, -76.0)], (18, 14, 30)))
        for gx in range(-1200, 1201, 200):
            floor_lines.append(((float(gx), -1200.0, -75.0), (float(gx), 1200.0, -75.0), (42, 32, 68), 2))
            floor_lines.append(((-1200.0, float(gx), -75.0), (1200.0, float(gx), -75.0), (42, 32, 68), 2))

        tw, th = self.TRAY_HALF_W, self.TRAY_HALF_H
        wt, wh = self.WALL_T, self.WALL_H
        base.append(([(-tw, -th, 0.0), (tw, -th, 0.0), (tw, th, 0.0), (-tw, th, 0.0)], (36, 42, 64)))
        # Grid placement guide chalk lines on arena floor
        for c in range(GRID_COLS + 1):
            vx = (c - GRID_COLS * 0.5) * CELL_W
            decal_lines.append(((vx, -GRID_ROWS * 0.5 * CELL_H, 0.6), (vx, GRID_ROWS * 0.5 * CELL_H, 0.6), (52, 72, 108), 1))
        for r in range(GRID_ROWS + 1):
            vy = (r - GRID_ROWS * 0.5) * CELL_H
            decal_lines.append(((-GRID_COLS * 0.5 * CELL_W, vy, 0.6), (GRID_COLS * 0.5 * CELL_W, vy, 0.6), (52, 72, 108), 1))

        wall_c = (48, 56, 84)
        wall_top = (74, 212, 245)
        fg.extend(make_box_faces(0.0, -th - wt * 0.5, wh * 0.5 - 6.0, tw * 2.0 + wt * 2.0, wt, wh, wall_c, top_color=wall_top))
        fg.extend(make_box_faces(0.0, th + wt * 0.5, wh * 0.5 - 6.0, tw * 2.0 + wt * 2.0, wt, wh, wall_c, top_color=wall_top))
        fg.extend(make_box_faces(-tw - wt * 0.5, 0.0, wh * 0.5 - 6.0, wt, th * 2.0, wh, wall_c, top_color=wall_top))
        fg.extend(make_box_faces(tw + wt * 0.5, 0.0, wh * 0.5 - 6.0, wt, th * 2.0, wh, wall_c, top_color=wall_top))

        return {
            "ground": ground,
            "floor_lines": floor_lines,
            "base": base,
            "mid_lines": mid_lines,
            "decals": decals,
            "decal_lines": decal_lines,
            "lid_decals": lid_decals,
            "glass": glass,
            "fg": fg,
            "raised_lines": raised_lines,
        }

    def dynamic_rails(self):
        return self._piece_rails

    def dynamic_plane_faces(self, t_sec):
        return self._piece_faces

    def surface_info(self, x, y, z):
        for pc in self.park_data["pieces"]:
            ptype = pc["type"]
            wx, wy = cell_to_world(pc["col"], pc["row"])
            if abs(x - wx) > 46.0 or abs(y - wy) > 46.0:
                continue
            if ptype == "KICKER":
                lx, ly = rot_z(x - wx, y - wy, -pc["rot"] * (math.pi * 0.5))
                if abs(lx) <= 36.0 and abs(ly) <= 37.0 and z <= 58.0:
                    t = max(0.0, min(1.0, (36.0 - ly) / 72.0))
                    gz = t * 46.0
                    ny_l = 46.0 / 72.0
                    nx, ny = rot_z(0.0, ny_l, pc["rot"] * (math.pi * 0.5))
                    ln = math.sqrt(nx * nx + ny * ny + 1.0)
                    return gz, nx / ln, ny / ln, 1.0 / ln, "popsicle_ramp"
            elif ptype == "FUNBOX" and abs(x - wx) <= 38.0 and abs(y - wy) <= 38.0 and z >= 22.0:
                return 34.0, 0.0, 0.0, 1.0, "wood"
            elif ptype == "BIKINI_PAD" and math.hypot(x - wx, y - wy) <= 38.0 and z >= 4.0:
                return 16.0, 0.0, 0.0, 1.0, "bikini_cup"
            elif ptype == "IPA_CAN" and math.hypot(x - wx, y - wy) <= 31.0 and z >= 44.0:
                return 62.0, 0.0, 0.0, 1.0, "canister_lid"
            elif ptype == "HOUSE_RING" and math.hypot(x - wx, y - wy) <= 38.0:
                return 2.0, 0.0, 0.0, 1.0, "ice"
            elif ptype == "OIL_SLICK" and math.hypot(x - wx, y - wy) <= 38.0:
                return 1.8, 0.0, 0.0, 1.0, "oil_slick"

        if abs(x) <= self.TRAY_HALF_W and abs(y) <= self.TRAY_HALF_H:
            return 0.0, 0.0, 0.0, 1.0, "hardwood"
        if abs(x) <= self.TRAY_HALF_W + self.WALL_T and abs(y) <= self.TRAY_HALF_H + self.WALL_T and z >= self.WALL_H - 18.0:
            return self.WALL_H - 6.0, 0.0, 0.0, 1.0, "wood"
        return -76.0, 0.0, 0.0, 1.0, "ottoman"

    def resolve_horizontal_colliders(self, board):
        events = []
        tw, th = self.TRAY_HALF_W, self.TRAY_HALF_H
        if abs(board.x) < tw + 24.0 and abs(board.y) < th + 24.0 and board.z < self.WALL_H - 8.0 and not board.grinding:
            tapped = False
            if board.x > tw - 14.0:
                board.x = tw - 14.0
                if board.vx > 0:
                    board.vx = -board.vx * 0.45
                    tapped = True
            elif board.x < -tw + 14.0:
                board.x = -tw + 14.0
                if board.vx < 0:
                    board.vx = -board.vx * 0.45
                    tapped = True
            if board.y > th - 14.0:
                board.y = th - 14.0
                if board.vy > 0:
                    board.vy = -board.vy * 0.45
                    tapped = True
            elif board.y < -th + 14.0:
                board.y = -th + 14.0
                if board.vy < 0:
                    board.vy = -board.vy * 0.45
                    tapped = True
            if tapped:
                events.append("wall_tap")

        if board.airborne and board.z > 64.0 and not board.objectives.get("builder_air"):
            board.objectives["builder_air"] = True
            events.append("builder_air")

        if not board.objectives.get("builder_house"):
            for pc in self.park_data["pieces"]:
                if pc["type"] == "HOUSE_RING":
                    wx, wy = cell_to_world(pc["col"], pc["row"])
                    if math.hypot(board.x - wx, board.y - wy) <= 38.0 and board.z <= 12.0:
                        board.objectives["builder_house"] = True
                        events.append("builder_house")
                        break
        return events
