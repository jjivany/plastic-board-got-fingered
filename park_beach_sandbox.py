"""Level 4: 'Sandy Fingers Cove' (Beach Sandbox) — Retro 1987 swimwear lounge resort skatepark."""

import math

from park_snaking_hangers import (
    GrindRail,
    build_sculpted_bikini_faces,
    make_box_faces,
    make_cylinder_faces,
    make_sphere_faces,
    make_torus_faces,
    rot_z,
)


class BeachSandboxPark:
    """3D geometry, surface heightfield, rails, and battle spots for the Beach Sandbox."""

    LEVEL_ID = "beach_sandbox"
    TITLE = "Sandy Fingers Cove"
    SHORT_NAME = "LVL 4: BEACH SANDBOX"
    BACKDROP_COLORS = ((56, 22, 68), (238, 112, 128))
    SPAWN_POSE = (180.0, 310.0, 1.0, -math.pi * 0.56)
    SHADOW_IN_SORT = True

    OBJECTIVES_SPEC = [
        ("lifeguard_mount", "Lifeguard Mount (Tower Buoy Rail)"),
        ("cabana_peek", "Cabana Peek (Over Pink Flamingo)"),
        ("tiki_rail", "Mai Tai Slide (Coconut Tiki Rail)"),
        ("oil_launch", "Suntan Oil Boost (Surfboard Air)"),
        ("thong_gap", "Dive-Board Thrust (Pier Edge)"),
    ]

    TRAY_HALF_W = 365.0
    TRAY_HALF_H = 495.0
    WALL_H = 46.0
    WALL_T = 22.0

    BOARDWALK_HALF_W = 505.0
    BOARDWALK_HALF_H = 625.0
    BOARDWALK_Z = -26.0
    OCEAN_Z = -132.0

    # Obstacle coordinates
    TOWER_POS = (-205.0, -285.0)
    TOWER_H = 118.0
    FLAMINGO_POS = (52.0, -145.0)
    TIKI_POS = (242.0, -288.0)
    SURF_RAMP_X = 28.0
    SURF_RAMP_Y0 = 92.0
    SURF_RAMP_Y1 = 278.0
    SURF_PEAK_Z = 108.0
    OIL_POS = (-158.0, 126.0)
    CASTLE_POS = (238.0, 148.0)
    DIVE_POS = (-215.0, 442.0)

    def __init__(self):
        self.rails = []
        self.snake_gates = []
        self.static_labels = []
        self.battle_crate_spots = [
            (-160.0, 115.0, 26.0),
            (210.0, -85.0, 26.0),
            (-240.0, -60.0, 26.0),
            (185.0, 295.0, 26.0),
            (0.0, -345.0, 26.0),
            (-40.0, 395.0, 26.0),
        ]
        self.battle_spawns = [
            (180.0, 310.0, 2.0, -math.pi * 0.56),
            (-175.0, -10.0, 2.0, math.pi * 0.42),
            (210.0, -360.0, 2.0, math.pi * 0.65),
        ]
        self._build_world_data()

    def reset_surprises(self):
        pass

    def step_park(self, dt, board):
        pass

    def _build_world_data(self):
        self.grind_rails = [
            GrindRail(
                "Lifeguard Buoy Spine",
                (-146.0, -350.0, self.TOWER_H + 6.0),
                (-146.0, -175.0, 44.0),
                radius=19.0,
                material="plastic",
                bonus=340,
                obj_key="lifeguard_mount",
            ),
            GrindRail(
                "Mai Tai Bamboo Rail",
                (198.0, -402.0, 78.0),
                (288.0, -182.0, 78.0),
                radius=19.0,
                material="wood",
                bonus=330,
                obj_key="tiki_rail",
            ),
            GrindRail(
                "Surfboard Wax Coping",
                (self.SURF_RAMP_X - 48.0, self.SURF_RAMP_Y0 - 4.0, self.SURF_PEAK_Z + 2.0),
                (self.SURF_RAMP_X + 48.0, self.SURF_RAMP_Y0 - 4.0, self.SURF_PEAK_Z + 2.0),
                radius=18.0,
                material="plastic",
                bonus=300,
                obj_key=None,
            ),
            GrindRail(
                "Thong Sling Dive Rail",
                (-255.0, 368.0, 38.0),
                (-175.0, 565.0, 58.0),
                radius=20.0,
                material="brass",
                bonus=380,
                obj_key="thong_gap",
            ),
            GrindRail(
                "Flamingo Wing Tube",
                (self.FLAMINGO_POS[0] - 64.0, self.FLAMINGO_POS[1], 76.0),
                (self.FLAMINGO_POS[0] + 64.0, self.FLAMINGO_POS[1], 76.0),
                radius=19.0,
                material="plastic",
                bonus=290,
                obj_key="cabana_peek",
            ),
        ]

        self.snake_gates = [
            {"id": 0, "pos": (28.0, 225.0, 58.0), "r": 58.0, "name": "Oil Slick Launch"},
            {"id": 1, "pos": (52.0, -145.0, 88.0), "r": 64.0, "name": "Flamingo Peek"},
            {"id": 2, "pos": (244.0, -288.0, 92.0), "r": 58.0, "name": "Tiki Bar Slide"},
            {"id": 3, "pos": (-155.0, -260.0, 128.0), "r": 60.0, "name": "Lifeguard Tower"},
            {"id": 4, "pos": (-265.0, -20.0, 30.0), "r": 58.0, "name": "Sunbather Towel"},
            {"id": 5, "pos": (-215.0, 468.0, 56.0), "r": 64.0, "name": "Dive-Board Edge"},
        ]

        self.static_labels = [
            {"pos": (0.0, -445.0, 3.0), "dir": (1.0, 0.0, 0.0), "text": "SANDY FINGERS COVE - TOPS OPTIONAL", "color": (218, 42, 132), "size": 21},
            {"pos": (-250.0, 36.0, 3.0), "dir": (1.0, 0.0, 0.0), "text": "RISSER'S BIKINI", "color": (255, 78, 178), "size": 19},
            {"pos": (self.TOWER_POS[0], self.TOWER_POS[1], self.TOWER_H + 8.0), "dir": (1.0, 0.0, 0.0), "text": "SHADE WATCH", "color": (255, 232, 96), "size": 20},
            {"pos": (self.TIKI_POS[0], self.TIKI_POS[1], 80.0), "dir": (0.0, 1.0, 0.0), "text": "TIKI QUICKIE", "color": (82, 245, 224), "size": 20},
            {"pos": (self.OIL_POS[0], self.OIL_POS[1], 4.0), "dir": (1.0, 0.0, 0.0), "text": "COCONUT SLICK", "color": (245, 198, 56), "size": 19},
            {"pos": (self.SURF_RAMP_X, (self.SURF_RAMP_Y0 + self.SURF_RAMP_Y1) * 0.5, 42.0), "dir": (1.0, 0.0, 0.0), "text": "WAX IT!", "color": (255, 86, 178), "size": 24},
        ]

    def build_static_geometry(self):
        ground = []
        floor_lines = []
        base = []
        mid_lines = []
        decals = []
        decal_lines = []
        lid_decals = []
        glass = []
        fg = []
        raised_lines = []

        # Twilight tropical ocean water & pier pilings
        ground.append(([(-1600.0, -1600.0, self.OCEAN_Z), (1600.0, -1600.0, self.OCEAN_Z), (1600.0, 1600.0, self.OCEAN_Z), (-1600.0, 1600.0, self.OCEAN_Z)], (22, 88, 126)))
        for wy in range(-1200, 1200, 220):
            floor_lines.append(((-1500.0, float(wy), self.OCEAN_Z + 1.0), (1500.0, float(wy) + 30.0, self.OCEAN_Z + 1.0), (48, 138, 176), 3))

        # Sun-bleached cedar boardwalk perimeter beneath sandbox
        bw = self.BOARDWALK_HALF_W
        bh = self.BOARDWALK_HALF_H
        base.extend(make_box_faces(0.0, 0.0, (self.OCEAN_Z + self.BOARDWALK_Z) * 0.5, bw * 2.0, bh * 2.0, abs(self.BOARDWALK_Z - self.OCEAN_Z), (152, 114, 78), top_color=(182, 142, 98), skip_bottom=True))
        for px in range(-int(bw) + 45, int(bw), 70):
            mid_lines.append(((-bw + 8.0, float(px), self.BOARDWALK_Z + 0.6), (bw - 8.0, float(px), self.BOARDWALK_Z + 0.6), (128, 92, 58), 2))

        # Wooden sandbox frame & warm golden beach sand floor
        tw, th = self.TRAY_HALF_W, self.TRAY_HALF_H
        wt, wh = self.WALL_T, self.WALL_H
        base.append(([(-tw, -th, 0.0), (tw, -th, 0.0), (tw, th, 0.0), (-tw, th, 0.0)], (236, 206, 134)))

        sand_frame = (192, 126, 72)
        sand_top = (224, 158, 96)
        fg.extend(make_box_faces(0.0, -th - wt * 0.5, wh * 0.5 - 6.0, tw * 2.0 + wt * 2.0, wt, wh, sand_frame, top_color=sand_top))
        fg.extend(make_box_faces(0.0, th + wt * 0.5, wh * 0.5 - 6.0, tw * 2.0 + wt * 2.0, wt, wh, sand_frame, top_color=sand_top))
        fg.extend(make_box_faces(-tw - wt * 0.5, 0.0, wh * 0.5 - 6.0, wt, th * 2.0, wh, sand_frame, top_color=sand_top))
        fg.extend(make_box_faces(tw + wt * 0.5, 0.0, wh * 0.5 - 6.0, wt, th * 2.0, wh, sand_frame, top_color=sand_top))

        # Beach towels, discarded sculpted bikini set, & coconut suntan oil puddle
        decals.append(([(-305.0, -145.0, 1.5), (-195.0, -145.0, 1.5), (-195.0, 75.0, 1.5), (-305.0, 75.0, 1.5)], (42, 204, 218)))
        for s_idx in range(4):
            y0 = -125.0 + s_idx * 48.0
            decals.append(([(-305.0, y0, 1.9), (-195.0, y0, 1.9), (-195.0, y0 + 22.0, 1.9), (-305.0, y0 + 22.0, 1.9)], (246, 240, 234)))
        fg.extend(build_sculpted_bikini_faces(-250.0, -52.0, 3.0, scale=0.72, main_c=(255, 58, 152), shade_c=(198, 32, 108), trim_c=(255, 224, 96), include_bottoms=True))

        # Coconut Suntan Oil Slick oval (octagon decal + glossy highlight)
        ox, oy = self.OIL_POS
        oil_pts = []
        for i in range(12):
            a = 2.0 * math.pi * i / 12.0
            oil_pts.append((ox + math.cos(a) * 92.0, oy + math.sin(a) * 62.0, 1.8))
        decals.append((oil_pts, (224, 152, 34)))
        lid_decals.append(([(ox - 44.0, oy - 14.0, 2.3), (ox + 44.0, oy - 14.0, 2.3), (ox + 34.0, oy + 12.0, 2.3), (ox - 34.0, oy + 12.0, 2.3)], (255, 224, 112)))

        # Lifeguard Tower + Sloped approach ramp + Red rescue buoy rail
        tx, ty = self.TOWER_POS
        fg.extend(make_box_faces(tx, ty, self.TOWER_H * 0.5, 118.0, 118.0, self.TOWER_H, (218, 220, 226), top_color=(226, 56, 62)))
        # Approach kicker leading onto tower
        tr_pts = [
            (tx - 48.0, ty + 165.0, 0.0), (tx + 48.0, ty + 165.0, 0.0),
            (tx + 48.0, ty + 59.0, 0.0), (tx - 48.0, ty + 59.0, 0.0),
            (tx - 48.0, ty + 59.0, self.TOWER_H), (tx + 48.0, ty + 59.0, self.TOWER_H),
        ]
        fg.append(([tr_pts[0], tr_pts[1], tr_pts[5], tr_pts[4]], (232, 228, 218), True))
        fg.append(([tr_pts[0], tr_pts[4], tr_pts[3]], (214, 58, 64), True))
        fg.append(([tr_pts[1], tr_pts[2], tr_pts[5]], (214, 58, 64), True))
        raised_lines.append(((-146.0, -350.0, self.TOWER_H + 6.0), (-146.0, -175.0, 44.0), (242, 46, 54), 9))

        # Giant Hot-Pink Flamingo Torus Float & Head + Cabana Towel in Center
        fx, fy = self.FLAMINGO_POS
        fg.extend(make_box_faces(fx, fy, 4.0, 168.0, 134.0, 8.0, (242, 198, 72), top_color=(62, 218, 232)))
        fg.extend(make_torus_faces(fx, fy, 36.0, 46.0, 22.0, segs=16, ring_segs=8, color=(248, 74, 168), shade="gloss"))
        fg.extend(make_cylinder_faces(fx, fy - 42.0, 50.0, 102.0, 14.0, 14, (248, 86, 174), (255, 224, 96), shade="gloss"))
        fg.extend(make_sphere_faces(fx, fy - 42.0, 108.0, 17.0, u_segs=10, v_segs=5, color=(255, 112, 194), shade="gloss"))
        raised_lines.append(((fx - 64.0, fy, 76.0), (fx + 64.0, fy, 76.0), (255, 116, 204), 8))

        # Sculpted Coconut Palm Tree & Sandcastle Domes
        palm_x, palm_y = -295.0, -395.0
        for s_i in range(6):
            z0 = s_i * 34.0
            z1 = (s_i + 1) * 34.0
            fg.extend(make_cylinder_faces(palm_x + s_i * 5.0, palm_y + s_i * 3.0, z0, z1, 16.0 - s_i * 1.4, 10, (134, 92, 54), (156, 112, 68)))
        px_top, py_top, pz_top = palm_x + 30.0, palm_y + 18.0, 204.0
        for coco_ang in (0.2, 2.3, 4.4):
            fg.extend(make_sphere_faces(px_top + math.cos(coco_ang) * 16.0, py_top + math.sin(coco_ang) * 16.0, pz_top - 8.0, 11.0, u_segs=8, v_segs=4, color=(94, 58, 32), shade="gloss"))
        for f_i in range(7):
            fa = (2.0 * math.pi * f_i) / 7.0
            ex, ey = px_top + math.cos(fa) * 84.0, py_top + math.sin(fa) * 84.0
            lx, ly = -math.sin(fa) * 20.0, math.cos(fa) * 20.0
            fg.append(([(px_top, py_top, pz_top), (px_top + math.cos(fa) * 44.0 + lx, py_top + math.sin(fa) * 44.0 + ly, pz_top + 16.0), (ex, ey, pz_top - 26.0), (px_top + math.cos(fa) * 44.0 - lx, py_top + math.sin(fa) * 44.0 - ly, pz_top + 16.0)], (48, 178, 86), True))

        # Coconut Tiki Bar & Cocktail Mugs top-right
        kx, ky = self.TIKI_POS
        fg.extend(make_box_faces(kx, ky, 37.0, 136.0, 196.0, 74.0, (124, 78, 42), top_color=(168, 118, 68)))
        fg.extend(make_cylinder_faces(kx - 28.0, ky - 45.0, 74.0, 112.0, 22.0, 14, (98, 64, 34), (236, 224, 188), shade="gloss"))
        fg.extend(make_cylinder_faces(kx + 24.0, ky + 38.0, 74.0, 118.0, 20.0, 14, (224, 104, 48), (242, 228, 112), shade="gloss"))
        raised_lines.append(((198.0, -402.0, 78.0), (288.0, -182.0, 78.0), (218, 188, 112), 8))
        fg.extend(make_cylinder_faces(kx, ky, 74.0, 172.0, 8.0, 10, (186, 152, 84), (255, 224, 96), shade="chrome"))

        # Center-South Surfboard Double Ramp
        sx, sy0, sy1, szp = self.SURF_RAMP_X, self.SURF_RAMP_Y0, self.SURF_RAMP_Y1, self.SURF_PEAK_Z
        ymid = (sy0 + sy1) * 0.5
        hw = 58.0
        sp_slope = [(sx - hw, sy1, 0.0), (sx + hw, sy1, 0.0), (sx + hw, ymid, szp), (sx - hw, ymid, szp)]
        sp_back = [(sx - hw, sy0, 0.0), (sx + hw, sy0, 0.0), (sx + hw, ymid, szp), (sx - hw, ymid, szp)]
        fg.append((sp_slope, (242, 234, 212), "gloss"))
        fg.append((sp_back, (56, 214, 228), "gloss"))
        fg.append(([(sx - hw, sy1, 0.0), (sx - hw, ymid, szp), (sx - hw, sy0, 0.0)], (236, 78, 158), True))
        fg.append(([(sx + hw, sy1, 0.0), (sx + hw, sy0, 0.0), (sx + hw, ymid, szp)], (236, 78, 158), True))
        raised_lines.append(((sx, sy1, 2.0), (sx, ymid, szp + 2.0), (242, 58, 146), 4))
        raised_lines.append(((sx - 48.0, sy0 - 4.0, szp + 2.0), (sx + 48.0, sy0 - 4.0, szp + 2.0), (245, 215, 78), 6))

        # High-poly Sandcastle Turret & Dome East
        cx, cy = self.CASTLE_POS
        fg.extend(make_cylinder_faces(cx, cy, 0.0, 56.0, 62.0, 18, (218, 184, 114), (242, 214, 148)))
        fg.extend(make_cylinder_faces(cx, cy, 56.0, 96.0, 32.0, 16, (226, 194, 124), (236, 62, 138), shade="gloss"))

        # Protruding Pier Dive-Board + Brass Rail bottom-left
        dx, dy = self.DIVE_POS
        fg.extend(make_box_faces(dx + 20.0, dy + 30.0, 38.0, 88.0, 186.0, 16.0, (238, 240, 244), yaw=-0.36, top_color=(48, 198, 224)))
        raised_lines.append(((-255.0, 368.0, 38.0), (-175.0, 565.0, 58.0), (238, 194, 72), 8))

        return {
            "ground": ground,
            "floor_lines": floor_lines,
            "base": base,
            "mid_lines": mid_lines,
            "decals": decals,
            "decal_lines": decal_lines,
            "lid_decals": lid_decals,
            "glass": glass,
            "fg": fg,
            "raised_lines": raised_lines,
        }

    def dynamic_plane_faces(self, t_sec):
        """Render spinning beach tiki umbrella above the coconut bar."""
        faces = []
        kx, ky = self.TIKI_POS
        uz = 172.0
        n = 8
        ang0 = t_sec * 1.4
        r = 76.0
        for i in range(n):
            a1 = ang0 + 2.0 * math.pi * i / n
            a2 = ang0 + 2.0 * math.pi * (i + 1) / n
            col = (242, 68, 152) if i % 2 == 0 else (246, 236, 198)
            faces.append(([(kx, ky, uz + 24.0), (kx + math.cos(a1) * r, ky + math.sin(a1) * r, uz), (kx + math.cos(a2) * r, ky + math.sin(a2) * r, uz)], col, True))
        return faces

    def surface_info(self, x, y, z):
        """Return (ground_z, nx, ny, nz, surface_tag) at world (x, y, z)."""
        # Surfboard double kicker
        sx, sy0, sy1, szp = self.SURF_RAMP_X, self.SURF_RAMP_Y0, self.SURF_RAMP_Y1, self.SURF_PEAK_Z
        ymid = (sy0 + sy1) * 0.5
        if abs(x - sx) <= 60.0 and sy0 <= y <= sy1:
            if y >= ymid:
                t = (sy1 - y) / max(1.0, sy1 - ymid)
                gz = szp * max(0.0, min(1.0, t))
                ny = szp / max(1.0, sy1 - ymid)
                ln = math.hypot(1.0, ny)
                return gz, 0.0, ny / ln, 1.0 / ln, "popsicle_ramp"
            t = (y - sy0) / max(1.0, ymid - sy0)
            gz = szp * max(0.0, min(1.0, t))
            ny = -szp / max(1.0, ymid - sy0)
            ln = math.hypot(1.0, ny)
            return gz, 0.0, ny / ln, 1.0 / ln, "popsicle_ramp"

        # Lifeguard tower top & approach ramp
        tx, ty = self.TOWER_POS
        if abs(x - tx) <= 60.0 and abs(y - ty) <= 60.0 and z >= self.TOWER_H - 22.0:
            return self.TOWER_H, 0.0, 0.0, 1.0, "wood"
        if abs(x - tx) <= 50.0 and ty + 59.0 <= y <= ty + 165.0:
            t = (ty + 165.0 - y) / 106.0
            gz = self.TOWER_H * max(0.0, min(1.0, t))
            ny = self.TOWER_H / 106.0
            ln = math.hypot(1.0, ny)
            return gz, 0.0, ny / ln, 1.0 / ln, "popsicle_ramp"

        # Flamingo float top cushion
        fx, fy = self.FLAMINGO_POS
        if math.hypot(x - fx, y - fy) <= 58.0 and z >= 46.0:
            return 64.0, 0.0, 0.0, 1.0, "bikini_cup"

        # Tiki bar top
        kx, ky = self.TIKI_POS
        if abs(x - kx) <= 68.0 and abs(y - ky) <= 98.0 and z >= 58.0:
            return 74.0, 0.0, 0.0, 1.0, "wood"

        # Sandcastle mound
        cx, cy = self.CASTLE_POS
        cd = math.hypot(x - cx, y - cy)
        if cd <= 62.0 and z >= 38.0:
            return (96.0 if cd <= 32.0 else 56.0), 0.0, 0.0, 1.0, "sand"

        # Suntan oil slick puddle on sand
        ox, oy = self.OIL_POS
        if ((x - ox) / 92.0) ** 2 + ((y - oy) / 62.0) ** 2 <= 1.0:
            return 2.0, 0.0, 0.0, 1.0, "oil_slick"

        # Dive board extending out bottom-left
        lx, ly = rot_z(x - (self.DIVE_POS[0] + 20.0), y - (self.DIVE_POS[1] + 30.0), 0.36)
        if abs(lx) <= 44.0 and abs(ly) <= 93.0 and z >= 32.0:
            return 46.0, 0.0, 0.0, 1.0, "plastic"

        # Sandbox floor & perimeter walls vs boardwalk / ocean
        if abs(x) <= self.TRAY_HALF_W and abs(y) <= self.TRAY_HALF_H:
            return 0.0, 0.0, 0.0, 1.0, "sand"
        if abs(x) <= self.TRAY_HALF_W + self.WALL_T and abs(y) <= self.TRAY_HALF_H + self.WALL_T and z >= self.WALL_H - 18.0:
            return self.WALL_H - 6.0, 0.0, 0.0, 1.0, "wood"
        if abs(x) <= self.BOARDWALK_HALF_W and abs(y) <= self.BOARDWALK_HALF_H:
            return self.BOARDWALK_Z, 0.0, 0.0, 1.0, "hardwood"
        return self.OCEAN_Z, 0.0, 0.0, 1.0, "ottoman"

    def resolve_horizontal_colliders(self, board):
        """Collide cleanly with sandbox rim walls and detect beach gaps."""
        events = []
        tw, th = self.TRAY_HALF_W, self.TRAY_HALF_H
        if abs(board.x) < tw + 26.0 and abs(board.y) < th + 26.0 and board.z < self.WALL_H - 8.0 and not board.grinding:
            tapped = False
            if board.x > tw - 14.0 and abs(board.y) < th:
                board.x = tw - 14.0
                if board.vx > 0:
                    board.vx = -board.vx * 0.45
                    tapped = True
            elif board.x < -tw + 14.0 and abs(board.y) < th:
                board.x = -tw + 14.0
                if board.vx < 0:
                    board.vx = -board.vx * 0.45
                    tapped = True
            if board.y > th - 14.0 and abs(board.x) < tw:
                if not (-275.0 <= board.x <= -145.0 and board.z >= 32.0):
                    board.y = th - 14.0
                    if board.vy > 0:
                        board.vy = -board.vy * 0.45
                        tapped = True
            elif board.y < -th + 14.0 and abs(board.x) < tw:
                board.y = -th + 14.0
                if board.vy < 0:
                    board.vy = -board.vy * 0.45
                    tapped = True
            if tapped:
                events.append("wall_tap")

        if board.airborne and board.z > 65.0:
            fx, fy = self.FLAMINGO_POS
            if math.hypot(board.x - fx, board.y - fy) <= 78.0 and not board.objectives.get("cabana_peek"):
                board.objectives["cabana_peek"] = True
                events.append("cabana_peek")
            if abs(board.x - self.SURF_RAMP_X) <= 78.0 and self.SURF_RAMP_Y0 - 40.0 <= board.y <= self.SURF_RAMP_Y1 + 40.0:
                if board.z >= self.SURF_PEAK_Z + 28.0 and not board.objectives.get("oil_launch"):
                    board.objectives["oil_launch"] = True
                    events.append("oil_launch")
            if abs(board.x - (-215.0)) <= 76.0 and board.y >= self.TRAY_HALF_H - 12.0 and not board.objectives.get("thong_gap"):
                board.objectives["thong_gap"] = True
                events.append("thong_gap")
        return events
