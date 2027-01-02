"""Procedural fingerboarding foley and Pygbag-compatible audio engine.

Follows WinCurl 3's hybrid audio design:
- Loads prebuilt `.ogg` assets synchronously on desktop and Emscripten/Pygbag.
- Falls back to pure-Python WAV synthesis into `io.BytesIO` on desktop when `.ogg` files are absent.
"""

import io
import json
import math
import os
import random
import struct
import sys

import pygame

from ui_helpers import IS_ANDROID, IS_WEB

if not IS_WEB:
    import threading


SAMPLE_RATE = 22050  # Fast synthesis & small crisp OGGs for web/mobile


def _pack_mono_to_stereo_wav_bytes(samples, sample_rate=SAMPLE_RATE):
    """Encode float samples in [-1.0, 1.0] into stereo 16-bit PCM WAV bytes."""
    buf = bytearray(len(samples) * 4)
    idx = 0
    for s in samples:
        v = int(max(-1.0, min(1.0, s)) * 32767.0)
        struct.pack_into("<hh", buf, idx, v, v)
        idx += 4

    data_size = len(buf)
    header = (
        b"RIFF"
        + struct.pack("<I", 36 + data_size)
        + b"WAVEfmt "
        + struct.pack("<IHHIIHH", 16, 1, 2, sample_rate, sample_rate * 4, 4, 16)
        + b"data"
        + struct.pack("<I", data_size)
    )
    return header + bytes(buf)


TRACK_BY_LEVEL = {
    "menu": "theme_menu",
    "snaking_hangers": "theme_snaking_hangers",
    "shed_bar": "theme_shed_bar",
    "glass_escalator": "theme_glass_escalator",
    "beach_sandbox": "theme_beach_sandbox",
    "indoor_lounge": "theme_indoor_lounge",
    "custom_park": "theme_turbo",
    "endless_downhill": "theme_turbo",
}


def _audio_prefs_path():
    if IS_WEB:
        return None
    if IS_ANDROID:
        cfg_dir = os.environ.get("ANDROID_PRIVATE", os.path.dirname(os.path.abspath(__file__)))
    else:
        cfg_dir = os.path.join(os.path.expanduser("~"), ".config", "plastic_board_got_fingered")
    return os.path.join(cfg_dir, "audio_prefs.json")


class FingerboardAudioEngine:
    """Manages continuous roll/grind loops, trick impacts, and per-stage chiptune music."""

    def __init__(self, asset_dir=None):
        self.asset_dir = asset_dir or os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
        self.muted = False
        self.music_muted = self._load_music_muted_pref()
        self.master_volume = 0.85
        self.sfx_on = False

        class DummyChannel:
            def play(self, *args, **kwargs):
                pass

            def set_volume(self, *args, **kwargs):
                pass

            def stop(self):
                pass

            def get_busy(self):
                return False

        self.ch_roll = DummyChannel()
        self.ch_grind = DummyChannel()
        self.ch_sfx = DummyChannel()
        self.ch_ui = DummyChannel()
        self.ch_music = DummyChannel()

        try:
            if not pygame.mixer.get_init():
                buf_size = 2048 if (IS_ANDROID or IS_WEB) else 1024
                pygame.mixer.pre_init(SAMPLE_RATE, -16, 2, buf_size)
                pygame.mixer.init()
            pygame.mixer.set_num_channels(12)
            self.ch_roll = pygame.mixer.Channel(0)
            self.ch_grind = pygame.mixer.Channel(1)
            self.ch_sfx = pygame.mixer.Channel(2)
            self.ch_ui = pygame.mixer.Channel(3)
            self.ch_music = pygame.mixer.Channel(4)
            self.sfx_on = True
        except Exception as exc:
            print("Audio init failed:", exc)

        self.snd_roll = None
        self.snd_grind = None
        self.snd_pop = None
        self.snd_land = None
        self.snd_slat = None
        self.snd_hanger = None
        self.snd_canister = None
        self.snd_lego_prop = None
        self.snd_bail = None
        self.snd_gate = None
        self.snd_trick = None
        self.snd_hover = None
        self.snd_click = None
        self.snd_cork = None
        self.snd_glass = None
        self.snd_rock_hit = None
        self.snd_revert = None
        self.snd_trophy = None
        self.snd_music = None
        self.snd_theme_menu = None
        self.snd_theme_snaking_hangers = None
        self.snd_theme_shed_bar = None
        self.snd_theme_glass_escalator = None
        self.snd_theme_beach_sandbox = None
        self.snd_theme_indoor_lounge = None
        self.snd_theme_turbo = None

        self._music_playing = False
        self._music_vibe_vol = 0.30
        self._current_track_key = "theme_menu"
        self._load_or_synthesize()

    @classmethod
    def synth_specs(cls):
        """Return mapping of sound attribute name -> synthesis function."""
        return {
            "snd_roll": cls._synth_roll,
            "snd_grind": cls._synth_grind,
            "snd_pop": cls._synth_pop,
            "snd_land": cls._synth_land,
            "snd_slat": cls._synth_slat,
            "snd_hanger": cls._synth_hanger,
            "snd_canister": cls._synth_canister,
            "snd_lego_prop": cls._synth_lego_prop,
            "snd_bail": cls._synth_bail,
            "snd_gate": cls._synth_gate,
            "snd_trick": cls._synth_trick,
            "snd_hover": cls._synth_hover,
            "snd_click": cls._synth_click,
            "snd_cork": cls._synth_cork,
            "snd_glass": cls._synth_glass,
            "snd_rock_hit": cls._synth_rock_hit,
            "snd_revert": cls._synth_revert,
            "snd_trophy": cls._synth_trophy,
            "theme": cls._synth_theme,
            "theme_menu": cls._synth_theme_menu,
            "theme_snaking_hangers": cls._synth_theme_snaking_hangers,
            "theme_shed_bar": cls._synth_theme_shed_bar,
            "theme_glass_escalator": cls._synth_theme_glass_escalator,
            "theme_beach_sandbox": cls._synth_theme_beach_sandbox,
            "theme_indoor_lounge": cls._synth_theme_indoor_lounge,
            "theme_turbo": cls._synth_theme_turbo,
        }

    @staticmethod
    def _attr_for_key(key):
        if key == "theme":
            return "snd_music"
        if key.startswith("theme_"):
            return f"snd_{key}"
        return key

    def _load_or_synthesize(self):
        pending = []
        specs = self.synth_specs()

        for key, synth_fn in specs.items():
            attr = self._attr_for_key(key)
            loaded = False
            names = (f"{key}-pygbag.ogg", f"{key}.ogg", f"{key}.wav") if IS_WEB else (f"{key}.ogg", f"{key}.wav")
            for fname in names:
                path = os.path.join(self.asset_dir, fname)
                if os.path.exists(path):
                    try:
                        snd = pygame.mixer.Sound(path)
                        setattr(self, attr, snd)
                        loaded = True
                        break
                    except Exception:
                        pass
            if not loaded:
                pending.append((attr, synth_fn))

        self._ensure_loops_started()

        if IS_WEB or not pending or not self.sfx_on:
            return

        def bg_worker():
            for attr, synth_fn in pending:
                try:
                    wav_bytes = synth_fn()
                    setattr(self, attr, io.BytesIO(wav_bytes))
                except Exception:
                    pass

        threading.Thread(target=bg_worker, daemon=True).start()

    def process_pending(self):
        """Finalize background-synthesized BytesIO WAVs on main thread."""
        if not self.sfx_on or IS_WEB:
            return
        for key in self.synth_specs():
            attr = self._attr_for_key(key)
            val = getattr(self, attr, None)
            if isinstance(val, io.BytesIO):
                try:
                    setattr(self, attr, pygame.mixer.Sound(file=val))
                except Exception:
                    setattr(self, attr, None)
        self._ensure_loops_started()

    def _ensure_loops_started(self):
        if not self.sfx_on:
            return
        if self.snd_roll is not None and not isinstance(self.snd_roll, io.BytesIO) and not self.ch_roll.get_busy():
            self.ch_roll.play(self.snd_roll, loops=-1)
            self.ch_roll.set_volume(0.0)
        if self.snd_grind is not None and not isinstance(self.snd_grind, io.BytesIO) and not self.ch_grind.get_busy():
            self.ch_grind.play(self.snd_grind, loops=-1)
            self.ch_grind.set_volume(0.0)

    def _vol(self, v):
        return 0.0 if (self.muted or not self.sfx_on) else max(0.0, min(1.0, v * self.master_volume))

    def set_muted(self, muted):
        self.muted = bool(muted)
        if self.muted:
            self.ch_roll.set_volume(0.0)
            self.ch_grind.set_volume(0.0)
            self.ch_music.set_volume(0.0)
        else:
            if self._music_playing and not self.music_muted:
                self.ch_music.set_volume(self._vol(self._music_vibe_vol))

    @staticmethod
    def _load_music_muted_pref():
        path = _audio_prefs_path()
        try:
            if path and os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                if isinstance(data, dict):
                    return bool(data.get("music_muted", False))
        except Exception:
            pass
        return False

    @staticmethod
    def _save_music_muted_pref(muted):
        path = _audio_prefs_path()
        if not path:
            return
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump({"v": 6, "music_muted": bool(muted)}, fh, indent=2)
            os.replace(tmp, path)
        except Exception:
            pass

    def set_music_muted(self, muted):
        """Mute or unmute background chiptune music independently from sound effects."""
        self.music_muted = bool(muted)
        self._save_music_muted_pref(self.music_muted)
        if self.music_muted:
            self.ch_music.stop()
            self.ch_music.set_volume(0.0)
            self._music_playing = False
        else:
            if self._music_playing and not self.muted:
                self.ch_music.set_volume(self._vol(self._music_vibe_vol))

    def toggle_music_muted(self):
        self.set_music_muted(not self.music_muted)
        return self.music_muted

    def update_loops(self, roll_intensity, grind_intensity):
        """Modulate continuous rolling & grinding loop volumes."""
        self._ensure_loops_started()
        self.ch_roll.set_volume(self._vol(0.45 * max(0.0, min(1.0, roll_intensity))))
        self.ch_grind.set_volume(self._vol(0.62 * max(0.0, min(1.0, grind_intensity))))

    def _active_music_sound(self):
        snd = getattr(self, f"snd_{self._current_track_key}", None)
        if snd is not None and not isinstance(snd, io.BytesIO):
            return snd
        if self.snd_music is not None and not isinstance(self.snd_music, io.BytesIO):
            return self.snd_music
        return None

    def set_audio_vibe(self, level_id="", game_mode=""):
        """Switch stage/menu chiptune track and dynamic presence smoothly."""
        if game_mode in ("MENU", "CAREER", "DESIGNER", "LORE"):
            new_key = "theme_menu"
        else:
            new_key = TRACK_BY_LEVEL.get(level_id, "theme_turbo")

        if new_key != self._current_track_key:
            self._current_track_key = new_key
            self.ch_music.stop()
            self._music_playing = False

        if game_mode in ("ENDLESS_RUN", "MK_BATTLE", "CAREER"):
            self._music_vibe_vol = 0.36
        elif level_id in ("indoor_lounge", "beach_sandbox"):
            self._music_vibe_vol = 0.33
        else:
            self._music_vibe_vol = 0.27

    def update_music(self, should_play):
        if not self.sfx_on:
            return
        if should_play and not self.muted and not self.music_muted:
            snd = self._active_music_sound()
            if snd is not None and not self.ch_music.get_busy():
                self.ch_music.play(snd, loops=-1)
                self._music_playing = True
            self.ch_music.set_volume(self._vol(self._music_vibe_vol))
        else:
            if self.music_muted and self.ch_music.get_busy():
                self.ch_music.stop()
                self._music_playing = False
            self.ch_music.set_volume(0.0)

    def _play(self, snd, channel, vol=0.75):
        if not self.sfx_on or self.muted or snd is None or isinstance(snd, io.BytesIO):
            return
        snd.set_volume(self._vol(vol))
        channel.play(snd)

    def play_pop(self):
        self._play(self.snd_pop, self.ch_sfx, 0.85)

    def play_land(self):
        self._play(self.snd_land, self.ch_sfx, 0.80)

    def play_slat(self):
        self._play(self.snd_slat, self.ch_ui, 0.42)

    def play_hanger(self):
        self._play(self.snd_hanger, self.ch_sfx, 0.82)

    def play_canister(self):
        self._play(self.snd_canister, self.ch_sfx, 0.78)

    def play_lego_prop(self):
        self._play(self.snd_lego_prop, self.ch_sfx, 0.72)

    def play_bail(self):
        self._play(self.snd_bail, self.ch_sfx, 0.82)

    def play_gate(self):
        self._play(self.snd_gate, self.ch_ui, 0.76)

    def play_trick(self):
        self._play(self.snd_trick, self.ch_ui, 0.78)

    def play_hover(self):
        self._play(self.snd_hover, self.ch_ui, 0.35)

    def play_click(self):
        self._play(self.snd_click, self.ch_ui, 0.65)

    def play_cork(self):
        self._play(self.snd_cork, self.ch_sfx, 0.88)

    def play_glass(self):
        self._play(self.snd_glass, self.ch_sfx, 0.78)

    def play_rock_hit(self):
        snd = self.snd_rock_hit if (self.snd_rock_hit and not isinstance(self.snd_rock_hit, io.BytesIO)) else self.snd_canister
        self._play(snd, self.ch_sfx, 0.84)

    def play_revert(self):
        snd = self.snd_revert if (self.snd_revert and not isinstance(self.snd_revert, io.BytesIO)) else self.snd_slat
        self._play(snd, self.ch_sfx, 0.76)

    def play_trophy(self):
        snd = self.snd_trophy if (self.snd_trophy and not isinstance(self.snd_trophy, io.BytesIO)) else self.snd_trick
        self._play(snd, self.ch_ui, 0.82)

    # ---- Pure-Python Procedural Sound Synthesizers ----

    @staticmethod
    def _synth_roll():
        rng = random.Random(101)
        n = int(SAMPLE_RATE * 1.4)
        samples = [0.0] * n
        lp = 0.0
        bp = 0.0
        for i in range(n):
            t = i / SAMPLE_RATE
            white = rng.uniform(-1.0, 1.0)
            lp = lp * 0.86 + white * 0.14
            # Periodic cardboard corrugation & wheel bearing pulse
            bearing = math.sin(2.0 * math.pi * 138.0 * t) * 0.12
            corrugate = 0.75 + 0.25 * math.sin(2.0 * math.pi * 24.0 * t)
            bp = bp * 0.55 + (white - lp) * 0.45
            samples[i] = (lp * 0.55 + bp * 0.18 + bearing) * corrugate * 0.65
        # Crossfade loop seam cleanly
        fade = 400
        for i in range(fade):
            w = i / fade
            samples[i] = samples[i] * w + samples[n - fade + i] * (1.0 - w)
        return _pack_mono_to_stereo_wav_bytes(samples[: n - fade])

    @staticmethod
    def _synth_grind():
        rng = random.Random(202)
        n = int(SAMPLE_RATE * 1.1)
        samples = [0.0] * n
        prev = 0.0
        for i in range(n):
            t = i / SAMPLE_RATE
            white = rng.uniform(-1.0, 1.0)
            # Grit + resonant plastic/wood buzz
            buzz = math.sin(2.0 * math.pi * 310.0 * t + 1.8 * math.sin(2.0 * math.pi * 43.0 * t))
            hp = white - prev * 0.72
            prev = white
            samples[i] = (hp * 0.42 + buzz * 0.22) * (0.7 + 0.3 * math.sin(2.0 * math.pi * 31.0 * t))
        fade = 300
        for i in range(fade):
            w = i / fade
            samples[i] = samples[i] * w + samples[n - fade + i] * (1.0 - w)
        return _pack_mono_to_stereo_wav_bytes(samples[: n - fade])

    @staticmethod
    def _synth_pop():
        rng = random.Random(303)
        n = int(SAMPLE_RATE * 0.16)
        samples = []
        for i in range(n):
            t = i / SAMPLE_RATE
            env = math.exp(-t * 36.0)
            # Crisp plastic tail slap + quick downward pitch chirp
            freq = 640.0 * math.exp(-t * 22.0) + 180.0
            snap = math.sin(2.0 * math.pi * freq * t)
            click = rng.uniform(-1.0, 1.0) * math.exp(-t * 95.0)
            samples.append((snap * 0.65 + click * 0.55) * env)
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_land():
        rng = random.Random(404)
        n = int(SAMPLE_RATE * 0.18)
        samples = []
        for i in range(n):
            t = i / SAMPLE_RATE
            # Double-tap front/rear truck thud
            e1 = math.exp(-t * 42.0)
            e2 = math.exp(-max(0.0, t - 0.022) * 48.0) if t > 0.022 else 0.0
            thud1 = math.sin(2.0 * math.pi * 145.0 * t) * e1
            thud2 = math.sin(2.0 * math.pi * 175.0 * max(0.0, t - 0.022)) * e2
            grit = rng.uniform(-1.0, 1.0) * 0.35 * (e1 + e2)
            samples.append((thud1 * 0.6 + thud2 * 0.5 + grit) * 0.8)
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_slat():
        rng = random.Random(505)
        n = int(SAMPLE_RATE * 0.045)
        samples = []
        for i in range(n):
            t = i / SAMPLE_RATE
            env = math.exp(-t * 110.0)
            wood = math.sin(2.0 * math.pi * 920.0 * t) * 0.6 + rng.uniform(-0.4, 0.4)
            samples.append(wood * env * 0.75)
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_hanger():
        n = int(SAMPLE_RATE * 0.24)
        samples = []
        for i in range(n):
            t = i / SAMPLE_RATE
            env = math.exp(-t * 16.0)
            # Hollow ABS plastic hanger twang
            s = (
                math.sin(2.0 * math.pi * 420.0 * t) * 0.5
                + math.sin(2.0 * math.pi * 760.0 * t) * 0.35 * math.exp(-t * 25.0)
                + math.sin(2.0 * math.pi * 1240.0 * t) * 0.2 * math.exp(-t * 45.0)
            )
            samples.append(s * env * 0.8)
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_canister():
        n = int(SAMPLE_RATE * 0.28)
        samples = []
        for i in range(n):
            t = i / SAMPLE_RATE
            env = math.exp(-t * 13.0)
            # Hollow coffee/snack tin bonk
            s = (
                math.sin(2.0 * math.pi * 195.0 * t) * 0.65
                + math.sin(2.0 * math.pi * 315.0 * t) * 0.30
                + math.sin(2.0 * math.pi * 510.0 * t) * 0.15 * math.exp(-t * 28.0)
            )
            samples.append(s * env * 0.85)
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_lego_prop():
        rng = random.Random(606)
        n = int(SAMPLE_RATE * 0.28)
        samples = []
        for i in range(n):
            t = i / SAMPLE_RATE
            env = math.exp(-t * 10.0)
            blades = max(0.0, math.sin(2.0 * math.pi * 38.0 * t))
            tone = math.sin(2.0 * math.pi * 540.0 * t) * 0.4 + rng.uniform(-0.3, 0.3)
            samples.append(tone * blades * env * 0.8)
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_bail():
        rng = random.Random(707)
        n = int(SAMPLE_RATE * 0.42)
        samples = []
        bounces = (0.0, 0.09, 0.19, 0.29)
        for i in range(n):
            t = i / SAMPLE_RATE
            val = 0.0
            for idx, bt in enumerate(bounces):
                if t >= bt:
                    dt = t - bt
                    e = math.exp(-dt * 38.0) * (0.85 ** idx)
                    val += (math.sin(2.0 * math.pi * (280.0 - idx * 35.0) * dt) + rng.uniform(-0.6, 0.6)) * e
            samples.append(max(-1.0, min(1.0, val * 0.55)))
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_gate():
        n = int(SAMPLE_RATE * 0.22)
        samples = []
        for i in range(n):
            t = i / SAMPLE_RATE
            f = 587.33 if t < 0.07 else 880.0
            env = math.exp(-t * 12.0)
            s = math.sin(2.0 * math.pi * f * t) * 0.6 + math.sin(4.0 * math.pi * f * t) * 0.2
            samples.append(s * env * 0.75)
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_trick():
        n = int(SAMPLE_RATE * 0.32)
        samples = []
        chord = (523.25, 659.25, 783.99, 1046.50)
        for i in range(n):
            t = i / SAMPLE_RATE
            env = math.exp(-t * 9.5) * min(1.0, t / 0.008)
            s = sum(math.sin(2.0 * math.pi * f * t) for f in chord) * 0.22
            samples.append(s * env)
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_hover():
        n = int(SAMPLE_RATE * 0.045)
        samples = [math.sin(2.0 * math.pi * 620.0 * (i / SAMPLE_RATE)) * math.exp(-(i / SAMPLE_RATE) * 55.0) * 0.45 for i in range(n)]
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_click():
        n = int(SAMPLE_RATE * 0.08)
        samples = []
        for i in range(n):
            t = i / SAMPLE_RATE
            s = math.sin(2.0 * math.pi * 840.0 * t) * math.exp(-t * 45.0) + math.sin(2.0 * math.pi * 420.0 * t) * math.exp(-t * 30.0)
            samples.append(s * 0.4)
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_cork():
        """Hollow champagne cork pop + crisp carbonated fizz tail."""
        rng = random.Random(909)
        n = int(SAMPLE_RATE * 0.48)
        samples = []
        prev = 0.0
        for i in range(n):
            t = i / SAMPLE_RATE
            pop_f = 190.0 + 360.0 * math.exp(-t * 28.0)
            pop = math.sin(2.0 * math.pi * pop_f * t) * math.exp(-t * 22.0) * 0.85
            white = rng.uniform(-1.0, 1.0)
            hp = white - prev * 0.82
            prev = white
            fizz_env = math.exp(-max(0.0, t - 0.03) * 6.2) * (1.0 if t > 0.025 else 0.0)
            samples.append(max(-0.95, min(0.95, pop + hp * fizz_env * 0.36)))
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_glass():
        """Bright amber bottle / goblet glass clink."""
        n = int(SAMPLE_RATE * 0.28)
        samples = []
        for i in range(n):
            t = i / SAMPLE_RATE
            env = math.exp(-t * 14.0) * min(1.0, t / 0.003)
            s = (
                math.sin(2.0 * math.pi * 1760.0 * t) * 0.45
                + math.sin(2.0 * math.pi * 2645.0 * t) * 0.30
                + math.sin(2.0 * math.pi * 3920.0 * t) * 0.15
            )
            samples.append(s * env * 0.8)
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _compose_chiptune(bpm, bass_notes, lead_notes, arp_notes=None, seed=808, duty=0.25, kick_steps=(0, 3, 4), snare_steps=(2, 6), lead_decay=8.0, bass_mul=1.0):
        """Procedural 8-bit chiptune synthesizer with pulse duties, triangle bass & crisp noise drums."""
        rng = random.Random(seed)
        step_dur = 60.0 / bpm / 2.0
        steps = len(bass_notes)
        n = int(SAMPLE_RATE * steps * step_dur)
        samples = [0.0] * n

        for i in range(n):
            t = i / SAMPLE_RATE
            step = min(steps - 1, int(t / step_dur))
            st = t - step * step_dur

            # 8-bit quantized triangle + soft pulse bass
            bf = bass_notes[step] * bass_mul
            bass = 0.0
            if bf > 0:
                b_env = math.exp(-st * 6.0) * min(1.0, st / 0.006)
                ph = (t * bf) % 1.0
                tri = 1.0 - 4.0 * abs(ph - 0.5)
                pls = 0.7 if ph < 0.35 else -0.7
                bass = (tri * 0.65 + pls * 0.35) * b_env * 0.32

            # Primary pulse melody voice
            lf = lead_notes[step]
            lead = 0.0
            if lf > 0:
                l_env = math.exp(-st * lead_decay) * min(1.0, st / 0.005)
                sq = 1.0 if ((t * lf) % 1.0) < duty else -1.0
                lead = sq * l_env * 0.17

            # Secondary sparkling arpeggio voice
            arp = 0.0
            if arp_notes is not None and arp_notes[step] > 0:
                af = arp_notes[step]
                a_env = math.exp(-st * 11.0) * min(1.0, st / 0.004)
                arp = (1.0 if ((t * af) % 1.0) < 0.125 else -1.0) * a_env * 0.11

            # Lo-fi noise + pitch-swept drums
            bar_step = step % 8
            kick = 0.0
            if bar_step in kick_steps:
                kf = 52.0 + 135.0 * math.exp(-st * 40.0)
                kick = math.sin(2.0 * math.pi * kf * st) * math.exp(-st * 22.0) * 0.40
            snare = 0.0
            if bar_step in snare_steps:
                snare = (rng.uniform(-1.0, 1.0) * 0.68 + math.sin(2.0 * math.pi * 195.0 * st) * 0.32) * math.exp(-st * 24.0) * 0.28
            hat = rng.uniform(-1.0, 1.0) * math.exp(-st * 78.0) * 0.09

            samples[i] = max(-0.95, min(0.95, bass + lead + arp + kick + snare + hat))

        return _pack_mono_to_stereo_wav_bytes(samples)

    @classmethod
    def _synth_theme(cls):
        return cls._synth_theme_snaking_hangers()

    @classmethod
    def _synth_theme_menu(cls):
        """96 BPM 2027 PBGF Tool Shed Bar Chillwave Chiptune (Dm7 - G7 - Bbmaj7 - A7)."""
        bass = [
            146.83, 0, 146.83, 174.61, 146.83, 0, 220.00, 196.00,
            98.00, 0, 98.00, 123.47, 146.83, 0, 174.61, 146.83,
            116.54, 0, 116.54, 146.83, 174.61, 0, 146.83, 116.54,
            110.00, 0, 138.59, 164.81, 220.00, 196.00, 164.81, 138.59,
        ]
        lead = [
            587.33, 698.46, 880.00, 0, 698.46, 587.33, 523.25, 0,
            392.00, 493.88, 587.33, 0, 698.46, 587.33, 493.88, 0,
            466.16, 587.33, 698.46, 0, 880.00, 698.46, 587.33, 0,
            440.00, 554.37, 659.25, 880.00, 659.25, 554.37, 440.00, 0,
        ]
        arp = [n * 0.5 if n else 0 for n in lead]
        return cls._compose_chiptune(96.0, bass, lead, arp, seed=101, duty=0.50, kick_steps=(0, 4), snare_steps=(2, 6), lead_decay=5.2)

    @classmethod
    def _synth_theme_snaking_hangers(cls):
        """Level 1: 124 BPM Attic Skate-Punk Chiptune (C5 - G5 - Am - F)."""
        bass = [
            130.81, 130.81, 130.81, 130.81, 146.83, 130.81, 164.81, 146.83,
            98.00, 98.00, 98.00, 98.00, 110.00, 123.47, 130.81, 123.47,
            110.00, 110.00, 110.00, 110.00, 130.81, 110.00, 98.00, 110.00,
            87.31, 87.31, 87.31, 98.00, 110.00, 130.81, 146.83, 123.47,
        ]
        lead = [
            523.25, 0, 659.25, 0, 783.99, 659.25, 587.33, 523.25,
            392.00, 0, 493.88, 0, 587.33, 523.25, 493.88, 392.00,
            440.00, 0, 523.25, 0, 659.25, 587.33, 523.25, 440.00,
            349.23, 440.00, 523.25, 0, 587.33, 523.25, 493.88, 392.00,
        ]
        return cls._compose_chiptune(124.0, bass, lead, seed=808, duty=0.25, kick_steps=(0, 3, 4), snare_steps=(2, 6))

    @classmethod
    def _synth_theme_shed_bar(cls):
        """Level 2: 114 BPM Shed Bar Boogie Blues Chiptune (A7 - D7 - E7 - A7)."""
        bass = [
            110.00, 138.59, 164.81, 185.00, 196.00, 185.00, 164.81, 138.59,
            146.83, 185.00, 220.00, 246.94, 261.63, 246.94, 220.00, 185.00,
            164.81, 207.65, 246.94, 277.18, 293.66, 277.18, 246.94, 207.65,
            110.00, 138.59, 164.81, 196.00, 164.81, 146.83, 130.81, 98.00,
        ]
        lead = [
            440.00, 523.25, 587.33, 622.25, 587.33, 523.25, 440.00, 0,
            587.33, 0, 698.46, 783.99, 698.46, 587.33, 523.25, 440.00,
            659.25, 783.99, 880.00, 0, 783.99, 659.25, 587.33, 523.25,
            440.00, 392.00, 440.00, 523.25, 587.33, 523.25, 440.00, 0,
        ]
        return cls._compose_chiptune(114.0, bass, lead, seed=202, duty=0.125, kick_steps=(0, 3, 5), snare_steps=(2, 6), lead_decay=9.5)

    @classmethod
    def _synth_theme_glass_escalator(cls):
        """Level 3: 120 BPM Neon Mall Elevator Atrium Synth Chiptune (E Dorian)."""
        bass = [
            164.81, 0, 246.94, 164.81, 220.00, 0, 246.94, 196.00,
            146.83, 0, 220.00, 146.83, 196.00, 0, 220.00, 185.00,
            130.81, 0, 196.00, 130.81, 164.81, 0, 196.00, 146.83,
            123.47, 0, 185.00, 146.83, 164.81, 185.00, 220.00, 246.94,
        ]
        lead = [
            659.25, 783.99, 987.77, 1174.66, 987.77, 783.99, 659.25, 587.33,
            587.33, 739.99, 880.00, 1108.73, 880.00, 739.99, 587.33, 523.25,
            523.25, 659.25, 783.99, 987.77, 783.99, 659.25, 523.25, 493.88,
            493.88, 587.33, 739.99, 880.00, 987.77, 880.00, 739.99, 659.25,
        ]
        arp = [1318.51, 0, 987.77, 0] * 8
        return cls._compose_chiptune(120.0, bass, lead, arp, seed=303, duty=0.50, kick_steps=(0, 4), snare_steps=(2, 6), lead_decay=7.0)

    @classmethod
    def _synth_theme_beach_sandbox(cls):
        """Level 4: 132 BPM Sandy Cove Surf-Rock Calypso Chiptune (F - Bb - C - G)."""
        bass = [
            174.61, 174.61, 220.00, 261.63, 174.61, 220.00, 261.63, 220.00,
            116.54, 116.54, 146.83, 174.61, 116.54, 146.83, 174.61, 146.83,
            130.81, 130.81, 164.81, 196.00, 130.81, 164.81, 196.00, 164.81,
            196.00, 174.61, 164.81, 146.83, 130.81, 146.83, 164.81, 196.00,
        ]
        lead = [
            698.46, 698.46, 880.00, 1046.50, 880.00, 698.46, 587.33, 698.46,
            466.16, 587.33, 698.46, 932.33, 698.46, 587.33, 523.25, 0,
            523.25, 659.25, 783.99, 1046.50, 783.99, 659.25, 587.33, 523.25,
            783.99, 698.46, 659.25, 587.33, 523.25, 587.33, 659.25, 783.99,
        ]
        arp = [1046.50 if i % 2 == 0 else 880.00 for i in range(32)]
        return cls._compose_chiptune(132.0, bass, lead, arp, seed=404, duty=0.125, kick_steps=(0, 3, 4, 6), snare_steps=(2, 6), lead_decay=9.0)

    @classmethod
    def _synth_theme_indoor_lounge(cls):
        """Level 5: 126 BPM Club Velvet Disco Electro Chiptune (F#m four-on-the-floor)."""
        bass = [
            92.50, 185.00, 92.50, 185.00, 92.50, 185.00, 110.00, 123.47,
            146.83, 293.66, 146.83, 293.66, 110.00, 220.00, 110.00, 220.00,
            123.47, 246.94, 123.47, 246.94, 110.00, 220.00, 98.00, 110.00,
            82.41, 164.81, 82.41, 164.81, 92.50, 110.00, 123.47, 138.59,
        ]
        lead = [
            739.99, 0, 880.00, 739.99, 1108.73, 0, 880.00, 0,
            587.33, 739.99, 880.00, 0, 880.00, 659.25, 554.37, 0,
            493.88, 659.25, 739.99, 0, 880.00, 739.99, 659.25, 554.37,
            659.25, 0, 739.99, 880.00, 1108.73, 880.00, 739.99, 659.25,
        ]
        arp = [1108.73, 880.00, 739.99, 554.37] * 8
        return cls._compose_chiptune(126.0, bass, lead, arp, seed=505, duty=0.50, kick_steps=(0, 2, 4, 6), snare_steps=(2, 6), lead_decay=7.5)

    @classmethod
    def _synth_theme_turbo(cls):
        """Level 6 & Endless Mode: 142 BPM Turbo Pixel Shred Chiptune (Am arcade lead)."""
        bass = [
            110.00, 220.00, 110.00, 220.00, 130.81, 261.63, 146.83, 293.66,
            98.00, 196.00, 98.00, 196.00, 123.47, 246.94, 146.83, 293.66,
            87.31, 174.61, 87.31, 174.61, 110.00, 220.00, 130.81, 261.63,
            82.41, 164.81, 98.00, 196.00, 110.00, 130.81, 146.83, 164.81,
        ]
        lead = [
            880.00, 1046.50, 1318.51, 1046.50, 880.00, 783.99, 880.00, 1046.50,
            783.99, 987.77, 1174.66, 987.77, 783.99, 659.25, 783.99, 987.77,
            698.46, 880.00, 1046.50, 880.00, 698.46, 587.33, 698.46, 880.00,
            659.25, 783.99, 987.77, 1174.66, 1318.51, 1174.66, 1046.50, 987.77,
        ]
        arp = [1760.00 if i % 4 == 0 else (1318.51 if i % 2 == 0 else 880.00) for i in range(32)]
        return cls._compose_chiptune(142.0, bass, lead, arp, seed=606, duty=0.25, kick_steps=(0, 3, 4, 7), snare_steps=(2, 6), lead_decay=10.5)

    @staticmethod
    def _synth_rock_hit():
        """Heavy granite curling stone clack with woody skate deck body resonance."""
        n = int(SAMPLE_RATE * 0.24)
        samples = []
        for i in range(n):
            t = i / SAMPLE_RATE
            env = math.exp(-t * 28.0)
            click = math.sin(2.0 * math.pi * 1120.0 * t) * math.exp(-t * 75.0) * 0.65
            stone = math.sin(2.0 * math.pi * 290.0 * t) * 0.45 + math.sin(2.0 * math.pi * 435.0 * t) * 0.28
            samples.append(max(-0.95, min(0.95, (click + stone * env) * 0.85)))
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_revert():
        """Crisp urethane powerslide revert screech + clean wheel bite snap."""
        rng = random.Random(707)
        n = int(SAMPLE_RATE * 0.22)
        samples = []
        prev = 0.0
        for i in range(n):
            t = i / SAMPLE_RATE
            env = math.sin(math.pi * min(1.0, t / 0.22)) * math.exp(-t * 5.0)
            w = rng.uniform(-1.0, 1.0)
            hp = w - prev * 0.62
            prev = w
            whine = math.sin(2.0 * math.pi * (820.0 - t * 900.0) * t) * 0.28
            samples.append(max(-0.95, min(0.95, (hp * 0.45 + whine) * env * 0.82)))
        return _pack_mono_to_stereo_wav_bytes(samples)

    @staticmethod
    def _synth_trophy():
        """Golden 2027 synth arpeggio fanfare for Boss wins & unlocks."""
        notes = (523.25, 659.25, 783.99, 1046.50)
        n = int(SAMPLE_RATE * 0.46)
        samples = [0.0] * n
        for idx_n, freq in enumerate(notes):
            start_i = int(idx_n * 0.075 * SAMPLE_RATE)
            for i in range(start_i, n):
                dt = (i - start_i) / SAMPLE_RATE
                env = math.exp(-dt * 7.5) * min(1.0, dt / 0.008)
                samples[i] += (math.sin(2.0 * math.pi * freq * dt) * 0.5 + math.sin(2.0 * math.pi * freq * 2.0 * dt) * 0.18) * env * 0.35
        return _pack_mono_to_stereo_wav_bytes([max(-0.95, min(0.95, s)) for s in samples])
