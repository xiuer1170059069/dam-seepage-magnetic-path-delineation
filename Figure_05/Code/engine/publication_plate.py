"""Render from per-quantity four-column publication tables using the Set2 graphical layout.
Run: python Source/render.py (operates only within its Figure_05 folder).
Do not use the legacy pi/4 scaling code with this dataset."""
import os,sys,tempfile,json
from pathlib import Path
import numpy as np
from PIL import Image
O=Path(__file__).resolve().parents[1];V=O/'Verification'
sys.dont_write_bytecode=True
os.environ['DATA_ROOT']=str(O/'Data'/'replot');os.environ['OUTPUT_DIR']=str(V)
import plot_set2 as m
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
def render(root):
 m.DATA_DIR=root
 got=[];old=m.plt.close;m.plt.close=lambda fig=None:got.append(fig) if isinstance(fig,Figure) else None
 try:
  with tempfile.TemporaryDirectory(prefix='fig5check_') as p:m.build_fig45('triple',dpi=72,base_png_out=Path(p)/'start.png')
 finally:m.plt.close=old
 return got[-1]
def cmp(pic,ref):
 a=np.asarray(Image.open(pic).convert('RGB'));b=np.asarray(Image.open(ref).convert('RGB'));assert a.shape==b.shape,(a.shape,b.shape)
 n=a.shape[0]*a.shape[1]; total=0;cnt=0;mx=0
 for i in range(0,len(a),128):
  d=abs(a[i:i+128].astype('int16')-b[i:i+128].astype('int16'));mx=max(int(d.max()),mx);total+=int(d.sum());cnt+=int(np.any(d,axis=-1).sum())
 return dict(size_px=[int(a.shape[1]),int(a.shape[0])],pixels_different=cnt,pixels_total=n,fraction=cnt/n,max_rgb_error=mx,mean_abs_channel_error=total/(n*3))

if __name__=='__main__':
 f=render(O/'Data'/'replot');from print_style import apply;apply(f)
 for ext in ['png','jpg','pdf']:
  f.savefig(O/f'Figure_05.{ext}',dpi=720,facecolor='white',**({'pil_kwargs':{'quality':96,'subsampling':0}} if ext=='jpg' else {}))
 plt.close(f)
