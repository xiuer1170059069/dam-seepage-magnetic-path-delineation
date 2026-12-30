"""Projection-aware direct display of native FE section exports; no cross-plane interpolation."""
from pathlib import Path
import numpy as np,pandas as pd,matplotlib.pyplot as plt,contourpy
from matplotlib import colors
from mpl_toolkits.mplot3d import art3d
CASES=('Intact','Single','Branched')
F={'sigma':'Conductivity_S_m','normJ':'Jmag_1A_mA_m2','Hy':'HyMagnitude_1A_mA_m','Tzy':'Gzy_YLocalSlope_sigma0p8m_per_m'}
def plane(s):
 ax=s['axis'];p=s['pos']
 if ax=='z' and s.get('slope_x'):return 'Hy_Above_Plane' if p>.35 else 'Channel_Plane'
 return ax.upper()+'_'+('%g'%p).replace('.','p')
def indir(name):
 if name.startswith('Y_'):return 0,2
 if name.startswith('X_'):return 1,2
 return 0,1
def index(a,q):return np.searchsorted((a[:-1]+a[1:])*.5,q)
class Tables:
 def __init__(self,folder):
  self.g={};self.vec={};self.stats={}
  for case in CASES:
   st={};root=folder/'Current_Vectors';vs=[];pp=None
   for dim in 'xyz':
    df=pd.read_csv(root/(case+'_J'+dim+'Real_1A_mA_m2.csv'),float_precision='round_trip');xyz=df[['x','y','z']].to_numpy()
    if pp is None:pp=xyz
    else:assert np.array_equal(xyz,pp)
    vs.append(df.value.to_numpy())
   self.vec[case]=(pp,np.column_stack(vs))
   for key,n in F.items():
    lo,hi=np.inf,-np.inf
    for f in sorted(folder.glob('*/'+case+'_'+n+'.csv')):
     ply=f.parent.name;df=pd.read_csv(f,float_precision='round_trip');assert list(df)==['x','y','z','value'];xyz=df.iloc[:,:3].to_numpy();v=df.value.to_numpy();u,w=indir(ply);aa=np.unique(xyz[:,u]);bb=np.unique(xyz[:,w]);ia=np.searchsorted(aa,xyz[:,u]);ib=np.searchsorted(bb,xyz[:,w]);assert len(set(ib*len(aa)+ia))==len(df)
     mat=np.full((len(bb),len(aa)),np.nan);mat[ib,ia]=v;self.g[(case,key,ply)]=(aa,bb,mat)
     lo=min(lo,np.nanmin(v));hi=max(hi,np.nanmax(v))
    self.stats[(case,key)]=(lo,hi)
 def pick(self,case,key,pc):
  name=plane(pc['slice']);aa,bb,V=self.g[case,key,name];u,w=indir(name);P=pc['points'];return V[index(bb,P[...,w]),index(aa,P[...,u])]
 def contours(self,scene,case,field,levels):
  if not levels:return []
  out=[]
  for s in scene.slices:
   axis=s['axis_id'];name=plane(s);a,b,V=self.g[case,field,name]
   gen=contourpy.contour_generator(a,b,np.ma.masked_invalid(V),name='serial',line_type='Separate',corner_mask=False);fixed={axis:scene.part.plane_key(axis,s['pos'])}
   for level in levels:
    for seg in gen.lines(float(level)):
     if len(seg)<3:continue
     # Use only actual level-crossing line geometry, no Gaussian/Chaikin smoothing of field data.
     P=scene.to3d(axis,s['pos'],seg[:,0],seg[:,1],s)
     out+=scene.part.split_polyline(P,fixed)
  return out
 def arrows(self,scene,state):
  from render_combined_master_figure import build_true_3d_arrow_mesh
  pts,vec=self.vec[state['case']];mag=np.linalg.norm(vec,axis=1);cx=scene.cfg['camera'];e,a=np.deg2rad([cx['elev'],cx['azim']]);view=np.array([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.sin(e)]);light=np.array([.35,-.65,.75]);light=light/np.linalg.norm(light);F,C=[],[]
  ref=max(np.nanmax(np.linalg.norm(v,axis=1)) for _,v in self.vec.values())
  for p,v,m in zip(pts,vec,mag):
   if not np.isfinite(m) or m<=1e-14:continue
   q=v/scene.scale;q=q/np.linalg.norm(q);qf=np.clip(1+np.log10(m/ref)/2.8,0,1);sz=.068*scene.cfg['arrow_scale']*(.34+(1.35-.34)*qf)
   color=(.86,.23,.08) if qf>.78 else (.16,.22,.30)
   faces,cols=build_true_3d_arrow_mesh(p,q,sz,scene.scale,np.array(color),light,view,head_l_frac=.40,head_w_frac=.17*1.25,shaft_r_frac=.052*1.25);F.extend(faces);C.extend(cols)
  return F,C
def model_axes(ax,paths,scene,z_top):
 # Thin neutral geometry guide from model centre lines, NOT an amplitude, tube width, or a physical-field contour.
 if not paths:return
 seg=[]
 for ends in paths:
  a,b=np.array(ends);t=np.linspace(0,1,101);v=a[None,:]+t[:,None]*(b-a)[None,:];good=(v[:,0]<=23)&(v[:,2]<=v[:,0]/2+1e-9)
  if good.sum()>1:seg.append(v[good])
 if seg:
  item=art3d.Line3DCollection(seg,colors='#27363a',linewidths=.24,alpha=.59,linestyles='dashed');item.set_zorder(z_top+.1);ax.add_collection3d(item,autolim=False)

def window_to_channel(ax,data,case,field,z_top):
 """Display only the actual high-conductivity pixels of the central cut (a see-through section).
 Edge widths are the actual exported X/Y sample cell footprints, not a tube radius, line symbol or dilation.
 Camera and XYZ values are shared with the historical section geometry. Do not impute/amplify any values.
 """
 from mpl_toolkits.mplot3d.art3d import Poly3DCollection
 aa,bb,sigma=data.g[case,'sigma','Channel_Plane'];_,_,val=data.g[case,field,'Channel_Plane']
 j,i=np.nonzero((sigma>1.)&np.isfinite(val))
 if not len(i):return
 def edges(a):return np.r_[a[0],(a[:-1]+a[1:])/2,a[-1]]
 ae,be=edges(aa),edges(bb)
 x0,x1=ae[i],ae[i+1];y0,y1=be[j],be[j+1]
 def pt(x,y):return np.c_[x,y,2.25-2.10*x/25.25]
 quads=np.stack([pt(x0,y0),pt(x1,y0),pt(x1,y1),pt(x0,y1)],axis=1)
 cmap,norm=data.current_color
 cols=cmap(norm(val[j,i]));cols[:,3]=.90
 pc=Poly3DCollection(quads,facecolors=cols,edgecolors='none',linewidths=0,antialiased=False);pc.set_zorder(z_top+.21);ax.add_collection3d(pc,autolim=False)
