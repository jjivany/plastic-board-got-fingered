"""Level 1: 'Snaking Hangers' — 3D geometry, surface heightfield, grind rails, and colliders.

Closely models every physical detail of the DIY fingerboarding tray mockup:
- Hardwood floor & stitched black leather ottoman base
- 24-pack cardboard tray with packing tape & 'Bird-Beak' coloring page floor
- Top-left Red Canister with tan lid smear
- Mid-left translucent Tape Roll
- Center Brick-Built Twin-Prop Airplane with spinning propellers & tan gear wheel
- Mid-right Popsicle-Stick Flame Grind Rail
- Bottom-center/right 'Ramp for finger boarding' 15-slat popsicle double ramp
- Bottom-left protruding White Plastic Clothes Hanger
"""

import math


def rot_z(x, y, ang):
    """Rotate 2D point (x, y) by angle in radians."""
    ca = math.cos(ang)
    sa = math.sin(ang)
    return x * ca - y * sa, x * sa + y * ca


def make_box_faces(cx, cy, cz, sx, sy, sz, color, yaw=0.0, top_color=None, skip_bottom=True, skip_top=False):
    """Build shaded quad faces for an oriented 3D box centered at (cx, cy, cz)."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    local = [
        (-hx, -hy, -hz),
        (hx, -hy, -hz),
        (hx, hy, -hz),
        (-hx, hy, -hz),
        (-hx, -hy, hz),
        (hx, -hy, hz),
        (hx, hy, hz),
        (-hx, hy, hz),
    ]
    pts = []
    for lx, ly, lz in local:
        rx, ry = rot_z(lx, ly, yaw)
        pts.append((cx + rx, cy + ry, cz + lz))

    faces = [
        ([pts[0], pts[1], pts[5], pts[4]], color, True),  # -Y north
        ([pts[1], pts[2], pts[6], pts[5]], color, True),  # +X east
        ([pts[2], pts[3], pts[7], pts[6]], color, True),  # +Y south
        ([pts[3], pts[0], pts[4], pts[7]], color, True),  # -X west
    ]
    if not skip_top:
        faces.insert(0, ([pts[4], pts[5], pts[6], pts[7]], top_color or color, True))  # +Z top
    if not skip_bottom:
        faces.append(([pts[3], pts[2], pts[1], pts[0]], color, True))
    return faces


def make_cylinder_faces(cx, cy, z0, z1, radius, sides, side_color, top_color, label_band=None, shade=True):
    """Build 3D cylinder side quads and top cap polygon."""
    faces = []
    ring_bot = []
    ring_top = []
    for i in range(sides):
        a = (2.0 * math.pi * i) / sides
        px = cx + math.cos(a) * radius
        py = cy + math.sin(a) * radius
        ring_bot.append((px, py, z0))
        ring_top.append((px, py, z1))

    for i in range(sides):
        j = (i + 1) % sides
        if label_band is not None:
            zb0, zb1, bcol = label_band
            faces.append(([ring_bot[i], ring_bot[j], (ring_bot[j][0], ring_bot[j][1], zb0), (ring_bot[i][0], ring_bot[i][1], zb0)], side_color, shade))
            faces.append(([(ring_bot[i][0], ring_bot[i][1], zb0), (ring_bot[j][0], ring_bot[j][1], zb0), (ring_bot[j][0], ring_bot[j][1], zb1), (ring_bot[i][0], ring_bot[i][1], zb1)], bcol, shade))
            faces.append(([(ring_bot[i][0], ring_bot[i][1], zb1), (ring_bot[j][0], ring_bot[j][1], zb1), ring_top[j], ring_top[i]], side_color, shade))
        else:
            faces.append(([ring_bot[i], ring_bot[j], ring_top[j], ring_top[i]], side_color, shade))

    faces.append((ring_top, top_color, shade))
    return faces


def make_torus_faces(cx, cy, cz, major_r, minor_r, segs=16, ring_segs=8, color=(248, 86, 174), shade="gloss"):
    """Build high-poly 3D torus ring (pool float, dune tube, or neon halo)."""
    faces = []
    for i in range(segs):
        u0 = (2.0 * math.pi * i) / segs
        u1 = (2.0 * math.pi * (i + 1)) / segs
        cu0, su0 = math.cos(u0), math.sin(u0)
        cu1, su1 = math.cos(u1), math.sin(u1)
        for j in range(ring_segs):
            v0 = (2.0 * math.pi * j) / ring_segs
            v1 = (2.0 * math.pi * (j + 1)) / ring_segs
            if math.sin((v0 + v1) * 0.5) < -0.55:
                continue
            def pt(cu, su, v):
                rr = major_r + minor_r * math.cos(v)
                return (cx + cu * rr, cy + su * rr, cz + minor_r * math.sin(v))
            faces.append(([pt(cu0, su0, v0), pt(cu1, su1, v0), pt(cu1, su1, v1), pt(cu0, su0, v1)], color, shade))
    return faces


def make_sphere_faces(cx, cy, cz, radius, u_segs=12, v_segs=6, color=(236, 240, 248), shade="gloss", alt_color=None):
    """Build high-poly lat-long 3D sphere or dome (disco balls, palm coconuts, balloons)."""
    faces = []
    for iv in range(v_segs):
        phi0 = -0.5 * math.pi + math.pi * iv / v_segs
        phi1 = -0.5 * math.pi + math.pi * (iv + 1) / v_segs
        cp0, sp0 = math.cos(phi0), math.sin(phi0)
        cp1, sp1 = math.cos(phi1), math.sin(phi1)
        for iu in range(u_segs):
            th0 = 2.0 * math.pi * iu / u_segs
            th1 = 2.0 * math.pi * (iu + 1) / u_segs
            p00 = (cx + radius * cp0 * math.cos(th0), cy + radius * cp0 * math.sin(th0), cz + radius * sp0)
            p10 = (cx + radius * cp0 * math.cos(th1), cy + radius * cp0 * math.sin(th1), cz + radius * sp0)
            p11 = (cx + radius * cp1 * math.cos(th1), cy + radius * cp1 * math.sin(th1), cz + radius * sp1)
            p01 = (cx + radius * cp1 * math.cos(th0), cy + radius * cp1 * math.sin(th0), cz + radius * sp1)
            col = alt_color if (alt_color is not None and (iu + iv) % 2 == 1) else color
            faces.append(([p00, p10, p11, p01], col, shade))
    return faces


def build_sculpted_bikini_faces(
    cx,
    cy,
    cz,
    scale=1.0,
    tilt_z=0.0,
    main_c=(246, 58, 148),
    shade_c=(186, 32, 102),
    trim_c=(255, 224, 96),
    include_bottoms=False,
):
    """Build high-poly velvety domed bikini top (curved cups, bow-tie, piping & straps)."""
    faces = []
    faces.extend(make_sphere_faces(cx, cy + 8.0 * scale, cz + 7.0 * scale, 7.5 * scale, u_segs=8, v_segs=4, color=trim_c, shade="chrome"))
    for bow_s in (-1.0, 1.0):
        faces.append(([
            (cx, cy + 8.0 * scale, cz + 6.0 * scale),
            (cx + bow_s * 16.0 * scale, cy + 2.0 * scale, cz + 11.0 * scale),
            (cx + bow_s * 16.0 * scale, cy + 16.0 * scale, cz + 10.0 * scale),
        ], trim_c, "velvet"))

    u_n = 6
    rx = 39.0 * scale
    ry = 34.0 * scale
    height = 24.0 * scale
    for side in (-1.0, 1.0):
        ccx = cx + side * 48.0 * scale
        ccy = cy + 6.0 * scale
        zr = cz + side * tilt_z * 0.45

        def cup_pt(u_t, v_t):
            ang = 0.25 + u_t * (math.pi * 1.15)
            rad_mul = math.sin(v_t * math.pi * 0.5)
            lx = side * (-math.cos(ang)) * rx * rad_mul
            ly = math.sin(ang) * ry * rad_mul - (1.0 - rad_mul) * 6.0 * scale
            lz = math.cos(v_t * math.pi * 0.5) * height
            return (ccx + lx, ccy + ly, zr + lz)

        apex = cup_pt(0.5, 0.0)
        for iu in range(u_n):
            u0 = iu / u_n
            u1 = (iu + 1) / u_n
            p_m0 = cup_pt(u0, 0.55)
            p_m1 = cup_pt(u1, 0.55)
            p_b0 = cup_pt(u0, 1.0)
            p_b1 = cup_pt(u1, 1.0)
            col_top = shade_c if iu % 2 else main_c
            faces.append(([apex, p_m0, p_m1], col_top, "velvet"))
            faces.append(([p_m0, p_b0, p_b1, p_m1], main_c if iu != u_n - 1 else shade_c, "velvet"))
            if iu in (0, 2, 4):
                p_r0 = (p_b0[0], p_b0[1], p_b0[2] - 2.5 * scale)
                p_r1 = (p_b1[0], p_b1[1], p_b1[2] - 2.5 * scale)
                faces.append(([p_b0, p_r0, p_r1, p_b1], trim_c, "gloss"))

        h0 = (ccx - side * 4.0 * scale, ccy - 28.0 * scale, zr + 10.0 * scale)
        h1 = (ccx + side * 12.0 * scale, ccy - 72.0 * scale, zr + 7.0 * scale)
        h2 = (ccx + side * 26.0 * scale, ccy - 118.0 * scale, zr + 3.0 * scale)
        for pa, pb in ((h0, h1), (h1, h2)):
            faces.append(([
                (pa[0] - 4.0 * scale, pa[1], pa[2]),
                (pa[0] + 4.0 * scale, pa[1], pa[2]),
                (pb[0] + 4.0 * scale, pb[1], pb[2]),
                (pb[0] - 4.0 * scale, pb[1], pb[2]),
            ], shade_c, "velvet"))
        faces.append(([
            (ccx + side * 36.0 * scale, ccy + 16.0 * scale, zr + 2.0 * scale),
            (ccx + side * 36.0 * scale, ccy + 24.0 * scale, zr + 2.0 * scale),
            (ccx + side * 106.0 * scale, ccy + 34.0 * scale, zr - 3.0 * scale),
            (ccx + side * 106.0 * scale, ccy + 26.0 * scale, zr - 3.0 * scale),
        ], shade_c, "velvet"))
        faces.extend(make_sphere_faces(ccx + side * 106.0 * scale, ccy + 30.0 * scale, zr - 2.0 * scale, 4.5 * scale, u_segs=6, v_segs=3, color=trim_c, shade="chrome"))

    if include_bottoms:
        by = cy + 92.0 * scale
        bz = cz + 2.0 * scale
        faces.append(([
            (cx - 46.0 * scale, by - 16.0 * scale, bz),
            (cx + 46.0 * scale, by - 16.0 * scale, bz),
            (cx + 12.0 * scale, by + 34.0 * scale, bz),
            (cx - 12.0 * scale, by + 34.0 * scale, bz),
        ], main_c, "velvet"))
        for s_hip in (-1.0, 1.0):
            faces.append(([
                (cx + s_hip * 46.0 * scale, by - 16.0 * scale, bz),
                (cx + s_hip * 68.0 * scale, by - 10.0 * scale, bz),
                (cx + s_hip * 66.0 * scale, by - 4.0 * scale, bz),
                (cx + s_hip * 42.0 * scale, by - 10.0 * scale, bz),
            ], trim_c, "gloss"))
    return faces


class GrindRail:
    """3D line-segment rail collider with name, material tag, and optional objective key."""

    def __init__(self, name, p1, p2, radius=14.0, material="wood", bonus=250, obj_key=None):
        self.name = name
        self.p1 = p1  # (x, y, z)
        self.p2 = p2  # (x, y, z)
        self.radius = radius
        self.material = material
        self.bonus = bonus
        self.obj_key = obj_key


class SnakingHangersPark:
    """Complete 3D world model & skate surface query engine for Level 1."""

    LEVEL_ID = "snaking_hangers"
    TITLE = "Snaking Hangers"
    SHORT_NAME = "LVL 1: SNAKING HANGERS"
    BACKDROP_COLORS = ((176, 166, 150), (118, 82, 48))
    SPAWN_POSE = (-135.0, 285.0, 1.0, -math.pi * 0.48)

    OBJECTIVES_SPEC = [
        ("hangar_gap", "Hangar Gap (Over Brick Plane)"),
        ("red_lid", "Red Lid Drop (Land on Canister)"),
        ("flame_rail", "Flame Stick 50-50 (Right Rail)"),
        ("ramp_air", "Glue-Seam Air (Popsicle Ramp)"),
        ("hanger_snake", "Snaking The Hanger (Plastic Hook)"),
    ]

    # Tray playable bounds
    TRAY_W = 680.0
    TRAY_H = 920.0
    TRAY_HALF_W = 340.0
    TRAY_HALF_H = 460.0
    WALL_H = 54.0
    WALL_T = 20.0

    # Ottoman & outer bounds
    OTT_HALF_W = 475.0
    OTT_HALF_H = 585.0
    OTT_Z = -30.0
    FLOOR_Z = -135.0

    # Key obstacle coordinates
    CANISTER_POS = (-178.0, -312.0)
    CANISTER_R = 112.0
    CANISTER_LID_R = 116.0
    CANISTER_H = 148.0

    TAPE_POS = (-308.0, -108.0)
    TAPE_R = 42.0
    TAPE_H = 52.0

    PLANE_POS = (52.0, -135.0)
    PLANE_YAW = -0.46  # Nose pointing up-left (~-26 deg)
    PLANE_H = 74.0

    FLAME_RAIL_X = 256.0
    FLAME_RAIL_Y0 = -188.0
    FLAME_RAIL_Y1 = 18.0
    FLAME_RAIL_Z = 38.0

    RAMP_X0 = -58.0
    RAMP_X1 = 218.0
    RAMP_Y0 = 88.0
    RAMP_Y1 = 368.0
    RAMP_SPINE_Y = 228.0
    RAMP_PEAK_Z = 68.0
    RAMP_FRONT_Z = 5.0
    RAMP_BACK_Z = 18.0

    HANGER_STEM_A = (-252.0, 444.0, 42.0)
    HANGER_STEM_B = (-316.0, 542.0, 46.0)
    HANGER_BAR_A = (-418.0, 514.0, 46.0)
    HANGER_BAR_B = (-212.0, 570.0, 46.0)

    def __init__(self):
        self.static_ground_polys = []
        self.static_decals = []
        self.lid_decals = []
        self.static_lines = []
        self.static_labels = []
        self.static_3d_faces = []
        self.grind_rails = []
        self.snake_gates = []
        self.prop_spin_boost = 0.0
        self.plane_wobble = 0.0
        self.battle_crate_spots = [
            (160.0, -320.0, 28.0),
            (-150.0, 20.0, 28.0),
            (165.0, 20.0, 28.0),
            (-185.0, 250.0, 28.0),
            (80.0, 228.0, 74.0),
            (0.0, -360.0, 28.0),
            (20.0, 390.0, 28.0),
        ]
        self.battle_spawns = [
            (-120.0, 290.0, 2.0, -1.4),
            (180.0, -290.0, 2.0, 2.1),
            (-160.0, -40.0, 2.0, 0.3),
            (170.0, 310.0, 2.0, -2.0),
        ]

        self._build_rails()
        self._build_snake_gates()
        self._build_static_geometry()

    def _build_rails(self):
        self.grind_rails = [
            GrindRail(
                "Flame Stick Rail",
                (self.FLAME_RAIL_X, self.FLAME_RAIL_Y0, self.FLAME_RAIL_Z),
                (self.FLAME_RAIL_X, self.FLAME_RAIL_Y1, self.FLAME_RAIL_Z),
                radius=18.0,
                material="wood",
                bonus=300,
                obj_key="flame_rail",
            ),
            GrindRail(
                "Glue-Seam Spine",
                (self.RAMP_X0, self.RAMP_SPINE_Y, self.RAMP_PEAK_Z),
                (self.RAMP_X1, self.RAMP_SPINE_Y, self.RAMP_PEAK_Z),
                radius=15.0,
                material="wood",
                bonus=250,
            ),
            GrindRail(
                "Ramp Side Coping",
                (self.RAMP_X0, self.RAMP_Y1, self.RAMP_FRONT_Z),
                (self.RAMP_X0, self.RAMP_SPINE_Y, self.RAMP_PEAK_Z),
                radius=14.0,
                material="wood",
                bonus=200,
            ),
            GrindRail(
                "White Plastic Hanger",
                self.HANGER_BAR_A,
                self.HANGER_BAR_B,
                radius=19.0,
                material="hanger",
                bonus=450,
                obj_key="hanger_snake",
            ),
            GrindRail(
                "Hanger Stem",
                self.HANGER_STEM_A,
                self.HANGER_STEM_B,
                radius=15.0,
                material="hanger",
                bonus=350,
                obj_key="hanger_snake",
            ),
            # Left & Right Brick Plane wing spars
            self._plane_rail("Brick Wing Rail", (-108.0, -28.0, 44.0), (108.0, -28.0, 44.0), bonus=380),
            self._plane_rail("Brick Tail Boom", (0.0, -10.0, 38.0), (0.0, 102.0, 42.0), bonus=350),
            # Cardboard tray side lips
            GrindRail("Left Tray Coping", (-self.TRAY_HALF_W, -440.0, self.WALL_H), (-self.TRAY_HALF_W, 440.0, self.WALL_H), radius=14.0, material="cardboard", bonus=200),
            GrindRail("Right Tray Coping", (self.TRAY_HALF_W, -440.0, self.WALL_H), (self.TRAY_HALF_W, 440.0, self.WALL_H), radius=14.0, material="cardboard", bonus=200),
        ]

    def _plane_rail(self, name, lp1, lp2, bonus=350):
        px, py = self.PLANE_POS
        x1, y1 = rot_z(lp1[0], lp1[1], self.PLANE_YAW)
        x2, y2 = rot_z(lp2[0], lp2[1], self.PLANE_YAW)
        return GrindRail(name, (px + x1, py + y1, lp1[2]), (px + x2, py + y2, lp2[2]), radius=16.0, material="lego", bonus=bonus)

    def _build_snake_gates(self):
        # 7 looping slalom gates weaving around every iconic piece of the mockup
        self.snake_gates = [
            {"id": 0, "name": "Canister Approach", "pos": (-55.0, -235.0, 22.0), "r": 54.0, "min_z": 0.0},
            {"id": 1, "name": "Red Lid Orbit", "pos": (-275.0, -220.0, 22.0), "r": 54.0, "min_z": 0.0},
            {"id": 2, "name": "Tape Roll Cut", "pos": (-215.0, -55.0, 22.0), "r": 54.0, "min_z": 0.0},
            {"id": 3, "name": "Hangar Flyover", "pos": (52.0, -135.0, 74.0), "r": 76.0, "min_z": 28.0},
            {"id": 4, "name": "Flame Stick Pass", "pos": (245.0, -65.0, 40.0), "r": 58.0, "min_z": 0.0},
            {"id": 5, "name": "Glue-Seam Crest", "pos": (80.0, 228.0, 72.0), "r": 64.0, "min_z": 42.0},
            {"id": 6, "name": "Snaking The Hanger", "pos": (-272.0, 465.0, 48.0), "r": 68.0, "min_z": 0.0},
        ]

    def _build_static_geometry(self):
        # 1. Warm honey-oak hardwood floor planks below the ottoman
        for ix in range(-4, 4):
            x0, x1 = ix * 360.0, (ix + 1) * 360.0
            shade = 152 + ((ix * 17) % 18) - 9
            col = (shade, int(shade * 0.68), int(shade * 0.39))
            self.static_ground_polys.append(([(x0, -1500.0, self.FLOOR_Z), (x1, -1500.0, self.FLOOR_Z), (x1, 1500.0, self.FLOOR_Z), (x0, 1500.0, self.FLOOR_Z)], col))
            self.static_lines.append(((x0, -1500.0, self.FLOOR_Z + 0.5), (x0, 1500.0, self.FLOOR_Z + 0.5), (105, 68, 36), 2))
            for jy in range(-3, 4):
                yy = jy * 420.0 + (ix % 2) * 190.0
                self.static_lines.append(((x0, yy, self.FLOOR_Z + 0.5), (x1, yy, self.FLOOR_Z + 0.5), (108, 70, 38), 2))

        # 2. Black stitched leather ottoman cushion
        ow, oh = self.OTT_HALF_W, self.OTT_HALF_H
        self.static_3d_faces.extend(
            make_box_faces(0.0, 0.0, (self.FLOOR_Z + self.OTT_Z) * 0.5, ow * 2.0, oh * 2.0, self.OTT_Z - self.FLOOR_Z, (22, 24, 28), top_color=(32, 34, 40))
        )
        # Cushion seam lines & white double-stitching on ottoman top
        for sx in (-ow + 95, ow - 95):
            self.static_lines.append(((sx, -oh + 12, self.OTT_Z + 0.5), (sx, oh - 12, self.OTT_Z + 0.5), (190, 195, 205), 2))
            self.static_lines.append(((sx + 6, -oh + 12, self.OTT_Z + 0.5), (sx + 6, oh - 12, self.OTT_Z + 0.5), (190, 195, 205), 1))
        self.static_lines.append(((-ow + 12, 0.0, self.OTT_Z + 0.5), (ow - 12, 0.0, self.OTT_Z + 0.5), (185, 190, 200), 2))

        # 3. Cardboard 24-pack tray base & outer skirt down to ottoman
        tw, th = self.TRAY_HALF_W, self.TRAY_HALF_H
        self.static_3d_faces.extend(
            make_box_faces(0.0, 0.0, self.OTT_Z * 0.5, (tw + self.WALL_T) * 2.0, (th + self.WALL_T) * 2.0, -self.OTT_Z, (148, 118, 86), top_color=(184, 150, 114))
        )
        # Tray outer cardboard rim walls (4 perimeter rails)
        wt = self.WALL_T
        wh = self.WALL_H
        # North wall (-Y)
        self.static_3d_faces.extend(make_box_faces(0.0, -th - wt * 0.5, wh * 0.5, (tw + wt) * 2.0, wt, wh, (142, 112, 82), top_color=(188, 156, 120)))
        # South wall (+Y) - left gap slightly lower where hanger clips on
        self.static_3d_faces.extend(make_box_faces(40.0, th + wt * 0.5, wh * 0.5, (tw + wt) * 2.0 - 80.0, wt, wh, (150, 120, 88), top_color=(192, 162, 126)))
        # West wall (-X) with printed 24-pack silver/black label graphic
        self.static_3d_faces.extend(make_box_faces(-tw - wt * 0.5, 0.0, wh * 0.5, wt, th * 2.0, wh, (212, 216, 222), top_color=(172, 144, 114)))
        self.static_3d_faces.extend(make_box_faces(-tw - wt * 0.5, 190.0, wh * 0.6, wt + 2.0, 220.0, wh * 0.65, (32, 36, 44), top_color=(42, 46, 56)))
        # East wall (+X) with printed white/dark beverage carton band
        self.static_3d_faces.extend(make_box_faces(tw + wt * 0.5, 0.0, wh * 0.5, wt, th * 2.0, wh, (198, 202, 208), top_color=(168, 142, 114)))
        self.static_3d_faces.extend(make_box_faces(tw + wt * 0.5, -140.0, wh * 0.62, wt + 2.0, 320.0, wh * 0.55, (42, 48, 58), top_color=(215, 220, 226)))

        # Subtle corner tape transitions / quarter lips inside left & right walls
        self.static_decals.append(([(-tw, -420, 0.8), (-tw + 26, -420, 0.8), (-tw + 26, 420, 0.8), (-tw, 420, 0.8)], (196, 174, 146)))
        self.static_decals.append(([(tw - 26, -420, 0.8), (tw, -420, 0.8), (tw, 420, 0.8), (tw - 26, 420, 0.8)], (196, 174, 146)))

        # 4. Inner blue-trimmed cardboard floor deck (matches photo's blue taped border!)
        bw, bh = 304.0, 420.0
        self.static_decals.append(([(-bw, -bh, 0.6), (bw, -bh, 0.6), (bw, bh, 0.6), (-bw, bh, 0.6)], (64, 96, 128)))
        self.static_decals.append(([(-bw + 16, -bh + 16, 0.8), (bw - 16, -bh + 16, 0.8), (bw - 16, bh - 16, 0.8), (-bw + 16, bh - 16, 0.8)], (192, 162, 130)))

        # Glossy clear packing tape sheen strips around border
        tape_col = (212, 194, 170)
        self.static_decals.append(([(-288, -408, 0.9), (-262, -408, 0.9), (-262, 395, 0.9), (-288, 395, 0.9)], tape_col))
        self.static_decals.append(([(262, -408, 0.9), (288, -408, 0.9), (288, 395, 0.9), (262, 395, 0.9)], tape_col))

        # 5. White printed 'Bird-Beak' coloring page taped to the center floor
        px0, px1, py0, py1 = -218.0, 250.0, -395.0, 35.0
        self.static_decals.append(([(px0, py0, 1.1), (px1, py0, 1.1), (px1, py1, 1.1), (px0, py1, 1.1)], (242, 244, 246)))
        # Line art of the Bird-Beak coloring mask on the white sheet
        cx, cy = 16.0, -185.0
        ink = (65, 70, 80)
        # Central diamond beak
        self.static_lines.append(((cx, cy - 36, 1.3), (cx + 34, cy + 52, 1.3), ink, 2))
        self.static_lines.append(((cx, cy - 36, 1.3), (cx - 34, cy + 52, 1.3), ink, 2))
        self.static_lines.append(((cx + 34, cy + 52, 1.3), (cx, cy + 165, 1.3), ink, 2))
        self.static_lines.append(((cx - 34, cy + 52, 1.3), (cx, cy + 165, 1.3), ink, 2))
        self.static_lines.append(((cx, cy - 36, 1.3), (cx, cy + 165, 1.3), ink, 2))
        # Symmetry feathered eye / brow petals
        for side in (-1.0, 1.0):
            pts = [
                (cx + side * 20, cy - 35, 1.3),
                (cx + side * 78, cy - 95, 1.3),
                (cx + side * 145, cy - 75, 1.3),
                (cx + side * 185, cy - 22, 1.3),
                (cx + side * 142, cy + 40, 1.3),
                (cx + side * 68, cy + 32, 1.3),
                (cx + side * 28, cy + 10, 1.3),
            ]
            for i in range(len(pts) - 1):
                self.static_lines.append((pts[i], pts[i + 1], ink, 2))
            # Lower feather wing curves
            self.static_lines.append(((cx + side * 34, cy + 52, 1.3), (cx + side * 112, cy + 92, 1.3), ink, 2))
            self.static_lines.append(((cx + side * 112, cy + 92, 1.3), (cx + side * 142, cy + 40, 1.3), ink, 2))
            # Top crest
            self.static_lines.append(((cx, cy - 36, 1.3), (cx + side * 42, cy - 135, 1.3), ink, 2))
            self.static_lines.append(((cx + side * 42, cy - 135, 1.3), (cx + side * 78, cy - 95, 1.3), ink, 2))

        # 6. Red Canister (Top-Left) + curved tan smear on top of the red lid
        rcx, rcy = self.CANISTER_POS
        self.static_3d_faces.extend(
            make_cylinder_faces(
                rcx,
                rcy,
                0.0,
                self.CANISTER_H - 14.0,
                self.CANISTER_R,
                16,
                (38, 42, 54),
                (170, 42, 38),
                label_band=(24.0, 96.0, (226, 224, 218)),
            )
        )
        # Overhanging red plastic lid
        self.static_3d_faces.extend(
            make_cylinder_faces(
                rcx,
                rcy,
                self.CANISTER_H - 14.0,
                self.CANISTER_H,
                self.CANISTER_LID_R,
                16,
                (182, 46, 38),
                (218, 58, 48),
            )
        )
        # Signature curved tan/cream adhesive smear on the red canister lid (drawn cleanly on lid top)
        smear = [
            (rcx + 18, rcy - 54, self.CANISTER_H + 1.5),
            (rcx + 54, rcy - 16, self.CANISTER_H + 1.5),
            (rcx + 48, rcy + 16, self.CANISTER_H + 1.5),
            (rcx + 26, rcy - 8, self.CANISTER_H + 1.5),
            (rcx + 6, rcy - 40, self.CANISTER_H + 1.5),
        ]
        self.lid_decals = [(smear, (232, 198, 144))]

        # 7. Mid-Left Translucent Tape Roll
        tcx, tcy = self.TAPE_POS
        self.static_3d_faces.extend(
            make_cylinder_faces(tcx, tcy, 0.0, self.TAPE_H, self.TAPE_R, 12, (218, 206, 174), (234, 224, 196))
        )
        self.static_3d_faces.extend(
            make_cylinder_faces(tcx, tcy, self.TAPE_H - 2.0, self.TAPE_H + 1.0, self.TAPE_R * 0.56, 10, (165, 132, 96), (176, 144, 108))
        )

        # 8. Mid-Right Popsicle-Stick Flame Grind Rail
        fx = self.FLAME_RAIL_X
        fy0, fy1, fz = self.FLAME_RAIL_Y0, self.FLAME_RAIL_Y1, self.FLAME_RAIL_Z
        # Two perpendicular mounting feet extending from right wall
        for sy in (-152.0, -15.0):
            self.static_3d_faces.extend(make_box_faces(fx + 38.0, sy, 14.0, 82.0, 22.0, 24.0, (214, 184, 142), top_color=(236, 208, 168)))
        # Top horizontal popsicle stick bar
        self.static_3d_faces.extend(make_box_faces(fx, (fy0 + fy1) * 0.5, fz - 4.0, 24.0, fy1 - fy0, 9.0, (218, 188, 146), top_color=(240, 214, 176)))
        # Red marker flame/wave scribbles along the top of the rail
        flame_pts = []
        steps = 12
        for i in range(steps + 1):
            t = i / steps
            yy = fy0 + 10.0 + (fy1 - fy0 - 20.0) * t
            xx = fx + math.sin(t * math.pi * 6.0) * 6.0
            flame_pts.append((xx, yy, fz + 1.0))
        for i in range(len(flame_pts) - 1):
            self.static_lines.append((flame_pts[i], flame_pts[i + 1], (208, 46, 46), 3))

        # 9. Bottom-Center/Right Popsicle-Stick Double Ramp ('Ramp for finger boarding')
        rx0, rx1 = self.RAMP_X0, self.RAMP_X1
        ry0, ry1 = self.RAMP_Y0, self.RAMP_Y1
        # Dark green cardboard support wedge underneath (sides only so slats sit cleanly on top!)
        self.static_3d_faces.extend(make_box_faces((rx0 + rx1) * 0.5, self.RAMP_SPINE_Y, 24.0, rx1 - rx0 - 14.0, 88.0, 48.0, (24, 68, 42), skip_top=True))
        self.static_3d_faces.extend(make_box_faces((rx0 + rx1) * 0.5, (ry0 + ry1) * 0.5, 7.5, rx1 - rx0 - 14.0, ry1 - ry0 - 12.0, 15.0, (24, 68, 42), skip_top=True))
        # 15 horizontal birch popsicle slats forming front & back slopes
        slat_count = 15
        slat_dy = (ry1 - ry0) / slat_count
        for i in range(slat_count):
            sy_a = ry0 + i * slat_dy
            sy_b = sy_a + slat_dy - 1.5
            za = self.ramp_height_at_y(sy_a)
            zb = self.ramp_height_at_y(sy_b)
            # Top face of slat
            top_col = (240, 214, 174) if i % 2 == 0 else (232, 204, 164)
            self.static_3d_faces.append(([(rx0, sy_a, za), (rx1, sy_a, za), (rx1, sy_b, zb), (rx0, sy_b, zb)], top_col, True))
            # Left & right bevel edges of each slat
            self.static_3d_faces.append(([(rx0, sy_a, max(0.0, za - 7.0)), (rx0, sy_b, max(0.0, zb - 7.0)), (rx0, sy_b, zb), (rx0, sy_a, za)], (196, 164, 122), True))
            self.static_3d_faces.append(([(rx1, sy_a, za), (rx1, sy_b, zb), (rx1, sy_b, max(0.0, zb - 7.0)), (rx1, sy_a, max(0.0, za - 7.0))], (188, 156, 114), True))
            # Front/back slat thickness lip
            self.static_3d_faces.append(([(rx0, sy_b, zb), (rx1, sy_b, zb), (rx1, sy_b, max(0.0, zb - 6.0)), (rx0, sy_b, max(0.0, zb - 6.0))], (190, 158, 118), True))

        # Translucent hot-glue crease across the spine at y = RAMP_SPINE_Y
        self.static_3d_faces.append(
            ([(rx0 - 2.0, self.RAMP_SPINE_Y - 5.0, self.RAMP_PEAK_Z + 1.2),
              (rx1 + 2.0, self.RAMP_SPINE_Y - 5.0, self.RAMP_PEAK_Z + 1.2),
              (rx1 + 2.0, self.RAMP_SPINE_Y + 5.0, self.RAMP_PEAK_Z + 1.2),
              (rx0 - 2.0, self.RAMP_SPINE_Y + 5.0, self.RAMP_PEAK_Z + 1.2)], (245, 246, 238), False)
        )

        # 10. Bottom-Left Protruding White Plastic Hanger
        sa, sb = self.HANGER_STEM_A, self.HANGER_STEM_B
        stem_cx, stem_cy = (sa[0] + sb[0]) * 0.5, (sa[1] + sb[1]) * 0.5
        stem_len = math.hypot(sb[0] - sa[0], sb[1] - sa[1])
        stem_yaw = math.atan2(sb[1] - sa[1], sb[0] - sa[0])
        # Clear plastic support stem taped to tray corner
        self.static_3d_faces.extend(make_box_faces(stem_cx, stem_cy, 43.0, stem_len, 14.0, 9.0, (198, 206, 212), yaw=stem_yaw, top_color=(226, 232, 238)))
        # Wide white flared garment/display hanger bar
        ba, bb = self.HANGER_BAR_A, self.HANGER_BAR_B
        bar_cx, bar_cy = (ba[0] + bb[0]) * 0.5, (ba[1] + bb[1]) * 0.5
        bar_len = math.hypot(bb[0] - ba[0], bb[1] - ba[1])
        bar_yaw = math.atan2(bb[1] - ba[1], bb[0] - ba[0])
        self.static_3d_faces.extend(make_box_faces(bar_cx, bar_cy, 46.0, bar_len, 24.0, 22.0, (226, 228, 232), yaw=bar_yaw, top_color=(248, 250, 252)))
        # Molded center clamp hub
        self.static_3d_faces.extend(make_box_faces(sb[0], sb[1], 48.0, 28.0, 34.0, 26.0, (215, 218, 224), yaw=bar_yaw, top_color=(242, 245, 248)))

        # 11. Authentic surface labels (projected in 3D space)
        self.static_labels = [
            # Upside-down red marker handwriting on bottom popsicle sticks
            {"text": "Ramp", "pos": (128.0, 352.0, self.ramp_height_at_y(352.0) + 1.8), "dir": (-1.0, 0.0, 0.0), "color": (196, 36, 36), "size": 22, "upside_down": True},
            {"text": "for", "pos": (92.0, 326.0, self.ramp_height_at_y(326.0) + 1.8), "dir": (-1.0, 0.0, 0.0), "color": (196, 36, 36), "size": 19, "upside_down": True},
            {"text": "finger boarding", "pos": (94.0, 300.0, self.ramp_height_at_y(300.0) + 1.8), "dir": (-1.0, 0.0, 0.0), "color": (196, 36, 36), "size": 20, "upside_down": True},
            # Bird-beak coloring page caption
            {"text": "BIRD MASK SHEET", "pos": (16.0, 20.0, 1.5), "dir": (1.0, 0.0, 0.0), "color": (110, 115, 125), "size": 14, "upside_down": False},
            # Cardboard 24-pack tray text along outer rims
            {"text": "24 PACK 591 mL", "pos": (-350.0, 220.0, self.WALL_H + 1.0), "dir": (0.0, 1.0, 0.0), "color": (215, 220, 228), "size": 15, "upside_down": False},
            {"text": "LA MOITIE DU SUCRE", "pos": (350.0, 110.0, self.WALL_H + 1.0), "dir": (0.0, -1.0, 0.0), "color": (40, 44, 52), "size": 14, "upside_down": False},
        ]

    def dynamic_plane_faces(self, t_sec):
        """Return animated 3D faces for the central Brick-Built Twin-Prop Airplane."""
        px, py = self.PLANE_POS
        yaw = self.PLANE_YAW + math.sin(t_sec * 16.0) * 0.05 * self.plane_wobble
        faces = []

        def add_part(lx, ly, lz, sx, sy, sz, col, top_col=None, extra_yaw=0.0):
            rx, ry = rot_z(lx, ly, yaw)
            faces.extend(make_box_faces(px + rx, py + ry, lz, sx, sy, sz, col, yaw=yaw + extra_yaw, top_color=top_col))

        white = (232, 236, 242)
        white_hi = (248, 250, 254)
        blue = (36, 108, 204)
        blue_hi = (58, 134, 230)
        black = (30, 34, 42)
        black_hi = (52, 58, 68)
        tan = (204, 178, 126)

        # Fuselage spine & cockpit nose (pointing toward -Y local -> up-left in world)
        add_part(0.0, -56.0, 22.0, 34.0, 56.0, 24.0, white, white_hi)
        add_part(0.0, 22.0, 22.0, 28.0, 125.0, 22.0, white, white_hi)
        add_part(0.0, -14.0, 39.0, 22.0, 74.0, 16.0, black, black_hi)
        # Central tan gear wheel mounted on top
        add_part(0.0, -18.0, 58.0, 18.0, 36.0, 26.0, tan, (226, 202, 152))
        # Blue side intake pods
        add_part(-32.0, -6.0, 22.0, 24.0, 44.0, 24.0, blue, blue_hi)
        add_part(32.0, -6.0, 22.0, 24.0, 44.0, 24.0, blue, blue_hi)
        # Main white/black stepped wings + blue wingtips
        add_part(0.0, -34.0, 28.0, 194.0, 42.0, 14.0, white, white_hi)
        add_part(0.0, -38.0, 39.0, 130.0, 22.0, 10.0, black, black_hi)
        add_part(-104.0, -34.0, 28.0, 34.0, 38.0, 16.0, blue, blue_hi)
        add_part(104.0, -34.0, 28.0, 34.0, 38.0, 16.0, blue, blue_hi)
        # Rear blue horizontal tailplane & vertical fin
        add_part(0.0, 82.0, 26.0, 88.0, 28.0, 12.0, blue, blue_hi)
        add_part(0.0, 88.0, 44.0, 14.0, 26.0, 28.0, white, white_hi)

        # Twin front propellers (animated spin!)
        spin = t_sec * (5.5 + self.prop_spin_boost * 18.0)
        for sx_off in (-58.0, 58.0):
            add_part(sx_off, -60.0, 34.0, 18.0, 26.0, 18.0, black, black_hi)
            # Spinning cross blades perpendicular to local fuselage axis
            b_len = 52.0 * abs(math.cos(spin)) + 12.0
            b_len2 = 52.0 * abs(math.sin(spin)) + 12.0
            add_part(sx_off, -78.0, 35.0, b_len, 6.0, 7.0, (24, 26, 32), (65, 70, 82))
            add_part(sx_off, -78.0, 35.0, 7.0, 6.0, b_len2, (24, 26, 32), (65, 70, 82))

        return faces

    def ramp_height_at_y(self, y):
        """Height profile Z(y) of the 15-slat popsicle double ramp."""
        if y >= self.RAMP_SPINE_Y:
            t = max(0.0, min(1.0, (self.RAMP_Y1 - y) / (self.RAMP_Y1 - self.RAMP_SPINE_Y)))
            return self.RAMP_FRONT_Z + (self.RAMP_PEAK_Z - self.RAMP_FRONT_Z) * t
        t = max(0.0, min(1.0, (y - self.RAMP_Y0) / (self.RAMP_SPINE_Y - self.RAMP_Y0)))
        return self.RAMP_BACK_Z + (self.RAMP_PEAK_Z - self.RAMP_BACK_Z) * t

    def surface_info(self, x, y, z):
        """Return (ground_z, nx, ny, nz, surface_tag) directly beneath (x, y, z)."""
        # 1. Red Canister tabletop lid
        rcx, rcy = self.CANISTER_POS
        if math.hypot(x - rcx, y - rcy) <= self.CANISTER_LID_R - 4.0 and z >= self.CANISTER_H - 18.0:
            return self.CANISTER_H, 0.0, 0.0, 1.0, "canister"

        # 2. Popsicle double ramp ('Ramp for finger boarding')
        if self.RAMP_X0 - 6.0 <= x <= self.RAMP_X1 + 6.0 and self.RAMP_Y0 <= y <= self.RAMP_Y1:
            rz = self.ramp_height_at_y(y)
            if z >= rz - 14.0:
                if y >= self.RAMP_SPINE_Y:
                    slope = -(self.RAMP_PEAK_Z - self.RAMP_FRONT_Z) / (self.RAMP_Y1 - self.RAMP_SPINE_Y)
                    ny = -slope
                else:
                    slope = (self.RAMP_PEAK_Z - self.RAMP_BACK_Z) / (self.RAMP_SPINE_Y - self.RAMP_Y0)
                    ny = -slope
                inv = 1.0 / math.hypot(ny, 1.0)
                return rz, 0.0, ny * inv, inv, "popsicle_ramp"

        # 3. Tape roll curved mini kicker
        tcx, tcy = self.TAPE_POS
        td = math.hypot(x - tcx, y - tcy)
        if td <= self.TAPE_R - 2.0 and z >= self.TAPE_H - 16.0:
            return self.TAPE_H, 0.0, 0.0, 1.0, "tape"

        # 4. Tray floor vs outer black leather ottoman
        if abs(x) <= self.TRAY_HALF_W and abs(y) <= self.TRAY_HALF_H:
            # Side tape quarter-transitions along left & right walls
            if x < -self.TRAY_HALF_W + 26.0 and y < 380.0:
                t = (-self.TRAY_HALF_W + 26.0 - x) / 26.0
                return t * 11.0, 0.38, 0.0, 0.925, "tape"
            if x > self.TRAY_HALF_W - 26.0:
                t = (x - (self.TRAY_HALF_W - 26.0)) / 26.0
                return t * 11.0, -0.38, 0.0, 0.925, "tape"
            if -218.0 <= x <= 250.0 and -395.0 <= y <= 35.0:
                return 1.1, 0.0, 0.0, 1.0, "paper"
            return 0.6, 0.0, 0.0, 1.0, "cardboard"

        if abs(x) <= self.OTT_HALF_W and abs(y) <= self.OTT_HALF_H:
            return self.OTT_Z, 0.0, 0.0, 1.0, "ottoman"

        return self.FLOOR_Z, 0.0, 0.0, 1.0, "hardwood"

    def resolve_horizontal_colliders(self, board):
        """Handle wall, canister, tape roll, and airplane body collisions cleanly."""
        events = []

        # 1. Red Canister cylinder wall (when below lid top)
        rcx, rcy = self.CANISTER_POS
        if board.z < self.CANISTER_H - 12.0:
            dx = board.x - rcx
            dy = board.y - rcy
            dist = math.hypot(dx, dy)
            min_d = self.CANISTER_R + 18.0
            if dist < min_d and dist > 0.001:
                nx, ny = dx / dist, dy / dist
                board.x = rcx + nx * min_d
                board.y = rcy + ny * min_d
                vn = board.vx * nx + board.vy * ny
                if vn < 0.0:
                    if vn < -110.0:
                        events.append("canister_hit")
                    # Smooth elastic carve deflection off round tin
                    board.vx -= 1.35 * vn * nx
                    board.vy -= 1.35 * vn * ny

        # 2. Translucent Tape Roll bumper/kicker
        tcx, tcy = self.TAPE_POS
        if board.z < self.TAPE_H - 10.0:
            dx = board.x - tcx
            dy = board.y - tcy
            dist = math.hypot(dx, dy)
            min_d = self.TAPE_R + 16.0
            if dist < min_d and dist > 0.001:
                nx, ny = dx / dist, dy / dist
                board.x = tcx + nx * min_d
                board.y = tcy + ny * min_d
                vn = board.vx * nx + board.vy * ny
                if vn < 0.0:
                    # Tape roll pops the board nicely inward like a mini wall-ride kicker!
                    board.vx -= 1.45 * vn * nx
                    board.vy -= 1.45 * vn * ny
                    if abs(vn) > 75.0:
                        board.vz = max(board.vz, 130.0)
                        events.append("tape_pop")

        # 3. Brick-Built Twin-Prop Airplane fuselage/wing check
        px, py = self.PLANE_POS
        lx, ly = rot_z(board.x - px, board.y - py, -self.PLANE_YAW)
        in_plane_footprint = (abs(lx) < 108.0 and abs(ly) < 75.0) or (abs(lx) < 34.0 and -90.0 <= ly <= 105.0)
        if in_plane_footprint:
            if board.z > 48.0:
                if not board.plane_gap_awarded:
                    board.plane_gap_awarded = True
                    self.prop_spin_boost = 1.6
                    events.append("hangar_gap")
            elif board.z < 28.0 and not board.grinding:
                # Low impact with plastic plane body -> gentle rebound & prop wobble
                d_center = math.hypot(board.x - px, board.y - py)
                if d_center > 0.001:
                    nx, ny = (board.x - px) / d_center, (board.y - py) / d_center
                    board.x += nx * 10.0
                    board.y += ny * 10.0
                    vn = board.vx * nx + board.vy * ny
                    if vn < 0.0:
                        board.vx -= 1.55 * vn * nx
                        board.vy -= 1.55 * vn * ny
                    self.plane_wobble = 1.0
                    self.prop_spin_boost = 1.0
                    events.append("lego_bump")

        # 4. Tray perimeter inner walls (leave bottom-left hanger gap exit open when jumping over rim!)
        tw, th = self.TRAY_HALF_W - 14.0, self.TRAY_HALF_H - 14.0
        in_tray_xy = abs(board.x) < self.TRAY_HALF_W + 10.0 and abs(board.y) < self.TRAY_HALF_H + 10.0
        in_hanger_corner = board.x < -145.0 and board.y > 320.0
        if board.z < self.WALL_H - 12.0 and in_tray_xy:
            if board.x < -tw and not in_hanger_corner:
                board.x = -tw
                if board.vx < 0.0:
                    board.vx = -board.vx * 0.62
                    events.append("wall_tap")
            elif board.x > tw:
                board.x = tw
                if board.vx > 0.0:
                    board.vx = -board.vx * 0.62
                    events.append("wall_tap")
            if board.y < -th:
                board.y = -th
                if board.vy < 0.0:
                    board.vy = -board.vy * 0.62
                    events.append("wall_tap")
            elif board.y > th and not in_hanger_corner:
                board.y = th
                if board.vy > 0.0:
                    board.vy = -board.vy * 0.62
                    events.append("wall_tap")

        # 5. Keep player from falling off the ottoman edge completely (cushion bounce back toward tray)
        if board.x < -self.OTT_HALF_W + 20.0:
            board.x = -self.OTT_HALF_W + 20.0
            board.vx = abs(board.vx) * 0.7 + 90.0
            board.vz = max(board.vz, 190.0)
        elif board.x > self.OTT_HALF_W - 20.0:
            board.x = self.OTT_HALF_W - 20.0
            board.vx = -abs(board.vx) * 0.7 - 90.0
            board.vz = max(board.vz, 190.0)
        if board.y < -self.OTT_HALF_H + 20.0:
            board.y = -self.OTT_HALF_H + 20.0
            board.vy = abs(board.vy) * 0.7 + 90.0
            board.vz = max(board.vz, 190.0)
        elif board.y > self.OTT_HALF_H - 20.0:
            board.y = self.OTT_HALF_H - 20.0
            board.vy = -abs(board.vy) * 0.7 - 90.0
            board.vz = max(board.vz, 190.0)

        return events
