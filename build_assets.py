"""Pre-bake procedural sound effects, music (.ogg), and Android app icon (icon.png)."""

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


def build_icon():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    pygame.init()
    surf = pygame.Surface((512, 512), pygame.SRCALPHA)
    pygame.draw.rect(surf, (24, 30, 44), (0, 0, 512, 512), border_radius=96)
    pygame.draw.rect(surf, (214, 64, 54), (20, 20, 472, 472), 14, border_radius=82)
    # Stylized angled Tech Deck silhouette + wheels + popsicle ramp stripe
    deck = pygame.Surface((380, 140), pygame.SRCALPHA)
    pygame.draw.rect(deck, (206, 166, 114), (0, 14, 380, 112), border_radius=56)
    pygame.draw.rect(deck, (28, 30, 36), (10, 22, 360, 96), border_radius=48)
    pygame.draw.rect(deck, (242, 244, 248), (150, 46, 80, 48), border_radius=10)
    pygame.draw.rect(deck, (32, 35, 42), (165, 58, 50, 24), border_radius=4)
    for wx in (76, 304):
        for wy in (6, 120):
            pygame.draw.circle(deck, (245, 240, 226), (wx, wy + 7), 16)
    rot_deck = pygame.transform.rotate(deck, 28)
    surf.blit(rot_deck, rot_deck.get_rect(center=(256, 256)))

    font = pygame.font.Font(None, 70)
    t1 = font.render("PLASTIC BOARD", True, (255, 224, 96))
    t2 = font.render("GOT FINGERED", True, (78, 232, 255))
    surf.blit(t1, t1.get_rect(center=(256, 88)))
    surf.blit(t2, t2.get_rect(center=(256, 426)))

    icon_path = os.path.join(base_dir, "icon.png")
    pygame.image.save(surf, icon_path)
    pygame.quit()
    print(f"Built {os.path.relpath(icon_path, base_dir)}")


if __name__ == "__main__":
    build_ogg_assets()
    build_icon()
