"""Replot Figure 03 from the 12 consolidated CSVs in ../Data using Code/old_engine.
python Code/plot.py [--lang EN|CN|both] [--dpi 720] [--out Figures]
Hy uses the unfiltered native magnitude without contour strokes; Gzy uses a 0.8 m Gaussian-weighted linear slope of log10(|Hz|/|Hy|) along Y. J and Hy are normalized to 1 A; arrow directions are from sampled Re(J).
Arrow glyph lengths are logarithmically compressed and the XYZ display uses the historical box aspect.
"""
from pathlib import Path
import os,sys,argparse,json,warnings,math
sys.dont_write_bytecode=True
warnings.filterwarnings('ignore',message="The 'float_precision' argument is deprecated.*");os.environ['SOURCE_DATE_EPOCH']='0'
ROOT=Path(__file__).resolve().parents[1];HERE=ROOT/'Code';ENG=HERE/'old_engine';sys.path.insert(0,str(ENG))
import native_fields as nf,render_combined_master_figure as m
import matplotlib.pyplot as plt,numpy as np
from PIL import Image
from pptx import Presentation
from pptx.util import Inches
from io import BytesIO
def slide(src,dest,W,H):
 im=Image.open(src).convert('RGB');ix,iy=im.size
 prs=Presentation();prs.slide_width=Inches(W);prs.slide_height=Inches(H);sl=prs.slides.add_slide(prs.slide_layouts[6]);xx=[0,int(ix*.337),int(ix*.592),int(ix*.839)];yy=[0,int(iy*.261),int(iy*.484),int(iy*.707),iy];boxes=[(xx[c],yy[r],xx[c+1],yy[r+1]) for r in range(4) for c in range(3)]+[(xx[-1],0,ix,iy)]
 for x,y,x1,y1 in boxes:
  b=BytesIO();im.crop((x,y,x1,y1)).save(b,'PNG');b.seek(0);l=round(prs.slide_width*x/ix);t=round(prs.slide_height*y/iy);rr=round(prs.slide_width*x1/ix);bb=round(prs.slide_height*y1/iy);sl.shapes.add_picture(b,l,t,rr-l,bb-t)
 prs.save(dest)

def _unpack_fig03_data(src_dir: Path, dst_dir: Path):
    """Unpack the 12 consolidated Fig03a-l CSVs into the slice layout native_fields expects."""
    import csv as _csv
    mapping = [
        ('Fig03a_Intact_Conductivity_S_m.csv',      'Intact',   'Conductivity_S_m',                False),
        ('Fig03b_Single_Conductivity_S_m.csv',      'Single',   'Conductivity_S_m',                False),
        ('Fig03c_Branched_Conductivity_S_m.csv',    'Branched', 'Conductivity_S_m',                False),
        ('Fig03d_Intact_J_1A_mA_m2.csv',            'Intact',   'Jmag_1A_mA_m2',                   True),
        ('Fig03e_Single_J_1A_mA_m2.csv',            'Single',   'Jmag_1A_mA_m2',                   True),
        ('Fig03f_Branched_J_1A_mA_m2.csv',          'Branched', 'Jmag_1A_mA_m2',                   True),
        ('Fig03g_Intact_Hy_1A_mA_m.csv',            'Intact',   'HyMagnitude_1A_mA_m',             False),
        ('Fig03h_Single_Hy_1A_mA_m.csv',            'Single',   'HyMagnitude_1A_mA_m',             False),
        ('Fig03i_Branched_Hy_1A_mA_m.csv',          'Branched', 'HyMagnitude_1A_mA_m',             False),
        ('Fig03j_Intact_Gzy_sigma0p8m_per_m.csv',   'Intact',   'Gzy_YLocalSlope_sigma0p8m_per_m', False),
        ('Fig03k_Single_Gzy_sigma0p8m_per_m.csv',   'Single',   'Gzy_YLocalSlope_sigma0p8m_per_m', False),
        ('Fig03l_Branched_Gzy_sigma0p8m_per_m.csv', 'Branched', 'Gzy_YLocalSlope_sigma0p8m_per_m', False),
    ]
    for fn, case, suffix, is_j in mapping:
        fp = src_dir / fn
        writers = {}; files = []
        try:
            with fp.open('r', encoding='utf-8-sig', newline='') as f:
                r = _csv.reader(f); next(r)
                for row in r:
                    sl = row[0]
                    if is_j and sl == 'Arrow_Vectors':
                        for dim, col in (('x', 5), ('y', 6), ('z', 7)):
                            k = ('Current_Vectors', dim)
                            if k not in writers:
                                od = dst_dir / 'Current_Vectors'; od.mkdir(parents=True, exist_ok=True)
                                fo = (od / f'{case}_J{dim}Real_1A_mA_m2.csv').open('w', encoding='utf-8', newline='')
                                files.append(fo); w = _csv.writer(fo); w.writerow(['x','y','z','value']); writers[k] = w
                            writers[k].writerow([row[1], row[2], row[3], row[col]])
                    else:
                        k = (sl, '')
                        if k not in writers:
                            od = dst_dir / sl; od.mkdir(parents=True, exist_ok=True)
                            fo = (od / f'{case}_{suffix}.csv').open('w', encoding='utf-8', newline='')
                            files.append(fo); w = _csv.writer(fo); w.writerow(['x','y','z','value']); writers[k] = w
                        writers[k].writerow([row[1], row[2], row[3], row[4]])
        finally:
            for fo in files: fo.close()

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=ROOT/'Figures');p.add_argument('--dpi',type=int,default=720);p.add_argument('--lang',choices=['CN','EN','both'],default='both');p.add_argument('--preview',action='store_true');args=p.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True);m.OUTPUT_DIR=str(out)
 import tempfile as _tf; _td=_tf.TemporaryDirectory(prefix='fig03_'); _unpack_fig03_data(ROOT/'Data', Path(_td.name)); data=nf.Tables(Path(_td.name));axis=json.loads((HERE/'axis_geometry.json').read_text(encoding='utf8'))
 layout=json.loads((ENG/'layout_4x3_config.json').read_text(encoding='utf-8-sig'));ratio=layout['height_in']/layout['width_in'];layout['width_in']=16.43/2.54;layout['height_in']=layout['width_in']*ratio
 caps={n:(min(data.stats[c,n][0] for c in nf.CASES),max(data.stats[c,n][1] for c in nf.CASES)) for n in nf.F};print('Native plot data ranges',caps,flush=True)
 j=100*max(8,math.ceil(caps['normJ'][1]/100));h=10*max(5,math.ceil(caps['Hy'][1]/10));g=1.0  # common display limits; triangles denote tails, with no clipping in the source tables.
 assert 0<caps['sigma'][0] and caps['sigma'][0]>=.0003 and caps['sigma'][1]<=3
 def lab_en(a,b=''):return a+('\n'+b if b else '')
 from matplotlib.colors import LinearSegmentedColormap
 hs=[(0,'#193f6b'),(3,'#568db3'),(7,'#9dd6e3'),(12,'#d1e5c2'),(16,'#ead76c'),(25,'#ed9e53'),(35,'#d85538'),(h,'#801b34')]
 hc=LinearSegmentedColormap.from_list('along_dam',[(val/h,col) for val,col in hs],N=1024)
 # Shared, fixed anchors at print size (16.43 cm). Do not use 3D tick extents
 # computed at interactive DPI: their actual export positions differ.
 for row in range(4):
  shift=row*.22317
  layout['labels'][f'xlabel_{row}'].update(x=.32059,y=.71178-shift)
  layout['labels'][f'ylabel_{row}'].update(x=.1060,y=.7480-shift)
  layout['labels'][f'cblabel_{row}']['x'] += .013
 def rows(l):
  cn=l=='CN';desc=[
  ('sigma',m.CMAP_RES_RAINBOW_VIVID.reversed(),{'type':'log','vmin':.0003,'vmax':3,'ticks':[.001,.01,.1,1,3],'contour_levels':[.001,.03,.5]},'体电导率' if cn else 'Bulk conductivity',r'$\sigma$ (S/m)'),
  ('normJ',m.CMAP_SCI_CURRENT,{'type':'linear','vmin':0,'vmax':j,'ticks':[0,j/4,j/2,j*.75,j],'contour_levels':[1.5,6,60,350]},'电流密度' if cn else 'Current density',r'$|\mathbf{J}|_{1\mathrm{A}}$ (mA/m²)'),
  ('Hy',hc,{'type':'linear','vmin':0,'vmax':h,'ticks':[0,10,h/2,h],'contour_levels':[]},'沿坝磁场' if cn else 'Along-dam field',r'$|H_y|_{1\mathrm{A}}$ (mA/m)'),
  ('Tzy',m.CMAP_SCI_BIPOLAR,{'type':'linear','vmin':-g,'vmax':g,'ticks':[-g,-.5,0,.5,g],'contour_levels':[],'extend':'both'},'倾子对数梯度' if cn else 'Log tipper gradient',r'$G_{zy}$ ($\mathrm{m}^{-1}$)'+'\n'+r'$\sigma_Y=0.8$ m')]
  return [dict(field=n,cmap=cm,spec=sp,is_cutaway=n=='sigma',cb_label=lab_en(name,units)) for n,cm,sp,name,units in desc]
 states=[dict(case=c,tables=data,leak=c!='Intact',paths=[] if c=='Intact' else ([axis['single']] if c=='Single' else axis['branched'])) for c in nf.CASES]
 pkg=dict(coords=None,input_states=states,row_defs={'CN':rows('CN'),'EN':rows('EN')})
 ctx=m.build_4x3_context_from_layout(pkg,None,layout)
 for lang in (['EN','CN'] if args.lang=='both' else [args.lang]):
  a,b=m.render_master_4x3_from_layout(pkg,None,layout,lang,args.dpi,ctx);stem='Figure_03'+('_CN' if lang=='CN' else '');dst=out/(stem+'.png');Path(a).replace(dst);Path(b).replace(out/(stem+'.pdf'))
  im=Image.open(dst).convert('RGB');im.save(out/(stem+'.jpg'),quality=96,subsampling=0,dpi=(args.dpi,args.dpi))
  if not args.preview:slide(dst,out/(stem+'_Panel_Placement.pptx'),layout['width_in'],layout['height_in'])
  print('OK',lang,im.size,flush=True)
if __name__=='__main__':main()