# dam-seepage-magnetic-path-delineation

Research data, figures, and plotting scripts for the manuscript:

> *Delineating potential seepage pathways in embankment dams using controlled-source multicomponent magnetic measurements*

## Directory Layout

Each figure from `Figure_01` to `Figure_10` is organized with its own rendered images, editable sources or plotting scripts, and corresponding CSV datasets.

```text
dam-seepage-magnetic-path-delineation/
├── Figure_01/          # Schematic: source circuit & receiver arrangement (Figure/, Source/)
├── Figure_02/          # 3D embankment model, FE mesh & survey lines (Figure/, Source/)
├── Figure_03/          # 256 Hz multi-slice FE responses (Figure/, Data/, Code/)
├── Figure_04/          # Single-channel 256 Hz profiles (Figure/, Data/, Code/)
├── Figure_05/          # Three-branch 256 Hz profiles (Figure/, Data/, Code/)
├── Figure_06/          # L2 sweeps: dam height, channel size, porosity (Figure/, Data/, Code/)
├── Figure_07/          # L2 sweeps: frequency, water level, electrode X (Figure/, Data/, Code/)
├── Figure_08/          # Tangziwu Dam field photos & layout (Figure/, Source/)
├── Figure_09/          # Tangziwu Dam 256 Hz maps, profiles & paths (Figure/, Data/, Code/)
├── Figure_10/          # Five-frequency magnetic profiles & ERT section (Figure/, Data/, Code/)
├── DATA_INDEX.md       # Full subpanel-to-CSV mapping with row counts & columns
└── README.md
```

See [DATA_INDEX.md](DATA_INDEX.md) for the complete mapping between every figure/subpanel, CSV data file, row count, column schema, and plotting script.

## Reproducing Figures

All plotting scripts read directly from their sibling `../Data/` directory (default output is `../Figures/`, keeping archived `../Figure/` untouched):

```bash
# Validate Figure 04 and Figure 05 unpacked plotting datasets
python Figure_04/Code/plot.py --validate
python Figure_05/Code/plot.py --validate

# Redraw individual figures into a new output directory
python Figure_03/Code/plot.py --lang EN --dpi 720 --out Figure_03/Figures
python Figure_04/Code/plot.py --out Figure_04/Figures
python Figure_05/Code/plot.py --out Figure_05/Figures
python Figure_06/Code/plot.py --dpi 720 --out Figure_06/Figures
python Figure_07/Code/plot.py --dpi 720 --out Figure_07/Figures
python Figure_09/Code/plot.py --output-dir Figure_09/Figures
python Figure_10/Code/plot.py --out Figure_10/Figures
```

## Notes

- `Manuscript/` (local Word draft) is ignored via `.gitignore` by default.
- `Figure_03/Data/` contains 12 large CSV files (17.9–24.7 MB each, ~253.8 MiB raw / ~36.5 MiB zlib-compressed). Each file is well below GitHub's 100 MB limit and plain Git compresses them ~7× without requiring Git LFS or risking LFS bandwidth caps.
- `Figure_09/Data/` line coverage along Y (2 m spacing): `Lt1` (`−6..62 m`, 35 pts), `Lt2` (`−4..62 m`, 34 pts), `Lt3` (`−2..62 m`, 32 pts, missing `Y = 0 m`), `Lt4` (`−2..62 m`, 33 pts), `Lt5` (`12..62 m`, 26 pts). On `Lt4`, `Y = −2..4 m` has full coverage with only a weak single-station `|Hz|` uptick at `Y = 0 m` (`2.28 mA/m`) and no local `|Hy|` peak.
- `Figure_03/Code/old_engine/` and `Figure_04/Code/engine/`, `Figure_05/Code/engine/` are imported directly by their respective `plot.py` scripts and should be kept intact.

## License & Citation

- License: Dual-licensed — **CC-BY-4.0** for research data, figures, editable sources, and documentation; **MIT** for plotting code and configuration scripts. See [LICENSE](LICENSE).
- Citation: TBD (to be updated upon publication with DOI).
