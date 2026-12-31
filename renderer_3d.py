"""Fast pure-Pygame 3D software renderer for 'Snaking Hangers'.

Supports smooth transitions between:
- DIORAMA: Overhead-angled 3D view faithful to the physical tray photo
- CHASE: Low dynamic behind-the-board skate cam
- CORNER: Low angled skate-video corner cam
"""

import math
import pygame

try:
    import pygame.gfxdraw as _gfxdraw
except Exception:
    _gfxdraw = None

from park_snaking_hangers import rot_z
from ui_helpers import BASE_HEIGHT, BASE_WIDTH, IS_ANDROID, CachedFont, lerp_color, match_alpha_surface

_USE_GFXDRAW = bool(IS_ANDROID and _gfxdraw is not None)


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


def _clip_poly_2d(pts, sw, sh):
    """Clip a 2D polygon against screen bounds [-2, sw+2] x [-2, sh+2] (Sutherland-Hodgman)."""
    if len(pts) < 3:
        return None
    lo_x, hi_x = -2.0, sw + 2.0
    lo_y, hi_y = -2.0, sh + 2.0
    min_x = max_x = pts[0][0]
    min_y = max_y = pts[0][1]
    for x, y in pts[1:]:
        if x < min_x:
            min_x = x
        elif x > max_x:
            max_x = x
        if y < min_y:
            min_y = y
        elif y > max_y:
            max_y = y
    if max_x < lo_x or min_x > hi_x or max_y < lo_y or min_y > hi_y:
        return None
    if min_x >= lo_x and max_x <= hi_x and min_y >= lo_y and max_y <= hi_y:
        return pts

    edges = []
    if min_x < lo_x:
        edges.append((0, 1.0, lo_x))
    if max_x > hi_x:
        edges.append((0, -1.0, hi_x))
    if min_y < lo_y:
        edges.append((1, 1.0, lo_y))
    if max_y > hi_y:
        edges.append((1, -1.0, hi_y))

    res = pts
    for axis, sign, bound in edges:
        sb = bound * sign
        out = []
        ax, ay = res[-1]
        a_in = (ax if axis == 0 else ay) * sign >= sb
        for bx, by in res:
            b_in = (bx if axis == 0 else by) * sign >= sb
            if b_in != a_in:
                if axis == 0:
                    t = (bound - ax) / (bx - ax)
                    out.append((bound, ay + (by - ay) * t))
                else:
                    t = (bound - ay) / (by - ay)
                    out.append((ax + (bx - ax) * t, bound))
            if b_in:
                out.append((bx, by))
            ax, ay, a_in = bx, by, b_in
        if len(out) < 3:
            return None
        res = out
    return res


def _clip_line_2d(x1, y1, x2, y2, sw, sh):
    """Clip a 2D segment against screen bounds [-2, sw+2] x [-2, sh+2] (Liang-Barsky)."""
    lo_x, hi_x = -2.0, sw + 2.0
    lo_y, hi_y = -2.0, sh + 2.0
    if (x1 >= lo_x and x1 <= hi_x and y1 >= lo_y and y1 <= hi_y
            and x2 >= lo_x and x2 <= hi_x and y2 >= lo_y and y2 <= hi_y):
        return x1, y1, x2, y2
    dx = x2 - x1
    dy = y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - lo_x), (dx, hi_x - x1), (-dy, y1 - lo_y), (dy, hi_y - y1)):
        if p == 0.0:
            if q < 0.0:
                return None
        else:
            r = q / p
            if p < 0.0:
                if r > t1:
                    return None
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return None
                if r < t1:
                    t1 = r
    return x1 + t0 * dx, y1 + t0 * dy, x1 + t1 * dx, y1 + t1 * dy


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
        self.rotated_label_cache = {}
        self.shadow_surf = None
        self.bg_cache = {}
        self.park_cache = {}
        self.stereo_surfs = {}
        self._rg_lut = [{}, {}]

    @staticmethod
    def _rg_tint_color(col, eye_channel):
        """Map RGB(A) color to balanced monochrome Red (Left=0) or Green (Right=1) luminance."""
        lum = min(255, int((col[0] * 0.30 + col[1] * 0.59 + col[2] * 0.11) * 1.05))
        if eye_channel == 0:
            return (lum, 0, 0, col[3]) if len(col) == 4 else (lum, 0, 0)
        return (0, lum, 0, col[3]) if len(col) == 4 else (0, lum, 0)

    def _tint_fast(self, col, eye_channel):
        lut = self._rg_lut[eye_channel]
        c = lut.get(col)
        if c is None:
            if len(lut) > 4096:
                lut.clear()
            c = self._rg_tint_color(col, eye_channel)
            lut[col] = c
        return c

    def _get_bg(self, w, h, colors, surface, eye_channel=None):
        masks = surface.get_masks() if surface.get_bitsize() == 32 else None
        key = (w, h, colors, masks, eye_channel)
        surf = self.bg_cache.get(key)
        if surf is None:
            if masks and masks != (0, 0, 0, 0):
                surf = pygame.Surface((w, h), 0, 32, masks=masks)
            else:
                surf = pygame.Surface((w, h)).convert()
            c_top, c_bot = colors
            if eye_channel is not None:
                c_top = self._rg_tint_color(c_top, eye_channel)
                c_bot = self._rg_tint_color(c_bot, eye_channel)
            for y in range(0, h, 8):
                t = y / float(max(1, h))
                pygame.draw.rect(surf, lerp_color(c_top, c_bot, min(1.0, t * 1.15)), (0, y, w, 8))
            self.bg_cache[key] = surf
        return surf

    def _ensure_shadow_surf(self, w, h, surface):
        masks = surface.get_masks() if surface.get_bitsize() == 32 else None
        if self.shadow_surf is None or self.shadow_surf.get_size() != (w, h) or getattr(self, "_sh_masks", None) != masks:
            if masks and len(masks) == 4 and masks[3] != 0:
                self.shadow_surf = pygame.Surface((w, h), pygame.SRCALPHA, 32, masks=masks)
            else:
                s = pygame.Surface((w, h), pygame.SRCALPHA)
                try:
                    s = s.convert_alpha()
                except Exception:
                    pass
                self.shadow_surf = s
            self._sh_masks = masks
        return self.shadow_surf

    def _get_label_font(self, size):
        qsize = max(12, (int(size) // 2) * 2)
        f = self.label_font_cache.get(qsize)
        if f is None:
            f = CachedFont(pygame.font.Font(None, qsize))
            self.label_font_cache[qsize] = f
        return f, qsize

    def _get_static_cache(self, park):
        key = (id(park), len(park.static_3d_faces))
        cached = self.park_cache.get(key)
        if cached is not None:
            return cached

        ground_items = list(park.static_ground_polys)
        static_base = []
        static_fg = []
        for pts, col, do_shade in park.static_3d_faces:
            shaded = self._shade_color(pts, col, do_shade)
            if max(p[2] for p in pts) <= 0.5:
                static_base.append((pts, shaded))
            else:
                static_fg.append((pts, shaded))

        floor_lines = []
        mid_lines = []
        decal_lines = []
        raised_lines = []
        for p1, p2, col, width in park.static_lines:
            z1, z2 = p1[2], p2[2]
            if z1 < -40.0 and z2 < -40.0:
                floor_lines.append((p1, p2, col, width))
            elif -40.0 <= z1 < -5.0 and -40.0 <= z2 < -5.0:
                mid_lines.append((p1, p2, col, width))
            elif -5.0 <= z1 <= 2.0 and -5.0 <= z2 <= 2.0:
                decal_lines.append((p1, p2, col, width))
            if z1 > 2.0 or z2 > 2.0:
                raised_lines.append((p1, p2, col, width))

        cached = {
            "ground": ground_items,
            "base": static_base,
            "fg": static_fg,
            "floor_lines": floor_lines,
            "mid_lines": mid_lines,
            "decal_lines": decal_lines,
            "raised_lines": raised_lines,
            "decals": list(park.static_decals),
            "lid_decals": list(park.lid_decals),
            "glass": list(getattr(park, "static_glass_faces", ())),
        }
        self.park_cache.clear()
        self.park_cache[key] = cached
        return cached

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

    def render(
        self,
        surface,
        park,
        board,
        cam,
        t_sec,
        active_gate_idx=0,
        show_gates=False,
        finger_points=None,
        stereo_offset=0.0,
        frustum_shift=0.0,
        eye_channel=None,
    ):
        """Render the complete 3D park, board, gates, shadows, and touch points."""
        sw, sh = surface.get_size()
        eff_scale = sw / float(BASE_WIDTH)
        cxm = sw * 0.5 + frustum_shift
        cym = sh * 0.5
        fov = cam.fov * eff_scale
        if eye_channel is None:
            cam.cx_mid = cxm
            cam.cy_mid = cym

        rx, ry, rz = cam.right
        ux, uy, uz = cam.up
        fx, fy, fz = cam.forward
        px = cam.pos[0] + rx * stereo_offset
        py = cam.pos[1] + ry * stereo_offset
        pz = cam.pos[2] + rz * stereo_offset

        colors = getattr(park, "BACKDROP_COLORS", ((176, 166, 150), (118, 82, 48)))
        surface.blit(self._get_bg(sw, sh, colors, surface, eye_channel=eye_channel), (0, 0))

        scache = self._get_static_cache(park)
        tint_col = (lambda c: self._tint_fast(c, eye_channel)) if eye_channel is not None else None
        draw_poly = pygame.draw.polygon
        if _USE_GFXDRAW:
            gfxd_fill = _gfxdraw.filled_polygon

            def fill_poly(surf, col, pts):
                gfxd_fill(surf, [(int(x + 0.5), int(y + 0.5)) for x, y in pts], col)
        else:
            fill_poly = draw_poly
        draw_line = pygame.draw.line

        def project_poly(pts):
            c_pts = []
            min_cz = 1e9
            max_cz = -1e9
            z_sum = 0.0
            for vx, vy, vz in pts:
                dx = vx - px
                dy = vy - py
                dz = vz - pz
                cx = dx * rx + dy * ry + dz * rz
                cy = dx * ux + dy * uy + dz * uz
                cz = dx * fx + dy * fy + dz * fz
                c_pts.append((cx, cy, cz))
                if cz < min_cz:
                    min_cz = cz
                if cz > max_cz:
                    max_cz = cz
                z_sum += cz
            if max_cz < 18.0:
                return None, 0.0
            if min_cz >= 18.0:
                scr = [(cxm + cx * (fov / cz), cym - cy * (fov / cz)) for cx, cy, cz in c_pts]
                clipped_2d = _clip_poly_2d(scr, sw, sh)
                if clipped_2d is None:
                    return None, 0.0
                return clipped_2d, z_sum / len(c_pts)
            clipped = _clip_poly_near(c_pts, 18.0)
            if len(clipped) < 3:
                return None, 0.0
            scr = [(cxm + cx * (fov / cz), cym - cy * (fov / cz)) for cx, cy, cz in clipped]
            clipped_2d = _clip_poly_2d(scr, sw, sh)
            if clipped_2d is None:
                return None, 0.0
            avg_z = sum(c[2] for c in clipped) / len(clipped)
            return clipped_2d, avg_z

        def draw_line_fast(p1, p2, col, width):
            dx1, dy1, dz1 = p1[0] - px, p1[1] - py, p1[2] - pz
            dx2, dy2, dz2 = p2[0] - px, p2[1] - py, p2[2] - pz
            c1z = dx1 * fx + dy1 * fy + dz1 * fz
            c2z = dx2 * fx + dy2 * fy + dz2 * fz
            if c1z < 18.0 and c2z < 18.0:
                return
            c1x = dx1 * rx + dy1 * ry + dz1 * rz
            c1y = dx1 * ux + dy1 * uy + dz1 * uz
            c2x = dx2 * rx + dy2 * ry + dz2 * rz
            c2y = dx2 * ux + dy2 * uy + dz2 * uz
            if c1z < 18.0:
                t = (18.0 - c1z) / (c2z - c1z)
                c1x += (c2x - c1x) * t
                c1y += (c2y - c1y) * t
                c1z = 18.0
            elif c2z < 18.0:
                t = (18.0 - c2z) / (c1z - c2z)
                c2x += (c1x - c2x) * t
                c2y += (c1y - c2y) * t
                c2z = 18.0
            inv1 = fov / c1z
            inv2 = fov / c2z
            seg = _clip_line_2d(cxm + c1x * inv1, cym - c1y * inv1, cxm + c2x * inv2, cym - c2y * inv2, sw, sh)
            if seg is None:
                return
            draw_line(
                surface,
                tint_col(col) if tint_col else col,
                (seg[0], seg[1]),
                (seg[2], seg[3]),
                max(1, int(width * eff_scale)),
            )

        # 1. Hardwood floor planks + plank seam lines (strictly below ottoman!)
        for pts, col in scache["ground"]:
            scr, _ = project_poly(pts)
            if scr is not None:
                fill_poly(surface, tint_col(col) if tint_col else col, scr)
        for p1, p2, col, width in scache["floor_lines"]:
            draw_line_fast(p1, p2, col, width)

        # 2. Static base (ottoman / tray base Z <= 0.5) & foreground faces (already pre-shaded!)
        base_items = []
        fg_items = []
        for pts, shaded in scache["base"]:
            scr, avg_z = project_poly(pts)
            if scr is not None:
                base_items.append((avg_z, scr, shaded))
        for pts, shaded in scache["fg"]:
            scr, avg_z = project_poly(pts)
            if scr is not None:
                fg_items.append((avg_z, scr, shaded, None))

        base_items.sort(key=lambda item: item[0], reverse=True)
        for _, scr, col in base_items:
            fill_poly(surface, tint_col(col) if tint_col else col, scr)

        # Ottoman white double-stitching lines (drawn above ottoman, strictly below tray!)
        for p1, p2, col, width in scache["mid_lines"]:
            draw_line_fast(p1, p2, col, width)

        # 3. Floor decals & tray ink art (blue border, tape strips, Bird-Beak sheet)
        for pts, col in scache["decals"]:
            scr, _ = project_poly(pts)
            if scr is not None:
                fill_poly(surface, tint_col(col) if tint_col else col, scr)
        for p1, p2, col, width in scache["decal_lines"]:
            draw_line_fast(p1, p2, col, width)

        # 4. Dynamic Board Contact Shadow on surface beneath board
        gz, _, _, _, _ = park.surface_info(board.x, board.y, board.z)
        air_h = max(0.0, board.z - gz)
        sh_scale = max(0.45, 1.0 - air_h / 260.0)
        sh_alpha = max(35, int(145 - air_h * 0.55))
        sh_col = (10, 12, 16, sh_alpha)
        cy_b, sy_b = math.cos(board.yaw + board.visual_yaw_off), math.sin(board.yaw + board.visual_yaw_off)
        shadow_in_sort = bool(getattr(park, "SHADOW_IN_SORT", False))
        if shadow_in_sort:
            sh_pts_w = []
            for lu, lv in ((-44.0, -14.0), (44.0, -14.0), (44.0, 14.0), (-44.0, 14.0)):
                wx = board.x + (lu * cy_b - lv * sy_b) * sh_scale
                wy = board.y + (lu * sy_b + lv * cy_b) * sh_scale
                sh_pts_w.append((wx, wy, gz + 2.8))
            scr, avg_z = project_poly(sh_pts_w)
            if scr is not None:
                fg_items.append((avg_z - 3.5, scr, sh_col, None))
        else:
            sh_pts = []
            for lu, lv in ((-44.0, -14.0), (44.0, -14.0), (44.0, 14.0), (-44.0, 14.0)):
                wx = board.x + (lu * cy_b - lv * sy_b) * sh_scale
                wy = board.y + (lu * sy_b + lv * cy_b) * sh_scale
                dx, dy, dz = wx - px, wy - py, gz + 1.4 - pz
                cz = dx * fx + dy * fy + dz * fz
                if cz >= 18.0:
                    inv = fov / cz
                    sh_pts.append((cxm + (dx * rx + dy * ry + dz * rz) * inv, cym - (dx * ux + dy * uy + dz * uz) * inv))
            sh_pts = _clip_poly_2d(sh_pts, sw, sh) if len(sh_pts) >= 3 else None
            if sh_pts is not None:
                xs = [p[0] for p in sh_pts]
                ys = [p[1] for p in sh_pts]
                bx0 = max(0, int(min(xs)) - 2)
                by0 = max(0, int(min(ys)) - 2)
                bx1 = min(sw, int(max(xs)) + 3)
                by1 = min(sh, int(max(ys)) + 3)
                if bx1 > bx0 and by1 > by0:
                    sh_surf = self._ensure_shadow_surf(sw, sh, surface)
                    clip_r = pygame.Rect(bx0, by0, bx1 - bx0, by1 - by0)
                    sh_surf.set_clip(clip_r)
                    sh_surf.fill((0, 0, 0, 0), clip_r)
                    draw_poly(sh_surf, tint_col(sh_col) if tint_col else sh_col, sh_pts)
                    sh_surf.set_clip(None)
                    surface.blit(sh_surf, clip_r, clip_r)

        # 5. Collect lid decals, translucent glass, dynamic props, & Tech Deck board into unified painter's sort
        for pts, col in scache["lid_decals"]:
            scr, avg_z = project_poly(pts)
            if scr is not None:
                fg_items.append((avg_z - 3.0, scr, col, None))

        for pts, col_rgba, edge_rgba in scache["glass"]:
            scr, avg_z = project_poly(pts)
            if scr is not None:
                fg_items.append((avg_z, scr, col_rgba, edge_rgba))

        shade_fn = self._shade_color
        for pts, col, do_shade in park.dynamic_plane_faces(t_sec):
            scr, avg_z = project_poly(pts)
            if scr is not None:
                fg_items.append((avg_z - 1.5, scr, shade_fn(pts, col, do_shade), None))

        for pts, col, do_shade in self._board_faces(board):
            scr, avg_z = project_poly(pts)
            if scr is not None:
                fg_items.append((avg_z - 6.0, scr, shade_fn(pts, col, do_shade), None))

        fg_items.sort(key=lambda item: item[0], reverse=True)
        sh_surf = None
        for _, scr, col, edge_col in fg_items:
            dcol = tint_col(col) if tint_col else col
            if len(dcol) == 4:
                xs = [p[0] for p in scr]
                ys = [p[1] for p in scr]
                bx0 = max(0, int(min(xs)) - 2)
                by0 = max(0, int(min(ys)) - 2)
                bx1 = min(sw, int(max(xs)) + 3)
                by1 = min(sh, int(max(ys)) + 3)
                if bx1 > bx0 and by1 > by0:
                    if sh_surf is None:
                        sh_surf = self._ensure_shadow_surf(sw, sh, surface)
                    clip_r = pygame.Rect(bx0, by0, bx1 - bx0, by1 - by0)
                    sh_surf.set_clip(clip_r)
                    sh_surf.fill((0, 0, 0, 0), clip_r)
                    draw_poly(sh_surf, dcol, scr)
                    if edge_col is not None:
                        draw_poly(sh_surf, tint_col(edge_col) if tint_col else edge_col, scr, 2)
                    sh_surf.set_clip(None)
                    surface.blit(sh_surf, clip_r, clip_r)
            else:
                fill_poly(surface, dcol, scr)

        # 6. Raised vector lines (flame stick red-marker scribbles)
        for p1, p2, col, width in scache["raised_lines"]:
            draw_line_fast(p1, p2, col, width)

        # 7. Authentic 3D surface labels ('Ramp for finger boarding', '24 PACK', etc.)
        park_id = id(park)
        for lidx, lbl in enumerate(park.static_labels):
            lx, ly, lz = lbl["pos"]
            dx, dy, dz = lx - px, ly - py, lz - pz
            depth = dx * fx + dy * fy + dz * fz
            if depth < 16.0:
                continue
            inv = fov / depth
            sx = cxm + (dx * rx + dy * ry + dz * rz) * inv
            sy = cym - (dx * ux + dy * uy + dz * uz) * inv
            if sx < -220 or sx > sw + 220 or sy < -100 or sy > sh + 100:
                continue
            ang = 0.0
            ldir = lbl.get("dir")
            if ldir is not None:
                p2x = lx + ldir[0] * 40.0 - px
                p2y = ly + ldir[1] * 40.0 - py
                p2z = lz + ldir[2] * 40.0 - pz
                d2 = p2x * fx + p2y * fy + p2z * fz
                if d2 >= 16.0:
                    inv2 = fov / d2
                    sx2 = cxm + (p2x * rx + p2y * ry + p2z * rz) * inv2
                    sy2 = cym - (p2x * ux + p2y * uy + p2z * uz) * inv2
                    ang = -math.degrees(math.atan2(sy2 - sy, sx2 - sx))
            scale = eff_scale * max(0.45, min(1.5, 920.0 / depth))
            q_ang = int(round(ang / 3.0)) * 3 if abs(ang) > 1.5 else 0
            fnt, qsize = self._get_label_font(lbl["size"] * scale)
            rc_key = (park_id, lidx, qsize, q_ang, eye_channel)
            txt_surf = self.rotated_label_cache.get(rc_key)
            if txt_surf is None:
                if len(self.rotated_label_cache) > 420:
                    self.rotated_label_cache.clear()
                lcol = tint_col(lbl["color"]) if tint_col else lbl["color"]
                txt_surf = fnt.render(lbl["text"], True, lcol)
                if q_ang != 0:
                    txt_surf = match_alpha_surface(pygame.transform.rotate(txt_surf, q_ang))
                self.rotated_label_cache[rc_key] = txt_surf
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
                lw_ring = 4 if is_next else 2
                for i in range(segs):
                    a = (2.0 * math.pi * i) / segs
                    pt = (gx + math.cos(a) * rad * pulse, gy + math.sin(a) * rad * pulse, z_ring)
                    if prev_pt is not None:
                        draw_line_fast(prev_pt, pt, ring_col, lw_ring)
                    else:
                        first_pt = pt
                    prev_pt = pt
                if prev_pt and first_pt:
                    draw_line_fast(prev_pt, first_pt, ring_col, lw_ring)

                if is_next:
                    draw_line_fast((gx, gy, gz - 12.0), (gx, gy, gz + 54.0), (255, 224, 96), 3)
                    dx, dy, dz = gx - px, gy - py, gz + 64.0 - pz
                    gd = dx * fx + dy * fy + dz * fz
                    if gd >= 16.0:
                        inv = fov / gd
                        gsx = cxm + (dx * rx + dy * ry + dz * rz) * inv
                        gsy = cym - (dx * ux + dy * uy + dz * uz) * inv
                        if -200 <= gsx <= sw + 200 and -80 <= gsy <= sh + 80:
                            lbl_font, _ = self._get_label_font(max(12, 22 * eff_scale))
                            gcol = tint_col((255, 240, 130)) if tint_col else (255, 240, 130)
                            lbl_s = lbl_font.render(f"GATE {g['id'] + 1}: {g['name']}", True, gcol)
                            surface.blit(lbl_s, lbl_s.get_rect(center=(int(gsx), int(gsy))))

        # 9. Floating 3D particles
        for p in board.particles:
            dx, dy, dz = p.x - px, p.y - py, p.z - pz
            depth = dx * fx + dy * fy + dz * fz
            if depth < 16.0:
                continue
            inv = fov / depth
            sx = cxm + (dx * rx + dy * ry + dz * rz) * inv
            sy = cym - (dx * ux + dy * uy + dz * uz) * inv
            if -32 <= sx <= sw + 32 and -32 <= sy <= sh + 32:
                r = max(1, int(p.size * (820.0 / depth) * eff_scale * (p.life / p.max_life)))
                pcol = tint_col(p.color) if tint_col else p.color
                pygame.draw.circle(surface, pcol, (int(sx), int(sy)), r)

        # 10. Active finger touch indicators (Touchgrind tactile finger pads!)
        if finger_points:
            pad_dot = (255, 198, 68) if getattr(board, "lefty_stance", False) else (70, 225, 255)
            r_outer = max(8, int(26 * eff_scale))
            r_inner = max(4, int(12 * eff_scale))
            for fpx, fpy in finger_points:
                cx_p, cy_p = int(fpx * eff_scale), int(fpy * eff_scale)
                pygame.draw.circle(surface, (255, 255, 255), (cx_p, cy_p), r_outer, max(1, int(3 * eff_scale)))
                pygame.draw.circle(surface, pad_dot, (cx_p, cy_p), r_inner)

    def render_anaglyph_rg(
        self,
        surface,
        park,
        board,
        cam,
        t_sec,
        active_gate_idx=0,
        show_gates=False,
        finger_points=None,
        stereo_strength=1.15,
    ):
        """Render stereoscopic Red (Left) / Green (Right) Anaglyph 3D composite."""
        sw, sh = surface.get_size()
        eff_scale = sw / float(BASE_WIDTH)
        cam.cx_mid = sw * 0.5
        cam.cy_mid = sh * 0.5

        dx_t = cam.target[0] - cam.pos[0]
        dy_t = cam.target[1] - cam.pos[1]
        dz_t = cam.target[2] - cam.pos[2]
        tgt_cz = dx_t * cam.forward[0] + dy_t * cam.forward[1] + dz_t * cam.forward[2]
        dx_b = board.x - cam.pos[0]
        dy_b = board.y - cam.pos[1]
        dz_b = board.z - cam.pos[2]
        board_cz = dx_b * cam.forward[0] + dy_b * cam.forward[1] + dz_b * cam.forward[2]

        base_cz = tgt_cz if tgt_cz > 120.0 else 900.0
        if board_cz > 120.0:
            blend_cz = 0.65 * base_cz + 0.35 * board_cz
            conv_dist = max(base_cz * 0.72, min(base_cz * 1.04, blend_cz))
        else:
            conv_dist = base_cz * 0.94
        conv_dist = max(120.0, conv_dist)

        px_sep = 18.0 * max(0.25, min(2.5, float(stereo_strength))) * eff_scale
        fov = cam.fov * eff_scale
        half_ipd = px_sep * conv_dist / max(1.0, fov)
        frustum_mag = px_sep

        masks = surface.get_masks() if surface.get_bitsize() == 32 else None
        key = (sw, sh, masks)
        pair = self.stereo_surfs.get(key)
        if pair is None:
            if masks and masks != (0, 0, 0, 0):
                s_left = pygame.Surface((sw, sh), 0, 32, masks=masks)
                s_right = pygame.Surface((sw, sh), 0, 32, masks=masks)
            else:
                s_left = pygame.Surface((sw, sh)).convert()
                s_right = pygame.Surface((sw, sh)).convert()
            self.stereo_surfs.clear()
            self.stereo_surfs[key] = (s_left, s_right)
        else:
            s_left, s_right = pair

        self.render(
            s_left,
            park,
            board,
            cam,
            t_sec,
            active_gate_idx=active_gate_idx,
            show_gates=show_gates,
            finger_points=None,
            stereo_offset=-half_ipd,
            frustum_shift=-frustum_mag,
            eye_channel=0,
        )
        self.render(
            s_right,
            park,
            board,
            cam,
            t_sec,
            active_gate_idx=active_gate_idx,
            show_gates=show_gates,
            finger_points=None,
            stereo_offset=half_ipd,
            frustum_shift=frustum_mag,
            eye_channel=1,
        )
        surface.blit(s_left, (0, 0))
        surface.blit(s_right, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        if finger_points:
            pad_dot = (255, 220, 40) if getattr(board, "lefty_stance", False) else (225, 240, 20)
            r_outer = max(8, int(26 * eff_scale))
            r_inner = max(4, int(12 * eff_scale))
            for fpx, fpy in finger_points:
                cx_p, cy_p = int(fpx * eff_scale), int(fpy * eff_scale)
                pygame.draw.circle(surface, (255, 255, 20), (cx_p, cy_p), r_outer, max(1, int(3 * eff_scale)))
                pygame.draw.circle(surface, pad_dot, (cx_p, cy_p), r_inner)
