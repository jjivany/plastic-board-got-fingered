# Plastic Board Got Fingered — Version 5.0 (Tool Dude Cyber Lounge Edition)

A playable 3D Python + Pygame-CE / Pygbag / Android touch-sports fingerboarding parody built around Tool Dude late-80s lounge humor, street combo chains, a cyberpunk neon dive-bar aesthetic, and a shared story universe with *WinCurl 3*.

**Always Free & Open Source (GPLv3):** *Plastic Board Got Fingered* is and will **always be licensed under the GNU General Public License v3.0 (GPLv3+)** — **free as in freedom and free as in beer**. Read [LICENSE](LICENSE) for full terms.

- **Install via pip (`v0.5.0`)**: `pip install plastic-board-got-fingered` (run `plasticboard`)
- **Play Online (GitHub Pages)**: https://jjivany.github.io/plastic-board-got-fingered/
- **itch.io Page**: https://jayjayivanygmailcom.itch.io/plastic-board-got-fingered
- **PyPI Package**: https://pypi.org/project/plastic-board-got-fingered/
- **Source Repository**: https://github.com/jjivany/plastic-board-got-fingered

## What's New in Version 5.0
- **"Tool Dude / Tool Shed Guy" Parody Pass**: Rebranded the late-80s lounge mascot & default online persona (`TOOL DUDE 87`, `Tool Dude Bot`, `PB_ToolDude`, `Tool Shed Guy`) tying directly into *WinCurl 3*'s Shed Bar lore with zero third-party IP name-drops.
- **5-Stop Story Career Tour (`TOUR`)**: Progressive 5-stage championship across Levels 1–5 featuring original PBGF bosses (`Griptape Gord`, `Lefty Vic`, `Roxanne Velvet`, `Sunny Slick & Tool Dude`, and `DJ Vinyl Tap` with brief *WinCurl 3* cameos from `Ashburn` and `Poly Mer`) and atomic trophy persistence (`career_save.json`).
- **7 Unique Chiptune Soundtracks + Music-Only Mute (`B` / `BGM`)**: Custom procedural 8-bit chiptunes for the Menu (`96 BPM Chillwave`) and every stage (`Atrium Dorian Synth`, `Skate-Punk`, `Shed Boogie Blues`, `Surf-Rock Calypso`, `Disco Electro`, and `Turbo Pixel Shred`), with an independent **Music Mute (`B` key or `BGM` button in Menu/HUD/Pause)** that keeps SFX active.
- **7x9 Modular Custom Park Builder (`PARK BUILDER`)**: Build, rotate, template-load (`MY SHED LOUNGE`, `CURLING HOUSE JAM`, `BIKINI QUARTERBOWL`), and skate up to 18 interactive 3D obstacles (`Kicker`, `Funbox`, `Coping Rail`, `Bikini Pop-Pad`, `24oz IPA Pylon`, `Curling House`, `Suntan Oil Pool`), saved atomically to `custom_park.json` and shareable live over IRC (`SHARE IRC`).
- **Ghost Runs & 3D Replay Theatre (`REPLAY THEATRE`)**: 15 Hz keyframe recorder & interpolator (`ghost_best_<park>.json`) letting you race against your own translucent cyan Hologram Ghost or review best runs in Replay Theatre (`0.5x` / `1.0x` / `2.0x` speed, scrub bar, camera switching).
- **4-Skater Curling Rock Battle + Bullseye House Ring**: Offline Rock Battle pits you against 3 AI rivals simultaneously while contesting a shifting **Curling House Ring** (`HOUSE SHOT! +250 +SHIELD`) with real stone-impact SFX.
- **Revert Powerslides, Lip Axle Stalls & Dynamic Music Vibes**: Tap `Z` for grounded 180-deg Reverts (`Revert! +120`), balance slow coping landings into **Lip Axle Stalls (`+240`)**, and enjoy per-level dynamic synth bass vibes & trophy fanfare audio.
- **Cyberpunk Neon Sign, Unified Hub, Endless Mode & SDL Gamepads**: Wet-brick glass-tube marquee (`OPEN LATE 2027`), 6-park selector tabs (`1-6`), `CHASE` default camera, JSON Board Designer, IRC matchmaking, universal SDL gamepads + HID haptics, and toggleable **Red(L)/Green(R) 3D Glasses** (`V`).

## Run Locally
```bash
/home/jason/wincurl/.venv/bin/python main.py          # Unified Launcher (Chase default cam)
/home/jason/wincurl/.venv/bin/python main.py --ultra  # Optional CLI boot with Red(L)/Green(R) 3D on
```

## Game Modes & Levels
- **Levels 1–6**:
  1. `Snaking Hangers`: 24-pack tray, brick plane, popsicle ramp & white plastic hanger.
  2. `Even Leftiers: Shed Bar`: Tap handles, hex-nut ramp, Red & Green IPAs, sparkling wine, and overhead bikini drop surprises.
  3. `Down the Glass Shaft`: Glass mall escalator concourse, twin escalator banks, and chrome spine.
  4. `Sandy Fingers Cove`: Lifeguard tower, pink flamingo float, sculpted bikini beach lounge, Tiki Bar, suntan oil slick, and surf ramp.
  5. `Club Velvet Wood`: Twin 10-segment maple halfpipes, disco mirror ball pole, VIP velvet rails, and leather backseat funbox.
  6. `Custom Shed Park`: Build your own 7×9 modular park in `PARK BUILDER` and share via IRC.
- **Playable Modes**: `SNAKE RUN (90s)`, `ENDLESS DOWNHILL` (`Booze Boulevard`), `CAREER TOUR` (`5 Stops`), `3-HEAT COMP`, `LINE GOALS`, `FREE SKATE`, `ROCK BATTLE`, `B.O.A.R.D. DUEL`, `IRC ONLINE`, `BOARD DESIGNER`, `PARK BUILDER`, `REPLAY THEATRE`, and `STORY & HELP`.

## Controls
- **2-Finger Carve (Touch)**: Drag two fingers together to push/carve, twist to steer/shuvit, flick up fast to Ollie, flick sideways in air to Kickflip/Heelflip.
- **Gamepad (SDL / HID)**: Left Stick / Trackpad / D-Pad carve & push, `A` or `RT` Ollie, `X` or `RB` Kickflip / Use Curling Rock Item, `Y` or `LB` Heelflip, `B` Shuvit, `LT` Manual, `Back/Select` Camera, `Guide/R3` 3D R/G Toggle, `Start` Pause.
- **Keyboard**: `WASD`/Arrows carve & push, `Space` Ollie, `Q/J` Kickflip, `E/L` Heelflip, `R/K` Shuvit, `Z` Revert 180, `G/Enter` Use Rock Battle Item, `Shift/M` Manual, `F` Lefty (`1.5x`), `B` Mute Music ONLY (keeps SFX), `1-6` Park Select, `C` Camera, `V` 3D R(L)/G(R), `[`/`]` 3D depth, `T` toggle touch pads, `X` reset.

## License
GNU General Public License v3.0 or later ([GPL-3.0-or-later](LICENSE)). **Free as in freedom and free as in beer — always.**
