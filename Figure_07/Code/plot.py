"""Replot Figure 07 from the consolidated CSVs in ../Data."""
import json
import os
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
from matplotlib.offsetbox import TextArea, HPacker, VPacker, AnnotationBbox

PKG_DIR = Path(__file__).resolve().parent
import tempfile as _tf
_TD = _tf.TemporaryDirectory(prefix="fig67_")
DATA_DIR = Path(_TD.name)

def _unpack_sweep_data(src_dir: Path, dst_dir: Path):
    """Unpack the consolidated Fig07a1-c3 profile CSVs into the filenames plot_profiles.json expects."""
    import csv as _csv
    rows_map = [(1, 'Frequency', {'NoLeak_64Hz': 'L2_NoLeak_Frequency_64Hz', 'Leak_64Hz': 'L2_Leak_Frequency_64Hz', 'NoLeak_256Hz': 'L2_NoLeak_Reference_Frequency_256Hz', 'Leak_256Hz': 'L2_Leak_Reference_Frequency_256Hz_WaterLevel_3.75m_ElectrodeX_-56.8m', 'NoLeak_384Hz': 'L2_NoLeak_Frequency_384Hz', 'Leak_384Hz': 'L2_Leak_Frequency_384Hz', 'NoLeak_512Hz': 'L2_NoLeak_Frequency_512Hz', 'Leak_512Hz': 'L2_Leak_Frequency_512Hz'}), (2, 'WaterLevel', {'NoLeak_ref': 'L2_NoLeak_Reference_Frequency_256Hz', 'Hw_2.0m': 'L2_Leak_WaterLevel_2m_256Hz', 'Hw_3.75m': 'L2_Leak_Reference_Frequency_256Hz_WaterLevel_3.75m_ElectrodeX_-56.8m', 'Hw_5.0m': 'L2_Leak_WaterLevel_5m_256Hz', 'Hw_6.0m': 'L2_Leak_WaterLevel_6m_256Hz'}), (3, 'ElectrodeX', {'NoLeak_ref': 'L2_NoLeak_Reference_Frequency_256Hz', 'Xneg_-42.6m': 'L2_Leak_ElectrodeX_-42.6m_256Hz', 'Xneg_-49.7m': 'L2_Leak_ElectrodeX_-49.7m_256Hz', 'Xneg_-56.8m': 'L2_Leak_Reference_Frequency_256Hz_WaterLevel_3.75m_ElectrodeX_-56.8m', 'Xneg_-63.9m': 'L2_Leak_ElectrodeX_-63.9m_256Hz'})]
    q_map = [
        ('a', 'Hy_mA_per_m',  'Hy_Amplitude_mA_per_m'),
        ('b', 'gz_mA_per_m2', 'gz_mA_per_m2'),
        ('c', 'Gzy_per_m',    'Gzy_per_m'),
    ]
    written = set()
    for ri, rname, series_to_stem in rows_map:
        for cl, q_lbl, q_suf in q_map:
            fn = f'Fig07{cl}{ri}_{rname}_{q_lbl}.csv'
            writers = {}; files = []
            try:
                with (src_dir / fn).open('r', encoding='utf-8-sig', newline='') as f:
                    r = _csv.reader(f); next(r)
                    for ser, _pval, x, y, z, v in r:
                        stem = series_to_stem[ser]
                        out_name = f'{stem}_{q_suf}.csv'
                        if out_name in written: continue
                        if out_name not in writers:
                            fo = (dst_dir / out_name).open('w', encoding='utf-8', newline='')
                            files.append(fo); w = _csv.writer(fo); w.writerow(['x','y','z','value']); writers[out_name] = w
                        writers[out_name].writerow([x, y, z, v])
            finally:
                for fo in files: fo.close()
                written.update(writers.keys())

_unpack_sweep_data(PKG_DIR.parent / "Data", DATA_DIR)
import sys as _sys
_out_cli = _sys.argv[_sys.argv.index("--out")+1] if "--out" in _sys.argv else None
OUT_DIR = Path(_out_cli or os.environ.get("OUTPUT_DIR") or (PKG_DIR.parent / "Figures"))
OUT_DIR.mkdir(parents=True,exist_ok=True)
with (PKG_DIR / "plot_profiles.json").open(encoding="utf-8") as f:
    _CONFIG = json.load(f)
ARCHIVED_LAYOUT = _CONFIG["sweep_layout"]
PROFILE_BY_CASE = _CONFIG["case_profiles"]
PROFILE_FILES = _CONFIG["profile_files"]

FS = 10.5
W_MM = 163.8
H_MM = 118.6
COLORS = ["#00529b", "#b43c00", "#007348", "#8c239e"]
STYLES = ["-", (0, (6, 2)), (0, (4, 2, 1, 2)), (0, (1.2, 2))]
MARKERS = ["o", "s", "^", "D"]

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


def load_l2_dat(raw_dir: Path, case_name: str, state: str, cache: dict) -> pd.DataFrame:
    """Read the plotted arrays as saved; do not interpolate, smooth or renormalize again."""
    pid = PROFILE_BY_CASE[case_name+"|"+state]
    if pid not in cache:
        df = None
        for key, filename in PROFILE_FILES[pid].items():
            t = pd.read_csv(raw_dir/filename, float_precision="round_trip")
            if list(t.columns) != ["x","y","z","value"] or len(t) != 701:
                raise ValueError(f"Invalid 4-column L2 profile: {filename}")
            coords = t[["x","y","z"]].to_numpy()
            if not np.isfinite(t.to_numpy()).all():
                raise ValueError(f"Non-finite sample: {filename}")
            if df is None:
                df = pd.DataFrame(coords, columns=["X_m","Y_m","Z_m"])
                if not np.all(np.diff(df.Y_m)>0):
                    raise ValueError(f"Non-monotone Y: {filename}")
            elif not np.array_equal(coords, df[["X_m","Y_m","Z_m"]].to_numpy()):
                raise ValueError(f"Station mismatch: {filename}")
            df[key]=t.value.to_numpy()
        cache[pid]=df
    return cache[pid]


def apply_min_rel_ylim(ax, vals, min_rel_span: float = 0.03, pad_frac: float = 0.12):
    vals = np.asarray(vals, float)
    vals = vals[np.isfinite(vals)]
    if len(vals) == 0:
        return
    vmin, vmax = float(vals.min()), float(vals.max())
    mean = 0.5 * (vmin + vmax)
    span = vmax - vmin
    min_span = max(min_rel_span * abs(mean), 1e-6)
    if span < min_span:
        half = 0.5 * min_span
        ax.set_ylim(mean - half, mean + half)
    else:
        pad = pad_frac * span
        ax.set_ylim(vmin - pad, vmax + pad)


def add_peak_title(ax):
    fp = dict(size=FS, family="Times New Roman")
    t1 = TextArea("Peak values", textprops=dict(color="#1f2937", **fp))
    parts = [
        TextArea("(", textprops=dict(color="#1f2937", **fp)),
        TextArea(r"$|H_y|$", textprops=dict(color="#00529b", **fp)),
        TextArea(", ", textprops=dict(color="#1f2937", **fp)),
        TextArea(r"$|G_{zy}|$", textprops=dict(color="#b43c00", **fp)),
        TextArea(")", textprops=dict(color="#1f2937", **fp)),
    ]
    hp = HPacker(children=parts, align="baseline", pad=0, sep=0)
    vp = VPacker(children=[t1, hp], align="center", pad=0, sep=2.5)
    ab = AnnotationBbox(vp, (0.5, 1.0), xycoords="axes fraction", box_alignment=(0.5, 0),
                        pad=0, frameon=False, xybox=(0, 3), boxcoords="offset points")
    ax.add_artist(ab)


def build_fig67(is_ext: bool, dpi: int = 600):
    raw_dir=DATA_DIR
    stem=f"Figure_07_{dpi}dpi"
    if is_ext:
        xlabels = ["Frequency $f$ (Hz)", "Water level $H_w$ (m)", r"Neg. electrode $X_{\mathrm{neg}}$ (m)"]
    else:
        xlabels = ["Dam height $H_b$ (m)", "Channel size $L_{sl}$ (m)", r"Channel porosity $\phi_c$"]
    mapping=ARCHIVED_LAYOUT
    cache = {}
    base_ref = load_l2_dat(raw_dir, "case_de726d7fec", "background", cache)

    Wpt = W_MM / 25.4 * 72.0
    Hpt = H_MM / 25.4 * 72.0
    fig = plt.figure(figsize=(Wpt / 72.0, Hpt / 72.0), facecolor="white")

    Wc = 78.0
    Hr = 64.0
    xs = [24.0, 24.0 + Wc + 29.0, 24.0 + 2 * Wc + 29.0 + 33.0, 24.0 + 3 * Wc + 29.0 + 33.0 + 28.0]
    yb = [Hpt - 34.0 - Hr, Hpt - 34.0 - 2 * Hr - 30.0, Hpt - 34.0 - 3 * Hr - 60.0]
    rect = lambda x0, y0: [x0 / Wpt, y0 / Hpt, Wc / Wpt, Hr / Hpt]

    col_titles = [
        r"$|H_y|$" + "\n(mA/m)",
        r"$g_z$" + "\n" + r"(mA/m$^2$)",
        r"$G_{zy}$" + "\n(1/m)",
    ]
    keys = ["Hy_abs_mA_m", "d_Hz_abs_dY_mA_m2", "grad_log_Tzy"]

    for row, fac in enumerate(mapping["factors"]):
        levels = fac["levels"]
        labels = [lv["level"].replace("-", "\u2212") for lv in levels]
        x = np.array([float(lv["level"].split()[0]) for lv in levels], float)
        cases = [lv["case"] for lv in levels]
        ds = [load_l2_dat(raw_dir, c, "leak", cache) for c in cases]
        is_freq = is_ext and row == 0
        ref = [load_l2_dat(raw_dir, c, "background", cache) for c in cases] if is_freq else base_ref

        for col, key in enumerate(keys):
            ax = fig.add_axes(rect(xs[col], yb[row]))
            if row == 0:
                ax.set_title(col_titles[col], fontsize=FS, pad=3, linespacing=1.15)
            ax.grid(True, color="#e5e7eb", lw=0.3)
            refs = ref if isinstance(ref, list) else [ref]
            for rf in refs:
                yp = rf.Y_m.to_numpy()
                al = 0.55 if isinstance(ref, list) else 1.0
                ax.plot(yp, rf[key].to_numpy(), color="#333333", ls=(0, (5, 2.5)), lw=0.7, alpha=al)
                ax.plot(yp[::28], rf[key].to_numpy()[::28], color="#333333", marker="o", ls="none",
                        ms=2.2, mec="white", mew=0.3, alpha=al)
            for i, d in enumerate(ds):
                y = d.Y_m.to_numpy()
                v = d[key].to_numpy()
                ax.plot(y, v, color=COLORS[i], ls=STYLES[i], lw=0.85)
                ax.plot(y[::28], v[::28], color=COLORS[i], marker=MARKERS[i], ls="none",
                        ms=2.2, mec="white", mew=0.3)
            ax.axvline(124.25, color="#888888", ls=":", lw=0.55)
            yy = refs[0].Y_m.to_numpy()
            ax.set_xlim(yy[0], yy[-1])
            ax.tick_params(length=2.0, pad=1.5, labelsize=FS)
            ax.yaxis.set_major_locator(MaxNLocator(nbins=3))
            ax.xaxis.set_major_locator(MaxNLocator(nbins=3))
            if row != 2:
                ax.tick_params(labelbottom=False)
            if col == 1:
                # Lower left is clear of the data for panels (b1), (b2) and (b3).
                ax.text(0.04, 0.055, f"(b{row + 1})", transform=ax.transAxes,
                        va="bottom", ha="left", fontsize=FS)
            else:
                ax.text(0.04, 0.95, f"({'abc'[col]}{row + 1})", transform=ax.transAxes,
                        va="top", ha="left", fontsize=FS,
                        bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", pad=0.3))

        hd = [Line2D([], [], color="#333333", ls=(0, (5, 2.5)), lw=0.7, marker="o", ms=2.2,
                     mec="white", mew=0.3, label="No leak")]
        hd += [Line2D([], [], color=COLORS[j], ls=STYLES[j], lw=0.85, marker=MARKERS[j], ms=2.2,
                      mec="white", mew=0.3, label=labels[j]) for j in range(4)]
        lx = (xs[0] + xs[2] + Wc) / 2.0 / Wpt
        ly = (yb[row] - 11.0) / Hpt if row < 2 else (yb[row] - 24.0) / Hpt
        fig.legend(handles=hd, loc="center", bbox_to_anchor=(lx, ly), ncol=5, frameon=False,
                   fontsize=FS, columnspacing=0.85, handlelength=1.4, handletextpad=0.4,
                   borderaxespad=0, borderpad=0)

        yh = np.array([d["Hy_abs_mA_m"].to_numpy()[np.nanargmax(d["Hy_abs_mA_m"].to_numpy())] for d in ds])
        yt = np.array([abs(d["grad_log_Tzy"].to_numpy()[np.nanargmax(np.abs(d["grad_log_Tzy"].to_numpy()))]) for d in ds])
        o = np.argsort(x)
        xs_o, yh_o, yt_o = x[o], yh[o], yt[o]
        # The four calculated peaks are the actual vertices: no fit or corner cutting.

        ax3 = fig.add_axes(rect(xs[3], yb[row]))
        if row == 0:
            add_peak_title(ax3)
        ax3.grid(True, color="#e5e7eb", lw=0.3)
        ax3.plot(xs_o, yh_o, color="#00529b", lw=1.05, zorder=3)
        ax3.scatter(xs_o, yh_o, s=14, color="#00529b", edgecolor="white", lw=0.4, zorder=4)
        ax3.margins(x=0.08)
        apply_min_rel_ylim(ax3, yh_o, min_rel_span=0.03, pad_frac=0.14)
        ax3.ticklabel_format(axis="y", style="plain", useOffset=False)
        ax3.tick_params(axis="y", colors="#00529b", length=2.0, pad=1.5, labelsize=FS)
        ax3.tick_params(axis="x", length=2.0, pad=1.5, labelsize=FS)
        ax3.yaxis.set_major_locator(MaxNLocator(nbins=3))
        ax3.xaxis.set_major_locator(MaxNLocator(nbins=3))
        ax3.set_xlabel(xlabels[row], fontsize=FS, labelpad=1.5)

        r3 = ax3.twinx()
        r3.plot(xs_o, yt_o, color="#b43c00", lw=1.05, ls="--", zorder=3)
        r3.scatter(xs_o, yt_o, s=14, marker="s", color="#b43c00", edgecolor="white", lw=0.4, zorder=5)
        apply_min_rel_ylim(r3, yt_o, min_rel_span=0.03, pad_frac=0.14)
        r3.ticklabel_format(axis="y", style="plain", useOffset=False)
        r3.tick_params(axis="y", colors="#b43c00", length=2.0, pad=1.5, labelsize=FS)
        r3.yaxis.set_major_locator(MaxNLocator(nbins=3))

        # Place (d1)-(d3) in the corner opposite the trend
        if (is_ext and row == 1) or yh_o[-1] > yh_o[0]:  # keep (d2) clear of the 5 m maximum
            ax3.text(0.04, 0.95, f"(d{row + 1})", transform=ax3.transAxes, va="top", ha="left",
                     fontsize=FS, bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", pad=0.3), zorder=10)
        else:
            ax3.text(0.96, 0.95, f"(d{row + 1})", transform=ax3.transAxes, va="top", ha="right",
                     fontsize=FS, bbox=dict(facecolor="white", alpha=0.8, edgecolor="none", pad=0.3), zorder=10)

    fig.text((xs[0] + xs[2] + Wc) / 2.0 / Wpt, 7.0 / Hpt, "Along-dam coordinate $Y$ (m)",
             ha="center", va="center", fontsize=FS)

    p_png = OUT_DIR / f"{stem}.png"
    p_jpg = OUT_DIR / f"{stem}.jpg"
    fig.savefig(p_png, dpi=dpi, facecolor="white")
    fig.savefig(p_jpg, dpi=dpi, facecolor="white", pil_kwargs={"quality": 95})
    if dpi==720:
        fig.savefig(OUT_DIR/"Figure_07.pdf",facecolor="white")
        fig.savefig(OUT_DIR/"publication_layout.svg",facecolor="white")
    plt.close(fig)
    print(f"[{stem}] Saved PNG/JPG ({dpi} dpi) -> {OUT_DIR}")
    return p_png, p_jpg


if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--dpi",type=int,default=720)
    ap.add_argument("--out",type=Path,default=OUT_DIR)
    args=ap.parse_args();OUT_DIR=args.out;OUT_DIR.mkdir(parents=True,exist_ok=True)
    build_fig67(True, dpi=args.dpi)
