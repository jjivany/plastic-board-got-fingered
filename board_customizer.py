"""WinCurl 3-style JSON board customizer and 1987 neon-lounge parody deck designer."""

import copy
import json
import os

from ui_helpers import IS_ANDROID, IS_WEB

DECK_COLORS = [
    ("Satin Black", (28, 30, 36)),
    ("Suit Gold", (232, 186, 52)),
    ("Flamingo Pink", (238, 74, 158)),
    ("Miami Cyan", (46, 212, 236)),
    ("Velvet Crimson", (196, 36, 62)),
    ("Natural Maple", (214, 174, 118)),
    ("Suite Purple", (142, 54, 198)),
    ("Tiki Sunset", (236, 118, 48)),
    ("Slick Mint", (56, 214, 146)),
    ("Champagne Cream", (242, 232, 198)),
]

PLY_COLORS = [
    ("Classic Maple", (198, 158, 108)),
    ("Lounge Magenta", (222, 62, 148)),
    ("24K Gold Ply", (228, 188, 68)),
    ("Electric Cyan", (52, 204, 228)),
    ("Smoked Walnut", (112, 74, 48)),
    ("Crimson Blood", (184, 38, 54)),
]

GRIP_STYLES = [
    "CLASSIC",
    "RACING STRIPE",
    "LIPS & KISS",
    "DISCO CHECK",
    "NEON EDGE",
]

GRIP_COLORS = [
    ("Grip Black", (26, 28, 32)),
    ("Hot Pink", (228, 56, 146)),
    ("Miami Teal", (36, 184, 198)),
    ("Suit Gold", (218, 172, 42)),
    ("Velvet Red", (176, 32, 52)),
    ("Neon Purple", (128, 44, 186)),
    ("Ivory Grit", (228, 224, 212)),
]

GRAPHIC_STYLES = [
    "CLASSIC DECK",
    "VELVET KISS",
    "RISSER'S BIKINI",
    "VELVET POLE",
    "DISCO FEVER",
    "LEFTY FLAME",
]

TRUCK_FINISHES = [
    ("Raw Chrome", (192, 198, 208)),
    ("24K Brass", (226, 184, 62)),
    ("Hot Pink Anod", (232, 72, 156)),
    ("Stealth Black", (36, 38, 46)),
    ("Electric Cyan", (62, 212, 236)),
    ("Copper Lounge", (204, 112, 68)),
]

WHEEL_COLORS = [
    ("Bone White", (242, 238, 224)),
    ("Bikini Pink", (248, 92, 178)),
    ("Risser's Surf", (72, 232, 248)),
    ("Champagne", (248, 214, 96)),
    ("Velvet Red", (224, 48, 72)),
    ("Acid Lime", (128, 242, 82)),
    ("Violet Haze", (176, 92, 246)),
]

STAT_TUNES = [
    ("BALANCED", "All-Around Penthouse Crisp", 1.00, 1.00, 1.00),
    ("POP MONSTER", "+10% Higher Ollie Pop", 1.10, 0.98, 1.00),
    ("GREASED LIGHTNING", "+10% Faster Top Cruise", 0.98, 1.10, 1.00),
    ("MAGNET GRIP", "+18% Wider Rail Lock-On", 0.98, 0.98, 1.18),
]

PRESET_PROFILES = [
    {
        "name": "OG PLASTIC DECK",
        "deck_idx": 0,
        "ply_idx": 0,
        "grip_style": "CLASSIC",
        "grip_idx": 0,
        "graphic": "CLASSIC DECK",
        "truck_idx": 0,
        "wheel_idx": 0,
        "tune_idx": 0,
    },
    {
        "name": "TOOL SHED GUY 87",
        "deck_idx": 1,
        "ply_idx": 1,
        "grip_style": "LIPS & KISS",
        "grip_idx": 6,
        "graphic": "VELVET KISS",
        "truck_idx": 1,
        "wheel_idx": 1,
        "tune_idx": 1,
    },
    {
        "name": "RISSER'S BEACH BIKINI",
        "deck_idx": 2,
        "ply_idx": 3,
        "grip_style": "RACING STRIPE",
        "grip_idx": 2,
        "graphic": "RISSER'S BIKINI",
        "truck_idx": 4,
        "wheel_idx": 2,
        "tune_idx": 2,
    },
    {
        "name": "CLUB VELVET VIP",
        "deck_idx": 4,
        "ply_idx": 2,
        "grip_style": "DISCO CHECK",
        "grip_idx": 3,
        "graphic": "VELVET POLE",
        "truck_idx": 1,
        "wheel_idx": 3,
        "tune_idx": 3,
    },
    {
        "name": "LEFTY LOUNGE LIZARD",
        "deck_idx": 6,
        "ply_idx": 5,
        "grip_style": "NEON EDGE",
        "grip_idx": 1,
        "graphic": "LEFTY FLAME",
        "truck_idx": 2,
        "wheel_idx": 5,
        "tune_idx": 2,
    },
]


def default_board_config():
    """Return a clean copy of the default custom board dictionary."""
    return copy.deepcopy(PRESET_PROFILES[1])


def normalize_board_config(raw):
    """Clamp and sanitize any loaded or network-received board config dict."""
    base = default_board_config()
    if not isinstance(raw, dict):
        return base

    def safe_idx(key, seq, fallback):
        try:
            return int(raw.get(key, fallback)) % len(seq)
        except (TypeError, ValueError):
            return fallback

    raw_name = str(raw.get("name", base["name"]))[:22] or base["name"]
    if raw_name.upper() == "SOUTH BEACH BIKINI":
        raw_name = "RISSER'S BEACH BIKINI"
    raw_gfx = raw.get("graphic", base["graphic"])
    if raw_gfx == "BEACH BIKINI":
        raw_gfx = "RISSER'S BIKINI"
    cfg = {
        "name": raw_name,
        "deck_idx": safe_idx("deck_idx", DECK_COLORS, base["deck_idx"]),
        "ply_idx": safe_idx("ply_idx", PLY_COLORS, base["ply_idx"]),
        "grip_style": raw.get("grip_style", base["grip_style"]),
        "grip_idx": safe_idx("grip_idx", GRIP_COLORS, base["grip_idx"]),
        "graphic": raw_gfx,
        "truck_idx": safe_idx("truck_idx", TRUCK_FINISHES, base["truck_idx"]),
        "wheel_idx": safe_idx("wheel_idx", WHEEL_COLORS, base["wheel_idx"]),
        "tune_idx": safe_idx("tune_idx", STAT_TUNES, base["tune_idx"]),
    }
    if cfg["grip_style"] not in GRIP_STYLES:
        cfg["grip_style"] = base["grip_style"]
    if cfg["graphic"] not in GRAPHIC_STYLES:
        cfg["graphic"] = base["graphic"]
    return cfg


def resolve_board_palette(cfg):
    """Return resolved RGB tuples and multipliers for a normalized board config."""
    c = normalize_board_config(cfg)
    _, deck_col = DECK_COLORS[c["deck_idx"]]
    _, ply_col = PLY_COLORS[c["ply_idx"]]
    _, grip_col = GRIP_COLORS[c["grip_idx"]]
    _, truck_col = TRUCK_FINISHES[c["truck_idx"]]
    _, wheel_col = WHEEL_COLORS[c["wheel_idx"]]
    tune_name, tune_desc, ollie_mul, spd_mul, rail_mul = STAT_TUNES[c["tune_idx"]]
    return {
        "name": c["name"],
        "deck_col": deck_col,
        "ply_col": ply_col,
        "grip_style": c["grip_style"],
        "grip_col": grip_col,
        "graphic": c["graphic"],
        "truck_col": truck_col,
        "wheel_col": wheel_col,
        "tune_name": tune_name,
        "tune_desc": tune_desc,
        "ollie_mul": ollie_mul,
        "spd_mul": spd_mul,
        "rail_mul": rail_mul,
    }


def custom_board_path(base_dir):
    """Return path to the WinCurl-style JSON customizer file."""
    if IS_WEB:
        return None
    if IS_ANDROID:
        base = os.environ.get("ANDROID_PRIVATE", base_dir)
    else:
        base = os.path.join(os.path.expanduser("~"), ".config", "plastic_board_got_fingered")
    return os.path.join(base, "board_custom.json")


def load_board_config(base_dir):
    """Load saved board customizer JSON profile, falling back cleanly."""
    path = custom_board_path(base_dir)
    if path and os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return normalize_board_config(data.get("active", data))
        except Exception:
            pass
    return default_board_config()


def save_board_config(base_dir, cfg):
    """Atomically persist custom board JSON (WinCurl 3 atomic swap pattern)."""
    path = custom_board_path(base_dir)
    clean = normalize_board_config(cfg)
    if not path:
        return clean
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"version": 7, "active": clean}, f, indent=2)
        os.replace(tmp, path)
    except Exception:
        pass
    return clean
