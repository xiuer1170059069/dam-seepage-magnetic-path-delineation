"""Data-coordinate contour planes for Figure 9a; no map or CAD registration.
The quadrilateral cells of each adjacent pair of lines are split into two
triangles. All four measured corners must exist and be finite. This excludes
unsurveyed line ends, gaps, and one-sided gradient endpoints. The displayed
perspective has identical affine coefficients on all four planes; only the
vertical page offset differs. X and Y are archived local survey metres.
"""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import numpy as np
import pandas as pd
import matplotlib.tri as mtri
from matplotlib.colors import Normalize, LogNorm, TwoSlopeNorm
import matplotlib.patheffects as pe

def verify_source(data, root, pathways):
    d=pd.read_csv(root.parent/'Data'/'Figure_09_Data_EN.csv')
    c={'Line':'line','Station':'station','Cross-dam X (m)':'X_m','Along-dam Y (m)':'Y_m',
       'Hy amplitude (mA/m)':'Hy','Hz amplitude (mA/m)':'Hz','gy (mA/m²)':'gy','Gzy (1/m)':'Gzy'}
    d=d[list(c)+['Candidate path pick','Frequency (Hz)']].rename(columns=c)
    assert d['Frequency (Hz)'].eq(256).all()
    assert len(d)==d.station.nunique()==len(data)==160
    assert not d.duplicated(['X_m','Y_m']).any()
    assert (d.line==d.station.str.split('#').str[0]).all()
    join=d.merge(data,on=['line','X_m','Y_m'],validate='one_to_one',suffixes=('_en','_all'))
    assert len(join)==len(d)
    for k in ('Hy','Hz','gy','Gzy'):
        np.testing.assert_allclose(join[k+'_en'],join[k+'_all'],rtol=1e-10,atol=1e-10,equal_nan=True)
    # Use original workbook cells, not a GIS-derived position or a previously rendered image.
    ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with ZipFile(root.parent/'Data'/'Magnetic_A_Corrected.xlsx') as z:
        ws=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        rr=ws.findall('.//s:sheetData/s:row',ns)[1:]; orig=[]
        for row in rr:
            vals={''.join(a for a in cell.get('r') if a.isalpha()):cell.findtext('s:v',namespaces=ns)
                  for cell in row.findall('s:c',ns)}
            if not all(vals.get(k) not in (None,'') for k in ('A','B','E','F')): continue
            orig.append((float(vals['B']),float(vals['A'])-6,abs(float(vals['E']))/1000,abs(float(vals['F']))/1000))
    raw=pd.DataFrame(orig,columns=['X_m','Y_m','Hy_raw','Hz_raw'])
    m=d.merge(raw,on=['X_m','Y_m'],validate='one_to_one')
    assert len(m)==len(raw)==160
    for k in ['Hy','Hz']:
        np.testing.assert_allclose(m[k],m[k+'_raw'],atol=1e-10,rtol=0)
    for i,p in enumerate(pathways):
        mapped={f"Lt{ln[1:]}":float(y) for ln,y in p['points'].items()}
        hits=d[d['Candidate path pick'].fillna('').str.split(';').apply(lambda names:p['id'] in names)]
        assert dict(zip(hits.line,hits.Y_m))==mapped
    assert d['Candidate path pick'].notna().sum()==7
    return d.sort_values(['X_m','Y_m']).reset_index(drop=True)

def full_cells(d,k):
    valid=d[k].notna().to_numpy()
    lookup={(float(r.X_m),float(r.Y_m)):j for j,r in d.iterrows() if valid[j]}
    xs=sorted(d.X_m.unique()); ys=sorted(d.Y_m.unique())
    steps=np.diff(ys); assert np.all(steps==2) and len(xs)==5
    tris=[]
    for a,b in zip(xs,xs[1:]):
        for c,e in zip(ys,ys[1:]):
            keys=((a,c),(a,e),(b,e),(b,c))
            if all(key in lookup for key in keys):
                i,j,kk,l=[lookup[key] for key in keys]
                tris.extend([(i,j,kk),(i,kk,l)])
    assert tris
    return np.array(tris)

