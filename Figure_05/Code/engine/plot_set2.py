# -*- coding: utf-8 -*-
"""Render the scientific plate from the separate four-column publication CSVs."""
import json
import os
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, FixedLocator
from matplotlib.transforms import blended_transform_factory
import matplotlib.patheffects as pe

CODE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ["DATA_ROOT"]) if os.environ.get("DATA_ROOT") else CODE_DIR / "data"
OUT_DIR = Path(os.environ["OUTPUT_DIR"]) if os.environ.get("OUTPUT_DIR") else CODE_DIR / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FS = 10.5
W_MM = 163.8
for tf in [r"C:\Windows\Fonts\times.ttf", r"C:\Windows\Fonts\timesbd.ttf",
           r"C:\Windows\Fonts\timesi.ttf", r"C:\Windows\Fonts\timesbi.ttf"]:
    if Path(tf).exists():
        font_manager.fontManager.addfont(tf)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman"],
    "font.size": FS,
    "axes.titlesize": FS,
    "axes.labelsize": FS,
    "xtick.labelsize": FS,
    "ytick.labelsize": FS,
    "legend.fontsize": FS,
    "mathtext.fontset": "custom",
    "mathtext.rm": "Times New Roman",
    "mathtext.it": "Times New Roman:italic",
    "mathtext.bf": "Times New Roman:bold",
    "mathtext.fallback": "stix",
    "axes.unicode_minus": True,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "path.simplify": False,
    "svg.fonttype": "none",
    "pdf.fonttype": 42,
})

KEYS = [
    ["Hx_abs_mA_m", "Hy_abs_mA_m", "Hz_abs_mA_m"],
    ["d_Hx_abs_dY_mA_m2", "d_Hy_abs_dY_mA_m2", "d_Hz_abs_dY_mA_m2"],
    ["log_Tzx", "log_Tzy", "log_T_combined"],
    ["grad_log_Tzx", "grad_log_Tzy", "grad_log_T_combined"],
]
SUBS = ["x", "y", "z"]
TSUB = ["zx", "zy", "c"]
UNITS = ["mA/m", "mA/m$^2$", "1", "1/m"]


ANNO_CFG_PATH = CODE_DIR / "annotation_config.json"

DEFAULT_ANNO_CFG = {
    "upstream": {
        "text": "Upstream",
        "xy": [124.25, 5.0],
        "xytext": [148.35, 3.3],
        "ha": "center",
        "va": "top",
        "fontsize": 7.5,
        "halo": True,
        "bbox": False,
        "show_marker": True,
        "show_arrow": True,
    },
    "downstream": {
        "text": "Downstream",
        "xy": [124.25, 21.85],
        "xytext": [152.5, 22.8],
        "ha": "center",
        "va": "bottom",
        "fontsize": 7.5,
        "halo": True,
        "bbox": False,
        "show_marker": True,
        "show_arrow": True,
    },
}


def load_anno_cfg() -> dict:
    if ANNO_CFG_PATH.exists():
        try:
            with open(ANNO_CFG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            out = json.loads(json.dumps(DEFAULT_ANNO_CFG))
            for k in ("upstream", "downstream"):
                if k in data and isinstance(data[k], dict):
                    out[k].update(data[k])
            return out
        except Exception:
            pass
    return json.loads(json.dumps(DEFAULT_ANNO_CFG))


def _clip_proj_xmax(ch: pd.DataFrame, x_max: float = 22.0) -> tuple[np.ndarray, np.ndarray]:
    """按 X_m <= x_max 裁剪通道投影折线，并在 X_m == x_max 处插值精确端点。"""
    ch = ch.sort_values("Point_Index").reset_index(drop=True)
    xs = ch.X_m.to_numpy(float)
    ys = ch.Y_m.to_numpy(float)
    ox, oy = [], []
    for k in range(len(xs)):
        if xs[k] <= x_max + 1e-9:
            if k > 0 and xs[k - 1] > x_max + 1e-9:
                t = (x_max - xs[k - 1]) / (xs[k] - xs[k - 1])
                ox.append(x_max)
                oy.append(ys[k - 1] + t * (ys[k] - ys[k - 1]))
            ox.append(xs[k])
            oy.append(ys[k])
        elif k > 0 and xs[k - 1] <= x_max + 1e-9:
            t = (x_max - xs[k - 1]) / (xs[k] - xs[k - 1])
            ox.append(x_max)
            oy.append(ys[k - 1] + t * (ys[k] - ys[k - 1]))
    return np.asarray(oy, float), np.asarray(ox, float)


def panel_title(i: int, j: int) -> str:
    c = SUBS[i]
    t = TSUB[i]
    letter = chr(97 + i * 4 + j)
    if j == 0:
        return rf"({letter}) $|H_{c}|$"
    if j == 1:
        return rf"({letter}) $g_{c}$"
    if j == 2:
        return rf"({letter}) $\log_{{10}}T_{{{t}}}$"
    return rf"({letter}) $G_{{{t}}}$"


def fmt_2g(v, pos=None):
    if abs(v) >= 99.5 and abs(v) < 1e4:
        return f"{round(v):d}"
    s = f"{v:.2g}"
    if "e" in s:
        s = f"{v:.1e}"
    return s.replace("-", "\u2212")


from plot_csv import read_group

def load_line(mode,line_idx,state,cache):
    k=(mode,line_idx,state)
    if k not in cache:
        cache[k]=read_group(Path(os.environ['PLOT_DATA_ROOT']),mode,f"L{line_idx}",{"无渗漏":"NoLeak","渗漏":"Leakage"}[state])
    return cache[k]

def display_curve(y, v):
    x = np.r_[np.concatenate([np.linspace(y[i], y[i + 1], 6, endpoint=False) for i in range(len(y) - 1)]), y[-1]]
    out = np.full(x.shape, np.nan)
    valid = np.isfinite(v)
    edges = np.diff(np.r_[False, valid, False].astype(int))
    for a, b in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)):
        if b - a >= 2:
            m = (x >= y[a]) & (x <= y[b - 1])
            out[m] = PchipInterpolator(y[a:b], v[a:b])(x[m])
        elif b - a == 1:
            out[np.isclose(x, y[a], rtol=0, atol=1e-9)] = v[a]
    return x, out


def prepare_surface(mode):
    data=read_group(Path(os.environ['PLOT_DATA_ROOT']),mode,"Surface","Leakage")
    projection=pd.DataFrame(json.loads((CODE_DIR/"channel_projection.json").read_text(encoding="utf8")))
    return data,projection

def build_fig45(mode: str, dpi: int = 600, x_max: float = 22.0, show_annotations: bool = True, base_png_out: Path | None = None):
    if x_max != 22.0:
        raise ValueError("These publication plotting data cover the original 22 m X limit.")
    sd, proj=prepare_surface(mode)
    xx = np.sort(sd.X_m.unique())
    yy = np.sort(sd.Y_m.unique())
    cache = {}

    Wpt = W_MM / 25.4 * 72.0
    Hp = 86.0
    Tt = 15.0
    gapr = 9.0
    bot = 32.0
    top = 13.0
    Hpt = top + 3 * (Tt + Hp) + 2 * gapr + bot
    fig = plt.figure(figsize=(Wpt / 72.0, Hpt / 72.0), facecolor="white")

    # 与最新画图最终版一致：仅第 0 列显示 Y 轴坐标刻度，第 4 列左侧标注 L1–L5，量纲绘于色标顶部且色标底端与面板底部对齐
    left0 = 33.0
    cbg = 2.5
    cbw = 4.5
    cbt_cols = [30.0, 34.0, 26.0, 28.0]
    ytk_cols = [5.5, 5.5, 23.5]
    right = 4.0
    P = (Wpt - left0 - right - 4 * (cbg + cbw) - sum(cbt_cols) - sum(ytk_cols)) / 4.0
    xs = [left0]
    for j in range(1, 4):
        xs.append(xs[-1] + P + cbg + cbw + cbt_cols[j - 1] + ytk_cols[j - 1])
    ybs = [Hpt - top - (i + 1) * (Tt + Hp) - i * gapr for i in range(3)]

    for i in range(3):
        for j in range(4):
            key = KEYS[j][i]
            ax = fig.add_axes([xs[j] / Wpt, ybs[i] / Hpt, P / Wpt, Hp / Hpt])
            mat = sd.pivot(index="X_m", columns="Y_m", values=key).reindex(index=xx, columns=yy).to_numpy()
            vv = mat[np.isfinite(mat)]
            vmin, vmax = float(vv.min()), float(vv.max())
            if vmin == vmax:
                vmin -= 1e-10
                vmax += 1e-10
            levels = np.linspace(vmin, vmax, 50)
            ax.contourf(yy, xx, np.ma.masked_invalid(mat), levels=levels, cmap="rainbow", alpha=0.72, zorder=0)
            im = ScalarMappable(norm=Normalize(vmin=levels[0], vmax=levels[-1]), cmap="rainbow")

            groups = proj.groupby("Branch", sort=False) if "Branch" in proj.columns else [("c", proj)]
            for _, ch in groups:
                cy, cx_ = _clip_proj_xmax(ch, x_max=x_max)
                if len(cx_) >= 2:
                    ax.plot(cy, cx_, color="#e11d74", ls=(0, (4.5, 2)), lw=0.85, alpha=0.85, zorder=2,
                            path_effects=[pe.Stroke(linewidth=1.15, foreground="white"), pe.Normal()])

            for l in range(1, 6):
                bg = load_line(mode, l, "无渗漏", cache)
                lk = load_line(mode, l, "渗漏", cache)
                y = bg.Y_m.to_numpy()
                pos = float(bg.X_m.iloc[0])
                a = bg[key].to_numpy(float)
                b = lk[key].to_numpy(float)
                w = np.r_[a[np.isfinite(a)], b[np.isfinite(b)]]
                max_off = {1: 1.25, 2: 1.38, 3: 1.80, 4: 0.72, 5: 0.42}[l]
                if len(w) and float(w.max() - w.min()) > 1e-12:
                    vmin_l, vmax_l = float(w.min()), float(w.max())
                    mid_l = 0.5 * (vmin_l + vmax_l)
                    half_l = 0.5 * (vmax_l - vmin_l)
                    oa = (a - mid_l) / half_l * max_off
                    ob = (b - mid_l) / half_l * max_off
                else:
                    oa = np.zeros_like(a)
                    ob = np.zeros_like(b)
                rx, ra = display_curve(y, pos + oa)
                _, rb = display_curve(y, pos + ob)
                ax.axhline(pos, color="white", alpha=0.55, lw=0.45, zorder=1)
                ax.axhline(pos, color="#1e293b", alpha=0.25, lw=0.25, zorder=1.1)
                ax.fill_between(rx, ra, rb, where=np.isfinite(ra) & np.isfinite(rb),
                                color="#ff7a00", alpha=0.92, lw=0, zorder=3)
                ax.plot(rx, rb, color="#002b80", lw=0.95, zorder=4,
                        path_effects=[
                            pe.Stroke(linewidth=1.35, foreground="white"),
                            pe.Normal(),
                        ])
                ax.plot(rx, ra, color="#111827", ls=(0, (3.0, 1.8)), lw=0.78, zorder=5)
                if j == 3:
                    bl = blended_transform_factory(ax.transAxes, ax.transData)
                    ty = pos + {5: 0.45, 4: -0.65}.get(l, 0.0)
                    ax.text(-0.04, ty, f"L{l}", transform=bl, ha="right", va="center",
                            fontsize=FS, color="#111827", zorder=9)

            ax.set_xlim(89.25, 159.25)
            ax.set_ylim(4.0, float(x_max))
            ax.yaxis.set_major_locator(FixedLocator([5, 10, 15, 20]))
            ax.xaxis.set_major_locator(FixedLocator([100, 125, 150]))
            ax.tick_params(labelsize=FS, length=2.0, pad=1.5)
            if j > 0:
                ax.tick_params(labelleft=False)
            if i < 2:
                ax.tick_params(labelbottom=False)

            ax.text(0.0, 1.0, panel_title(i, j), transform=ax.transAxes,
                    ha="left", va="bottom", fontsize=FS)
            if j == 0:
                ax.set_ylabel("Across-dam $X$ (m)", fontsize=FS, labelpad=0)
                ax.yaxis.set_label_coords(-(left0 - 11.0) / P, 0.5)
            if i == 0 and j == 0 and show_annotations:
                anno_cfg = load_anno_cfg()
                halo = [pe.Stroke(linewidth=2.2, foreground="white"), pe.Normal()]
                for key_a in ("upstream", "downstream"):
                    ac = anno_cfg[key_a]
                    xy = tuple(float(v) for v in ac["xy"])
                    xytext = tuple(float(v) for v in ac["xytext"])
                    if ac.get("show_marker", True):
                        ax.plot([xy[0]], [xy[1]], ls="none", marker="o", ms=3.2,
                                mfc="#fde047", mec="#111827", mew=0.6, zorder=10, clip_on=False)
                    kw = dict(
                        xy=xy, xytext=xytext,
                        ha=ac.get("ha", "center"), va=ac.get("va", "center"),
                        fontsize=float(ac.get("fontsize", 7.5)), linespacing=0.95, color="#111827",
                        annotation_clip=False, clip_on=False, zorder=11,
                    )
                    if ac.get("bbox", False):
                        kw["bbox"] = dict(facecolor="white", alpha=0.86, edgecolor="none", pad=0.5)
                    if ac.get("show_arrow", True):
                        kw["arrowprops"] = dict(arrowstyle="-|>", color="#111827", lw=0.75,
                                                shrinkA=1, shrinkB=2.8, mutation_scale=7)
                    t_ann = ax.annotate(ac["text"], **kw)
                    if ac.get("halo", True):
                        t_ann.set_path_effects(halo)

            cb_h = Hp - 15.0
            cax = fig.add_axes([(xs[j] + P + cbg) / Wpt, ybs[i] / Hpt, cbw / Wpt, cb_h / Hpt])
            cb = fig.colorbar(im, cax=cax, ticks=np.linspace(levels[0], levels[-1], 4),
                              format=FuncFormatter(fmt_2g))
            cb.ax.tick_params(labelsize=FS, length=1.8, pad=1.2, width=0.5)
            cb.outline.set_linewidth(0.5)
            if j != 2:
                fig.text((xs[j] + P + cbg) / Wpt, (ybs[i] + cb_h + 6.0) / Hpt, UNITS[j],
                         ha="left", va="bottom", fontsize=FS, color="#111827")

    handles = [
        Line2D([], [], color="#111827", ls=(0, (3.0, 1.8)), lw=0.82, label="No leak"),
        Line2D([], [], color="#002b80", lw=1.0, label="Leakage"),
        Patch(facecolor="#ff7a00", alpha=0.92, edgecolor="none", label="Diff."),
        Line2D([], [], color="#e11d74", ls=(0, (4.5, 2)), lw=0.95, label="Channel proj."),
    ]
    yl = 7.5 / Hpt
    txt = fig.text(0.5, yl, "Along-dam $Y$ (m)", ha="left", va="center", fontsize=FS)
    leg = fig.legend(handles=handles, loc="center left", bbox_to_anchor=(0.5, yl), ncol=4, frameon=False,
                     fontsize=FS, handlelength=1.35, handletextpad=0.35, columnspacing=0.85,
                     borderaxespad=0, borderpad=0)
    fig.canvas.draw()
    ren = fig.canvas.get_renderer()
    inv = fig.transFigure.inverted()
    tb = inv.transform(txt.get_window_extent(ren))
    lb = inv.transform(leg.get_window_extent(ren))
    tw = tb[1, 0] - tb[0, 0]
    lw_ = lb[1, 0] - lb[0, 0]
    gap = 12.0 / Wpt
    cx = (xs[0] + xs[3] + P) / 2.0 / Wpt
    sx = max(4.0 / Wpt, cx - (tw + gap + lw_) / 2.0)
    txt.set_position((sx, yl))
    leg.set_bbox_to_anchor((sx + tw + gap, yl))

    if base_png_out is not None:
        base_png_out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(base_png_out, dpi=dpi, facecolor="white")
        meta = {
            "w_pt": Wpt, "h_pt": Hpt,
            "ax_rect": [xs[0] / Wpt, ybs[0] / Hpt, P / Wpt, Hp / Hpt],
            "xlim": [89.25, 159.25], "ylim": [4.0, float(x_max)],
        }
        plt.close(fig)
        return meta

    stem = "Fig4_Single_channel_surface_response_FINAL" if mode == "single" else "Fig5_Branched_channel_surface_response_FINAL"
    p_png = OUT_DIR / f"{stem}.png"
    p_jpg = OUT_DIR / f"{stem}.jpg"
    fig.savefig(p_png, dpi=dpi, facecolor="white")
    fig.savefig(p_jpg, dpi=dpi, facecolor="white", pil_kwargs={"quality": 95})
    plt.close(fig)
    print(f"[{stem}] Saved PNG/JPG ({dpi} dpi) -> {OUT_DIR}")
    return p_png, p_jpg


def main():
    build_fig45("single", dpi=600)
    build_fig45("triple", dpi=600)


if __name__ == "__main__":
    main()
