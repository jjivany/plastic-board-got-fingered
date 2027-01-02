"""Pre-bake procedural sound effects, music (.ogg), and Android app icon (icon.png)."""

import math
import os
import subprocess
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from audio_engine import FingerboardAudioEngine


def build_ogg_assets():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    asset_dir = os.path.join(base_dir, "assets")
    os.makedirs(asset_dir, exist_ok=True)

    specs = FingerboardAudioEngine.synth_specs()
    with tempfile.TemporaryDirectory() as tmp:
        for key, synth_fn in specs.items():
            wav_bytes = synth_fn()
            wav_path = os.path.join(tmp, f"{key}.wav")
            ogg_path = os.path.join(asset_dir, f"{key}.ogg")
            with open(wav_path, "wb") as f:
                f.write(wav_bytes)
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path, "-c:a", "libvorbis", "-q:a", "4", ogg_path],
                check=True,
            )
            print(f"Built {os.path.relpath(ogg_path, base_dir)}")


def _blit_radial_wash(surf, center, rx, ry, rgb, strength=0.38):
    """Smooth optical exponential atmospheric bloom with premultiplied RGB additive falloff."""
    sz = 64
    dot = pygame.Surface((sz, sz))
    half = (sz - 1) * 0.5
    for py in range(sz):
        dy = (py - half) / half
        for px in range(sz):
            dx = (px - half) / half
            r2 = dx * dx + dy * dy
            if r2 < 1.0:
                fall = math.exp(-3.8 * r2) * (1.0 - r2) * strength
                dot.set_at((px, py), (min(255, int(rgb[0] * fall)), min(255, int(rgb[1] * fall)), min(255, int(rgb[2] * fall))))
    glow = pygame.transform.smoothscale(dot, (rx * 2, ry * 2))
    surf.blit(glow, (center[0] - rx, center[1] - ry), special_flags=pygame.BLEND_RGB_ADD)


def _draw_neon_text(surf, font, text, hot_core, gas_col, bloom_col, center):
    """Render realistic cyberpunk glass-tube neon lettering with atmospheric wall bloom & white plasma filament."""
    x0, y0 = center
    b_surf = font.render(text, True, bloom_col)
    for r, a in ((11, 22), (7, 42), (4, 72)):
        for ox, oy in ((-r, 0), (r, 0), (0, -r), (0, r), (-r // 2, -r // 2), (r // 2, r // 2)):
            g = b_surf.copy()
            g.set_alpha(a)
            surf.blit(g, g.get_rect(center=(x0 + ox, y0 + oy)))

    g_surf = font.render(text, True, gas_col)
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1)):
        g = g_surf.copy()
        g.set_alpha(155)
        surf.blit(g, g.get_rect(center=(x0 + ox, y0 + oy)))

    core = font.render(text, True, hot_core)
    surf.blit(core, core.get_rect(center=(x0, y0)))


def _draw_tube_line(surf, p1, p2, gas_col, plasma_col, width=4):
    """Draw a physical neon glass tube segment with bloom halo, electrode caps, and plasma core."""
    tmp = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    pygame.draw.line(tmp, (*gas_col, 44), p1, p2, width + 14)
    pygame.draw.line(tmp, (*gas_col, 118), p1, p2, width + 5)
    pygame.draw.line(tmp, (*gas_col, 240), p1, p2, width + 1)
    pygame.draw.line(tmp, (*plasma_col, 255), p1, p2, max(1, width // 2))
    surf.blit(tmp, (0, 0))
    for ep in (p1, p2):
        pygame.draw.circle(surf, (12, 10, 16), ep, max(3, width))


def build_icon():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    pygame.init()
    W = 512
    surf = pygame.Surface((W, W), pygame.SRCALPHA)

    # 1. Dark wet industrial alley brick + mounting steel frame
    pygame.draw.rect(surf, (10, 8, 16), (0, 0, W, W), border_radius=92)
    for y in range(24, W - 20, 28):
        pygame.draw.line(surf, (22, 16, 30), (18, y), (W - 18, y), 2)
        off = 30 if (y // 28) % 2 else 0
        for x in range(22 + off, W - 22, 60):
            pygame.draw.line(surf, (18, 13, 25), (x, y), (x, min(W - 18, y + 28)), 2)

    # Wet steel mounting rails & transformer conduit pipes behind glass tubes
    for px in (82, 430):
        pygame.draw.line(surf, (28, 30, 38), (px, 28), (px, W - 28), 8)
        pygame.draw.line(surf, (46, 50, 62), (px - 2, 28), (px - 2, W - 28), 2)
    for ry in (118, 256, 378):
        pygame.draw.line(surf, (22, 20, 30), (36, ry), (W - 36, ry), 5)

    # Rain/moisture sheen streaks across alley backing
    rain = pygame.Surface((W, W), pygame.SRCALPHA)
    for rx in range(28, W - 20, 34):
        pygame.draw.line(rain, (110, 160, 220, 12), (rx, 18), (rx - 14, W - 18), 2)
    surf.blit(rain, (0, 0))

    # 2. Atmospheric cyberpunk neon wall-wash onto wet brick (soft premultiplied bloom)
    _blit_radial_wash(surf, (256, 86), 215, 76, (255, 118, 18), 0.34)
    _blit_radial_wash(surf, (256, 256), 205, 128, (0, 212, 255), 0.28)
    _blit_radial_wash(surf, (256, 408), 215, 78, (255, 28, 148), 0.36)
    _blit_radial_wash(surf, (426, 315), 74, 74, (255, 36, 152), 0.32)

    # 3. Multi-layer Glass-Tube Perimeter Frame with black insulator standoffs
    pad = 24
    frame_box = (pad, pad, W - pad * 2, W - pad * 2)
    for lw, col in (
        (28, (255, 18, 138, 26)),
        (16, (255, 42, 162, 82)),
        (8, (255, 118, 208, 225)),
        (3, (255, 240, 250, 255)),
    ):
        box = pygame.Surface((W, W), pygame.SRCALPHA)
        pygame.draw.rect(box, col, frame_box, lw, border_radius=74)
        surf.blit(box, (0, 0))

    # Inner cyber cyan corner accent tubes
    for sx, sy, dx, dy in ((42, 42, 1, 1), (470, 42, -1, 1), (42, 470, 1, -1), (470, 470, -1, -1)):
        pygame.draw.circle(surf, (10, 10, 14), (sx, sy), 9)
        pygame.draw.circle(surf, (82, 248, 255), (sx, sy), 4)
        pygame.draw.line(surf, (62, 232, 255), (sx, sy), (sx + dx * 22, sy), 3)
        pygame.draw.line(surf, (62, 232, 255), (sx, sy), (sx, sy + dy * 22), 3)

    # 4. Cyberpunk Plastic Fingerboard glass-tube neon sculpture (no brand logos!)
    deck = pygame.Surface((386, 156), pygame.SRCALPHA)
    pygame.draw.rect(deck, (0, 224, 255, 46), (6, 16, 374, 124), 22, border_radius=62)
    pygame.draw.rect(deck, (14, 10, 24, 235), (16, 26, 354, 104), border_radius=52)
    pygame.draw.rect(deck, (38, 236, 255, 245), (16, 26, 354, 104), 7, border_radius=52)
    pygame.draw.rect(deck, (232, 254, 255, 255), (19, 29, 348, 98), 2, border_radius=49)
    # Neon slash chevron & velvet strip art on center of deck (100% original!)
    pygame.draw.line(deck, (255, 48, 168, 240), (124, 42), (264, 114), 7)
    pygame.draw.line(deck, (255, 224, 244, 255), (124, 42), (264, 114), 2)
    pygame.draw.rect(deck, (255, 58, 168, 220), (162, 52, 62, 52), 4, border_radius=12)
    pygame.draw.rect(deck, (255, 214, 72, 255), (176, 66, 34, 24), border_radius=6)
    for wx in (86, 300):
        for wy in (16, 140):
            pygame.draw.circle(deck, (255, 72, 182, 115), (wx, wy), 21)
            pygame.draw.circle(deck, (255, 198, 56, 255), (wx, wy), 13)
            pygame.draw.circle(deck, (255, 250, 228, 255), (wx, wy), 6)
    rot_deck = pygame.transform.rotate(deck, 24)
    surf.blit(rot_deck, rot_deck.get_rect(center=(256, 254)))

    # 5. Glass-tube neon cocktail glass on wet brick (bottom-right open zone)
    _draw_tube_line(surf, (400, 286), (452, 286), (255, 48, 168), (255, 232, 248), width=4)
    _draw_tube_line(surf, (400, 286), (426, 322), (255, 48, 168), (255, 232, 248), width=4)
    _draw_tube_line(surf, (452, 286), (426, 322), (255, 48, 168), (255, 232, 248), width=4)
    _draw_tube_line(surf, (426, 322), (426, 352), (255, 48, 168), (255, 232, 248), width=3)
    _draw_tube_line(surf, (408, 352), (444, 352), (255, 48, 168), (255, 232, 248), width=4)
    _draw_tube_line(surf, (431, 296), (454, 272), (82, 248, 148), (235, 255, 240), width=3)
    pygame.draw.circle(surf, (255, 36, 72), (434, 293), 6)
    pygame.draw.circle(surf, (255, 210, 220), (433, 292), 2)

    # 6. Realistic Cyberpunk Glass-Tube Neon Lettering (Pure In-Universe Lounge Sign)
    f_top = pygame.font.SysFont("dejavusans", 45, bold=True)
    f_bot = pygame.font.SysFont("dejavusans", 45, bold=True)
    f_tag = pygame.font.SysFont("dejavusans", 19, bold=True)
    _draw_neon_text(surf, f_top, "PLASTIC BOARD", (255, 250, 226), (255, 198, 48), (255, 92, 12), (256, 86))
    _draw_neon_text(surf, f_bot, "GOT FINGERED", (236, 254, 255), (36, 232, 255), (255, 32, 148), (256, 408))
    _draw_neon_text(surf, f_tag, "v5.0 • OPEN LATE 2027 • LOUNGE", (255, 232, 246), (255, 58, 174), (218, 12, 122), (256, 456))

    # Clean rounded-corner alpha mask so zero brick lines poke outside corners
    mask = pygame.Surface((W, W), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, W, W), border_radius=92)
    surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)

    icon_path = os.path.join(base_dir, "icon.png")
    pygame.image.save(surf, icon_path)
    pygame.quit()
    print(f"Built {os.path.relpath(icon_path, base_dir)}")


if __name__ == "__main__":
    build_ogg_assets()
    build_icon()
