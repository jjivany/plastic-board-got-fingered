"""Shared UI helpers, fonts, glass buttons, and platform flags.

Adapted from WinCurl 3 UI caching and platform detection utilities.
"""

import os
import sys
import pygame

IS_ANDROID = hasattr(sys, "getandroidapilevel") or "ANDROID_ARGUMENT" in os.environ
IS_IOS = sys.platform == "ios"
IS_MOBILE = IS_ANDROID or IS_IOS
IS_WEB = hasattr(sys, "platform") and sys.platform == "emscripten"

BASE_WIDTH = 960
BASE_HEIGHT = 1280
PHYSICS_FPS = 60

VIBRATE_ENABLED = True
_vibrator_impl = None
_vibrator_init = False
_TARGET_ALPHA_MASKS = None


def set_target_alpha_masks(masks):
    """Configure optional target surface RGBA masks (e.g. ABGR for Android SDL2 textures)."""
    global _TARGET_ALPHA_MASKS
    _TARGET_ALPHA_MASKS = tuple(masks) if masks else None


def match_alpha_surface(surf):
    """Convert a cached alpha surface once to match the active canvas pixel layout."""
    if _TARGET_ALPHA_MASKS:
        if surf.get_masks() == _TARGET_ALPHA_MASKS and (surf.get_flags() & pygame.SRCALPHA):
            return surf
        dst = pygame.Surface(surf.get_size(), pygame.SRCALPHA, 32, masks=_TARGET_ALPHA_MASKS)
        dst.blit(surf, (0, 0))
        return dst
    try:
        if pygame.display.get_surface() is not None:
            return surf.convert_alpha()
    except Exception:
        pass
    return surf


def lerp_color(c1, c2, t):
    """Linearly interpolate between two RGB(A) color tuples."""
    t = max(0.0, min(1.0, float(t)))
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(min(len(c1), len(c2))))


def clamp(val, lo, hi):
    """Clamp numeric value into [lo, hi]."""
    return lo if val < lo else (hi if val > hi else val)


def vibrate_android(ms):
    """Trigger short tactile vibration on Android when available."""
    global _vibrator_impl, _vibrator_init
    if not VIBRATE_ENABLED or not IS_ANDROID:
        return
    if not _vibrator_init:
        _vibrator_init = True
        try:
            from jnius import autoclass

            Context = autoclass("android.content.Context")
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            sys_vibrator = PythonActivity.mActivity.getSystemService(Context.VIBRATOR_SERVICE)
            if sys_vibrator and sys_vibrator.hasVibrator():
                version_cls = autoclass("android.os.Build$VERSION")
                if version_cls.SDK_INT >= 26:
                    vib_effect = autoclass("android.os.VibrationEffect")
                    _vibrator_impl = ("v26", sys_vibrator, vib_effect)
                else:
                    _vibrator_impl = ("legacy", sys_vibrator, None)
        except Exception:
            _vibrator_impl = None
    if not _vibrator_impl:
        return
    try:
        mode, vib, effect_cls = _vibrator_impl
        if mode == "v26":
            vib.vibrate(effect_cls.createOneShot(int(ms), -1))
        else:
            vib.vibrate(int(ms))
    except Exception:
        pass


class CachedFont:
    """LRU-bounded font surface cache borrowed from WinCurl 3."""

    def __init__(self, font):
        self.font = font
        self.cache = {}

    def __getattr__(self, attr):
        return getattr(self.font, attr)

    def render(self, text, antialias, color, background=None):
        key = (text, antialias, tuple(color), tuple(background) if background else None)
        surf = self.cache.get(key)
        if surf is None:
            if len(self.cache) > 1500:
                del self.cache[next(iter(self.cache))]
            if background is not None:
                surf = self.font.render(text, antialias, color, background)
            else:
                surf = self.font.render(text, antialias, color)
            surf = match_alpha_surface(surf)
            self.cache[key] = surf
        return surf


class UICache:
    """2x supersampled glossy glass button surface cache from WinCurl 3."""

    glass_surfs = {}
    sheen_surfs = {}

    @classmethod
    def get_glass(cls, w, h, base_color, radius, hovered, dark_mode=False):
        key = (int(w), int(h), tuple(base_color), int(radius), bool(hovered), bool(dark_mode))
        cached = cls.glass_surfs.get(key)
        if cached is not None:
            return cached

        w = max(4, int(w))
        h = max(4, int(h))
        radius = max(1, min(int(radius), min(w, h) // 2))

        shadow = pygame.Surface((w + 10, h + 10), pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 65), (5, 5, w, h), border_radius=radius)

        tw, th = w * 2, h * 2
        tr = radius * 2

        mask = pygame.Surface((tw, th), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, tw, th), border_radius=tr)

        content = pygame.Surface((tw, th), pygame.SRCALPHA)
        a = base_color[3] if len(base_color) > 3 else 205
        c = pygame.Color(int(base_color[0]), int(base_color[1]), int(base_color[2]), int(a))
        content.fill(c)

        overlay = pygame.Surface((tw, th), pygame.SRCALPHA)
        if dark_mode:
            overlay.fill((8, 8, 16, 115))
            content.blit(overlay, (0, 0))
            sh = pygame.Surface((tw, th // 2), pygame.SRCALPHA)
            sh.fill((255, 255, 255, 16))
            content.blit(sh, (0, 0))
        else:
            top_g = pygame.Surface((tw, th // 2), pygame.SRCALPHA)
            top_g.fill((255, 255, 255, 42))
            content.blit(top_g, (0, 0))
            el = pygame.Surface((tw, th), pygame.SRCALPHA)
            pygame.draw.ellipse(el, (255, 255, 255, 68), (int(tw * 0.05), int(-th * 0.22), int(tw * 0.9), int(th * 0.72)))
            content.blit(el, (0, 0))
            bot_g = pygame.Surface((tw, th - th // 2), pygame.SRCALPHA)
            bot_g.fill((0, 0, 0, 48))
            content.blit(bot_g, (0, th // 2))

        if hovered:
            hl = pygame.Surface((tw, th), pygame.SRCALPHA)
            hl.fill((255, 255, 255, 46))
            content.blit(hl, (0, 0))

        content.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

        border_col = (255, 255, 255, 240) if hovered else (255, 255, 255, 65 if dark_mode else 145)
        b_surf = pygame.Surface((tw, th), pygame.SRCALPHA)
        pygame.draw.rect(b_surf, border_col, (0, 0, tw, th), 6 if hovered else 4, border_radius=tr)
        content.blit(b_surf, (0, 0))

        btn_surf = match_alpha_surface(pygame.transform.smoothscale(content, (w, h)))
        shadow = match_alpha_surface(shadow)
        cls.glass_surfs[key] = (shadow, btn_surf)
        return cls.glass_surfs[key]


def draw_glass_rect(surface, rect, base_color, border_radius=16, is_hovered=False, dark_mode=False, animate_sheen=True):
    """Draw a sleek WinCurl-style glass panel/button with optional sweeping sheen."""
    if IS_ANDROID or IS_WEB:
        animate_sheen = False
    shadow, btn_surf = UICache.get_glass(rect.w, rect.h, base_color, border_radius, is_hovered, dark_mode)
    if not IS_ANDROID:
        surface.blit(shadow, (rect.x - 5, rect.y - 5))
    surface.blit(btn_surf, rect.topleft)

    if animate_sheen:
        sheen_key = (rect.w, rect.h, border_radius)
        if sheen_key not in UICache.sheen_surfs:
            sheen_base = pygame.Surface((rect.w * 3, rect.h), pygame.SRCALPHA)
            pygame.draw.polygon(
                sheen_base,
                (255, 255, 255, 8),
                [(rect.w, 0), (rect.w + rect.w * 0.3, 0), (rect.w + rect.w * 0.1, rect.h), (rect.w - rect.w * 0.2, rect.h)],
            )
            pygame.draw.polygon(
                sheen_base,
                (255, 255, 255, 16),
                [(rect.w + rect.w * 0.15, 0), (rect.w + rect.w * 0.2, 0), (rect.w, rect.h), (rect.w - rect.w * 0.05, rect.h)],
            )
            mask = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, rect.w, rect.h), border_radius=border_radius)
            sheen_layer = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
            UICache.sheen_surfs[sheen_key] = (sheen_base, mask, sheen_layer)

        sheen_base, mask, sheen_layer = UICache.sheen_surfs[sheen_key]
        t = pygame.time.get_ticks()
        sweep_x = (t * 0.35) % (rect.w + 900) - 450
        sheen_layer.fill((0, 0, 0, 0))
        sheen_layer.blit(sheen_base, (sweep_x - rect.w, 0))
        sheen_layer.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        surface.blit(sheen_layer, rect.topleft)


def draw_outlined_text(surface, font, text, color, outline_color, center=None, topleft=None, midright=None, offset=2):
    """Render crisp outlined arcade text."""
    fg = font.render(text, True, color)
    bg = font.render(text, True, outline_color)
    rect = fg.get_rect()
    if center is not None:
        rect.center = center
    elif topleft is not None:
        rect.topleft = topleft
    elif midright is not None:
        rect.midright = midright
    for ox, oy in ((-offset, 0), (offset, 0), (0, -offset), (0, offset)):
        surface.blit(bg, (rect.x + ox, rect.y + oy))
    surface.blit(fg, rect.topleft)
    return rect
