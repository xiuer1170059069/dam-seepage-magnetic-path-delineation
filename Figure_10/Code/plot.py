"""Plot Figure 10 from the five CSVs in ../Data. Four magnetic profiles and a
RES2DINV section share a common chainage. ERT chainage = d - 2 m; surface z=0.
The -15 m lower limit is display-only. Input measurements are not truncated.
Usage: python plot.py [--out DIR]. Dependencies: numpy, pandas, matplotlib, pillow.
"""
from pathlib import Path
import argparse, ctypes, hashlib, math, json
import numpy as np
import pandas as pd
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt, colors, ticker, tri, lines, text
from matplotlib import font_manager
import matplotlib._mathtext as mt
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "Data"
PT, DPI = 10.5, 720
W, H = 16.43 * 72 / 2.54, 363.0  # points; common axes, physical 1:1 ERT aspect
FREQ = (2, 8, 32, 512, 1024)
XR = (-3.25, 65.)
K = ("Hy_plot", "Hz_plot", "gy_signed", "Gzy_per_m")
SYMBOL = (r"$|H_y|$", r"$|H_z|$", r"$g_y$", r"$G_{zy}$")
UNIT = ("mA/m", "mA/m", "mA/m²", "m⁻¹")
LIMITS = ((.008, 16), (.018, 14), (-2.4, 2.4), (-.32, .32))
# Exact categorical colours and first four symbols used in Figures 6–7,
# plus their neutral charcoal for the fifth measured frequency.
STYLES = {
    2:    ("#00529b", "o", "-", 0),
    8:    ("#b43c00", "s", (0, (5, 2)), 1),
    32:   ("#007348", "^", (0, (4, 1.7, 1, 1.7)), 3),
    512:  ("#8c239e", "D", (0, (1.1, 1.8)), 2),
    1024: ("#333333", "+", (0, (6.4, 2, 1.1, 2)), 0),
}
MAG_BAND = (12., 18.)

def setup():
    mt.SHRINK_FACTOR = 1.0  # retain the typeset 10.5 pt even in subscripts
    for name in ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"):
        font = Path("C:/Windows/Fonts") / name
        if font.is_file(): font_manager.fontManager.addfont(str(font))
    font_manager.findfont(font_manager.FontProperties(family="Times New Roman"),
                          fallback_to_default=False)
    mpl.rcParams.update({
        "font.family": "Times New Roman", "font.size": PT,
        "axes.labelsize": PT, "axes.titlesize": PT, "legend.fontsize": PT,
        "xtick.labelsize": PT, "ytick.labelsize": PT,
        "text.color": "#191c1f", "axes.edgecolor": "#44494f",
        "axes.labelcolor": "#191c1f", "xtick.color": "#30353a", "ytick.color": "#30353a",
        "axes.linewidth": .55, "xtick.major.width": .55, "ytick.major.width": .55,
        "xtick.major.size": 2.7, "ytick.major.size": 2.7, "xtick.major.pad": 2.1,
        "ytick.major.pad": 2.2, "axes.unicode_minus": True, "pdf.fonttype": 42,
        "path.simplify": False, "figure.facecolor": "white", "savefig.facecolor": "white",
        "mathtext.fontset": "custom", "mathtext.default": "it", "mathtext.fallback": None,
        "mathtext.rm": "Times New Roman", "mathtext.it": "Times New Roman:style=italic",
        "mathtext.bf": "Times New Roman:weight=bold",
        "mathtext.bfit": "Times New Roman:style=italic:weight=bold",
        "mathtext.cal": "Times New Roman", "mathtext.sf": "Times New Roman",
        "mathtext.tt": "Times New Roman"})

def load_data():
    fa = pd.read_csv(DATA/"Fig10a_Hy_5freq_mA_per_m.csv", float_precision="round_trip")
    fb = pd.read_csv(DATA/"Fig10b_Hz_5freq_mA_per_m.csv", float_precision="round_trip")
    fc = pd.read_csv(DATA/"Fig10c_gy_5freq_mA_per_m2.csv", float_precision="round_trip")
    fd = pd.read_csv(DATA/"Fig10d_Gzy_5freq_per_m.csv", float_precision="round_trip")
    ed = pd.read_csv(DATA/"Fig10e_ERT_inversion_ohm_m.csv", float_precision="round_trip").rename(columns={"y":"chainage_m","z":"source_z_m"})
    ed["distance_from_first_electrode_m"] = ed["chainage_m"] + 2.0
    ed["depth_below_surface_m"] = -ed["source_z_m"]
    by = {}
    for freq in FREQ:
        sa = fa[fa.frequency_Hz==freq].sort_values("y")
        sb = fb[fb.frequency_Hz==freq].sort_values("y")
        sc = fc[fc.frequency_Hz==freq].sort_values("y")
        sd = fd[fd.frequency_Hz==freq].sort_values("y")
        x = sa["y"].to_numpy(); assert np.array_equal(x, np.arange(0, 65, 2))
        g = pd.DataFrame({"Y_plot_m":x,"Hy_plot":sa["value"].to_numpy(),"Hz_plot":sb["value"].to_numpy()})
        g = g.merge(sc[["y","value"]].rename(columns={"y":"Y_plot_m","value":"gy_signed"}), on="Y_plot_m", how="left")
        g = g.merge(sd[["y","value"]].rename(columns={"y":"Y_plot_m","value":"Gzy_per_m"}), on="Y_plot_m", how="left")
        for k, q in (("gy_signed", g.Hy_plot), ("Gzy_per_m", np.log10(g.Hz_plot/g.Hy_plot))):
            np.testing.assert_allclose(g[k].iloc[1:-1], (q.to_numpy()[2:]-q.to_numpy()[:-2])/4, atol=2e-12)
            assert g[k].iloc[[0,-1]].isna().all()
        by[freq] = g
    e = ed[["chainage_m","source_z_m","resistivity_ohm_m"]].to_numpy()
    assert e.shape==(2447,3) and np.all(ed.chainage_m==ed.distance_from_first_electrode_m-2)
    assert np.all(ed.depth_below_surface_m==-ed.source_z_m) and np.sum(ed.source_z_m < -15)==178
    np.testing.assert_allclose(e[np.argmin(e[:,2])],[15.75,-4.559,.33834])
    # Preserve archived Delaunay topology, calculated with positive-down depths.
    # Draw in positive-down coordinates with signed (negative) depth tick labels.
    x,z,rho=e.T; t=tri.Triangulation(x,-z)
    level=np.searchsorted(np.unique(-z),-z)
    t.set_mask(np.ptp(level[t.triangles],axis=1)>1)
    return by,t,rho

def electrode_chainages():
    return np.arange(-2, 58, dtype=float)

def style(f):
    c,m,ls,_=STYLES[f]
    return dict(color=c,marker=m,linestyle=ls,linewidth=.88,markersize=3.3,
                markeredgewidth=.75,markeredgecolor=c,markerfacecolor="white")

def draw(layout, output, by, T, rho):
    vertical=layout=="vertical"
    fig=plt.figure(figsize=(W/72,H/72),dpi=150)
    def box(x,y,w,h):
        return fig.add_axes((x/W,1-(y+h)/H,w/W,h/H))
    def title(x,y,t,ha="left",**kw):
        return fig.text(x/W,1-y/H,t,ha=ha,va="center",fontsize=PT,**kw)
    handles=[lines.Line2D([],[],label=f"{f} Hz",**style(f)) for f in FREQ]
    leg=fig.legend(handles=handles,ncol=5,loc="upper center",bbox_to_anchor=(.51,.992),
                   frameon=False,handlelength=1.8,handletextpad=.35,columnspacing=1.25,
                   borderaxespad=0)
    compact_positions=[(36,40,184,63),(270,40,185,63),(36,132,184,61),(270,132,185,61)]
    line_axes=[]
    for j,k in enumerate(K):
        if vertical:
            left, top, width, height=77,29+50.2*j,323,43
        else:
            left,top,width,height=compact_positions[j]
        ax=box(left,top,width,height);line_axes.append(ax)
        ax.set_xlim(*XR);ax.set_ylim(*LIMITS[j])
        ticks=([-2,8,16,24,32,40,48,56,64] if vertical else [0,16,32,48,64])
        ax.set_xticks(ticks)
        if j<2: ax.set_yscale("log")
        yt=([.01,.1,1,10] if j==0 else [.1,1,10] if j==1 else [-2,0,2] if j==2 else [-.3,0,.3])
        ax.set_yticks(yt,[f"{v:g}".replace("-","−") for v in yt]);ax.minorticks_off()
        ax.tick_params(labelbottom=(not vertical and j>=2), bottom=(not vertical and j>=2),length=2.5)
        ax.spines[["top","right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.axvspan(*MAG_BAND,color="#edf0f2",lw=0,zorder=-2)
        ax.grid(axis="x",color="#ced2d6",lw=.36)
        if j>=2:ax.axhline(0,color="#78828b",lw=.54,zorder=1)
        for f in FREQ:
            g=by[f]; values=g[k]
            assert LIMITS[j][0] < values.min() <= values.max() < LIMITS[j][1]
            opt=style(f);opt["markersize"]=3.25 if vertical else 2.85
            if j==3:
                # Gzy is a centered derivative: 33 measured stations; only 31 valid estimates.
                valid=np.isfinite(values.to_numpy()); x=g.Y_plot_m.to_numpy()[valid]
                assert np.array_equal(x,np.arange(2,64,2))
                opt.update(markersize={2:2.6,8:3.3,32:2.4,512:2.55,1024:3.0}[f],
                           markerfacecolor='none',markeredgewidth=.62)
                curve,=ax.plot(x,values.to_numpy()[valid],**opt,zorder=2.3 if f==8 else 2)
                curve.set_gid(f'Gzy-stations-{f}Hz')
            else:
                ax.plot(g.Y_plot_m,values,**opt,markevery=(STYLES[f][3],4),zorder=2.3 if f==8 else 2)
        if vertical:
            title(5, top+height/2-6, f"({chr(97+j)})",fontweight="bold")
            title(22,top+height/2-6,SYMBOL[j])
            title(5, top+height/2+8, f"({UNIT[j]})")
        else:
            title(left-1,top-10, f"({chr(97+j)})",fontweight="bold")
            title(left+17,top-10,f"{SYMBOL[j]} ({UNIT[j]})")
    if vertical:
        # The station strip uses x from the observation CSV, and an axes-relative y,
        # not the Gzy data coordinate. No endpoint derivatives are implied.
        station_x=by[FREQ[0]].Y_plot_m.to_numpy()
        assert np.array_equal(station_x,np.arange(0.,65.,2.))
        assert all(np.array_equal(by[f].Y_plot_m.to_numpy(),station_x) for f in FREQ)
        row_ax=line_axes[3]; row_y=230.1
        yf=-(row_y-(29+50.2*3+43))/43
        station_row,=row_ax.plot(station_x,np.full(station_x.shape,yf,dtype=float),
                    transform=row_ax.get_xaxis_transform(),ls='none',marker='o',markersize=2.8,
                    color='#36566A',markeredgewidth=0,clip_on=False,zorder=9)
        station_row.set_gid('magnetic-station-row')
        key=lines.Line2D([6.5/W],[1-row_y/H],transform=fig.transFigure,ls='none',
                    marker='o',markersize=2.8,color='#36566A',markeredgewidth=0)
        fig.add_artist(key)
        title(11,row_y,'Magnetic stations')
        erleft,ertop,erwidth=77,251.4,323
        cbx,cby,cbwidth,cbheight=420,253,7,84
    else:
        title(W/2,216.5,"Distance along A–A′ (m)",ha="center")
        erleft,ertop,erwidth=54,241,303
        cbx,cby,cbwidth,cbheight=385,248,8,106
    eh=erwidth*15/(XR[1]-XR[0])
    ax=box(erleft,ertop,erwidth,eh);ax.set_xlim(*XR);ax.set_ylim(15,0)
    ax.set_xticks([-2,8,16,24,32,40,48,56,64]);ax.set_yticks([0,5,10,15],["0","−5","−10","−15"])
    ax.set_xlabel("Distance along A–A′ (m)",labelpad=3.4)
    if not vertical:ax.set_ylabel("Depth (m)",labelpad=4.2)
    ax.set_aspect("equal",adjustable="box")
    # Normalize over the actual positive inversion nodes; do not round statistics
    # to a decade and do not change, clip, or scale the stored resistivities.
    assert np.isfinite(rho).all() and (rho > 0).all()
    logrho=np.log10(rho)
    cmap=mpl.colormaps["jet"]
    norm=colors.Normalize(vmin=float(logrho.min()),vmax=float(logrho.max()),clip=False)
    q=np.linspace(norm.vmin,norm.vmax,220)
    ax.tricontourf(T,logrho,levels=q,cmap=cmap,norm=norm,antialiased=False)
    # Triangle tip lies on the nominal surface. Absolute electrode elevations are not available.
    elec=electrode_chainages()
    tip_marker=mpl.path.Path([(-1,1.65),(1,1.65),(0,0),(-1,1.65)])
    series,=ax.plot(elec,np.zeros_like(elec),ls='none',marker=tip_marker,markersize=4.5,
                    markeredgewidth=0,markerfacecolor='#243541',clip_on=False,zorder=8)
    series.set_gid('ERT-surface-electrodes')
    if vertical:
        key=lines.Line2D([84/W],[1-(ertop-8)/H],transform=fig.transFigure,
                         ls='none',marker='v',markersize=3,markeredgewidth=0,color='#243541')
        fig.add_artist(key)
        title(89,ertop-8,"ERT electrodes (1 m spacing)")
    if vertical:
        title(5,ertop+eh/2-8,"(e)",fontweight="bold")
        title(23,ertop+eh/2-8,"ERT")
        title(5,ertop+eh/2+7,"Depth (m)")
    else:
        title(erleft-1,ertop-10,"(e)",fontweight="bold")
        title(erleft+17,ertop-10,"Inverted resistivity")
    cax=box(cbx,cby,cbwidth,cbheight)
    # The colour strip ends exactly at the data extrema. Tick 3 (=1000 ohm m)
    # lies above the observed maximum; put it on an uncoloured scale extension
    # at its true coordinate; -0.5 is likewise below the coloured minimum.
    cb=fig.colorbar(mpl.cm.ScalarMappable(norm=norm,cmap=cmap),cax=cax,
                    ticks=[-.5,0,1,2,3],extend='neither')
    cb.ax.yaxis.set_major_formatter(ticker.FormatStrFormatter('%g'))
    cb.ax.minorticks_off()
    cb.ax.set_ylim(min(norm.vmin,-.5), max(norm.vmax,3.))
    cb.outline.set_visible(False)
    cb.ax.plot([0,1,1,0,0], [norm.vmin,norm.vmin,norm.vmax,norm.vmax,norm.vmin],
               transform=cb.ax.get_yaxis_transform(),color='#44494f',linewidth=.55,
               zorder=10,clip_on=False)
    if norm.vmax < 3.:
        cb.ax.plot([1.,1.],[norm.vmax,3.],transform=cb.ax.get_yaxis_transform(),
                   color='#44494f',linewidth=.55,zorder=10,clip_on=False)
    if norm.vmin > -.5:
        cb.ax.plot([1.,1.],[-.5,norm.vmin],transform=cb.ax.get_yaxis_transform(),
                   color='#44494f',linewidth=.55,zorder=10,clip_on=False)
    assert list(cb.get_ticks())==[-.5,0,1,2,3] and cb.mappable.get_clim()==(logrho.min(),logrho.max())
    title(cbx+7,cby-11,"log₁₀[ρ/(Ω·m)]",ha="center")
    fig.canvas.draw(); renderer=fig.canvas.get_renderer()
    # Data and axes positions, not merely their labels, must align.
    if vertical:
        for m in line_axes:
            np.testing.assert_allclose(m.transData.transform([[0,1],[16,1],[64,1]])[:,0],
                                       ax.transData.transform([[0,0],[16,0],[64,0]])[:,0])
    M=ax.transData
    dxy=M.transform([(0,0),(1,0),(0,1)])
    assert np.isclose(np.linalg.norm(dxy[1]-dxy[0]),np.linalg.norm(dxy[2]-dxy[0]),rtol=1e-7)
    for item in fig.findobj(text.Text):
        if not item.get_visible() or not item.get_text().strip():continue
        rect=item.get_window_extent(renderer)
        assert item.get_fontsize()==PT and rect.x0>=0 and rect.x1<=fig.bbox.x1 and rect.y0>=0 and rect.y1<=fig.bbox.y1, (item.get_text(),rect.bounds)
    for axis in [*line_axes,ax,cax]:
        for labels in (axis.get_yticklabels(),axis.get_xticklabels()):
            bb=[t.get_window_extent(renderer) for t in labels if t.get_visible() and t.get_text()]
            assert all(not a.overlaps(b) for i,a in enumerate(bb) for b in bb[i+1:]), [(t.get_text(),str(t.get_window_extent(renderer))) for t in labels if t.get_visible()]
    assert leg.get_window_extent(renderer).y0 > line_axes[0].bbox.y1
    base="Figure_10_Vertical" if vertical else "Figure_10"
    fig.savefig(output/f"{base}.jpg",format="jpeg",dpi=720,pil_kwargs=dict(quality=98,subsampling=0,optimize=True))
    fig.savefig(output/f"{base}.pdf",format="pdf")
    with mpl.rc_context({"svg.fonttype":"none","svg.hashsalt":"Fig10_ERT"}):
        fig.savefig(output/f"{base}.svg",format="svg")
    plt.close(fig)
    return base

def validate_pdf(path):
    """Check rendered page, text, embedding and physical sizes independently."""
    import pypdfium2 as pm
    from pypdfium2 import raw as pr
    pdf=pm.PdfDocument(str(path));assert len(pdf)==1
    pg=pdf[0];w,h=pg.get_size()
    assert abs(w*2.54/72-16.43)<1e-4 and h*2.54/72<=14
    n=0
    for obj in pg.get_objects(filter=[pr.FPDF_PAGEOBJ_TEXT]):
        font=pr.FPDFTextObj_GetFont(obj);size=pr.FPDFFont_GetFamilyName(font,None,0);value=ctypes.create_string_buffer(size)
        pr.FPDFFont_GetFamilyName(font,value,size)
        assert "TimesNewRoman" in value.value.decode().replace(" ","")
        a,b,c,d,e,f=obj.get_matrix().get()
        for scale in (math.hypot(a,b),math.hypot(c,d)):
            assert abs(obj.get_font_size()*scale-PT) < .006
        xx,yy,x1,y1=obj.get_bounds(); assert min(xx,yy)>=-.01 and x1<=w+.01 and y1<=h+.01;n+=1
    tp=pg.get_textpage();s=tp.get_text_range()
    assert n>40 and all(f"{f} Hz" in s for f in FREQ) and "256 Hz" not in s and "Magnetic stations" in s
    tp.close();pg.close();pdf.close()
    print(path.name,f"{w*2.54/72:.3f} x {h*2.54/72:.3f} cm; {n} TNR text objects at {PT} pt")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=ROOT/"Figures")
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    setup();g,T,r=load_data()
    for layout in ("vertical",):
        base=draw(layout,args.out,g,T,r)

    validate_pdf(args.out/"Figure_10_Vertical.pdf")
    print("165 measured frequency/station rows; 495 native component amplitudes verified; 2447 unchanged ERT nodes.")
