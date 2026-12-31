"""Plastic Board Got Fingered — Multi-Level 3D Touch Fingerboarding Game.

Levels:
- Level 1: Snaking Hangers (24-Pack Tray, LEGO Plane, Popsicle Ramp & White Hanger)
- Level 2: Even Leftiers: Shed Bar (Beer Flat, Tap Handles, Hex-Nut Ramp, PVC Rag & Chrome Wrench)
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
    K_LEFTBRACKET,
    K_RIGHTBRACKET,
    K_MINUS,
    K_EQUALS,
    K_1,
    K_2,
    K_3,
    K_4,
    K_5,
    K_6,
    K_7,
    K_8,
    K_a,
    K_b,
    K_c,
    K_d,
    K_e,
    K_f,
    K_h,
    K_j,
    K_k,
    K_l,
    K_m,
    K_p,
    K_q,
    K_r,
    K_s,
    K_t,
    K_v,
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
from park_glass_escalator import GlassEscalatorPark
from park_shed_bar import ShedBarPark
from park_snaking_hangers import SnakingHangersPark
from physics_board import Fingerboard
from renderer_3d import Camera3D, ParkRenderer3D
from ui_helpers import (
    BASE_HEIGHT,
    BASE_WIDTH,
    IS_ANDROID,
    IS_IOS,
    IS_MOBILE,
    IS_WEB,
    PHYSICS_FPS,
    CachedFont,
    clamp,
    draw_glass_rect,
    draw_outlined_text,
    set_target_alpha_masks,
    vibrate_android,
)

GAME_TITLE = "Plastic Board Got Fingered"
GAME_BUILD_TAG = "Ultra Special Edition"
ULTRA_BUILD_TAG = "Ultra Special Edition (3D R/G)"


class PlasticBoardGame:
    """Main application state machine, hybrid touch controller, and renderer."""

    def __init__(self, ultra_3d=False):
        self.ultra_edition = bool(ultra_3d)
        self.stereo_rg = bool(ultra_3d)
        self.stereo_strength = 1.00
        self.screen = None
        self.canvas = None
        self.world_surf = None
        self.ui_canvas = None
        self._dim_cache = {}
        self._sdl_win = None
        self._sdl_ren = None
        self._sdl_tex = None
        self._sdl_Texture_cls = None
        self._sdl_modal_tex = None
        self._sdl_modal_key = None
        self._hud_top_surf = None
        self._hud_top_tex = None
        self._hud_top_key = None
        self._hud_top_h = 430
        self._hud_bot_surf = None
        self._hud_bot_tex = None
        self._hud_bot_key = None
        self._hud_bot_h = 190
        self._finger_tex = {}
        self._world_freeze_key = None
        self._fps_frames = 0
        self._fps_t0 = 0.0
        self._fps_logged = False
        self.canvas_w = BASE_WIDTH
        self.canvas_h = BASE_HEIGHT
        self.clock = None
        self.running = True

        self.app_state = "MENU"  # MENU, HOWTO, PLAY, PAUSED, HEAT_OVER
        self.game_mode = "SNAKE"  # SNAKE, CHALLENGE, FREE
        self.show_touch_pads = True

        self.levels = [SnakingHangersPark(), ShedBarPark(), GlassEscalatorPark()]
        self.level_idx = 0
        self.park = self.levels[self.level_idx]
        self.board = Fingerboard(self.park)
        self.cam = Camera3D()
        self.renderer = ParkRenderer3D()
        self.audio = None

        self.t_sec = 0.0
        self.heat_time = 90.0
        self.active_gate_idx = 0
        self.gates_cleared = 0
        self.snake_chain = 0
        self.high_scores = {}
        self._challenge_won = False

        # Active multi-touch / mouse pointers
        self.pointers = {}  # pid -> dict
        self.pad_holds = {}  # pid -> pad_id
        self.last_two_angle = None
        self.last_two_mid = None
        self.mouse_pos = pygame.math.Vector2(BASE_WIDTH * 0.5, BASE_HEIGHT * 0.5)
        self.hovered_id = None

        # Prebuilt rects
        self.level_tabs = []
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
        if IS_ANDROID:
            app_dir = os.path.dirname(os.path.abspath(__file__))
            base = os.environ.get("ANDROID_PRIVATE", app_dir)
        elif IS_IOS:
            base = os.path.expanduser("~/Documents")
        else:
            base = os.path.expanduser("~")
        return os.path.join(base, ".plastic_board_got_fingered.json")

    def _score_key(self, mode):
        return f"{self.park.LEVEL_ID}_{mode}"

    def _load_save(self):
        path = self._save_path()
        if not path or not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            hs = data.get("high_scores", {})
            for k, v in hs.items():
                self.high_scores[k] = int(v)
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
        sub_cap = ULTRA_BUILD_TAG if (self.ultra_edition or self.stereo_rg) else self.park.TITLE
        pygame.display.set_caption(f"{GAME_TITLE} - {sub_cap}")
        try:
            icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
            if os.path.exists(icon_path):
                pygame.display.set_icon(pygame.image.load(icon_path))
        except Exception:
            pass

        try:
            allowed = [QUIT, KEYDOWN, KEYUP, MOUSEBUTTONDOWN, MOUSEBUTTONUP, MOUSEMOTION, VIDEORESIZE]
            for attr in ("FINGERDOWN", "FINGERUP", "FINGERMOTION", "WINDOWRESIZED"):
                if hasattr(pygame, attr):
                    allowed.append(getattr(pygame, attr))
            pygame.event.set_allowed(allowed)
        except Exception:
            pass

        if IS_MOBILE:
            info = pygame.display.Info()
            if info.current_w > 0 and info.current_h > 0:
                self.canvas_h = max(BASE_HEIGHT, int(self.canvas_w * (info.current_h / info.current_w)))
            self.screen = pygame.display.set_mode((self.canvas_w, self.canvas_h), FULLSCREEN | DOUBLEBUF | SCALED)
        elif IS_WEB:
            self.screen = pygame.display.set_mode((self.canvas_w, self.canvas_h), SCALED)
        else:
            desk_sizes = pygame.display.get_desktop_sizes()
            desk_h = desk_sizes[0][1] if desk_sizes else 900
            if desk_h > 0 and self.canvas_h > desk_h * 0.80:
                target_h = int(desk_h * 0.80)
                target_w = int(target_h * (self.canvas_w / self.canvas_h))
                self.screen = pygame.display.set_mode((target_w, target_h), RESIZABLE | DOUBLEBUF)
            else:
                self.screen = pygame.display.set_mode((self.canvas_w, self.canvas_h), RESIZABLE | DOUBLEBUF)

        if IS_ANDROID:
            argb_masks = (0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
            self.canvas = pygame.Surface((self.canvas_w, self.canvas_h), 0, 32, masks=argb_masks)
            set_target_alpha_masks(argb_masks)
            self.world_surf = None
            try:
                from pygame._sdl2.video import Window, Renderer, Texture

                self._sdl_win = Window.from_display_module()
                self._sdl_ren = Renderer.from_window(self._sdl_win)
                self._sdl_Texture_cls = Texture
                world_w = 540
                world_h = max(640, int(world_w * (self.canvas_h / float(self.canvas_w))))
                self.world_surf = pygame.Surface((world_w, world_h), 0, 32, masks=argb_masks)
                self._sdl_tex = Texture(self._sdl_ren, (world_w, world_h), streaming=True)
                self.ui_canvas = pygame.Surface((self.canvas_w, self.canvas_h), pygame.SRCALPHA, 32, masks=argb_masks)
                self._hud_top_surf = pygame.Surface((self.canvas_w, self._hud_top_h), pygame.SRCALPHA, 32, masks=argb_masks)
                self._hud_top_tex = Texture(self._sdl_ren, (self.canvas_w, self._hud_top_h), streaming=True)
                self._hud_top_tex.blend_mode = 1
                self._hud_bot_surf = pygame.Surface((self.canvas_w, self._hud_bot_h), pygame.SRCALPHA, 32, masks=argb_masks)
                self._hud_bot_tex = Texture(self._sdl_ren, (self.canvas_w, self._hud_bot_h), streaming=True)
                self._hud_bot_tex.blend_mode = 1
                for is_left in (False, True):
                    fs = pygame.Surface((64, 64), pygame.SRCALPHA, 32, masks=argb_masks)
                    dot_col = (255, 198, 68) if is_left else (70, 225, 255)
                    pygame.draw.circle(fs, (255, 255, 255, 230), (32, 32), 26, 3)
                    pygame.draw.circle(fs, dot_col + (245,), (32, 32), 12)
                    ftex = Texture.from_surface(self._sdl_ren, fs)
                    ftex.blend_mode = 1
                    self._finger_tex[is_left] = ftex
            except Exception as exc:
                print("SDL2 texture renderer unavailable:", exc)
                self._sdl_tex = None
                self.world_surf = None
        else:
            set_target_alpha_masks(None)
            self.canvas = pygame.Surface((self.canvas_w, self.canvas_h)).convert()
            self.world_surf = None
        self.clock = pygame.time.Clock()
        self.audio = FingerboardAudioEngine()

        self.font_title = CachedFont(pygame.font.Font(None, 74))
        self.font_lg = CachedFont(pygame.font.Font(None, 52))
        self.font_md = CachedFont(pygame.font.Font(None, 38))
        self.font_sm = CachedFont(pygame.font.Font(None, 30))
        self.font_xs = CachedFont(pygame.font.Font(None, 24))

        self._layout_ui()
        self.cam.snap_to_board(self.board, self.park)

    def select_level(self, idx):
        self.level_idx = idx % len(self.levels)
        self.park = self.levels[self.level_idx]
        self.board.reset(self.park)
        sub_cap = ULTRA_BUILD_TAG if (self.ultra_edition or self.stereo_rg) else self.park.TITLE
        pygame.display.set_caption(f"{GAME_TITLE} - {sub_cap}")

    def _layout_ui(self):
        cx = self.canvas_w // 2
        cy = self.canvas_h // 2
        top_menu = max(555, cy - 80)

        tab_w = 258
        tab_gap = 14
        tot_w = tab_w * len(self.levels) + tab_gap * max(0, len(self.levels) - 1)
        tx0 = cx - tot_w // 2
        self.level_tabs = [
            (i, pygame.Rect(tx0 + i * (tab_w + tab_gap), 294, tab_w, 62))
            for i in range(len(self.levels))
        ]

        self.menu_buttons = [
            ("SNAKE", "SNAKE RUN (90s HEAT)", (32, 148, 212), pygame.Rect(cx - 260, top_menu, 520, 90)),
            ("CHALLENGE", "LINE CHALLENGE (5 GOALS)", (214, 72, 62), pygame.Rect(cx - 260, top_menu + 112, 520, 90)),
            ("FREE", "FREE SKATE SESSION", (58, 168, 108), pygame.Rect(cx - 260, top_menu + 224, 520, 90)),
            ("HOWTO", "CONTROLS & TRICK GUIDE", (75, 88, 110), pygame.Rect(cx - 260, top_menu + 336, 520, 76)),
            ("CAM", "CAM: DIORAMA", (96, 84, 142), pygame.Rect(cx - 260, top_menu + 432, 250, 72)),
            ("MUTE", "AUDIO: ON", (68, 76, 94), pygame.Rect(cx + 10, top_menu + 432, 250, 72)),
            ("STEREO", "3D: R(L)/G(R)", (186, 110, 34), pygame.Rect(cx - 260, top_menu + 518, 520, 64)),
        ]

        self.hud_buttons = [
            ("STEREO", pygame.Rect(428, 22, 274, 50)),
            ("CAM", pygame.Rect(self.canvas_w - 245, 22, 222, 50)),
            ("LEFTY", pygame.Rect(self.canvas_w - 245, 80, 106, 46)),
            ("PADS", pygame.Rect(self.canvas_w - 129, 80, 106, 46)),
            ("MUTE", pygame.Rect(self.canvas_w - 245, 134, 106, 46)),
            ("PAUSE", pygame.Rect(self.canvas_w - 129, 134, 106, 46)),
            ("HACKS", pygame.Rect(self.canvas_w - 245, 188, 222, 46)),
        ]

        self.touch_pads = [
            ("MANUAL", "MANUAL", (226, 158, 52), pygame.Rect(28, self.canvas_h - 134, 150, 104)),
            ("SHUV", "SHUVIT", (142, 92, 214), pygame.Rect(190, self.canvas_h - 124, 134, 94)),
            ("FLIP", "KICKFLIP", (42, 162, 220), pygame.Rect(self.canvas_w - 344, self.canvas_h - 124, 140, 94)),
            ("POP", "OLLIE", (222, 68, 60), pygame.Rect(self.canvas_w - 192, self.canvas_h - 144, 164, 116)),
        ]

        self.pause_buttons = [
            ("RESUME", "RESUME SESSION", (52, 166, 108), pygame.Rect(cx - 220, cy - 126, 440, 74)),
            ("HACKS", "SURPRISES & HACKS", (184, 52, 142), pygame.Rect(cx - 220, cy - 38, 440, 74)),
            ("RESTART", "RESTART LEVEL", (38, 142, 208), pygame.Rect(cx - 220, cy + 50, 440, 74)),
            ("CAM", "SWITCH CAMERA", (112, 86, 168), pygame.Rect(cx - 220, cy + 138, 440, 74)),
            ("MENU", "MAIN MENU", (202, 68, 62), pygame.Rect(cx - 220, cy + 226, 440, 74)),
        ]

        hw, hh, hgap = 316, 82, 16
        hl, hr = cx - hw - hgap // 2, cx + hgap // 2
        self.hacks_buttons = [
            ("BIKINI", "DROP BIKINI TOP", (228, 62, 138), pygame.Rect(hl, cy - 180, hw, hh)),
            ("BUBBLY", "POP SPARKLING WINE", (212, 158, 38), pygame.Rect(hr, cy - 180, hw, hh)),
            ("PARTY", "SHED PARTY BOMB!", (172, 56, 198), pygame.Rect(hl, cy - 82, hw, hh)),
            ("STORM", "TRICK STORM! +2500", (36, 156, 218), pygame.Rect(hr, cy - 82, hw, hh)),
            ("MOON", "MOON GRAVITY", (74, 112, 196), pygame.Rect(hl, cy + 16, hw, hh)),
            ("TURBO", "TURBO SHED SPEED", (204, 102, 38), pygame.Rect(hr, cy + 16, hw, hh)),
            ("MAGNET", "MAGNET RAILS", (42, 164, 154), pygame.Rect(hl, cy + 114, hw, hh)),
            ("NO_BAIL", "ZERO BAIL + 3X PTS", (56, 168, 96), pygame.Rect(hr, cy + 114, hw, hh)),
            ("BACK", "BACK TO BAR", (202, 68, 62), pygame.Rect(cx - 200, cy + 234, 400, 80)),
        ]

        self.over_buttons = [
            ("RETRY", "SKATE AGAIN", (42, 156, 214), pygame.Rect(cx - 220, cy + 180, 440, 88)),
            ("MENU", "MAIN MENU", (88, 96, 116), pygame.Rect(cx - 220, cy + 292, 440, 84)),
        ]
        self.howto_back_rect = pygame.Rect(cx - 180, self.canvas_h - 165, 360, 82)

    def scale_pos(self, pos):
        """Map screen window coordinates into logical canvas space."""
        if IS_MOBILE or IS_WEB:
            return pygame.math.Vector2(pos[0], pos[1])
        ww, wh = self.screen.get_size()
        scale = min(ww / self.canvas_w, wh / self.canvas_h)
        sw, sh = int(self.canvas_w * scale), int(self.canvas_h * scale)
        ox, oy = (ww - sw) // 2, (wh - sh) // 2
        mx = (pos[0] - ox) / scale if scale > 0 else pos[0]
        my = (pos[1] - oy) / scale if scale > 0 else pos[1]
        return pygame.math.Vector2(mx, my)

    def start_run(self, mode):
        self.game_mode = mode
        prev_moon = getattr(self.board, "cheat_moon_grav", False)
        prev_turbo = getattr(self.board, "cheat_turbo", False)
        prev_mag = getattr(self.board, "cheat_magnet_rails", False)
        prev_nobail = getattr(self.board, "cheat_no_bail", False)
        self.board = Fingerboard(self.park)
        self.board.cheat_moon_grav = prev_moon
        self.board.cheat_turbo = prev_turbo
        self.board.cheat_magnet_rails = prev_mag
        self.board.cheat_no_bail = prev_nobail
        if hasattr(self.park, "reset_surprises"):
            self.park.reset_surprises()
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
        self.cam.snap_to_board(self.board, self.park)
        self.app_state = "PLAY"

    def _ensure_shed_bar_for_surprise(self):
        if self.park.LEVEL_ID != "shed_bar":
            shed_idx = next((i for i, l in enumerate(self.levels) if l.LEVEL_ID == "shed_bar"), 1)
            self.select_level(shed_idx)
            self.start_run(self.game_mode)

    def _activate_hack(self, hid):
        """Trigger a Shed Bar surprise or toggle a cheat hack cleanly."""
        if hid == "BACK":
            self.audio.play_click()
            self.app_state = "PLAY"
            return

        if hid == "BIKINI":
            self._ensure_shed_bar_for_surprise()
            self.park.drop_bikini(manual=True)
            self.audio.play_hanger()
            self.board._add_trick("BIKINI DROP INBOUND!", 300, (255, 118, 196))
            self.board._spawn_burst(self.park.BIKINI_POS[0], self.park.BIKINI_POS[1], 190.0, (255, 128, 196), 16, 130.0)
            self.app_state = "PLAY"
        elif hid == "BUBBLY":
            self._ensure_shed_bar_for_surprise()
            self.park.pop_sparkling_wine()
            self.audio.play_cork()
            self.board._add_trick("POPPED BUBBLY! (Cork Fly)", 400, (255, 240, 145))
            bx, by = self.park.BUBBLY_POS
            self.board._spawn_burst(bx, by, self.park.BUBBLY_H + 14.0, (255, 246, 190), 20, 165.0)
            self.app_state = "PLAY"
        elif hid == "PARTY":
            self._ensure_shed_bar_for_surprise()
            self.park.drop_bikini(manual=True)
            self.park.pop_sparkling_wine()
            self.park.ipa_wobble = 1.0
            self.audio.play_cork()
            self.audio.play_glass()
            self.audio.play_trick()
            self.board._add_trick("SHED BAR PARTY BOMB!", 1500, (255, 165, 235))
            self.board._spawn_burst(0.0, -120.0, 120.0, (255, 224, 96), 24, 175.0)
            self.app_state = "PLAY"
        elif hid == "STORM":
            self.board.grinding = False
            self.board.active_rail = None
            self.board.airborne = True
            self.board.vz = max(self.board.vz, 380.0)
            self.board.trigger_flip(1)
            self.board.trigger_shuvit(1)
            self.board.total_score += 2500
            self.audio.play_trick()
            self.board._add_trick("HACK TRICK STORM! +2500", 850, (78, 232, 255))
            self.board._spawn_burst(self.board.x, self.board.y, self.board.z + 18.0, (82, 238, 255), 22, 160.0)
            self.app_state = "PLAY"
        elif hid == "MOON":
            self.board.cheat_moon_grav = not self.board.cheat_moon_grav
            self.audio.play_hover()
            self.board.banner_text = f"MOON GRAVITY {'ON' if self.board.cheat_moon_grav else 'OFF'}"
            self.board.banner_timer = 1.4
            self.board.banner_color = (120, 210, 255)
        elif hid == "TURBO":
            self.board.cheat_turbo = not self.board.cheat_turbo
            self.audio.play_hover()
            self.board.banner_text = f"TURBO SHED {'ON' if self.board.cheat_turbo else 'OFF'}"
            self.board.banner_timer = 1.4
            self.board.banner_color = (255, 182, 86)
        elif hid == "MAGNET":
            self.board.cheat_magnet_rails = not self.board.cheat_magnet_rails
            self.audio.play_hover()
            self.board.banner_text = f"MAGNET RAILS {'ON' if self.board.cheat_magnet_rails else 'OFF'}"
            self.board.banner_timer = 1.4
            self.board.banner_color = (96, 245, 224)
        elif hid == "NO_BAIL":
            self.board.cheat_no_bail = not self.board.cheat_no_bail
            self.audio.play_hover()
            self.board.banner_text = "ZERO BAIL + 3X CHEAT ON!" if self.board.cheat_no_bail else "ZERO BAIL OFF"
            self.board.banner_timer = 1.4
            self.board.banner_color = (125, 255, 175)

    def _finish_heat(self, won=False):
        self.board._bank_combo(self.audio)
        self._challenge_won = won
        skey = self._score_key(self.game_mode)
        if self.board.total_score > self.high_scores.get(skey, 0):
            self.high_scores[skey] = self.board.total_score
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
            for lidx, rect in self.level_tabs:
                if rect.collidepoint(mx, my):
                    self.audio.play_click()
                    self.select_level(lidx)
                    return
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
                    elif bid == "STEREO":
                        self._toggle_stereo_rg()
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
                    elif bid == "HACKS":
                        self.app_state = "HACKS"
                    elif bid == "RESTART":
                        self.start_run(self.game_mode)
                    elif bid == "CAM":
                        self.cam.cycle_mode()
                    elif bid == "MENU":
                        self.audio.update_loops(0.0, 0.0)
                        self.app_state = "MENU"
                    return
            return

        if self.app_state == "HACKS":
            for bid, _, _, rect in self.hacks_buttons:
                if rect.collidepoint(mx, my):
                    self.audio.play_click()
                    self._activate_hack(bid)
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
                if bid == "STEREO":
                    self._toggle_stereo_rg()
                elif bid == "CAM":
                    self.cam.cycle_mode()
                elif bid == "LEFTY":
                    self.board.toggle_lefty()
                elif bid == "PADS":
                    self.show_touch_pads = not self.show_touch_pads
                elif bid == "MUTE":
                    self.audio.set_muted(not self.audio.muted)
                elif bid == "PAUSE":
                    self.audio.update_loops(0.0, 0.0)
                    self.app_state = "PAUSED"
                elif bid == "HACKS":
                    self.audio.update_loops(0.0, 0.0)
                    self.app_state = "HACKS"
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

            if event.type == VIDEORESIZE and not IS_MOBILE and not IS_WEB:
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
            elif self.app_state in ("PAUSED", "HACKS"):
                self.app_state = "PLAY"
            elif self.app_state == "HOWTO":
                self.app_state = "MENU"
            return

        if key == K_h and self.app_state in ("PLAY", "HACKS"):
            self.audio.update_loops(0.0, 0.0)
            self.app_state = "HACKS" if self.app_state == "PLAY" else "PLAY"
            return

        if key == K_c:
            self.cam.cycle_mode()
            self.audio.play_hover()
            return

        if key == K_v:
            self._toggle_stereo_rg()
            self.audio.play_hover()
            return

        if key in (K_LEFTBRACKET, K_MINUS) and self.stereo_rg:
            self._adjust_stereo_depth(-0.15)
            self.audio.play_click()
            return

        if key in (K_RIGHTBRACKET, K_EQUALS) and self.stereo_rg:
            self._adjust_stereo_depth(0.15)
            self.audio.play_click()
            return

        if self.app_state != "PLAY":
            if key == K_SPACE and self.app_state == "MENU":
                self.start_run("SNAKE")
            return

        if key == K_t:
            self.show_touch_pads = not self.show_touch_pads
        elif key == K_f:
            self.board.toggle_lefty()
            self.audio.play_hover()
        elif key in (K_b, K_1):
            self._activate_hack("BIKINI")
        elif key == K_2:
            self._activate_hack("BUBBLY")
        elif key == K_3:
            self._activate_hack("MOON")
        elif key == K_4:
            self._activate_hack("TURBO")
        elif key == K_5:
            self._activate_hack("MAGNET")
        elif key == K_6:
            self._activate_hack("NO_BAIL")
        elif key == K_7:
            self._activate_hack("STORM")
        elif key == K_8:
            self._activate_hack("PARTY")
        elif key in (K_x, K_BACKSPACE):
            sx, sy, sz, syaw = self.park.SPAWN_POSE
            self.board.x, self.board.y, self.board.z, self.board.yaw = sx, sy, sz, syaw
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

        self.cam.update(dt, self.board, self.park)

    def _blit_dim(self, rgba):
        key = (self.canvas_w, self.canvas_h, rgba)
        dim = self._dim_cache.get(key)
        if dim is None:
            masks = self.canvas.get_masks() if self.canvas.get_bitsize() == 32 else None
            if masks and len(masks) == 4 and masks[3] != 0:
                dim = pygame.Surface((self.canvas_w, self.canvas_h), pygame.SRCALPHA, 32, masks=masks)
            else:
                dim = pygame.Surface((self.canvas_w, self.canvas_h), pygame.SRCALPHA).convert_alpha()
            dim.fill(rgba)
            self._dim_cache[key] = dim
        self.canvas.blit(dim, (0, 0))

    def _set_menu_cam_pose(self):
        ang = self.t_sec * 0.24
        if getattr(self.park, "IS_DOWNHILL", False):
            self.cam.pos = [math.sin(ang) * 520.0, 480.0 + math.cos(ang) * 260.0, 780.0]
            self.cam.target = [0.0, -30.0, 110.0]
        else:
            self.cam.pos = [math.sin(ang) * 460.0, 420.0 + math.cos(ang) * 180.0, 740.0]
            self.cam.target = [0.0, -35.0, 25.0]
        self.cam.up_hint = [0.0, 0.0, 1.0]
        self.cam.fov = 900.0
        self.cam.rebuild_basis()

    def _ui_c(self, col):
        """Balance UI RGB(A) luminance equally for Red (Left) & Green (Right) 3D glasses."""
        if not self.stereo_rg:
            return col
        lum = min(255, int(col[0] * 0.34 + col[1] * 0.54 + col[2] * 0.12) + 22)
        rgb = (lum, lum, 0)
        return rgb + (col[3],) if len(col) == 4 else rgb

    def _toggle_stereo_rg(self):
        self.stereo_rg = not self.stereo_rg
        self._sdl_modal_key = None
        self._hud_top_key = None
        self._hud_bot_key = None
        self._world_freeze_key = None
        self.board.banner_text = "ULTRA 3D R(L)/G(R) ANAGLYPH ON!" if self.stereo_rg else "STANDARD 2D VIEW"
        self.board.banner_timer = 1.6
        self.board.banner_color = (255, 232, 85) if self.stereo_rg else (145, 225, 255)
        sub_cap = ULTRA_BUILD_TAG if (self.ultra_edition or self.stereo_rg) else self.park.TITLE
        pygame.display.set_caption(f"{GAME_TITLE} - {sub_cap}")

    def _adjust_stereo_depth(self, delta):
        self.stereo_strength = round(max(0.45, min(2.20, self.stereo_strength + delta)), 2)
        self._sdl_modal_key = None
        self._hud_top_key = None
        self._hud_bot_key = None
        self._world_freeze_key = None
        self.board.banner_text = f"3D R(L)/G(R) DEPTH: {int(round(self.stereo_strength * 100))}%"
        self.board.banner_timer = 1.2
        self.board.banner_color = (255, 232, 85)

    def _draw_lens_dots(self, target, rect):
        """Draw pure Red (L) and Green (R) lens calibration indicators inside stereo pill."""
        if not self.stereo_rg:
            return
        ly = rect.centery
        lx = rect.left + 26
        rx = rect.right - 26
        pygame.draw.circle(target, (255, 0, 0), (lx, ly), 9)
        pygame.draw.circle(target, (0, 255, 0), (rx, ly), 9)
        draw_outlined_text(target, self.font_xs, "L", (255, 0, 0), (16, 0, 0), center=(lx + 18, ly), offset=1)
        draw_outlined_text(target, self.font_xs, "R", (0, 255, 0), (0, 16, 0), center=(rx - 18, ly), offset=1)

    def _render_world_to_canvas(self, show_gates=False, finger_points=None, scale_to_canvas=True):
        target_surf = self.world_surf if self.world_surf is not None else self.canvas
        fp = None if self.world_surf is not None else finger_points
        if self.stereo_rg:
            self.renderer.render_anaglyph_rg(
                target_surf,
                self.park,
                self.board,
                self.cam,
                self.t_sec,
                active_gate_idx=self.active_gate_idx,
                show_gates=show_gates,
                finger_points=fp,
                stereo_strength=self.stereo_strength,
            )
        else:
            self.renderer.render(
                target_surf,
                self.park,
                self.board,
                self.cam,
                self.t_sec,
                active_gate_idx=self.active_gate_idx,
                show_gates=show_gates,
                finger_points=fp,
            )
        if self.world_surf is not None and scale_to_canvas:
            pygame.transform.scale(self.world_surf, (self.canvas_w, self.canvas_h), self.canvas)

    def _draw_menu_ui(self, target):
        c = self._ui_c
        cx = self.canvas_w // 2
        header_rect = pygame.Rect(58, 78, self.canvas_w - 116, 386)
        draw_glass_rect(target, header_rect, c((22, 28, 42, 215)), border_radius=28, dark_mode=True)

        draw_outlined_text(target, self.font_title, "PLASTIC BOARD", c((255, 224, 96)), c((18, 22, 32)), center=(cx, 150), offset=4)
        draw_outlined_text(target, self.font_title, "GOT FINGERED", c((78, 232, 255)), c((18, 22, 32)), center=(cx, 222), offset=4)
        if self.ultra_edition or self.stereo_rg:
            ed_txt = f"ULTRA SPECIAL EDITION  •  3D R(L)/G(R) {int(round(self.stereo_strength * 100))}%"
            ed_s = self.font_xs.render(ed_txt, True, c((255, 198, 92)))
            target.blit(ed_s, ed_s.get_rect(center=(cx, 268)))

        tab_colors = (
            (214, 66, 56, 235),
            (208, 128, 42, 235),
            (32, 168, 194, 235),
        )
        for lidx, rect in self.level_tabs:
            lvl = self.levels[lidx]
            selected = lidx == self.level_idx
            hov = (not IS_MOBILE) and rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
            col = tab_colors[lidx % len(tab_colors)] if selected else (54, 64, 86, 185)
            draw_glass_rect(target, rect, c(col), border_radius=22, is_hovered=(selected or hov))
            draw_outlined_text(target, self.font_xs, lvl.SHORT_NAME, c((255, 255, 255)), c((20, 14, 14)), center=rect.center, offset=2)

        sub_s = self.font_sm.render(f"Selected: {self.park.TITLE}", True, c((255, 228, 120)))
        target.blit(sub_s, sub_s.get_rect(center=(cx, 386)))

        sn_best = self.high_scores.get(self._score_key("SNAKE"), 0)
        fr_best = self.high_scores.get(self._score_key("FREE"), 0)
        best_txt = f"Best Snake Run: {sn_best}   |   Best Free: {fr_best}"
        b_surf = self.font_xs.render(best_txt, True, c((215, 225, 240)))
        target.blit(b_surf, b_surf.get_rect(center=(cx, 428)))

        for bid, label, col, rect in self.menu_buttons:
            hov = (not IS_MOBILE) and rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
            txt = label
            bcol = col
            if bid == "CAM":
                txt = f"CAM: {self.cam.mode}"
            elif bid == "MUTE":
                txt = f"AUDIO: {'OFF' if self.audio.muted else 'ON'}"
            elif bid == "STEREO":
                txt = f"3D R(L)/G(R): {'ON ' + str(int(round(self.stereo_strength * 100))) + '%' if self.stereo_rg else 'OFF (Press V)'}"
                bcol = (205, 138, 32) if self.stereo_rg else (66, 78, 102)
            draw_glass_rect(target, rect, c(bcol), border_radius=20, is_hovered=(hov or (bid == "STEREO" and self.stereo_rg)))
            f = self.font_md if bid not in ("CAM", "MUTE", "STEREO") else self.font_sm
            draw_outlined_text(target, f, txt, c((255, 255, 255)), c((18, 22, 30)), center=rect.center, offset=2)
            if bid == "STEREO":
                self._draw_lens_dots(target, rect)

        tag_lbl = ULTRA_BUILD_TAG if (self.ultra_edition or self.stereo_rg) else GAME_BUILD_TAG
        foot_txt = (
            f"{tag_lbl}  |  V: Toggle 3D  [ / ]: Depth  |  Touch / WASD + Space"
            if (self.ultra_edition or self.stereo_rg)
            else f"{tag_lbl}  |  V: 3D R(L)/G(R)  |  2-Finger Touchgrind OR WASD + Space"
        )
        foot = self.font_xs.render(foot_txt, True, c((205, 215, 230)))
        target.blit(foot, foot.get_rect(center=(cx, self.canvas_h - 56)))

    def _draw_menu(self):
        self._set_menu_cam_pose()
        self._render_world_to_canvas(show_gates=False)
        self._blit_dim((12, 16, 26, 150))
        self._draw_menu_ui(self.canvas)

    def _draw_howto_ui(self, target):
        c = self._ui_c
        cx = self.canvas_w // 2
        panel = pygame.Rect(64, 100, self.canvas_w - 128, self.canvas_h - 300)
        draw_glass_rect(target, panel, c((24, 30, 44, 235)), border_radius=28, dark_mode=True)
        draw_outlined_text(target, self.font_lg, "HOW TO FINGERBOARD", c((255, 224, 96)), c((12, 16, 22)), center=(cx, 168), offset=3)

        lines = [
            ("2-FINGER TOUCH (Touchgrind)", (78, 232, 255)),
            ("Drag 2 fingers together to push & carve", (235, 240, 248)),
            ("Twist 2 fingers to steer or spin Shuvits in air", (235, 240, 248)),
            ("Flick up fast to Ollie; flick sideways in air to Flip", (235, 240, 248)),
            ("", (0, 0, 0)),
            ("1-FINGER / MOUSE HYBRID", (255, 195, 105)),
            ("Drag anywhere to push & steer toward your finger", (235, 240, 248)),
            ("Swipe up fast to Ollie, left/right in air to Kickflip", (235, 240, 248)),
            ("Tap [LEFTY] (or F) for 1.5x Even Leftier stance bonus!", (255, 224, 110)),
            ("Tap [HACKS] (or B / 1-8) for Bikini Drop, Bubbly & Cheats!", (255, 132, 206)),
            ("", (0, 0, 0)),
            ("KEYBOARD & ULTRA 3D (Desktop)", (145, 255, 195)),
            ("WASD / Arrows: Carve & Push   |   Space: Charge & Ollie", (235, 240, 248)),
            ("Q/J: Kickflip   E/L: Heelflip   R/K: Shuvit   Shift: Manual", (235, 240, 248)),
            ("V: 3D Red(L)/Green(R)   [ / ]: Depth   C: Cam   F: Lefty   H: Hacks", (235, 240, 248)),
        ]
        y = 236
        for txt, col in lines:
            if txt:
                s = self.font_sm.render(txt, True, c(col))
                target.blit(s, s.get_rect(center=(cx, y)))
            y += 45

        hov = (not IS_MOBILE) and self.howto_back_rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
        draw_glass_rect(target, self.howto_back_rect, c((214, 68, 62)), border_radius=22, is_hovered=hov)
        draw_outlined_text(target, self.font_md, "BACK TO PARK", c((255, 255, 255)), c((24, 12, 12)), center=self.howto_back_rect.center)

    def _draw_howto(self):
        self._render_world_to_canvas(show_gates=False)
        self._blit_dim((10, 14, 22, 205))
        self._draw_howto_ui(self.canvas)

    def _draw_play_hud_top(self, target):
        c = self._ui_c
        cx = self.canvas_w // 2
        card = pygame.Rect(22, 22, 392, 146)
        draw_glass_rect(target, card, c((18, 24, 36, 200)), border_radius=20, dark_mode=True)
        draw_outlined_text(target, self.font_lg, f"{self.board.total_score:,}", c((255, 232, 108)), c((12, 16, 24)), topleft=(42, 34), offset=2)
        if self.board.lefty_stance:
            draw_outlined_text(target, self.font_xs, "LEFTY 1.5x", c((255, 198, 68)), c((12, 16, 24)), midright=(396, 52), offset=1)
        if self.board.has_active_cheats():
            cheat_tag = "HACK 3X" if self.board.cheat_no_bail else "HACKED"
            draw_outlined_text(target, self.font_xs, cheat_tag, c((255, 118, 206)), c((12, 16, 24)), midright=(396, 76), offset=1)

        if self.game_mode == "SNAKE":
            tcol = (255, 92, 92) if self.heat_time < 15.0 else (78, 232, 255)
            sub = f"TIME {self.heat_time:04.1f}s   GATES {self.gates_cleared} (x{max(1, self.snake_chain)})"
            target.blit(self.font_sm.render(sub, True, c(tcol)), (42, 92))
            gname = self.park.snake_gates[self.active_gate_idx]["name"]
            target.blit(self.font_xs.render(f"Next: {gname}", True, c((220, 230, 242))), (42, 126))
        elif self.game_mode == "CHALLENGE":
            specs = self.park.OBJECTIVES_SPEC
            done_n = sum(1 for v in self.board.objectives.values() if v)
            target.blit(self.font_sm.render(f"LINE GOALS: {done_n} / {len(specs)}", True, c((130, 255, 175))), (42, 94))
            chk_card = pygame.Rect(22, 176, 405, 176)
            draw_glass_rect(target, chk_card, c((18, 24, 36, 175)), border_radius=16, dark_mode=True)
            yy = 190
            for key, label in specs:
                ok = self.board.objectives.get(key, False)
                mark = "[OK]" if ok else "[  ]"
                col = (120, 255, 165) if ok else (210, 218, 232)
                target.blit(self.font_xs.render(f"{mark} {label}", True, c(col)), (36, yy))
                yy += 31
        else:
            target.blit(self.font_sm.render(f"FREE SKATE  |  BEST: {self.board.best_combo}", True, c((145, 255, 195))), (42, 94))
            target.blit(self.font_xs.render(self.park.TITLE, True, c((205, 214, 228))), (42, 126))

        for bid, rect in self.hud_buttons:
            hov = (not IS_MOBILE) and rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
            col = (54, 72, 102, 200)
            label = bid
            if bid == "STEREO":
                label = f"3D R/G {int(round(self.stereo_strength * 100))}%" if self.stereo_rg else "3D R/G: OFF"
                col = (205, 138, 32, 225) if self.stereo_rg else (58, 66, 86, 185)
            elif bid == "CAM":
                label = f"CAM: {self.cam.mode}"
                col = (78, 68, 132, 210)
            elif bid == "LEFTY":
                label = "LEFTY:ON" if self.board.lefty_stance else "LEFTY"
                col = (214, 146, 42, 225) if self.board.lefty_stance else (64, 74, 94, 195)
            elif bid == "PADS":
                label = "PADS:ON" if self.show_touch_pads else "PADS:OFF"
                col = (42, 126, 168, 210) if self.show_touch_pads else (64, 70, 82, 190)
            elif bid == "MUTE":
                label = "MUTE" if self.audio.muted else "SFX"
                col = (168, 64, 64, 210) if self.audio.muted else (48, 138, 98, 210)
            elif bid == "HACKS":
                label = "HACKS:ON" if self.board.has_active_cheats() else "HACKS & SURPRISES"
                col = (196, 48, 142, 230) if self.board.has_active_cheats() else (122, 52, 152, 210)
            draw_glass_rect(target, rect, c(col), border_radius=14, is_hovered=(hov or (bid == "STEREO" and self.stereo_rg)))
            draw_outlined_text(target, self.font_xs, label, c((255, 255, 255)), c((16, 20, 28)), center=rect.center, offset=1)
            if bid == "STEREO" and self.stereo_rg:
                pygame.draw.circle(target, (255, 0, 0), (rect.left + 16, rect.centery), 6)
                pygame.draw.circle(target, (0, 255, 0), (rect.right - 16, rect.centery), 6)

        banner_y = 260 if self.game_mode != "CHALLENGE" else 376
        if self.board.combo_score > 0:
            chain_txt = " + ".join(self.board.combo_tricks[-2:])
            if len(self.board.combo_tricks) > 2:
                chain_txt = f"... + {chain_txt}"
            c_txt = f"{chain_txt}   |   {self.board.combo_score} x {self.board.combo_mult}"
            banner_font = self.font_md if self.font_md.size(c_txt)[0] <= self.canvas_w - 48 else self.font_sm
            draw_outlined_text(target, banner_font, c_txt, c((255, 232, 110)), c((14, 18, 26)), center=(cx, banner_y), offset=2)
        elif self.board.banner_timer > 0.0:
            b_txt = self.board.banner_text
            banner_font = self.font_md if self.font_md.size(b_txt)[0] <= self.canvas_w - 48 else self.font_sm
            draw_outlined_text(target, banner_font, b_txt, c(self.board.banner_color), c((14, 18, 26)), center=(cx, banner_y), offset=2)

    def _draw_play_hud_bot(self, target, y_off=0):
        c = self._ui_c
        cx = self.canvas_w // 2
        if self.board.charging_pop:
            pct = clamp((self.board.pop_charge - 0.65) / 0.65, 0.0, 1.0)
            bx, by, bw, bh = cx - 90, self.canvas_h - 175 - y_off, 180, 16
            pygame.draw.rect(target, c((20, 24, 34)), (bx, by, bw, bh), border_radius=8)
            pygame.draw.rect(target, c((255, 215, 78)), (bx + 2, by + 2, int((bw - 4) * pct), bh - 4), border_radius=6)

        if self.show_touch_pads:
            for pad_id, label, col, rect in self.touch_pads:
                r = rect.move(0, -y_off) if y_off else rect
                active = pad_id in self.pad_holds.values()
                draw_glass_rect(target, r, c(col), border_radius=24, is_hovered=active)
                draw_outlined_text(target, self.font_sm, label, c((255, 255, 255)), c((16, 18, 24)), center=r.center, offset=2)

    def _draw_play_hud(self):
        self._draw_play_hud_top(self.canvas)
        self._draw_play_hud_bot(self.canvas, 0)

    def _draw_overlay_modal_ui(self, target, title, title_col, stats_lines, buttons):
        c = self._ui_c
        cx, cy = self.canvas_w // 2, self.canvas_h // 2
        box = pygame.Rect(100, cy - 400, self.canvas_w - 200, 820)
        draw_glass_rect(target, box, c((24, 30, 46, 232)), border_radius=28, dark_mode=True)
        draw_outlined_text(target, self.font_title, title, c(title_col), c((12, 16, 24)), center=(cx, cy - 310), offset=3)

        yy = cy - 232
        for txt, col in stats_lines:
            s = self.font_md.render(txt, True, c(col))
            target.blit(s, s.get_rect(center=(cx, yy)))
            yy += 52

        for bid, label, col, rect in buttons:
            hov = (not IS_MOBILE) and rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
            txt = f"CAM: {self.cam.mode}" if bid == "CAM" else label
            draw_glass_rect(target, rect, c(col), border_radius=20, is_hovered=hov)
            draw_outlined_text(target, self.font_md, txt, c((255, 255, 255)), c((14, 18, 24)), center=rect.center, offset=2)

    def _draw_overlay_modal(self, title, title_col, stats_lines, buttons):
        self._blit_dim((8, 12, 20, 175))
        self._draw_overlay_modal_ui(self.canvas, title, title_col, stats_lines, buttons)

    def _draw_hacks_modal_ui(self, target):
        c = self._ui_c
        cx, cy = self.canvas_w // 2, self.canvas_h // 2
        box = pygame.Rect(88, cy - 390, self.canvas_w - 176, 760)
        draw_glass_rect(target, box, c((24, 28, 46, 238)), border_radius=28, dark_mode=True)
        draw_outlined_text(target, self.font_lg, "SURPRISES & HACKS", c((255, 132, 210)), c((12, 16, 24)), center=(cx, cy - 320), offset=3)

        sub = self.font_xs.render("Leftier's Bar Drinks, Bikini Drop & Physics Cheats (Ultra SE)", True, c((215, 224, 242)))
        target.blit(sub, sub.get_rect(center=(cx, cy - 252)))

        toggles = {
            "MOON": ("MOON GRAV", self.board.cheat_moon_grav),
            "TURBO": ("TURBO SHED", self.board.cheat_turbo),
            "MAGNET": ("MAGNET RAIL", self.board.cheat_magnet_rails),
            "NO_BAIL": ("ZERO BAIL 3X", self.board.cheat_no_bail),
        }
        for bid, label, col, rect in self.hacks_buttons:
            hov = (not IS_MOBILE) and rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
            txt = label
            draw_col = col
            active = False
            if bid in toggles:
                short_lbl, active = toggles[bid]
                txt = f"{short_lbl}: {'ON' if active else 'OFF'}"
                draw_col = (col[0], col[1], col[2], 240) if active else (58, 66, 86, 205)
            draw_glass_rect(target, rect, c(draw_col), border_radius=18, is_hovered=(hov or active))
            f = self.font_sm if self.font_sm.size(txt)[0] <= rect.width - 20 else self.font_xs
            draw_outlined_text(target, f, txt, c((255, 255, 255)), c((14, 18, 24)), center=rect.center, offset=2)

    def _draw_hacks_modal(self):
        self._blit_dim((8, 12, 20, 182))
        self._draw_hacks_modal_ui(self.canvas)

    def _render_gpu_layers(self):
        """Hardware GPU layer composition on Android via SDL2 Renderer + Textures."""
        ww, wh = self.screen.get_size()
        ww = max(1, ww)
        wh = max(1, wh)

        if self.app_state == "MENU":
            self._world_freeze_key = None
            self._set_menu_cam_pose()
            self._render_world_to_canvas(show_gates=False, finger_points=None, scale_to_canvas=False)
            self._sdl_tex.update(self.world_surf)
        elif self.app_state == "PLAY":
            self._world_freeze_key = None
            self._render_world_to_canvas(show_gates=(self.game_mode == "SNAKE"), finger_points=None, scale_to_canvas=False)
            self._sdl_tex.update(self.world_surf)
        else:
            f_key = (
                self.app_state,
                self.park.LEVEL_ID,
                self.game_mode,
                int(self.board.x),
                int(self.board.y),
                int(self.board.z),
                self.cam.mode,
                self.stereo_rg,
                self.stereo_strength,
            )
            if f_key != self._world_freeze_key:
                self._render_world_to_canvas(
                    show_gates=(self.game_mode == "SNAKE" and self.app_state != "HOWTO"),
                    finger_points=None,
                    scale_to_canvas=False,
                )
                self._sdl_tex.update(self.world_surf)
                self._world_freeze_key = f_key

        self._sdl_ren.clear()
        self._sdl_tex.draw(dstrect=(0, 0, ww, wh))

        if self.app_state != "PLAY":
            dim_rgba = (12, 16, 26, 150)
            modal_key = None
            st_key = (self.stereo_rg, self.stereo_strength, self.ultra_edition)
            if self.app_state == "MENU":
                modal_key = (
                    "MENU",
                    self.level_idx,
                    self.cam.mode,
                    self.audio.muted,
                    self.high_scores.get(self._score_key("SNAKE"), 0),
                    self.high_scores.get(self._score_key("FREE"), 0),
                    st_key,
                )
            elif self.app_state == "HOWTO":
                dim_rgba = (10, 14, 22, 205)
                modal_key = ("HOWTO", self.canvas_h, st_key)
            elif self.app_state == "PAUSED":
                dim_rgba = (8, 12, 20, 175)
                modal_key = ("PAUSED", self.park.LEVEL_ID, self.board.total_score, self.board.best_combo, self.cam.mode, st_key)
            elif self.app_state == "HACKS":
                dim_rgba = (8, 12, 20, 182)
                modal_key = (
                    "HACKS",
                    self.board.cheat_moon_grav,
                    self.board.cheat_turbo,
                    self.board.cheat_magnet_rails,
                    self.board.cheat_no_bail,
                    st_key,
                )
            elif self.app_state == "HEAT_OVER":
                dim_rgba = (8, 12, 20, 175)
                modal_key = (
                    "HEAT_OVER",
                    self.park.LEVEL_ID,
                    self.game_mode,
                    self.board.total_score,
                    self.board.best_combo,
                    self.gates_cleared,
                    self._challenge_won,
                    tuple(self.board.objectives.values()),
                    st_key,
                )

            self._sdl_ren.draw_blend_mode = 1
            self._sdl_ren.draw_color = dim_rgba
            self._sdl_ren.fill_rect((0, 0, ww, wh))

            if modal_key != self._sdl_modal_key:
                self.ui_canvas.fill((0, 0, 0, 0))
                if self.app_state == "MENU":
                    self._draw_menu_ui(self.ui_canvas)
                elif self.app_state == "HOWTO":
                    self._draw_howto_ui(self.ui_canvas)
                elif self.app_state == "PAUSED":
                    stats = [
                        (self.park.TITLE, (140, 215, 255)),
                        (f"Score: {self.board.total_score:,}   |   Best Combo: {self.board.best_combo:,}", (225, 232, 244)),
                    ]
                    self._draw_overlay_modal_ui(self.ui_canvas, "PAUSED", (255, 224, 96), stats, self.pause_buttons)
                elif self.app_state == "HACKS":
                    self._draw_hacks_modal_ui(self.ui_canvas)
                elif self.app_state == "HEAT_OVER":
                    done_n = sum(1 for v in self.board.objectives.values() if v)
                    total_goals = len(self.park.OBJECTIVES_SPEC)
                    title = "LINE CLEARED!" if self._challenge_won else "HEAT COMPLETE!"
                    tcol = (115, 255, 175) if self._challenge_won else (78, 232, 255)
                    best = self.high_scores.get(self._score_key(self.game_mode), 0)
                    stats = [
                        (self.park.TITLE, (140, 215, 255)),
                        (f"Final Score: {self.board.total_score:,}", (255, 232, 108)),
                        (f"Best Combo: {self.board.best_combo:,}", (225, 234, 246)),
                        (f"Snake Gates: {self.gates_cleared}   |   Goals: {done_n}/{total_goals}", (185, 215, 240)),
                        (f"Record ({self.game_mode}): {best:,}", (145, 255, 195)),
                    ]
                    self._draw_overlay_modal_ui(self.ui_canvas, title, tcol, stats, self.over_buttons)
                self._sdl_modal_tex = None
                self._sdl_modal_tex = self._sdl_Texture_cls.from_surface(self._sdl_ren, self.ui_canvas)
                self._sdl_modal_tex.blend_mode = 1
                self._sdl_modal_key = modal_key
            self._sdl_modal_tex.draw(dstrect=(0, 0, ww, wh))
        else:
            top_key = (
                self.game_mode,
                self.park.LEVEL_ID,
                self.board.total_score,
                self.board.best_combo,
                self.board.lefty_stance,
                self.board.cheat_no_bail,
                self.board.has_active_cheats(),
                int(self.heat_time * 10) if self.game_mode == "SNAKE" else 0,
                self.gates_cleared,
                self.snake_chain,
                self.active_gate_idx,
                tuple(self.board.objectives.values()) if self.game_mode == "CHALLENGE" else (),
                self.cam.mode,
                self.show_touch_pads,
                self.audio.muted,
                self.stereo_rg,
                self.stereo_strength,
                self.board.combo_score,
                self.board.combo_mult,
                tuple(self.board.combo_tricks[-2:]),
                self.board.banner_text if (self.board.banner_timer > 0.0 and self.board.combo_score == 0) else "",
            )
            if top_key != self._hud_top_key:
                self._hud_top_surf.fill((0, 0, 0, 0))
                self._draw_play_hud_top(self._hud_top_surf)
                self._hud_top_tex.update(self._hud_top_surf)
                self._hud_top_key = top_key
            dst_top_h = max(1, int(wh * (self._hud_top_h / float(self.canvas_h))))
            self._hud_top_tex.draw(dstrect=(0, 0, ww, dst_top_h))

            if self.show_touch_pads or self.board.charging_pop:
                bot_key = (
                    self.canvas_h,
                    self.show_touch_pads,
                    self.stereo_rg,
                    tuple(sorted(self.pad_holds.values())),
                    bool(self.board.charging_pop),
                    int((self.board.pop_charge - 0.65) * 40) if self.board.charging_pop else 0,
                )
                if bot_key != self._hud_bot_key:
                    self._hud_bot_surf.fill((0, 0, 0, 0))
                    self._draw_play_hud_bot(self._hud_bot_surf, y_off=self.canvas_h - self._hud_bot_h)
                    self._hud_bot_tex.update(self._hud_bot_surf)
                    self._hud_bot_key = bot_key
                dst_bot_h = max(1, int(wh * (self._hud_bot_h / float(self.canvas_h))))
                self._hud_bot_tex.draw(dstrect=(0, wh - dst_bot_h, ww, dst_bot_h))

            if self.pointers:
                ftex = self._finger_tex.get(bool(self.board.lefty_stance))
                if ftex is not None:
                    sx_mul = ww / float(self.canvas_w)
                    sy_mul = wh / float(self.canvas_h)
                    for p in self.pointers.values():
                        fx, fy = p["pos"]
                        ftex.draw(dstrect=(int(fx * sx_mul) - 32, int(fy * sy_mul) - 32, 64, 64))

        self._sdl_ren.present()

    def _render_frame(self):
        if self._sdl_tex is not None and self._sdl_ren is not None and self.world_surf is not None:
            try:
                self._render_gpu_layers()
                return
            except Exception as exc:
                print("SDL2 GPU layer render failed:", exc)
                self._sdl_tex = None
                self.world_surf = None

        if self.app_state == "MENU":
            self._draw_menu()
        elif self.app_state == "HOWTO":
            self._draw_howto()
        else:
            finger_pts = [p["pos"] for p in self.pointers.values()]
            self._render_world_to_canvas(
                show_gates=(self.game_mode == "SNAKE"),
                finger_points=finger_pts,
            )
            if self.world_surf is not None and finger_pts:
                pad_dot = (255, 198, 68) if getattr(self.board, "lefty_stance", False) else (70, 225, 255)
                for fx, fy in finger_pts:
                    pygame.draw.circle(self.canvas, (255, 255, 255), (int(fx), int(fy)), 26, 3)
                    pygame.draw.circle(self.canvas, pad_dot, (int(fx), int(fy)), 12)
            self._draw_play_hud()
            if self.app_state == "PAUSED":
                stats = [
                    (self.park.TITLE, (140, 215, 255)),
                    (f"Score: {self.board.total_score:,}   |   Best Combo: {self.board.best_combo:,}", (225, 232, 244)),
                ]
                self._draw_overlay_modal("PAUSED", (255, 224, 96), stats, self.pause_buttons)
            elif self.app_state == "HACKS":
                self._draw_hacks_modal()
            elif self.app_state == "HEAT_OVER":
                done_n = sum(1 for v in self.board.objectives.values() if v)
                total_goals = len(self.park.OBJECTIVES_SPEC)
                title = "LINE CLEARED!" if self._challenge_won else "HEAT COMPLETE!"
                tcol = (115, 255, 175) if self._challenge_won else (78, 232, 255)
                best = self.high_scores.get(self._score_key(self.game_mode), 0)
                stats = [
                    (self.park.TITLE, (140, 215, 255)),
                    (f"Final Score: {self.board.total_score:,}", (255, 232, 108)),
                    (f"Best Combo: {self.board.best_combo:,}", (225, 234, 246)),
                    (f"Snake Gates: {self.gates_cleared}   |   Goals: {done_n}/{total_goals}", (185, 215, 240)),
                    (f"Record ({self.game_mode}): {best:,}", (145, 255, 195)),
                ]
                self._draw_overlay_modal(title, tcol, stats, self.over_buttons)

        if IS_MOBILE or IS_WEB:
            self.screen.blit(self.canvas, (0, 0))
        else:
            ww, wh = self.screen.get_size()
            scale = min(ww / self.canvas_w, wh / self.canvas_h)
            sw, sh = int(self.canvas_w * scale), int(self.canvas_h * scale)
            ox, oy = (ww - sw) // 2, (wh - sh) // 2
            self.screen.fill((16, 18, 24))
            if sw == self.canvas_w and sh == self.canvas_h:
                self.screen.blit(self.canvas, (ox, oy))
            elif sw > 0 and sh > 0:
                self.screen.blit(pygame.transform.smoothscale(self.canvas, (sw, sh)), (ox, oy))

        pygame.display.flip()

    async def run(self):
        target_fps = 0 if IS_ANDROID else PHYSICS_FPS
        if IS_ANDROID:
            self._fps_t0 = pygame.time.get_ticks() / 1000.0
        while self.running:
            dt = self.clock.tick(target_fps) / 1000.0
            dt = min(dt, 0.05)
            self.t_sec += dt

            self.audio.process_pending()
            self.audio.update_music(self.app_state in ("MENU", "PLAY", "HOWTO"))

            self._process_events()
            if self.app_state == "PLAY":
                self._step_play(dt)

            self._render_frame()
            if IS_ANDROID and not self._fps_logged:
                self._fps_frames += 1
                if self._fps_frames >= 90:
                    elapsed = max(0.001, pygame.time.get_ticks() / 1000.0 - self._fps_t0)
                    print(f"[PBGF] 90f avg FPS={self._fps_frames / elapsed:.1f} sdl_tex={self._sdl_tex is not None} world={self.world_surf.get_size() if self.world_surf else None}")
                    self._fps_logged = True
            await asyncio.sleep(0)

        pygame.quit()


async def main(ultra_3d=None):
    if not IS_MOBILE and not IS_WEB:
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
    if ultra_3d is None:
        ultra_3d = ("--ultra" in sys.argv) or (os.environ.get("PBGF_ULTRA_3D") == "1")
    game = PlasticBoardGame(ultra_3d=ultra_3d)
    game.setup()
    await game.run()


if __name__ == "__main__":
    asyncio.run(main())
