"""Fingerboard 3D physics, trick detection, combo tracker, and hybrid touch/mouse/keyboard controller."""

import math
import random

from board_customizer import default_board_config, normalize_board_config, resolve_board_palette
from ui_helpers import clamp, vibrate_android


def _norm_angle(a):
    """Wrap angle in radians into [-pi, pi]."""
    while a > math.pi:
        a -= 2.0 * math.pi
    while a < -math.pi:
        a += 2.0 * math.pi
    return a


def _closest_point_on_segment_3d(px, py, pz, a, b):
    """Return (t, cx, cy, cz, dist_xy, dz) from point to 3D rail segment a->b."""
    abx = b[0] - a[0]
    aby = b[1] - a[1]
    abz = b[2] - a[2]
    len2 = abx * abx + aby * aby
    if len2 < 1e-5:
        return 0.0, a[0], a[1], a[2], math.hypot(px - a[0], py - a[1]), pz - a[2]
    t = ((px - a[0]) * abx + (py - a[1]) * aby) / len2
    t = max(0.0, min(1.0, t))
    cx = a[0] + abx * t
    cy = a[1] + aby * t
    cz = a[2] + abz * t
    return t, cx, cy, cz, math.hypot(px - cx, py - cy), pz - cz


class Particle:
    """Lightweight 3D world particle for sparks, wood dust, and prop gusts."""

    __slots__ = ("x", "y", "z", "vx", "vy", "vz", "color", "size", "life", "max_life")

    def __init__(self, x, y, z, vx, vy, vz, color, size=4.0, life=0.45):
        self.x = x
        self.y = y
        self.z = z
        self.vx = vx
        self.vy = vy
        self.vz = vz
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life


class Fingerboard:
    """Physics state & trick engine for the plastic fingerboard."""

    GRAVITY = 780.0
    MAX_SPEED = 490.0
    BOARD_LEN = 92.0
    BOARD_WID = 30.0

    def __init__(self, park=None):
        self.particles = []
        self.objectives = {}
        self.lefty_stance = False
        self.cheat_moon_grav = False
        self.cheat_turbo = False
        self.cheat_magnet_rails = False
        self.cheat_no_bail = False
        self.custom = default_board_config()
        self.custom_palette = resolve_board_palette(self.custom)
        self.landed_trick_queue = []
        self.bailed_flag = False
        self.reset(park)

    def set_custom_config(self, cfg):
        self.custom = normalize_board_config(cfg)
        self.custom_palette = resolve_board_palette(self.custom)

    def has_active_cheats(self):
        return bool(self.cheat_moon_grav or self.cheat_turbo or self.cheat_magnet_rails or self.cheat_no_bail)

    def eff_gravity(self):
        return self.GRAVITY * (0.48 if self.cheat_moon_grav else 1.0)

    def eff_max_speed(self):
        spd_mul = self.custom_palette.get("spd_mul", 1.0) if hasattr(self, "custom_palette") else 1.0
        return self.MAX_SPEED * spd_mul * (1.65 if self.cheat_turbo else 1.0)

    def reset(self, park=None):
        if park is not None:
            sx, sy, sz, syaw = park.SPAWN_POSE
            self.objectives = {key: False for key, _ in park.OBJECTIVES_SPEC}
        else:
            sx, sy, sz, syaw = (-135.0, 285.0, 1.0, -math.pi * 0.48)
            self.objectives = {
                "hangar_gap": False,
                "red_lid": False,
                "flame_rail": False,
                "ramp_air": False,
                "hanger_snake": False,
            }
        self.x = sx
        self.y = sy
        self.z = sz
        self.vx = 0.0
        self.vy = 0.0
        self.vz = 0.0

        self.yaw = syaw
        self.visual_yaw_off = 0.0
        self.pitch = 0.0
        self.roll = 0.0
        self.v_yaw_off = 0.0
        self.v_pitch = 0.0
        self.v_roll = 0.0

        self.airborne = False
        self.grinding = False
        self.active_rail = None
        self.rail_t = 0.0
        self.rail_dir = 1.0
        self.manual_kind = None
        self.surface_tag = "cardboard"
        self.last_slat_idx = -1
        self.lefty_stance = False

        self.pop_charge = 0.0
        self.charging_pop = False
        self.bail_timer = 0.0
        self.grind_cooldown = 0.0
        self.air_peak_z = 0.0
        self.air_start_z = 0.0

        self.plane_gap_awarded = False
        self.hanger_gap_awarded = False

        self.flip_count = 0
        self.heelflip_count = 0
        self.shuv_accum = 0.0
        self.last_flip_sign = 0

        self.total_score = 0
        self.best_combo = 0
        self.combo_score = 0
        self.combo_mult = 1
        self.combo_tricks = []
        self.combo_grace = 0.0
        self.banner_text = ""
        self.banner_timer = 0.0
        self.banner_color = (255, 224, 96)

        self.finger_targets = []
        self.landed_trick_queue = []
        self.bailed_flag = False
        self.revert_cd = 0.0

    def toggle_lefty(self):
        self.lefty_stance = not self.lefty_stance
        self.banner_text = "EVEN LEFTIER! (1.5x)" if self.lefty_stance else "REGULAR STANCE"
        self.banner_timer = 1.15
        self.banner_color = (255, 200, 72) if self.lefty_stance else (200, 220, 240)
        return self.lefty_stance

    def _add_trick(self, label, pts, color=(255, 224, 96)):
        if self.bail_timer > 0.0:
            return
        if self.lefty_stance:
            pts = int(pts * 1.5)
            label = f"Lefty {label}"
        if self.cheat_no_bail:
            pts = int(pts * 3.0)
        if not self.combo_tricks or self.combo_tricks[-1] != label:
            self.combo_tricks.append(label)
            self.combo_mult = min(12, self.combo_mult + 1 if len(self.combo_tricks) > 1 else 1)
        self.combo_score += int(pts)
        self.combo_grace = 1.25
        self.banner_text = f"{label}  +{int(pts)} x{self.combo_mult}"
        self.banner_timer = 1.55
        self.banner_color = color

    def _bank_combo(self, audio):
        if self.combo_score <= 0:
            return
        earned = self.combo_score * self.combo_mult
        self.total_score += earned
        if earned > self.best_combo:
            self.best_combo = earned
        if self.combo_tricks:
            self.landed_trick_queue.extend(self.combo_tricks)
        if self.combo_mult >= 2 or earned >= 400:
            if audio is not None:
                audio.play_trick()
            self.banner_text = f"LANDED! +{earned} PTS"
            self.banner_timer = 1.6
            self.banner_color = (110, 255, 165)
        self.combo_score = 0
        self.combo_mult = 1
        self.combo_tricks.clear()
        self.combo_grace = 0.0

    def _trigger_bail(self, audio):
        if self.bail_timer > 0.0:
            return
        self.bailed_flag = True
        self.bail_timer = 0.72
        self.grinding = False
        self.active_rail = None
        self.manual_kind = None
        self.combo_score = 0
        self.combo_mult = 1
        self.combo_tricks.clear()
        self.combo_grace = 0.0
        self.vx *= 0.32
        self.vy *= 0.32
        self.vz = max(self.vz, 130.0)
        self.v_roll = random.choice([-16.0, 16.0])
        self.v_yaw_off = random.choice([-11.0, 11.0])
        self.banner_text = "BAIL! SKETCHY LANDING"
        self.banner_timer = 1.3
        self.banner_color = (255, 92, 92)
        audio.play_bail()
        vibrate_android(45)
        self._spawn_burst(self.x, self.y, self.z + 6.0, (240, 120, 90), 12, 130.0)

    def _spawn_burst(self, x, y, z, color, count=8, speed=90.0):
        for _ in range(count):
            ang = random.uniform(0.0, math.pi * 2.0)
            spd = random.uniform(speed * 0.35, speed)
            self.particles.append(
                Particle(
                    x,
                    y,
                    z,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    random.uniform(35.0, 120.0),
                    color,
                    size=random.uniform(3.0, 5.5),
                    life=random.uniform(0.25, 0.55),
                )
            )

    def pop_ollie(self, power=1.0, audio=None, nollie=False):
        """Pop the board into the air from ground, manual, or grind."""
        if self.bail_timer > 0.0:
            return False
        if self.airborne and not self.grinding:
            return False

        was_grinding = self.grinding
        self.grinding = False
        self.active_rail = None
        self.grind_cooldown = 0.18 if was_grinding else 0.05

        self.airborne = True
        self.air_start_z = self.z
        self.air_peak_z = self.z
        self.plane_gap_awarded = False
        self.hanger_gap_awarded = False

        boost = clamp(power, 0.65, 1.35)
        ollie_mul = self.custom_palette.get("ollie_mul", 1.0) if hasattr(self, "custom_palette") else 1.0
        # Preserve upward ramp velocity if popping off a slope!
        self.vz = max(self.vz, 0.0) * 0.35 + 325.0 * boost * ollie_mul
        # Slight forward pop impulse along travel direction
        self.vx += math.cos(self.yaw) * 42.0 * boost
        self.vy += math.sin(self.yaw) * 42.0 * boost

        self.v_pitch = -4.2 if nollie else 4.8
        self.pitch = -0.35 if nollie else 0.38
        self.flip_count = 0
        self.heelflip_count = 0
        self.shuv_accum = 0.0

        trick_name = "Nollie" if nollie else ("Charged Ollie" if boost > 1.15 else "Ollie")
        if was_grinding:
            trick_name = "Pop Out"
        self._add_trick(trick_name, 100 if boost <= 1.15 else 150)

        if audio:
            audio.play_pop()
        vibrate_android(18)
        self._spawn_burst(self.x, self.y, self.z + 2.0, (235, 225, 200), 6, 75.0)
        return True

    def trigger_flip(self, direction=1):
        """Spin Kickflip (+1) or Heelflip (-1) while airborne."""
        if not self.airborne or self.bail_timer > 0.0:
            return
        self.v_roll = direction * 15.8
        self.last_flip_sign = direction
        if direction > 0:
            self._add_trick("Kickflip", 180, (120, 220, 255))
        else:
            self._add_trick("Heelflip", 190, (145, 255, 210))

    def trigger_shuvit(self, direction=1):
        """Spin Pop Shuvit / 360 Shuvit around vertical axis while airborne."""
        if not self.airborne or self.bail_timer > 0.0:
            return
        self.v_yaw_off = direction * 12.2
        self._add_trick("Pop Shuvit", 170, (255, 195, 105))

    def trigger_revert(self, audio=None):
        """Execute a grounded 180-degree Revert to chain landings into Manuals."""
        if self.airborne or self.grinding or self.bail_timer > 0.0:
            return False
        if getattr(self, "revert_cd", 0.0) > 0.0:
            return False
        speed = math.hypot(self.vx, self.vy)
        if speed < 65.0:
            return False
        self.revert_cd = 0.45
        self.visual_yaw_off = _norm_angle(self.visual_yaw_off + math.pi)
        self.v_yaw_off = -9.5
        self._add_trick("Revert", 145, (128, 248, 255))
        self.combo_grace = max(self.combo_grace, 1.15)
        self._spawn_burst(self.x, self.y, self.z + 2.0, (220, 238, 255), 8, 95.0)
        if audio is not None and hasattr(audio, "play_revert"):
            audio.play_revert()
        return True

    def trigger_darkslide(self, audio=None):
        """Flip upside-down onto grip tape while grinding or mid-air to lock a Darkslide."""
        if self.bail_timer > 0.0:
            return False
        if not self.grinding and not self.airborne:
            return False
        self.roll = math.pi if abs(abs(_norm_angle(self.roll)) - math.pi) > 0.5 else 0.0
        self.v_roll = 0.0
        if self.grinding and self.active_rail is not None:
            is_dark = abs(abs(_norm_angle(self.roll)) - math.pi) < 0.6
            if is_dark:
                self._add_trick(f"{self.active_rail.name} Darkslide!", 360, (255, 118, 224))
                self._spawn_burst(self.x, self.y, self.z, (255, 128, 232), 10, 95.0)
                if audio:
                    audio.play_grind() if hasattr(audio, "play_grind") else audio.play_trick()
            return True
        self._add_trick("Darkslide Prep!", 90, (224, 158, 255))
        return True

    def apply_steering_input(self, dt, push_axis, steer_axis, world_drag_vec=None, hold_manual=False):
        """Apply intuitive ground carving, pushing, and air control."""
        if self.bail_timer > 0.0:
            return

        speed = math.hypot(self.vx, self.vy)

        if not self.airborne and not self.grinding:
            turbo_m = 1.55 if self.cheat_turbo else 1.0
            if world_drag_vec is not None and (abs(world_drag_vec[0]) > 0.01 or abs(world_drag_vec[1]) > 0.01):
                wx, wy = world_drag_vec
                wlen = math.hypot(wx, wy)
                target_yaw = math.atan2(wy, wx)
                diff = _norm_angle(target_yaw - self.yaw)
                # Responsive carve toward finger drag direction
                self.yaw = _norm_angle(self.yaw + clamp(diff, -5.5 * dt, 5.5 * dt))
                accel = min(680.0 * turbo_m, wlen * 22.0 * turbo_m)
                self.vx += math.cos(self.yaw) * accel * dt
                self.vy += math.sin(self.yaw) * accel * dt
            else:
                # Keyboard / directional push & carve
                turn_rate = 3.4 if speed > 35.0 else 4.2
                self.yaw = _norm_angle(self.yaw + steer_axis * turn_rate * dt)
                if abs(push_axis) > 0.01:
                    fx, fy = math.cos(self.yaw), math.sin(self.yaw)
                    self.vx += fx * push_axis * 540.0 * turbo_m * dt
                    self.vy += fy * push_axis * 540.0 * turbo_m * dt
                elif speed > 10.0:
                    # Slight auto-align velocity with carved wheels (skate grip!)
                    fwd_x, fwd_y = math.cos(self.yaw), math.sin(self.yaw)
                    dot = self.vx * fwd_x + self.vy * fwd_y
                    lat_x = self.vx - fwd_x * dot
                    lat_y = self.vy - fwd_y * dot
                    grip = math.exp(-7.5 * dt)
                    self.vx = fwd_x * dot + lat_x * grip
                    self.vy = fwd_y * dot + lat_y * grip

            # Manual balance
            if hold_manual and speed > 45.0:
                if self.manual_kind is None:
                    self.manual_kind = "Manual"
                    self._add_trick("Manual", 120, (255, 210, 130))
                self.combo_score += int(55.0 * dt)
                self.combo_grace = 0.8
                self.pitch = clamp(self.pitch + (0.28 - self.pitch) * 8.0 * dt, -0.4, 0.4)
            else:
                self.manual_kind = None

        elif self.airborne:
            # Slight air steering & gentle spin control
            self.yaw = _norm_angle(self.yaw + steer_axis * 1.9 * dt)
            if world_drag_vec is not None and (abs(world_drag_vec[0]) > 0.01 or abs(world_drag_vec[1]) > 0.01):
                self.vx += world_drag_vec[0] * 3.5 * dt
                self.vy += world_drag_vec[1] * 3.5 * dt

    def update(self, dt, park, audio):
        """Advance 3D physics, rail grinds, ramp launches, gaps, and particles."""
        dt = min(dt, 0.04)
        self.grind_cooldown = max(0.0, self.grind_cooldown - dt)
        self.revert_cd = max(0.0, getattr(self, "revert_cd", 0.0) - dt)
        if not self.airborne and not self.grinding and self.bail_timer <= 0.0 and abs(self.visual_yaw_off) > 0.01:
            step_ang = self.v_yaw_off * dt
            if abs(self.visual_yaw_off) <= abs(step_ang) + 0.05:
                self.visual_yaw_off = 0.0
                self.v_yaw_off = 0.0
            else:
                self.visual_yaw_off = _norm_angle(self.visual_yaw_off + step_ang)
                self.visual_yaw_off *= math.exp(-5.0 * dt)

        # Update particles
        alive_particles = []
        for p in self.particles:
            p.life -= dt
            if p.life > 0.0:
                p.x += p.vx * dt
                p.y += p.vy * dt
                p.z += p.vz * dt
                p.vz -= self.GRAVITY * 0.65 * dt
                alive_particles.append(p)
        self.particles = alive_particles

        if self.banner_timer > 0.0:
            self.banner_timer = max(0.0, self.banner_timer - dt)

        if self.bail_timer > 0.0:
            self.bail_timer = max(0.0, self.bail_timer - dt)
            self.roll += self.v_roll * dt
            self.visual_yaw_off += self.v_yaw_off * dt
            if self.bail_timer <= 0.0:
                self.roll = 0.0
                self.v_roll = 0.0
                self.visual_yaw_off = 0.0
                self.v_yaw_off = 0.0
                self.pitch = 0.0

        # Combo banking grace when rolling on ground
        if not self.airborne and not self.grinding and self.manual_kind is None and self.combo_score > 0:
            self.combo_grace -= dt
            if self.combo_grace <= 0.0:
                self._bank_combo(audio)

        # ---- GRINDING STATE ----
        if self.grinding and self.active_rail is not None:
            rail = self.active_rail
            dx = rail.p2[0] - rail.p1[0]
            dy = rail.p2[1] - rail.p1[1]
            rlen = max(1.0, math.hypot(dx, dy))
            speed = max(150.0, min(420.0, math.hypot(self.vx, self.vy)))
            self.rail_t += (self.rail_dir * speed * dt) / rlen

            if self.rail_t < 0.0 or self.rail_t > 1.0:
                # Smoothly glide off end of rail
                self.grinding = False
                self.active_rail = None
                self.airborne = True
                self.vz = 75.0
                self.grind_cooldown = 0.18
            else:
                self.x = rail.p1[0] + dx * self.rail_t
                self.y = rail.p1[1] + dy * self.rail_t
                self.z = rail.p1[2] + (rail.p2[2] - rail.p1[2]) * self.rail_t + 3.0
                self.vx = (dx / rlen) * speed * self.rail_dir
                self.vy = (dy / rlen) * speed * self.rail_dir
                self.vz = 0.0
                is_dark = abs(abs(_norm_angle(self.roll)) - math.pi) < 0.6
                self.combo_score += int((210.0 if is_dark else 140.0) * dt)
                self.combo_grace = 0.9

                # Sparks & material particles
                if random.random() < 0.55:
                    spark_col = (255, 225, 130) if rail.material != "hanger" else (240, 248, 255)
                    if rail.name == "Flame Stick Rail":
                        spark_col = random.choice([(255, 95, 65), (255, 200, 90)])
                    self._spawn_burst(self.x, self.y, self.z, spark_col, 1, 65.0)

                audio.update_loops(0.0, 0.9)
                return []

        # ---- FREE / AIR / GROUND MOTION ----
        if hasattr(park, "step_park"):
            park.step_park(dt, self)

        self.x += self.vx * dt
        self.y += self.vy * dt

        max_spd = self.eff_max_speed()
        speed = math.hypot(self.vx, self.vy)
        if speed > max_spd:
            scale = max_spd / speed
            self.vx *= scale
            self.vy *= scale

        # Check horizontal collisions (canister, tape roll, plane/PVC, bar surprises, tray walls)
        events = park.resolve_horizontal_colliders(self)
        for ev in events:
            if ev == "canister_hit":
                audio.play_canister()
                self._spawn_burst(self.x, self.y, self.z + 8.0, (220, 70, 60), 7, 90.0)
            elif ev == "cork_pop":
                audio.play_cork()
                self._add_trick("POPPED BUBBLY! (Sparkling Wine)", 380, (255, 240, 145))
                self._spawn_burst(self.x, self.y, self.z + 24.0, (255, 245, 195), 18, 160.0)
                vibrate_android(28)
            elif ev == "champagne_boost":
                audio.play_cork()
                self._add_trick("CHAMPAGNE FIZZ JET!", 350, (255, 236, 130))
                self._spawn_burst(self.x, self.y, self.z + 10.0, (255, 248, 200), 14, 140.0)
            elif ev == "ipa_bump":
                audio.play_cork()
                self._add_trick("GREEN IPA CAN BUMP!", 240, (242, 168, 68))
                self._spawn_burst(self.x, self.y, self.z + 14.0, (246, 224, 118), 10, 110.0)
            elif ev == "keiths_clink":
                audio.play_glass()
                self._add_trick("RED IPA BOTTLE CLINK!", 220, (232, 128, 72))
                self._spawn_burst(self.x, self.y, self.z + 14.0, (242, 180, 96), 8, 95.0)
            elif ev == "keiths_air":
                audio.play_glass()
                self._add_trick("PRIDE OF THE SHED! (Red IPA Air)", 360, (236, 98, 92))
                self._spawn_burst(self.x, self.y, self.z + 6.0, (238, 112, 92), 10, 115.0)
            elif ev == "bottle_cap":
                audio.play_glass()
                self._add_trick("RED IPA CAP SPIN! (Hoppy & Cold)", 260, (255, 218, 86))
                self._spawn_burst(self.x, self.y, self.z + 6.0, (248, 212, 92), 9, 105.0)
            elif ev == "bikini_gap":
                audio.play_trick()
                self._add_trick("BIKINI TWIN PEAKS GAP!", 420, (255, 116, 194))
                self._spawn_burst(self.x, self.y, self.z - 8.0, (255, 132, 204), 14, 125.0)
            elif ev == "tape_pop":
                audio.play_pop()
                self._add_trick("Tape Roll Transfer", 160, (245, 230, 175))
            elif ev == "hangar_gap":
                audio.play_lego_prop()
                if "hangar_gap" in self.objectives:
                    self.objectives["hangar_gap"] = True
                self._add_trick("HANGAR GAP! (Brick Plane)", 400, (120, 210, 255))
                self._spawn_burst(self.x, self.y, self.z - 12.0, (220, 240, 255), 10, 110.0)
            elif ev == "pvc_pullover":
                audio.play_pop()
                if "pvc_pullover" in self.objectives:
                    self.objectives["pvc_pullover"] = True
                self._add_trick("CLEAN PULLOVER! (PVC Rag)", 400, (255, 165, 120))
                self._spawn_burst(self.x, self.y, self.z - 10.0, (220, 90, 95), 9, 105.0)
            elif ev == "lego_bump":
                audio.play_lego_prop()
                self._spawn_burst(self.x, self.y, self.z + 6.0, (90, 165, 255), 6, 85.0)
            elif ev == "shaft_gap":
                audio.play_hanger()
                if "shaft_gap" in self.objectives:
                    self.objectives["shaft_gap"] = True
                self._add_trick("GAP THE SHAFT! (Cross-Spine)", 420, (120, 235, 255))
                self._spawn_burst(self.x, self.y, self.z - 8.0, (140, 245, 255), 10, 110.0)
            elif ev == "wet_floor_clear":
                audio.play_pop()
                if "wet_floor" in self.objectives:
                    self.objectives["wet_floor"] = True
                self._add_trick("SLIPPERY WHEN WET! (Cone Flyover)", 380, (255, 224, 78))
                self._spawn_burst(self.x, self.y, self.z - 8.0, (255, 220, 72), 9, 100.0)
            elif ev == "wrong_way_drive":
                audio.play_trick()
                if "wrong_way" in self.objectives:
                    self.objectives["wrong_way"] = True
                self._add_trick("WRONG-WAY THRUST! (Up-Lane)", 360, (255, 158, 78))
                self._spawn_burst(self.x, self.y, self.z + 4.0, (255, 165, 78), 8, 95.0)
            elif ev == "fountain_drop":
                audio.play_lego_prop()
                if "fountain_drop" in self.objectives:
                    self.objectives["fountain_drop"] = True
                self._add_trick("DEEP END DROP! (Food Court)", 460, (86, 238, 255))
                self._spawn_burst(self.x, self.y, self.z + 4.0, (86, 232, 255), 14, 135.0)
            elif ev == "lift_warp":
                audio.play_gate()
                self._add_trick("ATRIUM EXPRESS LIFT!", 250, (96, 245, 215))
                self._spawn_burst(self.x, self.y, self.z + 8.0, (96, 245, 235), 14, 140.0)
            elif ev == "cabana_peek":
                audio.play_trick()
                self._add_trick("CABANA PEEK! (Flamingo Gap)", 360, (255, 118, 204))
                self._spawn_burst(self.x, self.y, self.z - 6.0, (255, 132, 204), 12, 120.0)
            elif ev == "oil_launch":
                audio.play_pop()
                self._add_trick("SUNTAN OIL BOOST AIR!", 340, (255, 224, 96))
                self._spawn_burst(self.x, self.y, self.z - 6.0, (255, 224, 96), 12, 120.0)
            elif ev == "thong_gap":
                audio.play_hanger()
                self._add_trick("DIVE-BOARD THRUST!", 380, (78, 232, 255))
                self._spawn_burst(self.x, self.y, self.z + 4.0, (78, 232, 255), 12, 120.0)
            elif ev == "ken_sub":
                audio.play_pop()
                self._add_trick("BASS SENT ME! (Subwoofer Drop)", 390, (78, 232, 255))
                self._spawn_burst(self.x, self.y, self.z + 8.0, (255, 86, 206), 16, 145.0)
            elif ev == "backseat_gap":
                audio.play_trick()
                self._add_trick("BACKSEAT ACTION! (VIP Gap)", 360, (255, 118, 178))
                self._spawn_burst(self.x, self.y, self.z - 6.0, (255, 118, 178), 12, 120.0)
            elif ev == "deep_pocket":
                audio.play_hanger()
                self._add_trick("DEEP POCKET AIR! (Bowl Lip)", 380, (255, 224, 96))
                self._spawn_burst(self.x, self.y, self.z + 4.0, (255, 224, 96), 12, 120.0)
            elif ev == "wall_tap":
                audio.play_land()

        # Check Hanger / Chrome Wrench Snaker air gap
        if self.airborne and not self.hanger_gap_awarded:
            seg = None
            gap_name = None
            gap_key = None
            if hasattr(park, "HANGER_BAR_A"):
                seg = (park.HANGER_BAR_A, park.HANGER_BAR_B)
                gap_name = "SNAKING THE HANGER!"
                gap_key = "hanger_snake"
            elif hasattr(park, "WRENCH_A"):
                seg = (park.WRENCH_A, park.WRENCH_B)
                gap_name = "BACK-POCKET SNAKER!"
                gap_key = "wrench_snake"
            if seg is not None:
                _, _, _, _, dist_h, dz_h = _closest_point_on_segment_3d(self.x, self.y, self.z, seg[0], seg[1])
                if dist_h < 58.0 and dz_h > 8.0 and self.z > 50.0:
                    self.hanger_gap_awarded = True
                    if gap_key in self.objectives:
                        self.objectives[gap_key] = True
                    audio.play_hanger()
                    self._add_trick(gap_name, 500, (255, 240, 120))

        # Check rail grind capture while descending or close to rail
        if self.grind_cooldown <= 0.0 and self.bail_timer <= 0.0 and (self.airborne or self.z > 12.0) and self.vz <= 165.0:
            best_rail = None
            best_dist = 999.0
            best_t = 0.0
            rail_mul = self.custom_palette.get("rail_mul", 1.0) if hasattr(self, "custom_palette") else 1.0
            rad_mult = rail_mul * (1.9 if self.cheat_magnet_rails else 1.0)
            rails = list(park.grind_rails)
            if hasattr(park, "dynamic_rails"):
                rails.extend(park.dynamic_rails())
            for rail in rails:
                t, cx, cy, cz, dxy, dz = _closest_point_on_segment_3d(self.x, self.y, self.z, rail.p1, rail.p2)
                if dxy <= (rail.radius + 8.0) * rad_mult and -12.0 <= dz <= 22.0 * rad_mult and dxy < best_dist:
                    best_rail = rail
                    best_dist = dxy
                    best_t = t

            if best_rail is not None and speed > 45.0:
                self.grinding = True
                self.airborne = False
                self.active_rail = best_rail
                self.rail_t = best_t
                rx = best_rail.p2[0] - best_rail.p1[0]
                ry = best_rail.p2[1] - best_rail.p1[1]
                dot = self.vx * rx + self.vy * ry
                self.rail_dir = 1.0 if dot >= 0.0 else -1.0

                is_dark_catch = abs(abs(_norm_angle(self.roll)) - math.pi) < 0.78
                rail_yaw = math.atan2(ry * self.rail_dir, rx * self.rail_dir)
                ang_diff = abs(_norm_angle((self.yaw + self.visual_yaw_off) - rail_yaw))
                if is_dark_catch:
                    gtype = "Darkslide"
                    self.roll = math.pi
                elif ang_diff < 0.55 or ang_diff > math.pi - 0.55:
                    gtype = "50-50 Grind"
                    self.roll = 0.0
                else:
                    gtype = "Boardslide"
                    self.roll = 0.0
                self.pitch = 0.0
                self.v_roll = 0.0
                self.v_yaw_off = 0.0

                if best_rail.obj_key and best_rail.obj_key in self.objectives:
                    self.objectives[best_rail.obj_key] = True
                if best_rail.material == "hanger":
                    audio.play_hanger()
                else:
                    audio.play_land()
                self._add_trick(f"{best_rail.name} {gtype}", best_rail.bonus, (255, 185, 85))
                vibrate_android(22)
                audio.update_loops(0.0, 0.9)
                return events

        # Sample terrain surface directly beneath board
        gz, nx, ny, nz, stag = park.surface_info(self.x, self.y, self.z)
        self.surface_tag = stag

        # Canister wallride climb assist: wall-riding up the red canister side boosts cleanly onto the red lid!
        if hasattr(park, "CANISTER_POS"):
            rcx, rcy = park.CANISTER_POS
            d_can = math.hypot(self.x - rcx, self.y - rcy)
            if self.airborne and park.CANISTER_R <= d_can <= park.CANISTER_R + 40.0 and 20.0 <= self.z <= park.CANISTER_H + 6.0 and self.vz > -45.0 and speed > 90.0:
                self.vz = max(self.vz, 255.0)
                if self.z >= park.CANISTER_H - 12.0 and d_can > 1.0:
                    self.x += ((rcx - self.x) / d_can) * 85.0 * dt
                    self.y += ((rcy - self.y) / d_can) * 85.0 * dt

        if self.airborne or self.z > gz + 2.5:
            self.airborne = True
            self.vz -= self.eff_gravity() * dt
            self.z += self.vz * dt
            self.air_peak_z = max(self.air_peak_z, self.z)

            # Spin flip & shuvit accumulation
            prev_roll = self.roll
            self.roll += self.v_roll * dt
            self.visual_yaw_off += self.v_yaw_off * dt
            self.shuv_accum += abs(self.v_yaw_off * dt)
            self.pitch += (0.0 - self.pitch) * 3.5 * dt

            if abs(self.roll) >= (self.flip_count + self.heelflip_count + 1) * (math.pi * 1.88):
                if self.v_roll > 0.0:
                    self.flip_count += 1
                    if self.flip_count >= 2:
                        self._add_trick("Double Kickflip!", 280, (120, 235, 255))
                elif self.v_roll < 0.0:
                    self.heelflip_count += 1
                    if self.heelflip_count >= 2:
                        self._add_trick("Double Heelflip!", 290, (145, 255, 210))

            if self.shuv_accum >= math.pi * 1.75:
                self.shuv_accum -= math.pi * 1.75
                self._add_trick("360 Shuvit!", 240, (255, 195, 105))

            # Re-sample ground height at new z
            gz, nx, ny, nz, stag = park.surface_info(self.x, self.y, self.z)
            self.surface_tag = stag
            if self.z <= gz:
                # Touchdown!
                self.z = gz
                self.airborne = False

                if stag == "bikini_cup":
                    self.roll = 0.0
                    self.v_roll = 0.0
                    self.visual_yaw_off = 0.0
                    self.v_yaw_off = 0.0
                    self.airborne = True
                    self.vz = 315.0
                    self.air_start_z = self.z
                    self.air_peak_z = self.z
                    audio.play_pop()
                    vibrate_android(22)
                    self._add_trick("SECOND BASE BOING! (Bikini Cushion)", 350, (255, 118, 196))
                    self._spawn_burst(self.x, self.y, self.z + 4.0, (252, 132, 198), 12, 115.0)
                else:
                    # Check landing roll alignment (forgiving +-58 deg, or auto-stick with Zero Bail cheat!)
                    wrapped_roll = abs(_norm_angle(self.roll))
                    if wrapped_roll > 1.05 and self.bail_timer <= 0.0 and not self.cheat_no_bail:
                        self._trigger_bail(audio)
                        self.vz = 0.0
                    else:
                        if wrapped_roll > 1.05 and self.cheat_no_bail:
                            self._add_trick("NO-BAIL CHEAT SAVE!", 250, (125, 255, 185))
                        self.roll = 0.0
                        self.v_roll = 0.0
                        # Snap yaw offset cleanly into travel yaw (for clean 180s/shuvs)
                        snapped = round(self.visual_yaw_off / math.pi) * math.pi
                        self.visual_yaw_off = 0.0
                        self.v_yaw_off = 0.0
                        if abs(snapped) > 0.5 and self.flip_count == 0 and self.heelflip_count == 0:
                            pass
                        self.vz = 0.0
                        audio.play_land()
                        vibrate_android(14)
                        self._spawn_burst(self.x, self.y, self.z + 2.0, (220, 200, 175), 5, 65.0)

                        # Special landing awards (works uniformly across Level 1 & Level 2)
                        if stag == "canister":
                            if "red_lid" in self.objectives:
                                self.objectives["red_lid"] = True
                                self._add_trick("RED CANISTER LID!", 350, (255, 115, 105))
                            elif "red_cap" in self.objectives:
                                self.objectives["red_cap"] = True
                                self._add_trick("RED CAP STALL!", 380, (255, 115, 105))
                        if stag in ("canister", "canister_lid", "red_cap", "stage", "velvet", "leather") and self.z >= 36.0 and speed < 95.0:
                            self._add_trick("Lip Axle Stall!", 240, (128, 248, 255))
                        if self.air_peak_z - self.air_start_z >= 88.0 or (self.air_peak_z >= 120.0 and stag == "popsicle_ramp"):
                            if "ramp_air" in self.objectives:
                                self.objectives["ramp_air"] = True
                                self._add_trick("GLUE-SEAM BIG AIR!", 300, (255, 224, 96))
                            elif "bust_nut" in self.objectives:
                                self.objectives["bust_nut"] = True
                                self._add_trick("BUSTING A NUT! (Big Air)", 340, (255, 224, 96))

                if self.combo_score > 0:
                    self.combo_grace = 0.95
            audio.update_loops(0.0, 0.0)
        else:
            # Grounded rolling on surface
            prev_z = self.z
            self.z = gz
            self.airborne = False

            # Apply slope acceleration from ramp / tape / escalator normals + tread conveyor
            self.vx += nx * self.GRAVITY * 0.65 * dt
            self.vy += ny * self.GRAVITY * 0.65 * dt
            if hasattr(park, "conveyor_velocity"):
                cvx, cvy = park.conveyor_velocity(stag)
                self.vx += cvx * dt
                self.vy += cvy * dt

            # Detect lip launch when cresting off top/back edge of ramp at speed!
            if prev_z > gz + 6.0 and speed > 135.0:
                self.airborne = True
                self.air_start_z = prev_z
                self.air_peak_z = prev_z
                self.z = prev_z
                self.vz = max(135.0, speed * 0.56)
                self.plane_gap_awarded = False
                self.hanger_gap_awarded = False
                audio.play_pop()
                self._add_trick("Ramp Launch!", 120, (255, 215, 110))
            else:
                # Surface rolling friction (smooth paper/marble/glass vs sticky mat/ottoman/cardboard)
                drag_map = {
                    "paper": 0.68,
                    "tape": 0.58,
                    "popsicle_ramp": 0.72,
                    "canister": 0.75,
                    "cardboard": 0.88,
                    "ottoman": 1.65,
                    "hardwood": 1.15,
                    "sticky_mat": 4.20 if self.manual_kind is None else 0.75,
                    "marble_tile": 0.48,
                    "escalator_down": 0.55,
                    "escalator_up": 0.62,
                    "steel_spine": 0.44,
                    "sand": 1.55,
                    "oil_slick": 0.18,
                    "indoor_wood": 0.54,
                    "velvet": 0.86,
                    "leather": 0.94,
                    "bikini_cup": 0.72,
                    "plastic": 0.56,
                    "wood": 0.68,
                }
                if stag == "oil_slick" and speed > 35.0:
                    self.vx *= 1.0 + 0.58 * dt
                    self.vy *= 1.0 + 0.58 * dt
                drag = drag_map.get(stag, 0.9)
                decay = math.exp(-drag * dt)
                self.vx *= decay
                self.vy *= decay

                # Match board pitch cleanly to terrain slope (nose drops downhill, rises uphill)
                fwd_x, fwd_y = math.cos(self.yaw), math.sin(self.yaw)
                slope_pitch = clamp(-(nx * fwd_x + ny * fwd_y) * 1.15, -0.55, 0.55)
                if self.manual_kind is None:
                    self.pitch += (slope_pitch - self.pitch) * 12.0 * dt
                self.roll += (0.0 - self.roll) * 14.0 * dt
                self.visual_yaw_off += (0.0 - self.visual_yaw_off) * 12.0 * dt

                # Popsicle stick slat / escalator ribbed tread click-clack foley!
                if stag == "popsicle_ramp" and hasattr(park, "RAMP_Y0"):
                    slat_idx = int((self.y - park.RAMP_Y0) / ((park.RAMP_Y1 - park.RAMP_Y0) / 15.0))
                    if slat_idx != self.last_slat_idx and speed > 45.0:
                        self.last_slat_idx = slat_idx
                        audio.play_slat()
                elif stag in ("escalator_down", "escalator_up"):
                    step_idx = int(self.y / 32.0)
                    if step_idx != self.last_slat_idx and speed > 45.0:
                        self.last_slat_idx = step_idx
                        audio.play_slat()
                else:
                    self.last_slat_idx = -1

                roll_vol = clamp(speed / 360.0, 0.0, 1.0)
                audio.update_loops(roll_vol if speed > 16.0 else 0.0, 0.0)

        return events
