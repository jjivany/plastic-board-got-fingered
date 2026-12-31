"""Level 2: 'Even Leftiers: Shed Bar' — 3D geometry, heightfield, rails, and colliders.

Models the backyard-shed workbench DIY fingerboard mockup:
- Scarred plywood workbench + left-handed green-handled tin snips
- 24-can cardboard beer flat patched with blue & silver duct tape + catalog page
- Top-left red-capped spray can tower
- Mid-left thick silver duct-tape roll kicker
- Centerpiece white PVC elbow pipe draped with a red shop rag
- Mid-right twin wooden beer tap handles taped over tuna cans
- Bottom-center blue plastic hardware organizer ramp over a 2x4 wedge with
  hot-glued brass hex nuts & lag-bolt spine + upside-down 'Even Leftier Shed Bar' text
- Bottom-left black nubbed bar spill mat & protruding chrome box-end wrench
"""

import math

from park_snaking_hangers import GrindRail, make_box_faces, make_cylinder_faces, rot_z


class ShedBarPark:
    """Complete 3D world model & skate physics surface for Level 2."""

    LEVEL_ID = "shed_bar"
    TITLE = "Even Leftiers: Shed Bar"
    SHORT_NAME = "LVL 2: SHED BAR"
    BACKDROP_COLORS = ((84, 62, 42), (46, 34, 22))
    SPAWN_POSE = (-105.0, 175.0, 1.0, -math.pi * 0.45)

    OBJECTIVES_SPEC = [
        ("stiff_pour", "Stiff Pour Boardslide (Tap Handles)"),
        ("bust_nut", "Busting a Nut (Hex-Bolt Spine)"),
        ("pvc_pullover", "Clean Pullover (PVC & Shop Rag)"),
        ("red_cap", "Red Cap Stall (Spray Can Top)"),
        ("wrench_snake", "Back-Pocket Snaker (Chrome Wrench)"),
    ]

    TRAY_HALF_W = 345.0
    TRAY_HALF_H = 445.0
    WALL_H = 54.0
    WALL_T = 20.0

    # Workbench surface underneath tray
    OTT_HALF_W = 540.0
    OTT_HALF_H = 630.0
    OTT_Z = -26.0
    FLOOR_Z = -135.0

    # Key obstacle coordinates matching the overhead mockup
    CANISTER_POS = (-210.0, -295.0)
    CANISTER_R = 76.0
    CANISTER_LID_R = 46.0
    CANISTER_H = 144.0

    TAPE_POS = (-272.0, -35.0)
    TAPE_R = 56.0
    TAPE_H = 58.0

    PVC_POS = (24.0, -185.0)
    PVC_R = 42.0

    TAP_RAIL_X = 248.0
    TAP_RAIL_Y0 = -255.0
    TAP_RAIL_Y1 = 115.0
    TAP_RAIL_Z = 56.0

    RAMP_X0 = -40.0
    RAMP_X1 = 212.0
    RAMP_Y0 = 85.0
    RAMP_Y1 = 365.0
    RAMP_SPINE_Y = 215.0
    RAMP_PEAK_Z = 66.0
    RAMP_FRONT_Z = 8.0
    RAMP_BACK_Z = 20.0

    MAT_X0 = -292.0
    MAT_X1 = -142.0
    MAT_Y0 = 205.0
    MAT_Y1 = 362.0

    WRENCH_A = (-205.0, 305.0, 26.0)
    WRENCH_B = (-390.0, 495.0, 48.0)

    # Shed party surprises & props (IPA tallboys, sparkling wine, Keith's bottle & cap, bikini drop)
    IPA_POS_A = (-66.0, -352.0)
    IPA_POS_B = (62.0, -352.0)
    IPA_R = 30.0
    IPA_H = 84.0

    BUBBLY_POS = (256.0, -352.0)
    BUBBLY_R = 32.0
    BUBBLY_H = 128.0

    KEITH_POS = (284.0, 292.0)
    KEITH_R = 28.0
    KEITH_H = 112.0
    CAP_POS = (224.0, 392.0)

    BIKINI_POS = (-8.0, 34.0)
    BIKINI_REST_Z = 56.0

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

        # Interactive surprise states for Shed Bar
        self.t_shed = 0.0
        self.cork_timer = 0.0
        self.cork_flight = 0.0
        self.ipa_wobble = 0.0
        self.bikini_active = False
        self.bikini_z = 640.0
        self.bikini_vz = 0.0
        self.bikini_style = 0
        self._auto_bikini_done = False
        self._cap_cooldown = 0.0
        self._bikini_strap_rails = []

        self._build_rails()
        self._build_snake_gates()
        self._build_static_geometry()

    def _build_rails(self):
        self.grind_rails = [
            GrindRail(
                "Stiff Pour Tap Rail",
                (self.TAP_RAIL_X, self.TAP_RAIL_Y0, self.TAP_RAIL_Z),
                (self.TAP_RAIL_X, self.TAP_RAIL_Y1, self.TAP_RAIL_Z),
                radius=20.0,
                material="wood",
                bonus=340,
                obj_key="stiff_pour",
            ),
            GrindRail(
                "Hex-Bolt Spine",
                (self.RAMP_X0, self.RAMP_SPINE_Y, self.RAMP_PEAK_Z),
                (self.RAMP_X1, self.RAMP_SPINE_Y, self.RAMP_PEAK_Z),
                radius=17.0,
                material="hanger",
                bonus=320,
                obj_key="bust_nut",
            ),
            GrindRail(
                "Chrome Wrench",
                self.WRENCH_A,
                self.WRENCH_B,
                radius=20.0,
                material="hanger",
                bonus=460,
                obj_key="wrench_snake",
            ),
            GrindRail(
                "PVC Elbow Crest",
                (self.PVC_POS[0] - 58.0, self.PVC_POS[1] - 12.0, 56.0),
                (self.PVC_POS[0] + 54.0, self.PVC_POS[1] + 28.0, 56.0),
                radius=22.0,
                material="hanger",
                bonus=350,
                obj_key="pvc_pullover",
            ),
            GrindRail(
                "Left Tray Coping",
                (-self.TRAY_HALF_W, -425.0, self.WALL_H),
                (-self.TRAY_HALF_W, 425.0, self.WALL_H),
                radius=14.0,
                material="cardboard",
                bonus=200,
            ),
            GrindRail(
                "Right Tray Coping",
                (self.TRAY_HALF_W, -425.0, self.WALL_H),
                (self.TRAY_HALF_W, 425.0, self.WALL_H),
                radius=14.0,
                material="cardboard",
                bonus=200,
            ),
            GrindRail(
                "Double IPA Bridge",
                (self.IPA_POS_A[0], self.IPA_POS_A[1], self.IPA_H + 2.0),
                (self.IPA_POS_B[0], self.IPA_POS_B[1], self.IPA_H + 2.0),
                radius=22.0,
                material="lego",
                bonus=360,
            ),
            GrindRail(
                "Sparkling Gold Foil Neck",
                (self.BUBBLY_POS[0] - 18.0, self.BUBBLY_POS[1] - 18.0, self.BUBBLY_H),
                (self.BUBBLY_POS[0] + 18.0, self.BUBBLY_POS[1] + 18.0, self.BUBBLY_H),
                radius=20.0,
                material="hanger",
                bonus=350,
            ),
        ]
        bx, by = self.BIKINI_POS
        bz = self.BIKINI_REST_Z + 6.0
        self._bikini_strap_rails = [
            GrindRail("Left Bikini Halter Strap", (bx - 102.0, by - 142.0, bz - 8.0), (bx - 58.0, by - 40.0, bz + 8.0), radius=18.0, material="hanger", bonus=400),
            GrindRail("Right Bikini Halter Strap", (bx + 102.0, by - 142.0, bz - 8.0), (bx + 58.0, by - 40.0, bz + 8.0), radius=18.0, material="hanger", bonus=400),
            GrindRail("Bikini Back Tie Spine", (bx - 165.0, by + 42.0, bz - 6.0), (bx - 96.0, by + 16.0, bz + 2.0), radius=18.0, material="hanger", bonus=380),
        ]

    def _build_snake_gates(self):
        self.snake_gates = [
            {"id": 0, "name": "Catalog Cut", "pos": (-95.0, -210.0, 22.0), "r": 56.0, "min_z": 0.0},
            {"id": 1, "name": "Spray Can Orbit", "pos": (-280.0, -255.0, 22.0), "r": 54.0, "min_z": 0.0},
            {"id": 2, "name": "Duct Tape Cut", "pos": (-180.0, -25.0, 22.0), "r": 54.0, "min_z": 0.0},
            {"id": 3, "name": "PVC Pullover", "pos": (24.0, -185.0, 72.0), "r": 68.0, "min_z": 36.0},
            {"id": 4, "name": "Stiff Pour Pass", "pos": (246.0, -65.0, 58.0), "r": 58.0, "min_z": 0.0},
            {"id": 5, "name": "Hex-Bolt Spine", "pos": (86.0, 215.0, 72.0), "r": 64.0, "min_z": 42.0},
            {"id": 6, "name": "Back-Pocket Wrench", "pos": (-285.0, 390.0, 44.0), "r": 68.0, "min_z": 0.0},
        ]

    def _build_static_geometry(self):
        # 1. Dark shed floor below workbench
        for ix in range(-3, 4):
            x0, x1 = ix * 420.0, (ix + 1) * 420.0
            shade = 56 + ((ix * 11) % 10)
            self.static_ground_polys.append(([(x0, -1500.0, self.FLOOR_Z), (x1, -1500.0, self.FLOOR_Z), (x1, 1500.0, self.FLOOR_Z), (x0, 1500.0, self.FLOOR_Z)], (shade, int(shade * 0.78), int(shade * 0.56))))

        # 2. Scarred warm plywood shed workbench slab
        ow, oh = self.OTT_HALF_W, self.OTT_HALF_H
        self.static_3d_faces.extend(
            make_box_faces(0.0, 0.0, (self.FLOOR_Z + self.OTT_Z) * 0.5, ow * 2.0, oh * 2.0, self.OTT_Z - self.FLOOR_Z, (124, 86, 48), top_color=(164, 118, 72))
        )
        # Workbench plank grain & tool bench marks
        for yy in range(-520, 560, 130):
            self.static_lines.append(((-ow + 14, yy, self.OTT_Z + 0.6), (ow - 14, yy, self.OTT_Z + 0.6), (112, 76, 40), 2))
        for xx in (-390.0, 390.0):
            self.static_lines.append(((xx, -oh + 14, self.OTT_Z + 0.6), (xx, oh - 14, self.OTT_Z + 0.6), (116, 80, 42), 1))

        # Left-handed green-handled tin snips resting on workbench outside top-left
        sx, sy = -402.0, -215.0
        snip_yaw = 0.28
        for side in (-1.0, 1.0):
            bx, by = rot_z(side * 16.0, -48.0, snip_yaw)
            hx, hy = rot_z(side * 22.0, 52.0, snip_yaw)
            self.static_3d_faces.extend(make_box_faces(sx + bx, sy + by, self.OTT_Z + 5.0, 14.0, 88.0, 10.0, (148, 154, 164), yaw=snip_yaw - side * 0.14, top_color=(194, 200, 210)))
            self.static_3d_faces.extend(make_box_faces(sx + hx, sy + hy, self.OTT_Z + 6.0, 18.0, 102.0, 12.0, (24, 112, 68), yaw=snip_yaw + side * 0.16, top_color=(36, 146, 88)))

        # 3. Cardboard 24-can beer flat tray base & walls
        tw, th = self.TRAY_HALF_W, self.TRAY_HALF_H
        self.static_3d_faces.extend(
            make_box_faces(0.0, 0.0, self.OTT_Z * 0.5, (tw + self.WALL_T) * 2.0, (th + self.WALL_T) * 2.0, -self.OTT_Z, (128, 98, 68), top_color=(168, 134, 98))
        )
        wt, wh = self.WALL_T, self.WALL_H
        self.static_3d_faces.extend(make_box_faces(0.0, -th - wt * 0.5, wh * 0.5, (tw + wt) * 2.0, wt, wh, (132, 102, 72), top_color=(172, 140, 104)))
        self.static_3d_faces.extend(make_box_faces(42.0, th + wt * 0.5, wh * 0.5, (tw + wt) * 2.0 - 84.0, wt, wh, (136, 106, 74), top_color=(176, 144, 108)))
        self.static_3d_faces.extend(make_box_faces(-tw - wt * 0.5, 0.0, wh * 0.5, wt, th * 2.0, wh, (134, 104, 74), top_color=(174, 142, 106)))
        self.static_3d_faces.extend(make_box_faces(tw + wt * 0.5, 0.0, wh * 0.5, wt, th * 2.0, wh, (130, 100, 70), top_color=(170, 138, 102)))

        # Blue painter's tape & silver duct tape rim patches (matching mockup!)
        self.static_decals.append(([(-tw, -405, 0.8), (-tw + 38, -405, 0.8), (-tw + 38, -230, 0.8), (-tw, -230, 0.8)], (32, 92, 182)))
        self.static_decals.append(([(tw - 38, -405, 0.8), (tw, -405, 0.8), (tw, -250, 0.8), (tw - 38, -250, 0.8)], (32, 92, 182)))
        self.static_decals.append(([(tw - 42, 210, 0.8), (tw, 210, 0.8), (tw, 405, 0.8), (tw - 42, 405, 0.8)], (32, 92, 182)))
        self.static_decals.append(([(tw - 28, 300, 0.95), (tw, 300, 0.95), (tw, 420, 0.95), (tw - 28, 420, 0.95)], (178, 184, 192)))

        # 4. Torn printed hardware catalog page taped flat on center floor
        px0, px1, py0, py1 = -188.0, 205.0, -372.0, -24.0
        self.static_decals.append(([(px0, py0, 1.0), (px1, py0, 1.0), (px1, py1, 1.0), (px0, py1, 1.0)], (236, 232, 220)))
        # Catalog grid boxes & tool diagrams on paper
        self.static_decals.append(([(-168, -345, 1.15), (-56, -345, 1.15), (-56, -248, 1.15), (-168, -248, 1.15)], (218, 204, 174)))
        self.static_decals.append(([(75, -345, 1.15), (185, -345, 1.15), (185, -260, 1.15), (75, -260, 1.15)], (196, 178, 148)))
        self.static_decals.append(([(-158, -120, 1.15), (-48, -120, 1.15), (-48, -42, 1.15), (-158, -42, 1.15)], (198, 212, 224)))
        # Masking tape tabs holding catalog sheet down
        self.static_decals.append(([(-208, -210, 1.25), (-168, -210, 1.25), (-168, -155, 1.25), (-208, -155, 1.25)], (228, 222, 192)))
        self.static_decals.append(([(185, -210, 1.25), (225, -210, 1.25), (225, -155, 1.25), (185, -155, 1.25)], (228, 222, 192)))
        self.static_decals.append(([(-32, -40, 1.25), (42, -40, 1.25), (42, -10, 1.25), (-32, -10, 1.25)], (228, 222, 192)))
        # Crisp catalog column divider ink lines
        for vx in (-40.0, 62.0):
            self.static_lines.append(((vx, py0 + 12, 1.3), (vx, py1 - 12, 1.3), (120, 118, 114), 1))

        # 5. Top-Left Spray Can with tapered silver shoulder & red plastic spray cap
        rcx, rcy = self.CANISTER_POS
        self.static_3d_faces.extend(
            make_cylinder_faces(rcx, rcy, 0.0, self.CANISTER_H - 34.0, self.CANISTER_R, 14, (58, 62, 70), (192, 196, 204), label_band=(14.0, 86.0, (194, 48, 42)))
        )
        # Tapered shoulder & bright red spray cap
        self.static_3d_faces.extend(
            make_cylinder_faces(rcx, rcy, self.CANISTER_H - 34.0, self.CANISTER_H - 18.0, 60.0, 14, (194, 198, 206), (218, 222, 230))
        )
        self.static_3d_faces.extend(
            make_cylinder_faces(rcx, rcy, self.CANISTER_H - 18.0, self.CANISTER_H, self.CANISTER_LID_R, 14, (204, 42, 44), (232, 56, 56))
        )
        self.lid_decals.append(([(rcx - 10, rcy - 10, self.CANISTER_H + 1.2), (rcx + 12, rcy - 10, self.CANISTER_H + 1.2), (rcx + 12, rcy + 12, self.CANISTER_H + 1.2), (rcx - 10, rcy + 12, self.CANISTER_H + 1.2)], (180, 32, 34)))

        # 6. Mid-Left Thick Silver Duct-Tape Roll
        tcx, tcy = self.TAPE_POS
        self.static_3d_faces.extend(
            make_cylinder_faces(tcx, tcy, 0.0, self.TAPE_H, self.TAPE_R, 14, (158, 164, 172), (186, 192, 200))
        )
        self.static_3d_faces.extend(
            make_cylinder_faces(tcx, tcy, self.TAPE_H - 2.0, self.TAPE_H + 1.0, self.TAPE_R * 0.56, 12, (132, 102, 74), (118, 90, 64))
        )

        # 7. Centerpiece White PVC Elbow Pipe & Greasy Red Shop Rag
        px, py = self.PVC_POS
        # Two perpendicular PVC socket legs forming a crisp 90-degree bend
        self.static_3d_faces.extend(make_box_faces(px - 30.0, py - 12.0, 26.0, 68.0, 44.0, 46.0, (226, 230, 236), yaw=0.22, top_color=(248, 250, 252)))
        self.static_3d_faces.extend(make_box_faces(px + 20.0, py + 14.0, 26.0, 56.0, 52.0, 48.0, (220, 224, 230), yaw=0.22, top_color=(244, 246, 250)))
        # Socket collars
        self.static_3d_faces.extend(make_box_faces(px - 58.0, py - 18.0, 27.0, 16.0, 50.0, 52.0, (212, 216, 224), yaw=0.22, top_color=(238, 240, 246)))
        self.static_3d_faces.extend(make_box_faces(px + 28.0, py + 42.0, 27.0, 54.0, 16.0, 52.0, (212, 216, 224), yaw=0.22, top_color=(238, 240, 246)))
        # Crumpled crimson red greasy shop rag draped over upper/right elbow
        self.static_3d_faces.extend(make_box_faces(px + 42.0, py - 42.0, 16.0, 118.0, 88.0, 28.0, (162, 42, 48), yaw=-0.35, top_color=(188, 56, 62)))
        self.static_3d_faces.extend(make_box_faces(px + 72.0, py - 14.0, 24.0, 82.0, 62.0, 34.0, (148, 36, 42), yaw=0.45, top_color=(176, 48, 54)))

        # 8. Mid-Right Twin Wooden Beer Tap Handles taped over Two Tuna Cans
        tx = self.TAP_RAIL_X
        for cy_can in (-175.0, 55.0):
            self.static_3d_faces.extend(
                make_cylinder_faces(tx - 6.0, cy_can, 0.0, 42.0, 52.0, 14, (168, 174, 182), (206, 212, 218), label_band=(8.0, 32.0, (142, 168, 112)))
            )
            # Silver duct tape strapping tap handle to tuna can top
            self.static_3d_faces.extend(make_box_faces(tx, cy_can, 50.0, 52.0, 26.0, 14.0, (172, 178, 186), top_color=(198, 204, 212)))
        # Two turned oak beer tap handles joined end-to-end
        self.static_3d_faces.extend(make_box_faces(tx, -162.0, self.TAP_RAIL_Z - 6.0, 26.0, 182.0, 24.0, (146, 98, 48), top_color=(178, 126, 68)))
        self.static_3d_faces.extend(make_box_faces(tx, 24.0, self.TAP_RAIL_Z - 6.0, 26.0, 182.0, 24.0, (142, 94, 46), top_color=(174, 122, 64)))

        # 9. Bottom-Center Blue Plastic Hardware Organizer Lid Ramp + 2x4 Wedge + Brass Hex Nuts & Lag Bolt
        rx0, rx1 = self.RAMP_X0, self.RAMP_X1
        ry0, ry1 = self.RAMP_Y0, self.RAMP_Y1
        # Scrap 2x4 wood wedge underneath protruding cleanly at left & right sides
        self.static_3d_faces.extend(make_box_faces((rx0 + rx1) * 0.5, self.RAMP_SPINE_Y, 18.0, (rx1 - rx0) + 92.0, 68.0, 36.0, (172, 128, 78), yaw=-0.12, top_color=(212, 168, 112), skip_top=True))
        # Blue sloped lid panels (segmented into smooth slopes so painter's sort stays razor clean!)
        blue_side = (28, 92, 178)
        blue_top_a = (44, 124, 224)
        blue_top_b = (38, 114, 212)
        seg_count = 10
        seg_dy = (ry1 - ry0) / seg_count
        for i in range(seg_count):
            sy_a = ry0 + i * seg_dy
            sy_b = sy_a + seg_dy
            za = self.ramp_height_at_y(sy_a)
            zb = self.ramp_height_at_y(sy_b)
            tcol = blue_top_a if i < seg_count // 2 else blue_top_b
            self.static_3d_faces.append(([(rx0, sy_a, za), (rx1, sy_a, za), (rx1, sy_b, zb), (rx0, sy_b, zb)], tcol, True))
            self.static_3d_faces.append(([(rx0, sy_a, max(0.0, za - 12.0)), (rx0, sy_b, max(0.0, zb - 12.0)), (rx0, sy_b, zb), (rx0, sy_a, za)], blue_side, True))
            self.static_3d_faces.append(([(rx1, sy_a, za), (rx1, sy_b, zb), (rx1, sy_b, max(0.0, zb - 12.0)), (rx1, sy_a, max(0.0, za - 12.0))], blue_side, True))
        # Front lip skirt
        self.static_3d_faces.append(([(rx0, ry1, self.RAMP_FRONT_Z), (rx1, ry1, self.RAMP_FRONT_Z), (rx1, ry1, 0.0), (rx0, ry1, 0.0)], blue_side, True))

        # Two brass hex nuts & steel lag bolt hot-glued across the hinge spine
        for nx_nut in (12.0, 158.0):
            self.static_3d_faces.extend(make_cylinder_faces(nx_nut, self.RAMP_SPINE_Y, self.RAMP_PEAK_Z - 2.0, self.RAMP_PEAK_Z + 12.0, 16.0, 6, (186, 154, 72), (218, 186, 98)))
        self.static_3d_faces.extend(make_box_faces(85.0, self.RAMP_SPINE_Y, self.RAMP_PEAK_Z + 6.0, 96.0, 14.0, 12.0, (176, 184, 194), top_color=(216, 222, 232)))
        self.static_3d_faces.extend(make_cylinder_faces(42.0, self.RAMP_SPINE_Y, self.RAMP_PEAK_Z, self.RAMP_PEAK_Z + 14.0, 11.0, 6, (162, 170, 182), (208, 214, 226)))

        # 10. Bottom-Left Sticky Black Bar Spill Mat + Protruding Chrome Box Wrench
        mx0, mx1, my0, my1 = self.MAT_X0, self.MAT_X1, self.MAT_Y0, self.MAT_Y1
        self.static_3d_faces.extend(make_box_faces((mx0 + mx1) * 0.5, (my0 + my1) * 0.5, 4.0, mx1 - mx0, my1 - my0, 8.0, (22, 24, 28), top_color=(30, 32, 38)))
        # Grid of rubber drip-mat nub dots
        for gx in range(int(mx0) + 16, int(mx1) - 10, 24):
            self.static_lines.append(((gx, my0 + 12, 8.5), (gx, my1 - 12, 8.5), (56, 60, 68), 3))
        for gy in range(int(my0) + 16, int(my1) - 10, 24):
            self.static_lines.append(((mx0 + 12, gy, 8.5), (mx1 - 12, gy, 8.5), (56, 60, 68), 3))

        # Chrome box-end wrench jutting out past bottom-left edge + silver duct tape
        wa, wb = self.WRENCH_A, self.WRENCH_B
        wcx, wcy = (wa[0] + wb[0]) * 0.5, (wa[1] + wb[1]) * 0.5
        wlen = math.hypot(wb[0] - wa[0], wb[1] - wa[1])
        wyaw = math.atan2(wb[1] - wa[1], wb[0] - wa[0])
        self.static_3d_faces.extend(make_box_faces(wcx, wcy, 36.0, wlen, 22.0, 12.0, (176, 184, 194), yaw=wyaw, top_color=(226, 232, 240)))
        self.static_3d_faces.extend(make_cylinder_faces(wa[0], wa[1], 18.0, 36.0, 22.0, 10, (172, 180, 190), (222, 228, 238)))
        self.static_3d_faces.extend(make_cylinder_faces(wb[0], wb[1], 36.0, 52.0, 26.0, 10, (176, 184, 194), (228, 234, 242)))
        # Silver duct tape strip pinning the wrench onto the bar mat corner
        self.static_3d_faces.extend(make_box_faces(-240.0, 340.0, 38.0, 48.0, 88.0, 6.0, (178, 184, 194), yaw=wyaw + 1.4, top_color=(212, 218, 226)))

        # 10b. Top-Right Sparkling Wine Bottle (emerald green bottle, cream label, tapered gold foil neck)
        wx_b, wy_b = self.BUBBLY_POS
        self.static_3d_faces.extend(
            make_cylinder_faces(wx_b, wy_b, 0.0, self.BUBBLY_H - 46.0, self.BUBBLY_R, 12, (20, 88, 44), (30, 118, 60), label_band=(24.0, 64.0, (238, 224, 184)))
        )
        self.static_3d_faces.extend(
            make_cylinder_faces(wx_b, wy_b, self.BUBBLY_H - 46.0, self.BUBBLY_H - 28.0, 22.0, 10, (26, 102, 52), (38, 134, 70))
        )
        self.static_3d_faces.extend(
            make_cylinder_faces(wx_b, wy_b, self.BUBBLY_H - 28.0, self.BUBBLY_H, 14.0, 10, (224, 184, 58), (246, 214, 96))
        )

        # 10c. Bottom-Right Keith's-Style Pale Ale Bottle + Popped Gold Crown Cap on tray
        kx, ky = self.KEITH_POS
        self.static_3d_faces.extend(
            make_cylinder_faces(kx, ky, 0.0, self.KEITH_H - 42.0, self.KEITH_R, 12, (104, 56, 22), (138, 76, 30), label_band=(20.0, 56.0, (198, 36, 42)))
        )
        # Cream oval/patch front label detail
        self.static_3d_faces.extend(make_box_faces(kx, ky + self.KEITH_R - 2.0, 38.0, 24.0, 6.0, 24.0, (244, 234, 206), top_color=(248, 240, 218)))
        self.static_3d_faces.extend(
            make_cylinder_faces(kx, ky, self.KEITH_H - 42.0, self.KEITH_H - 24.0, 19.0, 10, (118, 64, 26), (146, 82, 34))
        )
        self.static_3d_faces.extend(
            make_cylinder_faces(kx, ky, self.KEITH_H - 24.0, self.KEITH_H - 3.0, 12.0, 10, (188, 34, 40), (218, 52, 56))
        )
        self.static_3d_faces.extend(
            make_cylinder_faces(kx, ky, self.KEITH_H - 3.0, self.KEITH_H + 3.0, 14.0, 10, (214, 174, 56), (242, 204, 84))
        )
        # Flat popped gold bottle cap lying beside Keith's bottle
        cx_p, cy_p = self.CAP_POS
        self.static_3d_faces.extend(make_cylinder_faces(cx_p, cy_p, 0.6, 5.2, 16.0, 12, (206, 166, 52), (242, 206, 88)))

        # 11. Upside-down Sharpie handwriting & beer flat labels
        self.static_labels = [
            {"text": "Even Leftier", "pos": (86.0, 272.0, self.ramp_height_at_y(272.0) + 1.8), "dir": (-1.0, 0.0, 0.0), "color": (16, 18, 24), "size": 26, "upside_down": True},
            {"text": "Shed Bar", "pos": (86.0, 316.0, self.ramp_height_at_y(316.0) + 1.8), "dir": (-1.0, 0.0, 0.0), "color": (16, 18, 24), "size": 26, "upside_down": True},
            {"text": "TOOL BARGAINS", "pos": (12.0, -350.0, 1.5), "dir": (1.0, 0.0, 0.0), "color": (92, 86, 78), "size": 15, "upside_down": False},
            {"text": "BUBBLY", "pos": (wx_b, wy_b + 36.0, 52.0), "dir": None, "color": (246, 224, 120), "size": 15},
            {"text": "KEITH'S", "pos": (kx, ky + 34.0, 44.0), "dir": None, "color": (244, 214, 178), "size": 15},
        ]

    def reset_surprises(self):
        """Reset per-run surprise animations when starting a new heat."""
        self.t_shed = 0.0
        self.cork_timer = 0.0
        self.cork_flight = 0.0
        self.ipa_wobble = 0.0
        self.bikini_active = False
        self.bikini_z = 640.0
        self.bikini_vz = 0.0
        self._auto_bikini_done = False
        self._cap_cooldown = 0.0

    def drop_bikini(self, manual=True):
        """Spawn or re-drop the 3D bikini top from the shed rafters onto the playset."""
        if self.bikini_active and self.bikini_z <= self.BIKINI_REST_Z + 12.0:
            self.bikini_style = (self.bikini_style + 1) % 3
        self.bikini_active = True
        self.bikini_z = 620.0
        self.bikini_vz = -180.0
        if manual:
            self._auto_bikini_done = True

    def pop_sparkling_wine(self):
        """Uncork the sparkling wine bottle and launch a bubbly foam fountain."""
        self.cork_timer = 7.5
        self.cork_flight = 1.0

    def step_park(self, dt, board):
        """Advance falling bikini drop, champagne spray, IPA wobbles, and timed surprises."""
        self.t_shed += dt
        if self._cap_cooldown > 0.0:
            self._cap_cooldown = max(0.0, self._cap_cooldown - dt)
        if self.ipa_wobble > 0.0:
            self.ipa_wobble = max(0.0, self.ipa_wobble - dt * 1.4)
        if self.cork_timer > 0.0:
            self.cork_timer = max(0.0, self.cork_timer - dt)
        if self.cork_flight > 0.0:
            self.cork_flight = max(0.0, self.cork_flight - dt * 0.65)

        # Timed wardrobe-malfunction surprise 14 seconds into a Shed Bar session!
        if not self._auto_bikini_done and self.t_shed >= 14.0:
            self._auto_bikini_done = True
            self.drop_bikini(manual=False)
            board.banner_text = "SURPRISE! BIKINI DROP INBOUND!"
            board.banner_timer = 2.0
            board.banner_color = (255, 118, 194)

        if self.bikini_active and self.bikini_z > self.BIKINI_REST_Z:
            # Gentle fluttering parachute descent onto the center playset
            self.bikini_z = max(self.BIKINI_REST_Z, self.bikini_z + self.bikini_vz * dt)
            self.bikini_vz = max(-240.0, min(-95.0, self.bikini_vz - 65.0 * dt))
            if self.bikini_z <= self.BIKINI_REST_Z:
                board.banner_text = "NICE BIKINI TOP! BOUNCE & GRIND STRAPS!"
                board.banner_timer = 2.1
                board.banner_color = (255, 126, 202)
                board._spawn_burst(self.BIKINI_POS[0], self.BIKINI_POS[1], self.BIKINI_REST_Z + 12.0, (248, 108, 168), 16, 130.0)

    def dynamic_rails(self):
        """Expose bikini strap rails once the bikini top has draped across the playset."""
        if self.bikini_active and self.bikini_z <= self.BIKINI_REST_Z + 14.0:
            return self._bikini_strap_rails
        return ()

    def dynamic_plane_faces(self, t_sec):
        """Render animated Twin IPA cans, Sparkling Wine cork/foam spray, and falling Bikini Top."""
        faces = []

        # 1. Twin Craft IPA Tallboy Cans (wobble playfully when bumped or hacked!)
        ipa_specs = (
            (self.IPA_POS_A, (232, 112, 38), (58, 178, 86), 0.0),
            (self.IPA_POS_B, (134, 58, 196), (242, 202, 56), 1.4),
        )
        for (ix, iy), body_col, band_col, phase in ipa_specs:
            wob = math.sin(t_sec * 18.0 + phase) * self.ipa_wobble * 6.0
            faces.extend(
                make_cylinder_faces(ix + wob, iy, 0.0, self.IPA_H, self.IPA_R, 12, body_col, (206, 212, 222), label_band=(18.0, 62.0, band_col))
            )
            # Dark silver pull-tab ring on can lid
            faces.extend(make_box_faces(ix + wob + 4.0, iy - 6.0, self.IPA_H + 1.5, 12.0, 18.0, 2.0, (48, 52, 60), top_color=(148, 154, 164)))

        # 2. Sparkling Wine Cork & Champagne Foam Plume
        bx, by = self.BUBBLY_POS
        if self.cork_timer <= 0.0 and self.cork_flight <= 0.0:
            faces.extend(make_cylinder_faces(bx, by, self.BUBBLY_H, self.BUBBLY_H + 14.0, 13.0, 8, (194, 158, 96), (222, 188, 124)))
        else:
            if self.cork_flight > 0.0:
                p = 1.0 - self.cork_flight
                cx_k = bx - p * 195.0
                cy_k = by + p * 110.0
                cz_k = self.BUBBLY_H + math.sin(p * math.pi) * 260.0 + (1.0 - p) * 14.0
                faces.extend(make_box_faces(cx_k, cy_k, cz_k, 16.0, 16.0, 22.0, (196, 158, 96), yaw=p * 11.0, top_color=(228, 194, 128)))
            if self.cork_timer > 0.0:
                strength = min(1.0, self.cork_timer / 1.8)
                for b_i in range(9):
                    bt = (t_sec * 2.2 + b_i * 0.13) % 1.0
                    ang = b_i * 2.3 + t_sec * 4.5
                    rad = 6.0 + bt * 34.0 * strength
                    pz = self.BUBBLY_H + 4.0 + bt * 125.0 * strength
                    b_sz = max(6.0, (14.0 - bt * 8.0) * strength)
                    b_col = (255, 246, 206) if b_i % 2 == 0 else (246, 222, 138)
                    faces.extend(make_box_faces(bx + math.cos(ang) * rad, by + math.sin(ang) * rad, pz, b_sz, b_sz, b_sz, b_col, yaw=ang))

        # 3. Nice Falling / Draped 3D Bikini Top!
        if self.bikini_active:
            bx0, by0 = self.BIKINI_POS
            falling = self.bikini_z > self.BIKINI_REST_Z + 2.0
            sway_x = math.sin(t_sec * 4.6) * (36.0 if falling else 0.0)
            sway_y = math.cos(t_sec * 3.4) * (18.0 if falling else 0.0)
            tilt_z = math.sin(t_sec * 5.2) * (10.0 if falling else 0.0)
            cx = bx0 + sway_x
            cy = by0 + sway_y
            cz = self.bikini_z

            palettes = (
                ((244, 72, 132), (196, 42, 98), (252, 238, 246)),    # Coral Hot Pink + Cream Dots
                ((38, 198, 232), (22, 142, 178), (255, 224, 78)),     # Malibu Cyan + Sunburst Yellow
                ((246, 174, 52), (194, 124, 28), (242, 68, 126)),     # Golden Sun + Coral Trim
            )
            main_c, shade_c, accent_c = palettes[self.bikini_style % len(palettes)]

            # Projected ground shadow hint while parachuting down
            if falling:
                faces.append(([(cx - 64.0, cy - 34.0, 2.5), (cx + 64.0, cy - 34.0, 2.5), (cx + 64.0, cy + 34.0, 2.5), (cx - 64.0, cy + 34.0, 2.5)], (36, 26, 30), False))

            # Center knot & strap bridge
            faces.extend(make_box_faces(cx, cy + 8.0, cz + 4.0, 28.0, 14.0, 10.0, accent_c, top_color=main_c))
            # Left & Right Sculpted Padded Triangle Cups (4 shaded facet quads each!)
            for side in (-1.0, 1.0):
                cup_cx = cx + side * 52.0
                cup_cy = cy + 6.0
                z_rim = cz + side * tilt_z * 0.45
                apex = (cup_cx, cup_cy - 6.0, z_rim + 20.0)
                p_in = (cup_cx - side * 38.0, cup_cy + 28.0, z_rim + 2.0)
                p_out = (cup_cx + side * 42.0, cup_cy + 26.0, z_rim - 2.0)
                p_top = (cup_cx + side * 4.0, cup_cy - 44.0, z_rim + 8.0)
                faces.append(([p_in, p_out, apex], main_c, True))
                faces.append(([p_out, p_top, apex], shade_c, True))
                faces.append(([p_top, p_in, apex], main_c, True))
                # Playful polka-dot / star accent patch near cup peak
                faces.extend(make_box_faces(cup_cx + side * 6.0, cup_cy + 4.0, z_rim + 15.0, 14.0, 14.0, 5.0, accent_c, yaw=side * 0.25))
                # Halter neck tie strap sweeping forward toward top bar & side back tie!
                faces.extend(make_box_faces(cup_cx + side * 24.0, cup_cy - 84.0, z_rim + 2.0, 10.0, 96.0, 4.0, shade_c, yaw=-side * 0.44, top_color=main_c))
                faces.extend(make_box_faces(cup_cx + side * 78.0, cup_cy + 24.0, z_rim - 4.0, 72.0, 9.0, 4.0, shade_c, yaw=side * 0.22, top_color=accent_c))

        return faces

    def ramp_height_at_y(self, y):
        if y >= self.RAMP_SPINE_Y:
            t = max(0.0, min(1.0, (self.RAMP_Y1 - y) / (self.RAMP_Y1 - self.RAMP_SPINE_Y)))
            return self.RAMP_FRONT_Z + (self.RAMP_PEAK_Z - self.RAMP_FRONT_Z) * t
        t = max(0.0, min(1.0, (y - self.RAMP_Y0) / (self.RAMP_SPINE_Y - self.RAMP_Y0)))
        return self.RAMP_BACK_Z + (self.RAMP_PEAK_Z - self.RAMP_BACK_Z) * t

    def surface_info(self, x, y, z):
        """Return (ground_z, nx, ny, nz, surface_tag) beneath (x, y, z)."""
        # 1. Red-cap spray can top
        rcx, rcy = self.CANISTER_POS
        if math.hypot(x - rcx, y - rcy) <= self.CANISTER_LID_R + 6.0 and z >= self.CANISTER_H - 18.0:
            return self.CANISTER_H, 0.0, 0.0, 1.0, "canister"

        # 1b. Fallen Bikini Top bouncy cups on playset
        if self.bikini_active and self.bikini_z <= self.BIKINI_REST_Z + 18.0:
            bx, by = self.BIKINI_POS
            for side in (-1.0, 1.0):
                if math.hypot(x - (bx + side * 52.0), y - (by + 4.0)) <= 42.0 and z >= self.bikini_z - 4.0:
                    return self.bikini_z + 18.0, 0.0, 0.0, 1.0, "bikini_cup"

        # 1c. Sparkling wine gold foil crown & Keith's cap top & Twin IPA lids
        bx_w, by_w = self.BUBBLY_POS
        if math.hypot(x - bx_w, y - by_w) <= self.BUBBLY_R and z >= self.BUBBLY_H - 18.0:
            return self.BUBBLY_H, 0.0, 0.0, 1.0, "tape"
        for ix, iy in (self.IPA_POS_A, self.IPA_POS_B):
            if math.hypot(x - ix, y - iy) <= self.IPA_R + 4.0 and z >= self.IPA_H - 16.0:
                return self.IPA_H, 0.0, 0.0, 1.0, "tape"
        kx, ky = self.KEITH_POS
        if math.hypot(x - kx, y - ky) <= self.KEITH_R and z >= self.KEITH_H - 16.0:
            return self.KEITH_H, 0.0, 0.0, 1.0, "tape"

        # 2. Blue plastic hardware organizer ramp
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

        # 3. Duct tape roll top kicker
        tcx, tcy = self.TAPE_POS
        if math.hypot(x - tcx, y - tcy) <= self.TAPE_R - 2.0 and z >= self.TAPE_H - 16.0:
            return self.TAPE_H, 0.0, 0.0, 1.0, "tape"

        # 4. Sticky black rubber bar spill mat
        if self.MAT_X0 <= x <= self.MAT_X1 and self.MAT_Y0 <= y <= self.MAT_Y1 and z <= 18.0:
            return 8.0, 0.0, 0.0, 1.0, "sticky_mat"

        # 5. Beer flat interior vs plywood workbench
        if abs(x) <= self.TRAY_HALF_W and abs(y) <= self.TRAY_HALF_H:
            if -188.0 <= x <= 205.0 and -372.0 <= y <= -24.0:
                return 1.0, 0.0, 0.0, 1.0, "paper"
            return 0.6, 0.0, 0.0, 1.0, "cardboard"

        if abs(x) <= self.OTT_HALF_W and abs(y) <= self.OTT_HALF_H:
            return self.OTT_Z, 0.0, 0.0, 1.0, "ottoman"

        return self.FLOOR_Z, 0.0, 0.0, 1.0, "hardwood"

    def resolve_horizontal_colliders(self, board):
        """Handle collisions with bar bottles, IPA cans, bikini drop, PVC elbow, and tray walls."""
        events = []

        # 1. Spray can cylinder wall
        rcx, rcy = self.CANISTER_POS
        if board.z < self.CANISTER_H - 12.0:
            dx, dy = board.x - rcx, board.y - rcy
            dist = math.hypot(dx, dy)
            min_d = self.CANISTER_R + 18.0
            if 0.001 < dist < min_d:
                nx, ny = dx / dist, dy / dist
                board.x = rcx + nx * min_d
                board.y = rcy + ny * min_d
                vn = board.vx * nx + board.vy * ny
                if vn < 0.0:
                    if vn < -105.0:
                        events.append("canister_hit")
                    board.vx -= 1.35 * vn * nx
                    board.vy -= 1.35 * vn * ny

        # 1b. Sparkling Wine Bottle & Champagne Cork Spray Jet
        wx_b, wy_b = self.BUBBLY_POS
        d_bub = math.hypot(board.x - wx_b, board.y - wy_b)
        if self.cork_timer > 0.0 and d_bub < 66.0 and board.z >= self.BUBBLY_H - 12.0 and board.vz < 320.0:
            board.vz = max(board.vz, 355.0)
            board.airborne = True
            events.append("champagne_boost")
        if board.z < self.BUBBLY_H - 10.0:
            min_d = self.BUBBLY_R + 16.0
            if 0.001 < d_bub < min_d:
                nx, ny = (board.x - wx_b) / d_bub, (board.y - wy_b) / d_bub
                board.x = wx_b + nx * min_d
                board.y = wy_b + ny * min_d
                vn = board.vx * nx + board.vy * ny
                if vn < 0.0:
                    board.vx -= 1.4 * vn * nx
                    board.vy -= 1.4 * vn * ny
                    if self.cork_timer <= 0.0:
                        self.pop_sparkling_wine()
                        events.append("cork_pop")
                    elif abs(vn) > 75.0:
                        events.append("keiths_clink")
        elif d_bub < 52.0 and board.z >= self.BUBBLY_H - 8.0 and self.cork_timer <= 0.0:
            self.pop_sparkling_wine()
            board.vz = max(board.vz, 280.0)
            events.append("cork_pop")

        # 1c. Two Craft IPA Tallboys (wobble bump + hop foam!)
        for ix, iy in (self.IPA_POS_A, self.IPA_POS_B):
            if board.z < self.IPA_H - 10.0:
                dx, dy = board.x - ix, board.y - iy
                dist = math.hypot(dx, dy)
                min_d = self.IPA_R + 16.0
                if 0.001 < dist < min_d:
                    nx, ny = dx / dist, dy / dist
                    board.x = ix + nx * min_d
                    board.y = iy + ny * min_d
                    vn = board.vx * nx + board.vy * ny
                    if vn < 0.0:
                        board.vx -= 1.45 * vn * nx
                        board.vy -= 1.45 * vn * ny
                        if abs(vn) > 65.0:
                            self.ipa_wobble = 1.0
                            board.vz = max(board.vz, 130.0)
                            events.append("ipa_bump")

        # 1d. Keith's-Style Amber Bottle & Popped Gold Crown Cap Spinner
        kx, ky = self.KEITH_POS
        d_kei = math.hypot(board.x - kx, board.y - ky)
        if board.z < self.KEITH_H - 10.0:
            min_d = self.KEITH_R + 16.0
            if 0.001 < d_kei < min_d:
                nx, ny = (board.x - kx) / d_kei, (board.y - ky) / d_kei
                board.x = kx + nx * min_d
                board.y = ky + ny * min_d
                vn = board.vx * nx + board.vy * ny
                if vn < 0.0:
                    board.vx -= 1.4 * vn * nx
                    board.vy -= 1.4 * vn * ny
                    if abs(vn) > 70.0:
                        events.append("keiths_clink")
        elif d_kei < 52.0 and board.airborne and not board.hanger_gap_awarded:
            board.hanger_gap_awarded = True
            events.append("keiths_air")

        cx_p, cy_p = self.CAP_POS
        if self._cap_cooldown <= 0.0 and board.z <= 12.0 and math.hypot(board.x - cx_p, board.y - cy_p) <= 28.0:
            self._cap_cooldown = 2.2
            board.vz = max(board.vz, 175.0)
            board.airborne = True
            board.v_yaw_off = 12.0
            events.append("bottle_cap")

        # 1e. Fallen Bikini Top Twin Peaks flyover gap
        if self.bikini_active and self.bikini_z <= self.BIKINI_REST_Z + 18.0:
            bx, by = self.BIKINI_POS
            if math.hypot(board.x - bx, board.y - by) < 56.0 and board.airborne and board.z > self.bikini_z + 28.0:
                if not board.hanger_gap_awarded:
                    board.hanger_gap_awarded = True
                    events.append("bikini_gap")

        # 2. Duct-tape roll bumper / transfer launch
        tcx, tcy = self.TAPE_POS
        if board.z < self.TAPE_H - 10.0:
            dx, dy = board.x - tcx, board.y - tcy
            dist = math.hypot(dx, dy)
            min_d = self.TAPE_R + 16.0
            if 0.001 < dist < min_d:
                nx, ny = dx / dist, dy / dist
                board.x = tcx + nx * min_d
                board.y = tcy + ny * min_d
                vn = board.vx * nx + board.vy * ny
                if vn < 0.0:
                    board.vx -= 1.45 * vn * nx
                    board.vy -= 1.45 * vn * ny
                    if abs(vn) > 70.0:
                        board.vz = max(board.vz, 138.0)
                        events.append("tape_pop")

        # 3. PVC elbow & shop rag gap / bump
        px, py = self.PVC_POS
        if math.hypot(board.x - px, board.y - py) < 82.0:
            if board.z > 48.0:
                if not board.plane_gap_awarded:
                    board.plane_gap_awarded = True
                    events.append("pvc_pullover")
            elif board.z < 26.0 and not board.grinding:
                dx, dy = board.x - px, board.y - py
                dist = math.hypot(dx, dy)
                if dist > 0.001:
                    nx, ny = dx / dist, dy / dist
                    board.x += nx * 10.0
                    board.y += ny * 10.0
                    vn = board.vx * nx + board.vy * ny
                    if vn < 0.0:
                        board.vx -= 1.45 * vn * nx
                        board.vy -= 1.45 * vn * ny
                    events.append("wall_tap")

        # 4. Beer flat walls (leave bottom-left wrench corner gap exit open!)
        tw, th = self.TRAY_HALF_W - 14.0, self.TRAY_HALF_H - 14.0
        in_tray_xy = abs(board.x) < self.TRAY_HALF_W + 10.0 and abs(board.y) < self.TRAY_HALF_H + 10.0
        in_wrench_corner = board.x < -145.0 and board.y > 305.0
        if board.z < self.WALL_H - 12.0 and in_tray_xy:
            if board.x < -tw and not in_wrench_corner:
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
            elif board.y > th and not in_wrench_corner:
                board.y = th
                if board.vy > 0.0:
                    board.vy = -board.vy * 0.62
                    events.append("wall_tap")

        # 5. Workbench edge cushion bounce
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
