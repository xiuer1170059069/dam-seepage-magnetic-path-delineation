"""Redraw Figure 04 from the 12 consolidated CSVs in ../Data (unpacked internally to x,y,z,value tables).
python Code/plot.py --validate
python Code/plot.py --out <empty-folder>
Coordinates: metres; value units, geometry, frequency and state are in each filename.
The line gradient and regularized tipper values are precomputed in the CSVs.
The renderer only scales/interpolates lines for visual display. No analysis is reapplied.
"""
import argparse,os,shutil,subprocess,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
C=Path(__file__).resolve().parent;R=C.parent;E=C/'engine';sys.path.insert(0,str(E))
from plot_csv import read_group,data_files

def _unpack_fig45_data(src_dir: Path, dst_dir: Path):
    """Unpack the 12 consolidated Fig04a-l CSVs into the 132-file layout plot_csv expects."""
    import csv as _csv
    panels = [
        ('Fig04a_AbsHx_mA_per_m.csv', 'AbsHx_mA_per_m'),
        ('Fig04b_gx_mA_per_m2.csv',   'dAbsHx_dY_mA_per_m2'),
        ('Fig04c_log10_Tzx.csv',      'Log10Tzx_unitless'),
        ('Fig04d_Gzx_per_m.csv',      'Gzx_per_m'),
        ('Fig04e_AbsHy_mA_per_m.csv', 'AbsHy_mA_per_m'),
        ('Fig04f_gy_mA_per_m2.csv',   'dAbsHy_dY_mA_per_m2'),
        ('Fig04g_log10_Tzy.csv',      'Log10Tzy_unitless'),
        ('Fig04h_Gzy_per_m.csv',      'Gzy_per_m'),
        ('Fig04i_AbsHz_mA_per_m.csv', 'AbsHz_mA_per_m'),
        ('Fig04j_gz_mA_per_m2.csv',   'dAbsHz_dY_mA_per_m2'),
        ('Fig04k_log10_Tc.csv',       'Log10Tc_unitless'),
        ('Fig04l_Gc_per_m.csv',       'Gc_per_m'),
    ]
    for fn, suf in panels:
        writers = {}; files = []
        try:
            with (src_dir / fn).open('r', encoding='utf-8-sig', newline='') as f:
                r = _csv.reader(f); next(r)
                for sec, case, x, y, z, v in r:
                    k = (sec, case)
                    if k not in writers:
                        od = dst_dir / sec; od.mkdir(parents=True, exist_ok=True)
                        fo = (od / f'Straight_256Hz_{sec}_{case}_{suf}.csv').open('w', encoding='utf-8', newline='')
                        files.append(fo); w = _csv.writer(fo); w.writerow(['x','y','z','value']); writers[k] = w
                    writers[k].writerow([x, y, z, v])
        finally:
            for fo in files: fo.close()

def run():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--validate',action='store_true');ap.add_argument('--out',type=Path)
    a=ap.parse_args()
    if not a.validate and a.out is None:ap.error('Use --validate and/or --out <empty-folder>.')
    fig=4;mode={4:'single',5:'triple'}[fig];_td=tempfile.TemporaryDirectory(prefix='fig45_');data=Path(_td.name);_unpack_fig45_data(R/'Data',data)
    actual=set(data.rglob('*.csv'));expected=set(data_files(data,mode))
    if actual!=expected:raise ValueError(f'Missing/extra plotting tables: {actual^expected}')
    if a.validate:
        for supp in ['Surface']+[f'L{i}' for i in range(1,6)]:
            for state in (['Leakage'] if supp=='Surface' else ['Leakage','NoLeak']):
                read_group(data,mode,supp,state)
        print(f'{len(actual)} four-column plotting files OK.')
    if not a.out:return
    dest=a.out.resolve()
    if dest.exists() and any(dest.iterdir()):raise FileExistsError('Choose a new or empty output directory.')
    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONIOENCODING':'utf8','MPLBACKEND':'Agg','PLOT_DATA_ROOT':str(data)}
    with tempfile.TemporaryDirectory(prefix='EG_redraw45_') as tt:
        t=Path(tt);sub=t/'Code';shutil.copytree(E,sub)
        (t/'Verification').mkdir();env['MPLCONFIGDIR']=str(t/'mpl')
        subprocess.run([sys.executable,str(sub/'publication_plate.py')]+(['--fresh'] if fig==4 else []),cwd=t,env=env,check=True)
        if fig==5:subprocess.run([sys.executable,str(sub/'build_pptx.py')],cwd=t,env=env,check=True)
        files=[f for f in t.glob('Figure_*') if f.suffix.lower() in {'.jpg','.png','.pdf','.pptx'}]
        expected_names= {4:{'Figure_04_720dpi.jpg','Figure_04_720dpi.png','Figure_04_Vector_Placement.pptx'},5:{'Figure_05.jpg','Figure_05.png','Figure_05.pdf','Figure_05_Editable_Panels.pptx'}}[fig]
        assert {f.name for f in files}==expected_names
        dest.mkdir(parents=True,exist_ok=True)
        for f in files:shutil.copy2(f,dest/f.name)
if __name__=='__main__':run()
