# Figure–Data–Code Index

Every figure folder follows a unified layout:
- `Figure/` — rendered publication figures (`.jpg`, `.png`, `.pdf`)
- `Source/` — editable vector/layout sources (`.pptx`) for schematic and field-photo figures (`Figure_01`, `Figure_02`, `Figure_08`)
- `Data/` — consolidated CSV tables directly backing each subpanel (`Figure_03`–`Figure_07`, `Figure_09`, `Figure_10`)
- `Code/` — plotting scripts and supporting configuration files (`plot.py`)

---

## Summary Overview

| Folder | Content | Figures | Source / Code | Data CSVs |
| --- | --- | --- | --- | --- |
| `Figure_01/` | Source circuit & receiver arrangement schematic | `Figure_01_720dpi.jpg` | `Source/Editable_Figure_01.pptx` | — (schematic) |
| `Figure_02/` | 3D embankment model, FE mesh & survey lines | `Figure_02.png` | `Source/Editable_Figure_02.pptx` | — (model schematic) |
| `Figure_03/` | 256 Hz multi-slice FE responses (intact, single, branched) | `Figure_03.jpg`, `Figure_03.pdf` | `Code/plot.py` (`old_engine/` required) | 12 CSVs (`Fig03a`–`l`, ~253 MB) |
| `Figure_04/` | Single-channel 256 Hz surface & L1–L5 profiles | `Figure_04_720dpi.jpg` | `Code/plot.py` (`engine/` required) | 12 CSVs (`Fig04a`–`l`) |
| `Figure_05/` | Three-branch 256 Hz surface & L1–L5 profiles | `Figure_05.jpg`, `Figure_05.pdf` | `Code/plot.py` (`engine/` required) | 12 CSVs (`Fig05a`–`l`) |
| `Figure_06/` | L2 sweeps: dam height, channel size, porosity | `Figure_06_720dpi.jpg`, `Figure_06.pdf` | `Code/plot.py` | 12 CSVs (`Fig06a1`–`d3`) |
| `Figure_07/` | L2 sweeps: frequency, water level, electrode X | `Figure_07_720dpi.jpg`, `Figure_07.pdf` | `Code/plot.py` | 12 CSVs (`Fig07a1`–`d3`) |
| `Figure_08/` | Tangziwu Dam field photos & survey layout | `Figure_08_Tangziwu_Dam_600dpi.png` | `Source/Editable_Figure_08.pptx` | — (field photos) |
| `Figure_09/` | Tangziwu Dam 256 Hz maps, profiles & candidate paths | `Figure_09.jpg`, `Figure_09.pdf` | `Code/plot.py` | 7 CSVs (`Fig09a`–`f`, `Fig09_Hx`) |
| `Figure_10/` | Five-frequency magnetic profiles & ERT section along A–A′ | `Figure_10_Vertical.jpg`, `Figure_10_Vertical.pdf` | `Code/plot.py` | 6 CSVs (`Fig10a`–`e`, `Fig10_Hx`) |

---

## Detailed File Mapping

### `Figure_01/` — Schematic: Source Circuit and Receiver Arrangement
- **Figure**: [`Figure_01_720dpi.jpg`](Figure_01/Figure/Figure_01_720dpi.jpg)
- **Source**: [`Editable_Figure_01.pptx`](Figure_01/Source/Editable_Figure_01.pptx)
- **Data**: None (conceptual schematic).

### `Figure_02/` — 3D Embankment Model, FE Mesh, and Survey Lines
- **Figure**: [`Figure_02.png`](Figure_02/Figure/Figure_02.png)
- **Source**: [`Editable_Figure_02.pptx`](Figure_02/Source/Editable_Figure_02.pptx)
- **Data**: None (geometry/mesh diagram).

### `Figure_03/` — 256 Hz Multi-Slice FE Responses (Intact / Single / Three-Branch)
- **Figures**: [`Figure_03.jpg`](Figure_03/Figure/Figure_03.jpg), [`Figure_03.pdf`](Figure_03/Figure/Figure_03.pdf)
- **Script**: [`Figure_03/Code/plot.py`](Figure_03/Code/plot.py) (uses `Figure_03/Code/old_engine/` — keep intact)
- **Data** (`Figure_03/Data/`, total ~253 MB):

| Subpanel | File | Rows | Columns |
| --- | --- | ---: | --- |
| (a) | `Fig03a_Intact_Conductivity_S_m.csv` | 506,285 | `slice, x, y, z, value` |
| (b) | `Fig03b_Single_Conductivity_S_m.csv` | 506,285 | `slice, x, y, z, value` |
| (c) | `Fig03c_Branched_Conductivity_S_m.csv` | 506,285 | `slice, x, y, z, value` |
| (d) | `Fig03d_Intact_J_1A_mA_m2.csv` | 372,743 | `slice, x, y, z, Jmag_mA_m2, Jx_real_mA_m2, Jy_real_mA_m2, Jz_real_mA_m2` |
| (e) | `Fig03e_Single_J_1A_mA_m2.csv` | 372,754 | `slice, x, y, z, Jmag_mA_m2, Jx_real_mA_m2, Jy_real_mA_m2, Jz_real_mA_m2` |
| (f) | `Fig03f_Branched_J_1A_mA_m2.csv` | 372,777 | `slice, x, y, z, Jmag_mA_m2, Jx_real_mA_m2, Jy_real_mA_m2, Jz_real_mA_m2` |
| (g) | `Fig03g_Intact_Hy_1A_mA_m.csv` | 365,403 | `slice, x, y, z, value` |
| (h) | `Fig03h_Single_Hy_1A_mA_m.csv` | 365,403 | `slice, x, y, z, value` |
| (i) | `Fig03i_Branched_Hy_1A_mA_m.csv` | 365,403 | `slice, x, y, z, value` |
| (j) | `Fig03j_Intact_Gzy_sigma0p8m_per_m.csv` | 372,023 | `slice, x, y, z, value` |
| (k) | `Fig03k_Single_Gzy_sigma0p8m_per_m.csv` | 372,023 | `slice, x, y, z, value` |
| (l) | `Fig03l_Branched_Gzy_sigma0p8m_per_m.csv` | 372,023 | `slice, x, y, z, value` |

### `Figure_04/` — Single-Channel Model Surface & L1–L5 Profiles (256 Hz)
- **Figure**: [`Figure_04_720dpi.jpg`](Figure_04/Figure/Figure_04_720dpi.jpg) (note: no `.pdf` currently stored in `Figure/`)
- **Script**: [`Figure_04/Code/plot.py`](Figure_04/Code/plot.py) (`--validate` passed: 132 unpacked four-column files OK)
- **Data** (`Figure_04/Data/`, columns: `section, case, x, y, z, value`, 1,142 rows each):
  - `(a)` `Fig04a_AbsHx_mA_per_m.csv` · `(b)` `Fig04b_gx_mA_per_m2.csv` · `(c)` `Fig04c_log10_Tzx.csv` · `(d)` `Fig04d_Gzx_per_m.csv`
  - `(e)` `Fig04e_AbsHy_mA_per_m.csv` · `(f)` `Fig04f_gy_mA_per_m2.csv` · `(g)` `Fig04g_log10_Tzy.csv` · `(h)` `Fig04h_Gzy_per_m.csv`
  - `(i)` `Fig04i_AbsHz_mA_per_m.csv` · `(j)` `Fig04j_gz_mA_per_m2.csv` · `(k)` `Fig04k_log10_Tc.csv` · `(l)` `Fig04l_Gc_per_m.csv`

### `Figure_05/` — Three-Branch Model Surface & L1–L5 Profiles (256 Hz)
- **Figures**: [`Figure_05.jpg`](Figure_05/Figure/Figure_05.jpg), [`Figure_05.pdf`](Figure_05/Figure/Figure_05.pdf)
- **Script**: [`Figure_05/Code/plot.py`](Figure_05/Code/plot.py) (`--validate` passed: 132 unpacked four-column files OK)
- **Data** (`Figure_05/Data/`, columns: `section, case, x, y, z, value`, 1,142 rows each; `Surface` and `L1–L5` all span `Y = 89.25–159.25 m`):
  - `(a)` `Fig05a_AbsHx_mA_per_m.csv` · `(b)` `Fig05b_gx_mA_per_m2.csv` · `(c)` `Fig05c_log10_Tzx.csv` · `(d)` `Fig05d_Gzx_per_m.csv`
  - `(e)` `Fig05e_AbsHy_mA_per_m.csv` · `(f)` `Fig05f_gy_mA_per_m2.csv` · `(g)` `Fig05g_log10_Tzy.csv` · `(h)` `Fig05h_Gzy_per_m.csv`
  - `(i)` `Fig05i_AbsHz_mA_per_m.csv` · `(j)` `Fig05j_gz_mA_per_m2.csv` · `(k)` `Fig05k_log10_Tc.csv` · `(l)` `Fig05l_Gc_per_m.csv`

### `Figure_06/` — Parametric Sweeps: Dam Height, Channel Size, Porosity
- **Figures**: [`Figure_06_720dpi.jpg`](Figure_06/Figure/Figure_06_720dpi.jpg), [`Figure_06.pdf`](Figure_06/Figure/Figure_06.pdf)
- **Script**: [`Figure_06/Code/plot.py`](Figure_06/Code/plot.py)
- **Data** (`Figure_06/Data/`):

| Row | Factor | Profile CSVs (`|Hy|`, `gz`, `Gzy`) | Rows each | Peak Summary CSV | Rows |
| --- | --- | --- | ---: | --- | ---: |
| 1 | Dam height (`Hb_m`) | `Fig06a1_DamHeight_Hy_mA_per_m.csv`, `Fig06b1_DamHeight_gz_mA_per_m2.csv`, `Fig06c1_DamHeight_Gzy_per_m.csv` | 3,505 | `Fig06d1_DamHeight_Peaks.csv` | 5 |
| 2 | Channel size (`Lsl_m`) | `Fig06a2_ChannelSize_Hy_mA_per_m.csv`, `Fig06b2_ChannelSize_gz_mA_per_m2.csv`, `Fig06c2_ChannelSize_Gzy_per_m.csv` | 3,505 | `Fig06d2_ChannelSize_Peaks.csv` | 5 |
| 3 | Channel porosity (`phi_c`) | `Fig06a3_Porosity_Hy_mA_per_m.csv`, `Fig06b3_Porosity_gz_mA_per_m2.csv`, `Fig06c3_Porosity_Gzy_per_m.csv` | 2,804 | `Fig06d3_Porosity_Peaks.csv` | 4 |

### `Figure_07/` — Parametric Sweeps: Frequency, Water Level, Negative-Electrode Position
- **Figures**: [`Figure_07_720dpi.jpg`](Figure_07/Figure/Figure_07_720dpi.jpg), [`Figure_07.pdf`](Figure_07/Figure/Figure_07.pdf)
- **Script**: [`Figure_07/Code/plot.py`](Figure_07/Code/plot.py)
- **Data** (`Figure_07/Data/`):

| Row | Factor | Profile CSVs (`|Hy|`, `gz`, `Gzy`) | Rows each | Peak Summary CSV | Rows |
| --- | --- | --- | ---: | --- | ---: |
| 1 | Source frequency (`freq_Hz`) | `Fig07a1_Frequency_Hy_mA_per_m.csv`, `Fig07b1_Frequency_gz_mA_per_m2.csv`, `Fig07c1_Frequency_Gzy_per_m.csv` | 5,608 | `Fig07d1_Frequency_Peaks.csv` | 8 |
| 2 | Water level (`Hw_m`) | `Fig07a2_WaterLevel_Hy_mA_per_m.csv`, `Fig07b2_WaterLevel_gz_mA_per_m2.csv`, `Fig07c2_WaterLevel_Gzy_per_m.csv` | 3,505 | `Fig07d2_WaterLevel_Peaks.csv` | 5 |
| 3 | Negative electrode (`Xneg_m`) | `Fig07a3_ElectrodeX_Hy_mA_per_m.csv`, `Fig07b3_ElectrodeX_gz_mA_per_m2.csv`, `Fig07c3_ElectrodeX_Gzy_per_m.csv` | 3,505 | `Fig07d3_ElectrodeX_Peaks.csv` | 5 |

### `Figure_08/` — Field Photos & Survey Layout at Tangziwu Dam
- **Figure**: [`Figure_08_Tangziwu_Dam_600dpi.png`](Figure_08/Figure/Figure_08_Tangziwu_Dam_600dpi.png)
- **Source**: [`Editable_Figure_08.pptx`](Figure_08/Source/Editable_Figure_08.pptx)
- **Data**: None (field photographs and layout annotations).

### `Figure_09/` — Tangziwu Dam 256 Hz Survey Maps, Profiles & Candidate Paths
- **Figures**: [`Figure_09.jpg`](Figure_09/Figure/Figure_09.jpg), [`Figure_09.pdf`](Figure_09/Figure/Figure_09.pdf)
- **Script**: [`Figure_09/Code/plot.py`](Figure_09/Code/plot.py) (uses local-coordinate CSVs)
- **Line coverage (Y, 2 m spacing)**: `Lt1` `−6..62 m` (35 pts) · `Lt2` `−4..62 m` (34 pts) · `Lt3` `−2..62 m` (32 pts; missing `Y = 0 m`) · `Lt4` `−2..62 m` (33 pts) · `Lt5` `12..62 m` (26 pts)
- **Data** (`Figure_09/Data/`):

| Subpanel | File | Rows | Columns |
| --- | --- | ---: | --- |
| (a) | `Fig09a_Stacked_Maps_and_Paths.csv` | 628 | `line, quantity, unit, x, y, z, value, data_type, path_id, status` |
| (b) | `Fig09b_Multi_Profile_and_Paths.csv` | 318 | `line, quantity, unit, x, y, z, value, data_type, path_id, status` |
| (c) | `Fig09c_Hy_mA_per_m.csv` | 160 | `line, x, y, z, value` |
| (d) | `Fig09d_Hz_mA_per_m.csv` | 160 | `line, x, y, z, value` |
| (e) | `Fig09e_gy_mA_per_m2.csv` | 150 | `line, x, y, z, value` |
| (f) | `Fig09f_Gzy_per_m.csv` | 150 | `line, x, y, z, value` |
| — (aux) | `Fig09_Hx_mA_per_m.csv` | 160 | `line, x, y, z, value` |

### `Figure_10/` — Five-Frequency Magnetic Profiles & ERT Inversion along A–A′
- **Figures**: [`Figure_10_Vertical.jpg`](Figure_10/Figure/Figure_10_Vertical.jpg), [`Figure_10_Vertical.pdf`](Figure_10/Figure/Figure_10_Vertical.pdf)
- **Script**: [`Figure_10/Code/plot.py`](Figure_10/Code/plot.py) (frequencies: 2, 8, 32, 512, 1024 Hz)
- **Data** (`Figure_10/Data/`):

| Subpanel | File | Rows | Columns |
| --- | --- | ---: | --- |
| (a) | `Fig10a_Hy_5freq_mA_per_m.csv` | 165 | `frequency_Hz, x, y, z, value` |
| (b) | `Fig10b_Hz_5freq_mA_per_m.csv` | 165 | `frequency_Hz, x, y, z, value` |
| (c) | `Fig10c_gy_5freq_mA_per_m2.csv` | 155 | `frequency_Hz, x, y, z, value` |
| (d) | `Fig10d_Gzy_5freq_per_m.csv` | 155 | `frequency_Hz, x, y, z, value` |
| (e) | `Fig10e_ERT_inversion_ohm_m.csv` | 2,447 | `x, y, z, resistivity_ohm_m` |
| — (aux) | `Fig10_Hx_5freq_mA_per_m.csv` | 165 | `frequency_Hz, x, y, z, value` |
