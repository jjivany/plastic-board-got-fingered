"""Plastic Board Got Fingered — Level 1: 'Snaking Hangers'.

A playable 3D touch sports fingerboarding game built with Pygame-CE & Pygbag,
reusing WinCurl 3 UI caching, hybrid touch/mouse input, and procedural OGG/WAV audio.
"""

import asyncio
import collections
import json
import math
import os
import sys

if hasattr(os, "name") and os.name == "posix" and not hasattr(sys, "getandroidapilevel") and "ANDROID_ARGUMENT" not in os.environ:
    os.environ["SDL_VIDEO_WAYLAND_WMCLASS"] = "plastic_board_got_fingered"
    os.environ["SDL_VIDEO_X11_WMCLASS"] = "plastic_board_got_fingered"
    os.environ["SDL_JOYSTICK_HIDAPI_STEAM"] = "0"
    os.environ["SDL_HINT_ACCELEROMETER_AS_JOYSTICK"] = "0"
os.environ.setdefault("SDL_TOUCH_MOUSE_EVENTS", "0")

import pygame
from pygame.locals import (
    DOUBLEBUF,
    FULLSCREEN,
    KEYDOWN,
    KEYUP,
    K_BACKSPACE,
    K_ESCAPE,
    K_LEFT,
    K_RIGHT,
    K_UP,
    K_DOWN,
    K_SPACE,
    K_LSHIFT,
    K_RSHIFT,
    K_a,
    K_c,
    K_d,
    K_e,
    K_j,
    K_k,
    K_l,
    K_m,
    K_p,
    K_q,
    K_r,
    K_s,
    K_t,
    K_w,
    K_x,
    MOUSEBUTTONDOWN,
    MOUSEBUTTONUP,
    MOUSEMOTION,
    QUIT,
    RESIZABLE,
    SCALED,
    VIDEORESIZE,
)

from audio_engine import FingerboardAudioEngine
from park_snaking_hangers import SnakingHangersPark
from physics_board import Fingerboard
from renderer_3d import Camera3D, ParkRenderer3D
from ui_helpers import (
    BASE_HEIGHT,
    BASE_WIDTH,
    IS_ANDROID,
    IS_WEB,
    PHYSICS_FPS,
    CachedFont,
    clamp,
    draw_glass_rect,
    draw_outlined_text,
    vibrate_android,
)

GAME_TITLE = "Plastic Board Got Fingered"
LEVEL_NAME = "Level 1: Snaking Hangers"

OBJECTIVE_LABELS = [
    ("hangar_gap", "Hangar Gap (Over LEGO Plane)"),
    ("red_lid", "Red Lid Drop (Land on Canister)"),
    ("flame_rail", "Flame Stick 50-50 (Right Rail)"),
    ("ramp_air", "Glue-Seam Air (Popsicle Ramp)"),
    ("hanger_snake", "Snaking The Hanger (Plastic Hook)"),
]


class PlasticBoardGame:
    """Main application state machine, hybrid touch controller, and renderer."""

    def __init__(self):
        self.screen = None
        self.canvas = None
        self.clock = None
        self.running = True

        self.app_state = "MENU"  # MENU, HOWTO, PLAY, PAUSED, HEAT_OVER
        self.game_mode = "SNAKE"  # SNAKE, CHALLENGE, FREE
        self.show_touch_pads = True

        self.park = SnakingHangersPark()
        self.board = Fingerboard()
        self.cam = Camera3D()
        self.renderer = ParkRenderer3D()
        self.audio = None

        self.t_sec = 0.0
        self.heat_time = 90.0
        self.active_gate_idx = 0
        self.gates_cleared = 0
        self.snake_chain = 0
        self.high_scores = {"SNAKE": 0, "CHALLENGE": 0, "FREE": 0}
        self._challenge_won = False

        # Active multi-touch / mouse pointers
        self.pointers = {}  # pid -> dict
        self.pad_holds = {}  # pid -> pad_id
        self.last_two_angle = None
        self.last_two_mid = None
        self.mouse_pos = pygame.math.Vector2(BASE_WIDTH * 0.5, BASE_HEIGHT * 0.5)
        self.hovered_id = None

        # Prebuilt rects
        self.menu_buttons = []
        self.hud_buttons = []
        self.touch_pads = []
        self.pause_buttons = []
        self.over_buttons = []
        self.howto_back_rect = pygame.Rect(BASE_WIDTH // 2 - 180, BASE_HEIGHT - 165, 360, 82)

        self.font_title = None
        self.font_lg = None
        self.font_md = None
        self.font_sm = None
        self.font_xs = None

        self._load_save()

    def _save_path(self):
        if IS_WEB:
            return None
        base = os.path.expanduser("~")
        return os.path.join(base, ".plastic_board_got_fingered.json")

    def _load_save(self):
        path = self._save_path()
        if not path or not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            hs = data.get("high_scores", {})
            for k in self.high_scores:
                if k in hs:
                    self.high_scores[k] = int(hs[k])
        except Exception:
            pass

    def _write_save(self):
        path = self._save_path()
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"high_scores": self.high_scores}, f)
        except Exception:
            pass

    def setup(self):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_caption(f"{GAME_TITLE} - {LEVEL_NAME}")

        try:
            allowed = [QUIT, KEYDOWN, KEYUP, MOUSEBUTTONDOWN, MOUSEBUTTONUP, MOUSEMOTION, VIDEORESIZE]
            for attr in ("FINGERDOWN", "FINGERUP", "FINGERMOTION", "WINDOWRESIZED"):
                if hasattr(pygame, attr):
                    allowed.append(getattr(pygame, attr))
            pygame.event.set_allowed(allowed)
        except Exception:
            pass

        if IS_WEB:
            self.screen = pygame.display.set_mode((BASE_WIDTH, BASE_HEIGHT), SCALED)
        elif IS_ANDROID:
            self.screen = pygame.display.set_mode((BASE_WIDTH, BASE_HEIGHT), FULLSCREEN | DOUBLEBUF | SCALED)
        else:
            desk_sizes = pygame.display.get_desktop_sizes()
            desk_h = desk_sizes[0][1] if desk_sizes else 900
            if desk_h > 0 and BASE_HEIGHT > desk_h * 0.80:
                target_h = int(desk_h * 0.80)
                target_w = int(target_h * (BASE_WIDTH / BASE_HEIGHT))
                self.screen = pygame.display.set_mode((target_w, target_h), RESIZABLE | DOUBLEBUF)
            else:
                self.screen = pygame.display.set_mode((BASE_WIDTH, BASE_HEIGHT), RESIZABLE | DOUBLEBUF)

        self.canvas = pygame.Surface((BASE_WIDTH, BASE_HEIGHT)).convert()
        self.clock = pygame.time.Clock()
        self.audio = FingerboardAudioEngine()

        self.font_title = CachedFont(pygame.font.Font(None, 74))
        self.font_lg = CachedFont(pygame.font.Font(None, 52))
        self.font_md = CachedFont(pygame.font.Font(None, 38))
        self.font_sm = CachedFont(pygame.font.Font(None, 30))
        self.font_xs = CachedFont(pygame.font.Font(None, 24))

        self._layout_ui()
        self.cam.snap_to_board(self.board)

    def _layout_ui(self):
        cx = BASE_WIDTH // 2
        self.menu_buttons = [
            ("SNAKE", "SNAKE RUN (90s HEAT)", (32, 148, 212), pygame.Rect(cx - 260, 560, 520, 92)),
            ("CHALLENGE", "LINE CHALLENGE (5 GOALS)", (214, 72, 62), pygame.Rect(cx - 260, 676, 520, 92)),
            ("FREE", "FREE SKATE SESSION", (58, 168, 108), pygame.Rect(cx - 260, 792, 520, 92)),
            ("HOWTO", "CONTROLS & TRICK GUIDE", (75, 88, 110), pygame.Rect(cx - 260, 908, 520, 78)),
            ("CAM", "CAM: DIORAMA", (96, 84, 142), pygame.Rect(cx - 260, 1006, 250, 72)),
            ("MUTE", "AUDIO: ON", (68, 76, 94), pygame.Rect(cx + 10, 1006, 250, 72)),
        ]

        self.hud_buttons = [
            ("CAM", pygame.Rect(BASE_WIDTH - 245, 22, 222, 52)),
            ("PADS", pygame.Rect(BASE_WIDTH - 245, 84, 106, 48)),
            ("MUTE", pygame.Rect(BASE_WIDTH - 129, 84, 106, 48)),
            ("PAUSE", pygame.Rect(BASE_WIDTH - 245, 142, 222, 48)),
        ]

        # Ergonomic thumb pads in bottom corners
        self.touch_pads = [
            ("MANUAL", "MANUAL", (226, 158, 52), pygame.Rect(28, BASE_HEIGHT - 134, 150, 104)),
            ("SHUV", "SHUVIT", (142, 92, 214), pygame.Rect(190, BASE_HEIGHT - 124, 134, 94)),
            ("FLIP", "KICKFLIP", (42, 162, 220), pygame.Rect(BASE_WIDTH - 344, BASE_HEIGHT - 124, 140, 94)),
            ("POP", "OLLIE", (222, 68, 60), pygame.Rect(BASE_WIDTH - 192, BASE_HEIGHT - 144, 164, 116)),
        ]

        self.pause_buttons = [
            ("RESUME", "RESUME SESSION", (52, 166, 108), pygame.Rect(cx - 220, 460, 440, 84)),
            ("RESTART", "RESTART LEVEL", (38, 142, 208), pygame.Rect(cx - 220, 566, 440, 84)),
            ("CAM", "SWITCH CAMERA", (112, 86, 168), pygame.Rect(cx - 220, 672, 440, 84)),
            ("MENU", "MAIN MENU", (202, 68, 62), pygame.Rect(cx - 220, 778, 440, 84)),
        ]

        self.over_buttons = [
            ("RETRY", "SKATE AGAIN", (42, 156, 214), pygame.Rect(cx - 220, 820, 440, 88)),
            ("MENU", "MAIN MENU", (88, 96, 116), pygame.Rect(cx - 220, 932, 440, 84)),
        ]

    def scale_pos(self, pos):
        """Map screen window coordinates into logical 960x1280 canvas space."""
        if IS_ANDROID or IS_WEB:
            return pygame.math.Vector2(pos[0], pos[1])
        ww, wh = self.screen.get_size()
        scale = min(ww / BASE_WIDTH, wh / BASE_HEIGHT)
        sw, sh = int(BASE_WIDTH * scale), int(BASE_HEIGHT * scale)
        ox, oy = (ww - sw) // 2, (wh - sh) // 2
        mx = (pos[0] - ox) / scale if scale > 0 else pos[0]
        my = (pos[1] - oy) / scale if scale > 0 else pos[1]
        return pygame.math.Vector2(mx, my)

    def start_run(self, mode):
        self.game_mode = mode
        self.board = Fingerboard()
        self.park.prop_spin_boost = 0.0
        self.park.plane_wobble = 0.0
        self.heat_time = 90.0
        self.active_gate_idx = 0
        self.gates_cleared = 0
        self.snake_chain = 0
        self._challenge_won = False
        self.pointers.clear()
        self.pad_holds.clear()
        self.last_two_angle = None
        self.last_two_mid = None
        self.cam.snap_to_board(self.board)
        self.app_state = "PLAY"

    def _finish_heat(self, won=False):
        self.board._bank_combo(self.audio)
        self._challenge_won = won
        if self.board.total_score > self.high_scores.get(self.game_mode, 0):
            self.high_scores[self.game_mode] = self.board.total_score
            self._write_save()
        self.audio.update_loops(0.0, 0.0)
        self.app_state = "HEAT_OVER"

    def _handle_pad_press(self, pid, pad_id):
        self.pad_holds[pid] = pad_id
        if pad_id == "POP":
            self.board.charging_pop = True
            self.board.pop_charge = 0.72
            if not self.board.airborne:
                self.board.pop_ollie(1.0, self.audio)
        elif pad_id == "FLIP":
            if not self.board.airborne and not self.board.grinding:
                self.board.pop_ollie(0.95, self.audio)
            self.board.trigger_flip(1)
        elif pad_id == "SHUV":
            if not self.board.airborne and not self.board.grinding:
                self.board.pop_ollie(0.95, self.audio)
            self.board.trigger_shuvit(1)
        elif pad_id == "MANUAL":
            pass

    def _handle_pad_release(self, pid):
        pad_id = self.pad_holds.pop(pid, None)
        if pad_id == "POP":
            self.board.charging_pop = False

    def _on_pointer_down(self, pid, pos):
        mx, my = pos.x, pos.y
        self.mouse_pos = pygame.math.Vector2(mx, my)

        if self.app_state == "MENU":
            for bid, _, _, rect in self.menu_buttons:
                if rect.collidepoint(mx, my):
                    self.audio.play_click()
                    if bid in ("SNAKE", "CHALLENGE", "FREE"):
                        self.start_run(bid)
                    elif bid == "HOWTO":
                        self.app_state = "HOWTO"
                    elif bid == "CAM":
                        self.cam.cycle_mode()
                    elif bid == "MUTE":
                        self.audio.set_muted(not self.audio.muted)
                    return
            return

        if self.app_state == "HOWTO":
            if self.howto_back_rect.collidepoint(mx, my):
                self.audio.play_click()
                self.app_state = "MENU"
            return

        if self.app_state == "PAUSED":
            for bid, _, _, rect in self.pause_buttons:
                if rect.collidepoint(mx, my):
                    self.audio.play_click()
                    if bid == "RESUME":
                        self.app_state = "PLAY"
                    elif bid == "RESTART":
                        self.start_run(self.game_mode)
                    elif bid == "CAM":
                        self.cam.cycle_mode()
                    elif bid == "MENU":
                        self.audio.update_loops(0.0, 0.0)
                        self.app_state = "MENU"
                    return
            return

        if self.app_state == "HEAT_OVER":
            for bid, _, _, rect in self.over_buttons:
                if rect.collidepoint(mx, my):
                    self.audio.play_click()
                    if bid == "RETRY":
                        self.start_run(self.game_mode)
                    elif bid == "MENU":
                        self.app_state = "MENU"
                    return
            return

        # PLAY state HUD & Pads
        for bid, rect in self.hud_buttons:
            if rect.collidepoint(mx, my):
                self.audio.play_click()
                if bid == "CAM":
                    self.cam.cycle_mode()
                elif bid == "PADS":
                    self.show_touch_pads = not self.show_touch_pads
                elif bid == "MUTE":
                    self.audio.set_muted(not self.audio.muted)
                elif bid == "PAUSE":
                    self.audio.update_loops(0.0, 0.0)
                    self.app_state = "PAUSED"
                return

        if self.show_touch_pads:
            for pad_id, _, _, rect in self.touch_pads:
                if rect.collidepoint(mx, my):
                    self._handle_pad_press(pid, pad_id)
                    return

        # Otherwise register playfield riding pointer!
        self.pointers[pid] = {
            "start": (mx, my),
            "pos": (mx, my),
            "prev": (mx, my),
            "t_down": self.t_sec,
            "hist": collections.deque([(mx, my, self.t_sec)], maxlen=6),
            "flicked": False,
        }
        if len(self.pointers) == 2:
            pts = [p["pos"] for p in self.pointers.values()]
            self.last_two_mid = ((pts[0][0] + pts[1][0]) * 0.5, (pts[0][1] + pts[1][1]) * 0.5)
            self.last_two_angle = math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0])

    def _on_pointer_move(self, pid, pos):
        mx, my = pos.x, pos.y
        self.mouse_pos = pygame.math.Vector2(mx, my)
        p = self.pointers.get(pid)
        if p is None:
            return
        p["prev"] = p["pos"]
        p["pos"] = (mx, my)
        p["hist"].append((mx, my, self.t_sec))

        # Detect crisp flick gestures over recent ~100ms window
        if len(p["hist"]) >= 2 and not p["flicked"]:
            ox, oy, ot = p["hist"][0]
            dt = max(0.016, self.t_sec - ot)
            if dt <= 0.16:
                dx = mx - ox
                dy = my - oy
                vx = dx / dt
                vy = dy / dt
                # Upward flick -> Ollie Pop!
                if not self.board.airborne and vy < -540.0 and dy < -26.0:
                    p["flicked"] = True
                    power = clamp(abs(vy) / 850.0, 0.85, 1.28)
                    self.board.pop_ollie(power, self.audio)
                    # Diagonal flick simultaneously adds flip!
                    if abs(vx) > 420.0:
                        self.board.trigger_flip(1 if vx > 0.0 else -1)
                # Mid-air side flick -> Kickflip / Heelflip!
                elif self.board.airborne and abs(vx) > 580.0 and abs(dx) > 28.0:
                    p["flicked"] = True
                    self.board.trigger_flip(1 if vx > 0.0 else -1)
                # Mid-air downward flick -> Pop Shuvit!
                elif self.board.airborne and vy > 560.0 and dy > 26.0:
                    p["flicked"] = True
                    self.board.trigger_shuvit(1)

    def _on_pointer_up(self, pid, pos):
        if pid in self.pad_holds:
            self._handle_pad_release(pid)
            return
        p = self.pointers.pop(pid, None)
        if p is not None and not p["flicked"] and len(p["hist"]) >= 2:
            # Release flick check for quick snap ollie
            ox, oy, ot = p["hist"][0]
            dt = max(0.016, self.t_sec - ot)
            dy = pos.y - oy
            if dt <= 0.18 and dy / dt < -460.0 and dy < -20.0 and not self.board.airborne:
                self.board.pop_ollie(1.0, self.audio)
        if len(self.pointers) < 2:
            self.last_two_angle = None
            self.last_two_mid = None

    def _process_events(self):
        for event in pygame.event.get():
            if event.type == QUIT:
                self.running = False
                return

            if event.type == VIDEORESIZE and not IS_ANDROID and not IS_WEB:
                self.screen = pygame.display.set_mode((max(320, event.w), max(420, event.h)), RESIZABLE | DOUBLEBUF)

            elif event.type == getattr(pygame, "FINGERDOWN", 1792):
                pos = self.scale_pos((event.x * self.screen.get_width(), event.y * self.screen.get_height()))
                self._on_pointer_down(f"f:{event.finger_id}", pos)

            elif event.type == getattr(pygame, "FINGERMOTION", 1792):
                pos = self.scale_pos((event.x * self.screen.get_width(), event.y * self.screen.get_height()))
                self._on_pointer_move(f"f:{event.finger_id}", pos)

            elif event.type == getattr(pygame, "FINGERUP", 1793):
                pos = self.scale_pos((event.x * self.screen.get_width(), event.y * self.screen.get_height()))
                self._on_pointer_up(f"f:{event.finger_id}", pos)

            elif event.type == MOUSEBUTTONDOWN and getattr(event, "button", 1) == 1:
                if not getattr(event, "touch", False):
                    self._on_pointer_down("mouse", self.scale_pos(event.pos))

            elif event.type == MOUSEMOTION:
                if not getattr(event, "touch", False):
                    pos = self.scale_pos(event.pos)
                    if "mouse" in self.pointers:
                        self._on_pointer_move("mouse", pos)
                    else:
                        self.mouse_pos = pos

            elif event.type == MOUSEBUTTONUP and getattr(event, "button", 1) == 1:
                if not getattr(event, "touch", False):
                    self._on_pointer_up("mouse", self.scale_pos(event.pos))

            elif event.type == KEYDOWN:
                self._on_keydown(event.key)
            elif event.type == KEYUP:
                self._on_keyup(event.key)

    def _on_keydown(self, key):
        if key == K_ESCAPE or key == K_p:
            if self.app_state == "PLAY":
                self.audio.update_loops(0.0, 0.0)
                self.app_state = "PAUSED"
            elif self.app_state == "PAUSED":
                self.app_state = "PLAY"
            elif self.app_state == "HOWTO":
                self.app_state = "MENU"
            return

        if key == K_c:
            self.cam.cycle_mode()
            self.audio.play_hover()
            return

        if self.app_state != "PLAY":
            if key == K_SPACE and self.app_state == "MENU":
                self.start_run("SNAKE")
            return

        if key == K_t:
            self.show_touch_pads = not self.show_touch_pads
        elif key in (K_x, K_BACKSPACE):
            self.board.x, self.board.y, self.board.z = -135.0, 285.0, 1.0
            self.board.vx = self.board.vy = self.board.vz = 0.0
            self.board.grinding = False
            self.board.airborne = False
        elif key == K_SPACE:
            if not self.board.airborne or self.board.grinding:
                self.board.charging_pop = True
                self.board.pop_charge = 0.72
        elif key in (K_q, K_j):
            if not self.board.airborne and not self.board.grinding:
                self.board.pop_ollie(0.95, self.audio)
            self.board.trigger_flip(1)
        elif key in (K_e, K_l):
            if not self.board.airborne and not self.board.grinding:
                self.board.pop_ollie(0.95, self.audio)
            self.board.trigger_flip(-1)
        elif key in (K_r, K_k):
            if not self.board.airborne and not self.board.grinding:
                self.board.pop_ollie(0.95, self.audio)
            self.board.trigger_shuvit(1)

    def _on_keyup(self, key):
        if self.app_state != "PLAY":
            return
        if key == K_SPACE and self.board.charging_pop:
            self.board.charging_pop = False
            self.board.pop_ollie(self.board.pop_charge, self.audio)
            self.board.pop_charge = 0.0

    def _step_play(self, dt):
        # Charge ollie meter while holding space
        if self.board.charging_pop:
            self.board.pop_charge = min(1.30, self.board.pop_charge + dt * 1.45)

        # Keyboard carving & pushing
        keys = pygame.key.get_pressed()
        push_axis = 0.0
        steer_axis = 0.0
        if keys[K_w] or keys[K_UP]:
            push_axis += 1.0
        if keys[K_s] or keys[K_DOWN]:
            push_axis -= 0.72
        if keys[K_a] or keys[K_LEFT]:
            steer_axis -= 1.0
        if keys[K_d] or keys[K_RIGHT]:
            steer_axis += 1.0
        hold_manual = bool(keys[K_LSHIFT] or keys[K_RSHIFT] or keys[K_m]) or ("MANUAL" in self.pad_holds.values())

        # Touch/Mouse drag steering vector
        world_drag = None
        if len(self.pointers) >= 2:
            # 2-Finger Touchgrind Mode!
            pts = [p["pos"] for p in self.pointers.values()][:2]
            mid = ((pts[0][0] + pts[1][0]) * 0.5, (pts[0][1] + pts[1][1]) * 0.5)
            ang = math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0])
            if self.last_two_mid is not None:
                mdx = (mid[0] - self.last_two_mid[0]) / max(dt, 0.008)
                mdy = (mid[1] - self.last_two_mid[1]) / max(dt, 0.008)
                if math.hypot(mdx, mdy) > 35.0:
                    world_drag = self.cam.screen_drag_to_world_xy(mdx * 0.045, mdy * 0.045)
            if self.last_two_angle is not None:
                da = ang - self.last_two_angle
                while da > math.pi:
                    da -= 2.0 * math.pi
                while da < -math.pi:
                    da += 2.0 * math.pi
                if self.board.airborne:
                    self.board.visual_yaw_off += da * 1.45
                else:
                    steer_axis += clamp(da / max(dt, 0.01) * 0.35, -1.5, 1.5)
            self.last_two_mid = mid
            self.last_two_angle = ang
        elif len(self.pointers) == 1:
            # 1-Finger / Mouse Hybrid Drag Push & Carve!
            p = next(iter(self.pointers.values()))
            dx = p["pos"][0] - p["prev"][0]
            dy = p["pos"][1] - p["prev"][1]
            p["prev"] = p["pos"]
            if math.hypot(dx, dy) > 0.6:
                world_drag = self.cam.screen_drag_to_world_xy(dx / max(dt, 0.008) * 0.042, dy / max(dt, 0.008) * 0.042)
            else:
                # Holding steady slightly off-board gently guides board toward touch point
                bproj = self.cam.project_world((self.board.x, self.board.y, self.board.z + 8.0))
                if bproj is not None:
                    ox = p["pos"][0] - bproj[0]
                    oy = p["pos"][1] - bproj[1]
                    if 22.0 < math.hypot(ox, oy) < 280.0:
                        world_drag = self.cam.screen_drag_to_world_xy(ox * 0.14, oy * 0.14)

        self.board.apply_steering_input(dt, push_axis, steer_axis, world_drag, hold_manual=hold_manual)
        self.board.update(dt, self.park, self.audio)

        # Decay plane animation impulses
        self.park.prop_spin_boost = max(0.0, self.park.prop_spin_boost - dt * 0.85)
        self.park.plane_wobble = max(0.0, self.park.plane_wobble - dt * 2.2)

        # Snake Run Gate Progression
        if self.game_mode == "SNAKE":
            self.heat_time = max(0.0, self.heat_time - dt)
            g = self.park.snake_gates[self.active_gate_idx]
            gx, gy, gz = g["pos"]
            d_gate = math.hypot(self.board.x - gx, self.board.y - gy)
            if d_gate <= g["r"] + 16.0 and self.board.z >= g["min_z"] - 4.0:
                self.gates_cleared += 1
                self.snake_chain += 1
                self.heat_time = min(99.0, self.heat_time + 3.5)
                gate_pts = 200 + 50 * min(8, self.snake_chain)
                self.board._add_trick(f"GATE {g['id'] + 1}: {g['name']}", gate_pts, (56, 238, 255))
                self.audio.play_gate()
                vibrate_android(20)
                self.active_gate_idx = (self.active_gate_idx + 1) % len(self.park.snake_gates)
            if self.heat_time <= 0.0:
                self._finish_heat(won=False)
        elif self.game_mode == "CHALLENGE":
            if all(self.board.objectives.values()) and not self._challenge_won:
                self._finish_heat(won=True)

        self.cam.update(dt, self.board)

    def _draw_menu(self):
        # Live rotating 3D diorama showcase of 'Snaking Hangers' behind the menu!
        ang = self.t_sec * 0.24
        self.cam.pos = [math.sin(ang) * 460.0, 420.0 + math.cos(ang) * 180.0, 740.0]
        self.cam.target = [0.0, -35.0, 25.0]
        self.cam.up_hint = [0.0, 0.0, 1.0]
        self.cam.fov = 900.0
        self.cam.rebuild_basis()
        self.renderer.render(self.canvas, self.park, self.board, self.cam, self.t_sec, show_gates=False)

        dim = pygame.Surface((BASE_WIDTH, BASE_HEIGHT), pygame.SRCALPHA)
        dim.fill((12, 16, 26, 155))
        self.canvas.blit(dim, (0, 0))

        # Stylized Deck Banner Header
        header_rect = pygame.Rect(68, 92, BASE_WIDTH - 136, 360)
        draw_glass_rect(self.canvas, header_rect, (22, 28, 42, 215), border_radius=28, dark_mode=True)

        draw_outlined_text(self.canvas, self.font_title, "PLASTIC BOARD", (255, 224, 96), (18, 22, 32), center=(BASE_WIDTH // 2, 172), offset=4)
        draw_outlined_text(self.canvas, self.font_title, "GOT FINGERED", (78, 232, 255), (18, 22, 32), center=(BASE_WIDTH // 2, 246), offset=4)

        lvl_badge = pygame.Rect(BASE_WIDTH // 2 - 225, 304, 450, 56)
        draw_glass_rect(self.canvas, lvl_badge, (214, 62, 54, 225), border_radius=28)
        draw_outlined_text(self.canvas, self.font_md, "LEVEL 1: SNAKING HANGERS", (255, 255, 255), (40, 12, 12), center=lvl_badge.center, offset=2)

        best_txt = f"Best Snake Run: {self.high_scores['SNAKE']}   |   Best Free: {self.high_scores['FREE']}"
        b_surf = self.font_sm.render(best_txt, True, (215, 225, 240))
        self.canvas.blit(b_surf, b_surf.get_rect(center=(BASE_WIDTH // 2, 404)))

        for bid, label, col, rect in self.menu_buttons:
            hov = rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
            txt = label
            if bid == "CAM":
                txt = f"CAM: {self.cam.mode}"
            elif bid == "MUTE":
                txt = f"AUDIO: {'OFF' if self.audio.muted else 'ON'}"
            draw_glass_rect(self.canvas, rect, col, border_radius=20, is_hovered=hov)
            f = self.font_md if bid not in ("CAM", "MUTE") else self.font_sm
            draw_outlined_text(self.canvas, f, txt, (255, 255, 255), (18, 22, 30), center=rect.center, offset=2)

        foot = self.font_xs.render("2-Finger Touchgrind OR 1-Finger Drag+Flick OR WASD + Space/Q/E/R", True, (205, 215, 230))
        self.canvas.blit(foot, foot.get_rect(center=(BASE_WIDTH // 2, BASE_HEIGHT - 64)))

    def _draw_howto(self):
        self.renderer.render(self.canvas, self.park, self.board, self.cam, self.t_sec)
        dim = pygame.Surface((BASE_WIDTH, BASE_HEIGHT), pygame.SRCALPHA)
        dim.fill((10, 14, 22, 205))
        self.canvas.blit(dim, (0, 0))

        panel = pygame.Rect(64, 100, BASE_WIDTH - 128, BASE_HEIGHT - 300)
        draw_glass_rect(self.canvas, panel, (24, 30, 44, 235), border_radius=28, dark_mode=True)
        draw_outlined_text(self.canvas, self.font_lg, "HOW TO FINGERBOARD", (255, 224, 96), (12, 16, 22), center=(BASE_WIDTH // 2, 168), offset=3)

        lines = [
            ("2-FINGER TOUCH (Touchgrind)", (78, 232, 255)),
            ("Drag 2 fingers together to push & carve", (235, 240, 248)),
            ("Twist 2 fingers to steer or spin Shuvits in air", (235, 240, 248)),
            ("Flick up fast to Ollie; flick sideways in air to Flip", (235, 240, 248)),
            ("", (0, 0, 0)),
            ("1-FINGER / MOUSE HYBRID", (255, 195, 105)),
            ("Drag anywhere to push & steer toward your finger", (235, 240, 248)),
            ("Swipe up fast to Ollie, left/right in air to Kickflip", (235, 240, 248)),
            ("Or use the corner [OLLIE] [KICKFLIP] [SHUVIT] [MANUAL] pads", (235, 240, 248)),
            ("", (0, 0, 0)),
            ("KEYBOARD (Desktop)", (145, 255, 195)),
            ("WASD / Arrows: Carve & Push   |   Space: Charge & Ollie", (235, 240, 248)),
            ("Q/J: Kickflip   E/L: Heelflip   R/K: Shuvit   Shift: Manual", (235, 240, 248)),
            ("C: Cycle Camera (Diorama / Chase / Corner)   X: Reset", (235, 240, 248)),
        ]
        y = 248
        for txt, col in lines:
            if txt:
                s = self.font_sm.render(txt, True, col)
                self.canvas.blit(s, s.get_rect(center=(BASE_WIDTH // 2, y)))
            y += 48

        hov = self.howto_back_rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
        draw_glass_rect(self.canvas, self.howto_back_rect, (214, 68, 62), border_radius=22, is_hovered=hov)
        draw_outlined_text(self.canvas, self.font_md, "BACK TO PARK", (255, 255, 255), (24, 12, 12), center=self.howto_back_rect.center)

    def _draw_play_hud(self):
        # Top-Left Score Card
        card = pygame.Rect(22, 22, 370, 140)
        draw_glass_rect(self.canvas, card, (18, 24, 36, 200), border_radius=20, dark_mode=True)
        draw_outlined_text(self.canvas, self.font_lg, f"{self.board.total_score:,}", (255, 232, 108), (12, 16, 24), topleft=(42, 34), offset=2)

        if self.game_mode == "SNAKE":
            tcol = (255, 92, 92) if self.heat_time < 15.0 else (78, 232, 255)
            sub = f"TIME {self.heat_time:04.1f}s   GATES {self.gates_cleared} (x{max(1, self.snake_chain)})"
            self.canvas.blit(self.font_sm.render(sub, True, tcol), (42, 92))
            gname = self.park.snake_gates[self.active_gate_idx]["name"]
            self.canvas.blit(self.font_xs.render(f"Next: {gname}", True, (220, 230, 242)), (42, 126))
        elif self.game_mode == "CHALLENGE":
            done_n = sum(1 for v in self.board.objectives.values() if v)
            self.canvas.blit(self.font_sm.render(f"LINE GOALS: {done_n} / {len(OBJECTIVE_LABELS)}", True, (130, 255, 175)), (42, 94))
            # Compact goal checklist underneath score card
            chk_card = pygame.Rect(22, 172, 370, 176)
            draw_glass_rect(self.canvas, chk_card, (18, 24, 36, 175), border_radius=16, dark_mode=True)
            yy = 186
            for key, label in OBJECTIVE_LABELS:
                ok = self.board.objectives[key]
                mark = "[OK]" if ok else "[  ]"
                col = (120, 255, 165) if ok else (210, 218, 232)
                self.canvas.blit(self.font_xs.render(f"{mark} {label}", True, col), (36, yy))
                yy += 31
        else:
            self.canvas.blit(self.font_sm.render(f"FREE SKATE  |  BEST: {self.board.best_combo}", True, (145, 255, 195)), (42, 94))
            self.canvas.blit(self.font_xs.render("Snaking Hangers • Toy Hangar Tray", True, (205, 214, 228)), (42, 126))

        # Top-Right HUD Buttons
        for bid, rect in self.hud_buttons:
            hov = rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
            col = (54, 72, 102, 200)
            label = bid
            if bid == "CAM":
                label = f"CAM: {self.cam.mode}"
                col = (78, 68, 132, 210)
            elif bid == "PADS":
                label = "PADS:ON" if self.show_touch_pads else "PADS:OFF"
                col = (42, 126, 168, 210) if self.show_touch_pads else (64, 70, 82, 190)
            elif bid == "MUTE":
                label = "MUTE" if self.audio.muted else "SFX"
                col = (168, 64, 64, 210) if self.audio.muted else (48, 138, 98, 210)
            draw_glass_rect(self.canvas, rect, col, border_radius=14, is_hovered=hov)
            draw_outlined_text(self.canvas, self.font_xs, label, (255, 255, 255), (16, 20, 28), center=rect.center, offset=1)

        # Live Combo / Trick Banner (auto-fits width cleanly!)
        if self.board.combo_score > 0:
            chain_txt = " + ".join(self.board.combo_tricks[-2:])
            if len(self.board.combo_tricks) > 2:
                chain_txt = f"... + {chain_txt}"
            c_txt = f"{chain_txt}   |   {self.board.combo_score} x {self.board.combo_mult}"
            banner_font = self.font_md if self.font_md.size(c_txt)[0] <= BASE_WIDTH - 48 else self.font_sm
            draw_outlined_text(self.canvas, banner_font, c_txt, (255, 232, 110), (14, 18, 26), center=(BASE_WIDTH // 2, 224), offset=2)
        elif self.board.banner_timer > 0.0:
            b_txt = self.board.banner_text
            banner_font = self.font_md if self.font_md.size(b_txt)[0] <= BASE_WIDTH - 48 else self.font_sm
            draw_outlined_text(self.canvas, banner_font, b_txt, self.board.banner_color, (14, 18, 26), center=(BASE_WIDTH // 2, 224), offset=2)

        # Ollie Pop Charge Bar when holding Space
        if self.board.charging_pop:
            pct = clamp((self.board.pop_charge - 0.65) / 0.65, 0.0, 1.0)
            bx, by, bw, bh = BASE_WIDTH // 2 - 90, BASE_HEIGHT - 175, 180, 16
            pygame.draw.rect(self.canvas, (20, 24, 34), (bx, by, bw, bh), border_radius=8)
            pygame.draw.rect(self.canvas, (255, 215, 78), (bx + 2, by + 2, int((bw - 4) * pct), bh - 4), border_radius=6)

        # Tactile Corner Touch Pads
        if self.show_touch_pads:
            for pad_id, label, col, rect in self.touch_pads:
                active = pad_id in self.pad_holds.values()
                draw_glass_rect(self.canvas, rect, col, border_radius=24, is_hovered=active)
                draw_outlined_text(self.canvas, self.font_sm, label, (255, 255, 255), (16, 18, 24), center=rect.center, offset=2)

    def _draw_overlay_modal(self, title, title_col, stats_lines, buttons):
        dim = pygame.Surface((BASE_WIDTH, BASE_HEIGHT), pygame.SRCALPHA)
        dim.fill((8, 12, 20, 175))
        self.canvas.blit(dim, (0, 0))

        box = pygame.Rect(110, 240, BASE_WIDTH - 220, 820)
        draw_glass_rect(self.canvas, box, (24, 30, 46, 232), border_radius=28, dark_mode=True)
        draw_outlined_text(self.canvas, self.font_title, title, title_col, (12, 16, 24), center=(BASE_WIDTH // 2, 330), offset=3)

        yy = 408
        for txt, col in stats_lines:
            s = self.font_md.render(txt, True, col)
            self.canvas.blit(s, s.get_rect(center=(BASE_WIDTH // 2, yy)))
            yy += 52

        for bid, label, col, rect in buttons:
            hov = rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
            txt = f"CAM: {self.cam.mode}" if bid == "CAM" else label
            draw_glass_rect(self.canvas, rect, col, border_radius=20, is_hovered=hov)
            draw_outlined_text(self.canvas, self.font_md, txt, (255, 255, 255), (14, 18, 24), center=rect.center, offset=2)

    def _render_frame(self):
        if self.app_state == "MENU":
            self._draw_menu()
        elif self.app_state == "HOWTO":
            self._draw_howto()
        else:
            finger_pts = [p["pos"] for p in self.pointers.values()]
            self.renderer.render(
                self.canvas,
                self.park,
                self.board,
                self.cam,
                self.t_sec,
                active_gate_idx=self.active_gate_idx,
                show_gates=(self.game_mode == "SNAKE"),
                finger_points=finger_pts,
            )
            self._draw_play_hud()
            if self.app_state == "PAUSED":
                stats = [
                    (f"Score: {self.board.total_score:,}   |   Best Combo: {self.board.best_combo:,}", (225, 232, 244)),
                ]
                self._draw_overlay_modal("PAUSED", (255, 224, 96), stats, self.pause_buttons)
            elif self.app_state == "HEAT_OVER":
                done_n = sum(1 for v in self.board.objectives.values() if v)
                title = "LINE CLEARED!" if self._challenge_won else "HEAT COMPLETE!"
                tcol = (115, 255, 175) if self._challenge_won else (78, 232, 255)
                stats = [
                    (f"Final Score: {self.board.total_score:,}", (255, 232, 108)),
                    (f"Best Combo: {self.board.best_combo:,}", (225, 234, 246)),
                    (f"Snake Gates: {self.gates_cleared}   |   Goals: {done_n}/{len(OBJECTIVE_LABELS)}", (185, 215, 240)),
                    (f"Record ({self.game_mode}): {self.high_scores[self.game_mode]:,}", (145, 255, 195)),
                ]
                self._draw_overlay_modal(title, tcol, stats, self.over_buttons)

        # Present canvas cleanly onto window (with centered scaling on desktop)
        if IS_ANDROID or IS_WEB:
            self.screen.blit(self.canvas, (0, 0))
        else:
            ww, wh = self.screen.get_size()
            scale = min(ww / BASE_WIDTH, wh / BASE_HEIGHT)
            sw, sh = int(BASE_WIDTH * scale), int(BASE_HEIGHT * scale)
            ox, oy = (ww - sw) // 2, (wh - sh) // 2
            self.screen.fill((16, 18, 24))
            if sw == BASE_WIDTH and sh == BASE_HEIGHT:
                self.screen.blit(self.canvas, (ox, oy))
            elif sw > 0 and sh > 0:
                self.screen.blit(pygame.transform.smoothscale(self.canvas, (sw, sh)), (ox, oy))

        pygame.display.flip()

    async def run(self):
        while self.running:
            dt = self.clock.tick(PHYSICS_FPS) / 1000.0
            dt = min(dt, 0.05)
            self.t_sec += dt

            self.audio.process_pending()
            self.audio.update_music(self.app_state in ("MENU", "PLAY", "HOWTO"))

            self._process_events()
            if self.app_state == "PLAY":
                self._step_play(dt)

            self._render_frame()
            await asyncio.sleep(0)

        pygame.quit()


async def main():
    if not IS_ANDROID and not IS_WEB:
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
    game = PlasticBoardGame()
    game.setup()
    await game.run()


if __name__ == "__main__":
    asyncio.run(main())
