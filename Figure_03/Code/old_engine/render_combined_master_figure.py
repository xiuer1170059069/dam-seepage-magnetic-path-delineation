from __future__ import annotations
import copy,json,os,math,sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap,Normalize,PowerNorm,SymLogNorm,LogNorm
from mpl_toolkits.mplot3d import art3d,proj3d
from matplotlib.cm import ScalarMappable
from render_3d_multiphysics_slices import configure_fonts
import render_publication_figure_v11 as rpf
from render_publication_figure_v11 import Scene,PlaneImage,fmt_tick
from native_fields import model_axes,window_to_channel
CMAP_RES_RAINBOW_VIVID = LinearSegmentedColormap.from_list(
    "res_rainbow_vivid",
    [
        (0.00, "#9e0142"),
        (0.18, "#e31a1c"),
        (0.36, "#fd8d3c"),
        (0.54, "#fee04b"),
        (0.70, "#4daf4a"),
        (0.80, "#00b4d8"),
        (0.90, "#2563eb"),
        (1.00, "#1e1b6b"),
    ],
    N=512,
)

CMAP_SCI_RES = LinearSegmentedColormap.from_list(
    "sci_roma_res",
    [
        (0.00, "#7e1900"),
        (0.14, "#b83c17"),
        (0.28, "#de722f"),
        (0.42, "#e9b45d"),
        (0.54, "#f0e6b8"),
        (0.66, "#9ecbc4"),
        (0.78, "#4b95b4"),
        (0.90, "#245d94"),
        (1.00, "#122c62"),
    ],
    N=512,
)

CMAP_SCI_CURRENT = LinearSegmentedColormap.from_list(
    "sci_lajolla_j",
    [
        (0.00, "#fdfcf5"),
        (0.16, "#fee8a3"),
        (0.36, "#fdb95a"),
        (0.56, "#ee722a"),
        (0.76, "#c92f1d"),
        (0.90, "#8b0c1c"),
        (1.00, "#4a0410"),
    ],
    N=512,
)

CMAP_SCI_BIPOLAR = LinearSegmentedColormap.from_list(
    "sci_vik_bipolar",
    [
        (0.00, "#0c2c66"),
        (0.14, "#1f5a9c"),
        (0.28, "#4d8ec4"),
        (0.41, "#9dc6e4"),
        (0.47, "#dfecf7"),
        (0.50, "#f8f9fa"),
        (0.53, "#fbe3dc"),
        (0.59, "#f0a087"),
        (0.72, "#d45644"),
        (0.86, "#a42023"),
        (1.00, "#5e0713"),
    ],
    N=512,
)


def make_master_norm(spec):
    """支持自定义非负 SymLogNorm、PowerNorm 与 Linear Normalize"""
    t = spec["type"]
    if t == "log":return LogNorm(spec["vmin"],spec["vmax"])
    if t == "symlog":
        vmax = float(spec["vmax"])
        vmin = float(spec.get("vmin", -vmax))
        linscale = float(spec.get("linscale", 1.0))
        return SymLogNorm(linthresh=float(spec["linthresh"]), linscale=linscale, vmin=vmin, vmax=vmax, base=10)
    if t == "power":
        return PowerNorm(gamma=float(spec["gamma"]), vmin=float(spec["vmin"]), vmax=float(spec["vmax"]))
    return Normalize(vmin=float(spec["vmin"]), vmax=float(spec["vmax"]))


def draw_3d_outward_ticks(ax, z_top=500.0, lw_major=0.78, lw_minor=0.52, color="#000000",
                          x_majors=(0.0, 10.0, 20.0), y_majors=(60.0, 120.0, 180.0),
                          z_majors=(0.0, 4.0, 8.0), draw_z_spine=False):
    """
    在三维 X/Y/Z 坐标轴外侧绘制全量精确分度外伸刻度线：
      - X 轴 (0..26 m): 每 2 m 一刻度，主刻度更长更粗
      - Y 轴 (60..180 m): 每 10 m 一刻度，主刻度更长更粗
      - Z 轴 (0..8 m): 每 2 m 一刻度，主刻度更长更粗
    draw_z_spine=True 时为非首列子图补绘 Z 轴脊线，使全部 12 子图均具备完整 X/Y/Z 刻度标尺。
    """
    major_segs = []
    minor_segs = []

    x_maj_set = {round(float(v), 4) for v in x_majors}
    y_maj_set = {round(float(v), 4) for v in y_majors}
    z_maj_set = {round(float(v), 4) for v in z_majors}

    # X 轴 (Y=60, Z=0): 0..23 m (过滤 X>23m 供电正极)，每 2 m 一刻度，主刻度更长更粗
    x_max_tick = max([23.0] + [float(v) for v in x_majors])
    x_grid = sorted({round(float(v), 4) for v in np.arange(0.0, x_max_tick + 1e-6, 2.0)} | x_maj_set)
    for xv in x_grid:
        if xv in x_maj_set:
            major_segs.append([[xv, 60.0, 0.0], [xv, 55.4, 0.0]])
        else:
            minor_segs.append([[xv, 60.0, 0.0], [xv, 57.3, 0.0]])

    # Y 轴 (X=0, Z=0): 60..180 m，每 10 m 一刻度，沿 -X 向外伸出
    for yv in np.arange(60.0, 180.01, 10.0):
        yv = float(round(yv, 4))
        if yv in y_maj_set:
            major_segs.append([[0.0, yv, 0.0], [-1.65, yv, 0.0]])
        else:
            minor_segs.append([[0.0, yv, 0.0], [-0.98, yv, 0.0]])

    # Z 轴 (X=0, Y=180): 0..8 m，每 2 m 一刻度，沿屏幕正水平向左外伸
    for zv in np.arange(0.0, 8.01, 2.0):
        zv = float(round(zv, 4))
        if zv in z_maj_set:
            major_segs.append([[0.0, 180.0, zv], [-0.70, 183.35, zv]])
        else:
            minor_segs.append([[0.0, 180.0, zv], [-0.42, 182.00, zv]])

    if draw_z_spine:
        spine_lc = art3d.Line3DCollection(
            [[[0.0, 180.0, 0.0], [0.0, 180.0, 8.0]]],
            colors=color, linewidths=lw_major, alpha=1.0, capstyle="butt",
        )
        spine_lc.set_clip_on(False)
        spine_lc.set_zorder(z_top + 19.0)
        rpf.add3d(ax, spine_lc)

    if minor_segs:
        lc_min = art3d.Line3DCollection(
            minor_segs, colors=color, linewidths=lw_minor, alpha=0.95, capstyle="butt",
        )
        lc_min.set_clip_on(False)
        lc_min.set_zorder(z_top + 20.0)
        rpf.add3d(ax, lc_min)

    if major_segs:
        lc_maj = art3d.Line3DCollection(
            major_segs, colors=color, linewidths=lw_major, alpha=1.0, capstyle="butt",
        )
        lc_maj.set_clip_on(False)
        lc_maj.set_zorder(z_top + 21.0)
        rpf.add3d(ax, lc_maj)


def build_true_3d_arrow_mesh(p0, u, length, scale, base_rgb, light_dir, view_dir,
                             head_l_frac=0.38, head_w_frac=0.16, shaft_r_frac=0.055,
                             ncone=12, nshaft=6):
    """
    为单根矢量构建带物理三维光照的完整封闭多面体网格：
    1. 12 棱面圆锥箭头 (Cone Head) + 封闭底盖 (Base Cap)
    2. 6 棱面圆柱棱柱杆体 (Prism Shaft Tube) + 封闭底端 (Bottom Cap)
    3. 基于面法矢量的朗伯特漫反射 (Lambertian) 与镜面高光 (Specular) 计算面色
    """
    p_tip = p0 + u * scale * length
    hl = head_l_frac * length
    hw = head_w_frac * length
    sr = shaft_r_frac * length
    p_base = p_tip - u * scale * hl

    # 正交基底构建
    seed = np.eye(3)[int(np.argmin(np.abs(u)))]
    e1 = np.cross(u, seed)
    norm_e1 = np.linalg.norm(e1)
    if norm_e1 < 1e-12:
        return [], []
    e1 /= norm_e1
    e2 = np.cross(u, e1)

    faces = []
    face_colors = []

    def compute_lighting(poly, default_norm=None):
        """计算三维面片在平行主光源与相机视角下的立体光照强度"""
        if default_norm is not None:
            n = default_norm
        else:
            v1 = poly[1] - poly[0]
            v2 = poly[2] - poly[0]
            n = np.cross(v1, v2)
            norm_n = np.linalg.norm(n)
            if norm_n > 1e-12:
                n /= norm_n
            else:
                n = light_dir
        
        diff = max(0.0, float(np.dot(n, light_dir)))
        r = 2.0 * float(np.dot(n, light_dir)) * n - light_dir
        spec = 0.22 * (max(0.0, float(np.dot(r, view_dir))) ** 6) if diff > 0.0 else 0.0
        I = float(np.clip(0.38 + 0.52 * diff + spec, 0.22, 1.05))
        return np.clip(base_rgb[:3] * I, 0.0, 1.0)

    # 1. 箭头锥体侧面 (12 棱面)
    angles_cone = np.arange(ncone) * 2.0 * np.pi / ncone
    ring_cone = p_base + (np.cos(angles_cone)[:, None] * e1 + np.sin(angles_cone)[:, None] * e2) * scale * hw

    for j in range(ncone):
        tri = [p_tip, ring_cone[j], ring_cone[(j + 1) % ncone]]
        faces.append(tri)
        face_colors.append(compute_lighting(tri))

    # 2. 箭头锥体底盖 (封堵背光空洞)
    for j in range(ncone):
        tri_cap = [p_base, ring_cone[(j + 1) % ncone], ring_cone[j]]
        faces.append(tri_cap)
        face_colors.append(compute_lighting(tri_cap, default_norm=-u))

    # 3. 杆体 6 棱面圆柱管
    angles_shaft = np.arange(nshaft) * 2.0 * np.pi / nshaft
    ring_s0 = p0 + (np.cos(angles_shaft)[:, None] * e1 + np.sin(angles_shaft)[:, None] * e2) * scale * sr
    ring_s1 = p_base + (np.cos(angles_shaft)[:, None] * e1 + np.sin(angles_shaft)[:, None] * e2) * scale * sr

    for j in range(nshaft):
        j_next = (j + 1) % nshaft
        quad = [ring_s0[j], ring_s1[j], ring_s1[j_next], ring_s0[j_next]]
        faces.append(quad)
        # 柱面法线取中心向外
        mid_angle = (angles_shaft[j] + angles_shaft[j_next]) * 0.5
        n_side = np.cos(mid_angle) * e1 + np.sin(mid_angle) * e2
        face_colors.append(compute_lighting(quad, default_norm=n_side))

    # 4. 杆体底座封闭盖
    for j in range(nshaft):
        tri_bot = [p0, ring_s0[(j + 1) % nshaft], ring_s0[j]]
        faces.append(tri_bot)
        face_colors.append(compute_lighting(tri_bot, default_norm=-u))

    return faces, face_colors


def render_master_panel(ax, scene, coords, state, field, norm, cmap, levels,
                        show_contours=True, conduit=None, is_row1_cutaway=False,
                        conduit_pts=None, global_mref=None, z_top=500.0, show_axes=True):
    """
    顶级出版物单子图渲染器：
    - is_row1_cutaway=True: 专为 a–c 绘制 3/4 实体切角剖切体三维等值线，不绘制矢量箭头，切面 100% 不透明实心闭合；
    - 其它行 (d–i): 切面适度透视，叠加真三维实体光照矢量箭头与管道实体。
    """
    cfg = scene.cfg
    data = state["tables"]; case=state["case"]
    ortho = cfg["camera"].get("projection", "ortho") == "ortho"

    items = []  # (BSP 键, 优先级, 类型, 数据)

    # 1. 切面色谱纹理分块构建
    for pc in scene.pieces:
        vals=data.pick(case,field,pc); rgba=cmap(norm(vals))
        op = 1.0 if is_row1_cutaway else pc["slice"]["opacity"]
        rgba[..., 3] = op * pc["coverage"] * np.isfinite(vals)
        items.append((pc["key"], 0, "image", (pc, rgba)))

    def grouped(pairs, prio, kind):
        groups = {}
        for key, P in pairs:
            groups.setdefault(key, []).append(P)
        for key, segs in groups.items():
            items.append((key, prio, kind, segs))

    # 2. 三维高对比度等值线 (Contour Lines)
    if show_contours and len(levels) > 0:
        grouped(data.contours(scene,case,field,levels), 1, "contour")

    # 3. 切面外边框与剖切相交线
    if cfg["slice_outline"]["show"]:
        groups = {}
        for key, seg, ax_id in scene.outlines:
            groups.setdefault(key, []).append((seg, ax_id))
        for key, seg_items in groups.items():
            items.append((key, 2, "outline", seg_items))

    if cfg.get("slice_intersection", {}).get("show", True) and scene.intersections:
        grouped(scene.intersections, 2.2, "intersection")

    # 4. 坝体三维几何骨架线与水库水位线
    if cfg["wireframe"]["show"]:
        grouped(scene.wire, 4, "wire")
    if scene.water:
        grouped(scene.water, 5, "water")

    # 按 BSP 深度排序，正交后向无瑕疵绘制
    items.sort(key=lambda it: (scene.order_key(it[0]), it[1]))
    cc = cfg["contours"]
    oc = cfg["slice_outline"]
    wc = cfg["wireframe"]
    rc = cfg["reservoir"]

    z, dz = 1.0, 0.2 / max(1, len(items))
    for key, prio, kind, payload in items:
        arts = []
        if kind == "image":
            pc, rgba = payload
            s = pc["slice"]
            im = PlaneImage(ax, rgba, s["axis_id"], s["pos"], pc["extent"], pc.get("to3d", scene.to3d))
            im.set_clip_path(ax.patch)
            im.set_zorder(z)
            z += dz
            ax.add_image(im)
            continue
        elif kind == "contour":
            # 精细出版级纤细等值线：清晰勾勒梯级但不遮挡内部色带
            c_col = "#0f172a" if is_row1_cutaway else cc["color"]
            c_lw = 0.28 if is_row1_cutaway else 0.20
            h_lw = 0.50 if is_row1_cutaway else 0.36
            h_alpha = 0.28 if is_row1_cutaway else 0.22
            c_alpha = 0.72 if is_row1_cutaway else 0.65
            arts.append(rpf._lines(payload, cc["halo_color"], h_lw, h_alpha, capstyle="round", joinstyle="round"))
            arts.append(rpf._lines(payload, c_col, c_lw, c_alpha, capstyle="round", joinstyle="round"))
        elif kind == "outline":
            axis_map = {0: "x", 1: "y", 2: "z"}
            colors_by_axis = oc.get("colors_by_axis", {})
            for seg, ax_id in payload:
                ax_name = axis_map.get(ax_id, "x")
                col = colors_by_axis.get(ax_name, oc["color"]) if colors_by_axis else oc["color"]
                arts.append(rpf._lines([seg], col, oc["lw"], oc["alpha"], capstyle="round", joinstyle="round"))
        elif kind == "intersection":
            sc_ic = cfg.get("slice_intersection", {})
            arts.append(rpf._lines(payload, sc_ic.get("color", "#334155"), 0.42, 0.75, capstyle="round", joinstyle="round"))
        elif kind == "wire":
            arts.append(rpf._lines(payload, wc["color"], wc["lw"], wc["alpha"], capstyle="round"))
        elif kind == "water":
            arts.append(rpf._lines(payload, rc["color"], rc["lw"], rc["alpha"],
                                   linestyles=[(0, tuple(rc.get("dashes", [3.0, 1.6])))]))
        for art in arts:
            art.set_zorder(z)
            z += dz / 4.0
            rpf.add3d(ax, art)

    # Model geometry is distinguished from amplitude; no geometry-conditioned replacement or tube thickening.
    if case!="Intact" and field in ("sigma","normJ"):
        data.current_color=(cmap,norm);window_to_channel(ax,data,case,field,z_top)
    if field in ("Hy","Tzy"):model_axes(ax,state["paths"],scene,z_top)
    if field=="normJ":
        faces,face_colors=data.arrows(scene,state)
        if len(faces) > 0:
            pc_arrows = art3d.Poly3DCollection(
                faces, facecolors=face_colors, edgecolors="#000000",
                linewidths=0.08, alpha=0.98
            )
            pc_arrows.set_zorder(z_top + 0.45)
            rpf.add3d(ax, pc_arrows)

    # 7. 相机与视口装配
    (x0, x1), (y0, y1), (zz0, zz1) = scene.lims
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_zlim(zz0, zz1)
    cam = cfg["camera"]
    ax.view_init(elev=cam["elev"], azim=cam["azim"])
    ax.set_proj_type("ortho" if ortho else "persp")
    ax.set_box_aspect(tuple(cam["box_aspect"]), zoom=float(cam["zoom"]))
    rpf.style_axes3d(ax, cfg, show_axes)


def build_4x3_context(pkg_s, pkg_t, arrow_scale=2.00, camera_zoom=1.05,
                      arrow_bg_scale=1.30, arrow_tube_scale=1.15, arrow_head_scale=1.25,
                      conduit_opacity=0.56):
    """构建 4x3 主图可复用物理场景上下文（供离线批渲染与交互式 Layout Studio 服务端复用）。"""
    coords = pkg_s["coords"]
    slope_3pt = -2.10/25.25; z25 = 2.25+slope_3pt*25.0

    slices_row1_cutaway = [
        {"axis": "z", "pos": z25,   "x_ref": 25.00, "slope_x": slope_3pt, "opacity": 1.00},
        {"axis": "y", "pos": 70.0,   "opacity": 0.60},
        {"axis": "y", "pos": 124.25, "opacity": 1.00},
        {"axis": "x", "pos": 13.0,   "opacity": 0.72},
        {"axis": "y", "pos": 175.0,  "opacity": 1.00},
        {"axis": "z", "pos": 3.5,    "opacity": 0.42},
    ]
    slices_fields = [
        {"axis": "z", "pos": z25,   "x_ref": 25.00, "slope_x": slope_3pt, "opacity": 0.90},
        {"axis": "x", "pos": 13.0,   "opacity": 0.62},
        {"axis": "y", "pos": 70.0,   "opacity": 0.50},
        {"axis": "y", "pos": 110.5,  "opacity": 0.48},
        {"axis": "y", "pos": 124.25, "opacity": 0.96},
        {"axis": "y", "pos": 138.0,  "opacity": 0.65},
        {"axis": "y", "pos": 170.0,  "opacity": 0.86},
    ]

    cfg_base = copy.deepcopy(rpf.DEFAULT_CONFIG)
    cfg_base["figure"]["width_in"] = 7.20
    cfg_base["figure"]["height_in"] = 6.95
    cfg_base["figure"]["font_size"] = 10.5
    cfg_base["camera"]["zoom"] = float(camera_zoom)
    cfg_base["arrow_scale"]=arrow_scale
    cfg_base["texture_m"]={"x":.08,"y":.09,"z":.04}
    cfg_base["axes3d"]["panels"] = "adgj"
    cfg_base["axes3d"]["label_size"] = 10.5
    cfg_base["axes3d"]["tick_pad"] = -0.2
    cfg_base["axes3d"]["z_tick_pad"] = 1.2
    cfg_base["axes3d"]["label_pad"] = [2.4, 3.2, -1.0]
    cfg_base["annotate_slices_in_panel"] = None
    c_op = float(conduit_opacity)
    cfg_base["conduit"]["highlight_alpha"] = c_op
    cfg_base["conduit"]["alpha"] = min(0.25, c_op * 0.14)
    cfg_base["conduit"]["halo_alpha"] = min(0.25, c_op * 0.14)
    cfg_base["conduit"]["hidden_floor"] = 0.40

    cfg_base["arrows"]["show"] = True
    cfg_base["arrows"]["sample_mode"] = "three_point_plane"
    cfg_base["arrows"]["plane_z_ref"] = 0.17
    cfg_base["arrows"]["plane_x_ref"] = 25.00
    cfg_base["arrows"]["plane_slope_x"] = slope_3pt
    cfg_base["arrows"]["length"] = 0.068 * float(arrow_scale)
    cfg_base["arrows"]["log_decades"] = 2.8
    cfg_base["arrows"]["min_length_frac"] = 0.34
    cfg_base["arrows"]["max_length_frac"] = 1.35
    cfg_base["arrows"]["bg_scale"] = float(arrow_bg_scale)
    cfg_base["arrows"]["tube_scale"] = float(arrow_tube_scale)
    cfg_base["arrows"]["head_scale"] = float(arrow_head_scale)
    cfg_base["arrows"]["normalize_unit"] = False
    cfg_base["arrows"]["uniform_black"] = False

    # 第 3 行 Hy 专属切片：移除 X=18m 深蓝背景高墙与 Z=3.5m 遮挡，突出 Z=0.48m (+0.31m) 通道磁异常与 Y=124.25m 双极偶极
    slices_hy = [
        {"axis": "z", "pos": z25+.31,   "x_ref": 25.00, "slope_x": slope_3pt, "opacity": 0.92},
        {"axis": "x", "pos": 13.0,   "opacity": 0.58},
        {"axis": "y", "pos": 70.0,   "opacity": 0.48},
        {"axis": "y", "pos": 110.5,  "opacity": 0.48},
        {"axis": "y", "pos": 124.25, "opacity": 0.98},
        {"axis": "y", "pos": 138.0,  "opacity": 0.62},
        {"axis": "y", "pos": 170.0,  "opacity": 0.68},
    ]

    # 第 4 行 Tzy 专属切片：沿管轴 Z=0.17m 与 Y=124.25m 清晰呈现通道旁侧双极倾子特征
    slices_tzy = [
        {"axis": "z", "pos": z25,   "x_ref": 25.00, "slope_x": slope_3pt, "opacity": 0.92},
        {"axis": "x", "pos": 13.0,   "opacity": 0.58},
        {"axis": "y", "pos": 70.0,   "opacity": 0.48},
        {"axis": "y", "pos": 110.5,  "opacity": 0.48},
        {"axis": "y", "pos": 124.25, "opacity": 0.98},
        {"axis": "y", "pos": 138.0,  "opacity": 0.62},
        {"axis": "y", "pos": 170.0,  "opacity": 0.68},
    ]

    cfg_c = copy.deepcopy(cfg_base); cfg_c["slices"] = slices_row1_cutaway
    scene_cutaway = Scene(cfg_c, coords)
    cfg_f = copy.deepcopy(cfg_base); cfg_f["slices"] = slices_fields
    scene_field = Scene(cfg_f, coords)
    cfg_h = copy.deepcopy(cfg_base); cfg_h["slices"] = slices_hy
    scene_hy = Scene(cfg_h, coords)
    cfg_t = copy.deepcopy(cfg_base); cfg_t["slices"] = slices_tzy
    scene_tzy = Scene(cfg_t, coords)

    cols_def=[{"state":st,"conduit":None,"conduit_pts":None} for st in pkg_s["input_states"]]
    def _rows_for(lang):
        return pkg_s["row_defs"][lang]
    global_mref=1
    return {
        "coords": coords,
        "cfg_base": cfg_base,
        "scene_cutaway": scene_cutaway,
        "scene_field": scene_field,
        "scene_hy": scene_hy,
        "scene_tzy": scene_tzy,
        "global_mref": global_mref,
        "cols_def": cols_def,
        "rows_def": {"CN": _rows_for("CN"), "EN": _rows_for("EN")},
        "arrow_scale": float(arrow_scale),
        "arrow_bg_scale": float(arrow_bg_scale),
        "arrow_tube_scale": float(arrow_tube_scale),
        "arrow_head_scale": float(arrow_head_scale),
        "camera_zoom": float(camera_zoom),
        "conduit_opacity": float(conduit_opacity),
    }


def _ctx_matches_layout(ctx, layout):
    if ctx is None:
        return False
    checks = (
        ("arrow_scale", 2.00),
        ("arrow_bg_scale", 1.30),
        ("arrow_tube_scale", 1.15),
        ("arrow_head_scale", 1.25),
        ("camera_zoom", 1.05),
        ("conduit_opacity", 0.56),
    )
    return all(abs(float(ctx.get(k, dv)) - float(layout.get(k, dv))) <= 1e-4 for k, dv in checks)


def build_4x3_context_from_layout(pkg_s, pkg_t, layout):
    return build_4x3_context(
        pkg_s, pkg_t,
        arrow_scale=float(layout.get("arrow_scale", 2.00)),
        camera_zoom=float(layout.get("camera_zoom", 1.05)),
        arrow_bg_scale=float(layout.get("arrow_bg_scale", 1.30)),
        arrow_tube_scale=float(layout.get("arrow_tube_scale", 1.15)),
        arrow_head_scale=float(layout.get("arrow_head_scale", 1.25)),
        conduit_opacity=float(layout.get("conduit_opacity", 0.56)),
    )


def _configure_panel_axes_4x3(ax, c, z_top, x_majors=(0, 10, 20), all_panels_ticks=True):
    """统一配置 4x3 子图坐标轴与 2m(X,Z) / 10m(Y) 外伸全刻度线。"""
    if c == 0:
        ax.set_xticks(list(x_majors))
        ax.set_yticks([60, 120, 180])
        ax.set_zticks([0, 4, 8])
        ax.xaxis.set_tick_params(labelsize=10.5, pad=0.8, colors="#000000", length=0)
        ax.yaxis.set_tick_params(labelsize=10.5, pad=0.8, colors="#000000", length=0)
        ax.zaxis.set_tick_params(labelsize=10.5, pad=1.8, colors="#000000", length=0)
        # X/Y/Z 轴名称改由 fig.text 精确角度渲染，以便在交互式 HTML Studio 中自由拖动定位
        ax.set_xlabel("")
        ax.set_ylabel("")
        ax.set_zlabel("")
        for axis3d in (ax.xaxis, ax.yaxis, ax.zaxis):
            axis3d.line.set_color("#000000")
            axis3d.line.set_linewidth(0.75)
            axis3d.label.set_color("#000000")
            axis3d.label.set_fontsize(10.5)
        draw_3d_outward_ticks(ax, z_top=z_top, x_majors=x_majors, draw_z_spine=False)
    elif all_panels_ticks:
        draw_3d_outward_ticks(ax, z_top=z_top, x_majors=x_majors, draw_z_spine=True)


def _build_colorbar_4x3(fig, cax_rect, r_item):
    """在指定画布矩形内构建无标题（标题分离可拖动）的 SCI 纵向色标。"""
    fld_name = r_item["field"]
    cb_spec = r_item["spec"]
    cur_cmap = r_item["cmap"]
    cax = fig.add_axes(cax_rect)
    cb = fig.colorbar(
        ScalarMappable(norm=make_master_norm(cb_spec), cmap=cur_cmap),
        cax=cax, orientation="vertical", extend=cb_spec.get("extend","neither"),
    )
    if fld_name == "sigma":
        tick_labs = [fmt_tick(v) if v>=1 else ("%g"%v) for v in cb_spec["ticks"]]
        cb.set_ticks(cb_spec["ticks"], labels=tick_labs)
    else:
        cb.set_ticks(cb_spec["ticks"], labels=[fmt_tick(v) for v in cb_spec["ticks"]])

    cb.minorticks_off()
    cb.ax.tick_params(
        labelsize=10.5, direction="out", length=2.8, width=0.6,
        pad=2.0, colors="#000000",
    )
    cb.outline.set_linewidth(0.6)
    cb.outline.set_edgecolor("#1e293b")
    cb.ax.yaxis.set_ticks_position("right")
    cb.ax.yaxis.set_label_position("right")
    for lev in cb_spec.get("contour_levels", []):
        cb.ax.axhline(lev, color="#0f172a", lw=0.45, alpha=0.45)
    return cb


def render_master_4x3_from_layout(pkg_s, pkg_t, layout, lang="CN", dpi=600, ctx=None):
    """按精确布局 JSON 渲染 600 DPI 正式 PNG 与矢量 PDF。"""
    if not _ctx_matches_layout(ctx, layout):
        ctx = build_4x3_context_from_layout(pkg_s, pkg_t, layout)

    coords = ctx["coords"]
    rows_def = ctx["rows_def"][lang]
    cols_def = ctx["cols_def"]
    W = float(layout["width_in"])
    H = float(layout["height_in"])
    fs = float(layout.get("font_size", 10.5))
    x_majors = tuple(layout.get("x_major_ticks", [0, 10, 20]))
    all_ticks = bool(layout.get("all_panels_ticks", True))
    z_top = 500.0
    letters = "abcdefghijkl"

    col_models = (
        ["完整坝体", "直通道", "三叉通道"]
        if lang == "CN"
        else ["Intact dam", "Single channel", "Three-branch channel"]
    )
    rc, latin = configure_fonts(lang, fs)

    with plt.rc_context(rc):
        fig = plt.figure(figsize=(W, H))

        ax_panel_a = None
        for r, r_item in enumerate(rows_def):
            fld_name = r_item["field"]
            cur_cmap = r_item["cmap"]
            p_spec = r_item["spec"]
            is_cut = r_item["is_cutaway"]
            cur_scene = (
                ctx["scene_cutaway"] if is_cut
                else (ctx.get("scene_hy", ctx["scene_field"]) if fld_name == "Hy"
                      else (ctx.get("scene_tzy", ctx["scene_field"]) if fld_name == "Tzy" else ctx["scene_field"]))
            )

            for c, col_info in enumerate(cols_def):
                rect = [float(v) for v in layout["panels"][r][c]]
                ax = fig.add_axes(rect, projection="3d")
                if r == 0 and c == 0:
                    ax_panel_a = ax
                ax.computed_zorder = False
                ax.patch.set_alpha(0.0)

                render_master_panel(
                    ax, cur_scene, coords, col_info["state"], fld_name,
                    make_master_norm(p_spec), cur_cmap,
                    p_spec.get("contour_levels", []),
                    show_contours=True, conduit=col_info["conduit"],
                    is_row1_cutaway=is_cut, conduit_pts=col_info["conduit_pts"],
                    global_mref=ctx["global_mref"], z_top=z_top,
                    show_axes=(c == 0),
                )
                for im in ax.images:
                    im.set_clip_path(None); im.set_clip_on(False)
                for col in ax.collections:
                    col.set_clip_path(None); col.set_clip_on(False)
                for art in ax.get_children():
                    try:
                        art.set_clip_on(False)
                    except Exception:
                        pass
                ax.set_rasterization_zorder(z_top + 1)
                _configure_panel_axes_4x3(ax, c, z_top, x_majors=x_majors, all_panels_ticks=all_ticks)

            # 右侧 SCI 纵向色标
            cax_rect = [float(v) for v in layout["colorbars"][r]]
            _build_colorbar_4x3(fig, cax_rect, r_item)

        # 绘制所有精确定位文字标签
        labels = layout["labels"]
        for r in range(4):
            for c in range(3):
                letter = letters[r * 3 + c]
                lb = labels[f"sub_{r}_{c}"]
                fig.text(
                    float(lb["x"]), float(lb["y"]), f"({letter})",
                    fontsize=fs, fontweight="bold" if lb.get("bold", True) else "normal",
                    va=lb.get("va", "bottom"), ha=lb.get("ha", "left"),
                    rotation=float(lb.get("rotation", 0.0)),
                    family=latin, color="#000000",
                )
            for key_name, text_val in (
                (f"xlabel_{r}", "X (m)"),
                (f"ylabel_{r}", "Y (m)"),
                (f"zlabel_{r}", "Z (m)"),
                (f"cblabel_{r}", rows_def[r]["cb_label"]),
            ):
                lb = labels[key_name]
                extra_kw = {"multialignment": "center", "linespacing": 1.05} if "\n" in text_val else {}
                if not key_name.startswith("cblabel_"):
                    extra_kw["family"] = latin
                x_pos = float(lb["x"]) + (0.012 if (key_name.startswith("cblabel_") and "\n" in text_val) else 0.0)
                fig.text(
                    x_pos, float(lb["y"]), text_val,
                    fontsize=fs, fontweight="bold" if lb.get("bold", False) else "normal",
                    va=lb.get("va", "center"), ha=lb.get("ha", "center"),
                    rotation=float(lb.get("rotation", 0.0)),
                    color="#000000", **extra_kw,
                )

        for c in range(3):
            lb = labels[f"model_{c}"]
            fig.text(
                float(lb["x"]), float(lb["y"]), col_models[c],
                fontsize=fs, fontweight="bold" if lb.get("bold", True) else "normal",
                va=lb.get("va", "bottom"), ha=lb.get("ha", "left"),
                rotation=float(lb.get("rotation", 0.0)),
                color="#000000",
            )

        # 子图 (a) 迎水面 (Upstream) 与背水面 (Downstream) 坡面标注
        if ax_panel_a is not None:
            fig.canvas.draw()
            inv_fig = fig.transFigure.inverted()

            def _proj_a(pt3):
                px, py, _ = proj3d.proj_transform(pt3[0], pt3[1], pt3[2], ax_panel_a.get_proj())
                return inv_fig.transform(ax_panel_a.transData.transform([[px, py]]))[0]

            p_up = _proj_a([5.5, 162.0, 2.75])
            p_dn = _proj_a([20.5, 102.0, 4.75])
            lbl_up = "迎水面" if lang == "CN" else "Upstream"
            lbl_dn = "背水面" if lang == "CN" else "Downstream"
            ann_kw = dict(
                xycoords="figure fraction", textcoords="figure fraction",
                fontsize=fs, fontweight="normal", color="#000000", va="center",
                arrowprops=dict(arrowstyle="->", color="#000000", lw=0.72, shrinkA=1.5, shrinkB=1.5),
                bbox=dict(boxstyle="round,pad=0.08", facecolor="#ffffff", edgecolor="none", alpha=0.78),
            )
            if lang == "EN":
                ann_kw["family"] = latin
            fig.add_artist(plt.matplotlib.text.Annotation(
                lbl_up, xy=p_up, xytext=(0.032, 0.923), ha="left", **ann_kw,
            ))
            fig.add_artist(plt.matplotlib.text.Annotation(
                lbl_dn, xy=p_dn, xytext=(0.285, 0.913), ha="center", **ann_kw,
            ))

        # Fixed print-space placements are set in plot.py; raster and PDF use the same anchors.
        prefix = f"Figure_Master_Multiphysics_4x3_Direct_{lang}"
        png_path = os.path.join(OUTPUT_DIR, f"{prefix}.png")
        pdf_path = os.path.join(OUTPUT_DIR, f"{prefix}.pdf")

        print(f"[*] 正在保存 {dpi} DPI 4x3 SCI 对比总图: {png_path} ...")
        fig.savefig(png_path, dpi=dpi)
        print(f"[*] 正在保存矢量 PDF 总图: {pdf_path} ...")
        fig.savefig(pdf_path,dpi=dpi)
        if plt.rcParams.get("savefig.transparent"):pass
        plt.close(fig)

    return png_path, pdf_path
