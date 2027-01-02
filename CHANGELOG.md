# Changelog

All notable changes to **Plastic Board Got Fingered (PBGF)** are documented here.
The project is and always will be licensed under the **GNU General Public License v3.0 or later (`GPL-3.0-or-later`)** — free as in freedom and free as in beer.

---

## [0.6.0] — 2027-01-01
### Changed & Rebranded
- Dropped the "Tool Dude Cyber Lounge" subtitle in favor of **Plastic Board Got Fingered (PBGF)** / **PBGF Tool Shed Bar (`OPEN LATE 2027`)** across menu signage, `GAME_BUILD_TAG`, `icon.png`, IRC default nick (`PB_ToolShedGuy`), board presets (`TOOL SHED GUY 87`), AI opponent (`Tool Shed Guy Bot`), custom park default (`MY SHED BAR`), and story lore.
- Renamed **Tool Dude** consistently to **The Tool Shed Guy** throughout cast data, Tour stop boss credits (`Sunny Slick & The Tool Shed Guy`), announcements, and tests.
- Bumped package & build metadata to `0.6.0` (`pyproject.toml`, `buildozer.spec` with `android.numeric_version = 12`, `ghost_replay.py` `v: 6`, `board_customizer.py` `version: 6`, CI workflows).

### Added
- Persistent music-only mute preference stored atomically in `audio_prefs.json` so `B` / `BGM` state carries across restarts without muting SFX.
- Added [CHANGELOG.md](CHANGELOG.md), expanded [README.md](README.md), updated [MANIFEST.in](MANIFEST.in), and added `.github/workflows/publish-pypi.yml` for GitHub OIDC Trusted Publishing on published releases / manual dispatch.

---

## [0.5.0] — 2027-01-01
### Fixed
- **B.O.A.R.D. Duel Crash:** Fixed `BoardMatchManager.step(dt, board, audio, net=None)` signature mismatch and clamped `LETTERS` indexing to prevent `TypeError` / `IndexError`.
- **Career Tour & Heat Comp Crashes:** Updated `CareerTourManager.check_goal(...)` to evaluate `board.total_score`, `board.combo_score`, and `board.combo_mult`; added `HeatCompManager.comp_finished`; reordered `heat_mgr.record_heat(...)` before `check_goal(...)` in `_finish_heat(...)`; and preserved `career_stop_idx` on restart/retry.
- Added Android (`IS_ANDROID`) and Web (`IS_WEB`) save-path guards to `career_mode.py`, `park_builder.py`, and `ghost_replay.py`.

### Added
- **Original PBGF Crew + *WinCurl 3* Cameos:** Replaced primary Tour bosses with original cast members (`Griptape Gord`, `Lefty Vic`, `Roxanne Velvet`, `Sunny Slick`, `DJ Vinyl Tap`) while keeping *WinCurl 3* characters (`Ashburn`, `Poly Mer`) as cameo guests.
- **7 Procedural Chiptunes + Music-Only Mute (`B` / `BGM`):** Synthesized unique `.ogg` chiptune soundtracks for the Menu plus Levels 1–6 & Endless Mode alongside an independent music mute toggle across the Menu, HUD, and Pause screens.
- Unified launcher with `CHASE` default camera, wet-brick neon marquee, Levels 4 (`Sandy Fingers Cove`) & 5 (`Club Velvet Wood`), 7x9 Custom Park Builder (`PARK BUILDER` + IRC sharing), 15 Hz Ghost Runs & Replay Theatre, 4-Skater Curling Rock Battle with Concentric House Ring, Revert 180 powerslides, Lip Axle Stalls, JSON Board Designer, IRC `#pbgf_*` matchmaking, SDL gamepads + HID haptics, and toggleable Red(L)/Green(R) 3D mode (`V` / `--ultra`).

---

## [0.4.0] — 2027-01-01
### Added
- New Year's Eve stereoscopic **Red(L)/Green(R) 3D** edition (`v0.4.0-ultra-3d`), desktop `.desktop` integration, and Python wheel/sdist packaging.

---

## [0.3.x] — Beta 3 / Beta 3 SE
### Added
- **Level 1 (`Snaking Hangers`):** Living-room 24-pack tray, brick plane, popsicle ramp, and white plastic hanger.
- **Level 2 (`Even Leftiers: Shed Bar`):** Bar counter, tap handles, hex-nut ramp, Red & Green IPAs, sparkling wine, and overhead bikini drop surprises.
- **Level 3 (`Down the Glass Shaft`):** Glass mall escalator downhill atrium.
- Android 15/16 16 KB page-size ELF alignment and SDL2 GPU compositor (`arm64-v8a` + `armeabi-v7a`).
