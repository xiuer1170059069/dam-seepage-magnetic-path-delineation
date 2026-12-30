from __future__ import annotations

import argparse
import copy
import io
import json
import math
import os
import re
import sys
import time

if sys.platform.startswith("win"):
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, PowerNorm, SymLogNorm, Normalize, to_rgba
from matplotlib.image import AxesImage
from matplotlib.transforms import Affine2D
from mpl_toolkits.mplot3d import art3d
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.spatial import ConvexHull
import contourpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
VERSION = "V11"

# =========================================================================================
# 1. 缺省配置（config/figure_config.json 中的同名键会覆盖这里的值）
# =========================================================================================
DEFAULT_CONFIG = {
    "data": {
        "baseline_csv": "data/3D_Volume_UniformBaseline_slkx0.30_I2A.csv",
        "leakage_csv": "data/3D_Volume_LeakageActive_slkx0.80_I2A.csv",
        "conduit_vtu": "data/渗漏通道.vtu",
        "component": "real",
        "columns": {"Ex": 7, "Ey": 8, "Ez": 9, "normE": 10, "normJ": 11, "Bx": 16, "By": 17, "Bz": 18},
        "tipper_eps_nT": 0.05,
        "secondary_tipper_eps_pT": 0.05
    },
    "geometry": {
        "dam_profile_xz": [[0.0, 0.0], [15.0, 7.5], [17.75, 7.5], [23.0, 2.25], [23.0, 0.0]],
        "dam_y_range": [60.0, 180.0],
        "axes_limits": {"x": [0.0, 23.0], "y": [60.0, 180.0], "z": [0.0, 8.0]}
    },
    "slices": [
        {"axis": "y", "pos": 70.0, "opacity": 0.65},
        {"axis": "y", "pos": 124.0, "opacity": 0.85},
        {"axis": "y", "pos": 170.0, "opacity": 0.90},
        {"axis": "z", "pos": 0.5, "opacity": 0.88},
        {"axis": "z", "pos": 4.0, "opacity": 0.85},
        {"axis": "x", "pos": 13.0, "opacity": 1.0}
    ],
    "texture_m": {"x": 0.06, "y": 0.25, "z": 0.035},
    "contour_grid_m": {"x": 0.12, "y": 0.5, "z": 0.07},
    "camera": {"elev": 47.14, "azim": -144.44, "zoom": 1.0, "box_aspect": [2.1, 3.2, 1.1], "projection": "ortho"},
    "colormaps": {"bz": "nature_bipolar", "t": "nature_bipolar"},
    "scales": {
        "bz_unified": {"type": "symlog", "vmax": 7.0, "linthresh": 0.15,
                       "ticks": [-7, -1, -0.15, 0, 0.15, 1, 7],
                       "contour_levels": [-3, -1, -0.3, 0.3, 1, 3]},
        "bz_residual": {"type": "symlog", "vmax": 5.0, "linthresh": 0.15,
                        "ticks": [-5, -1, -0.15, 0, 0.15, 1, 5],
                        "contour_levels": [-3, -1, -0.3, 0.3, 1, 3]},
        "t_unified": {"type": "symlog", "vmax": 1.0, "linthresh": 0.1,
                       "ticks": [-1, -0.3, -0.1, 0, 0.1, 0.3, 1],
                       "contour_levels": [-0.8, -0.4, -0.1, 0.1, 0.4, 0.8]},
        "t_residual": {"type": "symlog", "vmax": 15.0, "linthresh": 0.15,
                        "ticks": [-15, -3, -0.3, 0, 0.3, 3, 15],
                        "contour_levels": [-3, -1, -0.3, 0.3, 1, 3]}
    },
    "arrows": {
        "show": True, "layers_z": [0.5, 4.0], "stride_x": 2, "stride_y": 3,
        "length": 0.085, "length_mode": "uniform", "log_decades": 3.0, "min_length_frac": 0.35,
        "head_length_frac": 0.38, "head_width_frac": 0.16,
        "color": "#111827", "halo_color": "#ffffff", "shaft_lw": 0.45, "halo_lw": 0.45, "alpha": 0.95,
        "halo_alpha": 0.8,
        "edge_margin_m": 0.35
    },
    "contours": {"smooth_sigma_m": {"x": 0.45, "y": 1.2, "z": 0.22}, "chaikin_iterations": 2,
                 "color": "#475569", "lw": 0.38, "alpha": 0.48, "halo_color": "#ffffff", "halo_lw": 0.80,
                 "halo_alpha": 0.20},
    "slice_outline": {"show": True, "color": "#475569", "lw": 0.45, "alpha": 0.80,
                      "halo_color": "#ffffff", "halo_lw": 0.90, "halo_alpha": 0.45,
                      "colors_by_axis": {"x": "#d97706", "y": "#7c3aed", "z": "#0d9488"}},
    "slice_intersection": {"show": True, "color": "#1e293b", "lw": 0.50, "alpha": 0.50,
                           "halo_color": "#ffffff", "halo_lw": 0.90, "halo_alpha": 0.35},
    "wireframe": {"show": True, "color": "#090d16", "lw": 1.05, "alpha": 0.95},
    "conduit": {"show": True, "color": "#262b33", "alpha": 1.0, "hidden_floor": 0.3,
                "halo_color": "#ffffff", "halo_scale": 1.9, "halo_alpha": 0.9,
                "n_stations": 36, "n_ring": 20},
    "reservoir": {"show": True, "level_m": 3.75, "color": "#1d4ed8", "lw": 0.6, "alpha": 0.9,
                  "dashes": [3.0, 1.6]},
    "axes3d": {"style": "ticks", "panels": "ad", "label_size": 5.6, "tick_pad": -2.5, "z_tick_pad": -6.0,
               "label_pad": [-6.5, -6.5, -15.0]},
    "annotate_slices_in_panel": "a",
    "figure": {"width_in": 7.2, "height_in": 5.8, "font_size": 6.5, "show_notes": False}
}



AXIS_ID = {"x": 0, "y": 1, "z": 2}
INPLANE = {0: (1, 2), 1: (0, 2), 2: (0, 1)}  # 切面法向 -> 面内 (a, b) 坐标轴


def clip_convex(poly, a0, a1, b0, b1):
    """Sutherland–Hodgman：凸多边形裁剪到矩形 [a0,a1]×[b0,b1]。"""
    P = [np.asarray(p, float) for p in poly]
    for axis, val, keep_ge in ((0, a0, True), (0, a1, False), (1, b0, True), (1, b1, False)):
        if not P or not np.isfinite(val):
            continue
        out = []
        for i in range(len(P)):
            cur, nxt = P[i], P[(i + 1) % len(P)]
            cin = cur[axis] >= val if keep_ge else cur[axis] <= val
            nin = nxt[axis] >= val if keep_ge else nxt[axis] <= val
            if cin:
                out.append(cur)
            if cin != nin:
                t = (val - cur[axis]) / (nxt[axis] - cur[axis])
                out.append(cur + t * (nxt - cur))
        P = out
    return np.array(P) if len(P) >= 3 else None


def line_extent(poly, b_vals):
    """凸多边形与水平线 b=const 的交区间 [lo, hi]（逐个 b 向量化）。"""
    b_vals = np.atleast_1d(np.asarray(b_vals, float))
    lo = np.full(b_vals.shape, np.inf)
    hi = np.full(b_vals.shape, -np.inf)
    n = len(poly)
    for i in range(n):
        (pa, pb), (qa, qb) = poly[i], poly[(i + 1) % n]
        bmin, bmax = min(pb, qb), max(pb, qb)
        inside = (b_vals >= bmin - 1e-12) & (b_vals <= bmax + 1e-12)
        if abs(qb - pb) < 1e-12:
            cand = [np.where(inside, pa, np.nan), np.where(inside, qa, np.nan)]
        else:
            t = (b_vals - pb) / (qb - pb)
            cand = [np.where(inside, pa + t * (qa - pa), np.nan)]
        for c in cand:
            lo = np.fmin(lo, c)
            hi = np.fmax(hi, c)
    return lo, hi


def mesh_convex(poly, da, db):
    """沿边界精确剖分凸多边形为四边形网格，返回 (A, B) 顶点坐标 (nb+1, na+1)。"""
    bmin, bmax = poly[:, 1].min(), poly[:, 1].max()
    if bmax - bmin < 1e-9:
        return None
    nb = max(1, int(math.ceil((bmax - bmin) / db)))
    bs = np.linspace(bmin, bmax, nb + 1)
    lo, hi = line_extent(poly, bs)
    width = np.maximum(hi - lo, 0.0)
    na = max(1, int(math.ceil(width.max() / da)))
    u = np.linspace(0.0, 1.0, na + 1)
    A = lo[:, None] + width[:, None] * u[None, :]
    B = np.repeat(bs[:, None], na + 1, axis=1)
    return A, B


def point_in_convex(poly, a, b):
    """点 (a,b) 是否在凸多边形内（向量化）。"""
    inside = np.ones(np.shape(a), bool)
    n = len(poly)
    area = 0.5 * sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    sgn = 1.0 if area >= 0 else -1.0
    for i in range(n):
        (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
        cross = (x1 - x0) * (b - y0) - (y1 - y0) * (a - x0)
        inside &= sgn * cross >= -1e-9
    return inside


def _z_at(s, x):
    """计算水平或三点倾斜 Z 切面在给定 X 处的高程 Z(X) = pos + slope_x * (X - x_ref)。"""
    return float(s["pos"]) + float(s.get("slope_x", 0.0)) * (x - float(s.get("x_ref", 12.625)))


def _z_slice_x_extent(profile, s):
    """计算水平或三点倾斜 Z 切面与坝体横断面多边形的交区间 [x_lo, x_hi]。"""
    kx = float(s.get("slope_x", 0.0))
    xr = float(s.get("x_ref", 12.625))
    tprof = np.column_stack([profile[:, 0], profile[:, 1] - kx * (profile[:, 0] - xr)])
    return line_extent(tprof, [float(s["pos"])])


def _clip_z_cell(poly, s_lo, s_hi, x_fixed=None):
    """将面内多边形按上下两个 Z 切面（支持三点倾斜平面）做半平面裁剪。"""
    if poly is None:
        return None
    P = [np.asarray(p, float) for p in poly]
    for s, keep_ge in ((s_lo, True), (s_hi, False)):
        if s is None or not P:
            continue
        out = []
        for i in range(len(P)):
            cur, nxt = P[i], P[(i + 1) % len(P)]
            xc = cur[0] if x_fixed is None else x_fixed
            xn = nxt[0] if x_fixed is None else x_fixed
            vc = cur[1] - _z_at(s, xc)
            vn = nxt[1] - _z_at(s, xn)
            cin = vc >= -1e-9 if keep_ge else vc <= 1e-9
            nin = vn >= -1e-9 if keep_ge else vn <= 1e-9
            if cin:
                out.append(cur)
            if cin != nin and abs(vn - vc) > 1e-12:
                t = -vc / (vn - vc)
                out.append(cur + t * (nxt - cur))
        P = out
    return np.array(P) if len(P) >= 3 else None


class Partition:
    """以全部切面为分割面的 BSP 分块。键值: 偶数=两切面之间的区块, 奇数=位于切面上。
    正交投影下, 按 (s_x·k_x, s_y·k_y, s_z·k_z) 字典序由远及近绘制即可得到正确遮挡。"""

    def __init__(self, slices):
        self.planes = {a: np.array(sorted({s["pos"] for s in slices if s["axis_id"] == a}), float)
                       for a in range(3)}
        z_by_pos = {}
        for s in slices:
            if s["axis_id"] == 2:
                z_by_pos[float(s["pos"])] = s
        self.z_slices = [z_by_pos[p] for p in self.planes[2]]

    def plane_key(self, axis, pos):
        return 2 * int(np.argmin(np.abs(self.planes[axis] - pos))) + 1

    def cells(self, axis):
        e = np.concatenate([[-np.inf], self.planes[axis], [np.inf]])
        return [(e[i], e[i + 1], 2 * i) for i in range(len(e) - 1)]

    def z_cells(self):
        seq = [None] + list(self.z_slices) + [None]
        return [(seq[i], seq[i + 1], 2 * i) for i in range(len(seq) - 1)]

    def keys_for(self, pts, fixed=None):
        pts = np.atleast_2d(pts)
        K = np.empty((len(pts), 3), int)
        for a in range(3):
            if fixed and a in fixed:
                K[:, a] = fixed[a]
            elif a == 2 and self.z_slices:
                cnt = np.zeros(len(pts), int)
                for sz in self.z_slices:
                    cnt += (pts[:, 2] >= _z_at(sz, pts[:, 0])).astype(int)
                K[:, 2] = 2 * cnt
            else:
                K[:, a] = 2 * np.searchsorted(self.planes[a], pts[:, a])
        return K

    def split_polyline(self, P, fixed=None):
        """在切面处打断折线并按区块归类，返回 [(key, 折线点列), ...]。"""
        P = np.asarray(P, float)
        if len(P) < 2:
            return []
        pts = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            ts = []
            for ax in range(3):
                if fixed and ax in fixed:
                    continue
                if ax == 2 and self.z_slices:
                    for sz in self.z_slices:
                        da = a[2] - _z_at(sz, a[0])
                        db = b[2] - _z_at(sz, b[0])
                        if abs(db - da) > 1e-12:
                            t = -da / (db - da)
                            if 1e-9 < t < 1 - 1e-9:
                                ts.append(t)
                    continue
                d = b[ax] - a[ax]
                if abs(d) < 1e-12:
                    continue
                for p in self.planes[ax]:
                    t = (p - a[ax]) / d
                    if 1e-9 < t < 1 - 1e-9:
                        ts.append(t)
            for t in sorted(ts):
                pts.append(a + t * (b - a))
            pts.append(b)
        pts = np.asarray(pts)
        keys = self.keys_for(0.5 * (pts[1:] + pts[:-1]), fixed)
        out, start = [], 0
        for i in range(1, len(keys) + 1):
            if i == len(keys) or np.any(keys[i] != keys[i - 1]):
                out.append((tuple(int(k) for k in keys[i - 1]), pts[start:i + 1]))
                start = i
        return out


# =========================================================================================
# 5. 场景构建（与物理量无关，所有子图共享）
# =========================================================================================
class Scene:
    def __init__(self, cfg, coords):
        g = cfg["geometry"]
        self.cfg = cfg
        self.coords = coords
        prof = np.asarray(g["dam_profile_xz"], float)
        if np.allclose(prof[0], prof[-1]):
            prof = prof[:-1]
        self.profile = prof  # (x, z) 凸多边形
        self.y0, self.y1 = map(float, g["dam_y_range"])
        lim = g["axes_limits"]
        self.lims = np.array([lim["x"], lim["y"], lim["z"]], float)
        cam = cfg["camera"]
        self.box = np.asarray(cam["box_aspect"], float)
        self.scale = (self.lims[:, 1] - self.lims[:, 0]) / self.box  # 每个显示单位对应的米数
        e, a = math.radians(cam["elev"]), math.radians(cam["azim"])
        self.view = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
        self.sign = np.where(np.abs(self.view) < 1e-9, 0, np.sign(self.view)).astype(int)

        self.slices = []
        for s in cfg["slices"]:
            s = dict(s)
            s["axis_id"] = AXIS_ID[s["axis"].lower()]
            s["pos"] = float(s["pos"])
            s["opacity"] = float(s.get("opacity", 1.0))
            s["region"] = self.slice_region(s["axis_id"], s["pos"], s)
            if s["region"] is not None:
                self.slices.append(s)
        self.part = Partition(self.slices)
        self.pieces = self._build_pieces()
        self.outlines = self._build_outlines()
        self.intersections = self._build_intersections()
        self.wire = self._build_wireframe()
        self.water = self._build_waterline()

    # ---- 几何 -----------------------------------------------------------------------
    def slice_region(self, axis, pos, s=None):
        """切面上的坝体区域（面内 (a,b) 坐标的凸多边形）。"""
        prof = self.profile
        if axis == 1:  # Y=const 横断面: (x, z)
            return prof.copy() if self.y0 <= pos <= self.y1 else None
        if axis == 2:  # Z=const 或三点倾斜切面: (x, y)
            lo, hi = _z_slice_x_extent(prof, s or {"pos": pos})
            if not np.isfinite(lo[0]) or hi[0] - lo[0] < 1e-6:
                return None
            return np.array([[lo[0], self.y0], [hi[0], self.y0], [hi[0], self.y1], [lo[0], self.y1]])
        # X=const 纵剖面: (y, z)
        lo, hi = line_extent(prof[:, ::-1], [pos])
        if not np.isfinite(lo[0]) or hi[0] - lo[0] < 1e-6:
            return None
        return np.array([[self.y0, lo[0]], [self.y1, lo[0]], [self.y1, hi[0]], [self.y0, hi[0]]])

    def to3d(self, axis, pos, a, b, s=None):
        ia, ib = INPLANE[axis]
        out = np.empty(np.shape(a) + (3,))
        if axis == 2 and s is not None and float(s.get("slope_x", 0.0)) != 0.0:
            out[..., 2] = _z_at(s, a)
        else:
            out[..., axis] = pos
        out[..., ia] = a
        out[..., ib] = b
        return out

    def order_key(self, key):
        return tuple(int(self.sign[i]) * key[i] for i in range(3))

    def _build_pieces(self):
        """把每个切面按其它切面切分为 BSP 分块；每块是一张在切面上的 RGBA 纹理（正交投影下为仿射映射）。"""
        tex = self.cfg["texture_m"]
        step = [float(tex["x"]), float(tex["y"]), float(tex["z"])]
        pieces = []
        for s in self.slices:
            ax = s["axis_id"]
            ia, ib = INPLANE[ax]
            pk = self.part.plane_key(ax, s["pos"])
            to3d_fn = (lambda ax_id, p, a, b, _s=s: self.to3d(ax_id, p, a, b, _s))
            b_iter = self.part.z_cells() if ib == 2 else self.part.cells(ib)
            for a0, a1, ka in self.part.cells(ia):
                for b_item in b_iter:
                    if ib == 2:
                        s_lo, s_hi, kb = b_item
                        poly = clip_convex(s["region"], a0, a1, -np.inf, np.inf)
                        poly = _clip_z_cell(poly, s_lo, s_hi, x_fixed=(s["pos"] if ax == 0 else None))
                    else:
                        b0, b1, kb = b_item
                        poly = clip_convex(s["region"], a0, a1, b0, b1)
                    if poly is None:
                        continue
                    (pa0, pb0), (pa1, pb1) = poly.min(axis=0), poly.max(axis=0)
                    if pa1 - pa0 < 1e-6 or pb1 - pb0 < 1e-6:
                        continue
                    na = max(2, int(math.ceil((pa1 - pa0) / step[ia])))
                    nb = max(2, int(math.ceil((pb1 - pb0) / step[ib])))
                    # 纹理像素中心
                    ac = pa0 + (np.arange(na) + 0.5) * (pa1 - pa0) / na
                    bc = pb0 + (np.arange(nb) + 0.5) * (pb1 - pb0) / nb
                    AA, BB = np.meshgrid(ac, bc)  # (nb, na)，行对应 b
                    # 边界像素按覆盖率做软边（4×4 超采样），避免锯齿
                    sub = (np.arange(4) + 0.5) / 4 - 0.5
                    cov = np.zeros(AA.shape)
                    for du in sub:
                        for dv in sub:
                            cov += point_in_convex(poly, AA + du * (pa1 - pa0) / na, BB + dv * (pb1 - pb0) / nb)
                    cov /= 16.0
                    key = [0, 0, 0]
                    key[ax], key[ia], key[ib] = pk, ka, kb
                    pieces.append({"slice": s, "key": tuple(key), "extent": (pa0, pa1, pb0, pb1),
                                   "points": self.to3d(ax, s["pos"], AA, BB, s), "coverage": cov,
                                   "to3d": to3d_fn})
        return pieces

    def _build_outlines(self):
        out = []
        for s in self.slices:
            ax = s["axis_id"]
            ring = np.vstack([s["region"], s["region"][:1]])
            P = self.to3d(ax, s["pos"], ring[:, 0], ring[:, 1], s)
            for key, seg in self.part.split_polyline(P, {ax: self.part.plane_key(ax, s["pos"])}):
                out.append((key, seg, ax))
        return out

    def _build_intersections(self):
        """计算不同轴向切面之间的空间交线段，并按 BSP 分块切分。"""
        icfg = self.cfg.get("slice_intersection", {})
        if not icfg.get("show", True):
            return []
        out = []
        n = len(self.slices)
        for i in range(n):
            for j in range(i + 1, n):
                s1, s2 = self.slices[i], self.slices[j]
                ax1, ax2 = s1["axis_id"], s2["axis_id"]
                if ax1 == ax2:
                    continue
                pos1, pos2 = s1["pos"], s2["pos"]
                seg = None
                if {ax1, ax2} == {0, 1}:
                    pos_x = pos1 if ax1 == 0 else pos2
                    pos_y = pos1 if ax1 == 1 else pos2
                    if self.y0 <= pos_y <= self.y1:
                        lo, hi = line_extent(self.profile[:, ::-1], [pos_x])
                        if np.isfinite(lo[0]) and hi[0] > lo[0] + 1e-6:
                            seg = np.array([[pos_x, pos_y, lo[0]], [pos_x, pos_y, hi[0]]])
                elif {ax1, ax2} == {0, 2}:
                    sx = s1 if ax1 == 0 else s2
                    sz = s2 if ax1 == 0 else s1
                    pos_x = sx["pos"]
                    pos_z = _z_at(sz, pos_x)
                    lo, hi = _z_slice_x_extent(self.profile, sz)
                    if np.isfinite(lo[0]) and lo[0] - 1e-6 <= pos_x <= hi[0] + 1e-6:
                        seg = np.array([[pos_x, self.y0, pos_z], [pos_x, self.y1, pos_z]])
                elif {ax1, ax2} == {1, 2}:
                    sy = s1 if ax1 == 1 else s2
                    sz = s2 if ax1 == 1 else s1
                    pos_y = sy["pos"]
                    if self.y0 <= pos_y <= self.y1:
                        lo, hi = _z_slice_x_extent(self.profile, sz)
                        if np.isfinite(lo[0]) and hi[0] > lo[0] + 1e-6:
                            seg = np.array([[lo[0], pos_y, _z_at(sz, lo[0])], [hi[0], pos_y, _z_at(sz, hi[0])]])
                if seg is not None:
                    fixed1 = {ax1: self.part.plane_key(ax1, pos1)}
                    fixed2 = {ax2: self.part.plane_key(ax2, pos2)}
                    for key, sub_seg in self.part.split_polyline(seg, fixed1):
                        out.append((key, sub_seg))
                    for key, sub_seg in self.part.split_polyline(seg, fixed2):
                        out.append((key, sub_seg))
        return out

    def _build_wireframe(self):
        prof = np.vstack([self.profile, self.profile[:1]])
        lines = []
        for y in (self.y0, self.y1):
            lines.append(np.column_stack([prof[:, 0], np.full(len(prof), y), prof[:, 1]]))
        for x, z in self.profile:
            lines.append(np.array([[x, self.y0, z], [x, self.y1, z]]))
        out = []
        for L in lines:
            out += self.part.split_polyline(L)
        return out

    def _build_waterline(self):
        r = self.cfg["reservoir"]
        if not r.get("show", True):
            return []
        h = float(r["level_m"])
        lo, hi = line_extent(self.profile, [h])
        if not np.isfinite(lo[0]):
            return []
        xw = lo[0]  # 上游坝坡与库水位交点
        lines = [np.array([[xw, self.y0, h], [xw, self.y1, h]])]
        out = []
        for L in lines:
            out += self.part.split_polyline(L)
        return out

    # ---- 光线遮挡（用于渗漏通道"透视显示"）-------------------------------------------
    def visibility(self, pts):
        """点到相机方向上被切面遮挡后的透过率 Π(1-α)。"""
        pts = np.atleast_2d(pts)
        vis = np.ones(len(pts))
        vdata = self.view * self.scale  # 显示坐标中的视线方向换算回数据坐标
        for s in self.slices:
            ax = s["axis_id"]
            if ax == 2 and float(s.get("slope_x", 0.0)) != 0.0:
                kx = float(s["slope_x"])
                denom = vdata[2] - kx * vdata[0]
                if abs(denom) < 1e-12:
                    continue
                t = (_z_at(s, pts[:, 0]) - pts[:, 2]) / denom
            else:
                if abs(vdata[ax]) < 1e-12:
                    continue
                t = (s["pos"] - pts[:, ax]) / vdata[ax]
            q = pts + t[:, None] * vdata[None, :]
            ia, ib = INPLANE[ax]
            hit = (t > 1e-6) & point_in_convex(s["region"], q[:, ia], q[:, ib])
            vis[hit] *= 1.0 - s["opacity"]
        return vis


# =========================================================================================
# 6. 叠加要素：等值线、电流箭头、渗漏通道
# =========================================================================================

class PlaneImage(AxesImage):
    """位于三维切面上的 RGBA 纹理。正交投影下切面到屏幕是仿射变换，绘制时按当前投影实时求解，
    因此纹理无接缝、可平滑插值，并且与其它三维要素共用同一投影。"""

    def __init__(self, ax, rgba, axis, pos, extent, to3d):
        super().__init__(ax, interpolation="nearest", origin="lower", extent=extent)
        self.set_data(rgba)
        self._plane = (axis, pos, to3d)

    def draw(self, renderer):
        ax = self.axes
        axis, pos, to3d = self._plane
        a0, a1, b0, b1 = self.get_extent()
        P = to3d(axis, pos, np.array([a0, a1, a0]), np.array([b0, b0, b1]))
        H = np.column_stack([P, np.ones(3)]) @ np.asarray(ax.M).T
        xy = H[:, :2] / H[:, 3:4]
        ua, ub = (xy[1] - xy[0]) / (a1 - a0), (xy[2] - xy[0]) / (b1 - b0)
        m = np.array([[ua[0], ub[0], xy[0, 0] - ua[0] * a0 - ub[0] * b0],
                      [ua[1], ub[1], xy[0, 1] - ua[1] * a0 - ub[1] * b0],
                      [0.0, 0.0, 1.0]])
        self.set_transform(Affine2D(m) + ax.transData)
        super().draw(renderer)


def add3d(ax, art):
    """添加三维集合但不触发自动缩放（matplotlib ≥ 3.9 的 autolim 不支持不等长折线；坐标范围由配置固定）。"""
    try:
        ax.add_collection3d(art, autolim=False)
    except TypeError:  # matplotlib < 3.9 没有 autolim 参数（也不做自动缩放）
        ax.add_collection3d(art)


def _lines(segs, color, lw, alpha, **kw):
    return art3d.Line3DCollection(segs, colors=color, linewidths=lw, alpha=alpha, **kw)


def style_axes3d(ax, cfg, show):
    acfg = cfg["axes3d"]
    if acfg["style"] == "none" or not show:
        ax.set_axis_off()
        return
    fs = float(acfg["label_size"])
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((1, 1, 1, 0))
        axis.line.set_color("#64748b")
        axis.line.set_linewidth(0.5)
    ax.grid(False)
    ax.set_xticks([0, 13, 26])
    ax.set_yticks([60, 120, 180])
    ax.set_zticks([0, 4, 8])
    ax.tick_params(axis="both", which="major", labelsize=fs, pad=float(acfg.get("tick_pad", -2.5)),
                   colors="#475569", width=0.4)
    ax.zaxis.set_tick_params(pad=float(acfg.get("z_tick_pad", -6.0)))
    pads = acfg.get("label_pad", [-6.5, -6.5, -15.0])
    for setter, lab, pad in zip((ax.set_xlabel, ax.set_ylabel, ax.set_zlabel), ("X (m)", "Y (m)", "Z (m)"), pads):
        setter(lab, fontsize=fs, labelpad=float(pad), color="#334155")


def fmt_tick(v):
    if abs(v) < 1e-12:
        return "0"
    s = f"{abs(v):g}"
    return ("−" if v < 0 else "") + s
