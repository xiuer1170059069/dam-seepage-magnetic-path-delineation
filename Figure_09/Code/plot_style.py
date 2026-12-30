from pathlib import Path
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
WIDTH, HEIGHT = 518.4, 640.8   # pt
BLUE, ORANGE, TEAL, INK = "#155E91", "#BC521B", "#137D79", "#17272F"
GRAY, GRID, BAND = "#647985", "#DDE4E7", "#D6EDE9"
X_RANGE = (-8, 64)
DPI = 600
mpl.rcParams.update({
    "font.family": "Times New Roman", "mathtext.fontset": "stix",
    "font.size": 10.5, "axes.titlesize": 11.5, "axes.labelsize": 11,
    "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": INK,
    "axes.linewidth": .65, "xtick.color": INK, "ytick.color": INK,
    "xtick.labelsize": 10, "ytick.labelsize": 10, "xtick.major.size": 2.7,
    "ytick.major.size": 2.7, "xtick.major.width": .62, "ytick.major.width": .62,
    "xtick.major.pad": 2.7, "ytick.major.pad": 2.7, "svg.fonttype":"none",
    "svg.hashsalt":"V25_Fig09", "pdf.fonttype":42, "axes.unicode_minus":True,
    "path.simplify":False, "savefig.facecolor":"white", "figure.facecolor":"white"
})
