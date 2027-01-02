"""Endless Downhill Mode ('Booze Boulevard'): procedural infinite obstacle gauntlet."""

import json
import math
import os
import random

from park_snaking_hangers import (
    GrindRail,
    build_sculpted_bikini_faces,
    make_box_faces,
    make_cylinder_faces,
    make_sphere_faces,
)

from ui_helpers import IS_ANDROID, IS_WEB

SLOPE_GRADE = 0.21
LANE_X = (-118.0, 0.0, 118.0)


def _clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def _endless_save_path(base_dir):
    if IS_WEB:
        return None
    if IS_ANDROID:
        d = os.environ.get("ANDROID_PRIVATE", base_dir)
    else:
        d = os.path.join(os.path.expanduser("~"), ".config", "plastic_board_got_fingered")
    return os.path.join(d, "endless_highscores.json")


def load_endless_best(base_dir):
    path = _endless_save_path(base_dir)
    if not path:
        return {"best_score": 0, "best_dist_m": 0}
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {
            "best_score": int(data.get("best_score", 0)),
            "best_dist_m": int(data.get("best_dist_m", 0)),
        }
    except Exception:
        return {"best_score": 0, "best_dist_m": 0}


def save_endless_best(base_dir, score, dist_m):
    cur = load_endless_best(base_dir)
    best_s = max(cur["best_score"], int(score))
    best_d = max(cur["best_dist_m"], int(dist_m))
    payload = {"best_score": best_s, "best_dist_m": best_d}
    path = _endless_save_path(base_dir)
    if not path:
        return payload
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        os.replace(tmp, path)
    except Exception:
        pass
    return payload


class EndlessDownhillPark:
    """Sloped neon boulevard geometry + obstacle visualizer for Endless Downhill mode."""

    LEVEL_ID = "endless_downhill"
    TITLE = "Endless: Booze Blvd"
    SHORT_NAME = "ENDLESS BLVD"
    BACKDROP_COLORS = ((24, 12, 42), (98, 28, 72))
    SPAWN_POSE = (0.0, -115.0, -(45.0 * SLOPE_GRADE) + 2.0, math.pi * 0.5)
    OBJECTIVES_SPEC = []
    SHADOW_IN_SORT = True
    IS_DOWNHILL = True

    def __init__(self):
        self.name = self.LEVEL_ID
        self.title = self.TITLE
        self.subtitle = "Infinite Downhill Obstacle Gauntlet"
        self.prop_spin_boost = 0.0
        self.plane_wobble = 0.0
        self.bounds = (-182.0, 182.0, -240.0, 140.0)
        self.start_pos = (0.0, -115.0, self.slope_z(0.0, -115.0) + 2.0, math.pi * 0.5)
        self.start_yaw = math.pi * 0.5

        self.grind_rails = []
        self.static_labels = ()
        self.snake_gates = ()
        self.objectives = {}
        self.active_obstacles = []
        self.scroll_phase = 0.0

    @staticmethod
    def slope_z(_x, y):
        return -(y + 160.0) * SLOPE_GRADE

    def surface_info(self, x, y, z):
        gz = self.slope_z(x, y)
        nx, ny, nz = 0.0, 0.205, 0.978
        tag = "indoor_wood"

        # Check dynamic endless kickers so board smoothly climbs & launches off lip!
        for obs in self.active_obstacles:
            if obs["kind"] != "kicker":
                continue
            hw, hl = obs["hw"], obs["hl"]
            if abs(x - obs["x"]) <= hw and (obs["y"] - hl) <= y <= (obs["y"] + hl):
                t = (y - (obs["y"] - hl)) / max(1.0, 2.0 * hl)
                kz = gz + t * obs["h"]
                if kz > gz and z >= kz - 16.0:
                    gz = kz
                    ny = -0.14
                    nz = 0.99
                    tag = "plastic"
        return gz, nx, ny, nz, tag

    def dynamic_rails(self):
        rails = []
        for obs in self.active_obstacles:
            if obs["kind"] == "rail" and obs.get("rail_obj") is not None:
                rails.append(obs["rail_obj"])
        return rails

    def resolve_horizontal_colliders(self, board):
        events = []
        bx0, bx1, by0, by1 = self.bounds
        if board.x < bx0:
            board.x = bx0
            if board.vx < -40.0:
                board.vx = -board.vx * 0.45
                events.append("wall_tap")
        elif board.x > bx1:
            board.x = bx1
            if board.vx > 40.0:
                board.vx = -board.vx * 0.45
                events.append("wall_tap")
        if board.y < by0:
            board.y = by0
            board.vy = max(140.0, board.vy)
        elif board.y > by1:
            board.y = by1
        return events

    def build_static_geometry(self):
        """Sloped boardwalk/neon highway chute enclosing full horizon."""
        base = []
        decals = []
        props = []
        y0, y1 = -440.0, 840.0
        z0, z1 = self.slope_z(0.0, y0), self.slope_z(0.0, y1)

        # Split chute into 4 quads for crisp near-clip & shading along slope
        segs = 5
        for i in range(segs):
            ya = y0 + (y1 - y0) * (i / segs)
            yb = y0 + (y1 - y0) * ((i + 1) / segs)
            za = self.slope_z(0.0, ya)
            zb = self.slope_z(0.0, yb)
            col_main = (46, 40, 62) if i % 2 == 0 else (52, 44, 68)
            base.append(([(-204.0, ya, za), (204.0, ya, za), (204.0, yb, zb), (-204.0, yb, zb)], col_main, True))
            # Outer sand / midnight gutter margins
            base.append(([(-420.0, ya, za - 10.0), (-204.0, ya, za - 10.0), (-204.0, yb, zb - 10.0), (-420.0, yb, zb - 10.0)], (22, 16, 34), True))
            base.append(([(204.0, ya, za - 10.0), (420.0, ya, za - 10.0), (420.0, yb, zb - 10.0), (204.0, yb, zb - 10.0)], (22, 16, 34), True))
            # Neon cyan/magenta side curbrails
            for sx, rcol in ((-198.0, (255, 62, 168)), (198.0, (68, 234, 255))):
                x_l, x_r = sx - 8.0, sx + 8.0
                props.append(([(x_l, ya, za + 14.0), (x_r, ya, za + 14.0), (x_r, yb, zb + 14.0), (x_l, yb, zb + 14.0)], rcol, "gloss"))
                props.append(([(x_l, ya, za), (x_r, ya, za), (x_r, ya, za + 14.0), (x_l, ya, za + 14.0)], (28, 24, 42), True))
                in_x = x_r if sx < 0 else x_l
                props.append(([(in_x, ya, za), (in_x, yb, zb), (in_x, yb, zb + 14.0), (in_x, ya, za + 14.0)], (76, 48, 98), True))

        return {
            "base": base,
            "mid_lines": [],
            "decals": decals,
            "decal_lines": [],
            "props": props,
            "lid_decals": [],
            "glass": [],
            "raised_lines": [],
        }

    def dynamic_plane_faces(self, t_sec):
        """Render scrolling downhill lane stripes and active procedural obstacles."""
        faces = []
        # 1. Scrolling speed-sense neon lane chevrons along highway
        stripe_step = 110.0
        off = self.scroll_phase % stripe_step
        for yi in range(-3, 9):
            ys = yi * stripe_step - off
            ye = ys + 48.0
            if ye < -320.0 or ys > 800.0:
                continue
            za = self.slope_z(0.0, ys) + 1.2
            zb = self.slope_z(0.0, ye) + 1.2
            for lx in (-64.0, 64.0):
                faces.append(([(lx - 3.0, ys, za), (lx + 3.0, ys, za), (lx + 3.0, ye, zb), (lx - 3.0, ye, zb)], (128, 224, 248), False))

        # 2. Active downhill obstacles & pickups (sorted roughly back-to-front via painter sort)
        for obs in self.active_obstacles:
            kind = obs["kind"]
            ox, oy = obs["x"], obs["y"]
            if oy < -300.0 or oy > 820.0:
                continue
            gz = self.slope_z(ox, oy)
            hw, hl = obs["hw"], obs["hl"]

            if kind == "kicker":
                y_lo, y_hi = oy - hl, oy + hl
                z_lo = self.slope_z(ox, y_lo)
                z_hi = self.slope_z(ox, y_hi) + obs["h"]
                z_hi_base = self.slope_z(ox, y_hi)
                x_l, x_r = ox - hw, ox + hw
                # Ramp sloped top surface (yellow/cyan beach-arcade stripes!)
                faces.append(([(x_l, y_lo, z_lo + 1.0), (x_r, y_lo, z_lo + 1.0), (x_r, y_hi, z_hi), (x_l, y_hi, z_hi)], (58, 224, 248), "gloss"))
                faces.append(([(x_l + 10.0, y_lo + 10.0, z_lo + 4.5), (x_r - 10.0, y_lo + 10.0, z_lo + 4.5), (x_r - 10.0, y_hi - 8.0, z_hi - 1.5), (x_l + 10.0, y_hi - 8.0, z_hi - 1.5)], (255, 208, 72), "gloss"))
                # Sides & back vertical wall
                faces.append(([(x_l, y_lo, z_lo), (x_l, y_hi, z_hi_base), (x_l, y_hi, z_hi)], (34, 138, 168), True))
                faces.append(([(x_r, y_lo, z_lo), (x_r, y_hi, z_hi), (x_r, y_hi, z_hi_base)], (34, 138, 168), True))
                faces.append(([(x_l, y_hi, z_hi_base), (x_r, y_hi, z_hi_base), (x_r, y_hi, z_hi), (x_l, y_hi, z_hi)], (255, 76, 162), True))

            elif kind == "barrier":
                h = obs["h"]
                faces.extend(make_box_faces(ox, oy, gz + h * 0.5, hw * 2.0, hl * 2.0, h, color=(236, 46, 132), top_color=(255, 218, 72), skip_bottom=True))
                # Front chevron warning plate facing incoming board (-Y)
                faces.append(([
                    (ox - hw + 6.0, oy - hl - 1.0, gz + 5.0),
                    (ox + hw - 6.0, oy - hl - 1.0, gz + 5.0),
                    (ox + hw - 6.0, oy - hl - 1.0, gz + h - 4.0),
                    (ox - hw + 6.0, oy - hl - 1.0, gz + h - 4.0),
                ], (255, 224, 68), False))

            elif kind == "rail":
                y_lo, y_hi = oy - hl, oy + hl
                rz_lo = self.slope_z(ox, y_lo) + obs["h"]
                rz_hi = self.slope_z(ox, y_hi) + obs["h"]
                for py in (y_lo + 14.0, y_hi - 14.0):
                    pz = self.slope_z(ox, py)
                    faces.extend(make_cylinder_faces(ox, py, pz, pz + obs["h"] - 2.0, 5.0, 6, (160, 170, 188), (220, 228, 240), shade="chrome"))
                # Glossy chrome/gold elevated rail beam
                faces.append(([(ox - 5.5, y_lo, rz_lo + 4.0), (ox + 5.5, y_lo, rz_lo + 4.0), (ox + 5.5, y_hi, rz_hi + 4.0), (ox - 5.5, y_hi, rz_hi + 4.0)], (255, 214, 88), "chrome"))
                faces.append(([(ox - 5.5, y_lo, rz_lo - 4.0), (ox - 5.5, y_lo, rz_lo + 4.0), (ox - 5.5, y_hi, rz_hi + 4.0), (ox - 5.5, y_hi, rz_hi - 4.0)], (205, 168, 62), "chrome"))
                faces.append(([(ox + 5.5, y_lo, rz_lo - 4.0), (ox + 5.5, y_hi, rz_hi - 4.0), (ox + 5.5, y_hi, rz_hi + 4.0), (ox + 5.5, y_lo, rz_lo + 4.0)], (205, 168, 62), "chrome"))

            elif kind == "oil":
                y_lo, y_hi = oy - hw, oy + hw
                pts = []
                for i in range(8):
                    a = 2.0 * math.pi * i / 8.0
                    px = ox + math.cos(a) * hw
                    py = oy + math.sin(a) * hw
                    pts.append((px, py, self.slope_z(px, py) + 1.8))
                faces.append((pts, (242, 188, 52), "gloss"))

            elif kind == "pickup":
                if obs.get("scored"):
                    continue
                bob = math.sin(t_sec * 5.2 + ox * 0.05) * 6.0
                if obs.get("subtype") == "heart":
                    faces.extend(make_sphere_faces(ox, oy, gz + 24.0 + bob, 13.0, u_segs=8, v_segs=5, color=(255, 86, 178), shade="gloss", alt_color=(255, 218, 128)))
                else:
                    # Spinning Red or Green IPA bonus can!
                    is_green = (obs["id"] % 2 == 0)
                    can_col = (48, 178, 76) if is_green else (198, 42, 56)
                    faces.extend(make_cylinder_faces(ox, oy, gz + 8.0 + bob, gz + 38.0 + bob, 10.5, 8, can_col, (228, 232, 240), label_band=(gz + 16.0 + bob, gz + 28.0 + bob, (255, 214, 88)), shade="chrome"))

            elif kind == "arch":
                p_off = 64.0
                for sx in (ox - p_off, ox + p_off):
                    pz = self.slope_z(sx, oy)
                    faces.extend(make_cylinder_faces(sx, oy, pz, pz + 88.0, 12.0, 8, (48, 28, 68), (255, 68, 168), shade="gloss"))
                # Overhead neon bar + hanging 3D sculpted bikini top in archway center!
                faces.extend(make_box_faces(ox, oy, gz + 84.0, p_off * 2.0 + 28.0, 14.0, 10.0, (255, 64, 168), top_color=(72, 238, 255), skip_bottom=False))
                faces.extend(build_sculpted_bikini_faces(ox, oy, gz + 48.0, scale=0.60, main_c=(252, 62, 162), shade_c=(196, 32, 114), trim_c=(255, 224, 96)))

        return faces


class EndlessRunManager:
    """Drives obstacle waves, treadmill physics integration, hearts, and best scores."""

    def __init__(self, park, base_dir):
        self.park = park
        self.base_dir = base_dir
        self.hearts = 3
        self.max_hearts = 3
        self.distance_m = 0.0
        self.speed_floor = 290.0
        self.turbo_timer = 0.0
        self.invuln = 0.0
        self.finished = False
        self.spawn_cd = 0.35
        self.best = load_endless_best(base_dir)
        self.best_saved = False
        self._wave_id = 0

        self.park.active_obstacles = []
        # Seed immediate visible opening obstacles so Chasing view is rich from frame 1!
        for start_y, kind, lane_x in ((240.0, "pickup", 0.0), (420.0, "kicker", -110.0), (460.0, "barrier", 105.0), (650.0, "arch", 0.0)):
            self._spawn_obstacle(kind, lane_x, start_y)

    def _spawn_obstacle(self, kind, lx, y_pos, subtype="can"):
        self._wave_id += 1
        if kind == "kicker":
            obs = {"id": self._wave_id, "kind": "kicker", "x": lx, "y": y_pos, "hw": 46.0, "hl": 58.0, "h": 40.0, "scored": False, "hit": False}
        elif kind == "barrier":
            obs = {"id": self._wave_id, "kind": "barrier", "x": lx, "y": y_pos, "hw": 56.0, "hl": 12.0, "h": 22.0, "scored": False, "hit": False}
        elif kind == "rail":
            hl = 105.0
            y_lo, y_hi = y_pos - hl, y_pos + hl
            z_lo = self.park.slope_z(lx, y_lo) + 24.0
            z_hi = self.park.slope_z(lx, y_hi) + 24.0
            rail_obj = GrindRail(f"Endless Rail {self._wave_id}", (lx, y_lo, z_lo), (lx, y_hi, z_hi), radius=14.0, material="metal")
            obs = {"id": self._wave_id, "kind": "rail", "x": lx, "y": y_pos, "hw": 16.0, "hl": hl, "h": 24.0, "rail_obj": rail_obj, "scored": False, "hit": False}
        elif kind == "oil":
            obs = {"id": self._wave_id, "kind": "oil", "x": lx, "y": y_pos, "hw": 40.0, "hl": 40.0, "h": 2.0, "scored": False, "hit": False}
        elif kind == "arch":
            obs = {"id": self._wave_id, "kind": "arch", "x": lx, "y": y_pos, "hw": 72.0, "hl": 14.0, "h": 86.0, "scored": False, "hit": False}
        else:
            obs = {"id": self._wave_id, "kind": "pickup", "x": lx, "y": y_pos, "hw": 22.0, "hl": 22.0, "h": 34.0, "subtype": subtype, "scored": False, "hit": False}
        self.park.active_obstacles.append(obs)
        return obs

    def _spawn_wave(self):
        y_spawn = 760.0
        pattern = random.choice(["split_barriers", "kicker_and_rail", "bikini_slalom", "double_cone_oil", "rail_and_pickup"])
        if pattern == "split_barriers":
            open_lane = random.choice(LANE_X)
            for lx in LANE_X:
                if abs(lx - open_lane) < 5.0:
                    self._spawn_obstacle("pickup", lx, y_spawn, subtype=("heart" if self.hearts < 3 and random.random() < 0.25 else "can"))
                else:
                    self._spawn_obstacle("barrier", lx, y_spawn)
        elif pattern == "kicker_and_rail":
            lanes = list(LANE_X)
            random.shuffle(lanes)
            self._spawn_obstacle("kicker", lanes[0], y_spawn)
            self._spawn_obstacle("rail", lanes[1], y_spawn + 40.0)
            self._spawn_obstacle("pickup", lanes[0], y_spawn + 75.0)
        elif pattern == "bikini_slalom":
            ax = random.choice((-55.0, 0.0, 55.0))
            self._spawn_obstacle("arch", ax, y_spawn)
            self._spawn_obstacle("pickup", ax, y_spawn + 35.0, subtype="can")
        elif pattern == "double_cone_oil":
            l0, l1, l2 = random.sample(LANE_X, 3)
            self._spawn_obstacle("oil", l0, y_spawn)
            self._spawn_obstacle("barrier", l1, y_spawn + 25.0)
            self._spawn_obstacle("pickup", l2, y_spawn)
        else:
            l0, l1, _ = random.sample(LANE_X, 3)
            self._spawn_obstacle("rail", l0, y_spawn)
            self._spawn_obstacle("kicker", l1, y_spawn + 15.0)

    def step(self, dt, board, audio, gamepad=None):
        if self.finished:
            return
        if self.invuln > 0.0:
            self.invuln = max(0.0, self.invuln - dt)
        if self.turbo_timer > 0.0:
            self.turbo_timer = max(0.0, self.turbo_timer - dt)

        # Ramp base speed smoothly as distance grows
        self.speed_floor = min(680.0, 290.0 + self.distance_m * 0.45 + (140.0 if self.turbo_timer > 0.0 else 0.0))

        # Keep natural forward treadmill roll speed without trapping steering
        if not board.airborne and not board.grinding:
            if board.vy < self.speed_floor * 0.86:
                board.vy += (self.speed_floor - board.vy) * min(1.0, 3.8 * dt)
            # Gentle yaw re-centering assist so Chase camera always aims down-boulevard
            dyaw = math.atan2(math.cos(board.yaw), math.sin(board.yaw))  # diff from +Y (pi/2)
            diff_mid = math.pi * 0.5 - board.yaw
            while diff_mid > math.pi:
                diff_mid -= 2.0 * math.pi
            while diff_mid < -math.pi:
                diff_mid += 2.0 * math.pi
            if abs(diff_mid) > 1.05:
                board.yaw += diff_mid * min(1.0, 4.0 * dt)

        scroll_v = max(self.speed_floor, board.vy if board.vy > 60.0 else self.speed_floor)
        self.distance_m += (scroll_v * dt) / 28.0
        self.park.scroll_phase += scroll_v * dt

        # Anchor board smoothly around y = -115 while obstacles rush toward it!
        anchor_y = -115.0
        shift_y = board.y - anchor_y
        if board.grinding and board.active_rail is not None:
            # Slide grinding rail cleanly alongside treadmill so long rail grinds feel awesome!
            dy_pull = min(scroll_v * dt, abs(shift_y)) * (1.0 if shift_y > 0 else -1.0)
            rail = board.active_rail
            rail.p1 = (rail.p1[0], rail.p1[1] - scroll_v * dt * 0.55, self.park.slope_z(rail.p1[0], rail.p1[1] - scroll_v * dt * 0.55) + 24.0)
            rail.p2 = (rail.p2[0], rail.p2[1] - scroll_v * dt * 0.55, self.park.slope_z(rail.p2[0], rail.p2[1] - scroll_v * dt * 0.55) + 24.0)
            board.y -= dy_pull * 0.25
        else:
            board.y -= shift_y * min(1.0, 6.0 * dt)
            # Re-align z height with anchor slope if grounded!
            if not board.airborne:
                board.z = max(board.z, self.park.slope_z(board.x, board.y))

        # Move active obstacles toward -Y (except currently ridden grind rail handled above)
        alive = []
        active_rail = board.active_rail if board.grinding else None
        for obs in self.park.active_obstacles:
            if obs.get("rail_obj") is active_rail and active_rail is not None:
                obs["y"] = 0.5 * (active_rail.p1[1] + active_rail.p2[1])
            else:
                obs["y"] -= scroll_v * dt
                if obs["kind"] == "rail" and obs.get("rail_obj") is not None:
                    r = obs["rail_obj"]
                    ny1 = obs["y"] - obs["hl"]
                    ny2 = obs["y"] + obs["hl"]
                    r.p1 = (obs["x"], ny1, self.park.slope_z(obs["x"], ny1) + obs["h"])
                    r.p2 = (obs["x"], ny2, self.park.slope_z(obs["x"], ny2) + obs["h"])

            if obs["y"] >= -295.0:
                alive.append(obs)
                self._check_obstacle_interaction(obs, board, audio, gamepad)
        self.park.active_obstacles = alive

        # Spawn new waves paced to scroll speed
        self.spawn_cd -= dt
        if self.spawn_cd <= 0.0:
            self._spawn_wave()
            self.spawn_cd = max(0.58, 1.35 - (self.speed_floor - 280.0) / 700.0)

        # Lose all 3 hearts -> finish run cleanly & save Endless highscores
        if self.hearts <= 0 and not self.finished:
            self.finished = True
            self._finish_record(board)

    def _finish_record(self, board):
        if not self.best_saved:
            board._bank_combo(None)
            self.best = save_endless_best(self.base_dir, board.total_score, self.distance_m)
            self.best_saved = True

    def _take_hit(self, board, audio, gamepad, label, boost_vx=0.0):
        self.hearts = max(0, self.hearts - 1)
        self.invuln = 1.45
        board.combo_score = 0
        board.combo_mult = 1
        board.combo_timer = 0.0
        board.vz = max(board.vz, 175.0)
        board.airborne = True
        board.vx += boost_vx
        board._add_trick(label, 0, (255, 86, 98))
        board._spawn_burst(board.x, board.y, board.z + 10.0, (255, 82, 112), 14, 145.0)
        audio.play_bail()
        if gamepad is not None:
            gamepad.rumble("collision", 1.0)

    def _check_obstacle_interaction(self, obs, board, audio, gamepad):
        kind = obs["kind"]
        oy = obs["y"]
        ox = obs["x"]
        clr_z = board.z - self.park.slope_z(board.x, board.y)

        if abs(oy - board.y) > (obs["hl"] + 24.0):
            return

        if kind == "kicker":
            if abs(board.x - ox) <= obs["hw"] + 8.0 and not obs["scored"] and (oy + obs["hl"] * 0.4) < board.y:
                obs["scored"] = True
                board.vz = max(board.vz, 315.0)
                board.airborne = True
                board._add_trick("BOULEVARD KICKER! +220", 220, (72, 236, 255))
                if gamepad is not None:
                    gamepad.rumble("pop", 0.9)

        elif kind == "barrier":
            if abs(board.x - ox) <= obs["hw"] + 12.0:
                if clr_z >= 14.5:
                    if not obs["scored"] and oy < board.y - 4.0:
                        obs["scored"] = True
                        board._add_trick("BARRIER GAP! +250", 250, (78, 240, 255))
                        audio.play_pop()
                        if gamepad is not None:
                            gamepad.rumble("pop", 0.7)
                elif not obs["hit"] and self.invuln <= 0.0:
                    obs["hit"] = True
                    self._take_hit(board, audio, gamepad, "BARRIER CRASH! -1 HEART")

        elif kind == "oil":
            if math.hypot(board.x - ox, board.y - oy) <= obs["hw"] + 10.0 and clr_z < 14.0:
                if not obs["scored"]:
                    obs["scored"] = True
                    self.turbo_timer = 2.4
                    board.vy = max(board.vy, 540.0)
                    board._add_trick("SUNTAN OIL TURBO! +200", 200, (255, 218, 72))
                    board._spawn_burst(board.x, board.y, board.z + 6.0, (255, 224, 96), 10, 120.0)
                    audio.play_trick()

        elif kind == "pickup":
            if not obs["scored"] and math.hypot(board.x - ox, board.y - oy) <= 38.0 and clr_z < 52.0:
                obs["scored"] = True
                if obs.get("subtype") == "heart" and self.hearts < self.max_hearts:
                    self.hearts += 1
                    board._add_trick("BIKINI HEART! +1 LIVE", 350, (255, 92, 188))
                else:
                    ipa_tag = "GREEN IPA BONUS! +300" if (obs["id"] % 2 == 0) else "RED IPA BONUS! +300"
                    board._add_trick(ipa_tag, 300, (255, 224, 96))
                board._spawn_burst(ox, oy, board.z + 18.0, (255, 224, 96), 10, 115.0)
                audio.play_cork()
                if gamepad is not None:
                    gamepad.rumble("pop", 0.8)

        elif kind == "arch":
            hit_pillar = False
            for sx in (ox - 64.0, ox + 64.0):
                if math.hypot(board.x - sx, board.y - oy) <= 22.0 and clr_z < 76.0:
                    hit_pillar = True
                    push_dir = -180.0 if board.x < sx else 180.0
                    if not obs["hit"] and self.invuln <= 0.0:
                        obs["hit"] = True
                        self._take_hit(board, audio, gamepad, "ARCH PILLAR SMACK!", boost_vx=push_dir)
                    break
            if not hit_pillar and not obs["scored"] and oy < board.y - 6.0 and abs(board.x - ox) <= 50.0:
                obs["scored"] = True
                board._add_trick("THREADED THE BIKINI! +350", 350, (255, 118, 206))
                audio.play_trick()
                if gamepad is not None:
                    gamepad.rumble("land", 0.7)
