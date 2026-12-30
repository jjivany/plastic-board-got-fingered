"""Fast pure-Pygame 3D software renderer for 'Snaking Hangers'.

Supports smooth transitions between:
- DIORAMA: Overhead-angled 3D view faithful to the physical tray photo
- CHASE: Low dynamic behind-the-board skate cam
- CORNER: Low angled skate-video corner cam
"""

import math
import pygame

from park_snaking_hangers import rot_z
from ui_helpers import BASE_HEIGHT, BASE_WIDTH, CachedFont, lerp_color


def _vec_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vec_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _vec_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _vec_norm(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l < 1e-8:
        return (0.0, 0.0, 1.0)
    inv = 1.0 / l
    return (v[0] * inv, v[1] * inv, v[2] * inv)


def _clip_poly_near(pts_cam, near_z=18.0):
    """Clip a camera-space polygon against the near plane cz >= near_z."""
    if not pts_cam:
        return []
    out = []
    n = len(pts_cam)
    for i in range(n):
        cur = pts_cam[i]
        nxt = pts_cam[(i + 1) % n]
        cur_in = cur[2] >= near_z
        nxt_in = nxt[2] >= near_z
        if cur_in:
            out.append(cur)
            if not nxt_in:
                t = (near_z - cur[2]) / (nxt[2] - cur[2])
                out.append((cur[0] + (nxt[0] - cur[0]) * t, cur[1] + (nxt[1] - cur[1]) * t, near_z))
        elif nxt_in:
            t = (near_z - cur[2]) / (nxt[2] - cur[2])
            out.append((cur[0] + (nxt[0] - cur[0]) * t, cur[1] + (nxt[1] - cur[1]) * t, near_z))
    return out


class Camera3D:
    """Smoothly interpolating 3D camera with basis vectors and perspective projection."""

    MODES = ("DIORAMA", "CHASE", "CORNER")

    def __init__(self):
        self.mode_idx = 0
        self.pos = [0.0, 180.0, 1080.0]
        self.target = [0.0, 20.0, 10.0]
        self.up_hint = [0.0, -1.0, 0.0]
        self.fov = 920.0

        self.right = (1.0, 0.0, 0.0)
        self.up = (0.0, -1.0, 0.0)
        self.forward = (0.0, 0.0, -1.0)
        self.cx_mid = BASE_WIDTH * 0.5
        self.cy_mid = BASE_HEIGHT * 0.50

        self._chase_yaw = -math.pi * 0.5
        self.rebuild_basis()

    @property
    def mode(self):
        return self.MODES[self.mode_idx]

    def cycle_mode(self):
        self.mode_idx = (self.mode_idx + 1) % len(self.MODES)
        return self.mode

    def snap_to_board(self, board, park=None):
        self._chase_yaw = board.yaw
        des_p, des_t, des_u, des_f = self._desired_pose(board, park)
        self.pos = list(des_p)
        self.target = list(des_t)
        self.up_hint = list(des_u)
        self.fov = des_f
        self.rebuild_basis()

    def _desired_pose(self, board, park=None):
        mode = self.mode
        is_downhill = bool(park is not None and getattr(park, "IS_DOWNHILL", False))
        if mode == "DIORAMA":
            if is_downhill:
                des_pos = (board.x * 0.25, board.y + 240.0, board.z + 780.0)
                des_tgt = (board.x * 0.20, board.y + 70.0, board.z - 25.0)
                des_up = (0.0, -1.0, 0.0)
                des_fov = 920.0
            else:
                # Matches the uploaded photo's overhead perspective looking down at the 24-pack tray on the ottoman
                des_pos = (board.x * 0.16, 175.0 + board.y * 0.16, 1090.0)
                des_tgt = (board.x * 0.10, 25.0 + board.y * 0.10, 12.0)
                des_up = (0.0, -1.0, 0.0)
                des_fov = 960.0
        elif mode == "CHASE":
            # Dynamic low skate cam behind the fingerboard
            fx = math.cos(self._chase_yaw)
            fy = math.sin(self._chase_yaw)
            des_pos = (board.x - fx * 225.0, board.y - fy * 225.0, max(55.0, board.z + 118.0))
            des_tgt = (board.x + fx * 110.0, board.y + fy * 110.0, board.z + 18.0)
            des_up = (0.0, 0.0, 1.0)
            des_fov = 760.0
        else:  # CORNER
            if is_downhill:
                des_pos = (380.0 + board.x * 0.15, board.y + 410.0, max(120.0, board.z + 240.0))
                des_tgt = (board.x * 0.45, board.y + 40.0, board.z + 10.0)
                des_up = (0.0, 0.0, 1.0)
                des_fov = 820.0
            else:
                # Skate-video low corner cam near bottom-right looking across the ramp & airplane
                des_pos = (395.0 + board.x * 0.15, 515.0 + board.y * 0.12, 235.0)
                des_tgt = (board.x * 0.55 - 20.0, board.y * 0.55 - 35.0, board.z * 0.5 + 32.0)
                des_up = (0.0, 0.0, 1.0)
                des_fov = 820.0
        return des_pos, des_tgt, des_up, des_fov

    def update(self, dt, board, park=None):
        # Smoothly follow travel yaw in chase cam
        diff = board.yaw - self._chase_yaw
        while diff > math.pi:
            diff -= 2.0 * math.pi
        while diff < -math.pi:
            diff += 2.0 * math.pi
        self._chase_yaw += diff * min(1.0, dt * 4.5)

        des_p, des_t, des_u, des_f = self._desired_pose(board, park)
        k = min(1.0, dt * 8.5)
        for i in range(3):
            self.pos[i] += (des_p[i] - self.pos[i]) * k
            self.target[i] += (des_t[i] - self.target[i]) * k
            self.up_hint[i] += (des_u[i] - self.up_hint[i]) * k
        self.fov += (des_f - self.fov) * k
        self.rebuild_basis()

    def rebuild_basis(self):
        fwd = _vec_norm(_vec_sub(self.target, self.pos))
        uh = _vec_norm(self.up_hint)
        # In (East=+X, South=+Y, Up=+Z), cross(up_hint, fwd) points screen-right
        right = _vec_norm(_vec_cross(uh, fwd))
        up = _vec_norm(_vec_cross(fwd, right))
        self.forward = fwd
        self.right = right
        self.up = up

    def world_to_cam(self, pt):
        dx = pt[0] - self.pos[0]
        dy = pt[1] - self.pos[1]
        dz = pt[2] - self.pos[2]
        return (
            dx * self.right[0] + dy * self.right[1] + dz * self.right[2],
            dx * self.up[0] + dy * self.up[1] + dz * self.up[2],
            dx * self.forward[0] + dy * self.forward[1] + dz * self.forward[2],
        )

    def project_cam(self, cam_pt):
        inv_z = self.fov / cam_pt[2]
        return (self.cx_mid + cam_pt[0] * inv_z, self.cy_mid - cam_pt[1] * inv_z)

    def project_world(self, pt):
        c = self.world_to_cam(pt)
        if c[2] < 16.0:
            return None
        inv_z = self.fov / c[2]
        return (self.cx_mid + c[0] * inv_z, self.cy_mid - c[1] * inv_z, c[2])

    def screen_drag_to_world_xy(self, sx_dx, sx_dy):
        """Convert 2D screen drag vector into horizontal world (wx, wy) direction."""
        # Screen right maps along self.right[:2]; screen up (-sy) maps along self.up[:2]
        rx, ry = self.right[0], self.right[1]
        ux, uy = self.up[0], self.up[1]
        # Fallback if camera looks straight down or nearly vertical
        wx = rx * sx_dx - ux * sx_dy
        wy = ry * sx_dx - uy * sx_dy
        return wx, wy


class ParkRenderer3D:
    """Renders the Snaking Hangers diorama, Tech Deck, gates, shadows, and particles."""

    LIGHT_DIR = _vec_norm((-0.36, -0.44, 0.82))

    def __init__(self):
        self.label_font_cache = {}
        self.shadow_surf = None
        self.bg_cache = {}

    def _get_bg(self, w, h, colors):
        key = (w, h, colors)
        surf = self.bg_cache.get(key)
        if surf is None:
            surf = pygame.Surface((w, h))
            c_top, c_bot = colors
            for y in range(0, h, 8):
                t = y / float(max(1, h))
                pygame.draw.rect(surf, lerp_color(c_top, c_bot, min(1.0, t * 1.15)), (0, y, w, 8))
            self.bg_cache[key] = surf
        return surf

    def _ensure_shadow_surf(self, w, h):
        if self.shadow_surf is None or self.shadow_surf.get_size() != (w, h):
            self.shadow_surf = pygame.Surface((w, h), pygame.SRCALPHA)
        return self.shadow_surf

    def _get_label_font(self, size):
        f = self.label_font_cache.get(size)
        if f is None:
            f = CachedFont(pygame.font.Font(None, size))
            self.label_font_cache[size] = f
        return f

    def _shade_color(self, pts, base_col, do_shade):
        if not do_shade or len(pts) < 3:
            return base_col
        e1 = _vec_sub(pts[1], pts[0])
        e2 = _vec_sub(pts[2], pts[0])
        n = _vec_norm(_vec_cross(e1, e2))
        # Ensure normal faces outward/upward consistently against light
        ndotl = abs(_vec_dot(n, self.LIGHT_DIR))
        bright = 0.56 + 0.44 * ndotl
        return (
            max(0, min(255, int(base_col[0] * bright))),
            max(0, min(255, int(base_col[1] * bright))),
            max(0, min(255, int(base_col[2] * bright))),
        )

    def _draw_poly_3d(self, surface, cam, pts, color, outline=None):
        cam_pts = [cam.world_to_cam(p) for p in pts]
        clipped = _clip_poly_near(cam_pts, 18.0)
        if len(clipped) < 3:
            return
        scr = [cam.project_cam(c) for c in clipped]
        pygame.draw.polygon(surface, color, scr)
        if outline is not None:
            pygame.draw.polygon(surface, outline, scr, 1)

    def _draw_line_3d(self, surface, cam, p1, p2, color, width=2):
        c1 = cam.world_to_cam(p1)
        c2 = cam.world_to_cam(p2)
        if c1[2] < 18.0 and c2[2] < 18.0:
            return
        if c1[2] < 18.0:
            t = (18.0 - c1[2]) / (c2[2] - c1[2])
            c1 = (c1[0] + (c2[0] - c1[0]) * t, c1[1] + (c2[1] - c1[1]) * t, 18.0)
        elif c2[2] < 18.0:
            t = (18.0 - c2[2]) / (c1[2] - c2[2])
            c2 = (c2[0] + (c1[0] - c2[0]) * t, c2[1] + (c1[1] - c2[1]) * t, 18.0)
        s1 = cam.project_cam(c1)
        s2 = cam.project_cam(c2)
        pygame.draw.line(surface, color, s1, s2, max(1, int(width)))

    def _board_faces(self, board):
        """Generate 3D faces for the curved Tech Deck fingerboard, trucks, and wheels."""
        yaw_tot = board.yaw + board.visual_yaw_off
        cy, sy = math.cos(yaw_tot), math.sin(yaw_tot)
        cp, sp = math.cos(board.pitch), math.sin(board.pitch)
        cr, sr = math.cos(board.roll), math.sin(board.roll)

        # Orthonormal local axes (u=lengthwise forward, v=right edge, w=deck normal up)
        def to_world(lu, lv, lw):
            # Roll around u (board lengthwise axis)
            lv1 = lv * cr - lw * sr
            lw1 = lv * sr + lw * cr
            # Pitch around v (nose/tail pop)
            lu2 = lu * cp - lw1 * sp
            lw2 = lu * sp + lw1 * cp
            # Yaw around Z
            wx = board.x + lu2 * cy - lv1 * sy
            wy = board.y + lu2 * sy + lv1 * cy
            wz = board.z + 9.0 + lw2
            return (wx, wy, wz)

        faces = []
        # Deck slices along lengthwise axis u (with raised nose & tail kick!)
        slices = [
            (-45.0, 9.0, 7.2),
            (-36.0, 14.5, 4.2),
            (-24.0, 15.0, 0.4),
            (0.0, 15.0, 0.0),
            (24.0, 15.0, 0.4),
            (36.0, 14.5, 4.2),
            (45.0, 9.0, 7.2),
        ]
        # 4 wheels underneath (u = +-24, v = +-11, w = -5.5)
        wheel_col = (242, 238, 224)
        truck_col = (182, 188, 198)
        for ax_u in (-24.0, 24.0):
            # Silver axle bar
            p_l = to_world(ax_u, -13.0, -5.0)
            p_r = to_world(ax_u, 13.0, -5.0)
            p_l2 = to_world(ax_u + 3.0, -13.0, -2.5)
            p_r2 = to_world(ax_u + 3.0, 13.0, -2.5)
            faces.append(([p_l, p_r, p_r2, p_l2], truck_col, False))
            for wy_s in (-11.5, 11.5):
                w_pts = [
                    to_world(ax_u - 4.2, wy_s - 2.6, -7.8),
                    to_world(ax_u + 4.2, wy_s - 2.6, -7.8),
                    to_world(ax_u + 4.2, wy_s + 2.6, -7.8),
                    to_world(ax_u - 4.2, wy_s + 2.6, -7.8),
                ]
                w_top = [
                    to_world(ax_u - 4.2, wy_s - 2.6, -2.5),
                    to_world(ax_u + 4.2, wy_s - 2.6, -2.5),
                    to_world(ax_u + 4.2, wy_s + 2.6, -2.5),
                    to_world(ax_u - 4.2, wy_s + 2.6, -2.5),
                ]
                faces.append((w_pts, (210, 204, 190), False))
                faces.append((w_top, wheel_col, False))

        # Maple wood bottom & rim + Black Tech Deck grip tape top
        grip_col = (26, 28, 32)
        ply_col = (198, 158, 108)
        for i in range(len(slices) - 1):
            u0, hw0, kz0 = slices[i]
            u1, hw1, kz1 = slices[i + 1]
            t0 = [to_world(u0, -hw0, kz0 + 2.2), to_world(u0, hw0, kz0 + 2.2), to_world(u1, hw1, kz1 + 2.2), to_world(u1, -hw1, kz1 + 2.2)]
            b0 = [to_world(u0, -hw0, kz0), to_world(u0, hw0, kz0), to_world(u1, hw1, kz1), to_world(u1, -hw1, kz1)]
            faces.append((b0, ply_col, True))
            faces.append(([b0[0], t0[0], t0[3], b0[3]], ply_col, True))
            faces.append(([b0[1], b0[2], t0[2], t0[1]], ply_col, True))
            faces.append((t0, grip_col, True))

        # Nose & tail graphic badge on grip tape (white stylized stripe like TECH DECK logo!)
        badge = [
            to_world(-12.0, -7.5, 2.7),
            to_world(12.0, -7.5, 2.7),
            to_world(12.0, 7.5, 2.7),
            to_world(-12.0, 7.5, 2.7),
        ]
        faces.append((badge, (236, 240, 244), False))
        # Inner black bar inside logo badge
        badge_in = [
            to_world(-7.0, -4.0, 2.9),
            to_world(7.0, -4.0, 2.9),
            to_world(7.0, 4.0, 2.9),
            to_world(-7.0, 4.0, 2.9),
        ]
        faces.append((badge_in, (32, 35, 42), False))
        return faces

    def render(self, surface, park, board, cam, t_sec, active_gate_idx=0, show_gates=False, finger_points=None):
        """Render the complete 3D park, board, gates, shadows, and touch points."""
        sw, sh = surface.get_size()
        cam.cx_mid = sw * 0.5
        cam.cy_mid = sh * 0.5
        colors = getattr(park, "BACKDROP_COLORS", ((176, 166, 150), (118, 82, 48)))
        surface.blit(self._get_bg(sw, sh, colors), (0, 0))

        # 1. Hardwood floor planks + plank seam lines (strictly below ottoman!)
        for pts, col in park.static_ground_polys:
            self._draw_poly_3d(surface, cam, pts, col)
        for p1, p2, col, width in park.static_lines:
            if p1[2] < -40.0 and p2[2] < -40.0:
                self._draw_line_3d(surface, cam, p1, p2, col, width)

        # 2. Separate base (ottoman / tray base Z <= 0.5) from raised obstacles (Z > 0.5)
        base_items = []
        fg_items = []
        for pts, col, do_shade in park.static_3d_faces:
            cam_pts = [cam.world_to_cam(p) for p in pts]
            clipped = _clip_poly_near(cam_pts, 18.0)
            if len(clipped) < 3:
                continue
            avg_z = sum(c[2] for c in clipped) / len(clipped)
            shaded = self._shade_color(pts, col, do_shade)
            if max(p[2] for p in pts) <= 0.5:
                base_items.append((avg_z, clipped, shaded))
            else:
                fg_items.append((avg_z, clipped, shaded, None))

        base_items.sort(key=lambda item: item[0], reverse=True)
        for _, clipped, col in base_items:
            pygame.draw.polygon(surface, col, [cam.project_cam(c) for c in clipped])

        # Ottoman white double-stitching lines (drawn above ottoman, strictly below tray!)
        for p1, p2, col, width in park.static_lines:
            if -40.0 <= p1[2] < -5.0 and -40.0 <= p2[2] < -5.0:
                self._draw_line_3d(surface, cam, p1, p2, col, width)

        # 3. Floor decals & tray ink art (blue border, tape strips, Bird-Beak sheet)
        for pts, col in park.static_decals:
            self._draw_poly_3d(surface, cam, pts, col)
        for p1, p2, col, width in park.static_lines:
            if -5.0 <= p1[2] <= 2.0 and -5.0 <= p2[2] <= 2.0:
                self._draw_line_3d(surface, cam, p1, p2, col, width)

        # 4. Dynamic Board Contact Shadow on surface beneath board
        gz, _, _, _, _ = park.surface_info(board.x, board.y, board.z)
        air_h = max(0.0, board.z - gz)
        sh_scale = max(0.45, 1.0 - air_h / 260.0)
        sh_alpha = max(35, int(145 - air_h * 0.55))
        cy_b, sy_b = math.cos(board.yaw + board.visual_yaw_off), math.sin(board.yaw + board.visual_yaw_off)
        shadow_in_sort = bool(getattr(park, "SHADOW_IN_SORT", False))
        if shadow_in_sort:
            sh_world = []
            for lu, lv in ((-44.0, -14.0), (44.0, -14.0), (44.0, 14.0), (-44.0, 14.0)):
                wx = board.x + (lu * cy_b - lv * sy_b) * sh_scale
                wy = board.y + (lu * sy_b + lv * cy_b) * sh_scale
                sh_world.append(cam.world_to_cam((wx, wy, gz + 2.8)))
            sh_clip = _clip_poly_near(sh_world, 18.0)
            if len(sh_clip) >= 3:
                avg_z = sum(c[2] for c in sh_clip) / len(sh_clip) - 3.5
                fg_items.append((avg_z, sh_clip, (10, 12, 16, sh_alpha), None))
        else:
            sh_pts = []
            for lu, lv in ((-44.0, -14.0), (44.0, -14.0), (44.0, 14.0), (-44.0, 14.0)):
                wx = board.x + (lu * cy_b - lv * sy_b) * sh_scale
                wy = board.y + (lu * sy_b + lv * cy_b) * sh_scale
                c = cam.world_to_cam((wx, wy, gz + 1.4))
                if c[2] >= 18.0:
                    sh_pts.append(cam.project_cam(c))
            if len(sh_pts) >= 3:
                sh_surf = self._ensure_shadow_surf(sw, sh)
                sh_surf.fill((0, 0, 0, 0))
                pygame.draw.polygon(sh_surf, (10, 12, 16, sh_alpha), sh_pts)
                surface.blit(sh_surf, (0, 0))

        # 5. Collect lid decals, translucent glass, dynamic props, & Tech Deck board into unified painter's sort
        for pts, col in park.lid_decals:
            cam_pts = [cam.world_to_cam(p) for p in pts]
            clipped = _clip_poly_near(cam_pts, 18.0)
            if len(clipped) >= 3:
                # Bias (-3.0) sits cleanly atop red canister lid while staying under board (-6.0)
                avg_z = sum(c[2] for c in clipped) / len(clipped) - 3.0
                fg_items.append((avg_z, clipped, col, None))

        for pts, col_rgba, edge_rgba in getattr(park, "static_glass_faces", ()):
            cam_pts = [cam.world_to_cam(p) for p in pts]
            clipped = _clip_poly_near(cam_pts, 18.0)
            if len(clipped) >= 3:
                avg_z = sum(c[2] for c in clipped) / len(clipped)
                fg_items.append((avg_z, clipped, col_rgba, edge_rgba))

        for pts, col, do_shade in park.dynamic_plane_faces(t_sec):
            cam_pts = [cam.world_to_cam(p) for p in pts]
            clipped = _clip_poly_near(cam_pts, 18.0)
            if len(clipped) >= 3:
                avg_z = sum(c[2] for c in clipped) / len(clipped) - 1.5
                fg_items.append((avg_z, clipped, self._shade_color(pts, col, do_shade), None))

        for pts, col, do_shade in self._board_faces(board):
            cam_pts = [cam.world_to_cam(p) for p in pts]
            clipped = _clip_poly_near(cam_pts, 18.0)
            if len(clipped) >= 3:
                avg_z = sum(c[2] for c in clipped) / len(clipped) - 6.0
                fg_items.append((avg_z, clipped, self._shade_color(pts, col, do_shade), None))

        fg_items.sort(key=lambda item: item[0], reverse=True)
        for _, clipped, col, edge_col in fg_items:
            scr = [cam.project_cam(c) for c in clipped]
            if len(col) == 4:
                xs = [p[0] for p in scr]
                ys = [p[1] for p in scr]
                bx0 = max(0, int(min(xs)) - 2)
                by0 = max(0, int(min(ys)) - 2)
                bx1 = min(sw, int(max(xs)) + 3)
                by1 = min(sh, int(max(ys)) + 3)
                if bx1 > bx0 and by1 > by0:
                    sh_surf = self._ensure_shadow_surf(sw, sh)
                    clip_r = pygame.Rect(bx0, by0, bx1 - bx0, by1 - by0)
                    sh_surf.set_clip(clip_r)
                    sh_surf.fill((0, 0, 0, 0), clip_r)
                    pygame.draw.polygon(sh_surf, col, scr)
                    if edge_col is not None:
                        pygame.draw.polygon(sh_surf, edge_col, scr, 2)
                    sh_surf.set_clip(None)
                    surface.blit(sh_surf, clip_r, clip_r)
            else:
                pygame.draw.polygon(surface, col, scr)

        # 6. Raised vector lines (flame stick red-marker scribbles)
        for p1, p2, col, width in park.static_lines:
            if p1[2] > 2.0 or p2[2] > 2.0:
                self._draw_line_3d(surface, cam, p1, p2, col, width)

        # 7. Authentic 3D surface labels ('Ramp for finger boarding', '24 PACK', etc.)
        for lbl in park.static_labels:
            proj = cam.project_world(lbl["pos"])
            if proj is None:
                continue
            sx, sy, depth = proj
            ang = 0.0
            ldir = lbl.get("dir")
            if ldir is not None:
                p2 = (lbl["pos"][0] + ldir[0] * 40.0, lbl["pos"][1] + ldir[1] * 40.0, lbl["pos"][2] + ldir[2] * 40.0)
                proj2 = cam.project_world(p2)
                if proj2 is not None:
                    ang = -math.degrees(math.atan2(proj2[1] - sy, proj2[0] - sx))
            scale = max(0.45, min(1.5, 920.0 / depth))
            fsize = max(12, int(lbl["size"] * scale))
            txt_surf = self._get_label_font(fsize).render(lbl["text"], True, lbl["color"])
            if abs(ang) > 1.5:
                txt_surf = pygame.transform.rotate(txt_surf, ang)
            surface.blit(txt_surf, txt_surf.get_rect(center=(int(sx), int(sy))))

        # 8. Snake Run slalom gates (draw active + next-up gate for crisp visual clarity)
        if show_gates:
            next_preview_idx = (active_gate_idx + 1) % len(park.snake_gates)
            for g in park.snake_gates:
                if g["id"] not in (active_gate_idx, next_preview_idx):
                    continue
                gx, gy, gz = g["pos"]
                is_next = g["id"] == active_gate_idx
                rad = g["r"]
                ring_col = (56, 238, 255) if is_next else (120, 145, 175)
                pulse = 1.0 + (0.10 * math.sin(t_sec * 7.0) if is_next else 0.0)
                segs = 16
                prev_pt = None
                first_pt = None
                z_ring = gz + (math.sin(t_sec * 4.0) * 6.0 if is_next else 0.0)
                for i in range(segs):
                    a = (2.0 * math.pi * i) / segs
                    pt = (gx + math.cos(a) * rad * pulse, gy + math.sin(a) * rad * pulse, z_ring)
                    if prev_pt is not None:
                        self._draw_line_3d(surface, cam, prev_pt, pt, ring_col, 4 if is_next else 2)
                    else:
                        first_pt = pt
                    prev_pt = pt
                if prev_pt and first_pt:
                    self._draw_line_3d(surface, cam, prev_pt, first_pt, ring_col, 4 if is_next else 2)

                if is_next:
                    self._draw_line_3d(surface, cam, (gx, gy, gz - 12.0), (gx, gy, gz + 54.0), (255, 224, 96), 3)
                    gp = cam.project_world((gx, gy, gz + 64.0))
                    if gp:
                        lbl_s = self._get_label_font(22).render(f"GATE {g['id'] + 1}: {g['name']}", True, (255, 240, 130))
                        surface.blit(lbl_s, lbl_s.get_rect(center=(int(gp[0]), int(gp[1]))))

        # 9. Floating 3D particles
        for p in board.particles:
            proj = cam.project_world((p.x, p.y, p.z))
            if proj is None:
                continue
            sx, sy, depth = proj
            r = max(2, int(p.size * (820.0 / depth) * (p.life / p.max_life)))
            pygame.draw.circle(surface, p.color, (int(sx), int(sy)), r)

        # 10. Active finger touch indicators (Touchgrind tactile finger pads!)
        if finger_points:
            pad_dot = (255, 198, 68) if getattr(board, "lefty_stance", False) else (70, 225, 255)
            for fx, fy in finger_points:
                pygame.draw.circle(surface, (255, 255, 255), (int(fx), int(fy)), 26, 3)
                pygame.draw.circle(surface, pad_dot, (int(fx), int(fy)), 12)
