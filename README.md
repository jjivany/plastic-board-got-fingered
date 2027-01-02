# Plastic Board Got Fingered (PBGF) — Version 6.0

A playable 3D Python + Pygame-CE / Pygbag / Android touch-sports fingerboarding parody combining late-80s tool shed bar humor (**The Tool Shed Guy**), street & transition combo chains, a neon alley dive-bar aesthetic (`OPEN LATE 2027`), and a shared story universe with *WinCurl 3* cameos.

> **Always Free & Open Source — GNU GPLv3 (`GPL-3.0-or-later`)**
> *Plastic Board Got Fingered* is and will **always be free as in freedom and free as in beer**. No paywalls, no ads, no DRM, and no lock-in. See [LICENSE](LICENSE).

---

## Quick Play & Installation

| Target | Link / Command | Notes |
| --- | --- | --- |
| **GitHub Pages (Instant Web)** | https://jjivany.github.io/plastic-board-got-fingered/ | Live Pygbag WebAssembly build (desktop & 2-finger mobile touch) |
| **itch.io** | https://jayjayivanygmailcom.itch.io/plastic-board-got-fingered | Cross-platform storefront & Web HTML5 / Desktop / APK channels |
| **GitHub Releases** | https://github.com/jjivany/plastic-board-got-fingered/releases | Standalone Linux, Windows `.exe`, macOS `.zip`, Android `.apk`, iOS `.ipa`, `.whl` |
| **PyPI (`pip`)** | `pip install plastic-board-got-fingered` | Launches via `plasticboard` (or `plasticboard --ultra` for 3D glasses mode) |
| **Changelog** | [CHANGELOG.md](CHANGELOG.md) | Version-by-version history through `v0.6.0` |

### Run From Source
```bash
/home/jason/wincurl/.venv/bin/python main.py          # Unified Launcher (Chase camera default)
/home/jason/wincurl/.venv/bin/python main.py --ultra  # Boot with Red(L)/Green(R) Stereoscopic 3D enabled
```

---

## What's New in Version 6.0 (`v0.6.0`)

- **PBGF / Tool Shed Bar Identity & "The Tool Shed Guy":** Simplified the main branding cleanly to **Plastic Board Got Fingered (PBGF)** with **PBGF Tool Shed Bar** venue signage (`OPEN LATE 2027`) and renamed the signature mascot/preset/bot (`The Tool Shed Guy`, `TOOL SHED GUY 87`, `Tool Shed Guy Bot`, `PB_ToolShedGuy`, `MY SHED BAR`).
- **Original PBGF Crew + *WinCurl 3* Cameos:** Original bosses lead the Story Career Tour (`Griptape Gord`, `Lefty Vic`, `Roxanne Velvet`, `Sunny Slick & The Tool Shed Guy`, `DJ Vinyl Tap`) while *WinCurl 3* characters (`Ashburn` and `Poly Mer`) appear as brief guest cameos.
- **Persistent Music-Only Mute (`B` / `BGM`) & 7 Procedural Chiptunes:** Each stage and the main menu now have distinct procedural 8-bit chiptunes (`theme_menu` + 6 level/turbo tracks). Press `B` or click `BGM: ON/OFF` in the Menu, HUD, or Pause overlay to mute music while keeping sound effects active — now saved across launches to `~/.config/plastic_board_got_fingered/audio_prefs.json`.
- **Tour Mode & B.O.A.R.D. Duel Crash Fixes:** Fixed `BoardMatchManager.step(...)` network argument handling and `CareerTourManager.check_goal(...)` score tracking (`board.total_score`), added `HeatCompManager.comp_finished`, and ensured Heat 3 progression and retries carry the active Career stop cleanly.
- **Trusted Publishing Workflow + Improved Documentation:** Added `.github/workflows/publish-pypi.yml`, updated Android (`version = 0.6.0`, `android.numeric_version = 12`, 16 KB page aligned) & iOS CI release targets (`v0.6.0`), bumped board/ghost serialization to `v6`, and expanded documentation (`README.md` + `CHANGELOG.md`).

---

## Skateparks (`1–6` & Endless)

| # | Park (`LEVEL_ID`) | Setting & Highlights | Chiptune Soundtrack |
| --- | --- | --- | --- |
| 1 | `Snaking Hangers` (`snaking_hangers`) | Living-room 24-pack tray, brick plane, popsicle ramp & white plastic hanger | `124 BPM` Attic Skate-Punk (`C5 - G5 - Am - F`) |
| 2 | `Even Leftiers: Shed Bar` (`shed_bar`) | Tap handles, hex-nut ramp, Red & Green IPAs, sparkling wine & overhead bikini drops | `114 BPM` Shed Bar Boogie Blues (`A7 - D7 - E7 - A7`) |
| 3 | `Down the Glass Shaft` (`glass_escalator`) | Neon mall glass escalator concourse, twin escalator banks & chrome spine | `120 BPM` Neon Mall Atrium Synth (`E Dorian`) |
| 4 | `Sandy Fingers Cove` (`beach_sandbox`) | Lifeguard tower, pink flamingo float, sculpted bikini lounge, Tiki Bar, oil slick & surf ramp | `132 BPM` Surf-Rock Calypso (`F - Bb - C - G`) |
| 5 | `Club Velvet Wood` (`indoor_lounge`) | Twin 10-segment maple halfpipes, disco mirror ball pole, velvet rails & leather funbox | `126 BPM` Disco Electro (`F#m` four-on-the-floor) |
| 6 | `Custom Shed Park` (`custom_park`) | 7x9 modular custom park built in `PARK BUILDER` & shareable via IRC | `142 BPM` Turbo Pixel Shred (`Am` arcade lead) |
| - | `Booze Boulevard` (`endless_downhill`) | Procedural endless downhill gauntlet dodging barrels, cones & ramp gaps | `142 BPM` Turbo Pixel Shred (`Am` arcade lead) |

*(Menu runs `theme_menu`: `96 BPM` 2027 PBGF Tool Shed Bar Chillwave in `Dm7 - G7 - Bbmaj7 - A7`.)*

---

## Game Modes

- **`PLAY: SNAKE RUN (90s)`**: Timed 90-second high-score trick run.
- **`ENDLESS`**: Procedural downhill endless skating on *Booze Boulevard*.
- **`CAREER TOUR`**: 5-stop championship (`STOP 1: OTTOMAN HEAT`, `STOP 2: LEFTIER'S SHED DUEL`, `STOP 3: ESCALATOR DROP`, `STOP 4: SANDY HEAT FINALS`, `STOP 5: VELVET ROCK FINALE`) with atomic trophy persistence.
- **`3-HEAT COMP`**: Three-heat competition judged against simulated rival runs.
- **`LINE GOALS`**: Park-specific trick and objective challenges.
- **`FREE SKATE`**: Unlimited sandbox sessions for trick exploration and hologram ghost runs.
- **`ROCK BATTLE`**: 4-skater offline arena battle with orbiting granite curling stones and a shifting concentric Curling House Ring (`HOUSE SHOT!`).
- **`B.O.A.R.D. DUEL`**: Head-to-head trick callout match against AI (`Tool Shed Guy Bot` / roster bosses) or networked peers.
- **`IRC ONLINE`**: Live Rizon IRC (`irc.rizon.net:6667`, `#pbgf_*` channels) lobby browser, room host/join, `B.O.A.R.D.` duels, Freeskate, and Curling Rock Battle.
- **`BOARD DESIGNER`**: Customize deck color, ply color, grip style/color, board graphic, truck finish, wheel color, and stat tune (`BALANCED`, `POP MONSTER`, `GREASED LIGHTNING`, `MAGNET GRIP`).
- **`PARK BUILDER`**: 7x9 grid editor with templates (`MY SHED BAR`, `CURLING HOUSE JAM`, `BIKINI QUARTERBOWL`), up to 18 rotated pieces (`Kicker`, `Funbox`, `Coping Rail`, `Bikini Pop-Pad`, `IPA Pylon`, `Curling House`, `Oil Slick`), live playtest, and `SHARE IRC`.
- **`REPLAY THEATRE`**: 15 Hz keyframe recorder & Hologram Ghost playback (`0.5x`, `1.0x`, `2.0x` speed + timeline scrubbing).
- **`STORY & HELP`**: Original cast lore, *WinCurl 3* cameos, and control reference.

---

## Controls

### Touch (Mobile / Tablet / Touchscreens)
- **2-Finger Carve:** Drag two fingers together to push and carve, twist to steer/shuvit, flick up fast to Ollie, flick sideways in air for Kickflip/Heelflip.
- **On-Screen Pads (`T` toggles):** `MANUAL`, `SHUVIT`, `KICKFLIP`, `OLLIE`, plus central `USE ITEM` during Rock Battle.

### Gamepad (Universal SDL / HID + Haptics)
- **Left Stick / Trackpad / D-Pad:** Carve & push
- **`A` / `RT`:** Ollie
- **`X` / `RB`:** Kickflip *(or fire Rock Battle item)*
- **`Y` / `LB`:** Heelflip
- **`B`:** Shuvit
- **`LT`:** Manual
- **`Back` / `Select`:** Cycle camera (`CHASE` / `CORNER` / `DIORAMA`)
- **`Guide` / `R3`:** Toggle Red(L)/Green(R) 3D Glasses
- **`Start`:** Pause

### Keyboard
| Keys | Action |
| --- | --- |
| `WASD` / `Arrow Keys` | Push, carve & steer |
| `Space` | Charge & Ollie |
| `Q` / `J` | Kickflip |
| `E` / `L` | Heelflip |
| `R` / `K` | Pop Shuvit |
| `Z` | Revert 180 powerslide (grounded) |
| `Shift` / `M` | Manual balance |
| `F` | Toggle Lefty / Southpaw Stance (`1.5x` score multiplier) |
| `G` / `Enter` | Use Curling Rock Battle item |
| `B` | Toggle **Music-Only Mute** (`BGM: ON/OFF`, keeps SFX active) |
| `1–6` | Quick-switch Skateparks 1–6 |
| `C` | Cycle camera (`CHASE`, `CORNER`, `DIORAMA`) |
| `V` | Toggle Red(L)/Green(R) Stereoscopic 3D |
| `[` / `]` | Adjust 3D stereo separation depth |
| `T` | Toggle on-screen touch pads |
| `X` | Reset board |
| `Esc` / `P` | Pause |

---

## Configuration & Save Files

On Linux/macOS/Windows desktop builds, user saves live under `~/.config/plastic_board_got_fingered/` (and `ANDROID_PRIVATE` on Android; in-memory on Web):
- `board_custom.json` — Active customized deck/trucks/wheels/tune JSON profile (`version: 6`)
- `career_save.json` — 5-Stop Career Tour unlocked stops and trophy best scores
- `custom_park.json` — 7x9 Custom Shed Bar park layout
- `ghost_best_<level_id>.json` — Best run 15 Hz keyframe ghost replays (`v: 6`)
- `audio_prefs.json` — Persistent music-only mute preference (`music_muted`)

---

## Packaging & CI Workflows

- **Assets generator:** `/home/jason/wincurl/.venv/bin/python build_assets.py` (re-synthesizes all `.ogg` SFX/chiptunes into `assets/` and renders `icon.png`).
- **Python package (PyPI):** `python -m build && twine check dist/*` using [pyproject.toml](pyproject.toml) and [MANIFEST.in](MANIFEST.in); automated OIDC workflow in [.github/workflows/publish-pypi.yml](.github/workflows/publish-pypi.yml).
- **Web (GitHub Pages & itch.io HTML5):** Pygbag build patched via `prepare_web_build.py` (desktop WebAssembly + touch CSS).
- **Desktop & Mobile Builds:** PyInstaller onefile specs in [.github/workflows/itch-release.yml](.github/workflows/itch-release.yml), Buildozer Android APK config in [buildozer.spec](buildozer.spec) (`arm64-v8a` + `armeabi-v7a`, 16 KB page aligned), and iOS IPA pipeline in [.github/workflows/build-ios.yml](.github/workflows/build-ios.yml).
