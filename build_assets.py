"""Pre-bake procedural sound effects and music into assets/*.ogg for Pygbag & Desktop."""

import os
import subprocess
import tempfile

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


if __name__ == "__main__":
    build_ogg_assets()
