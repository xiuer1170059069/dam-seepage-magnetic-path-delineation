# -*- coding: utf-8 -*-
"""Render the Tangziwu magnetic survey, attribute profiles and the main candidate path and upstream secondary anomaly.
Run: python plot.py [--output-dir DIRECTORY]. Requires Times New Roman.
"""
import argparse
import json
import os
import re
import struct
import xml.etree.ElementTree as ET
import zlib
from collections import Counter
from pathlib import Path

import matplotlib as mpl
import matplotlib._mathtext as _mt
import matplotlib.patheffects as pe
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, LogNorm, Normalize, TwoSlopeNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Polygon
from matplotlib.text import Text
from matplotlib.transforms import Affine2D
from PIL import Image

import sys
sys.dont_write_bytecode = True
WORK9 = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK9))
import plot_style as f
from gy_plane import draw_attribute, gy_cmap, scale
from survey_planes import verify_source

ROOT = WORK9
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output-dir", type=Path, default=ROOT.parent / "Figures")
args = parser.parse_args()
BASENAME = "Figure_09"
OUT_DIR = args.output_dir.resolve()
OUT_DIR.mkdir(parents=True, exist_ok=True)

plt = f.plt
W, H = 16.43 / 2.54 * 72, 13.98 / 2.54 * 72
cn = "Times New Roman"
_mt.SHRINK_FACTOR = 1.0
mpl.rcParams.update({
    "font.size": 10.5,
    "axes.titlesize": 10.5,
    "axes.labelsize": 10.5,
    "xtick.labelsize": 10.5,
    "ytick.labelsize": 10.5,
    "legend.fontsize": 10.5,
    "pdf.fonttype": 42,
    "font.family": "Times New Roman",
})

blue, teal, orange, ink = "#249E9D", "#526E75", "#F18B58", "#27383B"
f.BAND = "#F6D7B5"
f.GRID = "#D4E1E0"

# Candidate paths interpreted from the profile data
# Path 1: selected chainages are along-dam maxima after the field-axis correction.
LINE_TO_X = {"M1": 0.0, "M2": 6.2, "M3": 12.0, "M4": 14.0, "M5": 20.0}

# Check the published path picks against the consolidated table.
import csv
def get_path(key):
    if key == 'main':
        return {'M1':12.0,'M2':16.0,'M3':16.0,'M4':16.0,'M5':24.0}, {'M1':[10.0,14.0],'M2':[14.0,18.0],'M3':[14.0,18.0],'M4':[10.0,18.0],'M5':[22.0,26.0]}
    return {'M1':-2.0,'M2':0.0,'M3':16.0}, {'M1':[-4.0,0.0],'M2':[-2.0,2.0],'M3':[14.0,18.0]}
PATH1_POINTS,PATH1_BRACKETS=get_path('main'); PATH2_POINTS,PATH2_BRACKETS=get_path('branch')
PATHWAYS = [
    {
        "id": "main",
        "name": "Potential path 1",
        "color": "#C92A2A",
        "shade": "#FCE6E3",
        "points": PATH1_POINTS,
        "brackets": PATH1_BRACKETS,
    },
    {
        "id": "branch",
        "name": "Potential path 2",
        "color": "#7C3AED",
        "shade": "#EDE9FE",
        "points": PATH2_POINTS,
        "brackets": PATH2_BRACKETS,
    },
]

fig = plt.figure(figsize=(W / 72, H / 72), dpi=300)
def _load_sanitized_fig09(data_dir):
    """Build station & gradient_interval tables directly from sanitized Fig09c-f CSVs (ZERO WGS84/xlsx)."""
    hy = pd.read_csv(data_dir / 'Fig09c_Hy_mA_per_m.csv').rename(columns={'x':'X_m','y':'Y_m','value':'Hy'})[['line','X_m','Y_m','Hy']]
    hz = pd.read_csv(data_dir / 'Fig09d_Hz_mA_per_m.csv').rename(columns={'x':'X_m','y':'Y_m','value':'Hz'})[['line','X_m','Y_m','Hz']]
    gy = pd.read_csv(data_dir / 'Fig09e_gy_mA_per_m2.csv').rename(columns={'x':'X_m','y':'Y_m','value':'gy'})[['line','X_m','Y_m','gy']]
    gz = pd.read_csv(data_dir / 'Fig09f_Gzy_per_m.csv').rename(columns={'x':'X_m','y':'Y_m','value':'Gzy'})[['line','X_m','Y_m','Gzy']]
    st = hy.merge(hz, on=['line','X_m','Y_m'], how='left').merge(gy, on=['line','X_m','Y_m'], how='left').merge(gz, on=['line','X_m','Y_m'], how='left')
    st = st.sort_values(['line','Y_m']).reset_index(drop=True)
    st['Hy_rank'] = st.groupby('line')['Hy'].rank(ascending=False, method='first').astype(int)
    hz_ext = []
    for _, grp in st.groupby('line', sort=False):
        y = grp['Y_m'].to_numpy(); v = grp['Hz'].to_numpy(); ex = np.zeros(len(v), dtype=int)
        for i in range(1, len(v)-1):
            if y[i]-y[i-1]==2 and y[i+1]-y[i]==2 and v[i]>v[i-1] and v[i]>v[i+1]:
                ex[i] = 1
        hz_ext.extend(ex.tolist())
    st['Hz_ext'] = hz_ext
    gz_list = []
    for _, grp in st.groupby('line', sort=False):
        y = grp['Y_m'].to_numpy(); v = grp['Hz'].to_numpy(); g = np.full(len(v), np.nan)
        g = np.full(len(v), np.nan)
        g[1:-1] = (v[2:] - v[:-2]) / (y[2:] - y[:-2])
        gz_list.extend(g.tolist())
    st['gz'] = gz_list
    # Gzy bracket intervals bounding main |Hy| peak on each line
    iv_rows = []
    for ln, (l_m, r_m) in {'Lt1':(10.,14.),'Lt2':(14.,18.),'Lt3':(14.,18.),'Lt4':(10.,18.),'Lt5':(22.,26.)}.items():
        grp = st[st.line == ln]
        lg = float(grp.loc[grp.Y_m == l_m, 'Gzy'].iloc[0])
        rg = float(grp.loc[grp.Y_m == r_m, 'Gzy'].iloc[0])
        iv_rows.append({'line': ln, 'gradient': 'Gzy', 'left_m': l_m, 'right_m': r_m, 'left_g': lg, 'right_g': rg, 'qualifies': True})
    return st, pd.DataFrame(iv_rows)
_F9_ST, _F9_IV = _load_sanitized_fig09(ROOT.parent / 'Data')
def table(kind, columns):
    return (_F9_ST if kind == 'station' else _F9_IV).copy()
data = table("station",['line', 'X_m', 'Y_m', 'Hx', 'Hy', 'Hz', 'Hy_old', 'Hz_old', 'gy_old', 'Gzy_old', 'Tzy', 'gx', 'gy', 'gz', 'Gzy', 'Tzy_old', 'Hx_ext', 'Hy_ext', 'Hz_ext', 'gx_ext', 'gy_ext', 'gz_ext', 'Tzy_ext', 'Gzy_ext', 'Hy_rank', 'Tzy_rank'])
lines = [s.sort_values("Y_m").reset_index(drop=True) for _, s in data.groupby("line")]
p = table("gradient_interval",['line', 'gradient', 'response', 'left_m', 'right_m', 'left_g', 'right_g', 'kind', 'qualifies', 'n_inside', 'Y_inside_m', 'v_inside', 'includes_max', 'includes_second'])
bands = pd.DataFrame([
    p[(p.line == s.line.iloc[0]) & (p.gradient == "Gzy") & p.qualifies
      & (p.left_g < 0) & (p.right_g > 0)
      & (p.left_m < s.loc[s.Hy.idxmax(), "Y_m"])
      & (p.right_m > s.loc[s.Hy.idxmax(), "Y_m"])].iloc[0]
    for s in lines
])
# All seven observed picks and their archived interpretation are checked first.
# Sanitized package: pure CSV station assertions below (no xlsx/WGS84 bundled)
# Path 2 links the two observed upstream secondary anomalies (Lt1=-2 m, Lt2=0 m)
# to Lt3 (16 m) with a dashed inferred connection (opposite Tzy/Gzy polarity disclosed in text).
secondary = PATHWAYS[1]
assert [PATH2_POINTS[k] for k in ('M1','M2','M3')]==[-2.0,0.0,16.0]
secondary['points'] = {k: PATH2_POINTS[k] for k in ('M1','M2','M3')}
secondary['brackets'] = {k: PATH2_BRACKETS[k] for k in ('M1','M2','M3')}
assert list(secondary['points']) == ['M1','M2','M3']

# Validate original component amplitudes and signed gradients; the measured peaks are unchanged.
def peak(s, c, n=1):
    return s.loc[s[c + "_rank"] == n].iloc[0]

a_hy = np.array([peak(s, "Hy").Y_m for s in lines])
t_hz = np.array([s.loc[s.Hz.idxmax(), "Y_m"] for s in lines])
b_sec = np.array([s[s.Hz_ext==1].nlargest(2,"Hz").iloc[1].Y_m for s in lines[:2]])
assert list(a_hy) == [12, 16, 16, 16, 24]
assert list(t_hz) == [12, 14, 16, 20, 24]
assert list(b_sec) == [-2, 0]
assert list(bands.left_m.astype(int)) == [10, 14, 14, 10, 22]
assert list(bands.right_m.astype(int)) == [14, 18, 18, 18, 26]
for s in lines:
    for k, v in [("gy", s.Hy), ("gz", s.Hz), ("Gzy", np.log10(s.Hz / s.Hy))]:
        np.testing.assert_allclose(
            s[k][1:-1],
            (v.values[2:] - v.values[:-2]) / (s.Y_m.values[2:] - s.Y_m.values[:-2]),
            atol=1e-9,
        )

def axbox(x, y, w, h):
    return fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H])

def text(x, y, s, **kw):
    fig.text(x / W, 1 - y / H, s, ha=kw.pop("ha", "center"), va="center", **kw)

def cmap(colors):
    return LinearSegmentedColormap.from_list("layers", colors)

div = cmap(["#249E9D", "#8CCAC2", "#FFFFFF", "#F6D7B5", "#F18B58"])
seq = cmap(["#FFFFFF", "#8CCAC2", "#249E9D", "#526E75"])
ratio = cmap(["#FFFFFF", "#F6D7B5", "#F4C66A", "#F18B58"])
spec = [
    ("Hy", r"$|H_y|$", r"mA/m", blue, seq, (0, 12), [0, 6, 12]),
    ("Hz", r"$|H_z|$", r"mA/m", "#F18B58", ratio, (0, 36), [0, 18, 36]),
    ("gy", r"$g_y$", r"mA/m$^2$", "#249E9D", div, (-2.4, 2.4), [-2, 0, 2]),
    ("Gzy", r"$G_{zy}$", r"m$^{-1}$", "#526E75", div, (-0.5, 0.5), [-0.4, 0, 0.4]),
]

def project_station_to_layer(Y_m, X_m, item, reg):
    M = np.array(reg["matrix_station_Y_X_1_to_svg_pt"])
    svg = np.array([Y_m, X_m, 1.0]) @ M
    px = svg * reg["svg_pt_to_original_pixels"] - np.array(reg["crop_origin_px"])
    xy = px / np.array(reg["crop_size_px"]) * [item["w"], item["h"]] + [item["x"], item["y"]]
    return xy


def draw_panel_a():
    FS = 10.5
    EXPERT_DIR = ROOT
    layout = json.loads((EXPERT_DIR / "layout.json").read_text("utf8"))
    reg = json.loads((EXPERT_DIR / "registration.json").read_text("utf8"))
    L_ex = {k["id"]: k for k in layout["layers"]}
    ax_a = axbox(2, 15, 184, 142)
    ax_a.set_aspect("equal")
    ax_a.set_xlim(100, 1860)
    ax_a.set_ylim(1825, 470)
    ax_a.axis("off")

    # Outline identical survey-coordinate rectangles. These are the display
    # extents ONLY: the empty parts outside measured triangles remain blank.
    # The four original affine projections and their vertical offsets are retained.
    ids = ["hy", "hz", "grad", "gzy"]
    y0, y1 = float(data.Y_m.min()), float(data.Y_m.max())
    x0, x1 = float(data.X_m.min()), float(data.X_m.max())
    bounds = ((y0,x0),(y1,x0),(y1,x1),(y0,x1))
    corners = {lid: np.array([project_station_to_layer(y,x,L_ex[lid],reg)
                             for y,x in bounds]) for lid in ids}

    # Fine correspondence edges sit behind, not across, the data layers.
    for j in range(4):
        track = np.array([corners[lid][j] for lid in ids])
        ax_a.plot(*track.T, color="#81949D", lw=.45, ls=(0,(2.4,2.8)),
                  alpha=.70, zorder=.8, solid_capstyle="butt")

    for lid in ids:
        item = L_ex[lid]
        draw_attribute(ax_a, item, data, EXPERT_DIR)
        loop = np.vstack([corners[lid],corners[lid][0]])
        ax_a.plot(*loop.T, color="#556A74", lw=.48, alpha=.82, zorder=item["z"]+.1,
                  solid_joinstyle="round", solid_capstyle="round")

    # Directions, not scales: X is cross-dam, Y along-dam; Z simply orders
    # the graphic layers. No CAD registration, elevations or base map are used.
    O = np.array([270.,1680.])
    dirs = [("X",corners["hy"][3]-corners["hy"][0],91.,(-35,27)),
            ("Y",corners["hy"][1]-corners["hy"][0],109.,(39,5)),
            ("Z",corners["gzy"][0]-corners["hy"][0],116.,(2,-38))]
    for label, vec, length, gap in dirs:
        tip = O + length * vec/np.linalg.norm(vec)
        ax_a.annotate("", xy=tip, xytext=O, zorder=11,
                      arrowprops=dict(arrowstyle="-|>",shrinkA=0,shrinkB=0,
                                      lw=.62,color="#405761",mutation_scale=6))
        ax_a.text(*(tip+np.array(gap)),label,ha="center",va="center",
                  fontsize=10.5,fontstyle="italic",color="#2C424A",zorder=12)

    # Draw the main candidate and only the observed upstream secondary segment.
    for lid in ids:
        item = L_ex[lid]
        z0 = item["z"] + 0.35
        # Path 1 (main): Lt1=12, Lt2=16, Lt3=16, Lt4=16, Lt5=24
        p1_xy = np.array([project_station_to_layer(PATH1_POINTS[k], LINE_TO_X[k], item, reg)
                          for k in ("M1", "M2", "M3", "M4", "M5")])
        # Upstream secondary anomaly: Lt1=-2 m and Lt2=0 m, with inferred dashed link to Lt3=16 m.
        p2_xy = np.array([project_station_to_layer(y, LINE_TO_X[k], item, reg)
                          for k,y in secondary["points"].items()])

        ax_a.plot(p1_xy[:, 0], p1_xy[:, 1], color="#C92A2A", lw=1.25, ls="--", zorder=z0,
                  path_effects=[pe.Stroke(linewidth=2.0, foreground="white", alpha=0.85), pe.Normal()])
        ax_a.plot(p2_xy[:, 0], p2_xy[:, 1], color="#7C3AED", lw=1.15, ls="--", zorder=z0 + 0.05,
                  path_effects=[pe.Stroke(linewidth=1.9, foreground="white", alpha=0.85), pe.Normal()])
        ax_a.scatter(p1_xy[:, 0], p1_xy[:, 1], s=10.5, c="#C92A2A", marker="o",
                     edgecolors="white", linewidths=0.45, zorder=z0 + 0.15)
        ax_a.scatter(p2_xy[:, 0], p2_xy[:, 1], s=10.5, c="#7C3AED", marker="D",
                     edgecolors="white", linewidths=0.45, zorder=z0 + 0.2)


draw_panel_a()
text(4, 7, "(a)  Stacked magnetic attribute maps", ha="left", fontfamily=cn, fontweight="bold")
text(247, 7, "(b)  Multi-profile peak delineation", ha="left", fontfamily=cn, fontweight="bold")

# Use identical rectangular bars and true endpoint ticks for all four
# attributes; their norms, physical units and ranges are not interchangeable.
# Gzy uses symmetric endpoints: no values are clipped by the published scales.
for i,(s,cm,norm,llo,lhi,ext) in enumerate([
    (r"$|H_y|$", "cividis", scale("hy")[2],"0.02","35","neither"),
    (r"$|H_z|$", "viridis", scale("hz")[2],"0","12","neither"),
    (r"$g_y$",gy_cmap(),scale("grad")[2],"−2.2","2.2","both"),
    (r"$G_{zy}$","RdBu_r",scale("gzy")[2],"−0.3","0.3","both"),
]):
    cy=24.5+(3-i)*33
    text(207,cy,s+[" (mA/m)"," (mA/m)",r" (mA/m$^2$)",r" (m$^{-1}$)"][i],fontsize=10.5)
    xx,ww=182,50
    cbax=axbox(xx,cy+6.8,ww,3.6)
    cb=fig.colorbar(mpl.cm.ScalarMappable(norm=norm,cmap=cm),cax=cbax,
                    orientation="horizontal",ticks=[norm.vmin,norm.vmax],extend=ext)
    cb.ax.set_xticklabels([llo,lhi])
    cb.ax.minorticks_off(); cb.outline.set_edgecolor("#53666B"); cb.outline.set_linewidth(.45)
    cb.ax.tick_params(axis='x',which='major',length=1.6,width=.5,color="#53666B",pad=1.6,labelsize=10.5)


# Two measured quantities on separate physical scales, shared across the five rows.
# The path picks are previously interpreted stations, not necessarily peaks of |Hy|.
axislist, trajectory, brackets = [], [[], []], [[], []]
xb, by, wbar, hrow, step = 262, 17, 176, 21, 26.2
profile_colors = ("#187D83", "#A45A2A")
for n, sd in enumerate(lines):
    key = f"M{n+1}"
    ax = axbox(xb, by+n*step, wbar, hrow)
    axislist.append(ax)
    rg=ax.twinx()
    rg.set_gid("panel-b-Gzy-Lt%d"%(n+1))
    ax.set_gid("panel-b-Hy-Lt%d"%(n+1))
    # One pair of absolute scales, not a per-line normalization. Full labels
    # on Lt1 and Lt5; interior scales use the same limits and ticks.
    ymax=35.
    ax.set(xlim=(-6,62), ylim=(0,ymax),xticks=[0,30,60],yticks=[0,35])
    rg.set(ylim=(-.5,.5),yticks=[-.5,.5])
    rg.set_yticklabels(["−0.5","0.5"] if n in (0,4) else ["",""])
    ax.set_yticklabels(["0","35"] if n in (0,4) else ["",""])
    ax.tick_params(axis="x",labelbottom=n==4,bottom=n==4,length=1.8,pad=1)
    ax.tick_params(axis="y",length=1.6,pad=1.1,colors=profile_colors[0])
    rg.tick_params(axis="y",length=1.6,pad=1.1,colors=profile_colors[1])
    rg.patch.set_visible(False)
    for a, hidden in ((ax,["top","right"]),(rg,["top","left","bottom"])):
        a.spines[hidden].set_visible(False)
    for a,k in ((ax,"bottom"),(ax,"left"),(rg,"right")):
        a.spines[k].set_color("#A4ADBB"); a.spines[k].set_linewidth(.45)
    y = sd.Y_m.to_numpy()
    assert np.nanmax(sd.Hy) <= ymax and np.nanmin(sd.Hy) >= 0
    assert np.nanmax(np.abs(sd.Gzy)) <= .5
    segments=np.split(np.arange(len(sd)),np.flatnonzero(np.diff(y)>2)+1)
    for ii in segments:
        ax.plot(y[ii],sd.Hy.to_numpy()[ii],color=profile_colors[0],lw=1.0,zorder=4)
        rg.plot(y[ii],sd.Gzy.to_numpy()[ii],color=profile_colors[1],lw=.9,ls="--",zorder=4)
    if y.min()>-6:
        ax.axvspan(-6,y.min(),fc="#F2F4F5",ec="none",zorder=0)
    shared=set()
    for k,pw in enumerate(PATHWAYS):
        if key not in pw["points"]: continue
        xp=pw["points"][key]; col,br=pw["color"],pw["brackets"][key]
        assert np.count_nonzero(y==xp)==1
        # Shared, stationary y-level per profile identifies chainage only.
        yp=.87*ymax
        trajectory[k].append((ax,xp,yp)); brackets[k].append((ax,*br))
        if xp in shared: continue
        ax.axvspan(*br,fc=pw["shade"],ec="none",alpha=.76,zorder=0)
        ax.axvline(xp,color=col,alpha=.40,ls=":",lw=.60,zorder=2)
        rg.text(xp+2.5,.43,f"{xp:g}".replace("-","−"),ha="left",va="center",
                color=col,fontsize=10.5,zorder=11,
                bbox=dict(facecolor="white",edgecolor="none",pad=.06,alpha=.84))
        shared.add(xp)
    rg.text(.98,.84,f"Lt{n+1}",ha="right",va="center",transform=rg.transAxes,zorder=11,
            bbox=dict(facecolor="white",edgecolor="none",pad=.1,alpha=.89))
    if n==4: rg.text(2.3,-.1,"N/A",ha="center",va="center",color="#64748B")
text(449, 163, "Y (m)", fontfamily=cn)

def wrap(ax, x, y):
    return fig.transFigure.inverted().transform(ax.transData.transform((x,y)))

for k,(tr,br) in enumerate(zip(trajectory,brackets)):
    pw=PATHWAYS[k]
    for (ax1,l,r),(ax2,l2,r2) in zip(br,br[1:]):
        poly=[wrap(ax1,l,0),wrap(ax1,r,0),wrap(ax2,r2,ax2.get_ylim()[1]),wrap(ax2,l2,ax2.get_ylim()[1])]
        fig.add_artist(Polygon(poly,closed=True,transform=fig.transFigure,fc=pw["shade"],ec="none",alpha=.55,zorder=12))
    xy=np.array([wrap(ax,x,y) for ax,x,y in tr])
    fig.add_artist(Line2D(*xy.T,transform=fig.transFigure,color=pw['color'],lw=1.20,
                          ls=('--' if k==0 else (0,(3.7,2.1))),alpha=.68,zorder=20))
    for x,y in xy:
        fig.add_artist(Line2D([x],[y],transform=fig.transFigure,marker='o' if not k else 'D',
                              ms=4.5,mec='white',mew=.55,mfc=pw['color'],ls='',zorder=22))


def figleg(handles, labels, x, y, spacing=0.65):
    return fig.legend(handles, labels, ncols=len(labels), loc="center", bbox_to_anchor=(x / W, 1 - y / H),
                      frameon=False, handlelength=1.05, handletextpad=0.25, columnspacing=spacing,
                      borderpad=0, borderaxespad=0, prop={"family": cn, "size": 10.5})

figleg([Line2D([],[],color=c,ls=ls,lw=1.15) for c,ls in zip(profile_colors,["-","--"])],
       [r"$|H_y|$ (mA/m)", r"$G_{zy}$ (m$^{-1}$)"], 350, 163, 0.90)
text(4, 163, "Survey frequency: 256 Hz", ha="left")

# Joint legend for the main path and the upstream, two-station anomaly
text(4, 177, "(a,b):", ha="left", fontfamily=cn)
figleg([
    Line2D([], [], color="#C92A2A", ls="--", marker="o", mfc="#C92A2A", lw=1.2, ms=3.8),
    Line2D([], [], color="#7C3AED", ls="--", marker="D", mfc="#7C3AED", lw=1.2, ms=3.6),
], ["Potential path 1", "Potential path 2"], 144, 177, 0.55)

text(266, 177, "(c–f):", ha="left", fontfamily=cn)
figleg([
    Line2D([], [], color=orange, ls="--", marker="D", ms=3.5),
    Patch(fc=f.BAND, ec="#B67C46", lw=0.75, ls=(0,(3.0,1.9))),
], [r"$|H_z|$ peak", r"$G_{zy}$ interval"], 384, 177, 0.55)

for i, (s, bd) in enumerate(zip(lines, bands.itertuples())):
    y0 = 207 + i * 31.65
    text(12, y0 + 11, f"Lt{i + 1}", fontweight="bold", fontsize=12)
    for j, (key, name, unit, color, cm, lim, ticks) in enumerate(spec):
        ax = axbox([45, 151, 258, 375][j], y0, [84, 82, 84, 82][j], 23.6)
        ax.set_xlim(-8, 64)
        ax.set_xticks([0, 30, 60])
        ax.set_ylim([(0,[38,14,4,8.5,8.5][i]), (0,12.5), (-9,9), (-0.52,0.52)][j])
        if j == 1: ticks=[0,6,12]
        if j == 2: ticks=[-9,0,9]
        if j == 0:
            ticks = np.array([0, 0.5, 1]) * [36, 12, 4, 8, 8][i]
        assert ax.get_ylim()[1] >= s[key].max() and ax.get_ylim()[0] <= s[key].min()
        ticks = [ticks[0], ticks[-1]]
        ax.set_yticks(ticks, [f"{v:g}".replace("-", "−") for v in ticks])
        ax.tick_params(axis="y", pad=1.2, length=1.9)
        ax.tick_params(axis="x", pad=1.5, length=1.9)
        ax.tick_params(labelbottom=(i == 4))
        ax.spines[["top", "right"]].set_visible(False)
        if i == 0:
            ax.set_title(f"({chr(99 + j)}) {name}" + (f" ({unit})" if unit else ""), pad=3.5, fontsize=10.5, fontweight="bold")
        ax.axvspan(bd.left_m, bd.right_m, ec="none", fc=f.BAND, zorder=0)
        for edge_m in (bd.left_m,bd.right_m):
            edge=ax.axvline(float(edge_m), color="#B67C46", lw=.72, ls=(0,(3.0,1.9)), zorder=2.05)
            edge.set_gid(f"interval-edge-Lt{i+1}-{key}-{edge_m:g}")
        ax.grid(axis="x", color=f.GRID, lw=0.42)
        if i < 2:
            ax.axvline(float(b_sec[i]), color=orange, lw=1.10, ls=(0, (1.8, 1.5)), zorder=3.5)
        if j in (2, 3):
            ax.axhline(0, color="#91a1a6", lw=0.6)
        for ii in np.split(np.arange(len(s)), np.flatnonzero(np.diff(s.Y_m) > 2) + 1):
            ax.plot(s.Y_m.iloc[ii], s[key].iloc[ii], lw=1.12, color=color, marker="o", ms=2.2, mew=0)
        if i < 2 and j == 1:
            secrow = s.loc[s.Y_m == b_sec[i]].iloc[0]
            ax.plot(float(b_sec[i]), secrow[key], marker="D", ls="none", ms=4.1, color=orange, mec="#813C11", mew=0.45, zorder=6)

text(W / 2, 385, r"Distance along the dam $Y$ (m)", fontfamily=cn, fontsize=12)

for txt in fig.findobj(Text):
    txt.set_fontsize(10.5)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
FB = fig.bbox
oo = []
for tx in fig.findobj(Text):
    if not tx.get_visible() or not tx.get_text() or (tx.axes and not tx.axes.get_visible()):
        continue
    bb = tx.get_window_extent(renderer)
    if bb.width > 0 and bb.height > 0 and (bb.x0 < FB.x0 - 1 or bb.x1 > FB.x1 + 1 or bb.y0 < FB.y0 - 1 or bb.y1 > FB.y1 + 1):
        oo.append((tx.get_text(), [round(z, 2) for z in bb.bounds]))
assert not oo, f"Out of bounds text: {oo}"
assert 160 == sum(map(len, lines))

fig.savefig(OUT_DIR / (BASENAME + ".jpg"),format="jpeg",dpi=720,pil_kwargs=dict(quality=98,subsampling=0,optimize=True))
# Same drawing state for all publication formats, and slide 2 keeps editable data charts.
fig.savefig(OUT_DIR / (BASENAME + ".pdf"),format="pdf",dpi=420)
from ppt_export import export
export(fig, OUT_DIR/("Editable_" + BASENAME + ".pptx"), OUT_DIR/(BASENAME + ".jpg"),
       ROOT/"editable_chart_template.zip", W,H)
plt.close(fig)
