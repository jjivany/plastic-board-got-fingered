"""Level 3: 'Down the Glass Shaft' — 3D glass mall escalator downhill park.

Two descending parallel mall escalator flights joined by a mid-level marble
mezzanine and plunging onto a chrome comb-plate food-court atrium:
- Left Lane (DOWN): green chevrons + forward downhill tread conveyor
- Right Lane (UP): amber chevrons + opposing upward tread conveyor hazard
- Center Brushed-Steel Spine: stainless divider dotted with brass skate-stoppers
- Tempered Edge-Lit Cyan Glass Balustrades & Black Rubber Handrails
- Mid-Level Mezzanine: 'WET FLOOR' yellow A-frame sign & chrome-velvet stanchions
- Food Court Floor: chrome comb-plate kicker, turquoise fountain planter, &
  Atrium Express Lift pad looping riders back to the upper skylight launch deck
"""

import math

from park_snaking_hangers import GrindRail, make_box_faces, make_cylinder_faces, rot_z


class GlassEscalatorPark:
    """Complete 3D world model & downhill skate surface for Level 3."""

    LEVEL_ID = "glass_escalator"
    TITLE = "Down the Glass Shaft"
    SHORT_NAME = "LVL 3: GLASS SHAFT"
    BACKDROP_COLORS = ((30, 42, 62), (14, 20, 32))
    SPAWN_POSE = (-126.0, -645.0, 240.0, math.pi * 0.5)
    IS_DOWNHILL = True
    SHADOW_IN_SORT = True

    OBJECTIVES_SPEC = [
        ("rubber_rub", "Rubbing the Rubber (Handrail Slide)"),
        ("shaft_gap", "Gap the Shaft (Cross-Spine Air)"),
        ("wet_floor", "Slippery When Wet (Cone Flyover)"),
        ("wrong_way", "Wrong-Way Thrust (Up-Lane Shred)"),
        ("fountain_drop", "Deep End Drop (Food Court Finish)"),
    ]

    # Atrium floor & escalator shaft dimensions
    ATRIUM_HALF_W = 460.0
    ATRIUM_Y_MIN = -840.0
    ATRIUM_Y_MAX = 840.0

    SHAFT_HALF_W = 246.0
    SPINE_HALF_W = 34.0

    Y_TOP_START = -765.0
    Y_F1_TOP = -520.0
    Y_F1_BOT = -130.0
    Y_MID_START = -130.0
    Y_MID_END = 90.0
    Y_F2_TOP = 90.0
    Y_F2_BOT = 480.0
    Y_COMB_END = 535.0
    Y_BOT_END = 815.0

    Z_TOP = 240.0
    Z_MID = 120.0
    Z_BOT = 0.0

    # Key obstacles & landmarks
    WET_CONE_POS = (115.0, -18.0)
    LIFT_PAD_POS = (0.0, 745.0)
    LIFT_PAD_R = 58.0

    FOUNTAIN_X0 = -320.0
    FOUNTAIN_X1 = -105.0
    FOUNTAIN_Y0 = 580.0
    FOUNTAIN_Y1 = 740.0

    def __init__(self):
        self.static_ground_polys = []
        self.static_decals = []
        self.lid_decals = []
        self.static_lines = []
        self.static_labels = []
        self.static_3d_faces = []
        self.static_glass_faces = []
        self.grind_rails = []
        self.snake_gates = []
        self.prop_spin_boost = 0.0
        self.plane_wobble = 0.0
        self.lift_cooldown = 0.0
        self.battle_crate_spots = [
            (-120.0, -640.0, 266.0),
            (120.0, -640.0, 266.0),
            (-115.0, -20.0, 146.0),
            (115.0, 20.0, 146.0),
            (-125.0, 620.0, 26.0),
            (140.0, 620.0, 26.0),
            (0.0, -320.0, 206.0),
            (0.0, 280.0, 86.0),
        ]
        self.battle_spawns = [
            (-120.0, -680.0, 242.0, 1.5),
            (120.0, -680.0, 242.0, 1.6),
            (-120.0, 640.0, 2.0, -1.5),
            (140.0, 640.0, 2.0, -1.6),
        ]

        self._build_rails()
        self._build_snake_gates()
        self._build_static_geometry()

    def _flight1_z(self, y):
        t = max(0.0, min(1.0, (y - self.Y_F1_TOP) / (self.Y_F1_BOT - self.Y_F1_TOP)))
        return self.Z_TOP + (self.Z_MID - self.Z_TOP) * t

    def _flight2_z(self, y):
        t = max(0.0, min(1.0, (y - self.Y_F2_TOP) / (self.Y_F2_BOT - self.Y_F2_TOP)))
        return self.Z_MID + (self.Z_BOT - self.Z_MID) * t

    def _escalator_z(self, y):
        if y <= self.Y_F1_TOP:
            return self.Z_TOP
        if y <= self.Y_F1_BOT:
            return self._flight1_z(y)
        if y <= self.Y_F2_TOP:
            return self.Z_MID
        if y <= self.Y_F2_BOT:
            return self._flight2_z(y)
        return self.Z_BOT

    def _build_rails(self):
        z1a, z1b = self.Z_TOP + 34.0, self.Z_MID + 34.0
        z2a, z2b = self.Z_MID + 34.0, self.Z_BOT + 34.0
        self.grind_rails = [
            GrindRail(
                "Left Rubber Handrail F1",
                (-230.0, self.Y_F1_TOP - 15.0, z1a),
                (-230.0, self.Y_F1_BOT + 15.0, z1b),
                radius=19.0,
                material="wood",
                bonus=320,
                obj_key="rubber_rub",
            ),
            GrindRail(
                "Left Rubber Handrail F2",
                (-230.0, self.Y_F2_TOP - 15.0, z2a),
                (-230.0, self.Y_F2_BOT + 15.0, z2b),
                radius=19.0,
                material="wood",
                bonus=340,
                obj_key="rubber_rub",
            ),
            GrindRail(
                "Right Rubber Handrail F1",
                (230.0, self.Y_F1_TOP - 15.0, z1a),
                (230.0, self.Y_F1_BOT + 15.0, z1b),
                radius=19.0,
                material="hanger",
                bonus=360,
                obj_key="wrong_way",
            ),
            GrindRail(
                "Right Rubber Handrail F2",
                (230.0, self.Y_F2_TOP - 15.0, z2a),
                (230.0, self.Y_F2_BOT + 15.0, z2b),
                radius=19.0,
                material="hanger",
                bonus=380,
                obj_key="wrong_way",
            ),
            GrindRail(
                "Center Spine Rail F1",
                (0.0, self.Y_F1_TOP - 10.0, self.Z_TOP + 36.0),
                (0.0, self.Y_F1_BOT + 10.0, self.Z_MID + 36.0),
                radius=18.0,
                material="lego",
                bonus=350,
            ),
            GrindRail(
                "Center Spine Rail F2",
                (0.0, self.Y_F2_TOP - 10.0, self.Z_MID + 36.0),
                (0.0, self.Y_F2_BOT + 10.0, self.Z_BOT + 36.0),
                radius=18.0,
                material="lego",
                bonus=360,
            ),
            GrindRail(
                "VIP Velvet Rope",
                (205.0, -24.0, self.Z_MID + 40.0),
                (310.0, -10.0, self.Z_MID + 40.0),
                radius=17.0,
                material="wood",
                bonus=340,
            ),
            GrindRail(
                "Fountain Basin Coping",
                (self.FOUNTAIN_X1, self.FOUNTAIN_Y0, 28.0),
                (self.FOUNTAIN_X1, self.FOUNTAIN_Y1, 28.0),
                radius=20.0,
                material="hanger",
                bonus=420,
                obj_key="fountain_drop",
            ),
            GrindRail(
                "Food Court VIP Rail",
                (125.0, 610.0, 38.0),
                (285.0, 645.0, 38.0),
                radius=18.0,
                material="hanger",
                bonus=420,
                obj_key="fountain_drop",
            ),
        ]

    def _build_snake_gates(self):
        self.snake_gates = [
            {"id": 0, "name": "Skylight Drop-In", "pos": (-126.0, -485.0, 232.0), "r": 58.0, "min_z": 195.0},
            {"id": 1, "name": "Flight 1 Down Bomb", "pos": (-126.0, -325.0, 195.0), "r": 60.0, "min_z": 140.0},
            {"id": 2, "name": "Wet Floor Flyover", "pos": (115.0, -18.0, 162.0), "r": 64.0, "min_z": 134.0},
            {"id": 3, "name": "Center Shaft Hop", "pos": (0.0, 145.0, 138.0), "r": 64.0, "min_z": 80.0},
            {"id": 4, "name": "Wrong-Way Up Carve", "pos": (126.0, 290.0, 74.0), "r": 64.0, "min_z": 20.0},
            {"id": 5, "name": "Comb-Plate Launch", "pos": (-120.0, 505.0, 24.0), "r": 64.0, "min_z": 0.0},
            {"id": 6, "name": "Fountain Rim Drop", "pos": (-120.0, 660.0, 32.0), "r": 68.0, "min_z": 0.0},
            {"id": 7, "name": "Atrium Express Lift", "pos": (0.0, 745.0, 18.0), "r": 68.0, "min_z": 0.0},
        ]

    def _add_sloped_quad(self, x0, x1, y0, y1, z0, z1, color, do_shade=True):
        pts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]
        self.static_3d_faces.append((pts, color, do_shade))

    def _add_glass_quad(self, pts, fill_rgba, edge_rgba):
        self.static_glass_faces.append((pts, fill_rgba, edge_rgba))

    def _add_chevron(self, cx, cy, z, col, point_down=True):
        dy = 16.0 if point_down else -16.0
        for row in (-12.0, 10.0):
            yy = cy + row
            pts_l = [
                (cx - 20.0, yy - dy * 0.55, z),
                (cx, yy + dy * 0.45, z),
                (cx, yy + dy * 0.95, z),
                (cx - 20.0, yy - dy * 0.05, z),
            ]
            pts_r = [
                (cx, yy + dy * 0.45, z),
                (cx + 20.0, yy - dy * 0.55, z),
                (cx + 20.0, yy - dy * 0.05, z),
                (cx, yy + dy * 0.95, z),
            ]
            self.static_3d_faces.append((pts_l, col, False))
            self.static_3d_faces.append((pts_r, col, False))

    def _build_flight_geometry(self, y0, y1, z0, z1):
        # Escalator side structural skirts & metal trough beds
        bed_dark = (52, 58, 68)
        steel = (168, 178, 192)
        steel_hi = (206, 214, 226)
        rubber = (26, 28, 34)
        rubber_hi = (42, 46, 54)
        glass_fill = (82, 216, 224, 78)
        glass_edge = (154, 248, 244, 195)

        # Left DOWN bed & Right UP bed (subdivided along flight for accurate depth sorting)
        segs = 4
        for si in range(segs):
            ta = si / segs
            tb = (si + 1) / segs
            sy0 = y0 + (y1 - y0) * ta
            sy1 = y0 + (y1 - y0) * tb
            sz0 = z0 + (z1 - z0) * ta
            sz1 = z0 + (z1 - z0) * tb

            self._add_sloped_quad(-218.0, -34.0, sy0, sy1, sz0, sz1, bed_dark, True)
            self._add_sloped_quad(34.0, 218.0, sy0, sy1, sz0, sz1, bed_dark, True)

            # Center Brushed-Steel Divider Spine + twin top black rubber handrails
            self._add_sloped_quad(-34.0, 34.0, sy0, sy1, sz0 + 26.0, sz1 + 26.0, steel_hi, True)
            self.static_3d_faces.append((
                [(-34.0, sy0, sz0), (-34.0, sy1, sz1), (-34.0, sy1, sz1 + 26.0), (-34.0, sy0, sz0 + 26.0)],
                steel,
                True,
            ))
            self.static_3d_faces.append((
                [(34.0, sy0, sz0), (34.0, sy0, sz0 + 26.0), (34.0, sy1, sz1 + 26.0), (34.0, sy1, sz1)],
                steel,
                True,
            ))
            for rx_mid in (-22.0, 22.0):
                y_pad0 = sy0 - (8.0 if si == 0 else 0.0)
                y_pad1 = sy1 + (8.0 if si == segs - 1 else 0.0)
                self._add_sloped_quad(rx_mid - 7.0, rx_mid + 7.0, y_pad0, y_pad1, sz0 + 33.0, sz1 + 33.0, rubber_hi, True)

        # Brass dome skate-stoppers bolted along the center spine
        for i in range(4):
            t = (i + 0.5) / 4.0
            sy = y0 + (y1 - y0) * t
            sz = z0 + (z1 - z0) * t + 26.0
            self.static_3d_faces.extend(make_cylinder_faces(0.0, sy, sz, sz + 9.0, 9.0, 8, (186, 152, 68), (226, 194, 96)))

        # Outer steel lower trims, translucent tempered glass balustrades, & top black rubber handrails
        for side_x in (-230.0, 230.0):
            x_in, x_out = (side_x - 10.0, side_x + 10.0)
            for si in range(segs):
                ta = si / segs
                tb = (si + 1) / segs
                sy0 = y0 + (y1 - y0) * ta
                sy1 = y0 + (y1 - y0) * tb
                sz0 = z0 + (z1 - z0) * ta
                sz1 = z0 + (z1 - z0) * tb
                # Bottom brushed steel skirt housing
                self._add_sloped_quad(x_in, x_out, sy0, sy1, sz0 + 8.0, sz1 + 8.0, steel, True)
                self.static_3d_faces.append((
                    [(side_x, sy0, sz0 - 20.0), (side_x, sy1, sz1 - 20.0), (side_x, sy1, sz1 + 8.0), (side_x, sy0, sz0 + 8.0)],
                    (118, 128, 144),
                    True,
                ))
                # Glowing translucent cyan tempered glass side balustrade
                self._add_glass_quad(
                    [(side_x, sy0, sz0 + 8.0), (side_x, sy1, sz1 + 8.0), (side_x, sy1, sz1 + 32.0), (side_x, sy0, sz0 + 32.0)],
                    glass_fill,
                    glass_edge,
                )
                # Top curved rubber handrail bar
                hy0 = sy0 - (16.0 if si == 0 else 0.0)
                hy1 = sy1 + (16.0 if si == segs - 1 else 0.0)
                self._add_sloped_quad(x_in, x_out, hy0, hy1, sz0 + 35.0, sz1 + 35.0, rubber, True)
                self.static_3d_faces.append((
                    [(x_in, hy0, sz0 + 31.0), (x_in, hy1, sz1 + 31.0), (x_in, hy1, sz1 + 35.0), (x_in, hy0, sz0 + 35.0)],
                    rubber_hi,
                    True,
                ))
                self.static_3d_faces.append((
                    [(x_out, hy0, sz0 + 31.0), (x_out, hy0, sz0 + 35.0), (x_out, hy1, sz1 + 35.0), (x_out, hy1, sz1 + 31.0)],
                    rubber_hi,
                    True,
                ))
            # Rounded glass end caps at top and bottom of handrail loops
            self.static_3d_faces.extend(make_cylinder_faces(side_x, y0 - 16.0, z0 + 10.0, z0 + 35.0, 11.0, 8, rubber, rubber_hi))
            self.static_3d_faces.extend(make_cylinder_faces(side_x, y1 + 16.0, z1 + 10.0, z1 + 35.0, 11.0, 8, rubber, rubber_hi))

        # Top & bottom brushed aluminum comb-plate aprons + directional chevrons
        self.static_3d_faces.extend(make_box_faces(0.0, y0 - 24.0, z0 - 4.0, 480.0, 48.0, 6.0, (148, 158, 172), top_color=(194, 204, 218)))
        self.static_3d_faces.extend(make_box_faces(0.0, y1 + 24.0, z1 - 4.0, 480.0, 48.0, 6.0, (148, 158, 172), top_color=(194, 204, 218)))
        self._add_chevron(-126.0, y0 - 24.0, z0 + 2.5, (92, 245, 165), point_down=True)
        self._add_chevron(-126.0, y1 + 24.0, z1 + 2.5, (92, 245, 165), point_down=True)
        self._add_chevron(126.0, y0 - 24.0, z0 + 2.5, (255, 148, 74), point_down=False)
        self._add_chevron(126.0, y1 + 24.0, z1 + 2.5, (255, 148, 74), point_down=False)

    def _build_static_geometry(self):
        # 1. Checkered beige & charcoal mall atrium marble tiles at ground level Z=0
        tile_w = 115.0
        for ix in range(-4, 4):
            for jy in range(-7, 7):
                x0, x1 = ix * tile_w, (ix + 1) * tile_w
                y0, y1 = jy * tile_w, (jy + 1) * tile_w
                is_dark = (ix + jy) % 2 == 0
                col = (54, 58, 66) if is_dark else (196, 186, 168)
                self.static_ground_polys.append(([(x0, y0, self.Z_BOT), (x1, y0, self.Z_BOT), (x1, y1, self.Z_BOT), (x0, y1, self.Z_BOT)], col))

        # 2. Upper Skylight Mezzanine deck (Z=240) & Mid-Level Mezzanine platform (Z=120)
        self.static_3d_faces.extend(
            make_box_faces(
                0.0,
                (self.Y_TOP_START + self.Y_F1_TOP) * 0.5,
                self.Z_TOP - 10.0,
                680.0,
                self.Y_F1_TOP - self.Y_TOP_START,
                20.0,
                (144, 150, 162),
                top_color=(212, 204, 188),
            )
        )
        # Subtle skylight tile grid lines on Upper Mezzanine
        for x_l in range(-300, 340, 100):
            self.static_lines.append(((x_l, self.Y_TOP_START, self.Z_TOP + 1.0), (x_l, self.Y_F1_TOP, self.Z_TOP + 1.0), (168, 160, 146), 1))

        # Mid Mezzanine platform (Z=120) with wide marble wings for wet sign & stanchion
        self.static_3d_faces.extend(
            make_box_faces(
                0.0,
                (self.Y_MID_START + self.Y_MID_END) * 0.5,
                self.Z_MID - 10.0,
                720.0,
                self.Y_MID_END - self.Y_MID_START,
                20.0,
                (136, 144, 158),
                top_color=(208, 198, 180),
            )
        )
        # Checker accents on Mid Mezzanine
        for ix in range(-3, 3):
            for jy in range(2):
                mx0, mx1 = ix * 110.0, (ix + 1) * 110.0
                my0 = self.Y_MID_START + jy * 110.0
                my1 = my0 + 110.0
                if (ix + jy) % 2 == 0:
                    self.static_3d_faces.append(([(mx0, my0, self.Z_MID + 0.6), (mx1, my0, self.Z_MID + 0.6), (mx1, my1, self.Z_MID + 0.6), (mx0, my1, self.Z_MID + 0.6)], (74, 78, 86), False))

        # Balcony glass guardrails flanking Upper & Mid mezzanines
        glass_fill = (82, 216, 224, 74)
        glass_edge = (154, 248, 244, 190)
        for bx in (-338.0, 338.0):
            self._add_glass_quad([(bx, self.Y_TOP_START, self.Z_TOP), (bx, self.Y_F1_TOP, self.Z_TOP), (bx, self.Y_F1_TOP, self.Z_TOP + 34.0), (bx, self.Y_TOP_START, self.Z_TOP + 34.0)], glass_fill, glass_edge)
            self._add_glass_quad([(bx, self.Y_MID_START, self.Z_MID), (bx, self.Y_MID_END, self.Z_MID), (bx, self.Y_MID_END, self.Z_MID + 34.0), (bx, self.Y_MID_START, self.Z_MID + 34.0)], glass_fill, glass_edge)
        # Back launch wall glass at top edge
        self._add_glass_quad([(-338.0, self.Y_TOP_START, self.Z_TOP), (338.0, self.Y_TOP_START, self.Z_TOP), (338.0, self.Y_TOP_START, self.Z_TOP + 34.0), (-338.0, self.Y_TOP_START, self.Z_TOP + 34.0)], glass_fill, glass_edge)

        # 3. Two Descending Escalator Flights
        self._build_flight_geometry(self.Y_F1_TOP, self.Y_F1_BOT, self.Z_TOP, self.Z_MID)
        self._build_flight_geometry(self.Y_F2_TOP, self.Y_F2_BOT, self.Z_MID, self.Z_BOT)

        # 4. Yellow 'SLIPPERY WHEN WET' A-frame cone sign on Mid Mezzanine
        wx, wy = self.WET_CONE_POS
        wz = self.Z_MID
        self.static_3d_faces.append(([(wx - 22.0, wy + 18.0, wz), (wx + 22.0, wy + 18.0, wz), (wx + 16.0, wy + 2.0, wz + 36.0), (wx - 16.0, wy + 2.0, wz + 36.0)], (242, 202, 42), True))
        self.static_3d_faces.append(([(wx - 22.0, wy - 18.0, wz), (wx + 22.0, wy - 18.0, wz), (wx + 16.0, wy - 2.0, wz + 36.0), (wx - 16.0, wy - 2.0, wz + 36.0)], (224, 184, 34), True))
        self.static_3d_faces.append(([(wx - 16.0, wy - 2.0, wz + 36.0), (wx + 16.0, wy - 2.0, wz + 36.0), (wx + 16.0, wy + 2.0, wz + 36.0), (wx - 16.0, wy + 2.0, wz + 36.0)], (248, 214, 62), False))

        # Chrome stanchions & maroon velvet barrier rope on Mid Mezzanine right wing
        for px_s, py_s in ((205.0, -24.0), (310.0, -10.0)):
            self.static_3d_faces.extend(make_cylinder_faces(px_s, py_s, wz, wz + 4.0, 14.0, 8, (158, 166, 178), (218, 224, 234)))
            self.static_3d_faces.extend(make_cylinder_faces(px_s, py_s, wz + 4.0, wz + 40.0, 4.5, 6, (186, 194, 206), (232, 238, 246)))
        self.static_lines.append(((205.0, -24.0, wz + 35.0), (310.0, -10.0, wz + 35.0), (168, 34, 52), 5))

        # 5. Lower Comb-Plate Kicker Lip (Flight 2 foot launch at Y=480..535)
        self._add_sloped_quad(-218.0, 218.0, self.Y_F2_BOT, self.Y_COMB_END, 0.5, 16.0, (192, 202, 216), True)
        self.static_3d_faces.append((
            [(-218.0, self.Y_COMB_END, 0.0), (218.0, self.Y_COMB_END, 0.0), (218.0, self.Y_COMB_END, 16.0), (-218.0, self.Y_COMB_END, 16.0)],
            (138, 148, 162),
            True,
        ))

        # 6. Lower Food Court Fountain Planter Basin (Left) & Atrium Palm Planter (Right)
        fx0, fx1, fy0, fy1 = self.FOUNTAIN_X0, self.FOUNTAIN_X1, self.FOUNTAIN_Y0, self.FOUNTAIN_Y1
        fcx, fcy = (fx0 + fx1) * 0.5, (fy0 + fy1) * 0.5
        fw, fh = fx1 - fx0, fy1 - fy0
        self.static_3d_faces.extend(make_box_faces(fcx, fcy, 13.0, fw, fh, 26.0, (176, 164, 144), top_color=(212, 202, 184)))
        # Pool interior water surface + glass basin edge
        self.static_3d_faces.append(([(fx0 + 18.0, fy0 + 18.0, 26.8), (fx1 - 18.0, fy0 + 18.0, 26.8), (fx1 - 18.0, fy1 - 18.0, 26.8), (fx0 + 18.0, fy1 - 18.0, 26.8)], (44, 168, 198), False))
        # Palm fronds beside fountain & flanking lower escalator under glass!
        for plx, ply, pz in ((-305.0, 290.0, 0.0), (305.0, 290.0, 0.0), (-285.0, 625.0, 26.0)):
            self.static_3d_faces.extend(make_cylinder_faces(plx, ply, pz, pz + 32.0, 22.0, 8, (148, 136, 118), (82, 58, 40)))
            self.static_3d_faces.extend(make_box_faces(plx, ply, pz + 52.0, 12.0, 12.0, 44.0, (108, 78, 48), top_color=(126, 94, 58)))
            for a_idx in range(5):
                ang = (2.0 * math.pi * a_idx) / 5.0
                dx, dy = math.cos(ang) * 38.0, math.sin(ang) * 38.0
                self.static_3d_faces.extend(make_box_faces(plx + dx * 0.55, ply + dy * 0.55, pz + 74.0, 46.0, 16.0, 6.0, (44, 124, 64), yaw=ang, top_color=(66, 158, 84)))

        # Right Food Court VIP Velvet Rope Rail
        for vx, vy in ((125.0, 610.0), (285.0, 645.0)):
            self.static_3d_faces.extend(make_cylinder_faces(vx, vy, 0.0, 4.0, 14.0, 8, (158, 166, 178), (218, 224, 234)))
            self.static_3d_faces.extend(make_cylinder_faces(vx, vy, 4.0, 40.0, 4.5, 6, (186, 194, 206), (232, 238, 246)))
        self.static_lines.append(((125.0, 610.0, 35.0), (285.0, 645.0, 35.0), (176, 36, 56), 5))

        # Subtle glowing teal Atrium Express Lift pad at bottom return zone
        lx, ly = self.LIFT_PAD_POS
        self.static_3d_faces.extend(make_cylinder_faces(lx, ly, 0.0, 4.0, self.LIFT_PAD_R, 14, (32, 148, 164), (72, 232, 238)))
        self.static_3d_faces.extend(make_cylinder_faces(lx, ly, 4.0, 5.2, self.LIFT_PAD_R - 14.0, 14, (22, 62, 78), (32, 88, 112)))

        # Side mall atrium support columns & far Food Court neon storefront facade (frames CHASE cam!)
        for col_x in (-445.0, 445.0):
            for col_y in (-350.0, 150.0, 620.0):
                self.static_3d_faces.extend(make_cylinder_faces(col_x, col_y, 0.0, 290.0, 26.0, 8, (164, 158, 148), (196, 190, 180)))
        self.static_3d_faces.extend(make_box_faces(0.0, 845.0, 115.0, 920.0, 22.0, 230.0, (46, 52, 68), top_color=(64, 72, 92)))
        # Glowing neon food-court & arcade storefront lightboxes along far wall
        self.static_3d_faces.extend(make_box_faces(-220.0, 830.0, 138.0, 240.0, 10.0, 46.0, (24, 168, 152), top_color=(72, 238, 214)))
        self.static_3d_faces.extend(make_box_faces(0.0, 830.0, 152.0, 165.0, 12.0, 52.0, (44, 142, 206), top_color=(88, 224, 255)))
        self.static_3d_faces.extend(make_box_faces(220.0, 830.0, 138.0, 240.0, 10.0, 46.0, (194, 58, 134), top_color=(244, 112, 182)))

        # 7. Crisp Atrium Labels
        self.static_labels = [
            {"text": "DOWN", "pos": (-126.0, -568.0, self.Z_TOP + 3.0), "dir": (1.0, 0.0, 0.0), "color": (92, 245, 165), "size": 22},
            {"text": "UP", "pos": (126.0, -568.0, self.Z_TOP + 3.0), "dir": (1.0, 0.0, 0.0), "color": (255, 152, 76), "size": 22},
            {"text": "WET", "pos": (wx, wy + 12.0, wz + 22.0), "dir": (1.0, 0.0, 0.0), "color": (22, 20, 14), "size": 18},
            {"text": "LIFT UP", "pos": (lx, ly, 7.0), "dir": None, "color": (120, 248, 255), "size": 20},
            {"text": "FOOD COURT", "pos": (0.0, 822.0, 154.0), "dir": None, "color": (255, 240, 130), "size": 24},
        ]

    def dynamic_plane_faces(self, t_sec):
        """Animate moving Down/Up serrated escalator steps and fountain water shimmer."""
        faces = []
        n_steps = 10
        for fy0, fy1, fz0, fz1 in (
            (self.Y_F1_TOP, self.Y_F1_BOT, self.Z_TOP, self.Z_MID),
            (self.Y_F2_TOP, self.Y_F2_BOT, self.Z_MID, self.Z_BOT),
        ):
            dy_total = fy1 - fy0
            step_len = dy_total / n_steps
            # Left lane (DOWN moves +Y), Right lane (UP moves -Y)
            for lane_x0, lane_x1, speed_dir, edge_col in (
                (-212.0, -40.0, 1.0, (98, 232, 164)),
                (40.0, 212.0, -1.0, (238, 194, 48)),
            ):
                phase = (t_sec * 0.55 * speed_dir) % 1.0
                for i in range(n_steps):
                    t_a = (i + phase) / n_steps
                    t_b = min(1.0, t_a + 0.045)
                    if t_a >= 0.99:
                        continue
                    ya = fy0 + dy_total * t_a
                    yb = fy0 + dy_total * t_b
                    za = fz0 + (fz1 - fz0) * t_a + 2.5
                    zb = fz0 + (fz1 - fz0) * t_b + 2.5
                    shade = 104 + ((i % 2) * 16)
                    step_col = (shade, shade + 6, shade + 14)
                    faces.append(([(lane_x0, ya, za), (lane_x1, ya, za), (lane_x1, yb, zb), (lane_x0, yb, zb)], step_col, False))
                    # Glowing thin safety lip at outer step nose
                    yb_lip = ya + min(step_len * 0.25, 8.0)
                    zb_lip = za - 1.0
                    faces.append(([(lane_x0, yb, zb), (lane_x1, yb, zb), (lane_x1, yb_lip, zb_lip), (lane_x0, yb_lip, zb_lip)], edge_col, False))

        # Subtle fountain water highlight ripple
        pulse = 0.5 + 0.5 * math.sin(t_sec * 3.2)
        wcol = (int(70 + 35 * pulse), int(205 + 30 * pulse), 232)
        fcx = (self.FOUNTAIN_X0 + self.FOUNTAIN_X1) * 0.5
        fcy = (self.FOUNTAIN_Y0 + self.FOUNTAIN_Y1) * 0.5
        r_rip = 18.0 + 18.0 * pulse
        faces.append(([(fcx - r_rip, fcy - r_rip * 0.6, 27.6), (fcx + r_rip, fcy - r_rip * 0.6, 27.6), (fcx + r_rip, fcy + r_rip * 0.6, 27.6), (fcx - r_rip, fcy + r_rip * 0.6, 27.6)], wcol, False))
        return faces

    def conveyor_velocity(self, surface_tag):
        """Return (vx_push, vy_push) conveyor speed imparted by escalator steps."""
        if surface_tag == "escalator_down":
            return (0.0, 155.0)
        if surface_tag == "escalator_up":
            return (0.0, -185.0)
        return (0.0, 0.0)

    def surface_info(self, x, y, z):
        """Return (ground_z, nx, ny, nz, surface_tag) beneath (x, y, z)."""
        # 1. Upper Launch Mezzanine Deck (z = 240)
        if abs(x) <= 340.0 and self.Y_TOP_START <= y <= self.Y_F1_TOP and z >= self.Z_TOP - 28.0:
            return self.Z_TOP, 0.0, 0.0, 1.0, "marble_tile"

        # 2. Flight 1 Escalator Bank (-520 < y <= -130, z: 240 -> 120)
        if abs(x) <= 238.0 and self.Y_F1_TOP < y <= self.Y_F1_BOT:
            ez = self._flight1_z(y)
            if z >= ez - 24.0:
                if abs(x) <= self.SPINE_HALF_W and z >= ez + 12.0:
                    slope = (self.Z_MID - self.Z_TOP) / (self.Y_F1_BOT - self.Y_F1_TOP)
                    ny = -slope
                    inv = 1.0 / math.hypot(ny, 1.0)
                    return ez + 26.0, 0.0, ny * inv, inv, "steel_spine"
                slope = (self.Z_MID - self.Z_TOP) / (self.Y_F1_BOT - self.Y_F1_TOP)
                ny = -slope
                inv = 1.0 / math.hypot(ny, 1.0)
                stag = "escalator_down" if x < 0.0 else "escalator_up"
                return ez, 0.0, ny * inv, inv, stag

        # 3. Mid-Level Marble Mezzanine (-130 < y <= +90, z = 120)
        if abs(x) <= 360.0 and self.Y_MID_START < y <= self.Y_MID_END and z >= self.Z_MID - 24.0:
            return self.Z_MID, 0.0, 0.0, 1.0, "marble_tile"

        # 4. Flight 2 Escalator Bank (+90 < y <= +480, z: 120 -> 0)
        if abs(x) <= 238.0 and self.Y_F2_TOP < y <= self.Y_F2_BOT:
            ez = self._flight2_z(y)
            if z >= ez - 24.0:
                if abs(x) <= self.SPINE_HALF_W and z >= ez + 12.0:
                    slope = (self.Z_BOT - self.Z_MID) / (self.Y_F2_BOT - self.Y_F2_TOP)
                    ny = -slope
                    inv = 1.0 / math.hypot(ny, 1.0)
                    return ez + 26.0, 0.0, ny * inv, inv, "steel_spine"
                slope = (self.Z_BOT - self.Z_MID) / (self.Y_F2_BOT - self.Y_F2_TOP)
                ny = -slope
                inv = 1.0 / math.hypot(ny, 1.0)
                stag = "escalator_down" if x < 0.0 else "escalator_up"
                return ez, 0.0, ny * inv, inv, stag

        # 5. Flight 2 Chrome Comb-Plate Exit Kicker (+480 < y <= +535, z: 0.5 -> 16)
        if abs(x) <= 220.0 and self.Y_F2_BOT < y <= self.Y_COMB_END and z <= 42.0:
            t = (y - self.Y_F2_BOT) / (self.Y_COMB_END - self.Y_F2_BOT)
            kz = 0.5 + 15.5 * t
            slope = 15.5 / (self.Y_COMB_END - self.Y_F2_BOT)
            ny = -slope
            inv = 1.0 / math.hypot(ny, 1.0)
            return kz, 0.0, ny * inv, inv, "popsicle_ramp"

        # 6. Lower Food Court Fountain Basin Platform
        if self.FOUNTAIN_X0 <= x <= self.FOUNTAIN_X1 and self.FOUNTAIN_Y0 <= y <= self.FOUNTAIN_Y1 and z >= 14.0:
            return 26.8, 0.0, 0.0, 1.0, "tape"

        # 7. Ground Food Court & Atrium Checkered Marble Floor (z = 0)
        return self.Z_BOT, 0.0, 0.0, 1.0, "marble_tile"

    def resolve_horizontal_colliders(self, board):
        """Handle balustrade guide walls, center spine, wet cone flyover, and atrium lift warp."""
        events = []
        if self.lift_cooldown > 0.0:
            self.lift_cooldown = max(0.0, self.lift_cooldown - 1.0 / 60.0)

        ez = self._escalator_z(board.y)
        in_f1 = self.Y_F1_TOP <= board.y <= self.Y_F1_BOT
        in_f2 = self.Y_F2_TOP <= board.y <= self.Y_F2_BOT

        # 1. Cross-Spine Gap check ('Gap the Shaft') + Right Wrong-Way achievement check
        if (in_f1 or in_f2) and abs(board.x) <= 38.0 and board.airborne and board.z > ez + 28.0:
            if not board.plane_gap_awarded:
                board.plane_gap_awarded = True
                events.append("shaft_gap")

        if (in_f1 or in_f2) and 38.0 <= board.x <= 220.0 and not board.airborne and math.hypot(board.vx, board.vy) > 95.0:
            if "wrong_way" in board.objectives and not board.objectives["wrong_way"]:
                events.append("wrong_way_drive")

        # 2. Outer tempered glass balustrades along escalator shafts & mezzanine balconies
        if board.y <= self.Y_F1_TOP and board.z >= self.Z_TOP - 20.0 and board.z < self.Z_TOP + 32.0:
            if board.x < -326.0:
                board.x = -326.0
                board.vx = abs(board.vx) * 0.65
                events.append("wall_tap")
            elif board.x > 326.0:
                board.x = 326.0
                board.vx = -abs(board.vx) * 0.65
                events.append("wall_tap")
            if board.y < self.Y_TOP_START + 18.0:
                board.y = self.Y_TOP_START + 18.0
                board.vy = abs(board.vy) * 0.65
                events.append("wall_tap")
        elif (in_f1 or in_f2) and ez - 6.0 <= board.z < ez + 30.0:
            # Keep board smoothly inside glass shaft unless jumping over the outer coping!
            if board.x < -218.0 and board.x > -246.0:
                board.x = -218.0
                if board.vx < 0.0:
                    board.vx = -board.vx * 0.62
                    events.append("wall_tap")
            elif board.x > 218.0 and board.x < 246.0:
                board.x = 218.0
                if board.vx > 0.0:
                    board.vx = -board.vx * 0.62
                    events.append("wall_tap")
            # Low bump into center brushed-steel spine when riding low on steps
            if abs(board.x) < 38.0 and board.z < ez + 22.0 and not board.grinding:
                push_dir = -1.0 if board.vx > 0.0 or board.x < 0.0 else 1.0
                board.x = push_dir * 38.0
                board.vx = -board.vx * 0.55
                events.append("wall_tap")
        elif self.Y_MID_START < board.y <= self.Y_MID_END and board.z >= self.Z_MID - 20.0 and board.z < self.Z_MID + 32.0:
            if board.x < -346.0:
                board.x = -346.0
                board.vx = abs(board.vx) * 0.65
                events.append("wall_tap")
            elif board.x > 346.0:
                board.x = 346.0
                board.vx = -abs(board.vx) * 0.65
                events.append("wall_tap")

        # 3. Yellow Wet Floor A-Frame Sign check ('Slippery When Wet')
        wx, wy = self.WET_CONE_POS
        d_wet = math.hypot(board.x - wx, board.y - wy)
        if d_wet < 56.0 and self.Z_MID - 12.0 <= board.z <= self.Z_MID + 95.0:
            if board.airborne and board.z > self.Z_MID + 26.0:
                if "wet_floor" in board.objectives and not board.objectives["wet_floor"]:
                    events.append("wet_floor_clear")
            elif board.z < self.Z_MID + 22.0 and d_wet < 28.0 and not board.grinding:
                nx = (board.x - wx) / max(0.01, d_wet)
                ny = (board.y - wy) / max(0.01, d_wet)
                board.x = wx + nx * 29.0
                board.y = wy + ny * 29.0
                board.vx += nx * 130.0
                board.vy += ny * 130.0
                board.vz = max(board.vz, 115.0)
                events.append("lego_bump")

        # 4. Food Court Deep End Drop check (jumping/dropping past comb-plate into Food Court / Fountain)
        if board.y >= self.Y_COMB_END and (board.air_peak_z >= 30.0 or (self.FOUNTAIN_X0 <= board.x <= self.FOUNTAIN_X1 and self.FOUNTAIN_Y0 <= board.y <= self.FOUNTAIN_Y1)):
            if "fountain_drop" in board.objectives and not board.objectives["fountain_drop"]:
                events.append("fountain_drop")

        # 5. Atrium Express Lift Return Pad at bottom (warps smoothly back to skylight start!)
        lx, ly = self.LIFT_PAD_POS
        if math.hypot(board.x - lx, board.y - ly) <= self.LIFT_PAD_R and board.z <= 28.0 and self.lift_cooldown <= 0.0:
            self.lift_cooldown = 1.6
            sx, sy, sz, syaw = self.SPAWN_POSE
            board.x = sx
            board.y = sy
            board.z = sz + 18.0
            board.vx = 0.0
            board.vy = 180.0
            board.vz = 155.0
            board.yaw = syaw
            board.airborne = True
            board.grinding = False
            board.active_rail = None
            events.append("lift_warp")

        # 6. Keep player within outer atrium mall bounds
        if board.x < -self.ATRIUM_HALF_W + 22.0:
            board.x = -self.ATRIUM_HALF_W + 22.0
            board.vx = abs(board.vx) * 0.72 + 80.0
            board.vz = max(board.vz, 165.0)
        elif board.x > self.ATRIUM_HALF_W - 22.0:
            board.x = self.ATRIUM_HALF_W - 22.0
            board.vx = -abs(board.vx) * 0.72 - 80.0
            board.vz = max(board.vz, 165.0)
        if board.y < self.ATRIUM_Y_MIN + 22.0:
            board.y = self.ATRIUM_Y_MIN + 22.0
            board.vy = abs(board.vy) * 0.72 + 80.0
        elif board.y > self.ATRIUM_Y_MAX - 22.0:
            board.y = self.ATRIUM_Y_MAX - 22.0
            board.vy = -abs(board.vy) * 0.72 - 90.0
            board.vz = max(board.vz, 175.0)

        return events
