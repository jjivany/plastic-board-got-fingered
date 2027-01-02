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

from board_customizer import resolve_board_palette
from park_snaking_hangers import make_box_faces, make_cylinder_faces, make_sphere_faces, rot_z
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
        self.mode_idx = 1  # Default to CHASE cam in v5.0!
        self.pos = [0.0, 225.0, 120.0]
        self.target = [0.0, 20.0, 18.0]
        self.up_hint = [0.0, 0.0, 1.0]
        self.fov = 760.0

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
            cam_z = (board.z + 118.0) if is_downhill else max(55.0, board.z + 118.0)
            des_pos = (board.x - fx * 225.0, board.y - fy * 225.0, cam_z)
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
    """Renders the 3D skatepark diorama, fingerboard, gates, shadows, and particles."""

    LIGHT_DIR = _vec_norm((-0.36, -0.44, 0.82))
    RIM_DIR = _vec_norm((0.72, 0.48, 0.42))
    HALF_VEC = _vec_norm((-0.20, -0.10, 0.97))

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
        if hasattr(park, "build_static_geometry"):
            key = (id(park), -1)
            cached = self.park_cache.get(key)
            if cached is not None:
                return cached
            raw = park.build_static_geometry()
            static_base = []
            for item in raw.get("base", ()):
                if len(item) == 3:
                    pts, col, do_shade = item
                    static_base.append((pts, self._shade_color(pts, col, do_shade)))
                else:
                    static_base.append(item)
            static_fg = []
            for pts, col, do_shade in raw.get("fg", ()):
                static_fg.append((pts, self._shade_color(pts, col, do_shade)))
            cached = {
                "ground": list(raw.get("ground", ())),
                "base": static_base,
                "fg": static_fg,
                "floor_lines": list(raw.get("floor_lines", ())),
                "mid_lines": list(raw.get("mid_lines", ())),
                "decal_lines": list(raw.get("decal_lines", ())),
                "raised_lines": list(raw.get("raised_lines", ())),
                "decals": list(raw.get("decals", ())),
                "lid_decals": list(raw.get("lid_decals", ())),
                "glass": list(raw.get("glass", ())),
            }
            self.park_cache.clear()
            self.park_cache[key] = cached
            return cached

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
        ndotl = abs(_vec_dot(n, self.LIGHT_DIR))
        rim = abs(_vec_dot(n, self.RIM_DIR))
        hemi = 0.5 + 0.5 * abs(n[2])

        if do_shade == "gloss":
            ndoth = abs(_vec_dot(n, self.HALF_VEC))
            spec = (ndoth ** 12) * 58.0
            bright = 0.54 + 0.44 * ndotl + 0.10 * rim
            return (
                max(0, min(255, int(base_col[0] * bright + spec))),
                max(0, min(255, int(base_col[1] * bright + spec * 0.96))),
                max(0, min(255, int(base_col[2] * bright + spec * 0.90))),
            )
        if do_shade == "chrome":
            ndoth = abs(_vec_dot(n, self.HALF_VEC))
            spec = (ndoth ** 8) * 78.0
            band = 0.46 + 0.52 * ndotl + 0.18 * (1.0 - abs(n[2]))
            return (
                max(0, min(255, int(base_col[0] * band + spec * 0.95))),
                max(0, min(255, int(base_col[1] * band + spec * 0.98))),
                max(0, min(255, int(base_col[2] * band + spec))),
            )
        if do_shade == "velvet":
            grazing = (1.0 - abs(n[2])) ** 1.6
            bright = 0.50 + 0.36 * ndotl + 0.12 * hemi
            sheen = grazing * 38.0
            return (
                max(0, min(255, int(base_col[0] * bright + sheen * 1.15))),
                max(0, min(255, int(base_col[1] * bright + sheen * 0.42))),
                max(0, min(255, int(base_col[2] * bright + sheen * 0.85))),
            )

        # Standard rich dual-light warm-sun + cool-shadow hemisphere fill
        bright = 0.52 + 0.40 * ndotl + 0.10 * rim + 0.06 * hemi
        cool_shift = (1.0 - ndotl) * 10.0
        return (
            max(0, min(255, int(base_col[0] * bright - cool_shift * 0.3))),
            max(0, min(255, int(base_col[1] * bright))),
            max(0, min(255, int(base_col[2] * bright + cool_shift * 0.8))),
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
        """Generate high-poly sculpted 3D faces for custom fingerboard, trucks, and barrel wheels."""
        yaw_tot = board.yaw + board.visual_yaw_off
        cy, sy = math.cos(yaw_tot), math.sin(yaw_tot)
        cp, sp = math.cos(board.pitch), math.sin(board.pitch)
        cr, sr = math.cos(board.roll), math.sin(board.roll)

        def to_world(lu, lv, lw):
            lv1 = lv * cr - lw * sr
            lw1 = lv * sr + lw * cr
            lu2 = lu * cp - lw1 * sp
            lw2 = lu * sp + lw1 * cp
            wx = board.x + lu2 * cy - lv1 * sy
            wy = board.y + lu2 * sy + lv1 * cy
            wz = board.z + 9.0 + lw2
            return (wx, wy, wz)

        pal = board.custom_palette if hasattr(board, "custom_palette") else resolve_board_palette(getattr(board, "custom", None))
        deck_col = pal["deck_col"]
        ply_col = pal["ply_col"]
        grip_col = pal["grip_col"]
        grip_style = pal["grip_style"]
        graphic = pal["graphic"]
        truck_col = pal["truck_col"]
        wheel_col = pal["wheel_col"]

        faces = []
        # High-poly 9-slice contoured deck with rounded nose/tail kicks & slight concave lift
        slices = [
            (-47.0, 5.2, 8.2),
            (-43.0, 10.6, 6.4),
            (-36.5, 14.5, 4.1),
            (-26.0, 15.2, 0.7),
            (-10.0, 15.2, 0.0),
            (10.0, 15.2, 0.0),
            (26.0, 15.2, 0.7),
            (36.5, 14.5, 4.1),
            (43.0, 10.6, 6.4),
            (47.0, 5.2, 8.2),
        ]

        # Sculpted 3D truck hangers, baseplates, kingpins & 6-sided barrel wheels
        for ax_u in (-24.0, 24.0):
            # Baseplate bolted under deck
            bp = [
                to_world(ax_u - 6.0, -5.5, -0.3),
                to_world(ax_u + 6.0, -5.5, -0.3),
                to_world(ax_u + 6.0, 5.5, -0.3),
                to_world(ax_u - 6.0, 5.5, -0.3),
            ]
            faces.append((bp, truck_col, "chrome"))
            # Kingpin & hanger crossbar
            p_l = to_world(ax_u - 1.5, -13.2, -5.2)
            p_r = to_world(ax_u - 1.5, 13.2, -5.2)
            p_l2 = to_world(ax_u + 2.5, -13.2, -2.6)
            p_r2 = to_world(ax_u + 2.5, 13.2, -2.6)
            faces.append(([p_l, p_r, p_r2, p_l2], truck_col, "chrome"))

            for wy_s in (-11.6, 11.6):
                # 6-sided sculpted urethane wheels around axle!
                wr = 3.2
                ww = 2.6
                w_cen_y = wy_s
                for wi in range(6):
                    a0 = (2.0 * math.pi * wi) / 6.0
                    a1 = (2.0 * math.pi * (wi + 1)) / 6.0
                    du0, dw0 = math.cos(a0) * wr, -4.6 + math.sin(a0) * wr
                    du1, dw1 = math.cos(a1) * wr, -4.6 + math.sin(a1) * wr
                    faces.append((
                        [
                            to_world(ax_u + du0, w_cen_y - ww, dw0),
                            to_world(ax_u + du1, w_cen_y - ww, dw1),
                            to_world(ax_u + du1, w_cen_y + ww, dw1),
                            to_world(ax_u + du0, w_cen_y + ww, dw0),
                        ],
                        wheel_col,
                        "gloss",
                    ))
                # Outer hubcap
                y_out = wy_s + (ww if wy_s > 0 else -ww)
                faces.append((
                    [to_world(ax_u + math.cos(2.0 * math.pi * wi / 6.0) * (wr * 0.72), y_out, -4.6 + math.sin(2.0 * math.pi * wi / 6.0) * (wr * 0.72)) for wi in range(6)],
                    truck_col,
                    "chrome",
                ))

        # Deck wood rim & custom top grip + lacquer underside
        for i in range(len(slices) - 1):
            u0, hw0, kz0 = slices[i]
            u1, hw1, kz1 = slices[i + 1]
            t0 = [to_world(u0, -hw0, kz0 + 2.3), to_world(u0, hw0, kz0 + 2.3), to_world(u1, hw1, kz1 + 2.3), to_world(u1, -hw1, kz1 + 2.3)]
            b0 = [to_world(u0, -hw0, kz0), to_world(u0, hw0, kz0), to_world(u1, hw1, kz1), to_world(u1, -hw1, kz1)]
            faces.append((b0, deck_col, "gloss"))
            faces.append(([b0[0], t0[0], t0[3], b0[3]], ply_col, True))
            faces.append(([b0[1], b0[2], t0[2], t0[1]], ply_col, True))

            seg_grip = grip_col
            if grip_style == "DISCO CHECK" and i % 2 == 1:
                seg_grip = deck_col
            elif grip_style == "NEON EDGE" and (i <= 1 or i >= len(slices) - 3):
                seg_grip = ply_col
            faces.append((t0, seg_grip, "velvet" if grip_style == "LIPS & KISS" else True))

        # Top grip stripes & graphic inlay badges
        if grip_style == "RACING STRIPE":
            faces.append(([to_world(-34.0, -3.2, 2.7), to_world(34.0, -3.2, 2.7), to_world(34.0, 3.2, 2.7), to_world(-34.0, 3.2, 2.7)], deck_col, "gloss"))
        elif grip_style == "LIPS & KISS":
            for sx_off in (-16.0, 16.0):
                faces.append(([to_world(sx_off - 4.5, -5.0, 2.8), to_world(sx_off + 4.5, -5.0, 2.8), to_world(sx_off + 4.5, 5.0, 2.8), to_world(sx_off - 4.5, 5.0, 2.8)], (242, 42, 118), "gloss"))

        # Center deck badge reflecting selected graphic preset
        badge_bg = (242, 244, 248)
        badge_in = (28, 32, 42)
        if graphic == "VELVET KISS":
            badge_bg, badge_in = (255, 224, 96), (228, 36, 108)
        elif graphic in ("RISSER'S BIKINI", "BEACH BIKINI"):
            badge_bg, badge_in = (52, 218, 236), (248, 72, 164)
        elif graphic == "VELVET POLE":
            badge_bg, badge_in = (196, 36, 78), (248, 212, 86)
        elif graphic == "DISCO FEVER":
            badge_bg, badge_in = (146, 56, 218), (82, 242, 255)
        elif graphic == "LEFTY FLAME":
            badge_bg, badge_in = (255, 112, 42), (255, 232, 92)

        faces.append(([to_world(-13.0, -7.8, 2.7), to_world(13.0, -7.8, 2.7), to_world(13.0, 7.8, 2.7), to_world(-13.0, 7.8, 2.7)], badge_bg, "gloss"))
        faces.append(([to_world(-7.5, -4.2, 3.0), to_world(7.5, -4.2, 3.0), to_world(7.5, 4.2, 3.0), to_world(-7.5, 4.2, 3.0)], badge_in, False))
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
        extras=None,
    ):
        """Render the complete 3D park, board, gates, shadows, and touch points."""
        sw, sh = surface.get_size()
        eff_scale = min(sw / float(BASE_WIDTH), sh / float(BASE_HEIGHT))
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

        # 5. Collect lid decals, translucent glass, dynamic props, & fingerboard into unified painter's sort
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

        extra_lines = []
        extra_tags = []
        rock_handle_colors = ((232, 46, 86), (58, 232, 255), (255, 214, 72))

        def _append_shield_dome(cx_s, cy_s, cz_s):
            dome_col = (255, 118, 212, 74)
            edge_col = (255, 185, 236, 130)
            r_dom = 34.0
            for si in range(8):
                a0 = 2.0 * math.pi * si / 8.0 + t_sec * 1.4
                a1 = 2.0 * math.pi * (si + 1) / 8.0 + t_sec * 1.4
                p0 = (cx_s + math.cos(a0) * r_dom, cy_s + math.sin(a0) * r_dom, cz_s + 4.0)
                p1 = (cx_s + math.cos(a1) * r_dom, cy_s + math.sin(a1) * r_dom, cz_s + 4.0)
                p2 = (cx_s + math.cos(a1) * (r_dom * 0.45), cy_s + math.sin(a1) * (r_dom * 0.45), cz_s + 24.0)
                p3 = (cx_s + math.cos(a0) * (r_dom * 0.45), cy_s + math.sin(a0) * (r_dom * 0.45), cz_s + 24.0)
                scr, avg_z = project_poly([p0, p1, p2, p3])
                if scr is not None:
                    fg_items.append((avg_z - 7.0, scr, dome_col, edge_col))

        def _append_curling_rocks(bx_o, by_o, bz_o, byaw, count):
            ty_x = bx_o - math.cos(byaw) * 26.0
            ty_y = by_o - math.sin(byaw) * 26.0
            rx_v = -math.sin(byaw)
            ry_v = math.cos(byaw)
            for bi in range(min(3, max(0, int(count)))):
                lat = (bi - 1.0) * 16.5
                bob = math.sin(t_sec * 4.2 + bi * 2.1) * 4.0
                sx_r = ty_x + rx_v * lat - math.cos(byaw) * 6.0
                sy_r = ty_y + ry_v * lat - math.sin(byaw) * 6.0
                sz_r = bz_o + 44.0 + (2 - abs(bi - 1)) * 5.0 + bob
                hcol = rock_handle_colors[bi]
                extra_lines.append(((ty_x, ty_y, bz_o + 10.0), (sx_r, sy_r, sz_r - 4.0), hcol, 2))
                for pts, col, sh_m in make_cylinder_faces(
                    sx_r, sy_r, sz_r - 4.5, sz_r + 3.5, 9.2, 8, (118, 126, 142), (176, 184, 200),
                    label_band=(sz_r - 1.8, sz_r + 1.4, hcol), shade="chrome",
                ):
                    scr, avg_z = project_poly(pts)
                    if scr is not None:
                        fg_items.append((avg_z - 6.2, scr, shade_fn(pts, col, sh_m), None))
                for pts, col, _ in make_box_faces(
                    sx_r, sy_r, sz_r + 5.2, 9.6, 3.4, 3.4, color=hcol, yaw=t_sec * 2.4 + bi, top_color=(245, 248, 255),
                ):
                    scr, avg_z = project_poly(pts)
                    if scr is not None:
                        fg_items.append((avg_z - 6.4, scr, shade_fn(pts, col, "gloss"), None))

        if extras:
            if extras.get("player_shield", 0.0) > 0.0:
                _append_shield_dome(board.x, board.y, board.z)
            pb_cnt = extras.get("player_balloons")
            if pb_cnt is not None and pb_cnt > 0:
                _append_curling_rocks(board.x, board.y, board.z, board.yaw + board.visual_yaw_off, pb_cnt)
            orbit_ammo = int(extras.get("player_orbit_ammo", 0))
            for ai in range(min(3, max(0, orbit_ammo))):
                oa = t_sec * 4.5 + ai * (2.0 * math.pi / 3.0)
                ox_a = board.x + math.cos(oa) * 44.0
                oy_a = board.y + math.sin(oa) * 44.0
                oz_a = board.z + 18.0
                for pts, col, sh_m in make_cylinder_faces(
                    ox_a, oy_a, oz_a - 4.0, oz_a + 3.0, 9.5, 8, (124, 134, 152), (242, 246, 255),
                    label_band=(oz_a - 1.5, oz_a + 1.5, (255, 198, 56)), shade="chrome",
                ):
                    scr, avg_z = project_poly(pts)
                    if scr is not None:
                        fg_items.append((avg_z - 6.6, scr, shade_fn(pts, col, sh_m), None))

            for rv in extras.get("rivals", ()):
                invuln_blink = getattr(rv, "hit_invuln", 0.0) > 0.0 and int(t_sec * 16.0) % 2 == 0
                if not invuln_blink:
                    for pts, col, do_shade in self._board_faces(rv):
                        scr, avg_z = project_poly(pts)
                        if scr is not None:
                            fg_items.append((avg_z - 6.0, scr, shade_fn(pts, col, do_shade), None))
                if getattr(rv, "shield_timer", 0.0) > 0.0:
                    _append_shield_dome(rv.x, rv.y, rv.z)
                if getattr(rv, "balloons", 0) > 0:
                    _append_curling_rocks(rv.x, rv.y, rv.z, rv.yaw + getattr(rv, "visual_yaw_off", 0.0), rv.balloons)
                extra_tags.append((rv.x, rv.y, rv.z + 72.0, getattr(rv, "name", "RIVAL"), (255, 218, 92)))

            for idx_c, cr in enumerate(extras.get("crates", ())):
                if not cr.get("active", True):
                    continue
                cz_bob = cr["z"] + math.sin(t_sec * 4.2 + idx_c * 1.4) * 7.0
                yaw_c = t_sec * 2.2 + idx_c * 0.7
                gz_c = cr["z"] - 24.0
                # Pulsing neon halo ring on floor + vertical beacon line so crates stand out!
                ring_r = 32.0 + 4.0 * math.sin(t_sec * 5.0 + idx_c)
                ring_c = (255, 224, 72) if (idx_c % 2 == 0) else (72, 242, 255)
                prev_cr = None
                first_cr = None
                for si in range(10):
                    sa = 2.0 * math.pi * si / 10.0
                    pt = (cr["x"] + math.cos(sa) * ring_r, cr["y"] + math.sin(sa) * ring_r, gz_c + 1.5)
                    if prev_cr is not None:
                        extra_lines.append((prev_cr, pt, ring_c, 3))
                    else:
                        first_cr = pt
                    prev_cr = pt
                if prev_cr and first_cr:
                    extra_lines.append((prev_cr, first_cr, ring_c, 3))
                extra_lines.append(((cr["x"], cr["y"], gz_c + 2.0), (cr["x"], cr["y"], cz_bob + 52.0), ring_c, 2))
                for pts, col, _ in make_box_faces(
                    cr["x"], cr["y"], cz_bob, 36.0, 36.0, 36.0, color=(48, 228, 255), yaw=yaw_c,
                    top_color=(255, 212, 68), skip_bottom=False,
                ):
                    scr, avg_z = project_poly(pts)
                    if scr is not None:
                        fg_items.append((avg_z - 4.0, scr, shade_fn(pts, col, "gloss"), (255, 240, 148, 220)))
                extra_tags.append((cr["x"], cr["y"], cz_bob + 46.0, "? ITEM", (255, 236, 92)))

            for hz in extras.get("hazards", ()):
                hpts = []
                for hi in range(8):
                    ha = 2.0 * math.pi * hi / 8.0
                    hpts.append((hz["x"] + math.cos(ha) * hz.get("r", 34.0), hz["y"] + math.sin(ha) * hz.get("r", 34.0), hz["z"] + 1.2))
                scr, avg_z = project_poly(hpts)
                if scr is not None:
                    fg_items.append((avg_z - 2.5, scr, (112, 224, 255, 175), (225, 248, 255, 220)))

            for pr in extras.get("projectiles", ()):
                pcol = pr.get("color", (232, 46, 86))
                pz = pr["z"]
                for pts, col, sh_m in make_cylinder_faces(
                    pr["x"], pr["y"], pz - 5.0, pz + 4.5, 13.5, 8, (118, 126, 142), (186, 194, 210),
                    label_band=(pz - 2.0, pz + 1.8, pcol), shade="chrome",
                ):
                    scr, avg_z = project_poly(pts)
                    if scr is not None:
                        fg_items.append((avg_z - 7.0, scr, shade_fn(pts, col, sh_m), None))
                for pts, col, _ in make_box_faces(
                    pr["x"], pr["y"], pz + 6.4, 13.0, 4.4, 3.8, color=pcol, yaw=t_sec * 8.0, top_color=(255, 236, 140),
                ):
                    scr, avg_z = project_poly(pts)
                    if scr is not None:
                        fg_items.append((avg_z - 7.2, scr, shade_fn(pts, col, "gloss"), None))

            for swv in extras.get("shockwaves", ()):
                sr = swv.get("r", 40.0)
                scol = swv.get("color", (78, 232, 255))
                prev_sp = None
                first_sp = None
                for si in range(16):
                    sa = 2.0 * math.pi * si / 16.0
                    sp = (swv["x"] + math.cos(sa) * sr, swv["y"] + math.sin(sa) * sr, swv["z"])
                    if prev_sp is not None:
                        extra_lines.append((prev_sp, sp, scol, 4))
                    else:
                        first_sp = sp
                    prev_sp = sp
                if prev_sp and first_sp:
                    extra_lines.append((prev_sp, first_sp, scol, 4))

            hr = extras.get("house_ring")
            if hr is not None:
                hx, hy, hz = hr["x"], hr["y"], hr["z"] + 1.5
                hr_base = float(hr.get("r", 76.0))
                pulse_r = 1.0 + 0.04 * math.sin(t_sec * 5.2)
                for mul, rcol, rw in (
                    (1.0 * pulse_r, (42, 132, 245), 4),
                    (0.68, (242, 246, 255), 3),
                    (0.34, (232, 46, 72), 4),
                ):
                    prev_p = None
                    first_p = None
                    rad = hr_base * mul
                    for si in range(16):
                        sa = 2.0 * math.pi * si / 16.0
                        pt = (hx + math.cos(sa) * rad, hy + math.sin(sa) * rad, hz)
                        if prev_p is not None:
                            extra_lines.append((prev_p, pt, rcol, rw))
                        else:
                            first_p = pt
                        prev_p = pt
                    if prev_p and first_p:
                        extra_lines.append((prev_p, first_p, rcol, rw))
                extra_tags.append((hx, hy, hz + 44.0, "HOUSE RING (+SHIELD)", (88, 232, 255)))

            gb = extras.get("ghost_board")
            if gb is not None:
                for pts, col, do_shade in self._board_faces(gb):
                    scr, avg_z = project_poly(pts)
                    if scr is not None:
                        sh_c = shade_fn(pts, col, do_shade)
                        holo = (
                            min(255, int(sh_c[0] * 0.42 + 38)),
                            min(255, int(sh_c[1] * 0.72 + 72)),
                            min(255, int(sh_c[2] * 0.75 + 94)),
                            142,
                        )
                        fg_items.append((avg_z - 5.9, scr, holo, (92, 242, 255)))
                extra_tags.append((gb.x, gb.y, gb.z + 44.0, "GHOST", (88, 242, 255)))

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
                if edge_col is not None:
                    ecol = tint_col(edge_col[:3]) if tint_col else edge_col[:3]
                    draw_poly(surface, ecol, scr, 2)

        # 6. Raised vector lines (flame stick red-marker scribbles) & Battle tethers / shockwaves
        for p1, p2, col, width in scache["raised_lines"]:
            draw_line_fast(p1, p2, col, width)
        for p1, p2, col, width in extra_lines:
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

        for rx_t, ry_t, rz_t, rname, rcol in extra_tags:
            dx, dy, dz = rx_t - px, ry_t - py, rz_t - pz
            depth = dx * fx + dy * fy + dz * fz
            if depth < 24.0:
                continue
            inv = fov / depth
            sx = cxm + (dx * rx + dy * ry + dz * rz) * inv
            sy = cym - (dx * ux + dy * uy + dz * uz) * inv
            if -160 <= sx <= sw + 160 and -60 <= sy <= sh + 60:
                t_font, _ = self._get_label_font(max(11, 20 * eff_scale * max(0.55, min(1.25, 760.0 / depth))))
                tc = tint_col(rcol) if tint_col else rcol
                ts = t_font.render(str(rname), True, tc)
                surface.blit(ts, ts.get_rect(center=(int(sx), int(sy))))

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

        # 10. Active finger touch indicators (2-finger carve tactile pads)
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
        extras=None,
    ):
        """Render stereoscopic Red (Left) / Green (Right) Anaglyph 3D composite."""
        sw, sh = surface.get_size()
        eff_scale = min(sw / float(BASE_WIDTH), sh / float(BASE_HEIGHT))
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
            extras=extras,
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
            extras=extras,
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

    def render_board_preview(self, surface, rect, custom_cfg, t_sec, stereo_rg=False, stereo_strength=1.0):
        """Render a live rotating 3D custom board preview inside a designer panel rect."""
        pw, ph = max(32, int(rect.width)), max(32, int(rect.height))
        masks = surface.get_masks() if surface.get_bitsize() == 32 else None
        rgb_masks = (masks[0], masks[1], masks[2], 0) if (masks and len(masks) == 4) else None
        pkey = (pw, ph, rgb_masks)
        psurf = getattr(self, "_preview_surf_cache", {}).get(pkey)
        if psurf is None:
            if not hasattr(self, "_preview_surf_cache"):
                self._preview_surf_cache = {}
            self._preview_surf_cache.clear()
            psurf = pygame.Surface((pw, ph), 0, 32, masks=rgb_masks) if (rgb_masks and rgb_masks[:3] != (0, 0, 0)) else pygame.Surface((pw, ph)).convert()
            self._preview_surf_cache[pkey] = psurf

        class _PreviewPark:
            BACKDROP_COLORS = ((28, 12, 36), (12, 6, 18))
            SHADOW_IN_SORT = False
            static_labels = ()
            snake_gates = ()
            @staticmethod
            def build_static_geometry():
                pedestal = make_cylinder_faces(0.0, 0.0, -8.0, 0.0, radius=68.0, sides=14, side_color=(42, 22, 58), top_color=(62, 30, 82))
                return {
                    "base": pedestal,
                    "mid_lines": [],
                    "decals": [],
                    "decal_lines": [],
                    "props": [],
                    "lid_decals": [],
                    "glass": [],
                    "raised_lines": [],
                }
            @staticmethod
            def dynamic_plane_faces(_t):
                return ()
            @staticmethod
            def surface_info(_x, _y, _z):
                return (0.0, 0.0, 0.0, "preview", None)

        if not hasattr(self, "_preview_park"):
            self._preview_park = _PreviewPark()

        class _PreviewBoard:
            x = 0.0
            y = 0.0
            z = 24.0
            yaw = t_sec * 1.15
            visual_yaw_off = 0.0
            pitch = 0.24 * math.sin(t_sec * 1.55)
            roll = 0.42 * math.sin(t_sec * 0.95)
            particles = ()
            custom = custom_cfg

        pb = _PreviewBoard()
        pb.roll = 0.72 * math.sin(t_sec * 1.1)
        pcam = Camera3D()
        pcam.pos = [0.0, -145.0, 56.0]
        pcam.target = [0.0, 0.0, 22.0]
        pcam.up_hint = [0.0, 0.0, 1.0]
        pcam.fov = 920.0 * (BASE_WIDTH / max(1.0, float(pw))) * 0.72
        pcam.rebuild_basis()

        if stereo_rg:
            self.render_anaglyph_rg(psurf, self._preview_park, pb, pcam, t_sec, active_gate_idx=0, show_gates=False, finger_points=None, stereo_strength=stereo_strength)
        else:
            self.render(psurf, self._preview_park, pb, pcam, t_sec, active_gate_idx=0, show_gates=False, finger_points=None)
        surface.blit(psurf, rect.topleft)
