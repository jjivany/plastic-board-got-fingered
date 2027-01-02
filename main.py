"""Plastic Board Got Fingered (PBGF) — Version 7.0.

Levels:
- Level 1: Snaking Hangers (24-Pack Tray, Brick Plane, Popsicle Ramp & White Hanger)
- Level 2: Even Leftiers: Shed Bar (Beer Flat, Tap Handles, Hex-Nut Ramp, PVC Rag & Chrome Wrench)
- Level 3: Glass Mall Escalator (Atrium Marble Concourse, Twin Escalators & Chrome Spine)
- Level 4: Sandy Fingers Cove (Beach Sandbox, Lifeguard Buoy, Sculpted Bikini & Tiki Rail)
- Level 5: Club Velvet Wood (Indoor Lounge Halfpipes, Disco Mirror Ball & Champagne Pole)
- Level 6: Custom Shed Park (7x9 Modular JSON Skatepark Builder + IRC Sharing)
- Endless Mode: Booze Boulevard (Procedural Downhill Obstacle Gauntlet)
"""

import asyncio
import collections
import json
import math
import os
import random
import sys

from input_gamepad import GamepadManager, set_sdl_gamepad_env

if hasattr(os, "name") and os.name == "posix" and not hasattr(sys, "getandroidapilevel") and "ANDROID_ARGUMENT" not in os.environ:
    os.environ["SDL_VIDEO_WAYLAND_WMCLASS"] = "plastic_board_got_fingered"
    os.environ["SDL_VIDEO_X11_WMCLASS"] = "plastic_board_got_fingered"
    os.environ["SDL_HINT_ACCELEROMETER_AS_JOYSTICK"] = "0"
    set_sdl_gamepad_env()
os.environ.setdefault("SDL_TOUCH_MOUSE_EVENTS", "0")

import pygame
from pygame.locals import (
    DOUBLEBUF,
    FULLSCREEN,
    KEYDOWN,
    KEYUP,
    K_1,
    K_2,
    K_3,
    K_4,
    K_5,
    K_6,
    K_BACKSPACE,
    K_DOWN,
    K_ESCAPE,
    K_EQUALS,
    K_F11,
    K_LEFT,
    K_LEFTBRACKET,
    K_LSHIFT,
    K_MINUS,
    K_RETURN,
    K_RIGHT,
    K_RIGHTBRACKET,
    K_RSHIFT,
    K_SPACE,
    K_TAB,
    K_UP,
    K_a,
    K_b,
    K_c,
    K_d,
    K_e,
    K_f,
    K_g,
    K_j,
    K_k,
    K_l,
    K_m,
    K_n,
    K_p,
    K_q,
    K_r,
    K_s,
    K_t,
    K_v,
    K_w,
    K_x,
    K_z,
    KMOD_ALT,
    MOUSEBUTTONDOWN,
    MOUSEBUTTONUP,
    MOUSEMOTION,
    QUIT,
    RESIZABLE,
    SCALED,
    VIDEORESIZE,
)

from audio_engine import FingerboardAudioEngine
from battle_mode import (
    BattleArenaManager,
    BoardMatchManager,
    HeatCompManager,
    ITEM_COLORS,
    ITEM_LABELS,
    RemoteBoardProxy,
)
from board_customizer import (
    DECK_COLORS,
    GRAPHIC_STYLES,
    GRIP_COLORS,
    GRIP_STYLES,
    PLY_COLORS,
    PRESET_PROFILES,
    STAT_TUNES,
    TRUCK_FINISHES,
    WHEEL_COLORS,
    load_board_config,
    normalize_board_config,
    save_board_config,
)
from career_mode import CareerTourManager, TOUR_STOPS
from endless_mode import EndlessDownhillPark, EndlessRunManager, load_endless_best
from ghost_replay import GhostPlayback, GhostRecorder, load_ghost, save_ghost
from net_irc import PBGFIRCManager
from park_beach_sandbox import BeachSandboxPark
from park_builder import (
    PARK_TEMPLATES,
    CustomBuilderPark,
    load_custom_park_data,
    normalize_park_data,
    pack_custom_park,
    save_custom_park_data,
    unpack_custom_park,
)
from park_glass_escalator import GlassEscalatorPark
from park_indoor_lounge import IndoorLoungePark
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
from ui_screens import (
    draw_career_screen,
    draw_designer_screen,
    draw_heat_wait_screen,
    draw_lore_screen,
    draw_neon_2027_header,
    draw_online_screens,
    draw_park_builder_screen,
    draw_replay_screen,
)

GAME_TITLE = "Plastic Board Got Fingered"
GAME_BUILD_TAG = "v7.0 • PBGF"
ULTRA_BUILD_TAG = "v7.0 • 3D R(L)/G(R)"


class PlasticBoardGame:
    """Main application state machine, hybrid input controller, multiplayer & renderer."""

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
        self._hud_bot_h = 200
        self._finger_tex = {}
        self._world_freeze_key = None
        self._fps_frames = 0
        self._fps_t0 = 0.0
        self._fps_logged = False
        self.canvas_w = BASE_WIDTH
        self.canvas_h = BASE_HEIGHT
        self.is_fullscreen = False
        self._windowed_size = (720, 960)
        self.clock = None
        self.running = True

        self.app_state = "MENU"  # MENU, PLAY, PAUSED, HEAT_OVER, HEAT_WAIT, DESIGNER, LORE, CAREER, PARK_BUILDER, REPLAY, ONLINE_MENU, ROOM_PROMPT, SERVER_BROWSER, NET_CONNECTING
        self.game_mode = "SNAKE"  # SNAKE, CHALLENGE, HEAT_COMP, ENDLESS_RUN, MK_BATTLE, BOARD_DUEL, FREE
        self.show_touch_pads = True

        self.builder_park_data = load_custom_park_data()
        self.custom_park = CustomBuilderPark(self.builder_park_data)
        self.levels = [
            SnakingHangersPark(),
            ShedBarPark(),
            GlassEscalatorPark(),
            BeachSandboxPark(),
            IndoorLoungePark(),
            self.custom_park,
        ]
        self.level_idx = 0
        self.park = self.levels[self.level_idx]
        self.board_cfg = load_board_config(self._app_dir())
        self.board = Fingerboard(self.park)
        self.board.set_custom_config(self.board_cfg)
        self.cam = Camera3D()  # Default CHASE camera in v5.0+!
        self.renderer = ParkRenderer3D()
        self.audio = None
        self.gamepad = None

        # Active managers (v5..v7)
        self.heat_mgr = None
        self.battle_mgr = None
        self.board_mgr = None
        self.endless_mgr = None
        self.online_free_rival = None
        self.career_mgr = CareerTourManager()
        self.active_career_stop = None
        self.career_goal_awarded = False
        self.ghost_rec = None
        self.active_ghost_pb = None
        self.ghost_t = 0.0
        self.net = PBGFIRCManager()

        # Screen, Builder, Replay & IRC state
        self._screen_hitboxes = []
        self.menu_focus = ("BTN", 0)
        self.designer_focus_row = 0
        self.lore_tab = 0
        self.builder_brush = "KICKER"
        self.builder_cursor = (3, 4)
        self.builder_tpl_idx = 0
        self.builder_status = ""
        self.pending_custom_park_share = False
        self.replay_pb = None
        self.replay_t = 0.0
        self.replay_speed = 1.0
        self.replay_paused = False
        self.online_match_type = "BOARD_DUEL"
        self.irc_prompt_is_host = True
        self.irc_room_input = "shedbar"
        self.irc_browser_rooms = []
        self.irc_browser_loading = False
        self.irc_browser_err = ""
        self.irc_lobby_messages = []
        self.irc_lobby_names = []
        self.irc_chat_input = ""

        self.t_sec = 0.0
        self.heat_time = 90.0
        self.active_gate_idx = 0
        self.gates_cleared = 0
        self.snake_chain = 0
        self.high_scores = {}
        self._challenge_won = False
        self._grind_haptic_cd = 0.0

        # Active multi-touch / mouse pointers
        self.pointers = {}
        self.pad_holds = {}
        self.last_two_angle = None
        self.last_two_mid = None
        self.mouse_pos = pygame.math.Vector2(BASE_WIDTH * 0.5, BASE_HEIGHT * 0.5)

        # Prebuilt rects
        self.level_tabs = []
        self.menu_buttons = []
        self.hud_buttons = []
        self.touch_pads = []
        self.use_item_btn_rect = pygame.Rect(0, 0, 180, 100)
        self.pause_buttons = []
        self.over_buttons = []

        self.font_title = None
        self.font_lg = None
        self.font_md = None
        self.font_sm = None
        self.font_xs = None

        self._load_save()

    @staticmethod
    def _app_dir():
        return os.path.dirname(os.path.abspath(__file__))

    def _save_path(self):
        if IS_WEB:
            return None
        if IS_ANDROID:
            base = os.environ.get("ANDROID_PRIVATE", self._app_dir())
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
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"high_scores": self.high_scores}, f)
            os.replace(tmp, path)
        except Exception:
            pass

    def setup(self):
        pygame.display.init()
        pygame.font.init()
        self.gamepad = GamepadManager()
        sub_cap = ULTRA_BUILD_TAG if (self.ultra_edition or self.stereo_rg) else self.park.TITLE
        pygame.display.set_caption(f"{GAME_TITLE} - {sub_cap}")
        try:
            icon_path = os.path.join(self._app_dir(), "icon.png")
            if os.path.exists(icon_path):
                pygame.display.set_icon(pygame.image.load(icon_path))
        except Exception:
            pass

        try:
            allowed = [QUIT, KEYDOWN, KEYUP, MOUSEBUTTONDOWN, MOUSEBUTTONUP, MOUSEMOTION, VIDEORESIZE]
            for attr in (
                "FINGERDOWN",
                "FINGERUP",
                "FINGERMOTION",
                "WINDOWRESIZED",
                "JOYAXISMOTION",
                "JOYHATMOTION",
                "JOYBUTTONDOWN",
                "JOYBUTTONUP",
                "JOYDEVICEADDED",
                "JOYDEVICEREMOVED",
                "CONTROLLERAXISMOTION",
                "CONTROLLERBUTTONDOWN",
                "CONTROLLERBUTTONUP",
                "CONTROLLERDEVICEADDED",
                "CONTROLLERDEVICEREMOVED",
            ):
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
                self._windowed_size = (target_w, target_h)
            else:
                self._windowed_size = (self.canvas_w, self.canvas_h)
            self.screen = pygame.display.set_mode(self._windowed_size, RESIZABLE | DOUBLEBUF)

        if IS_ANDROID:
            argb_masks = (0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
            self.canvas = pygame.Surface((self.canvas_w, self.canvas_h), 0, 32, masks=argb_masks)
            set_target_alpha_masks(argb_masks)
            self.world_surf = None
            try:
                from pygame._sdl2.video import Renderer, Texture, Window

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
            self._sync_canvas_to_screen(relayout=False)
            self.world_surf = None

        self.clock = pygame.time.Clock()
        self.audio = FingerboardAudioEngine()
        self.audio.set_audio_vibe("menu", "MENU")

        self.font_title = CachedFont(pygame.font.Font(None, 72))
        self.font_lg = CachedFont(pygame.font.Font(None, 50))
        self.font_md = CachedFont(pygame.font.Font(None, 36))
        self.font_sm = CachedFont(pygame.font.Font(None, 28))
        self.font_xs = CachedFont(pygame.font.Font(None, 22))

        self._layout_ui()
        self.cam.snap_to_board(self.board, self.park)

    def select_level(self, idx):
        self.level_idx = idx % len(self.levels)
        self.park = self.levels[self.level_idx]
        self.board.reset(self.park)
        self.board.set_custom_config(self.board_cfg)
        sub_cap = ULTRA_BUILD_TAG if (self.ultra_edition or self.stereo_rg) else self.park.TITLE
        pygame.display.set_caption(f"{GAME_TITLE} - {sub_cap}")

    def _layout_ui(self):
        W, H = self.canvas_w, self.canvas_h
        cx = W // 2
        cy = H // 2

        # Zone 1: 6 Color-Coded Park Tabs cleanly in 3 + 3 pills (y = 266..368)
        self.level_tabs = []
        r1_w, gap1 = 296, 14
        r1_x0 = cx - (r1_w * 3 + gap1 * 2) // 2
        for i in range(6):
            row_i, col_i = divmod(i, 3)
            self.level_tabs.append((i, pygame.Rect(r1_x0 + col_i * (r1_w + gap1), 266 + row_i * 54, r1_w, 46)))

        # Zone 2: Clean v7 Hierarchical Menu (Hero+Career -> Solo -> Versus -> Build/Replay -> Settings)
        mw = 916
        mx0 = cx - mw // 2
        c3_w, c3_g = 294, 17
        c5_w, c5_g = 172, 14

        # Row 5: Story & Quick Settings (y = 832, h = 60)
        c6_g = 12
        c6_w = (mw - c6_g * 5) // 6
        self.menu_buttons = [
            # Row 1: Hero Play + Endless + Story Career (y = 434, h = 82)
            ("SNAKE", "PLAY: SNAKE RUN (90s)", (28, 172, 198), pygame.Rect(mx0, 434, 446, 82)),
            ("ENDLESS_RUN", "ENDLESS", (188, 52, 206), pygame.Rect(mx0 + 458, 434, 224, 82)),
            ("CAREER", "CAREER TOUR", (228, 152, 36), pygame.Rect(mx0 + 694, 434, 222, 82)),
            # Row 2: Solo Modes (y = 544, h = 70)
            ("HEAT_COMP", "3-HEAT COMP", (218, 128, 36), pygame.Rect(mx0, 544, c3_w, 70)),
            ("CHALLENGE", "LINE GOALS", (212, 66, 72), pygame.Rect(mx0 + c3_w + c3_g, 544, c3_w, 70)),
            ("FREE", "FREE SKATE", (46, 168, 108), pygame.Rect(mx0 + (c3_w + c3_g) * 2, 544, c3_w, 70)),
            # Row 3: Multiplayer & Duel (y = 644, h = 70)
            ("MK_BATTLE", "ROCK BATTLE", (224, 52, 146), pygame.Rect(mx0, 644, c3_w, 70)),
            ("BOARD_DUEL", "B.O.A.R.D. DUEL", (122, 68, 212), pygame.Rect(mx0 + c3_w + c3_g, 644, c3_w, 70)),
            ("ONLINE", "IRC ONLINE", (38, 158, 178), pygame.Rect(mx0 + (c3_w + c3_g) * 2, 644, c3_w, 70)),
            # Row 4: Garage, Builder & Ghost Theatre (y = 744, h = 68)
            ("DESIGNER", "BOARD DESIGNER", (206, 146, 38), pygame.Rect(mx0, 744, c3_w, 68)),
            ("PARK_BUILDER", "PARK BUILDER", (44, 148, 206), pygame.Rect(mx0 + c3_w + c3_g, 744, c3_w, 68)),
            ("REPLAY", "REPLAY THEATRE", (156, 78, 206), pygame.Rect(mx0 + (c3_w + c3_g) * 2, 744, c3_w, 68)),
            # Row 5: Quick Settings + Fullscreen
            ("LORE", "STORY & HELP", (76, 92, 138), pygame.Rect(mx0, 832, c6_w, 60)),
            ("CAM", "CAM: CHASE", (86, 78, 148), pygame.Rect(mx0 + (c6_w + c6_g), 832, c6_w, 60)),
            ("MUSIC_MUTE", "BGM: ON", (44, 142, 168), pygame.Rect(mx0 + (c6_w + c6_g) * 2, 832, c6_w, 60)),
            ("MUTE", "SFX: ON", (62, 76, 98), pygame.Rect(mx0 + (c6_w + c6_g) * 3, 832, c6_w, 60)),
            ("STEREO", "3D R/G: OFF", (184, 108, 34), pygame.Rect(mx0 + (c6_w + c6_g) * 4, 832, c6_w, 60)),
            ("FULL", "FULL: OFF", (58, 118, 168), pygame.Rect(mx0 + (c6_w + c6_g) * 5, 832, c6_w, 60)),
        ]

        mid_x = max(428, min(W - 530, cx - 137))
        self.hud_buttons = [
            ("STEREO", pygame.Rect(mid_x, 22, 274, 50)),
            ("CAM", pygame.Rect(W - 245, 22, 222, 50)),
            ("MUSIC_MUTE", pygame.Rect(mid_x, 80, 132, 46)),
            ("MUTE", pygame.Rect(mid_x + 142, 80, 132, 46)),
            ("LEFTY", pygame.Rect(W - 245, 80, 106, 46)),
            ("PADS", pygame.Rect(W - 129, 80, 106, 46)),
            ("PAUSE", pygame.Rect(W - 245, 134, 222, 46)),
        ]

        self.touch_pads = [
            ("MANUAL", "MANUAL", (226, 158, 52), pygame.Rect(28, H - 134, 150, 104)),
            ("SHUV", "SHUVIT", (142, 92, 214), pygame.Rect(190, H - 124, 134, 94)),
            ("FLIP", "KICKFLIP", (42, 162, 220), pygame.Rect(W - 344, H - 124, 140, 94)),
            ("POP", "OLLIE", (222, 68, 60), pygame.Rect(W - 192, H - 144, 164, 116)),
        ]
        self.use_item_btn_rect = pygame.Rect(cx - 104, H - 140, 208, 108)

        self.pause_buttons = [
            ("RESUME", "RESUME SESSION", (52, 166, 108), pygame.Rect(cx - 220, cy - 120, 440, 56)),
            ("MUSIC_MUTE", "BGM: ON", (44, 142, 168), pygame.Rect(cx - 220, cy - 52, 440, 56)),
            ("FULL", "FULLSCREEN (F11)", (58, 118, 168), pygame.Rect(cx - 220, cy + 16, 440, 56)),
            ("RESTART", "RESTART RUN", (38, 142, 208), pygame.Rect(cx - 220, cy + 84, 440, 56)),
            ("CAM", "SWITCH CAMERA", (112, 86, 168), pygame.Rect(cx - 220, cy + 152, 440, 56)),
            ("MENU", "MAIN MENU", (202, 68, 62), pygame.Rect(cx - 220, cy + 220, 440, 56)),
        ]

        self.over_buttons = [
            ("RETRY", "SKATE AGAIN", (42, 156, 214), pygame.Rect(cx - 220, cy + 180, 440, 88)),
            ("MENU", "MAIN MENU", (88, 96, 116), pygame.Rect(cx - 220, cy + 292, 440, 84)),
        ]

    def _sync_canvas_to_screen(self, relayout=True):
        """Adapt virtual canvas width/height to desktop aspect ratio for zero-letterbox widescreen."""
        if not IS_MOBILE and not IS_WEB and self.screen is not None:
            ww, wh = max(320, self.screen.get_width()), max(420, self.screen.get_height())
            aspect = ww / float(wh)
            base_aspect = BASE_WIDTH / float(BASE_HEIGHT)
            if aspect >= base_aspect:
                new_h = BASE_HEIGHT
                new_w = max(BASE_WIDTH, min(2560, int(round(BASE_HEIGHT * aspect))))
            else:
                new_w = BASE_WIDTH
                new_h = max(BASE_HEIGHT, min(2200, int(round(BASE_WIDTH / aspect))))
        else:
            new_w, new_h = self.canvas_w, self.canvas_h

        if self.canvas is None or new_w != self.canvas_w or new_h != self.canvas_h:
            self.canvas_w = new_w
            self.canvas_h = new_h
            self.canvas = pygame.Surface((self.canvas_w, self.canvas_h)).convert()
            self._dim_cache.clear()
            if relayout and self.font_title is not None:
                self._layout_ui()

    def _resize_desktop_window(self, new_w, new_h):
        if IS_MOBILE or IS_WEB or self.is_fullscreen:
            return
        w = max(400, int(new_w))
        h = max(520, int(new_h))
        self._windowed_size = (w, h)
        self.screen = pygame.display.set_mode((w, h), RESIZABLE | DOUBLEBUF)
        self._sync_canvas_to_screen()

    def toggle_fullscreen(self):
        """Toggle desktop fullscreen cleanly (F11 / Alt+Enter) and rescale canvas edge-to-edge."""
        if IS_MOBILE or IS_WEB:
            return self.is_fullscreen
        if not self.is_fullscreen:
            if self.screen is not None:
                self._windowed_size = self.screen.get_size()
            desk_sizes = pygame.display.get_desktop_sizes()
            fw, fh = desk_sizes[0] if desk_sizes else (1920, 1080)
            self.screen = pygame.display.set_mode((max(640, fw), max(480, fh)), FULLSCREEN | DOUBLEBUF)
            self.is_fullscreen = True
        else:
            self.screen = pygame.display.set_mode(self._windowed_size, RESIZABLE | DOUBLEBUF)
            self.is_fullscreen = False
        self._sync_canvas_to_screen()
        self.board.banner_text = "FULLSCREEN (F11)" if self.is_fullscreen else "WINDOWED MODE (F11)"
        self.board.banner_timer = 1.4
        self.board.banner_color = (78, 236, 255)
        return self.is_fullscreen

    def scale_pos(self, pos):
        if IS_MOBILE or IS_WEB:
            return pygame.math.Vector2(pos[0], pos[1])
        ww, wh = self.screen.get_size()
        scale = min(ww / self.canvas_w, wh / self.canvas_h)
        sw, sh = int(self.canvas_w * scale), int(self.canvas_h * scale)
        ox, oy = (ww - sw) // 2, (wh - sh) // 2
        mx = (pos[0] - ox) / scale if scale > 0 else pos[0]
        my = (pos[1] - oy) / scale if scale > 0 else pos[1]
        return pygame.math.Vector2(mx, my)

    def _go_to_menu(self):
        if self.net:
            self.net.close()
        if self.audio:
            self.audio.update_loops(0.0, 0.0)
            self.audio.set_audio_vibe("menu", "MENU")
        self.park = self.levels[self.level_idx]
        self.board.reset(self.park)
        self.board.set_custom_config(self.board_cfg)
        self.active_career_stop = None
        self.active_ghost_pb = None
        self.app_state = "MENU"

    def _launch_career_stop(self, stop_idx):
        stop = TOUR_STOPS[stop_idx % len(TOUR_STOPS)]
        self.career_mgr.selected_idx = stop["idx"]
        self.career_mgr.save()
        self.select_level(stop["level_idx"])
        mode_map = {
            "FREE_SKATE": "FREE",
            "BOARD_MATCH": "BOARD_DUEL",
            "HEAT_COMP": "HEAT_COMP",
            "MK_BATTLE": "MK_BATTLE",
        }
        run_mode = mode_map.get(stop["mode"], "FREE")
        self.start_run(run_mode, career_stop_idx=stop["idx"])
        if run_mode == "BOARD_DUEL" and self.board_mgr is not None:
            self.board_mgr.opponent_name = stop["boss"]
            self.board_mgr.rival.name = stop["boss"]
        self.board.banner_text = f"{stop['title']} - VS {stop['boss'].upper()}"
        self.board.banner_timer = 2.6
        self.board.banner_color = stop["color"]

    def _open_replay_theatre(self):
        gd = load_ghost(self.park.LEVEL_ID)
        self.replay_pb = GhostPlayback(gd) if gd else None
        self.replay_t = 0.0
        self.replay_speed = 1.0
        self.replay_paused = False
        if self.audio:
            self.audio.set_audio_vibe(self.park.LEVEL_ID, "REPLAY")
        self.app_state = "REPLAY"

    def _builder_apply_cell(self, col, row):
        self.builder_cursor = (col, row)
        pieces = self.builder_park_data.setdefault("pieces", [])
        existing = next((p for p in pieces if p["col"] == col and p["row"] == row), None)
        if existing is not None:
            if existing["type"] == self.builder_brush:
                existing["rot"] = (existing["rot"] + 1) % 4
                self.builder_status = f"Rotated {existing['type']} at ({col},{row})"
            else:
                existing["type"] = self.builder_brush
                existing["rot"] = 0
                self.builder_status = f"Replaced cell ({col},{row}) with {self.builder_brush}"
        else:
            if len(pieces) >= 18:
                self.builder_status = "Max 18 pieces reached! Clear a cell first."
                return
            pieces.append({"type": self.builder_brush, "col": col, "row": row, "rot": 0})
            self.builder_status = f"Placed {self.builder_brush} at ({col},{row})"
        self.builder_park_data = normalize_park_data(self.builder_park_data)
        self.custom_park.set_park_data(self.builder_park_data)

    def _builder_rotate_cell(self, col, row):
        for p in self.builder_park_data.get("pieces", []):
            if p["col"] == col and p["row"] == row:
                p["rot"] = (p["rot"] + 1) % 4
                self.custom_park.set_park_data(self.builder_park_data)
                self.builder_status = f"Rotated cell ({col},{row})"
                return

    def _builder_erase_cell(self, col, row):
        before = len(self.builder_park_data.get("pieces", []))
        self.builder_park_data["pieces"] = [
            p for p in self.builder_park_data.get("pieces", []) if not (p["col"] == col and p["row"] == row)
        ]
        if len(self.builder_park_data["pieces"]) != before:
            self.custom_park.set_park_data(self.builder_park_data)
            self.builder_status = f"Cleared cell ({col},{row})"

    def start_run(self, mode, from_net=False, keep_heat_mgr=False, career_stop_idx=None, race_ghost=False):
        if not from_net and self.net and self.net.matched:
            self.net.close()

        self.game_mode = mode
        if career_stop_idx is not None or not keep_heat_mgr:
            self.active_career_stop = career_stop_idx
        self.career_goal_awarded = False
        if mode == "ENDLESS_RUN":
            self.park = EndlessDownhillPark()
        else:
            self.park = self.levels[self.level_idx]

        self.board = Fingerboard(self.park)
        self.board.set_custom_config(self.board_cfg)
        if hasattr(self.park, "reset_surprises"):
            self.park.reset_surprises()
        self.park.prop_spin_boost = 0.0
        self.park.plane_wobble = 0.0

        self.battle_mgr = None
        self.board_mgr = None
        self.endless_mgr = None
        self.online_free_rival = None
        if not keep_heat_mgr:
            self.heat_mgr = None

        self.ghost_rec = GhostRecorder(self.park.LEVEL_ID, self.board_cfg)
        self.ghost_t = 0.0
        if race_ghost or (mode in ("SNAKE", "FREE") and not from_net):
            gd = load_ghost(self.park.LEVEL_ID)
            self.active_ghost_pb = GhostPlayback(gd) if gd else None
        else:
            self.active_ghost_pb = None

        is_online = bool(from_net and self.net and self.net.matched)
        opp_name = self.net.opponent if is_online else "Rival"
        opp_cfg = self.net.opponent_board_cfg if is_online else None

        if mode == "HEAT_COMP":
            if self.heat_mgr is None or self.heat_mgr.heat_idx >= 3:
                self.heat_mgr = HeatCompManager(self.park.TITLE)
            self.heat_time = self.heat_mgr.heat_duration
        elif mode == "MK_BATTLE":
            self.battle_mgr = BattleArenaManager(self.park, is_online=is_online, opponent_name=opp_name, opponent_cfg=opp_cfg)
            self.heat_time = self.battle_mgr.time_left
        elif mode == "BOARD_DUEL":
            is_h = self.net.is_host if is_online else True
            self.board_mgr = BoardMatchManager(self.park, is_host=is_h, is_online=is_online, opponent_name=opp_name, opponent_cfg=opp_cfg)
        elif mode == "ENDLESS_RUN":
            self.endless_mgr = EndlessRunManager(self.park, self._app_dir())
        elif mode == "FREE" and is_online:
            sp = getattr(self.park, "battle_spawns", [(120.0, 120.0, 2.0, -1.5)])[0]
            self.online_free_rival = RemoteBoardProxy("opp", opp_name, sp[0], sp[1], sp[2], sp[3], opp_cfg, is_ai=False)
        else:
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
        if self.audio:
            self.audio.set_audio_vibe(self.park.LEVEL_ID, self.game_mode)
        self.app_state = "PLAY"

    def _finish_heat(self, won=False):
        self.board._bank_combo(self.audio)
        self._challenge_won = won
        if self.ghost_rec is not None and len(self.ghost_rec.frames) >= 12 and self.game_mode != "ENDLESS_RUN":
            payload = self.ghost_rec.export_payload(self.board.total_score)
            if payload:
                save_ghost(self.park.LEVEL_ID, payload)
        if self.game_mode == "ENDLESS_RUN" and self.endless_mgr is not None:
            self.endless_mgr._finish_record(self.board)
        elif self.game_mode == "HEAT_COMP" and self.heat_mgr is not None:
            self.heat_mgr.record_heat(self.board.total_score)

        if self.active_career_stop is not None:
            won_stop, sc_val = self.career_mgr.check_goal(
                self.active_career_stop,
                self.board,
                self.battle_mgr,
                self.board_mgr,
                self.heat_mgr,
            )
            if won_stop:
                self.career_mgr.complete_stop(self.active_career_stop, sc_val)
                if self.audio:
                    self.audio.play_trophy()
                won = True
                self._challenge_won = True

        if self.game_mode == "HEAT_COMP" and self.heat_mgr is not None:
            self.audio.update_loops(0.0, 0.0)
            self.app_state = "HEAT_WAIT"
            return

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
                if self.board.pop_ollie(1.0, self.audio):
                    self.gamepad.rumble("pop")
        elif pad_id == "FLIP":
            if not self.board.airborne and not self.board.grinding:
                self.board.pop_ollie(0.95, self.audio)
                self.gamepad.rumble("pop")
            self.board.trigger_flip(1)
        elif pad_id == "SHUV":
            if not self.board.airborne and not self.board.grinding:
                self.board.pop_ollie(0.95, self.audio)
                self.gamepad.rumble("pop")
            self.board.trigger_shuvit(1)

    def _handle_pad_release(self, pid):
        pad_id = self.pad_holds.pop(pid, None)
        if pad_id == "POP":
            self.board.charging_pop = False

    def _step_designer_field(self, field, delta):
        cfg = self.board_cfg
        if field == "preset":
            names = [p["name"] for p in PRESET_PROFILES]
            cur = names.index(cfg.get("name")) if cfg.get("name") in names else 0
            nxt = (cur + delta) % len(PRESET_PROFILES)
            self.board_cfg = normalize_board_config(PRESET_PROFILES[nxt])
        elif field == "deck_idx":
            cfg["deck_idx"] = (cfg["deck_idx"] + delta) % len(DECK_COLORS)
        elif field == "ply_idx":
            cfg["ply_idx"] = (cfg["ply_idx"] + delta) % len(PLY_COLORS)
        elif field == "grip_style":
            idx = GRIP_STYLES.index(cfg["grip_style"]) if cfg["grip_style"] in GRIP_STYLES else 0
            cfg["grip_style"] = GRIP_STYLES[(idx + delta) % len(GRIP_STYLES)]
        elif field == "grip_idx":
            cfg["grip_idx"] = (cfg["grip_idx"] + delta) % len(GRIP_COLORS)
        elif field == "graphic":
            idx = GRAPHIC_STYLES.index(cfg["graphic"]) if cfg["graphic"] in GRAPHIC_STYLES else 0
            cfg["graphic"] = GRAPHIC_STYLES[(idx + delta) % len(GRAPHIC_STYLES)]
        elif field == "truck_idx":
            cfg["truck_idx"] = (cfg["truck_idx"] + delta) % len(TRUCK_FINISHES)
        elif field == "wheel_idx":
            cfg["wheel_idx"] = (cfg["wheel_idx"] + delta) % len(WHEEL_COLORS)
        elif field == "tune_idx":
            cfg["tune_idx"] = (cfg["tune_idx"] + delta) % len(STAT_TUNES)
        self.board.set_custom_config(self.board_cfg)

    def _move_menu_focus(self, dx, dy):
        """2D spatial focus solver across Park Tabs and Menu Buttons for Keyboard/Gamepad."""
        items = [("TAB", i, r) for i, r in self.level_tabs] + [("BTN", j, r) for j, (_, _, _, r) in enumerate(self.menu_buttons)]
        if not items:
            return
        cur_idx = 0
        for idx, (k, arg, _) in enumerate(items):
            if (k, arg) == self.menu_focus:
                cur_idx = idx
                break
        _, _, cr = items[cur_idx]
        cx0, cy0 = cr.centerx, cr.centery

        best_i = cur_idx
        best_score = 1e9
        for idx, (_, _, r) in enumerate(items):
            if idx == cur_idx:
                continue
            vx = r.centerx - cx0
            vy = r.centery - cy0
            if dx != 0:
                if abs(vy) > 28 or vx * dx <= 4:
                    continue
                sc = abs(vx) + abs(vy) * 4.0
            else:
                if vy * dy <= 10:
                    continue
                sc = abs(vy) * 2.2 + abs(vx) * 0.55
            if sc < best_score:
                best_score = sc
                best_i = idx

        # Wrap smoothly across rows / top-to-bottom when at edge
        if best_i == cur_idx:
            if dx != 0:
                same_row = [idx for idx, (_, _, r) in enumerate(items) if abs(r.centery - cy0) <= 28]
                if len(same_row) > 1:
                    same_row.sort(key=lambda i: items[i][2].centerx)
                    pos = same_row.index(cur_idx)
                    best_i = same_row[(pos + dx) % len(same_row)]
            elif dy != 0:
                same_x = sorted(range(len(items)), key=lambda i: (items[i][2].centery, abs(items[i][2].centerx - cx0)))
                best_i = same_x[0] if dy > 0 else same_x[-1]

        self.menu_focus = (items[best_i][0], items[best_i][1])

    def _activate_menu_focus(self):
        kind, arg = self.menu_focus
        if kind == "TAB":
            self.select_level(arg)
        elif 0 <= arg < len(self.menu_buttons):
            self._trigger_menu_action(self.menu_buttons[arg][0])

    def _trigger_menu_action(self, bid):
        if bid in ("SNAKE", "HEAT_COMP", "CHALLENGE", "ENDLESS_RUN", "MK_BATTLE", "BOARD_DUEL", "FREE"):
            self.start_run(bid)
        elif bid == "CAREER":
            self.app_state = "CAREER"
        elif bid == "PARK_BUILDER":
            self.builder_status = ""
            self.app_state = "PARK_BUILDER"
        elif bid == "REPLAY":
            self._open_replay_theatre()
        elif bid == "ONLINE":
            self.app_state = "ONLINE_MENU"
        elif bid == "DESIGNER":
            self.app_state = "DESIGNER"
        elif bid == "LORE":
            self.app_state = "LORE"
        elif bid == "CAM":
            self.cam.cycle_mode()
        elif bid == "MUSIC_MUTE":
            self.audio.toggle_music_muted()
        elif bid == "MUTE":
            self.audio.set_muted(not self.audio.muted)
        elif bid == "STEREO":
            self._toggle_stereo_rg()
        elif bid == "FULL":
            self.toggle_fullscreen()

    def _on_pointer_down(self, pid, pos):
        mx, my = pos.x, pos.y
        self.mouse_pos = pygame.math.Vector2(mx, my)

        if self.app_state == "MENU":
            for lidx, rect in self.level_tabs:
                if rect.collidepoint(mx, my):
                    self.menu_focus = ("TAB", lidx)
                    self.audio.play_click()
                    self.select_level(lidx)
                    return
            for bidx, (bid, _, _, rect) in enumerate(self.menu_buttons):
                if rect.collidepoint(mx, my):
                    self.menu_focus = ("BTN", bidx)
                    self.audio.play_click()
                    self._trigger_menu_action(bid)
                    return
            return

        if self.app_state == "DESIGNER":
            for kind, arg, rect in self._screen_hitboxes:
                if rect.collidepoint(mx, my):
                    if kind == "row_prev":
                        self.audio.play_click()
                        self._step_designer_field(arg, -1)
                        return
                    if kind == "row_next":
                        self.audio.play_click()
                        self._step_designer_field(arg, 1)
                        return
                    if kind == "RANDOM":
                        self.audio.play_trick()
                        self.board_cfg = {
                            "name": "CUSTOM STREET 27",
                            "deck_idx": random.randrange(len(DECK_COLORS)),
                            "ply_idx": random.randrange(len(PLY_COLORS)),
                            "grip_style": random.choice(GRIP_STYLES),
                            "grip_idx": random.randrange(len(GRIP_COLORS)),
                            "graphic": random.choice(GRAPHIC_STYLES),
                            "truck_idx": random.randrange(len(TRUCK_FINISHES)),
                            "wheel_idx": random.randrange(len(WHEEL_COLORS)),
                            "tune_idx": random.randrange(len(STAT_TUNES)),
                        }
                        self.board.set_custom_config(self.board_cfg)
                        return
                    if kind == "SAVE":
                        self.audio.play_click()
                        self.board_cfg = save_board_config(self._app_dir(), self.board_cfg)
                        self.board.set_custom_config(self.board_cfg)
                        self.app_state = "MENU"
                        return
            for kind, arg, rect in self._screen_hitboxes:
                if kind == "row_focus" and rect.collidepoint(mx, my):
                    self.designer_focus_row = arg
                    self.audio.play_hover()
                    return
            return

        if self.app_state == "CAREER":
            for kind, arg, rect in self._screen_hitboxes:
                if rect.collidepoint(mx, my):
                    self.audio.play_click()
                    if kind == "select_stop":
                        if self.career_mgr.selected_idx == arg:
                            self._launch_career_stop(arg)
                        else:
                            self.career_mgr.selected_idx = arg
                    elif kind == "LAUNCH":
                        self._launch_career_stop(self.career_mgr.selected_idx)
                    elif kind == "BACK":
                        self.app_state = "MENU"
                    return
            return

        if self.app_state == "PARK_BUILDER":
            for kind, arg, rect in self._screen_hitboxes:
                if rect.collidepoint(mx, my):
                    if kind == "cell":
                        self.audio.play_click()
                        self._builder_apply_cell(arg[0], arg[1])
                    elif kind == "brush":
                        self.audio.play_hover()
                        self.builder_brush = arg
                        self.builder_status = f"Brush: {arg}"
                    elif kind == "ROTATE":
                        self.audio.play_click()
                        self._builder_rotate_cell(*self.builder_cursor)
                    elif kind == "ERASE":
                        self.audio.play_click()
                        self._builder_erase_cell(*self.builder_cursor)
                    elif kind == "TEMPLATE":
                        self.audio.play_trick()
                        self.builder_tpl_idx = (self.builder_tpl_idx + 1) % len(PARK_TEMPLATES)
                        tpl = PARK_TEMPLATES[self.builder_tpl_idx]
                        self.builder_park_data = normalize_park_data(tpl)
                        self.custom_park.set_park_data(self.builder_park_data)
                        self.builder_status = f"Loaded Template: {tpl['name']}"
                    elif kind == "CLEAR_ALL":
                        self.audio.play_bail()
                        self.builder_park_data["pieces"] = []
                        self.custom_park.set_park_data(self.builder_park_data)
                        self.builder_status = "Cleared all pieces"
                    elif kind == "SAVE_PARK":
                        self.audio.play_trophy()
                        self.builder_park_data = save_custom_park_data(self.builder_park_data)
                        self.custom_park.set_park_data(self.builder_park_data)
                        self.builder_status = "Saved to custom_park.json!"
                    elif kind == "PLAY_TEST":
                        self.audio.play_click()
                        self.builder_park_data = save_custom_park_data(self.builder_park_data)
                        self.custom_park.set_park_data(self.builder_park_data)
                        self.select_level(5)
                        self.start_run("FREE")
                    elif kind == "SHARE_IRC":
                        self.audio.play_click()
                        self.builder_park_data = save_custom_park_data(self.builder_park_data)
                        self.custom_park.set_park_data(self.builder_park_data)
                        self.select_level(5)
                        if self.net and self.net.matched:
                            self.net.send_action({"cmd": "custom_park", "park": pack_custom_park(self.builder_park_data)})
                            self.builder_status = f"Sent '{self.builder_park_data['name']}' to {self.net.opponent}!"
                        else:
                            self.pending_custom_park_share = True
                            self.online_match_type = "FREE"
                            self.app_state = "ONLINE_MENU"
                    elif kind == "BACK":
                        self.audio.play_click()
                        self.builder_park_data = save_custom_park_data(self.builder_park_data)
                        self.custom_park.set_park_data(self.builder_park_data)
                        self.app_state = "MENU"
                    return
            return

        if self.app_state == "REPLAY":
            for kind, arg, rect in self._screen_hitboxes:
                if rect.collidepoint(mx, my):
                    self.audio.play_click()
                    if kind == "PLAY_PAUSE":
                        self.replay_paused = not self.replay_paused
                    elif kind == "SPEED":
                        speeds = (0.5, 1.0, 2.0)
                        idx = speeds.index(self.replay_speed) if self.replay_speed in speeds else 1
                        self.replay_speed = speeds[(idx + 1) % len(speeds)]
                    elif kind == "CAM":
                        self.cam.cycle_mode()
                    elif kind == "NEXT_PARK":
                        self.select_level(self.level_idx + 1)
                        self._open_replay_theatre()
                    elif kind == "RACE_GHOST":
                        self.start_run("FREE", race_ghost=True)
                    elif kind == "scrub" and self.replay_pb and self.replay_pb.frames:
                        frac = max(0.0, min(1.0, (mx - rect.x) / max(1.0, rect.w)))
                        self.replay_t = frac * self.replay_pb.duration
                    elif kind == "BACK":
                        self._go_to_menu()
                    return
            return

        if self.app_state == "LORE":
            for kind, arg, rect in self._screen_hitboxes:
                if rect.collidepoint(mx, my):
                    self.audio.play_click()
                    if kind == "lore_tab":
                        self.lore_tab = arg
                    elif kind == "BACK":
                        self.app_state = "MENU"
                    return
            return

        if self.app_state == "HEAT_WAIT":
            for kind, _arg, rect in self._screen_hitboxes:
                if rect.collidepoint(mx, my):
                    self.audio.play_click()
                    if kind == "NEXT_HEAT":
                        self.start_run("HEAT_COMP", keep_heat_mgr=True)
                    elif kind == "MENU":
                        self.heat_mgr = None
                        self.app_state = "MENU"
                    return
            return

        if self.app_state in ("ONLINE_MENU", "ROOM_PROMPT", "SERVER_BROWSER", "NET_CONNECTING"):
            self._handle_online_click(mx, my)
            return

        if self.app_state == "PAUSED":
            for bid, _, _, rect in self.pause_buttons:
                if rect.collidepoint(mx, my):
                    self.audio.play_click()
                    if bid == "RESUME":
                        self.app_state = "PLAY"
                    elif bid == "MUSIC_MUTE":
                        self.audio.toggle_music_muted()
                    elif bid == "FULL":
                        self.toggle_fullscreen()
                    elif bid == "RESTART":
                        self.start_run(self.game_mode, career_stop_idx=self.active_career_stop)
                    elif bid == "CAM":
                        self.cam.cycle_mode()
                    elif bid == "MENU":
                        self._go_to_menu()
                    return
            return

        if self.app_state == "HEAT_OVER":
            for bid, _, _, rect in self.over_buttons:
                if rect.collidepoint(mx, my):
                    self.audio.play_click()
                    if bid == "RETRY":
                        self.start_run(self.game_mode, career_stop_idx=self.active_career_stop)
                    elif bid == "MENU":
                        self._go_to_menu()
                    return
            return

        # PLAY state HUD & Touch Pads
        for bid, rect in self.hud_buttons:
            if rect.collidepoint(mx, my):
                self.audio.play_click()
                if bid == "STEREO":
                    self._toggle_stereo_rg()
                elif bid == "CAM":
                    self.cam.cycle_mode()
                elif bid == "MUSIC_MUTE":
                    self.audio.toggle_music_muted()
                elif bid == "LEFTY":
                    self.board.toggle_lefty()
                elif bid == "PADS":
                    self.show_touch_pads = not self.show_touch_pads
                elif bid == "MUTE":
                    self.audio.set_muted(not self.audio.muted)
                elif bid == "PAUSE":
                    self.audio.update_loops(0.0, 0.0)
                    self.app_state = "PAUSED"
                return

        if self.game_mode == "MK_BATTLE" and self.battle_mgr and self.use_item_btn_rect.collidepoint(mx, my):
            if self.battle_mgr.use_player_item(self.board, self.audio, self.net):
                self.gamepad.rumble("pop", 0.9)
            return

        if self.show_touch_pads:
            for pad_id, _, _, rect in self.touch_pads:
                if rect.collidepoint(mx, my):
                    self._handle_pad_press(pid, pad_id)
                    return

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

    def _start_irc_connect(self, is_host, room_name):
        mt_irc = {"BOARD_DUEL": "BOARD", "MK_BATTLE": "BATTLE", "FREE": "FREESKATE"}.get(self.online_match_type, "BOARD")
        nick = os.environ.get("USER", "ToolShedGuy")
        self.app_state = "NET_CONNECTING"
        self.net.connect(
            username=nick,
            is_host=is_host,
            room_name=room_name or "shedbar",
            mode="PLAY",
            match_type=mt_irc,
            level_idx=self.level_idx,
            board_cfg=self.board_cfg,
        )

    def _handle_online_click(self, mx, my):
        for kind, arg, rect in self._screen_hitboxes:
            if not rect.collidepoint(mx, my):
                continue
            self.audio.play_click()
            if self.app_state == "ONLINE_MENU":
                if kind == "set_mt":
                    self.online_match_type = arg
                elif kind == "lvl_prev":
                    self.select_level(self.level_idx - 1)
                elif kind == "lvl_next":
                    self.select_level(self.level_idx + 1)
                elif kind == "HOST":
                    self.irc_prompt_is_host = True
                    self.app_state = "ROOM_PROMPT"
                elif kind == "JOIN":
                    self.irc_prompt_is_host = False
                    self.app_state = "ROOM_PROMPT"
                elif kind == "BROWSE":
                    self.irc_browser_rooms = []
                    self.irc_browser_err = ""
                    self.irc_browser_loading = True
                    self.app_state = "SERVER_BROWSER"
                    self.net.connect(os.environ.get("USER", "ToolShedGuy"), False, "lobby", mode="BROWSE", board_cfg=self.board_cfg)
                elif kind == "LOBBY_CHAT":
                    self.irc_lobby_messages = [("SYSTEM", "Connecting to public #pbgf_lobby on irc.rizon.net...")]
                    self.irc_lobby_names = []
                    self.irc_chat_input = ""
                    self.app_state = "LOBBY_CHAT"
                    self.net.connect(os.environ.get("USER", "ToolShedGuy"), False, "lobby", mode="LOBBY", board_cfg=self.board_cfg)
                elif kind == "BACK":
                    self.net.close()
                    self.app_state = "MENU"
            elif self.app_state == "LOBBY_CHAT":
                if kind == "quick_say" and arg:
                    self.net.send_lobby_chat(arg)
                    self.irc_lobby_messages.append(("YOU", arg))
                elif kind == "HOST_SHED":
                    self.irc_prompt_is_host = True
                    self._start_irc_connect(True, "shedbar")
                elif kind == "BACK":
                    self.net.close()
                    self.app_state = "ONLINE_MENU"
            elif self.app_state == "ROOM_PROMPT":
                if kind == "preset_room":
                    self.irc_room_input = arg
                elif kind == "CONNECT":
                    self._start_irc_connect(self.irc_prompt_is_host, self.irc_room_input)
                elif kind == "BACK":
                    self.app_state = "ONLINE_MENU"
            elif self.app_state == "SERVER_BROWSER":
                if kind == "join_room":
                    self._start_irc_connect(False, arg)
                elif kind == "REFRESH":
                    self.irc_browser_rooms = []
                    self.irc_browser_err = ""
                    self.irc_browser_loading = True
                    self.net.connect(os.environ.get("USER", "ToolShedGuy"), False, "lobby", mode="BROWSE", board_cfg=self.board_cfg)
                elif kind == "BACK":
                    self.net.close()
                    self.app_state = "ONLINE_MENU"
            elif self.app_state == "NET_CONNECTING":
                if kind == "CANCEL":
                    self.net.close()
                    self.app_state = "ONLINE_MENU"
            return

    def _on_pointer_move(self, pid, pos):
        mx, my = pos.x, pos.y
        self.mouse_pos = pygame.math.Vector2(mx, my)
        p = self.pointers.get(pid)
        if p is None:
            return
        p["pos"] = (mx, my)
        p["hist"].append((mx, my, self.t_sec))

        if self.app_state == "PLAY" and not p["flicked"] and len(p["hist"]) >= 2:
            ox, oy, ot = p["hist"][0]
            dt = max(0.016, self.t_sec - ot)
            dx = mx - ox
            dy = my - oy
            vy = dy / dt
            vx = dx / dt
            if not self.board.airborne and vy < -760.0 and dy < -32.0:
                p["flicked"] = True
                power = clamp(abs(vy) / 1400.0, 0.78, 1.32)
                if self.board.pop_ollie(power, self.audio, nollie=(len(self.pointers) >= 2)):
                    self.gamepad.rumble("pop")
            elif self.board.airborne and abs(vx) > 680.0 and abs(dx) > 36.0 and dt < 0.25:
                p["flicked"] = True
                self.board.trigger_flip(1 if vx > 0 else -1)

    def _on_pointer_up(self, pid, pos):
        if pid in self.pad_holds:
            self._handle_pad_release(pid)
            return
        p = self.pointers.pop(pid, None)
        if p is not None and not p["flicked"] and len(p["hist"]) >= 2:
            ox, oy, ot = p["hist"][0]
            dt = max(0.016, self.t_sec - ot)
            dy = pos.y - oy
            if dt <= 0.18 and dy / dt < -460.0 and dy < -20.0 and not self.board.airborne:
                if self.board.pop_ollie(1.0, self.audio):
                    self.gamepad.rumble("pop")
        if len(self.pointers) < 2:
            self.last_two_angle = None
            self.last_two_mid = None

    def _handle_gamepad_actions(self, actions):
        for act in actions:
            if act == "device_changed":
                self._sdl_modal_key = None
                continue
            if act == "camera":
                self.cam.cycle_mode()
                self.audio.play_hover()
                continue
            if act == "stereo_toggle":
                self._toggle_stereo_rg()
                self.audio.play_hover()
                continue
            if act == "pause":
                if self.app_state == "PLAY":
                    self.audio.update_loops(0.0, 0.0)
                    self.app_state = "PAUSED"
                elif self.app_state == "PAUSED":
                    self.app_state = "PLAY"
                continue

            if self.app_state == "MENU":
                if act == "nav_down":
                    self._move_menu_focus(0, 1)
                    self.audio.play_hover()
                elif act == "nav_up":
                    self._move_menu_focus(0, -1)
                    self.audio.play_hover()
                elif act == "nav_right":
                    self._move_menu_focus(1, 0)
                    self.audio.play_hover()
                elif act == "nav_left":
                    self._move_menu_focus(-1, 0)
                    self.audio.play_hover()
                elif act == "next_tab":
                    self.select_level(self.level_idx + 1)
                    self.audio.play_click()
                elif act == "prev_tab":
                    self.select_level(self.level_idx - 1)
                    self.audio.play_click()
                elif act == "confirm":
                    self.audio.play_click()
                    self._activate_menu_focus()
                elif act == "back":
                    self.select_level(self.level_idx + 1)
                    self.audio.play_click()
                continue

            if self.app_state == "DESIGNER":
                fields = ("preset", "deck_idx", "ply_idx", "grip_style", "grip_idx", "graphic", "truck_idx", "wheel_idx", "tune_idx")
                if act == "nav_up":
                    self.designer_focus_row = (self.designer_focus_row - 1) % len(fields)
                    self.audio.play_hover()
                elif act == "nav_down":
                    self.designer_focus_row = (self.designer_focus_row + 1) % len(fields)
                    self.audio.play_hover()
                elif act in ("nav_left", "prev_tab"):
                    self._step_designer_field(fields[self.designer_focus_row], -1)
                    self.audio.play_click()
                elif act in ("nav_right", "next_tab"):
                    self._step_designer_field(fields[self.designer_focus_row], 1)
                    self.audio.play_click()
                elif act in ("confirm", "back"):
                    self.board_cfg = save_board_config(self._app_dir(), self.board_cfg)
                    self.board.set_custom_config(self.board_cfg)
                    self.audio.play_click()
                    self.app_state = "MENU"
                continue

            if self.app_state == "CAREER":
                if act == "nav_up":
                    self.career_mgr.selected_idx = max(0, self.career_mgr.selected_idx - 1)
                    self.audio.play_hover()
                elif act == "nav_down":
                    self.career_mgr.selected_idx = min(self.career_mgr.unlocked_idx, self.career_mgr.selected_idx + 1)
                    self.audio.play_hover()
                elif act == "confirm":
                    self.audio.play_click()
                    self._launch_career_stop(self.career_mgr.selected_idx)
                elif act == "back":
                    self.audio.play_click()
                    self.app_state = "MENU"
                continue

            if self.app_state == "PARK_BUILDER":
                cx_b, cy_b = self.builder_cursor
                if act == "nav_left":
                    self.builder_cursor = (max(0, cx_b - 1), cy_b)
                    self.audio.play_hover()
                elif act == "nav_right":
                    self.builder_cursor = (min(6, cx_b + 1), cy_b)
                    self.audio.play_hover()
                elif act == "nav_up":
                    self.builder_cursor = (cx_b, max(0, cy_b - 1))
                    self.audio.play_hover()
                elif act == "nav_down":
                    self.builder_cursor = (cx_b, min(8, cy_b + 1))
                    self.audio.play_hover()
                elif act == "confirm":
                    self.audio.play_click()
                    self._builder_apply_cell(cx_b, cy_b)
                elif act in ("next_tab", "prev_tab"):
                    from park_builder import PIECE_ORDER
                    step_b = 1 if act == "next_tab" else -1
                    idx = PIECE_ORDER.index(self.builder_brush) if self.builder_brush in PIECE_ORDER else 0
                    self.builder_brush = PIECE_ORDER[(idx + step_b) % len(PIECE_ORDER)]
                    self.audio.play_hover()
                elif act == "kickflip":
                    self._builder_rotate_cell(cx_b, cy_b)
                elif act == "back":
                    self.builder_park_data = save_custom_park_data(self.builder_park_data)
                    self.custom_park.set_park_data(self.builder_park_data)
                    self.audio.play_click()
                    self.app_state = "MENU"
                continue

            if self.app_state == "REPLAY":
                if act == "confirm":
                    self.replay_paused = not self.replay_paused
                    self.audio.play_click()
                elif act in ("next_tab", "prev_tab"):
                    self.select_level(self.level_idx + (1 if act == "next_tab" else -1))
                    self._open_replay_theatre()
                elif act == "back":
                    self.audio.play_click()
                    self._go_to_menu()
                continue

            if self.app_state == "LORE":
                if act in ("nav_left", "nav_right", "prev_tab", "next_tab"):
                    self.lore_tab = 1 - self.lore_tab
                    self.audio.play_click()
                elif act in ("back", "confirm"):
                    self.audio.play_click()
                    self.app_state = "MENU"
                continue

            if self.app_state == "HEAT_WAIT":
                if act == "confirm" and self.heat_mgr and self.heat_mgr.heat_idx < 3:
                    self.start_run("HEAT_COMP", keep_heat_mgr=True)
                elif act == "back":
                    self.heat_mgr = None
                    self.app_state = "MENU"
                continue

            if self.app_state in ("PAUSED", "HEAT_OVER"):
                if act == "confirm":
                    if self.app_state == "PAUSED":
                        self.app_state = "PLAY"
                    else:
                        self.start_run(self.game_mode)
                elif act == "back":
                    self._go_to_menu()
                continue

            if self.app_state == "PLAY":
                if act == "ollie":
                    if not self.board.airborne or self.board.grinding:
                        if self.board.pop_ollie(1.05, self.audio):
                            self.gamepad.rumble("pop")
                elif act == "item" and self.game_mode == "MK_BATTLE" and self.battle_mgr and self.battle_mgr.player_item:
                    if self.battle_mgr.use_player_item(self.board, self.audio, self.net):
                        self.gamepad.rumble("pop", 0.9)
                elif act == "kickflip":
                    if not self.board.airborne and not self.board.grinding:
                        self.board.pop_ollie(0.95, self.audio)
                        self.gamepad.rumble("pop")
                    self.board.trigger_flip(1)
                elif act == "heelflip":
                    if not self.board.airborne and not self.board.grinding:
                        self.board.pop_ollie(0.95, self.audio)
                        self.gamepad.rumble("pop")
                    self.board.trigger_flip(-1)
                elif act == "shuvit":
                    if not self.board.airborne and not self.board.grinding:
                        self.board.pop_ollie(0.95, self.audio)
                        self.gamepad.rumble("pop")
                    self.board.trigger_shuvit(1)
                elif act == "reset":
                    sx, sy, sz, syaw = self.park.SPAWN_POSE
                    self.board.x, self.board.y, self.board.z, self.board.yaw = sx, sy, sz, syaw
                    self.board.vx = self.board.vy = self.board.vz = 0.0
                    self.board.grinding = False
                    self.board.airborne = False

    def _process_events(self):
        for event in pygame.event.get():
            if event.type == QUIT:
                self.running = False
                return

            if self.gamepad is not None:
                gp_acts = self.gamepad.process_event(event)
                if gp_acts:
                    self._handle_gamepad_actions(gp_acts)

            if event.type == VIDEORESIZE and not IS_MOBILE and not IS_WEB:
                self._resize_desktop_window(event.w, event.h)
            elif event.type == getattr(pygame, "WINDOWRESIZED", -1) and not IS_MOBILE and not IS_WEB:
                self._resize_desktop_window(getattr(event, "x", self.screen.get_width()), getattr(event, "y", self.screen.get_height()))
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
                self._on_keydown(event.key, getattr(event, "unicode", ""))
            elif event.type == KEYUP:
                self._on_keyup(event.key)

    def _on_keydown(self, key, uni=""):
        if key == K_F11 or (key == K_RETURN and (pygame.key.get_mods() & KMOD_ALT)):
            self.toggle_fullscreen()
            return

        if self.app_state == "LOBBY_CHAT":
            if key == K_ESCAPE:
                self.net.close()
                self.app_state = "ONLINE_MENU"
            elif key == K_RETURN:
                txt_out = self.irc_chat_input.strip()
                if txt_out:
                    self.net.send_lobby_chat(txt_out)
                    self.irc_lobby_messages.append(("YOU", txt_out))
                    self.irc_chat_input = ""
                    self.audio.play_click()
            elif key == K_BACKSPACE:
                self.irc_chat_input = self.irc_chat_input[:-1]
            elif uni and uni.isprintable() and len(self.irc_chat_input) < 72:
                self.irc_chat_input += uni
            return

        if self.app_state == "ROOM_PROMPT":
            if key == K_ESCAPE:
                self.app_state = "ONLINE_MENU"
            elif key == K_RETURN:
                self._start_irc_connect(self.irc_prompt_is_host, self.irc_room_input)
            elif key == K_BACKSPACE:
                self.irc_room_input = self.irc_room_input[:-1]
            elif uni and uni.isalnum() and len(self.irc_room_input) < 16:
                self.irc_room_input += uni.lower()
            return

        if key == K_ESCAPE or (key == K_p and self.app_state != "ROOM_PROMPT"):
            if self.app_state == "PLAY":
                self.audio.update_loops(0.0, 0.0)
                self.app_state = "PAUSED"
            elif self.app_state == "PAUSED":
                self.app_state = "PLAY"
            elif self.app_state in ("LORE", "CAREER", "ONLINE_MENU", "SERVER_BROWSER"):
                if self.net and self.app_state in ("ONLINE_MENU", "SERVER_BROWSER"):
                    self.net.close()
                self.app_state = "MENU" if self.app_state in ("LORE", "CAREER", "ONLINE_MENU") else "ONLINE_MENU"
            elif self.app_state == "PARK_BUILDER":
                self.builder_park_data = save_custom_park_data(self.builder_park_data)
                self.custom_park.set_park_data(self.builder_park_data)
                self.app_state = "MENU"
            elif self.app_state == "REPLAY":
                self._go_to_menu()
            elif self.app_state == "DESIGNER":
                self.board_cfg = save_board_config(self._app_dir(), self.board_cfg)
                self.board.set_custom_config(self.board_cfg)
                self.app_state = "MENU"
            elif self.app_state == "NET_CONNECTING":
                self.net.close()
                self.app_state = "ONLINE_MENU"
            elif self.app_state == "HEAT_WAIT":
                self.heat_mgr = None
                self.app_state = "MENU"
            return

        if key == K_c:
            self.cam.cycle_mode()
            self.audio.play_hover()
            return
        if key == K_b:
            muted_now = self.audio.toggle_music_muted()
            self.audio.play_click()
            self.board.banner_text = "MUSIC MUTED (SFX ON)" if muted_now else "CHIPTUNE MUSIC ON"
            self.board.banner_timer = 1.4
            self.board.banner_color = (255, 198, 96) if muted_now else (86, 244, 198)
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

        if self.app_state == "MENU":
            if key in (K_DOWN, K_s):
                self._move_menu_focus(0, 1)
                self.audio.play_hover()
            elif key in (K_UP, K_w):
                self._move_menu_focus(0, -1)
                self.audio.play_hover()
            elif key in (K_RIGHT, K_d):
                self._move_menu_focus(1, 0)
                self.audio.play_hover()
            elif key in (K_LEFT, K_a):
                self._move_menu_focus(-1, 0)
                self.audio.play_hover()
            elif key == K_TAB:
                self.menu_focus = ("BTN", (self.menu_focus[1] + 1) % len(self.menu_buttons)) if self.menu_focus[0] == "BTN" else ("BTN", 0)
                self.audio.play_hover()
            elif key == K_q:
                self.select_level(self.level_idx - 1)
                self.audio.play_click()
            elif key == K_e:
                self.select_level(self.level_idx + 1)
                self.audio.play_click()
            elif key in (K_1, K_2, K_3, K_4, K_5, K_6):
                self.select_level(key - K_1)
                self.audio.play_click()
            elif key in (K_RETURN, K_SPACE):
                self.audio.play_click()
                self._activate_menu_focus()
            return

        if self.app_state == "DESIGNER":
            fields = ("preset", "deck_idx", "ply_idx", "grip_style", "grip_idx", "graphic", "truck_idx", "wheel_idx", "tune_idx")
            if key == K_UP:
                self.designer_focus_row = (self.designer_focus_row - 1) % len(fields)
                self.audio.play_hover()
            elif key == K_DOWN:
                self.designer_focus_row = (self.designer_focus_row + 1) % len(fields)
                self.audio.play_hover()
            elif key == K_LEFT:
                self._step_designer_field(fields[self.designer_focus_row], -1)
                self.audio.play_click()
            elif key == K_RIGHT:
                self._step_designer_field(fields[self.designer_focus_row], 1)
                self.audio.play_click()
            elif key == K_RETURN:
                self.board_cfg = save_board_config(self._app_dir(), self.board_cfg)
                self.board.set_custom_config(self.board_cfg)
                self.app_state = "MENU"
            return

        if self.app_state == "CAREER":
            if key in (K_UP, K_w):
                self.career_mgr.selected_idx = max(0, self.career_mgr.selected_idx - 1)
                self.audio.play_hover()
            elif key in (K_DOWN, K_s):
                self.career_mgr.selected_idx = min(self.career_mgr.unlocked_idx, self.career_mgr.selected_idx + 1)
                self.audio.play_hover()
            elif key in (K_RETURN, K_SPACE):
                self.audio.play_click()
                self._launch_career_stop(self.career_mgr.selected_idx)
            return

        if self.app_state == "PARK_BUILDER":
            cx_b, cy_b = self.builder_cursor
            if key in (K_LEFT, K_a):
                self.builder_cursor = (max(0, cx_b - 1), cy_b)
                self.audio.play_hover()
            elif key in (K_RIGHT, K_d):
                self.builder_cursor = (min(6, cx_b + 1), cy_b)
                self.audio.play_hover()
            elif key in (K_UP, K_w):
                self.builder_cursor = (cx_b, max(0, cy_b - 1))
                self.audio.play_hover()
            elif key in (K_DOWN, K_s):
                self.builder_cursor = (cx_b, min(8, cy_b + 1))
                self.audio.play_hover()
            elif key in (K_SPACE, K_RETURN):
                self.audio.play_click()
                self._builder_apply_cell(cx_b, cy_b)
            elif key == K_r:
                self.audio.play_click()
                self._builder_rotate_cell(cx_b, cy_b)
            elif key in (K_BACKSPACE, K_x):
                self.audio.play_click()
                self._builder_erase_cell(cx_b, cy_b)
            elif key == K_TAB:
                from park_builder import PIECE_ORDER
                idx = PIECE_ORDER.index(self.builder_brush) if self.builder_brush in PIECE_ORDER else 0
                self.builder_brush = PIECE_ORDER[(idx + 1) % len(PIECE_ORDER)]
                self.audio.play_hover()
            return

        if self.app_state == "REPLAY":
            if key == K_SPACE:
                self.replay_paused = not self.replay_paused
                self.audio.play_click()
            elif key == K_RIGHT and self.replay_pb:
                self.replay_t += 2.0
            elif key == K_LEFT and self.replay_pb:
                self.replay_t = max(0.0, self.replay_t - 2.0)
            elif key == K_RETURN:
                self.start_run("FREE", race_ghost=True)
            elif key == K_TAB:
                self.select_level(self.level_idx + 1)
                self._open_replay_theatre()
            return

        if self.app_state == "LORE":
            if key in (K_LEFT, K_RIGHT, K_TAB):
                self.lore_tab = 1 - self.lore_tab
                self.audio.play_click()
            return

        if self.app_state != "PLAY":
            return

        if key == K_t:
            self.show_touch_pads = not self.show_touch_pads
        elif key == K_f:
            self.board.toggle_lefty()
            self.audio.play_hover()
        elif key in (K_g, K_RETURN) and self.game_mode == "MK_BATTLE" and self.battle_mgr:
            if self.battle_mgr.use_player_item(self.board, self.audio, self.net):
                self.gamepad.rumble("pop", 0.9)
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
        elif key == K_n:
            if not self.board.airborne or self.board.grinding:
                if self.board.pop_ollie(1.02, self.audio, nollie=True):
                    self.gamepad.rumble("pop")
        elif key in (K_q, K_j):
            if not self.board.airborne and not self.board.grinding:
                self.board.pop_ollie(0.95, self.audio)
                self.gamepad.rumble("pop")
            self.board.trigger_flip(1)
        elif key in (K_e, K_l):
            if not self.board.airborne and not self.board.grinding:
                self.board.pop_ollie(0.95, self.audio)
                self.gamepad.rumble("pop")
            self.board.trigger_flip(-1)
        elif key in (K_r, K_k):
            if not self.board.airborne and not self.board.grinding:
                self.board.pop_ollie(0.95, self.audio)
                self.gamepad.rumble("pop")
            self.board.trigger_shuvit(1)
        elif key == K_z:
            if self.board.grinding or self.board.airborne:
                if self.board.trigger_darkslide(self.audio):
                    self.gamepad.rumble("pop", 0.6)
            elif self.board.trigger_revert(self.audio):
                self.gamepad.rumble("pop", 0.55)

    def _on_keyup(self, key):
        if self.app_state != "PLAY":
            return
        if key == K_SPACE and self.board.charging_pop:
            self.board.charging_pop = False
            if self.board.pop_ollie(self.board.pop_charge, self.audio):
                self.gamepad.rumble("pop")
            self.board.pop_charge = 0.0

    def _poll_irc_events(self):
        if not self.net:
            return
        while True:
            msg = self.net.receive_action()
            if msg is None:
                break
            cmd = msg.get("cmd")
            if cmd == "server_list_item":
                self.irc_browser_rooms.append(msg)
            elif cmd == "server_list_done":
                self.irc_browser_loading = False
            elif cmd == "server_list_error":
                self.irc_browser_err = msg.get("error", "Browse error")
                self.irc_browser_loading = False
            elif cmd == "lobby_chat":
                self.irc_lobby_messages.append((msg.get("sender", "USER"), msg.get("text", "")))
                if len(self.irc_lobby_messages) > 60:
                    self.irc_lobby_messages = self.irc_lobby_messages[-60:]
            elif cmd == "lobby_names":
                for nm in msg.get("names", []):
                    if nm not in self.irc_lobby_names:
                        self.irc_lobby_names.append(nm)
            elif cmd == "matched":
                mt = msg.get("match_type", self.net.match_type)
                mode_map = {"BOARD": "BOARD_DUEL", "BATTLE": "MK_BATTLE", "FREESKATE": "FREE"}
                target_mode = mode_map.get(mt, self.online_match_type)
                lvl_i = int(msg.get("level_idx", self.level_idx)) % len(self.levels)
                self.select_level(lvl_i)
                self.start_run(target_mode, from_net=True)
                if self.pending_custom_park_share:
                    self.pending_custom_park_share = False
                    self.net.send_action({"cmd": "custom_park", "park": pack_custom_park(self.builder_park_data)})
            elif cmd == "custom_park":
                raw_p = msg.get("park")
                if raw_p:
                    self.builder_park_data = unpack_custom_park(raw_p)
                    self.custom_park.set_park_data(self.builder_park_data)
                    self.select_level(5)
                    self.start_run("FREE", from_net=True)
                    self.board.banner_text = f"LOADED IRC PARK: {self.custom_park.TITLE}"
                    self.board.banner_timer = 2.6
                    self.board.banner_color = (72, 238, 255)
            elif cmd == "opponent_left":
                self.board.banner_text = "OPPONENT LEFT IRC ROOM"
                self.board.banner_timer = 2.0
                self.board.banner_color = (255, 110, 110)
                if self.game_mode == "BOARD_DUEL" and self.board_mgr:
                    self.board_mgr.finished = True
                    self.board_mgr.winner = "OPPONENT DISCONNECTED — YOU WIN!"
            elif self.app_state == "PLAY":
                if self.game_mode == "MK_BATTLE" and self.battle_mgr:
                    self.battle_mgr.apply_remote_event(msg, self.board, self.audio)
                elif self.game_mode == "BOARD_DUEL" and self.board_mgr:
                    self.board_mgr.apply_remote_event(msg, self.board, self.audio)
                elif self.online_free_rival is not None and cmd == "pose":
                    rv = self.online_free_rival
                    rv.tx = float(msg.get("x", rv.x))
                    rv.ty = float(msg.get("y", rv.y))
                    rv.tz = float(msg.get("z", rv.z))
                    rv.tyaw = float(msg.get("yaw", rv.yaw))
                    rv.pitch = float(msg.get("pitch", 0.0))
                    rv.roll = float(msg.get("roll", 0.0))

    def _step_play(self, dt):
        self.gamepad.step_timers(dt)
        if self._grind_haptic_cd > 0.0:
            self._grind_haptic_cd = max(0.0, self._grind_haptic_cd - dt)

        if self.board.charging_pop:
            self.board.pop_charge = min(1.30, self.board.pop_charge + dt * 1.45)

        keys = pygame.key.get_pressed()
        push_axis = self.gamepad.push_axis
        steer_axis = self.gamepad.steer_axis
        if keys[K_w] or keys[K_UP]:
            push_axis += 1.0
        if keys[K_s] or keys[K_DOWN]:
            push_axis -= 0.72
        if keys[K_a] or keys[K_LEFT]:
            steer_axis -= 1.0
        if keys[K_d] or keys[K_RIGHT]:
            steer_axis += 1.0
        push_axis = clamp(push_axis, -1.0, 1.0)
        steer_axis = clamp(steer_axis, -1.5, 1.5)
        hold_manual = bool(keys[K_LSHIFT] or keys[K_RSHIFT] or keys[K_m]) or ("MANUAL" in self.pad_holds.values()) or self.gamepad.hold_manual

        world_drag = None
        if len(self.pointers) >= 2:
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
            p = next(iter(self.pointers.values()))
            dx = p["pos"][0] - p["prev"][0]
            dy = p["pos"][1] - p["prev"][1]
            p["prev"] = p["pos"]
            if math.hypot(dx, dy) > 0.6:
                world_drag = self.cam.screen_drag_to_world_xy(dx / max(dt, 0.008) * 0.042, dy / max(dt, 0.008) * 0.042)
            else:
                bproj = self.cam.project_world((self.board.x, self.board.y, self.board.z + 8.0))
                if bproj is not None:
                    ox = p["pos"][0] - bproj[0]
                    oy = p["pos"][1] - bproj[1]
                    if 22.0 < math.hypot(ox, oy) < 280.0:
                        world_drag = self.cam.screen_drag_to_world_xy(ox * 0.14, oy * 0.14)

        self.board.apply_steering_input(dt, push_axis, steer_axis, world_drag, hold_manual=hold_manual)
        self.board.update(dt, self.park, self.audio)

        if self.ghost_rec is not None:
            tr_lbl = self.board.combo_tricks[-1] if self.board.combo_tricks else ""
            self.ghost_rec.record(dt, self.board, tr_lbl)
        self.ghost_t += dt

        if self.active_career_stop is not None and not self.career_goal_awarded:
            stop_spec = TOUR_STOPS[self.active_career_stop]
            if stop_spec["mode"] == "FREE_SKATE":
                won_sc, sc_val = self.career_mgr.check_goal(self.active_career_stop, self.board)
                if won_sc:
                    self.career_goal_awarded = True
                    self.career_mgr.complete_stop(self.active_career_stop, sc_val)
                    self.audio.play_trophy()
                    self.board.banner_text = f"TOUR STOP CLEARED! {stop_spec['reward']} UNLOCKED!"
                    self.board.banner_timer = 3.2
                    self.board.banner_color = (255, 228, 92)

        # Route landed tricks & bails to haptic rumble + B.O.A.R.D. referee
        if self.board.grinding and self._grind_haptic_cd <= 0.0:
            self.gamepad.rumble("grind")
            self._grind_haptic_cd = 0.14
        if self.board.landed_trick_queue:
            self.gamepad.rumble("land")
            while self.board.landed_trick_queue:
                t_lbl = self.board.landed_trick_queue.pop(0)
                if self.game_mode == "BOARD_DUEL" and self.board_mgr:
                    self.board_mgr.on_player_landed_trick(t_lbl, self.audio, self.board, self.net)
        if self.board.bailed_flag:
            self.board.bailed_flag = False
            self.gamepad.rumble("collision", 0.9)
            if self.game_mode == "BOARD_DUEL" and self.board_mgr:
                self.board_mgr.on_player_bailed(self.audio, self.board, self.net)

        self.park.prop_spin_boost = max(0.0, self.park.prop_spin_boost - dt * 0.85)
        self.park.plane_wobble = max(0.0, self.park.plane_wobble - dt * 2.2)

        # Sync pose over IRC when matched online
        if self.net and self.net.matched:
            bal = self.battle_mgr.player_balloons if self.battle_mgr else 3
            sh = self.battle_mgr.player_shield if self.battle_mgr else 0.0
            tb = self.battle_mgr.player_turbo if self.battle_mgr else 0.0
            self.net.send_pose(self.board.x, self.board.y, self.board.z, self.board.yaw + self.board.visual_yaw_off, self.board.pitch, self.board.roll, balloons=bal, shield_t=sh, turbo_t=tb, score=self.board.total_score)

        if self.game_mode in ("SNAKE", "HEAT_COMP"):
            self.heat_time = max(0.0, self.heat_time - dt)
            if self.park.snake_gates:
                self.active_gate_idx = self.active_gate_idx % len(self.park.snake_gates)
                g = self.park.snake_gates[self.active_gate_idx]
                d_gate = math.hypot(self.board.x - g["pos"][0], self.board.y - g["pos"][1])
                if d_gate <= g["r"] + 16.0 and self.board.z >= g.get("min_z", 0.0) - 4.0:
                    self.gates_cleared += 1
                    self.snake_chain += 1
                    if self.game_mode == "SNAKE":
                        self.heat_time = min(99.0, self.heat_time + 3.5)
                    gate_pts = 200 + 50 * min(8, self.snake_chain)
                    self.board._add_trick(f"GATE {g['id'] + 1}: {g['name']}", gate_pts, (56, 238, 255))
                    self.audio.play_gate()
                    vibrate_android(20)
                    self.active_gate_idx = (self.active_gate_idx + 1) % len(self.park.snake_gates)
            if self.heat_time <= 0.0:
                self._finish_heat(won=(self.game_mode == "HEAT_COMP"))
        elif self.game_mode == "CHALLENGE":
            if all(self.board.objectives.values()) and not self._challenge_won:
                self._finish_heat(won=True)
        elif self.game_mode == "ENDLESS_RUN" and self.endless_mgr:
            self.endless_mgr.step(dt, self.board, self.audio, gamepad=self.gamepad)
            if self.endless_mgr.finished:
                self._finish_heat(won=False)
        elif self.game_mode == "MK_BATTLE" and self.battle_mgr:
            self.battle_mgr.step(dt, self.board, self.audio, self.net)
            self.heat_time = self.battle_mgr.time_left
            if self.battle_mgr.finished:
                won = "WIN" in self.battle_mgr.winner_text or "CHAMPION" in self.battle_mgr.winner_text
                self._finish_heat(won=won)
        elif self.game_mode == "BOARD_DUEL" and self.board_mgr:
            self.board_mgr.step(dt, self.board, self.audio, self.net)
            if self.board_mgr.finished:
                self._finish_heat(won="CLEAN SWEEP" in self.board_mgr.winner or "WIN" in self.board_mgr.winner)
        elif self.online_free_rival is not None:
            rv = self.online_free_rival
            rv.x += (rv.tx - rv.x) * min(1.0, dt * 10.0)
            rv.y += (rv.ty - rv.y) * min(1.0, dt * 10.0)
            rv.z += (rv.tz - rv.z) * min(1.0, dt * 10.0)
            rv.yaw = rv.tyaw

        self.cam.update(dt, self.board, self.park)

    def _build_extras(self):
        if self.app_state == "REPLAY" and self.replay_pb is not None and self.replay_pb.frames:
            return None
        if self.app_state != "PLAY":
            return None
        extras = {}
        if self.active_ghost_pb is not None and self.active_ghost_pb.frames:
            extras["ghost_board"] = self.active_ghost_pb.sample_at(self.ghost_t, loop=False)
        if self.game_mode == "MK_BATTLE" and self.battle_mgr:
            extras.update({
                "player_balloons": self.battle_mgr.player_balloons,
                "player_orbit_ammo": self.battle_mgr.player_item_ammo if self.battle_mgr.player_item == "TRIPLE_STONES" else 0,
                "player_shield": self.battle_mgr.player_shield,
                "rivals": self.battle_mgr.rivals,
                "crates": self.battle_mgr.crates,
                "hazards": self.battle_mgr.hazards,
                "projectiles": self.battle_mgr.projectiles,
                "shockwaves": self.battle_mgr.shockwaves,
                "house_ring": self.battle_mgr.house_ring,
            })
        elif self.game_mode == "BOARD_DUEL" and self.board_mgr:
            extras["rivals"] = [self.board_mgr.rival]
        elif self.game_mode == "FREE" and self.online_free_rival is not None:
            extras["rivals"] = [self.online_free_rival]
        return extras or None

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
        self.board.banner_text = "3D R(L)/G(R) ANAGLYPH ON!" if self.stereo_rg else "STANDARD 2D VIEW"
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

    def _render_world_to_canvas(self, show_gates=False, finger_points=None, scale_to_canvas=True):
        target_surf = self.world_surf if self.world_surf is not None else self.canvas
        fp = None if self.world_surf is not None else finger_points
        extras = self._build_extras()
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
                extras=extras,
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
                extras=extras,
            )
        if self.world_surf is not None and scale_to_canvas:
            pygame.transform.scale(self.world_surf, (self.canvas_w, self.canvas_h), self.canvas)

    def _draw_menu_ui(self, target):
        c = self._ui_c
        cx = self.canvas_w // 2
        ui_w = min(self.canvas_w, 960)
        header_rect = pygame.Rect(cx - (ui_w - 96) // 2, 18, ui_w - 96, 214)
        draw_neon_2027_header(target, self, header_rect)

        # Clear Section Headers so Menu groups read at a glance
        pk_hdr = self.font_xs.render("1. PICK SKATEPARK  (KEYS 1-6  •  Q / E  •  LB / RB)", True, c((138, 244, 255)))
        target.blit(pk_hdr, pk_hdr.get_rect(center=(cx, 248)))

        tab_colors = (
            (214, 66, 56, 235),
            (208, 128, 42, 235),
            (32, 168, 194, 235),
            (226, 68, 152, 235),
            (142, 58, 212, 235),
            (58, 182, 132, 235),
        )
        for lidx, rect in self.level_tabs:
            lvl = self.levels[lidx]
            selected = lidx == self.level_idx
            focused = self.menu_focus == ("TAB", lidx)
            hov = (not IS_MOBILE) and rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
            col = tab_colors[lidx % len(tab_colors)] if selected else (44, 52, 78, 200)
            draw_glass_rect(target, rect, c(col), border_radius=16, is_hovered=(selected or focused or hov))
            if selected:
                pygame.draw.rect(target, c((255, 224, 96)), rect, 3, border_radius=16)
            elif focused:
                pygame.draw.rect(target, c((72, 236, 255)), rect, 2, border_radius=16)
            lbl_t = f"> {lvl.SHORT_NAME} <" if selected else lvl.SHORT_NAME
            draw_outlined_text(target, self.font_xs, lbl_t, c((255, 255, 255)), c((14, 12, 20)), center=rect.center, offset=2)

        sn_best = self.high_scores.get(self._score_key("SNAKE"), 0)
        end_best = load_endless_best(self._app_dir())
        pad_hint = self.gamepad.device_summary() if self.gamepad else "Ready"
        tr_cnt = self.career_mgr.total_trophies()
        sub_s = self.font_xs.render(
            f"Park: {self.park.TITLE}  •  Snake: {sn_best:,}  •  Tour: {tr_cnt}/{len(TOUR_STOPS)}  •  Endless: {end_best['best_dist_m']}m  •  Pad: {pad_hint}",
            True,
            c((255, 228, 136)),
        )
        target.blit(sub_s, sub_s.get_rect(center=(cx, 386)))

        # Crisp section separators between Quick Start, Solo, Versus & Creator rows
        for sy_t, sy_lbl in (
            (418, "QUICK START & CAREER TOUR"),
            (528, "SOLO MODES"),
            (628, "VERSUS & ONLINE IRC"),
            (728, "CUSTOMIZE, BUILD & REPLAY"),
        ):
            sl = self.font_xs.render(sy_lbl, True, c((190, 212, 236)))
            target.blit(sl, sl.get_rect(center=(cx, sy_t)))

        for bidx, (bid, label, col, rect) in enumerate(self.menu_buttons):
            hov = (not IS_MOBILE) and rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
            focused = self.menu_focus == ("BTN", bidx)
            txt = label
            bcol = col
            if bid == "CAREER":
                txt = f"TOUR ({self.career_mgr.total_trophies()}/{len(TOUR_STOPS)})"
            elif bid == "CAM":
                txt = f"CAM: {self.cam.mode}"
            elif bid == "MUSIC_MUTE":
                txt = "BGM: OFF" if self.audio.music_muted else "BGM: ON"
                bcol = (152, 58, 72) if self.audio.music_muted else (44, 142, 168)
            elif bid == "MUTE":
                txt = f"SFX: {'OFF' if self.audio.muted else 'ON'}"
            elif bid == "STEREO":
                txt = f"3D R/G: {int(round(self.stereo_strength * 100))}%" if self.stereo_rg else "3D R/G: OFF"
                bcol = (205, 138, 32) if self.stereo_rg else (64, 76, 102)
            elif bid == "FULL":
                txt = "FULL: ON" if self.is_fullscreen else "FULL: OFF"
                bcol = (56, 152, 112) if self.is_fullscreen else (64, 76, 102)
            draw_glass_rect(target, rect, c(bcol), border_radius=18, is_hovered=(hov or focused or (bid == "STEREO" and self.stereo_rg)))
            if focused:
                pygame.draw.rect(target, c((72, 236, 255)), rect, 3, border_radius=18)
            f = self.font_md if bid == "SNAKE" else (self.font_sm if bid not in ("LORE", "CAM", "MUSIC_MUTE", "MUTE", "STEREO", "FULL") else self.font_xs)
            draw_outlined_text(target, f, txt, c((255, 255, 255)), c((16, 16, 26)), center=rect.center, offset=2)

        tag_lbl = ULTRA_BUILD_TAG if (self.ultra_edition or self.stereo_rg) else GAME_BUILD_TAG
        foot_txt = f"{tag_lbl} • 1-6: Park • N/Z: Nollie/Darkslide • F11: Full • B: Music • V: 3D"
        foot = self.font_xs.render(foot_txt, True, c((212, 224, 244)))
        target.blit(foot, foot.get_rect(center=(cx, self.canvas_h - 36)))

    def _draw_play_hud_top(self, target):
        c = self._ui_c
        cx = self.canvas_w // 2
        card = pygame.Rect(22, 22, 396, 152)
        draw_glass_rect(target, card, c((18, 20, 34, 210)), border_radius=18, dark_mode=True)
        pygame.draw.rect(target, c((72, 236, 255)), card, 1, border_radius=18)

        draw_outlined_text(target, self.font_lg, f"{self.board.total_score:,}", c((255, 232, 108)), c((12, 14, 24)), topleft=(40, 32), offset=2)
        kmh = int(math.hypot(self.board.vx, self.board.vy) * 0.14)
        spd_s = self.font_xs.render(f"{kmh} KM/H", True, c((138, 244, 255)))
        target.blit(spd_s, spd_s.get_rect(midright=(398, 46)))
        if self.board.lefty_stance:
            draw_outlined_text(target, self.font_xs, "LEFTY 1.5x", c((255, 198, 68)), c((12, 16, 24)), midright=(398, 70), offset=1)

        if self.game_mode in ("SNAKE", "HEAT_COMP"):
            tcol = (255, 92, 92) if self.heat_time < 15.0 else (78, 232, 255)
            prefix = f"H{self.heat_mgr.heat_idx + 1}/3 " if self.heat_mgr else ""
            sub = f"{prefix}TIME {self.heat_time:04.1f}s   GATES {self.gates_cleared}"
            target.blit(self.font_sm.render(sub, True, c(tcol)), (40, 92))
            gname = self.park.snake_gates[self.active_gate_idx]["name"]
            target.blit(self.font_xs.render(f"Next: {gname}", True, c((220, 230, 242))), (40, 128))
        elif self.game_mode == "ENDLESS_RUN" and self.endless_mgr:
            hearts = " ".join("<3" for _ in range(self.endless_mgr.hearts)) or "0"
            target.blit(self.font_sm.render(f"DIST {int(self.endless_mgr.distance_m)}m   |   {hearts}", True, c((255, 118, 198))), (40, 92))
            target.blit(self.font_xs.render(f"Best Dist: {self.endless_mgr.best['best_dist_m']}m  |  Best Pts: {self.endless_mgr.best['best_score']:,}", True, c((180, 236, 248))), (40, 128))
        elif self.game_mode == "MK_BATTLE" and self.battle_mgr:
            bm = self.battle_mgr
            rot_spin = bm.item_roulette_t > 0.0
            shown_item = bm.player_item
            if rot_spin:
                ik = list(ITEM_LABELS.keys())
                shown_item = ik[int(self.t_sec * 18) % len(ik)]
            item_lbl = ITEM_LABELS.get(shown_item, "NO ITEM (HIT ? CRATE)")
            icol = ITEM_COLORS.get(shown_item, (180, 195, 220))
            t_col = (255, 92, 118) if (bm.overtime or bm.time_left < 15.0) else (255, 224, 96)
            ot_tag = "  OT!" if bm.overtime else ""
            target.blit(self.font_sm.render(f"ROCKS: {bm.player_balloons}   TIME: {bm.time_left:04.1f}s{ot_tag}", True, c(t_col)), (40, 92))
            fx_parts = []
            if bm.player_shield > 0.0:
                fx_parts.append(f"SHIELD {bm.player_shield:.1f}s")
            if bm.player_turbo > 0.0:
                fx_parts.append(f"TURBO {bm.player_turbo:.1f}s")
            sub_b = " | ".join(fx_parts) if fx_parts else ("ROLLING..." if rot_spin else "[G/X] Fire Item  •  [B] Brake")
            target.blit(self.font_xs.render(sub_b, True, c((138, 244, 255) if fx_parts else (196, 212, 232))), (40, 128))

            # Kart Item Roulette HUD Slot (top-left below score card)
            slot_card = pygame.Rect(22, 182, 396, 66)
            draw_glass_rect(target, slot_card, c((22, 26, 44, 220)), border_radius=16, dark_mode=True)
            border_c = icol if shown_item else (72, 236, 255)
            pygame.draw.rect(target, c(border_c), slot_card, 2, border_radius=16)
            badge = pygame.Rect(32, 192, 46, 46)
            pygame.draw.rect(target, c(icol if shown_item else (52, 62, 86)), badge, border_radius=12)
            ammo_s = f"x{bm.player_item_ammo}" if (not rot_spin and bm.player_item_ammo > 1) else ("?" if (rot_spin or not shown_item) else "!")
            draw_outlined_text(target, self.font_sm, ammo_s, c((255, 255, 255)), c((16, 16, 26)), center=badge.center, offset=1)
            slot_hdr = "ITEM ROULETTE" if rot_spin else "ARMED ITEM [G / X]"
            target.blit(self.font_xs.render(slot_hdr, True, c((180, 206, 232))), (88, 190))
            lbl_short = item_lbl if len(item_lbl) <= 24 else item_lbl[:22] + ".."
            target.blit(self.font_sm.render(lbl_short, True, c(icol)), (88, 212))

            # Mini Arena Radar (top-right below HUD buttons)
            rx, ry, rw, rh = self.canvas_w - 196, 190, 172, 172
            radar_r = pygame.Rect(rx, ry, rw, rh)
            draw_glass_rect(target, radar_r, c((14, 20, 34, 218)), border_radius=16, dark_mode=True)
            pygame.draw.rect(target, c((72, 236, 255)), radar_r, 1, border_radius=16)
            rcx, rcy = radar_r.centerx, radar_r.centery + 8
            pts_x = [self.board.x] + [cr["x"] for cr in bm.crates] + [rv.x for rv in bm.rivals]
            pts_y = [self.board.y] + [cr["y"] for cr in bm.crates] + [rv.y for rv in bm.rivals]
            span = max(820.0, max([abs(v) for v in pts_x] + [abs(v) for v in pts_y]) * 1.12)
            rad_sc = (rw * 0.40) / span
            pygame.draw.line(target, c((42, 62, 86)), (rx + 10, rcy), (rx + rw - 10, rcy), 1)
            pygame.draw.line(target, c((42, 62, 86)), (rcx, ry + 26), (rcx, ry + rh - 10), 1)
            if bm.house_ring:
                hx = int(rcx + bm.house_ring["x"] * rad_sc)
                hy = int(rcy + bm.house_ring["y"] * rad_sc)
                hr = max(6, int(bm.house_ring.get("r", 76.0) * rad_sc))
                pygame.draw.circle(target, c((255, 86, 188)), (hx, hy), hr, 1)
            for cr in bm.crates:
                if not cr.get("active", True):
                    continue
                kx = int(rcx + cr["x"] * rad_sc)
                ky = int(rcy + cr["y"] * rad_sc)
                pygame.draw.rect(target, c((255, 224, 68)), (kx - 3, ky - 3, 6, 6))
            for pr in bm.projectiles:
                px_r = int(rcx + pr["x"] * rad_sc)
                py_r = int(rcy + pr["y"] * rad_sc)
                pygame.draw.circle(target, c(pr.get("color", (255, 130, 50))), (px_r, py_r), 3)
            for rv in bm.rivals:
                if rv.balloons <= 0:
                    continue
                vx_r = int(rcx + rv.x * rad_sc)
                vy_r = int(rcy + rv.y * rad_sc)
                pygame.draw.circle(target, c((255, 76, 136)), (vx_r, vy_r), 5)
                pygame.draw.circle(target, c((255, 255, 255)), (vx_r, vy_r), 5, 1)
            px_d = int(rcx + self.board.x * rad_sc)
            py_d = int(rcy + self.board.y * rad_sc)
            dx_h = math.cos(self.board.yaw) * 8.0
            dy_h = math.sin(self.board.yaw) * 8.0
            tri = [
                (int(px_d + dx_h), int(py_d + dy_h)),
                (int(px_d - dy_h * 0.65 - dx_h * 0.5), int(py_d + dx_h * 0.65 - dy_h * 0.5)),
                (int(px_d + dy_h * 0.65 - dx_h * 0.5), int(py_d - dx_h * 0.65 - dy_h * 0.5)),
            ]
            pygame.draw.polygon(target, c((72, 244, 255)), tri)
            if bm.player_shield > 0.0:
                pygame.draw.circle(target, c((255, 218, 72)), (px_d, py_d), 9, 1)
            target.blit(self.font_xs.render("RADAR", True, c((160, 224, 255))), (rx + 12, ry + 6))
            if bm.overtime:
                draw_outlined_text(target, self.font_sm, "FINAL HAMMER OVERTIME!", c((255, 96, 142)), c((14, 16, 26)), center=(cx, 158), offset=2)
        elif self.game_mode == "BOARD_DUEL" and self.board_mgr:
            bm = self.board_mgr
            p_str = bm.LETTERS[:bm.player_letters].ljust(5, "_")
            o_str = bm.LETTERS[:bm.opp_letters].ljust(5, "_")
            target.blit(self.font_sm.render(f"YOU [{p_str}] vs [{o_str}]", True, c((255, 224, 96))), (40, 92))
            act = "SET ANY TRICK" if bm.phase == "SET" else f"LAND {bm.target_trick}"
            target.blit(self.font_xs.render(f"{act} ({bm.turn_timer:.1f}s)", True, c((138, 248, 255))), (40, 128))
        elif self.game_mode == "CHALLENGE":
            specs = self.park.OBJECTIVES_SPEC
            done_n = sum(1 for v in self.board.objectives.values() if v)
            target.blit(self.font_sm.render(f"LINE GOALS: {done_n} / {len(specs)}", True, c((130, 255, 175))), (40, 92))
            chk_card = pygame.Rect(22, 182, 405, 172)
            draw_glass_rect(target, chk_card, c((18, 24, 36, 175)), border_radius=16, dark_mode=True)
            yy = 194
            for key, label in specs:
                ok = self.board.objectives.get(key, False)
                mark = "[OK]" if ok else "[  ]"
                col = (120, 255, 165) if ok else (210, 218, 232)
                target.blit(self.font_xs.render(f"{mark} {label}", True, c(col)), (36, yy))
                yy += 31
        else:
            opp_t = f"  •  IRC: {self.online_free_rival.name}" if self.online_free_rival else ""
            target.blit(self.font_sm.render(f"FREE SKATE  |  BEST: {self.board.best_combo}{opp_t}", True, c((145, 255, 195))), (40, 92))
            target.blit(self.font_xs.render(self.park.TITLE, True, c((205, 214, 228))), (40, 128))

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
            elif bid == "MUSIC_MUTE":
                label = "BGM:OFF" if self.audio.music_muted else "BGM:ON"
                col = (158, 64, 74, 210) if self.audio.music_muted else (44, 142, 168, 210)
            elif bid == "MUTE":
                label = "SFX:OFF" if self.audio.muted else "SFX:ON"
                col = (168, 64, 64, 210) if self.audio.muted else (48, 138, 98, 210)
            draw_glass_rect(target, rect, c(col), border_radius=14, is_hovered=(hov or (bid == "STEREO" and self.stereo_rg)))
            draw_outlined_text(target, self.font_xs, label, c((255, 255, 255)), c((16, 20, 28)), center=rect.center, offset=1)
            if bid == "STEREO" and self.stereo_rg:
                pygame.draw.circle(target, (255, 0, 0), (rect.left + 16, rect.centery), 6)
                pygame.draw.circle(target, (0, 255, 0), (rect.right - 16, rect.centery), 6)

        banner_y = 268 if self.game_mode != "CHALLENGE" else 376
        banner_cx = (self.canvas_w - 208) // 2 if self.game_mode == "MK_BATTLE" else cx
        banner_max_w = (self.canvas_w - 240) if self.game_mode == "MK_BATTLE" else (self.canvas_w - 48)
        b_str = ""
        b_col = (255, 232, 110)
        if self.board.combo_score > 0:
            chain_txt = " + ".join(self.board.combo_tricks[-2:])
            if len(self.board.combo_tricks) > 2:
                chain_txt = f"... + {chain_txt}"
            b_str = f"{chain_txt}   |   {self.board.combo_score} x {self.board.combo_mult}"
        elif self.board.banner_timer > 0.0:
            b_str = self.board.banner_text
            b_col = self.board.banner_color
        if b_str:
            if self.font_md.size(b_str)[0] <= banner_max_w:
                bf = self.font_md
            elif self.font_sm.size(b_str)[0] <= banner_max_w:
                bf = self.font_sm
            else:
                bf = self.font_xs
                while len(b_str) > 24 and bf.size(b_str)[0] > banner_max_w:
                    b_str = b_str[:-4] + "..."
            draw_outlined_text(target, bf, b_str, c(b_col), c((14, 18, 26)), center=(banner_cx, banner_y), offset=2)

    def _draw_play_hud_bot(self, target, y_off=0):
        c = self._ui_c
        cx = self.canvas_w // 2
        if self.board.charging_pop:
            pct = clamp((self.board.pop_charge - 0.65) / 0.65, 0.0, 1.0)
            bx, by, bw, bh = cx - 90, self.canvas_h - 175 - y_off, 180, 16
            pygame.draw.rect(target, c((20, 24, 34)), (bx, by, bw, bh), border_radius=8)
            pygame.draw.rect(target, c((255, 215, 78)), (bx + 2, by + 2, int((bw - 4) * pct), bh - 4), border_radius=6)

        if self.game_mode == "MK_BATTLE" and self.battle_mgr and self.battle_mgr.player_item:
            r = self.use_item_btn_rect.move(0, -y_off) if y_off else self.use_item_btn_rect
            icol = ITEM_COLORS.get(self.battle_mgr.player_item, (255, 68, 152))
            draw_glass_rect(target, r, c(icol), border_radius=22, is_hovered=True)
            lbl = ITEM_LABELS.get(self.battle_mgr.player_item, "ITEM").split()[0]
            draw_outlined_text(target, self.font_sm, f"USE {lbl}", c((255, 255, 255)), c((16, 18, 24)), center=r.center, offset=2)

        if self.show_touch_pads:
            for pad_id, label, col, rect in self.touch_pads:
                r = rect.move(0, -y_off) if y_off else rect
                active = pad_id in self.pad_holds.values()
                draw_glass_rect(target, r, c(col), border_radius=24, is_hovered=active)
                draw_outlined_text(target, self.font_sm, label, c((255, 255, 255)), c((16, 18, 24)), center=r.center, offset=2)

    def _draw_overlay_modal_ui(self, target, title, title_col, stats_lines, buttons):
        c = self._ui_c
        cx, cy = self.canvas_w // 2, self.canvas_h // 2
        ui_w = min(self.canvas_w, 960)
        box_w = ui_w - 184
        box_h = 840 if len(buttons) >= 5 else 790
        box = pygame.Rect(cx - box_w // 2, cy - box_h // 2, box_w, box_h)
        draw_glass_rect(target, box, c((20, 20, 38, 236)), border_radius=28, dark_mode=True)
        pygame.draw.rect(target, c((255, 68, 178)), box.inflate(-4, -4), 2, border_radius=26)
        draw_outlined_text(target, self.font_title, title, c(title_col), c((12, 16, 24)), center=(cx, cy - 300), offset=3)

        yy = cy - 222
        for txt, col in stats_lines:
            s = self.font_md.render(txt, True, c(col))
            target.blit(s, s.get_rect(center=(cx, yy)))
            yy += 50

        for bid, label, col, rect in buttons:
            hov = (not IS_MOBILE) and rect.collidepoint(self.mouse_pos.x, self.mouse_pos.y)
            if bid == "CAM":
                txt = f"CAM: {self.cam.mode}"
                bcol = col
            elif bid == "MUSIC_MUTE":
                txt = "MUSIC: OFF (SFX ON)" if self.audio.music_muted else "MUSIC: ON"
                bcol = (158, 64, 74) if self.audio.music_muted else (44, 142, 168)
            elif bid == "FULL":
                txt = "FULLSCREEN: ON (F11)" if self.is_fullscreen else "FULLSCREEN: OFF (F11)"
                bcol = (56, 152, 112) if self.is_fullscreen else col
            else:
                txt = label
                bcol = col
            draw_glass_rect(target, rect, c(bcol), border_radius=20, is_hovered=hov)
            draw_outlined_text(target, self.font_md, txt, c((255, 255, 255)), c((14, 18, 24)), center=rect.center, offset=2)

    def _heat_over_stats(self):
        done_n = sum(1 for v in self.board.objectives.values() if v)
        total_goals = len(self.park.OBJECTIVES_SPEC)
        title = "LINE CLEARED!" if self._challenge_won else "SESSION COMPLETE!"
        tcol = (115, 255, 175) if self._challenge_won else (78, 232, 255)
        extra = f"Snake Gates: {self.gates_cleared}   |   Goals: {done_n}/{total_goals}"
        if self.game_mode == "ENDLESS_RUN" and self.endless_mgr:
            title = "WIPEOUT ON BOOZE BLVD!"
            tcol = (255, 96, 178)
            extra = f"Distance: {int(self.endless_mgr.distance_m)}m   |   Record: {self.endless_mgr.best['best_dist_m']}m"
        elif self.game_mode == "MK_BATTLE" and self.battle_mgr:
            title = "ROCK BATTLE!"
            tcol = (120, 255, 175) if self._challenge_won else (255, 128, 178)
            extra = self.battle_mgr.winner_text[:44]
        elif self.game_mode == "BOARD_DUEL" and self.board_mgr:
            title = "B.O.A.R.D. MATCH!"
            tcol = (120, 255, 175) if self._challenge_won else (255, 128, 178)
            extra = self.board_mgr.winner[:44]

        best = self.high_scores.get(self._score_key(self.game_mode), 0)
        mode_lbl = "ROCK BATTLE" if self.game_mode == "MK_BATTLE" else self.game_mode
        stats = [
            (self.park.TITLE, (140, 215, 255)),
            (f"Final Score: {self.board.total_score:,}", (255, 232, 108)),
            (f"Best Combo: {self.board.best_combo:,}", (225, 234, 246)),
            (extra, (185, 215, 240)),
            (f"Park Best ({mode_lbl}): {best:,}", (145, 255, 195)),
        ]
        return title, tcol, stats

    def _draw_active_modal_ui(self, target):
        if self.app_state == "MENU":
            self._draw_menu_ui(target)
        elif self.app_state == "CAREER":
            draw_career_screen(target, self)
        elif self.app_state == "PARK_BUILDER":
            draw_park_builder_screen(target, self)
        elif self.app_state == "REPLAY":
            draw_replay_screen(target, self)
        elif self.app_state == "DESIGNER":
            draw_designer_screen(target, self)
        elif self.app_state == "LORE":
            draw_lore_screen(target, self)
        elif self.app_state == "HEAT_WAIT":
            draw_heat_wait_screen(target, self)
        elif self.app_state in ("ONLINE_MENU", "ROOM_PROMPT", "SERVER_BROWSER", "NET_CONNECTING", "LOBBY_CHAT"):
            draw_online_screens(target, self)
        elif self.app_state == "PAUSED":
            stats = [
                (self.park.TITLE, (140, 215, 255)),
                (f"Score: {self.board.total_score:,}   |   Best Combo: {self.board.best_combo:,}", (225, 232, 244)),
            ]
            self._draw_overlay_modal_ui(target, "PAUSED", (255, 224, 96), stats, self.pause_buttons)
        elif self.app_state == "HEAT_OVER":
            title, tcol, stats = self._heat_over_stats()
            self._draw_overlay_modal_ui(target, title, tcol, stats, self.over_buttons)

    def _step_replay(self, dt):
        if self.replay_pb is not None and self.replay_pb.frames:
            if not self.replay_paused:
                self.replay_t += dt * self.replay_speed
            sample = self.replay_pb.sample_at(self.replay_t, loop=True)
            self.board.x, self.board.y, self.board.z = sample.x, sample.y, sample.z
            self.board.yaw, self.board.pitch, self.board.roll = sample.yaw, sample.pitch, sample.roll
            self.board.visual_yaw_off = 0.0
            self.board.set_custom_config(sample.custom)
            self.cam.update(dt, self.board, self.park)
        else:
            self._set_menu_cam_pose()

    def _render_gpu_layers(self):
        ww, wh = max(1, self.screen.get_size()[0]), max(1, self.screen.get_size()[1])
        if self.app_state == "MENU":
            self._world_freeze_key = None
            self._set_menu_cam_pose()
            self._render_world_to_canvas(show_gates=False, finger_points=None, scale_to_canvas=False)
            self._sdl_tex.update(self.world_surf)
        elif self.app_state == "REPLAY":
            self._world_freeze_key = None
            self._render_world_to_canvas(show_gates=False, finger_points=None, scale_to_canvas=False)
            self._sdl_tex.update(self.world_surf)
        elif self.app_state == "PLAY":
            self._world_freeze_key = None
            self._render_world_to_canvas(show_gates=(self.game_mode in ("SNAKE", "HEAT_COMP")), finger_points=None, scale_to_canvas=False)
            self._sdl_tex.update(self.world_surf)
        else:
            f_key = (self.app_state, self.park.LEVEL_ID, self.game_mode, int(self.board.x), int(self.board.y), int(self.board.z), self.cam.mode, self.stereo_rg, self.stereo_strength)
            if f_key != self._world_freeze_key:
                self._render_world_to_canvas(show_gates=(self.game_mode in ("SNAKE", "HEAT_COMP")), finger_points=None, scale_to_canvas=False)
                self._sdl_tex.update(self.world_surf)
                self._world_freeze_key = f_key

        self._sdl_ren.clear()
        self._sdl_tex.draw(dstrect=(0, 0, ww, wh))

        if self.app_state != "PLAY":
            dim_rgba = (12, 14, 26, 20 if self.app_state == "REPLAY" else 165)
            st_key = (self.stereo_rg, self.stereo_strength, self.ultra_edition, self.is_fullscreen, self.canvas_w, self.canvas_h)
            if self.app_state in ("MENU", "DESIGNER", "NET_CONNECTING", "ROOM_PROMPT", "REPLAY", "LOBBY_CHAT"):
                modal_key = (
                    self.app_state,
                    int(self.t_sec * 15),
                    self.level_idx,
                    self.designer_focus_row,
                    self.menu_focus,
                    self.irc_room_input,
                    self.irc_chat_input,
                    len(self.irc_lobby_messages),
                    len(self.irc_lobby_names),
                    self.replay_paused,
                    self.replay_speed,
                    st_key,
                )
            elif self.app_state in ("CAREER", "PARK_BUILDER"):
                modal_key = (
                    self.app_state,
                    self.career_mgr.selected_idx,
                    self.career_mgr.total_trophies(),
                    len(self.builder_park_data.get("pieces", [])),
                    self.builder_brush,
                    self.builder_cursor,
                    self.builder_status,
                    st_key,
                )
            else:
                modal_key = (self.app_state, self.level_idx, self.lore_tab, self.online_match_type, len(self.irc_browser_rooms), self.board.total_score, self.cam.mode, self.audio.muted, self.audio.music_muted, st_key)

            self._sdl_ren.draw_blend_mode = 1
            self._sdl_ren.draw_color = dim_rgba
            self._sdl_ren.fill_rect((0, 0, ww, wh))
            if modal_key != self._sdl_modal_key:
                self.ui_canvas.fill((0, 0, 0, 0))
                self._draw_active_modal_ui(self.ui_canvas)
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
                int(self.heat_time * 10),
                self.gates_cleared,
                self.active_gate_idx,
                int(self.endless_mgr.distance_m) if self.endless_mgr else 0,
                self.endless_mgr.hearts if self.endless_mgr else 0,
                self.battle_mgr.player_balloons if self.battle_mgr else 0,
                self.battle_mgr.player_item if self.battle_mgr else "",
                self.battle_mgr.player_item_ammo if self.battle_mgr else 0,
                self.battle_mgr.overtime if self.battle_mgr else False,
                int(self.t_sec * 12) if self.game_mode == "MK_BATTLE" else 0,
                self.is_fullscreen,
                (self.canvas_w, self.canvas_h),
                self.board_mgr.status_banner() if self.board_mgr else "",
                tuple(self.board.objectives.values()) if self.game_mode == "CHALLENGE" else (),
                self.cam.mode,
                self.show_touch_pads,
                self.audio.muted,
                self.audio.music_muted,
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

            has_item = bool(self.game_mode == "MK_BATTLE" and self.battle_mgr and self.battle_mgr.player_item)
            if self.show_touch_pads or self.board.charging_pop or has_item:
                bot_key = (self.canvas_h, self.show_touch_pads, self.stereo_rg, has_item, self.battle_mgr.player_item if self.battle_mgr else "", tuple(sorted(self.pad_holds.values())), bool(self.board.charging_pop), int((self.board.pop_charge - 0.65) * 40) if self.board.charging_pop else 0)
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
            self._set_menu_cam_pose()
            self._render_world_to_canvas(show_gates=False)
            self._blit_dim((12, 14, 26, 158))
            self._draw_active_modal_ui(self.canvas)
        elif self.app_state == "PLAY":
            finger_pts = [p["pos"] for p in self.pointers.values()]
            self._render_world_to_canvas(show_gates=(self.game_mode in ("SNAKE", "HEAT_COMP")), finger_points=finger_pts)
            self._draw_play_hud_top(self.canvas)
            self._draw_play_hud_bot(self.canvas, 0)
        elif self.app_state == "REPLAY":
            self._render_world_to_canvas(show_gates=False, finger_points=None)
            self._draw_active_modal_ui(self.canvas)
        else:
            self._render_world_to_canvas(show_gates=(self.game_mode in ("SNAKE", "HEAT_COMP")), finger_points=None)
            self._blit_dim((10, 12, 24, 188))
            self._draw_active_modal_ui(self.canvas)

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
            self.audio.update_music(self.app_state in ("MENU", "PLAY", "DESIGNER", "LORE", "CAREER", "PARK_BUILDER", "REPLAY", "ONLINE_MENU", "ROOM_PROMPT", "SERVER_BROWSER", "NET_CONNECTING", "HEAT_WAIT", "LOBBY_CHAT"))
            self._poll_irc_events()
            self._process_events()
            if self.app_state == "PLAY":
                self._step_play(dt)
            elif self.app_state == "REPLAY":
                self._step_replay(dt)

            self._render_frame()
            await asyncio.sleep(0)

        if self.net:
            self.net.close()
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
