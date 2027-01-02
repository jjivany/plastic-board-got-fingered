"""Level 5: 'Club Velvet Wood' (Indoor Skatepark) — Sleazy late-80s neon VIP lounge & bowl."""

import math

from park_snaking_hangers import GrindRail, make_box_faces, make_cylinder_faces, make_sphere_faces


class IndoorLoungePark:
    """3D indoor halfpipe, champagne stage, velvet VIP rail, and disco mirror ball."""

    LEVEL_ID = "indoor_lounge"
    TITLE = "Club Velvet Wood"
    SHORT_NAME = "LVL 5: VELVET LOUNGE"
    BACKDROP_COLORS = ((22, 10, 38), (94, 24, 98))
    SPAWN_POSE = (-185.0, 355.0, 1.0, -math.pi * 0.48)
    SHADOW_IN_SORT = True

    OBJECTIVES_SPEC = [
        ("velvet_rail", "Unhook The Velvet (VIP Rope Rail)"),
        ("pole_dance", "Pole Position (Disco Stage Spine)"),
        ("backseat_gap", "Backseat Action (Leather Funbox)"),
        ("deep_pocket", "Deep Pocket Air (Halfpipe Quarter)"),
        ("ken_sub", "Bass Sent Me (Subwoofer Launch)"),
    ]

    FLOOR_HALF_W = 420.0
    FLOOR_HALF_H = 520.0
    QP_W = 115.0  # Left and right maple quarterpipe banks
    QP_H = 128.0
    WALL_H = 148.0

    STAGE_POS = (0.0, -105.0)
    STAGE_H = 56.0
    BOOTH_POS = (-185.0, 155.0)
    SUB_POS = (145.0, -355.0)
    VIP_RAIL_X = 228.0

    def __init__(self):
        self.rails = []
        self.snake_gates = []
        self.static_labels = []
        self.battle_crate_spots = [
            (0.0, -105.0, 82.0),
            (-185.0, 155.0, 62.0),
            (185.0, 260.0, 26.0),
            (-215.0, -250.0, 26.0),
            (145.0, -355.0, 56.0),
            (0.0, 390.0, 26.0),
        ]
        self.battle_spawns = [
            (-185.0, 355.0, 2.0, -math.pi * 0.48),
            (185.0, -210.0, 2.0, math.pi * 0.56),
            (-225.0, -340.0, 2.0, math.pi * 0.25),
        ]
        self._build_world_data()

    def reset_surprises(self):
        pass

    def step_park(self, dt, board):
        pass

    def _build_world_data(self):
        self.grind_rails = [
            GrindRail(
                "Velvet VIP Rope",
                (self.VIP_RAIL_X, -320.0, 58.0),
                (self.VIP_RAIL_X, 275.0, 58.0),
                radius=20.0,
                material="velvet",
                bonus=360,
                obj_key="velvet_rail",
            ),
            GrindRail(
                "Champagne Pole Spine L",
                (-74.0, -215.0, 74.0),
                (-74.0, 15.0, 34.0),
                radius=19.0,
                material="brass",
                bonus=350,
                obj_key="pole_dance",
            ),
            GrindRail(
                "Champagne Pole Spine R",
                (74.0, -215.0, 74.0),
                (74.0, 15.0, 34.0),
                radius=19.0,
                material="brass",
                bonus=350,
                obj_key="pole_dance",
            ),
            GrindRail(
                "West Quarter Coping",
                (-self.FLOOR_HALF_W + 6.0, -460.0, self.QP_H + 4.0),
                (-self.FLOOR_HALF_W + 6.0, 460.0, self.QP_H + 4.0),
                radius=20.0,
                material="steel",
                bonus=320,
                obj_key="deep_pocket",
            ),
            GrindRail(
                "East Quarter Coping",
                (self.FLOOR_HALF_W - 6.0, -460.0, self.QP_H + 4.0),
                (self.FLOOR_HALF_W - 6.0, 460.0, self.QP_H + 4.0),
                radius=20.0,
                material="steel",
                bonus=320,
                obj_key="deep_pocket",
            ),
        ]

        self.snake_gates = [
            {"id": 0, "pos": (-185.0, 155.0, 58.0), "r": 58.0, "name": "Leather Booth"},
            {"id": 1, "pos": (-74.0, -105.0, 68.0), "r": 60.0, "name": "Pole Spine"},
            {"id": 2, "pos": (145.0, -355.0, 72.0), "r": 64.0, "name": "Bass Sent Me Sub"},
            {"id": 3, "pos": (self.VIP_RAIL_X, 0.0, 74.0), "r": 58.0, "name": "Velvet VIP Rope"},
            {"id": 4, "pos": (345.0, 290.0, 96.0), "r": 64.0, "name": "Halfpipe Stall"},
            {"id": 5, "pos": (-345.0, -180.0, 96.0), "r": 64.0, "name": "West Bowl Transfer"},
        ]

        self.static_labels = [
            {"pos": (0.0, -475.0, 4.0), "dir": (1.0, 0.0, 0.0), "text": "CLUB VELVET WOOD - BASS DROP", "color": (255, 86, 206), "size": 22},
            {"pos": (self.STAGE_POS[0], self.STAGE_POS[1], self.STAGE_H + 6.0), "dir": (1.0, 0.0, 0.0), "text": "MAIN STAGE", "color": (255, 224, 96), "size": 20},
            {"pos": (self.BOOTH_POS[0], self.BOOTH_POS[1], 42.0), "dir": (1.0, 0.0, 0.0), "text": "VIP BACKSEAT", "color": (255, 118, 168), "size": 19},
            {"pos": (self.SUB_POS[0], self.SUB_POS[1], 56.0), "dir": (1.0, 0.0, 0.0), "text": "BASS DROP", "color": (78, 232, 255), "size": 19},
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

        # Neon underground club tiled concrete + maple plaza
        ground.append(([(-1500.0, -1500.0, -80.0), (1500.0, -1500.0, -80.0), (1500.0, 1500.0, -80.0), (-1500.0, 1500.0, -80.0)], (20, 14, 34)))
        fw, fh = self.FLOOR_HALF_W, self.FLOOR_HALF_H
        base.append(([(-fw, -fh, 0.0), (fw, -fh, 0.0), (fw, fh, 0.0), (-fw, fh, 0.0)], (166, 118, 72)))
        for py in range(-int(fh) + 40, int(fh), 55):
            mid_lines.append(((-fw + self.QP_W, float(py), 0.6), (fw - self.QP_W, float(py), 0.6), (132, 88, 52), 2))

        # Smooth 10-segment Left & Right indoor maple quarterpipe transitions
        flat_x = fw - self.QP_W
        steps = 10
        for side in (-1.0, 1.0):
            for s in range(steps):
                t0, t1 = s / steps, (s + 1) / steps
                x0 = side * (flat_x + t0 * self.QP_W)
                x1 = side * (flat_x + t1 * self.QP_W)
                z0 = self.QP_H * (t0 ** 1.65)
                z1 = self.QP_H * (t1 ** 1.65)
                col = (198, 148, 96) if s % 2 == 0 else (182, 134, 84)
                quad = [(x0, -fh + 20.0, z0), (x1, -fh + 20.0, z1), (x1, fh - 20.0, z1), (x0, fh - 20.0, z0)]
                if side < 0:
                    quad.reverse()
                fg.append((quad, col, "gloss"))
            cx = side * (fw - 6.0)
            raised_lines.append(((cx, -460.0, self.QP_H + 4.0), (cx, 460.0, self.QP_H + 4.0), (222, 232, 242), 7))

        # North & South neon club back-walls
        fg.extend(make_box_faces(0.0, -fh - 14.0, self.WALL_H * 0.5, fw * 2.0 + 36.0, 28.0, self.WALL_H, (42, 18, 62), top_color=(248, 68, 186)))
        fg.extend(make_box_faces(0.0, fh + 14.0, 22.0, fw * 2.0 + 36.0, 28.0, 44.0, (42, 18, 62), top_color=(72, 222, 246)))
        raised_lines.append(((-fw, -fh - 2.0, 96.0), (fw, -fh - 2.0, 96.0), (255, 66, 206), 6))
        raised_lines.append(((-fw, -fh - 2.0, 56.0), (fw, -fh - 2.0, 56.0), (72, 234, 255), 5))

        # Center Crimson Velvet Champagne Stage & Brass Dance Pole + Spine Rails
        sx, sy = self.STAGE_POS
        fg.extend(make_box_faces(sx, sy, self.STAGE_H * 0.5, 196.0, 196.0, self.STAGE_H, (124, 22, 46), top_color=(188, 36, 78)))
        # Runway kicker south of stage
        fg.append(([(sx - 68.0, sy + 205.0, 0.0), (sx + 68.0, sy + 205.0, 0.0), (sx + 68.0, sy + 98.0, self.STAGE_H), (sx - 68.0, sy + 98.0, self.STAGE_H)], (162, 28, 68), True))
        # Twin brass spine rails + central tall sculpted brass pole + velvet stage top
        raised_lines.append(((-74.0, -215.0, 74.0), (-74.0, 15.0, 34.0), (236, 198, 72), 8))
        raised_lines.append(((74.0, -215.0, 74.0), (74.0, 15.0, 34.0), (236, 198, 72), 8))
        fg.extend(make_cylinder_faces(sx, sy, self.STAGE_H, 235.0, 9.0, 14, (238, 198, 76), (255, 232, 128), shade="chrome"))

        # Velvet VIP Rope & Gold Stanchions East
        vx = self.VIP_RAIL_X
        for py in (-320.0, -120.0, 80.0, 275.0):
            fg.extend(make_cylinder_faces(vx, py, 0.0, 58.0, 9.0, 12, (218, 178, 64), (255, 226, 98), shade="chrome"))
        raised_lines.append(((vx, -320.0, 58.0), (vx, 275.0, 58.0), (236, 38, 118), 10))

        # Tufted Red Leather "Backseat" Funbox + Velvet bolsters West-South
        bx, by = self.BOOTH_POS
        fg.extend(make_box_faces(bx, by, 19.0, 134.0, 148.0, 38.0, (148, 24, 38), top_color=(196, 38, 64)))
        fg.extend(make_cylinder_faces(bx - 52.0, by, 32.0, 44.0, 16.0, 12, (196, 32, 64), (228, 56, 92), shade="velvet"))
        fg.append(([(bx - 67.0, by + 138.0, 0.0), (bx + 67.0, by + 138.0, 0.0), (bx + 67.0, by + 74.0, 38.0), (bx - 67.0, by + 74.0, 38.0)], (172, 32, 48), "velvet"))
        fg.append(([(bx - 67.0, by - 138.0, 0.0), (bx + 67.0, by - 138.0, 0.0), (bx + 67.0, by - 74.0, 38.0), (bx - 67.0, by - 74.0, 38.0)], (172, 32, 48), "velvet"))

        # Bass Subwoofer "Bass Sent Me" Kicker North-East
        kx, ky = self.SUB_POS
        fg.extend(make_box_faces(kx, ky, 26.0, 128.0, 116.0, 52.0, (32, 34, 42), top_color=(52, 56, 72)))
        fg.extend(make_cylinder_faces(kx, ky, 52.0, 62.0, 38.0, 18, (28, 30, 38), (242, 72, 186), shade="chrome"))
        fg.extend(make_sphere_faces(kx, ky, 62.0, 18.0, u_segs=12, v_segs=4, color=(255, 86, 206), shade="gloss"))
        fg.append(([(kx - 58.0, ky + 138.0, 0.0), (kx + 58.0, ky + 138.0, 0.0), (kx + 58.0, ky + 58.0, 54.0), (kx - 58.0, ky + 58.0, 54.0)], (72, 224, 246), "gloss"))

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
        """Render high-poly rotating faceted disco mirror ball above the main champagne stage."""
        faces = []
        sx, sy = self.STAGE_POS
        mz = 248.0
        u_n, v_n = 12, 5
        ang0 = t_sec * 1.6
        r = 34.0
        for iv in range(v_n):
            p0 = -0.5 * math.pi + math.pi * iv / v_n
            p1 = -0.5 * math.pi + math.pi * (iv + 1) / v_n
            cp0, sp0 = math.cos(p0), math.sin(p0)
            cp1, sp1 = math.cos(p1), math.sin(p1)
            for iu in range(u_n):
                a1 = ang0 + 2.0 * math.pi * iu / u_n
                a2 = ang0 + 2.0 * math.pi * (iu + 1) / u_n
                shimmer = 180 + int(70 * math.sin(t_sec * 5.0 + iu * 0.9 + iv))
                col = (min(255, shimmer), 218, 255) if (iu + iv) % 2 == 0 else (248, 92, min(255, shimmer))
                faces.append((
                    [
                        (sx + r * cp0 * math.cos(a1), sy + r * cp0 * math.sin(a1), mz + r * sp0),
                        (sx + r * cp0 * math.cos(a2), sy + r * cp0 * math.sin(a2), mz + r * sp0),
                        (sx + r * cp1 * math.cos(a2), sy + r * cp1 * math.sin(a2), mz + r * sp1),
                        (sx + r * cp1 * math.cos(a1), sy + r * cp1 * math.sin(a1), mz + r * sp1),
                    ],
                    col,
                    "chrome",
                ))
        return faces

    def surface_info(self, x, y, z):
        """Return (ground_z, nx, ny, nz, surface_tag) at world (x, y, z)."""
        fw, fh = self.FLOOR_HALF_W, self.FLOOR_HALF_H
        flat_x = fw - self.QP_W
        if abs(x) >= flat_x and abs(x) <= fw and abs(y) <= fh:
            side = 1.0 if x > 0 else -1.0
            t = max(0.0, min(1.0, (abs(x) - flat_x) / self.QP_W))
            gz = self.QP_H * (t ** 1.65)
            slope = (self.QP_H / self.QP_W) * 1.65 * (max(0.04, t) ** 0.65)
            nx = -side * slope
            ln = math.hypot(nx, 1.0)
            return gz, nx / ln, 0.0, 1.0 / ln, "indoor_wood"

        # Stage + Runway
        sx, sy = self.STAGE_POS
        if abs(x - sx) <= 98.0 and abs(y - sy) <= 98.0 and z >= self.STAGE_H - 20.0:
            return self.STAGE_H, 0.0, 0.0, 1.0, "velvet"
        if abs(x - sx) <= 68.0 and sy + 98.0 <= y <= sy + 205.0:
            t = (sy + 205.0 - y) / 107.0
            gz = self.STAGE_H * max(0.0, min(1.0, t))
            ny = self.STAGE_H / 107.0
            ln = math.hypot(1.0, ny)
            return gz, 0.0, ny / ln, 1.0 / ln, "velvet"

        # Leather Booth Funbox
        bx, by = self.BOOTH_POS
        if abs(x - bx) <= 67.0 and abs(y - by) <= 74.0 and z >= 22.0:
            return 38.0, 0.0, 0.0, 1.0, "leather"
        if abs(x - bx) <= 67.0 and by + 74.0 < y <= by + 138.0:
            t = (by + 138.0 - y) / 64.0
            gz = 38.0 * max(0.0, min(1.0, t))
            ny = 38.0 / 64.0
            ln = math.hypot(1.0, ny)
            return gz, 0.0, ny / ln, 1.0 / ln, "leather"
        if abs(x - bx) <= 67.0 and by - 138.0 <= y < by - 74.0:
            t = (y - (by - 138.0)) / 64.0
            gz = 38.0 * max(0.0, min(1.0, t))
            ny = -38.0 / 64.0
            ln = math.hypot(1.0, ny)
            return gz, 0.0, ny / ln, 1.0 / ln, "leather"

        # Subwoofer kicker
        kx, ky = self.SUB_POS
        if abs(x - kx) <= 64.0 and abs(y - ky) <= 58.0 and z >= 34.0:
            return 56.0, 0.0, 0.0, 1.0, "popsicle_ramp"
        if abs(x - kx) <= 58.0 and ky + 58.0 < y <= ky + 138.0:
            t = (ky + 138.0 - y) / 80.0
            gz = 54.0 * max(0.0, min(1.0, t))
            ny = 54.0 / 80.0
            ln = math.hypot(1.0, ny)
            return gz, 0.0, ny / ln, 1.0 / ln, "popsicle_ramp"

        if abs(x) <= fw and abs(y) <= fh:
            return 0.0, 0.0, 0.0, 1.0, "indoor_wood"
        return -80.0, 0.0, 0.0, 1.0, "ottoman"

    def resolve_horizontal_colliders(self, board):
        """Contain skaters inside club bowl walls and award lounge objectives."""
        events = []
        fw, fh = self.FLOOR_HALF_W, self.FLOOR_HALF_H
        tapped = False
        if board.x > fw - 12.0 and not board.grinding:
            board.x = fw - 12.0
            if board.vx > 0:
                board.vx = -board.vx * 0.55
                tapped = True
        elif board.x < -fw + 12.0 and not board.grinding:
            board.x = -fw + 12.0
            if board.vx < 0:
                board.vx = -board.vx * 0.55
                tapped = True
        if board.y > fh - 12.0:
            board.y = fh - 12.0
            if board.vy > 0:
                board.vy = -board.vy * 0.55
                tapped = True
        elif board.y < -fh + 12.0:
            board.y = -fh + 12.0
            if board.vy < 0:
                board.vy = -board.vy * 0.55
                tapped = True
        if tapped:
            events.append("wall_tap")

        kx, ky = self.SUB_POS
        if math.hypot(board.x - kx, board.y - ky) <= 68.0 and board.z >= 48.0 and board.vz < 190.0:
            board.vz = max(board.vz, 345.0)
            board.airborne = True
            events.append("ken_sub")

        bx, by = self.BOOTH_POS
        if board.airborne and board.z >= 46.0 and abs(board.x - bx) <= 84.0 and abs(board.y - by) <= 88.0:
            if not board.objectives.get("backseat_gap"):
                board.objectives["backseat_gap"] = True
                events.append("backseat_gap")

        if board.airborne and board.z >= self.QP_H + 34.0 and abs(board.x) >= fw - self.QP_W - 20.0:
            if not board.objectives.get("deep_pocket"):
                board.objectives["deep_pocket"] = True
                events.append("deep_pocket")
        return events
