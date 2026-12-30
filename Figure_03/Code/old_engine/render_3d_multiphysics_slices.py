import os
from matplotlib import font_manager
def configure_fonts(lang="CN", base_size=6.5):
    """配置与 EGV20 论文统一的 Times New Roman（英文/数学）及中文出版级字体环境"""
    for tf in (
        r"C:\Windows\Fonts\times.ttf",
        r"C:\Windows\Fonts\timesbd.ttf",
        r"C:\Windows\Fonts\timesi.ttf",
        r"C:\Windows\Fonts\timesbi.ttf",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
    ):
        if os.path.exists(tf):
            try:
                font_manager.fontManager.addfont(tf)
            except Exception:
                pass
    rc = {
        "font.size": base_size,
        "axes.labelsize": base_size,
        "axes.titlesize": base_size + 1.0,
        "xtick.labelsize": base_size - 0.8,
        "ytick.labelsize": base_size - 0.8,
        "legend.fontsize": base_size - 0.5,
        "figure.titlesize": base_size + 2.0,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "axes.unicode_minus": True,
        "mathtext.fontset": "custom",
        "mathtext.rm": "Times New Roman",
        "mathtext.it": "Times New Roman:italic",
        "mathtext.bf": "Times New Roman:bold",
        "mathtext.sf": "Times New Roman",
        "mathtext.tt": "Times New Roman",
        "mathtext.cal": "Times New Roman:italic",
        "mathtext.fallback": "stix",
    }
    if lang == "CN":
        rc["font.family"] = "sans-serif"
        rc["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans SC", "DejaVu Sans", "Arial"]
        rc["font.serif"] = ["Microsoft YaHei", "SimSun", "Times New Roman"]
        latin_font = "Times New Roman"
    else:
        rc["font.family"] = "serif"
        rc["font.serif"] = ["Times New Roman"]
        rc["font.sans-serif"] = ["Times New Roman", "Arial", "DejaVu Sans"]
        latin_font = "Times New Roman"
    return rc, latin_font
