"""Curling Rock Battle, B.O.A.R.D. turn-based trick duel, and 3-Heat Competition engine."""

import math
import random

from board_customizer import normalize_board_config
from universe_lore import RIVAL_ROSTER

ITEM_LABELS = {
    "LOVE_BOMB": "BOUNCER ROCK",
    "TRIPLE_STONES": "TRIPLE HOG STONES",
    "SEEKER_STONE": "SEEKING SKIPPER",
    "SUNTAN_SLICK": "TRIPLE MELT SLICK",
    "BIKINI_SHIELD": "SWEEP STAR SHIELD",
    "DISCO_BLAST": "HAMMER SHOCKWAVE",
    "BLUE_PILL": "PEBBLE NITRO",
}

ITEM_COLORS = {
    "LOVE_BOMB": (232, 46, 86),
    "TRIPLE_STONES": (255, 198, 62),
    "SEEKER_STONE": (72, 242, 255),
    "SUNTAN_SLICK": (112, 224, 255),
    "BIKINI_SHIELD": (255, 118, 212),
    "DISCO_BLAST": (78, 232, 255),
    "BLUE_PILL": (64, 152, 255),
}


def canonical_trick_key(raw_label):
    """Map verbose trick banners (Lefty / points / combo) into clean B.O.A.R.D. trick families."""
    s = raw_label.upper()
    for strip_tok in ("LEFTY ", "!"):
        s = s.replace(strip_tok, "")
    if "TRIPLE" in s and "HEEL" in s:
        return "TRIPLE HEELFLIP"
    if "DOUBLE" in s and "HEEL" in s:
        return "DOUBLE HEELFLIP"
    if "HEELFLIP" in s:
        return "HEELFLIP"
    if "TRIPLE" in s and "KICK" in s:
        return "TRIPLE KICKFLIP"
    if "DOUBLE" in s and "KICK" in s:
        return "DOUBLE KICKFLIP"
    if "KICKFLIP" in s:
        return "KICKFLIP"
    if "360 SHUV" in s:
        return "360 SHUVIT"
    if "180 SHUV" in s or "POP SHUV" in s or "SHUVIT" in s:
        return "POP SHUVIT"
    if "LIP" in s or "STALL" in s:
        return "LIP STALL"
    if "REVERT" in s:
        return "REVERT"
    if "MANUAL" in s:
        return "MANUAL"
    if "GRIND" in s or "50-50" in s or "RAIL" in s or "SLIDE" in s:
        return "RAIL GRIND"
    if "OLLIE" in s:
        return "OLLIE"
    return s.split("  ")[0].strip()[:20]


class RemoteBoardProxy:
    """Renderable & interactive state for an online IRC opponent or AI Battle bot."""

    def __init__(self, pid, name, x=0.0, y=0.0, z=2.0, yaw=0.0, custom_cfg=None, is_ai=False, taunts=None):
        self.id = pid
        self.name = name
        self.x = x
        self.y = y
        self.z = z
        self.tx = x
        self.ty = y
        self.tz = z
        self.yaw = yaw
        self.tyaw = yaw
        self.visual_yaw_off = 0.0
        self.pitch = 0.0
        self.roll = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.custom = normalize_board_config(custom_cfg)
        self.is_ai = is_ai
        self.taunts = list(taunts or [])
        self.balloons = 3
        self.shield_timer = 0.0
        self.turbo_timer = 0.0
        self.hit_invuln = 0.0
        self.spin_timer = 0.0
        self.score = 0
        self.last_trick = ""
        self.trick_timer = 0.0
        self.ai_item_cd = random.uniform(2.5, 5.0)
        self.ai_target_idx = 0


class BattleArenaManager:
    """Curling Rock Battle mode (3 granite stones per board — Online 1v1 IRC or 4-Skater Free-For-All)."""

    def __init__(self, park, is_online=False, opponent_name="Rival", opponent_cfg=None):
        self.park = park
        self.is_online = is_online
        self.time_left = 120.0
        self.overtime = False
        self.player_balloons = 3
        self.player_item = None
        self.player_item_ammo = 0
        self.item_roulette_t = 0.0
        self.player_shield = 0.0
        self.player_turbo = 0.0
        self.player_invuln = 0.0
        self.player_score = 0
        self.finished = False
        self.winner_text = ""

        self.crates = []
        raw_spots = getattr(
            park,
            "battle_crate_spots",
            [(-160, 0, 26), (160, 0, 26), (0, -200, 26), (0, 200, 26), (-180, -190, 26), (180, 190, 26)],
        )
        for idx, spot in enumerate(raw_spots):
            gz = park.surface_info(spot[0], spot[1], 320.0)[0]
            cz = max(float(gz) + 26.0, float(spot[2]) if len(spot) > 2 else float(gz) + 26.0)
            if abs(cz - (gz + 26.0)) > 48.0:
                cz = float(gz) + 26.0
            self.crates.append({"id": idx, "x": float(spot[0]), "y": float(spot[1]), "z": cz, "active": True, "respawn": 0.0})

        self.projectiles = []  # {x, y, z, vx, vy, owner, life, color}
        self.hazards = []      # {x, y, z, owner, life, r}
        self.shockwaves = []   # {x, y, z, r, max_r, life, color}
        self.house_ring = {"x": 0.0, "y": -30.0, "z": 2.0, "r": 76.0, "ttl": 18.0, "hold": 0.0}
        self._relocate_house_ring(initial=True)
        self.rivals = []
        spawns = getattr(park, "battle_spawns", [(0.0, 260.0, 2.0, -1.5), (150.0, 240.0, 2.0, -1.5), (-160.0, -180.0, 2.0, 1.4), (160.0, -220.0, 2.0, 2.1)])

        if is_online:
            sp = spawns[1 % len(spawns)]
            self.rivals.append(RemoteBoardProxy("opp", opponent_name, sp[0], sp[1], sp[2], sp[3], opponent_cfg, is_ai=False))
        else:
            picks = random.sample(RIVAL_ROSTER, min(3, len(RIVAL_ROSTER)))
            for idx, prof in enumerate(picks):
                sp = spawns[(idx + 1) % len(spawns)]
                self.rivals.append(
                    RemoteBoardProxy(
                        f"ai_{idx}",
                        prof["name"],
                        sp[0],
                        sp[1],
                        sp[2],
                        sp[3],
                        prof,
                        is_ai=True,
                        taunts=prof["taunts"],
                    )
                )

    def _relocate_house_ring(self, initial=False):
        if initial:
            hx, hy = 0.0, -25.0
        else:
            hx = random.choice([-155.0, -70.0, 0.0, 70.0, 155.0])
            hy = random.choice([-210.0, -90.0, 35.0, 165.0])
        gz, _, _, _, _ = self.park.surface_info(hx, hy, 40.0)
        self.house_ring = {"x": hx, "y": hy, "z": max(1.0, gz + 0.8), "r": 76.0, "ttl": 18.0, "hold": 0.0}

    def roll_item(self, trailing_behind=False):
        if trailing_behind:
            return random.choice(["TRIPLE_STONES", "SEEKER_STONE", "BIKINI_SHIELD", "DISCO_BLAST", "BLUE_PILL"])
        return random.choice(["LOVE_BOMB", "TRIPLE_STONES", "SEEKER_STONE", "SUNTAN_SLICK", "BIKINI_SHIELD", "DISCO_BLAST", "BLUE_PILL"])

    def use_player_item(self, board, audio, net=None):
        item = self.player_item
        if not item or self.player_balloons <= 0:
            return False
        self.item_roulette_t = 0.0
        if item == "TRIPLE_STONES" and self.player_item_ammo > 1:
            self.player_item_ammo -= 1
        else:
            self.player_item = None
            self.player_item_ammo = 0

        if item in ("LOVE_BOMB", "TRIPLE_STONES", "SEEKER_STONE"):
            ang = board.yaw
            best_r = None
            best_d = 9e9
            for rv in self.rivals:
                if rv.balloons > 0:
                    d = math.hypot(rv.x - board.x, rv.y - board.y)
                    if d < best_d:
                        best_d = d
                        best_r = rv
            is_homing = item == "SEEKER_STONE"
            bounces = 4 if item == "LOVE_BOMB" else (1 if item == "TRIPLE_STONES" else 2)
            if best_r is not None and (is_homing or best_d < 780.0):
                ang = math.atan2(best_r.y - board.y, best_r.x - board.x)
            spd = 660.0 if is_homing else 620.0
            col = ITEM_COLORS[item]
            proj = {
                "x": board.x + math.cos(ang) * 42.0,
                "y": board.y + math.sin(ang) * 42.0,
                "z": board.z + 18.0,
                "vx": math.cos(ang) * spd,
                "vy": math.sin(ang) * spd,
                "owner": "player",
                "life": 3.4 if bounces > 1 else 2.6,
                "color": col,
                "homing": is_homing,
                "bounces": bounces,
            }
            self.projectiles.append(proj)
            audio.play_cork()
            verb = "SEEKING SKIPPER!" if is_homing else ("TRIPLE HOG STONE!" if item == "TRIPLE_STONES" else "BOUNCER ROCK FIRED!")
            board._add_trick(verb, 150, col)
            if net and net.matched:
                net.send_action({"cmd": "b_proj", "x": round(proj["x"], 1), "y": round(proj["y"], 1), "z": round(proj["z"], 1), "vx": round(proj["vx"], 1), "vy": round(proj["vy"], 1)})
        elif item == "SUNTAN_SLICK":
            for lat_ang in (0.0, -0.45, 0.45):
                sa = board.yaw + lat_ang
                hx = board.x - math.cos(sa) * 52.0
                hy = board.y - math.sin(sa) * 52.0
                hz = self.park.surface_info(hx, hy, board.z)[0] + 2.0
                self.hazards.append({"x": hx, "y": hy, "z": hz, "owner": "player", "life": 15.0, "r": 36.0})
                if net and net.matched:
                    net.send_action({"cmd": "b_haz", "x": round(hx, 1), "y": round(hy, 1), "z": round(hz, 1)})
            audio.play_pop()
            board._add_trick("TRIPLE MELT SLICK!", 160, (112, 224, 255))
        elif item == "BIKINI_SHIELD":
            self.player_shield = 7.5
            self.player_turbo = max(self.player_turbo, 2.2)
            audio.play_trick()
            board._add_trick("SWEEP STAR SHIELD!", 175, (255, 128, 212))
        elif item == "DISCO_BLAST":
            self.shockwaves.append({"x": board.x, "y": board.y, "z": board.z + 12.0, "r": 24.0, "max_r": 275.0, "life": 0.55, "color": (78, 232, 255), "owner": "player"})
            audio.play_trick()
            board._add_trick("HAMMER SHOCKWAVE!", 180, (78, 232, 255))
            if net and net.matched:
                net.send_action({"cmd": "b_wave", "x": round(board.x, 1), "y": round(board.y, 1), "z": round(board.z, 1)})
            for rv in self.rivals:
                if rv.balloons > 0 and math.hypot(rv.x - board.x, rv.y - board.y) <= 275.0:
                    self._damage_rival(rv, board, audio, net, "HAMMER BLASTED!")
        elif item == "BLUE_PILL":
            self.player_turbo = 4.2
            board.vx = math.cos(board.yaw) * 700.0
            board.vy = math.sin(board.yaw) * 700.0
            audio.play_cork()
            board._add_trick("PEBBLE NITRO BOOST!", 200, (78, 178, 255))
        return True

    def _damage_rival(self, rv, board, audio, net, verb="ROCK KNOCKED OUT!"):
        if rv.balloons <= 0 or rv.hit_invuln > 0.0:
            return
        if rv.shield_timer > 0.0:
            rv.shield_timer = 0.0
            rv.hit_invuln = 1.0
            board._spawn_burst(rv.x, rv.y, rv.z + 24.0, (255, 168, 232), 14, 130.0)
            audio.play_glass()
            return
        rv.balloons -= 1
        rv.hit_invuln = 1.5
        rv.spin_timer = 0.85
        self.player_score += 500
        audio.play_rock_hit()
        audio.play_trick()
        board._spawn_burst(rv.x, rv.y, rv.z + 28.0, (255, 72, 168), 18, 150.0)
        taunt = random.choice(rv.taunts) if rv.taunts else f"{rv.name} lost a curling rock!"
        board._add_trick(f"{verb} ({rv.name}: {rv.balloons} left)", 500, (255, 224, 96))
        if rv.balloons <= 0:
            rv.trick_timer = 2.0
            rv.last_trick = taunt[:24]
        if net and net.matched and not rv.is_ai:
            net.send_action({"cmd": "b_hit", "verb": verb})

    def damage_player(self, board, audio, label="OUCH! ROCK KNOCKED OUT!", net=None):
        if self.player_balloons <= 0 or self.player_invuln > 0.0:
            return False
        if self.player_shield > 0.0 or self.player_turbo > 0.0:
            self.player_shield = max(0.0, self.player_shield - 3.5)
            self.player_invuln = 0.8
            board._spawn_burst(board.x, board.y, board.z + 22.0, (78, 232, 255), 14, 130.0)
            audio.play_rock_hit()
            return False
        self.player_balloons -= 1
        self.player_invuln = 1.6
        board.vx *= 0.25
        board.vy *= 0.25
        board.vz = max(board.vz, 220.0)
        board.airborne = True
        board.roll += 2.2
        audio.play_rock_hit()
        audio.play_bail()
        board._spawn_burst(board.x, board.y, board.z + 24.0, (255, 68, 118), 18, 150.0)
        board.banner_text = f"{label} ({self.player_balloons} ROCKS LEFT)"
        board.banner_timer = 1.8
        board.banner_color = (255, 88, 128)
        if net and net.matched:
            net.send_action({"cmd": "b_self_bal", "bal": self.player_balloons})
        return True

    def apply_remote_event(self, msg, board, audio):
        cmd = msg.get("cmd")
        if not self.rivals:
            return
        rv = self.rivals[0]
        if cmd == "pose":
            rv.tx = float(msg.get("x", rv.x))
            rv.ty = float(msg.get("y", rv.y))
            rv.tz = float(msg.get("z", rv.z))
            rv.tyaw = float(msg.get("yaw", rv.yaw))
            rv.pitch = float(msg.get("pitch", 0.0))
            rv.roll = float(msg.get("roll", 0.0))
            rv.balloons = int(msg.get("bal", rv.balloons))
            rv.shield_timer = float(msg.get("sh", 0.0))
            rv.turbo_timer = float(msg.get("tb", 0.0))
            rv.score = int(msg.get("sc", rv.score))
            tr = msg.get("tr", "")
            if tr:
                rv.last_trick = tr
                rv.trick_timer = 1.5
        elif cmd == "b_proj":
            self.projectiles.append({
                "x": float(msg.get("x", rv.x)),
                "y": float(msg.get("y", rv.y)),
                "z": float(msg.get("z", rv.z + 18.0)),
                "vx": float(msg.get("vx", 0.0)),
                "vy": float(msg.get("vy", 0.0)),
                "owner": rv.id,
                "life": 2.4,
                "color": (78, 232, 255),
            })
            audio.play_cork()
        elif cmd == "b_haz":
            self.hazards.append({"x": float(msg.get("x", rv.x)), "y": float(msg.get("y", rv.y)), "z": float(msg.get("z", 2.0)), "owner": rv.id, "life": 13.0, "r": 34.0})
            audio.play_pop()
        elif cmd == "b_wave":
            self.shockwaves.append({"x": float(msg.get("x", rv.x)), "y": float(msg.get("y", rv.y)), "z": float(msg.get("z", rv.z)), "r": 24.0, "max_r": 245.0, "life": 0.55, "color": (255, 118, 212), "owner": rv.id})
            if math.hypot(board.x - rv.x, board.y - rv.y) <= 245.0:
                self.damage_player(board, audio, "DISCO WAVE HIT!")
        elif cmd == "b_hit":
            self.damage_player(board, audio, msg.get("verb", "RIVAL HIT!"))
        elif cmd == "b_self_bal":
            rv.balloons = int(msg.get("bal", rv.balloons))

    def step(self, dt, board, audio, net=None):
        if self.finished:
            return
        self.time_left = max(0.0, self.time_left - dt)
        self.item_roulette_t = max(0.0, self.item_roulette_t - dt)
        self.player_shield = max(0.0, self.player_shield - dt)
        self.player_turbo = max(0.0, self.player_turbo - dt)
        self.player_invuln = max(0.0, self.player_invuln - dt)

        if self.player_turbo > 0.0:
            spd = math.hypot(board.vx, board.vy)
            target_spd = 610.0
            if spd < target_spd:
                board.vx = math.cos(board.yaw) * target_spd
                board.vy = math.sin(board.yaw) * target_spd

        # Curling House Ring (hold zone = Sweep Shield recharge + bonus points!)
        hr = self.house_ring
        hr["ttl"] -= dt
        if hr["ttl"] <= 0.0:
            self._relocate_house_ring(initial=False)
            hr = self.house_ring
        if self.player_balloons > 0 and math.hypot(board.x - hr["x"], board.y - hr["y"]) <= hr["r"] and abs(board.z - hr["z"]) <= 40.0:
            hr["hold"] += dt
            if hr["hold"] >= 0.95:
                hr["hold"] = 0.0
                self.player_score += 250
                self.player_shield = min(10.0, self.player_shield + 2.5)
                audio.play_trophy()
                board._add_trick("HOUSE SHOT! +250 +SHIELD", 250, (78, 232, 255))
        else:
            hr["hold"] = max(0.0, hr["hold"] - dt * 0.5)

        # Crate pickups & respawns
        for cr in self.crates:
            if not cr["active"]:
                cr["respawn"] -= dt
                if cr["respawn"] <= 0.0:
                    cr["active"] = True
                continue
            if self.player_balloons > 0 and self.player_item is None and math.hypot(board.x - cr["x"], board.y - cr["y"]) <= 56.0 and abs(board.z - cr["z"]) <= 72.0:
                min_rv = min([rv.balloons for rv in self.rivals if rv.balloons > 0] or [3])
                picked = self.roll_item(trailing_behind=(self.player_balloons < min_rv))
                self.player_item = picked
                self.player_item_ammo = 3 if picked == "TRIPLE_STONES" else 1
                self.item_roulette_t = 0.72
                cr["active"] = False
                cr["respawn"] = 4.5
                audio.play_gate()
                board.banner_text = f"GOT {ITEM_LABELS[picked]}! (PRESS G)"
                board.banner_timer = 1.6
                board.banner_color = ITEM_COLORS[picked]

        # Step rivals (AI steering or network smoothing)
        for rv in self.rivals:
            rv.shield_timer = max(0.0, rv.shield_timer - dt)
            rv.turbo_timer = max(0.0, rv.turbo_timer - dt)
            rv.hit_invuln = max(0.0, rv.hit_invuln - dt)
            rv.trick_timer = max(0.0, rv.trick_timer - dt)
            if rv.spin_timer > 0.0:
                rv.spin_timer = max(0.0, rv.spin_timer - dt)
                rv.visual_yaw_off += 14.0 * dt
            else:
                rv.visual_yaw_off *= math.exp(-10.0 * dt)

            if rv.balloons <= 0:
                continue

            if not rv.is_ai:
                k = min(1.0, dt * 12.0)
                rv.x += (rv.tx - rv.x) * k
                rv.y += (rv.ty - rv.y) * k
                rv.z += (rv.tz - rv.z) * k
                dyaw = rv.tyaw - rv.yaw
                while dyaw > math.pi:
                    dyaw -= 2.0 * math.pi
                while dyaw < -math.pi:
                    dyaw += 2.0 * math.pi
                rv.yaw += dyaw * k
            else:
                # Autonomous AI Battle Bot
                target_x, target_y = board.x, board.y
                act_crates = [c for c in self.crates if c["active"]]
                if act_crates and rv.ai_item_cd > 1.2:
                    c = act_crates[rv.ai_target_idx % len(act_crates)]
                    target_x, target_y = c["x"], c["y"]
                    if math.hypot(rv.x - target_x, rv.y - target_y) < 38.0:
                        c["active"] = False
                        c["respawn"] = 7.0
                        rv.ai_target_idx += 1
                dx, dy = target_x - rv.x, target_y - rv.y
                desired = math.atan2(dy, dx)
                dyaw = desired - rv.yaw
                while dyaw > math.pi:
                    dyaw -= 2.0 * math.pi
                while dyaw < -math.pi:
                    dyaw += 2.0 * math.pi
                rv.yaw += max(-3.2 * dt, min(3.2 * dt, dyaw))
                spd = 365.0 if rv.turbo_timer > 0.0 else 255.0
                if rv.spin_timer > 0.0:
                    spd *= 0.25
                rv.x += math.cos(rv.yaw) * spd * dt
                rv.y += math.sin(rv.yaw) * spd * dt
                rv.x = max(-315.0, min(315.0, rv.x))
                rv.y = max(-415.0, min(415.0, rv.y))
                gz, _, _, _, _ = self.park.surface_info(rv.x, rv.y, rv.z)
                rv.z += (gz + 1.5 - rv.z) * min(1.0, dt * 10.0)

                rv.ai_item_cd -= dt
                if rv.ai_item_cd <= 0.0:
                    rv.ai_item_cd = random.uniform(4.2, 6.8)
                    dist_p = math.hypot(board.x - rv.x, board.y - rv.y)
                    if dist_p < 220.0:
                        self.shockwaves.append({"x": rv.x, "y": rv.y, "z": rv.z + 12.0, "r": 20.0, "max_r": 210.0, "life": 0.5, "color": (255, 86, 188), "owner": rv.id})
                        self.damage_player(board, audio, f"{rv.name.upper()} HAMMER WAVE!")
                    elif dist_p < 620.0:
                        ang = math.atan2(board.y - rv.y, board.x - rv.x)
                        self.projectiles.append({"x": rv.x + math.cos(ang) * 38.0, "y": rv.y + math.sin(ang) * 38.0, "z": rv.z + 16.0, "vx": math.cos(ang) * 430.0, "vy": math.sin(ang) * 430.0, "owner": rv.id, "life": 2.2, "color": (232, 46, 86)})

            # Board-to-board ramming (Shield or Nitro knocks out and steals a rival curling rock!)
            if self.player_balloons > 0 and math.hypot(board.x - rv.x, board.y - rv.y) <= 48.0 and abs(board.z - rv.z) <= 42.0:
                if self.player_turbo > 0.0 or self.player_shield > 0.0:
                    prev_b = rv.balloons
                    self._damage_rival(rv, board, audio, net, "TAKEOUT RAM STEAL!")
                    if rv.balloons < prev_b and self.player_balloons < 3:
                        self.player_balloons += 1
                        board.banner_text = "STOLE A CURLING ROCK! (+1 ROCK)"
                        board.banner_timer = 1.4
                elif rv.turbo_timer > 0.0 or rv.shield_timer > 0.0:
                    self.damage_player(board, audio, f"TAKEOUT BY {rv.name.upper()}!", net)

        # Projectiles (with optional homing & wall bounces like kart shells)
        alive_proj = []
        bx_lim = float(getattr(self.park, "TRAY_HALF_W", 320.0)) - 12.0
        by_lim = float(getattr(self.park, "TRAY_HALF_H", 440.0)) - 12.0
        for pr in self.projectiles:
            pr["life"] -= dt
            if pr["life"] <= 0.0:
                continue
            if pr.get("homing") and pr["owner"] == "player":
                best_t = None
                best_td = 9e9
                for rv in self.rivals:
                    if rv.balloons > 0:
                        d_r = math.hypot(rv.x - pr["x"], rv.y - pr["y"])
                        if d_r < best_td:
                            best_td = d_r
                            best_t = rv
                if best_t is not None:
                    spd_p = max(120.0, math.hypot(pr["vx"], pr["vy"]))
                    cur_a = math.atan2(pr["vy"], pr["vx"])
                    des_a = math.atan2(best_t.y - pr["y"], best_t.x - pr["x"])
                    da = des_a - cur_a
                    while da > math.pi:
                        da -= 2.0 * math.pi
                    while da < -math.pi:
                        da += 2.0 * math.pi
                    new_a = cur_a + max(-3.8 * dt, min(3.8 * dt, da))
                    pr["vx"] = math.cos(new_a) * spd_p
                    pr["vy"] = math.sin(new_a) * spd_p

            pr["x"] += pr["vx"] * dt
            pr["y"] += pr["vy"] * dt
            bounces_left = int(pr.get("bounces", 0))
            if bounces_left > 0:
                bounced = False
                if pr["x"] < -bx_lim or pr["x"] > bx_lim:
                    pr["x"] = max(-bx_lim, min(bx_lim, pr["x"]))
                    pr["vx"] = -pr["vx"]
                    bounced = True
                if pr["y"] < -by_lim or pr["y"] > by_lim:
                    pr["y"] = max(-by_lim, min(by_lim, pr["y"]))
                    pr["vy"] = -pr["vy"]
                    bounced = True
                if bounced:
                    pr["bounces"] = bounces_left - 1
                    audio.play_rock_hit()

            gz, _, _, _, _ = self.park.surface_info(pr["x"], pr["y"], pr["z"])
            pr["z"] = max(gz + 16.0, pr["z"])
            hit = False
            if pr["owner"] == "player":
                for rv in self.rivals:
                    if rv.balloons > 0 and math.hypot(rv.x - pr["x"], rv.y - pr["y"]) <= 46.0:
                        self._damage_rival(rv, board, audio, net, "HOG-LINE TAKEOUT!")
                        hit = True
                        break
            else:
                if self.player_balloons > 0 and math.hypot(board.x - pr["x"], board.y - pr["y"]) <= 40.0 and abs(board.z - pr["z"]) <= 48.0:
                    self.damage_player(board, audio, "STONE TAKEOUT!", net)
                    hit = True
            if not hit and abs(pr["x"]) < 900.0 and abs(pr["y"]) < 1000.0:
                alive_proj.append(pr)
        self.projectiles = alive_proj

        # Melted ice hazards
        alive_haz = []
        for hz in self.hazards:
            hz["life"] -= dt
            if hz["life"] <= 0.0:
                continue
            popped = False
            if hz["owner"] == "player":
                for rv in self.rivals:
                    if rv.balloons > 0 and math.hypot(rv.x - hz["x"], rv.y - hz["y"]) <= hz["r"] + 16.0:
                        self._damage_rival(rv, board, audio, net, "SLIPPED ON MELT!")
                        popped = True
                        break
            else:
                if self.player_balloons > 0 and math.hypot(board.x - hz["x"], board.y - hz["y"]) <= hz["r"] + 14.0 and board.z <= hz["z"] + 24.0:
                    self.damage_player(board, audio, "SLIPPED ON MELTED ICE!", net)
                    popped = True
            if not popped:
                alive_haz.append(hz)
        self.hazards = alive_haz

        # Shockwaves
        alive_waves = []
        for wv in self.shockwaves:
            wv["life"] -= dt
            if wv["life"] > 0.0:
                wv["r"] = wv["max_r"] * (1.0 - wv["life"] / 0.55)
                alive_waves.append(wv)
        self.shockwaves = alive_waves

        # Check end conditions
        alive_rivals = [rv for rv in self.rivals if rv.balloons > 0]
        if self.player_balloons <= 0:
            self.finished = True
            self.winner_text = "BURNED ALL ROCKS! RIVAL TAKES THE HAMMER!"
        elif not alive_rivals:
            self.finished = True
            self.winner_text = "HAMMER CHAMPION! ALL RIVAL ROCKS CLEARED!"
        elif self.time_left <= 0.0:
            max_rv = max((rv.balloons for rv in self.rivals), default=0)
            if self.player_balloons == max_rv and not self.overtime and not self.is_online:
                self.overtime = True
                self.time_left = 15.0
                board.banner_text = "FINAL HAMMER OVERTIME! NEXT HIT WINS!"
                board.banner_timer = 2.4
                board.banner_color = (255, 224, 96)
                audio.play_trophy()
            else:
                self.finished = True
                if self.player_balloons > max_rv:
                    self.winner_text = "TIME UP — YOU WIN BY ROCKS!"
                elif self.player_balloons < max_rv:
                    self.winner_text = "TIME UP — RIVAL LEADS IN ROCKS!"
                else:
                    self.winner_text = "TIME UP — TIE ROCK COUNT!"


class BoardMatchManager:
    """Classic turn-based 'B.O.A.R.D.' (S.K.A.T.E.) head-to-head trick callout duel."""

    LETTERS = "BOARD"

    def __init__(self, park, is_host=True, is_online=False, opponent_name="Tool Shed Guy Bot", opponent_cfg=None):
        self.park = park
        self.is_online = is_online
        self.opponent_name = opponent_name
        spawns = getattr(park, "battle_spawns", [(0.0, 120.0, 2.0, -1.5), (120.0, -120.0, 2.0, 1.5)])
        sp = spawns[1 % len(spawns)]
        self.rival = RemoteBoardProxy("opp", opponent_name, sp[0], sp[1], sp[2], sp[3], opponent_cfg, is_ai=not is_online)

        self.player_letters = 0
        self.opp_letters = 0
        self.setter = "player" if is_host else "opp"
        self.phase = "SET"  # SET or MATCH
        self.target_trick = ""
        self.turn_timer = 15.0
        self.finished = False
        self.winner = ""
        self.ai_wait = 2.6

    def status_banner(self):
        p_str = self.LETTERS[:self.player_letters].ljust(5, "_")
        o_str = self.LETTERS[:self.opp_letters].ljust(5, "_")
        who = "YOUR" if ((self.phase == "SET" and self.setter == "player") or (self.phase == "MATCH" and self.setter == "opp")) else self.opponent_name.split()[0].upper() + "'S"
        act = "SET ANY TRICK" if self.phase == "SET" else f"LAND: {self.target_trick}"
        return f"YOU [{p_str}]  vs  [{o_str}]  |  {who} {act}  ({self.turn_timer:.1f}s)"

    def _check_win(self):
        if self.player_letters >= 5:
            self.finished = True
            self.winner = f"{self.opponent_name} SPELLS B.O.A.R.D. ON YOU!"
        elif self.opp_letters >= 5:
            self.finished = True
            self.winner = f"CLEAN SWEEP! YOU SPELLED B.O.A.R.D. ON {self.opponent_name.upper()}!"

    def on_player_landed_trick(self, raw_label, audio, board, net=None):
        if self.finished:
            return
        trick = canonical_trick_key(raw_label)
        if not trick or trick == "OLLIE":
            if self.phase == "MATCH" and self.target_trick != "OLLIE":
                return
        if self.phase == "SET" and self.setter == "player":
            self.target_trick = trick
            self.phase = "MATCH"
            self.turn_timer = 15.0
            self.ai_wait = 3.2
            audio.play_gate()
            board.banner_text = f"TRICK SET: {trick}! RIVAL'S TURN!"
            board.banner_timer = 1.8
            board.banner_color = (78, 232, 255)
            if net and net.matched:
                net.send_action({"cmd": "bd_set", "trick": trick})
        elif self.phase == "MATCH" and self.setter == "opp":
            if trick == self.target_trick:
                self.setter = "player"
                self.phase = "SET"
                self.target_trick = ""
                self.turn_timer = 15.0
                audio.play_trick()
                board.banner_text = f"MATCHED {trick}! NOW SET YOURS!"
                board.banner_timer = 1.8
                board.banner_color = (120, 255, 175)
                if net and net.matched:
                    net.send_action({"cmd": "bd_match_ok"})

    def on_player_bailed(self, audio, board, net=None):
        if self.finished:
            return
        if self.phase == "MATCH" and self.setter == "opp":
            self.player_letters += 1
            self.phase = "SET"
            self.target_trick = ""
            self.turn_timer = 15.0
            audio.play_bail()
            board.banner_text = f"BAILED! YOU TAKE '{self.LETTERS[self.player_letters - 1]}'"
            board.banner_timer = 1.8
            board.banner_color = (255, 92, 118)
            self._check_win()
            if net and net.matched:
                net.send_action({"cmd": "bd_match_fail"})

    def apply_remote_event(self, msg, board, audio):
        cmd = msg.get("cmd")
        if cmd == "pose":
            self.rival.tx = float(msg.get("x", self.rival.x))
            self.rival.ty = float(msg.get("y", self.rival.y))
            self.rival.tz = float(msg.get("z", self.rival.z))
            self.rival.tyaw = float(msg.get("yaw", self.rival.yaw))
            self.rival.pitch = float(msg.get("pitch", 0.0))
            self.rival.roll = float(msg.get("roll", 0.0))
        elif cmd == "bd_set":
            self.target_trick = msg.get("trick", "KICKFLIP")
            self.setter = "opp"
            self.phase = "MATCH"
            self.turn_timer = 15.0
            audio.play_gate()
            board.banner_text = f"RIVAL SET: {self.target_trick} — MATCH IT!"
            board.banner_timer = 1.9
            board.banner_color = (255, 224, 96)
        elif cmd == "bd_match_ok":
            self.setter = "opp"
            self.phase = "SET"
            self.target_trick = ""
            self.turn_timer = 15.0
            audio.play_hover()
            board.banner_text = "RIVAL MATCHED! OPPONENT'S SET!"
            board.banner_timer = 1.6
        elif cmd == "bd_match_fail":
            self.opp_letters += 1
            self.setter = "player"
            self.phase = "SET"
            self.target_trick = ""
            self.turn_timer = 15.0
            audio.play_trick()
            board.banner_text = f"RIVAL MISSED! RIVAL GETS '{self.LETTERS[self.opp_letters - 1]}'"
            board.banner_timer = 1.8
            self._check_win()

    def step(self, dt, board, audio, net=None):
        if self.finished:
            return
        # Update rival interpolation / gentle AI cruise
        k = min(1.0, dt * 10.0)
        if not self.rival.is_ai:
            self.rival.x += (self.rival.tx - self.rival.x) * k
            self.rival.y += (self.rival.ty - self.rival.y) * k
            self.rival.z += (self.rival.tz - self.rival.z) * k
            self.rival.yaw += (self.rival.tyaw - self.rival.yaw) * k
        else:
            ang = self.rival.yaw + dt * 0.75
            self.rival.yaw = ang
            self.rival.x = math.cos(ang) * 140.0
            self.rival.y = math.sin(ang) * 140.0
            self.rival.z = self.park.surface_info(self.rival.x, self.rival.y, 10.0)[0] + 1.5

        self.turn_timer -= dt
        # Offline AI rival logic for SET & MATCH
        if self.rival.is_ai:
            acting_ai = (self.phase == "SET" and self.setter == "opp") or (self.phase == "MATCH" and self.setter == "player")
            if acting_ai:
                self.ai_wait -= dt
                if self.ai_wait <= 0.0:
                    self.ai_wait = 3.0
                    if self.phase == "SET":
                        choice = random.choice(["KICKFLIP", "HEELFLIP", "POP SHUVIT", "DOUBLE KICKFLIP", "RAIL GRIND"])
                        self.target_trick = choice
                        self.phase = "MATCH"
                        self.turn_timer = 15.0
                        audio.play_gate()
                        board.banner_text = f"{self.opponent_name.upper()} SET: {choice}!"
                        board.banner_timer = 1.8
                        board.banner_color = (255, 224, 96)
                    else:
                        if random.random() < 0.56:
                            self.setter = "opp"
                            self.phase = "SET"
                            self.target_trick = ""
                            self.turn_timer = 15.0
                            audio.play_hover()
                            board.banner_text = f"{self.opponent_name.upper()} STUCK IT! THEIR SET!"
                            board.banner_timer = 1.7
                        else:
                            self.opp_letters = min(5, self.opp_letters + 1)
                            self.phase = "SET"
                            self.target_trick = ""
                            self.turn_timer = 15.0
                            audio.play_trick()
                            board.banner_text = f"{self.opponent_name.upper()} WHIFFED! GETS '{self.LETTERS[self.opp_letters - 1]}'"
                            board.banner_timer = 1.9
                            board.banner_color = (120, 255, 175)
                            self._check_win()
                return

        if self.turn_timer <= 0.0:
            if self.phase == "SET":
                self.setter = "opp" if self.setter == "player" else "player"
                self.turn_timer = 15.0
            elif self.setter == "opp":
                self.player_letters = min(5, self.player_letters + 1)
                self.phase = "SET"
                self.target_trick = ""
                self.turn_timer = 15.0
                audio.play_bail()
                board.banner_text = f"TIME OUT! YOU TAKE '{self.LETTERS[self.player_letters - 1]}'"
                board.banner_timer = 1.8
                if self.is_online and net and net.matched:
                    net.send_action({"cmd": "bd_match_fail"})
                self._check_win()
            elif not self.is_online:
                self.opp_letters = min(5, self.opp_letters + 1)
                self.phase = "SET"
                self.target_trick = ""
                self.turn_timer = 15.0
                self._check_win()


class HeatCompManager:
    """3-Heat Sandbox Competition Mode with PBGF rivals & Best 2/3 podium."""

    HEAT_TITLES = (
        "HEAT 1: FOREPLAY WARMUP",
        "HEAT 2: SLICK & CHEEKY",
        "HEAT 3: MONEY SHOT FINALE",
    )

    def __init__(self, park_title):
        self.park_title = park_title
        self.heat_idx = 0
        self.heat_duration = 45.0
        self.player_heats = []
        self.rivals = []
        for prof in random.sample(RIVAL_ROSTER, 3):
            self.rivals.append({
                "name": prof["name"],
                "skill": prof["skill"],
                "heats": [],
                "taunt": random.choice(prof["taunts"]),
            })

    @property
    def comp_finished(self):
        return self.heat_idx >= 3

    def current_heat_title(self):
        return self.HEAT_TITLES[self.heat_idx % 3]

    def record_heat(self, player_score):
        self.player_heats.append(int(player_score))
        base = max(1200, min(3600, int(player_score * 0.62 + 750)))
        for rv in self.rivals:
            sc = int(random.uniform(0.75, 1.15) * base * rv["skill"])
            rv["heats"].append(sc)
        self.heat_idx += 1

    @staticmethod
    def best_two(scores):
        s = sorted(scores, reverse=True)
        return sum(s[:2])

    def standings(self):
        rows = [("YOU", self.player_heats, self.best_two(self.player_heats))]
        for rv in self.rivals:
            rows.append((rv["name"], rv["heats"], self.best_two(rv["heats"])))
        rows.sort(key=lambda r: r[2], reverse=True)
        return rows
