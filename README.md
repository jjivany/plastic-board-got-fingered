# Plastic Board Got Fingered

A playable 3D Python + Pygame-CE / Pygbag / Android touch sports fingerboarding game built around tongue-in-cheek DIY household skateparks.

**Always Free & Open Source (GPLv3):** *Plastic Board Got Fingered* is and will **always be licensed under the GNU General Public License v3.0 (GPLv3+)** — **free as in freedom and free as in beer**. Read [LICENSE](LICENSE) for full terms.

- **Install via pip (Ultra Special Edition `v0.4.0`)**: `pip install plastic-board-got-fingered` (run `plasticboard` for 2D default or `plasticboard-ultra` for 3D R/G on launch)
- **Ultra Special Edition APK (`v0.4.0-ultra-3d` — Stereoscopic Red(L)/Green(R) 3D + Android 15/16 16 KB Page-Size Aligned + GPU 60 FPS + Levels 1, 2 & 3 + Leftier's Bar Surprises & Hacks)**: [plasticboard_latest.apk](plasticboard_latest.apk) • [GitHub Releases](https://github.com/jjivany/plastic-board-got-fingered/releases)
- **Play Online (GitHub Pages)**: https://jjivany.github.io/plastic-board-got-fingered/
- **itch.io Page**: https://jayjayivanygmailcom.itch.io/plastic-board-got-fingered
- **PyPI Package**: https://pypi.org/project/plastic-board-got-fingered/
- **Source Repository**: https://github.com/jjivany/plastic-board-got-fingered

## Ultra Special Edition — Virtual Boy Style Red (L) / Green (R) 3D
- **Start in 2D by Default, Toggle 3D Anytime**: Every platform (Desktop, Web, Android APK, iOS) launches in standard 2D and lets you switch to **Stereoscopic Red(L)/Green(R) Anaglyph 3D** anytime via the **`3D R(L)/G(R)`** menu/HUD pill or by pressing **`V`** (or launch with `plasticboard-ultra` / `--ultra` / `ultra_special_edition.py` to boot directly into 3D).
- **Adjustable Depth & Lens Check**: Press **`[`** / **`]`** (or **`-`** / **`=`**) to dial stereo pop-out strength from **`45%`** to **`220%`**, with pure Red `L ●` and Green `R ●` calibration dots on the stereo pill and luminance-balanced UI across both lenses.

## Levels
### Level 1: "Snaking Hangers"
- **Hangar Gap**: Gap clean over the center **LEGO Twin-Prop Airplane** on the `supercoloring.com/masks` Bird-Beak sheet.
- **Red Lid Drop**: Wallride or transfer onto the top-left **Red Canister Lid** (with tan adhesive smear).
- **Flame Stick 50-50**: Grind the mid-right red-marker **Popsicle-Stick Rail**.
- **Glue-Seam Air**: Launch high off the 15-slat **"Ramp for finger boarding"** popsicle-stick double ramp.
- **Snaking The Hanger**: Grind or gap the protruding bottom-left **White Plastic Hanger** over the stitched black leather ottoman.

### Level 2: "Even Leftiers: Shed Bar"
- **Stiff Pour Boardslide**: Grind the twin wooden beer tap handles taped across empty tuna cans.
- **Busting a Nut**: Grind or launch high off the sloped blue organizer lid's brass hex-nut & lag-bolt spine (*"Even Leftier Shed Bar"*).
- **Clean Pullover**: Gap or grind the center **PVC elbow & greasy red shop rag** over the hardware catalog sheet.
- **Red Cap Stall**: Wallride atop the top-left red-capped lubricant spray can.
- **Back-Pocket Snaker**: Grind or gap the protruding **chrome box-end wrench** off the plywood workbench edge while avoiding the sticky bar spill mat.
- **Even Leftier Stance (`[LEFTY]` / `F`)**: Toggle Left-Handed / Southpaw stance for a **1.5x** point multiplier on every trick!
- **Beta 3 SE Surprises & Bar Props**: Pop the emerald **Sparkling Wine (`BUBBLY`)** bottle for a champagne fizz jet boost, bump and bridge-grind the twin **IPA Tallboy Cans (`HOP-SLAM` & `LEFTY HAZY`)**, clink the **Keith's-style Pale Ale** bottle & popped gold crown cap, and hit the **Falling 3D Bikini Top** (drops automatically ~14s in or via HUD/hotkey) for `"SECOND BASE BOING!"` cushion bounces and grindable halter straps!
- **Surprises & Hacks Menu (`[HACKS]` / `H`, `B`, `1`–`8`)**: Open the touch-friendly **HACKS** overlay (HUD top-right or Pause menu) for instant bar surprises (`DROP BIKINI TOP`, `POP SPARKLING WINE`, `SHED PARTY BOMB!`, `TRICK STORM! +2500`) and persistent cheats (`MOON GRAV`, `TURBO SHED`, `MAGNET RAIL`, `ZERO BAIL 3X`).

### Level 3: "Down the Glass Shaft"
- **Rubbing the Rubber**: Lock into long downhill boardslides on the black rubber escalator handrails across Flight 1 or Flight 2.
- **Gap the Shaft**: Ollie cross-lane over the brushed-steel center spine and brass dome skate-stoppers.
- **Slippery When Wet**: Launch clean over the mid-level mezzanine's yellow **WET FLOOR** A-frame sign.
- **Wrong-Way Thrust**: Carve against or grind along the upward-moving amber **UP Escalator** lane for reverse conveyor risk.
- **Deep End Drop**: Bomb Flight 2 off the chrome comb-plate kicker into the Food Court marble atrium, turquoise fountain planter rim, and **Atrium Express Lift** loop pad.

## Install & Run via pip
```bash
pip install plastic-board-got-fingered
plasticboard        # Standard 2D (press V or tap HUD pill for 3D R/G)
plasticboard-ultra  # Ultra Special Edition (boots directly in 3D R/G)
```

Or run directly from a cloned checkout:
```bash
/home/jason/wincurl/.venv/bin/python main.py          # 2D default
/home/jason/wincurl/.venv/bin/python main.py --ultra  # 3D R(L)/G(R) on launch
```

## Build Android APK (Buildozer)
```bash
source /home/jason/wincurl/.venv/bin/activate
buildozer android debug
```

## Hybrid Touch & Desktop Controls
- **2-Finger Touch (Touchgrind)**: Drag two fingers to push/carve, twist to steer/shuvit, flick up fast to Ollie, flick sideways in air to Kickflip/Heelflip.
- **1-Finger / Mouse Hybrid**: Drag anywhere to steer/push relative to camera, swipe up to Ollie, swipe sideways in air to Flip, or tap corner `[OLLIE]`, `[KICKFLIP]`, `[SHUVIT]`, `[MANUAL]` pads and `[LEFTY]` HUD toggle.
- **Keyboard**: `WASD`/Arrows carve & push, `Space` charge & Ollie, `Q`/`J` Kickflip, `E`/`L` Heelflip, `R`/`K` Pop Shuvit, `Shift`/`M` Manual, `F` Lefty Stance (`1.5x`), `C` switch Camera (`DIORAMA` / `CHASE` / `CORNER`), `V` toggle 3D R(L)/G(R), `[` / `]` adjust 3D depth, `T` toggle touch pads, `X` quick reset.

## License
GNU General Public License v3.0 or later ([GPL-3.0-or-later](LICENSE)). **Free as in freedom and free as in beer — always.**
