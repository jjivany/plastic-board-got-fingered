"""Version 7.0 responsive modal screens, public IRC chat, & Tool Shed Bar UI helpers for PBGF."""

import math
import random
import pygame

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
    resolve_board_palette,
)
from career_mode import TOUR_STOPS
from ghost_replay import ghost_summary
from park_builder import (
    GRID_COLS,
    GRID_ROWS,
    MAX_PIECES,
    PARK_TEMPLATES,
    PIECE_ORDER,
    PIECE_TYPES,
)
from ui_helpers import IS_MOBILE, draw_glass_rect, draw_outlined_text
from universe_lore import CHEEKY_ANNOUNCEMENTS, SHARED_UNIVERSE_CHAPTERS


def _blit_radial_wash_rgb(surf, center, rx, ry, rgb, strength=0.36):
    """Premultiplied exponential atmospheric bloom with zero concentric banding."""
    sz = 48
    dot = pygame.Surface((sz, sz))
    half = (sz - 1) * 0.5
    for py in range(sz):
        dy = (py - half) / half
        for px in range(sz):
            dx = (px - half) / half
            r2 = dx * dx + dy * dy
            if r2 < 1.0:
                fall = math.exp(-3.6 * r2) * (1.0 - r2) * strength
                dot.set_at((px, py), (min(255, int(rgb[0] * fall)), min(255, int(rgb[1] * fall)), min(255, int(rgb[2] * fall))))
    glow = pygame.transform.smoothscale(dot, (rx * 2, ry * 2))
    surf.blit(glow, (center[0] - rx, center[1] - ry), special_flags=pygame.BLEND_RGB_ADD)


def _draw_neon_glow_text(surf, font, text, plasma_col, gas_col, bloom_col, center, scale_pulse=1.0):
    """Render realistic glass-tube neon lettering with atmospheric halo and bright plasma filament."""
    x0, y0 = center
    b_surf = font.render(text, True, bloom_col)
    a_far = int(34 * scale_pulse)
    a_mid = int(125 * scale_pulse)
    for ox, oy in ((-6, 0), (6, 0), (0, -4), (0, 4), (-3, -3), (3, 3)):
        g = b_surf.copy()
        g.set_alpha(a_far)
        surf.blit(g, g.get_rect(center=(x0 + ox, y0 + oy)))
    g_surf = font.render(text, True, gas_col)
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        g = g_surf.copy()
        g.set_alpha(a_mid)
        surf.blit(g, g.get_rect(center=(x0 + ox, y0 + oy)))
    draw_outlined_text(surf, font, text, plasma_col, (10, 8, 16), center=(x0, y0), offset=2)


def _get_header_brick_bg(game, rect):
    key = (rect.width, rect.height, game.stereo_rg)
    cache = getattr(game, "_header_bg_cache", None)
    if cache is not None and cache[0] == key:
        return cache[1]
    w, h = rect.width, rect.height
    c = game._ui_c
    bg = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(bg, c((12, 9, 18, 236)), (0, 0, w, h), border_radius=24)

    # Wet alleyway cinderbrick courses & steel neon rack bars
    for y in range(18, h - 14, 24):
        pygame.draw.line(bg, c((26, 18, 36, 220)), (16, y), (w - 16, y), 2)
        off = 28 if (y // 24) % 2 else 0
        for x in range(20 + off, w - 20, 56):
            pygame.draw.line(bg, c((22, 15, 30, 200)), (x, y), (x, min(h - 14, y + 24)), 2)

    for rx in (122, w - 122):
        pygame.draw.line(bg, c((34, 36, 46, 235)), (rx, 14), (rx, h - 14), 7)
        pygame.draw.line(bg, c((62, 68, 84, 190)), (rx - 2, 14), (rx - 2, h - 14), 2)
    for ry in (84, 148):
        pygame.draw.line(bg, c((22, 20, 32, 230)), (20, ry), (w - 20, ry), 4)

    # Subtle angled wet sheen reflections
    for sx in range(44, w - 30, 72):
        pygame.draw.line(bg, c((120, 180, 240, 16)), (sx, 14), (sx - 28, h - 14), 2)

    # Premultiplied wall-wash bloom baked onto brick behind the neon tubes
    cx = w // 2
    _blit_radial_wash_rgb(bg, (cx, 84), 255, 56, c((255, 118, 22)), 0.34)
    _blit_radial_wash_rgb(bg, (cx, 150), 265, 62, c((22, 214, 255)), 0.32)
    _blit_radial_wash_rgb(bg, (74, 110), 66, 56, c((0, 212, 255)), 0.30)
    _blit_radial_wash_rgb(bg, (w - 74, 110), 66, 56, c((255, 42, 168)), 0.32)

    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, w, h), border_radius=24)
    bg.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    game._header_bg_cache = (key, bg)
    return bg


def draw_neon_2027_header(target, game, rect):
    """Draw realistic wet brick glass-tube neon sign (PBGF Tool Shed Bar)."""
    c = game._ui_c
    t_sec = game.t_sec
    pulse = 0.88 + 0.12 * math.sin(t_sec * 4.4)
    flicker = 0.98 if math.sin(t_sec * 27.0) > -0.84 else 0.72
    p_eff = pulse * flicker

    target.blit(_get_header_brick_bg(game, rect), rect.topleft)

    # Outer realistic bent-glass perimeter tubes (diffuse outer magenta + white-hot core + cyan inner rail)
    pink_halo = c((int(255 * p_eff), 28, int(148 * p_eff)))
    pink_core = c((255, 214, 238))
    cyan_tube = c((42, int(238 * pulse), 255))
    pygame.draw.rect(target, pink_halo, rect.inflate(-2, -2), 6, border_radius=24)
    pygame.draw.rect(target, pink_core, rect.inflate(-6, -6), 2, border_radius=22)
    pygame.draw.rect(target, cyan_tube, rect.inflate(-16, -16), 2, border_radius=19)

    # Transformer electrode boots & rubber tube standoffs at corners
    b_len = 24
    for sx, sy, dx, dy in (
        (rect.left + 8, rect.top + 8, 1, 1),
        (rect.right - 8, rect.top + 8, -1, 1),
        (rect.left + 8, rect.bottom - 8, 1, -1),
        (rect.right - 8, rect.bottom - 8, -1, -1),
    ):
        pygame.draw.circle(target, (10, 10, 14), (sx, sy), 7)
        pygame.draw.line(target, cyan_tube, (sx, sy), (sx + dx * b_len, sy), 3)
        pygame.draw.line(target, cyan_tube, (sx, sy), (sx, sy + dy * b_len), 3)
        pygame.draw.circle(target, c((255, 224, 96)), (sx + dx * 10, sy + dy * 10), 2)

    cx = rect.centerx
    sub_strip = "OPEN LATE 2027  •  PBGF TOOL SHED BAR"
    top_pill = pygame.Rect(cx - 245, rect.top + 16, 490, 28)
    pygame.draw.rect(target, c((28, 12, 36)), top_pill, border_radius=12)
    pygame.draw.rect(target, pink_halo, top_pill, 1, border_radius=12)
    st_s = game.font_xs.render(sub_strip, True, c((255, 206, 236)))
    target.blit(st_s, st_s.get_rect(center=top_pill.center))

    # Realistic multi-pass glass-tube neon lettering
    _draw_neon_glow_text(
        target,
        game.font_title,
        "PLASTIC BOARD",
        c((255, 250, 224)),
        c((255, 196, 42)),
        c((255, 86, 12)),
        (cx, rect.top + 84),
        p_eff,
    )
    _draw_neon_glow_text(
        target,
        game.font_title,
        "GOT FINGERED",
        c((232, 254, 255)),
        c((38, 234, 255)),
        c((255, 32, 152)),
        (cx, rect.top + 150),
        p_eff,
    )

    # Glass-tube cocktail martini neon ornament on right with black electrode caps
    mx0, my0 = rect.right - 74, rect.top + 96
    pygame.draw.polygon(target, pink_halo, [(mx0 - 17, my0 - 10), (mx0 + 17, my0 - 10), (mx0, my0 + 15)], 5)
    pygame.draw.polygon(target, pink_core, [(mx0 - 17, my0 - 10), (mx0 + 17, my0 - 10), (mx0, my0 + 15)], 2)
    pygame.draw.line(target, pink_halo, (mx0, my0 + 15), (mx0, my0 + 35), 4)
    pygame.draw.line(target, pink_core, (mx0, my0 + 15), (mx0, my0 + 35), 1)
    pygame.draw.line(target, pink_halo, (mx0 - 12, my0 + 35), (mx0 + 12, my0 + 35), 4)
    for ep in ((mx0 - 17, my0 - 10), (mx0 + 17, my0 - 10), (mx0, my0 + 15), (mx0 - 12, my0 + 35), (mx0 + 12, my0 + 35)):
        pygame.draw.circle(target, (10, 8, 14), ep, 3)
    pygame.draw.circle(target, c((255, 48, 78)), (mx0 + 5, my0 - 4), 4)

    # Left side bent-glass neon plastic fingerboard ornament (zero third-party marks)
    tx0, ty0 = rect.left + 74, rect.top + 110
    pygame.draw.rect(target, cyan_tube, (tx0 - 30, ty0 - 12, 60, 24), 4, border_radius=10)
    pygame.draw.rect(target, c((232, 254, 255)), (tx0 - 29, ty0 - 11, 58, 22), 1, border_radius=10)
    pygame.draw.circle(target, c((255, 206, 56)), (tx0 - 16, ty0 + 14), 5)
    pygame.draw.circle(target, c((255, 206, 56)), (tx0 + 16, ty0 + 14), 5)

    # Live randomized PBGF x WinCurl 3 ticker line
    if not hasattr(game, "_quote_offset"):
        game._quote_offset = random.randrange(len(CHEEKY_ANNOUNCEMENTS))
    q_idx = (game._quote_offset + int(t_sec // 5.5)) % len(CHEEKY_ANNOUNCEMENTS)
    quip = f'"{CHEEKY_ANNOUNCEMENTS[q_idx]}"'
    q_surf = game.font_xs.render(quip, True, c((214, 232, 248)))
    target.blit(q_surf, q_surf.get_rect(center=(cx, rect.top + 196)))


def _ui_bounds(W, max_w=960):
    ui_w = min(W, max_w)
    ux0 = (W - ui_w) // 2
    return ui_w, ux0, W // 2


def draw_designer_screen(target, game):
    """Draw WinCurl-3 style JSON Board Designer + live spinning 3D preview."""
    c = game._ui_c
    W, H = game.canvas_w, game.canvas_h
    uw, ux0, cx = _ui_bounds(W)
    panel = pygame.Rect(ux0 + 40, 42, uw - 80, H - 84)
    draw_glass_rect(target, panel, c((18, 14, 34, 240)), border_radius=26, dark_mode=True)
    pygame.draw.rect(target, c((255, 64, 168)), panel.inflate(-4, -4), 2, border_radius=24)

    draw_outlined_text(target, game.font_lg, "BOARD DESIGNER (JSON)", c((255, 228, 96)), c((12, 10, 22)), center=(cx, 90), offset=2)

    cfg = game.board_cfg
    pal = resolve_board_palette(cfg)

    # Live rotating 3D preview box at top
    prev_rect = pygame.Rect(ux0 + 88, 126, uw - 176, 300)
    draw_glass_rect(target, prev_rect, c((12, 10, 22, 255)), border_radius=20, dark_mode=True)
    game.renderer.render_board_preview(
        target,
        prev_rect.inflate(-8, -8),
        cfg,
        game.t_sec,
        stereo_rg=game.stereo_rg,
        stereo_strength=game.stereo_strength,
    )
    pygame.draw.rect(target, c((68, 234, 255)), prev_rect, 2, border_radius=20)
    tune_str = f"{pal['name']}  •  {pal['tune_name']}: {pal['tune_desc']}"
    ts_s = game.font_xs.render(tune_str, True, c((140, 248, 255)))
    target.blit(ts_s, ts_s.get_rect(center=(cx, prev_rect.bottom + 24)))

    # 9 interactive customizer attributes
    preset_names = [p["name"] for p in PRESET_PROFILES]
    cur_preset = cfg.get("name", preset_names[0])
    rows = [
        ("preset", "PRESET BUILD", cur_preset, None),
        ("deck_idx", "DECK LACQUER", DECK_COLORS[cfg["deck_idx"]][0], DECK_COLORS[cfg["deck_idx"]][1]),
        ("ply_idx", "WOOD PLY RIM", PLY_COLORS[cfg["ply_idx"]][0], PLY_COLORS[cfg["ply_idx"]][1]),
        ("grip_style", "GRIP PATTERN", cfg["grip_style"], None),
        ("grip_idx", "GRIP TAPE COLOR", GRIP_COLORS[cfg["grip_idx"]][0], GRIP_COLORS[cfg["grip_idx"]][1]),
        ("graphic", "BOTTOM GRAPHIC", cfg["graphic"], None),
        ("truck_idx", "TRUCK FINISH", TRUCK_FINISHES[cfg["truck_idx"]][0], TRUCK_FINISHES[cfg["truck_idx"]][1]),
        ("wheel_idx", "URETHANE WHEELS", WHEEL_COLORS[cfg["wheel_idx"]][0], WHEEL_COLORS[cfg["wheel_idx"]][1]),
        ("tune_idx", "STAT TUNE", STAT_TUNES[cfg["tune_idx"]][0], None),
    ]

    hitboxes = []
    ry = prev_rect.bottom + 54
    row_h = max(56, min(68, (H - ry - 150) // len(rows) - 8))
    step_y = row_h + 8

    for idx_r, (field, label, val_txt, swatch) in enumerate(rows):
        sel_row = (idx_r == game.designer_focus_row)
        r_full = pygame.Rect(ux0 + 88, ry, uw - 176, row_h)
        r_col = (52, 42, 84, 225) if sel_row else (32, 26, 52, 200)
        draw_glass_rect(target, r_full, c(r_col), border_radius=14, is_hovered=sel_row)
        if sel_row:
            pygame.draw.rect(target, c((72, 236, 255)), r_full, 2, border_radius=14)

        target.blit(game.font_sm.render(label, True, c((255, 212, 118))), (r_full.left + 22, r_full.centery - 14))
        if swatch is not None:
            sw_r = pygame.Rect(cx - 28, r_full.centery - 14, 32, 28)
            pygame.draw.rect(target, c(swatch), sw_r, border_radius=7)
            pygame.draw.rect(target, c((240, 240, 245)), sw_r, 2, border_radius=7)

        r_prev = pygame.Rect(r_full.right - 290, r_full.top + 6, 54, row_h - 12)
        r_next = pygame.Rect(r_full.right - 70, r_full.top + 6, 54, row_h - 12)
        for btn_r, sym in ((r_prev, "<"), (r_next, ">")):
            hov = (not IS_MOBILE) and btn_r.collidepoint(game.mouse_pos.x, game.mouse_pos.y)
            draw_glass_rect(target, btn_r, c((74, 88, 128)), border_radius=10, is_hovered=hov)
            draw_outlined_text(target, game.font_sm, sym, c((255, 255, 255)), c((12, 12, 20)), center=btn_r.center)

        v_s = game.font_xs.render(str(val_txt), True, c((235, 245, 255)))
        target.blit(v_s, v_s.get_rect(center=((r_prev.right + r_next.left) // 2, r_full.centery)))

        hitboxes.append(("row_prev", field, r_prev))
        hitboxes.append(("row_next", field, r_next))
        hitboxes.append(("row_focus", idx_r, r_full))
        ry += step_y

    # Bottom action bar
    bw = (uw - 200) // 2
    by = H - 128
    r_rand = pygame.Rect(ux0 + 88, by, bw, 70)
    r_save = pygame.Rect(ux0 + 88 + bw + 24, by, bw, 70)
    for act, lbl, bcol, rct in (
        ("RANDOM", "RANDOMIZE DECK", (164, 62, 198), r_rand),
        ("SAVE", "SAVE JSON & BACK", (46, 178, 118), r_save),
    ):
        hov = (not IS_MOBILE) and rct.collidepoint(game.mouse_pos.x, game.mouse_pos.y)
        draw_glass_rect(target, rct, c(bcol), border_radius=18, is_hovered=hov)
        draw_outlined_text(target, game.font_md, lbl, c((255, 255, 255)), c((14, 14, 24)), center=rct.center, offset=2)
        hitboxes.append((act, None, rct))

    game._screen_hitboxes = hitboxes


def draw_lore_screen(target, game):
    """Draw Shared WinCurl 3 x PBGF Story & Gamepad/Steam Controller / Touch guide."""
    c = game._ui_c
    W, H = game.canvas_w, game.canvas_h
    uw, ux0, cx = _ui_bounds(W)
    panel = pygame.Rect(ux0 + 42, 46, uw - 84, H - 92)
    draw_glass_rect(target, panel, c((18, 14, 34, 238)), border_radius=26, dark_mode=True)
    pygame.draw.rect(target, c((72, 236, 255)), panel.inflate(-4, -4), 2, border_radius=24)

    draw_outlined_text(target, game.font_lg, "SHARED UNIVERSE & CONTROLS", c((255, 224, 96)), c((12, 12, 22)), center=(cx, 98), offset=2)

    hitboxes = []
    tab_w = (uw - 220) // 2
    t1 = pygame.Rect(ux0 + 92, 138, tab_w, 58)
    t2 = pygame.Rect(ux0 + 92 + tab_w + 36, 138, tab_w, 58)
    for tidx, tlbl, rct in ((0, "1. WINCURL x PBGF STORY", t1), (1, "2. CONTROLS & GAMEPADS", t2)):
        sel = (game.lore_tab == tidx)
        col = (212, 58, 152) if sel else (52, 58, 82)
        draw_glass_rect(target, rct, c(col), border_radius=16, is_hovered=sel)
        draw_outlined_text(target, game.font_sm, tlbl, c((255, 255, 255)), c((14, 14, 20)), center=rct.center, offset=2)
        hitboxes.append(("lore_tab", tidx, rct))

    yy = 216
    if game.lore_tab == 0:
        gap_c = 14
        avail = (H - 154) - yy
        card_h = max(168, (avail - 3 * gap_c) // max(1, len(SHARED_UNIVERSE_CHAPTERS)))
        for ch_title, ch_body, ch_col in SHARED_UNIVERSE_CHAPTERS:
            card = pygame.Rect(ux0 + 78, yy, uw - 156, card_h)
            draw_glass_rect(target, card, c((28, 22, 48, 220)), border_radius=18, dark_mode=True)
            pygame.draw.rect(target, c(ch_col), (card.left + 8, card.top + 12, 6, card.height - 24), border_radius=3)
            target.blit(game.font_sm.render(ch_title, True, c(ch_col)), (card.left + 28, card.top + 14))
            by = card.top + 52
            for ln in ch_body.split("\n"):
                target.blit(game.font_xs.render(ln, True, c((228, 236, 248))), (card.left + 28, by))
                by += 32
            yy += card_h + gap_c
    else:
        pad_txt = f"Detected Gamepad: {game.gamepad.device_summary()}"
        p_card = pygame.Rect(ux0 + 78, yy, uw - 156, 62)
        draw_glass_rect(target, p_card, c((36, 72, 92, 220)), border_radius=14, dark_mode=True)
        draw_outlined_text(target, game.font_sm, pad_txt, c((120, 255, 195)), c((12, 18, 24)), center=p_card.center, offset=1)
        yy += 86

        sections = [
            ("2-FINGER CARVE / HYBRID POINTER", (78, 232, 255), [
                "2 Fingers: Carve & twist together | Flick UP: Ollie | Air twist: Shuvit",
                "1 Finger / Mouse: Drag to steer | Swipe UP: Ollie | Side flick: Flip",
            ]),
            ("STANDARD SDL GAMEPAD & DUAL-PAD HAPTICS", (255, 198, 72), [
                "Left Stick / Trackpad / D-Pad: Carve & Push   |   A / RT: Ollie",
                "X / RB: Kickflip (or Use Curling Rock Item)   |   Y / LB: Heelflip",
                "B: Shuvit   |   LT: Manual   |   Back/Select: Camera   |   Guide/R3: 3D",
                "Hardware HID trackpad pulses + SDL Rumble on Pop, Land, Grind & Crash!",
            ]),
            ("DESKTOP KEYBOARD & PBGF v7 SHORTCUTS", (255, 118, 206), [
                "WASD / Arrows: Carve   |   Space: Ollie   |   N: Nollie   |   Shift/M: Manual",
                "Q/J: Kickflip   E/L: Heelflip   R/K: Shuvit   Z: Revert / Rail Darkslide",
                "G: Rock Item   F: Lefty 1.5x   B: Music Mute   C: Cam   V: 3D R/G   F11: Fullscreen",
            ]),
        ]
        for hdr, hcol, lines in sections:
            target.blit(game.font_sm.render(hdr, True, c(hcol)), (ux0 + 88, yy))
            yy += 38
            for ln in lines:
                target.blit(game.font_xs.render(ln, True, c((232, 238, 248))), (ux0 + 96, yy))
                yy += 34
            yy += 24

    r_back = pygame.Rect(cx - 210, H - 134, 420, 74)
    hov = (not IS_MOBILE) and r_back.collidepoint(game.mouse_pos.x, game.mouse_pos.y)
    draw_glass_rect(target, r_back, c((214, 64, 96)), border_radius=20, is_hovered=hov)
    draw_outlined_text(target, game.font_md, "BACK TO BAR", c((255, 255, 255)), c((18, 10, 18)), center=r_back.center, offset=2)
    hitboxes.append(("BACK", None, r_back))
    game._screen_hitboxes = hitboxes


def draw_heat_wait_screen(target, game):
    """Draw 3-Heat Competition standings between heats & Final Podium."""
    c = game._ui_c
    W, H = game.canvas_w, game.canvas_h
    uw, ux0, cx = _ui_bounds(W)
    hm = game.heat_mgr
    if hm is None:
        return

    panel = pygame.Rect(ux0 + 60, 140, uw - 120, H - 280)
    draw_glass_rect(target, panel, c((20, 16, 38, 240)), border_radius=28, dark_mode=True)
    pygame.draw.rect(target, c((255, 206, 82)), panel.inflate(-4, -4), 2, border_radius=26)

    done = hm.heat_idx >= 3
    title = "COMPETITION PODIUM!" if done else f"HEAT {hm.heat_idx} / 3 STANDINGS"
    draw_outlined_text(target, game.font_title, title, c((255, 224, 96)), c((14, 12, 24)), center=(cx, 220), offset=3)
    sub = game.font_sm.render(f"{hm.park_title}  •  Best 2 of 3 Heats Count", True, c((120, 236, 255)))
    target.blit(sub, sub.get_rect(center=(cx, 282)))

    yy = 345
    for pos_i, (rname, hscores, tot) in enumerate(hm.standings(), 1):
        is_you = (rname == "YOU")
        row_r = pygame.Rect(ux0 + 98, yy, uw - 196, 88)
        rcol = (46, 118, 152, 235) if is_you else (36, 30, 56, 210)
        draw_glass_rect(target, row_r, c(rcol), border_radius=16, is_hovered=is_you)
        if is_you:
            pygame.draw.rect(target, c((255, 224, 96)), row_r, 2, border_radius=16)
        heats_txt = "  |  ".join(f"H{i + 1}:{s:,}" for i, s in enumerate(hscores))
        target.blit(game.font_md.render(f"#{pos_i}  {rname}", True, c((255, 236, 148) if is_you else (235, 240, 248))), (row_r.left + 22, row_r.top + 14))
        target.blit(game.font_xs.render(heats_txt, True, c((190, 218, 240))), (row_r.left + 24, row_r.top + 52))
        tot_s = game.font_lg.render(f"{tot:,}", True, c((128, 255, 185)))
        target.blit(tot_s, tot_s.get_rect(midright=(row_r.right - 22, row_r.centery)))
        yy += 108

    if hm.rivals:
        tq = f'{hm.rivals[0]["name"]}: "{hm.rivals[0]["taunt"]}"'
        t_s = game.font_xs.render(tq[:66], True, c((255, 148, 212)))
        target.blit(t_s, t_s.get_rect(center=(cx, yy + 22)))

    hitboxes = []
    if not done:
        r_go = pygame.Rect(cx - 240, H - 300, 480, 82)
        draw_glass_rect(target, r_go, c((46, 174, 118)), border_radius=20, is_hovered=True)
        draw_outlined_text(target, game.font_md, f"DROP INTO {hm.current_heat_title()[:22]}", c((255, 255, 255)), c((14, 18, 24)), center=r_go.center, offset=2)
        hitboxes.append(("NEXT_HEAT", None, r_go))

    r_menu = pygame.Rect(cx - 240, H - 200, 480, 74)
    draw_glass_rect(target, r_menu, c((202, 68, 72)), border_radius=20)
    draw_outlined_text(target, game.font_md, "MAIN MENU", c((255, 255, 255)), c((14, 18, 24)), center=r_menu.center, offset=2)
    hitboxes.append(("MENU", None, r_menu))
    game._screen_hitboxes = hitboxes


def draw_online_screens(target, game):
    """Draw Public Rizon IRC Matchmaking Lobby, Hangout Chat, Room Browser & Connecting screens."""
    c = game._ui_c
    W, H = game.canvas_w, game.canvas_h
    uw, ux0, cx = _ui_bounds(W)
    panel = pygame.Rect(ux0 + 56, 92, uw - 112, H - 184)
    draw_glass_rect(target, panel, c((18, 16, 36, 242)), border_radius=28, dark_mode=True)
    pygame.draw.rect(target, c((68, 234, 255)), panel.inflate(-4, -4), 2, border_radius=26)

    hitboxes = []
    st = game.app_state

    if st == "ONLINE_MENU":
        draw_outlined_text(target, game.font_title, "IRC ONLINE LOBBY", c((78, 236, 255)), c((12, 12, 24)), center=(cx, 158), offset=3)
        sub = game.font_xs.render("Live on irc.rizon.net:6667  (#pbgf_*  &  #wincurl*)", True, c((255, 178, 224)))
        target.blit(sub, sub.get_rect(center=(cx, 208)))

        # Match type toggle pills
        mt_hdr = game.font_sm.render("SELECT MATCH TYPE:", True, c((255, 224, 96)))
        target.blit(mt_hdr, mt_hdr.get_rect(center=(cx, 260)))
        mt_w = (uw - 220) // 3
        for idx, (mt_id, mt_lbl) in enumerate((("BOARD_DUEL", "B.O.A.R.D. DUEL"), ("MK_BATTLE", "ROCK BATTLE"), ("FREE", "FREE SKATE"))):
            r = pygame.Rect(ux0 + 92 + idx * (mt_w + 18), 292, mt_w, 60)
            sel = (game.online_match_type == mt_id)
            draw_glass_rect(target, r, c((224, 62, 152) if sel else (52, 58, 82)), border_radius=16, is_hovered=sel)
            draw_outlined_text(target, game.font_xs, mt_lbl, c((255, 255, 255)), c((14, 14, 22)), center=r.center, offset=1)
            hitboxes.append(("set_mt", mt_id, r))

        # Online Park Level switcher
        lp_hdr = game.font_sm.render("SELECT PARK LEVEL:", True, c((255, 224, 96)))
        target.blit(lp_hdr, lp_hdr.get_rect(center=(cx, 386)))
        lp_box = pygame.Rect(ux0 + 92, 412, uw - 184, 64)
        draw_glass_rect(target, lp_box, c((36, 30, 58, 220)), border_radius=16, dark_mode=True)
        r_prev = pygame.Rect(lp_box.left + 10, lp_box.top + 8, 60, 48)
        r_next = pygame.Rect(lp_box.right - 70, lp_box.top + 8, 60, 48)
        draw_glass_rect(target, r_prev, c((68, 92, 132)), border_radius=12)
        draw_glass_rect(target, r_next, c((68, 92, 132)), border_radius=12)
        draw_outlined_text(target, game.font_sm, "<", c((255, 255, 255)), c((14, 14, 20)), center=r_prev.center)
        draw_outlined_text(target, game.font_sm, ">", c((255, 255, 255)), c((14, 14, 20)), center=r_next.center)
        lvl_s = game.font_sm.render(f"LVL {game.level_idx + 1}: {game.park.TITLE}", True, c((138, 248, 255)))
        target.blit(lvl_s, lvl_s.get_rect(center=lp_box.center))
        hitboxes.append(("lvl_prev", None, r_prev))
        hitboxes.append(("lvl_next", None, r_next))

        # Main IRC actions including Public #pbgf_lobby Hangout Chat
        by = 504
        for bid, lbl, bcol in (
            ("HOST", "HOST NEW #pbgf_ ROOM", (46, 174, 118)),
            ("JOIN", "JOIN ROOM BY NAME", (46, 152, 220)),
            ("BROWSE", "BROWSE LIVE #pbgf_* & #wincurl*", (168, 68, 204)),
            ("LOBBY_CHAT", "PUBLIC #pbgf_lobby CHAT & USERS", (218, 136, 42)),
            ("BACK", "BACK TO MAIN MENU", (198, 66, 72)),
        ):
            r = pygame.Rect(cx - 280, by, 560, 74)
            hov = (not IS_MOBILE) and r.collidepoint(game.mouse_pos.x, game.mouse_pos.y)
            draw_glass_rect(target, r, c(bcol), border_radius=20, is_hovered=hov)
            draw_outlined_text(target, game.font_sm, lbl, c((255, 255, 255)), c((14, 14, 24)), center=r.center, offset=2)
            hitboxes.append((bid, None, r))
            by += 88

    elif st == "ROOM_PROMPT":
        role_txt = "HOST #pbgf_ ROOM" if game.irc_prompt_is_host else "JOIN #pbgf_ ROOM"
        draw_outlined_text(target, game.font_lg, role_txt, c((255, 224, 96)), c((12, 12, 24)), center=(cx, 176), offset=3)
        sub = game.font_xs.render("Type room name on keyboard OR tap a quick Shed Bar preset:", True, c((210, 226, 242)))
        target.blit(sub, sub.get_rect(center=(cx, 232)))

        inp_r = pygame.Rect(ux0 + 110, 276, uw - 220, 84)
        draw_glass_rect(target, inp_r, c((28, 36, 58, 240)), border_radius=18, is_hovered=True)
        pygame.draw.rect(target, c((72, 236, 255)), inp_r, 2, border_radius=18)
        cursor = "_" if int(game.t_sec * 2.5) % 2 == 0 else " "
        txt = f"#pbgf_{game.irc_room_input}{cursor}"
        draw_outlined_text(target, game.font_md, txt, c((255, 255, 255)), c((10, 12, 20)), center=inp_r.center)

        qw = (uw - 240) // 2
        qx = ux0 + 110
        qy = 396
        for idx, qname in enumerate(("shedbar", "rissers", "velvet", "afterhrs")):
            rx = qx + (idx % 2) * (qw + 20)
            ry = qy + (idx // 2) * 78
            r = pygame.Rect(rx, ry, qw, 64)
            draw_glass_rect(target, r, c((78, 56, 124)), border_radius=14)
            draw_outlined_text(target, game.font_sm, f"#pbgf_{qname}", c((255, 232, 148)), c((14, 14, 20)), center=r.center)
            hitboxes.append(("preset_room", qname, r))

        r_go = pygame.Rect(cx - 240, 610, 480, 84)
        r_bk = pygame.Rect(cx - 240, 718, 480, 76)
        draw_glass_rect(target, r_go, c((46, 178, 118)), border_radius=20, is_hovered=True)
        draw_glass_rect(target, r_bk, c((198, 66, 72)), border_radius=20)
        draw_outlined_text(target, game.font_md, "CONNECT TO IRC", c((255, 255, 255)), c((12, 16, 22)), center=r_go.center)
        draw_outlined_text(target, game.font_md, "BACK", c((255, 255, 255)), c((12, 16, 22)), center=r_bk.center)
        hitboxes.append(("CONNECT", None, r_go))
        hitboxes.append(("BACK", None, r_bk))

    elif st == "SERVER_BROWSER":
        draw_outlined_text(target, game.font_lg, "LIVE RIZON CHANNELS", c((255, 118, 208)), c((12, 12, 24)), center=(cx, 168), offset=3)
        rooms = game.irc_browser_rooms
        if game.irc_browser_loading:
            msg = "Querying public irc.rizon.net (#pbgf_* & #wincurl*)..."
        elif game.irc_browser_err:
            msg = f"Error: {game.irc_browser_err}"
        elif not rooms:
            msg = "No public rooms hosted right now — Host one or visit #pbgf_lobby!"
        else:
            msg = f"Found {len(rooms)} active room(s) — tap a PBGF room to join:"
        target.blit(game.font_xs.render(msg, True, c((180, 232, 248))), (ux0 + 96, 218))

        yy = 266
        for room_info in rooms[:7]:
            rgame = room_info.get("game", "PBGF")
            rname = room_info.get("room", "shedbar")
            users = room_info.get("users", 1)
            rtopic = str(room_info.get("topic", ""))[:36]
            rr = pygame.Rect(ux0 + 94, yy, uw - 188, 74)
            is_pbgf = (rgame == "PBGF")
            draw_glass_rect(target, rr, c((44, 58, 92, 225) if is_pbgf else (58, 44, 78, 200)), border_radius=16)
            prefix = f"[{rgame}] "
            disp = f"{prefix}#pbgf_{rname}" if is_pbgf else f"{prefix}{rname}"
            draw_outlined_text(target, game.font_sm, f"{disp}  ({users}u)  {rtopic}", c((255, 255, 255)), c((12, 16, 22)), center=rr.center, offset=1)
            if is_pbgf:
                hitboxes.append(("join_room", rname, rr))
            yy += 86

        r_ref = pygame.Rect(cx - 240, H - 290, 480, 72)
        r_bk = pygame.Rect(cx - 240, H - 200, 480, 72)
        draw_glass_rect(target, r_ref, c((48, 152, 212)), border_radius=18)
        draw_glass_rect(target, r_bk, c((198, 66, 72)), border_radius=18)
        draw_outlined_text(target, game.font_md, "REFRESH CHANNELS", c((255, 255, 255)), c((12, 16, 22)), center=r_ref.center)
        draw_outlined_text(target, game.font_md, "BACK", c((255, 255, 255)), c((12, 16, 22)), center=r_bk.center)
        hitboxes.append(("REFRESH", None, r_ref))
        hitboxes.append(("BACK", None, r_bk))

    elif st == "LOBBY_CHAT":
        draw_outlined_text(target, game.font_lg, "#pbgf_lobby PUBLIC HANGOUT", c((255, 224, 96)), c((12, 12, 24)), center=(cx, 152), offset=3)
        users_list = ", ".join(game.irc_lobby_names[:10]) if game.irc_lobby_names else "Connecting..."
        target.blit(game.font_xs.render(f"Online in #pbgf_lobby: {users_list}", True, c((120, 255, 195))), (ux0 + 90, 198))

        chat_box = pygame.Rect(ux0 + 86, 236, uw - 172, 460)
        draw_glass_rect(target, chat_box, c((12, 14, 28, 230)), border_radius=18, dark_mode=True)
        pygame.draw.rect(target, c((72, 236, 255)), chat_box, 1, border_radius=18)
        cy_msg = chat_box.top + 18
        for sender_m, txt_m in game.irc_lobby_messages[-12:]:
            mcol = (255, 214, 88) if sender_m == "SYSTEM" else ((78, 236, 255) if sender_m == "YOU" else (238, 242, 250))
            line_s = f"{sender_m}: {txt_m}"[:68]
            target.blit(game.font_xs.render(line_s, True, c(mcol)), (chat_box.left + 16, cy_msg))
            cy_msg += 35

        cursor = "_" if int(game.t_sec * 2.5) % 2 == 0 else " "
        in_r = pygame.Rect(ux0 + 86, 712, uw - 172, 58)
        draw_glass_rect(target, in_r, c((28, 38, 60, 235)), border_radius=14, is_hovered=True)
        pygame.draw.rect(target, c((255, 92, 188)), in_r, 2, border_radius=14)
        say_txt = f"Say (Enter to send): {game.irc_chat_input}{cursor}"
        target.blit(game.font_xs.render(say_txt[:66], True, c((255, 255, 255))), (in_r.left + 16, in_r.centery - 11))

        # Quick preset chat pings for controller/touch players
        qw = (uw - 212) // 3
        for qi, qtxt in enumerate(("Anyone for Battle?", "Meet in #pbgf_shedbar!", "Playing v7.0!")):
            qr = pygame.Rect(ux0 + 86 + qi * (qw + 20), 788, qw, 52)
            draw_glass_rect(target, qr, c((68, 86, 134)), border_radius=12)
            draw_outlined_text(target, game.font_xs, qtxt, c((255, 236, 148)), c((12, 14, 22)), center=qr.center, offset=1)
            hitboxes.append(("quick_say", qtxt, qr))

        r_host = pygame.Rect(ux0 + 86, H - 208, (uw - 196) // 2, 74)
        r_bk = pygame.Rect(r_host.right + 24, H - 208, (uw - 196) // 2, 74)
        draw_glass_rect(target, r_host, c((46, 178, 118)), border_radius=18)
        draw_glass_rect(target, r_bk, c((198, 66, 72)), border_radius=18)
        draw_outlined_text(target, game.font_sm, "HOST #pbgf_shedbar", c((255, 255, 255)), c((12, 16, 22)), center=r_host.center)
        draw_outlined_text(target, game.font_sm, "BACK", c((255, 255, 255)), c((12, 16, 22)), center=r_bk.center)
        hitboxes.append(("HOST_SHED", None, r_host))
        hitboxes.append(("BACK", None, r_bk))

    elif st == "NET_CONNECTING":
        draw_outlined_text(target, game.font_lg, "IRC LINK CONNECTING...", c((78, 236, 255)), c((12, 12, 24)), center=(cx, 240), offset=3)
        net = game.net
        if net and net.connection_error:
            s_msg = f"Error: {net.connection_error}"
            s_col = (255, 96, 112)
        elif net and net.joined_channel:
            s_msg = f"In {net.channel} as {net.username} — Waiting for Challenger..."
            s_col = (128, 255, 185)
        else:
            s_msg = f"Connecting to irc.rizon.net ({net.channel if net else '#pbgf_shedbar'})..."
            s_col = (255, 224, 96)
        ms = game.font_sm.render(s_msg, True, c(s_col))
        target.blit(ms, ms.get_rect(center=(cx, 380)))

        dots = "." * (int(game.t_sec * 3.0) % 4)
        ds = game.font_title.render(dots or ".", True, c((255, 86, 188)))
        target.blit(ds, ds.get_rect(center=(cx, 470)))

        r_can = pygame.Rect(cx - 220, H - 280, 440, 80)
        draw_glass_rect(target, r_can, c((198, 66, 72)), border_radius=20)
        draw_outlined_text(target, game.font_md, "CANCEL CONNECTION", c((255, 255, 255)), c((12, 14, 22)), center=r_can.center)
        hitboxes.append(("CANCEL", None, r_can))

    game._screen_hitboxes = hitboxes


def draw_career_screen(target, game):
    """Draw the 5-Stop Story Career Tour linking PBGF Tool Shed Bar & WinCurl 3 cameos."""
    c = game._ui_c
    W, H = game.canvas_w, game.canvas_h
    uw, ux0, cx = _ui_bounds(W)
    hitboxes = []
    cm = game.career_mgr

    draw_outlined_text(target, game.font_lg, "2027 SHED CAREER TOUR", c((255, 206, 86)), c((12, 12, 22)), center=(cx, 66), offset=3)
    sub = f"PBGF Original Shed Crew Story Mode   •   TROPHIES EARNED: {cm.total_trophies()} / {len(TOUR_STOPS)}"
    t_sub = game.font_xs.render(sub, True, c((140, 236, 255)))
    target.blit(t_sub, t_sub.get_rect(center=(cx, 108)))

    yy = 136
    card_w = uw - 96
    card_h = 166
    for stop in TOUR_STOPS:
        idx = stop["idx"]
        unlocked = idx <= cm.unlocked_idx
        done = cm.is_completed(idx)
        sel = idx == cm.selected_idx
        rect = pygame.Rect(ux0 + 48, yy, card_w, card_h)
        hov = (not IS_MOBILE) and rect.collidepoint(game.mouse_pos.x, game.mouse_pos.y)
        base_col = stop["color"] if unlocked else (46, 52, 68)
        card_fill = (52, 46, 32, 238) if sel else (34, 42, 64, 225)
        draw_glass_rect(target, rect, c(card_fill), border_radius=18, is_hovered=(sel or hov))
        if sel:
            pygame.draw.rect(target, c((255, 224, 96)), rect, 3, border_radius=18)
        else:
            pygame.draw.rect(target, c(base_col), rect, 1, border_radius=18)

        status_txt = "[TROPHY WON]" if done else ("[READY - TAP TO SELECT]" if unlocked else "[LOCKED]")
        status_col = (120, 255, 165) if done else ((255, 232, 108) if unlocked else (160, 170, 188))
        draw_outlined_text(target, game.font_sm, f"{stop['title']}   •   Boss: {stop['boss']}", c((255, 255, 255) if unlocked else (160, 168, 182)), c((12, 14, 22)), topleft=(rect.left + 24, yy + 14), offset=2)
        draw_outlined_text(target, game.font_xs, status_txt, c(status_col), c((12, 14, 22)), midright=(rect.right - 24, yy + 28), offset=1)

        taunt_s = game.font_xs.render(f"Goal: {stop['taunt']}", True, c((224, 232, 246) if unlocked else (130, 138, 152)))
        target.blit(taunt_s, (rect.left + 24, yy + 58))
        best_sc = cm.completed.get(str(idx), 0)
        rew_txt = f"Reward: {stop['reward']}   |   Mode: {stop['mode'].replace('_', ' ')}   |   Best: {best_sc:,}"
        rew_s = game.font_xs.render(rew_txt, True, c((160, 242, 255) if unlocked else (115, 125, 140)))
        target.blit(rew_s, (rect.left + 24, yy + 96))

        if unlocked:
            hitboxes.append(("select_stop", idx, rect))
        yy += card_h + 16

    r_go = pygame.Rect(cx - 430, H - 142, 520, 82)
    r_bk = pygame.Rect(cx + 114, H - 142, 316, 82)
    draw_glass_rect(target, r_go, c((46, 178, 118)), border_radius=20, is_hovered=True)
    draw_glass_rect(target, r_bk, c((198, 68, 72)), border_radius=20)
    draw_outlined_text(target, game.font_md, "LAUNCH TOUR STOP", c((255, 255, 255)), c((12, 16, 22)), center=r_go.center)
    draw_outlined_text(target, game.font_md, "BACK", c((255, 255, 255)), c((12, 16, 22)), center=r_bk.center)
    hitboxes.append(("LAUNCH", None, r_go))
    hitboxes.append(("BACK", None, r_bk))
    game._screen_hitboxes = hitboxes


def draw_park_builder_screen(target, game):
    """Interactive 7x9 Custom Park Builder with piece palette, rotation & IRC share."""
    c = game._ui_c
    W, H = game.canvas_w, game.canvas_h
    uw, ux0, cx = _ui_bounds(W)
    hitboxes = []
    pdata = game.builder_park_data
    pieces = pdata.get("pieces", [])
    piece_map = {(p["col"], p["row"]): p for p in pieces}

    hdr = f"CUSTOM PARK BUILDER  •  {pdata.get('name', 'MY SHED BAR')}  ({len(pieces)}/{MAX_PIECES} PIECES)"
    draw_outlined_text(target, game.font_md, hdr, c((78, 236, 255)), c((12, 12, 22)), center=(cx, 54), offset=2)
    hint = "Tap a piece on the right, then tap any grid cell to place/rotate. Tap PLAY TEST to skate it in 3D!"
    hs = game.font_xs.render(hint, True, c((212, 228, 244)))
    target.blit(hs, hs.get_rect(center=(cx, 94)))

    # 7x9 Interactive Arena Map Grid centered cleanly in ui_bounds
    grid_x0 = ux0 + 64
    grid_y0 = 128
    cell_px = 68
    grid_w = GRID_COLS * cell_px
    grid_h = GRID_ROWS * cell_px
    arena_rect = pygame.Rect(grid_x0 - 12, grid_y0 - 12, grid_w + 24, grid_h + 24)
    draw_glass_rect(target, arena_rect, c((20, 26, 44, 230)), border_radius=18, dark_mode=True)
    pygame.draw.rect(target, c((72, 212, 245)), arena_rect, 2, border_radius=18)

    rot_dirs = ("N", "E", "S", "W")
    for row in range(GRID_ROWS):
        for col in range(GRID_COLS):
            cr = pygame.Rect(grid_x0 + col * cell_px + 3, grid_y0 + row * cell_px + 3, cell_px - 6, cell_px - 6)
            pc = piece_map.get((col, row))
            is_cur = (col, row) == game.builder_cursor
            if pc:
                meta = PIECE_TYPES[pc["type"]]
                draw_glass_rect(target, cr, c(meta["color"]), border_radius=10, is_hovered=is_cur)
                draw_outlined_text(target, game.font_xs, meta["short"][:6], c((255, 255, 255)), c((14, 14, 22)), center=(cr.centerx, cr.centery - 8), offset=1)
                dir_s = game.font_xs.render(rot_dirs[pc["rot"] % 4], True, c((255, 236, 128)))
                target.blit(dir_s, dir_s.get_rect(center=(cr.centerx, cr.centery + 13)))
            else:
                draw_glass_rect(target, cr, c((34, 44, 68, 195)), border_radius=10, is_hovered=is_cur)
            if is_cur:
                pygame.draw.rect(target, c((255, 228, 92)), cr, 3, border_radius=10)
            hitboxes.append(("cell", (col, row), cr))

    # Right panel: Piece Palette + Tools + Actions
    px = grid_x0 + grid_w + 32
    pw = ux0 + uw - px - 42
    py = 128
    draw_outlined_text(target, game.font_sm, "PIECE PALETTE", c((255, 206, 86)), c((12, 12, 22)), topleft=(px, py), offset=2)
    py += 36
    for ptype in PIECE_ORDER:
        meta = PIECE_TYPES[ptype]
        sel = ptype == game.builder_brush
        br = pygame.Rect(px, py, pw, 54)
        draw_glass_rect(target, br, c(meta["color"] if sel else (42, 52, 78, 220)), border_radius=12, is_hovered=sel)
        if sel:
            pygame.draw.rect(target, c((255, 236, 128)), br, 2, border_radius=12)
        draw_outlined_text(target, game.font_xs, meta["label"], c((255, 255, 255)), c((12, 14, 22)), center=br.center, offset=1)
        hitboxes.append(("brush", ptype, br))
        py += 62

    py += 10
    tool_btns = [
        ("ROTATE", "ROTATE CELL", (118, 76, 186)),
        ("ERASE", "CLEAR CELL", (188, 68, 72)),
        ("TEMPLATE", f"TEMPLATE ({game.builder_tpl_idx + 1}/{len(PARK_TEMPLATES)})", (48, 138, 198)),
        ("CLEAR_ALL", "CLEAR PARK", (132, 62, 68)),
    ]
    for tid, tlbl, tcol in tool_btns:
        tr = pygame.Rect(px, py, pw, 52)
        draw_glass_rect(target, tr, c(tcol), border_radius=12)
        draw_outlined_text(target, game.font_xs, tlbl, c((255, 255, 255)), c((12, 14, 22)), center=tr.center, offset=1)
        hitboxes.append((tid, None, tr))
        py += 60

    # Bottom Action Bar
    by = H - 156
    bw = 208
    gap = 18
    bx0 = cx - (bw * 4 + gap * 3) // 2
    act_btns = [
        ("PLAY_TEST", "PLAY TEST", (46, 186, 118)),
        ("SHARE_IRC", "SHARE IRC", (198, 64, 178)),
        ("SAVE_PARK", "SAVE JSON", (208, 152, 42)),
        ("BACK", "BACK MENU", (88, 96, 122)),
    ]
    for idx, (aid, albl, acol) in enumerate(act_btns):
        ar = pygame.Rect(bx0 + idx * (bw + gap), by, bw, 84)
        draw_glass_rect(target, ar, c(acol), border_radius=18, is_hovered=(aid == "PLAY_TEST"))
        draw_outlined_text(target, game.font_sm, albl, c((255, 255, 255)), c((12, 16, 22)), center=ar.center, offset=2)
        hitboxes.append((aid, None, ar))

    if game.builder_status:
        st_s = game.font_xs.render(game.builder_status, True, c((138, 255, 195)))
        target.blit(st_s, st_s.get_rect(center=(cx, H - 46)))

    game._screen_hitboxes = hitboxes


def draw_replay_screen(target, game):
    """Overlay controls for Ghost Runs & 3D Replay Theatre."""
    c = game._ui_c
    W, H = game.canvas_w, game.canvas_h
    cx = W // 2
    hitboxes = []

    top_card = pygame.Rect(36, 24, W - 72, 146)
    draw_glass_rect(target, top_card, c((16, 20, 34, 215)), border_radius=18, dark_mode=True)
    pygame.draw.rect(target, c((78, 232, 255)), top_card, 2, border_radius=18)

    pb = game.replay_pb
    draw_outlined_text(target, game.font_md, f"REPLAY THEATRE  •  {game.park.TITLE}", c((78, 236, 255)), c((10, 12, 20)), topleft=(58, 36), offset=2)
    if pb is not None and pb.frames:
        best_sc = pb.score
        dur = max(0.1, pb.duration)
        cur_t = game.replay_t % dur
        trick_txt = pb.proxy.last_trick or "ROLLING CLEAN"
        info = f"Best Score: {best_sc:,}   |   Time: {cur_t:04.1f}s / {dur:04.1f}s   |   Trick: {trick_txt}"
        target.blit(game.font_xs.render(info, True, c((255, 228, 122))), (58, 86))

        # Progress scrub bar
        bar_r = pygame.Rect(58, 124, W - 116, 22)
        pygame.draw.rect(target, c((36, 48, 72)), bar_r, border_radius=10)
        fill_w = max(8, int(bar_r.w * min(1.0, cur_t / dur)))
        pygame.draw.rect(target, c((78, 236, 255)), pygame.Rect(bar_r.x, bar_r.y, fill_w, bar_r.h), border_radius=10)
        hitboxes.append(("scrub", bar_r, bar_r))
    else:
        summ = ghost_summary(game.park.LEVEL_ID)
        msg = "No saved ghost run for this park yet! Complete a Free Skate or Snake Run first." if not summ else "Loading ghost..."
        target.blit(game.font_sm.render(msg, True, c((255, 138, 158))), (58, 96))

    # Bottom Control Toolbar
    by = H - 154
    bw = 172
    gap = 12
    bx0 = cx - (bw * 5 + gap * 4) // 2
    btns = [
        ("PLAY_PAUSE", "PLAY" if game.replay_paused else "PAUSE", (46, 172, 118)),
        ("SPEED", f"SPD {game.replay_speed:.1f}x", (212, 146, 42)),
        ("CAM", f"CAM: {game.cam.mode[:5]}", (88, 78, 158)),
        ("RACE_GHOST", "RACE GHOST", (198, 62, 176)),
        ("BACK", "EXIT REPLAY", (188, 64, 72)),
    ]
    for idx, (bid, lbl, bcol) in enumerate(btns):
        r = pygame.Rect(bx0 + idx * (bw + gap), by, bw, 76)
        draw_glass_rect(target, r, c(bcol), border_radius=16, is_hovered=(bid == "RACE_GHOST"))
        draw_outlined_text(target, game.font_xs, lbl, c((255, 255, 255)), c((12, 14, 22)), center=r.center, offset=1)
        hitboxes.append((bid, None, r))

    # Cycle park button cleanly at top-right
    r_np = pygame.Rect(W - 236, 36, 180, 42)
    draw_glass_rect(target, r_np, c((64, 82, 128)), border_radius=12)
    draw_outlined_text(target, game.font_xs, "NEXT PARK >", c((255, 255, 255)), c((12, 14, 22)), center=r_np.center)
    hitboxes.append(("NEXT_PARK", None, r_np))

    game._screen_hitboxes = hitboxes

