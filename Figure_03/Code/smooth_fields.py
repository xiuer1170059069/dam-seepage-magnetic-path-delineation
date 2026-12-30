"""Derive scale-explicit magnetic displays from saved FE samples; no change to raw fields.
For every output (x,y,z), fit log10(|Hz|/|Hy|) = a+b(Y-y) in same-domain
contiguous along-Y support using Gaussian weights (sigma in metres), window +/-3 sigma.
b is Gzy on that spatial scale, not the pointwise FE derivative. Quadrature weights account
for varying native evaluation spacing. Linear fit reproduces linear fields including at edges.
The displayed |Hy| is the unfiltered native amplitude. Trial |Hy| averaging is diagnostic only.
No cross-domain, non-finite or measured missing-gap bridging; no amplitude floor or fill.
A slope requires >=5 points spanning >=1.5 sigma, else NaN. A local amplitude mean
requires only a valid contiguous support (at a single-point support, the native sample).
Usage: python smooth_fields.py --raw ../Data --support ... --out ../Data --audit ...json
"""
import argparse,math,json,warnings
from pathlib import Path
from collections import defaultdict
import numpy as np,pandas as pd
from numba import njit
warnings.filterwarnings('ignore',message="The 'float_precision' argument is deprecated.*")
STATES=['Intact','Single','Branched'];scales=(.4,.6,.8)
NORM=1000/(4*4.2/np.pi)
def fd(s): return ('%.1f'%s).replace('.','p')
@njit(cache=False)
def fit(y,u,d,target,s,der):
 m=u.shape[0];n=len(y);O=np.full((m,len(target)),np.nan)
 for t in range(len(target)):
  i=target[t]
  for r in range(m):
   if not np.isfinite(u[r,i]) or not np.isfinite(d[r,i]):continue
   n0=i
   while n0>0 and y[i]-y[n0-1]<=3*s+1e-8 and y[n0]-y[n0-1]<.126 and d[r,n0-1]==d[r,i] and np.isfinite(u[r,n0-1]): n0-=1
   n1=i
   while n1<n-1 and y[n1+1]-y[i]<=3*s+1e-8 and y[n1+1]-y[n1]<.126 and d[r,n1+1]==d[r,i] and np.isfinite(u[r,n1+1]): n1+=1
   if n1==n0:
    if not der: O[r,t]=u[r,i]
    continue
   if der and (n1-n0+1<5 or y[n1]-y[n0]<1.5*s-1e-9): continue
   sw,sx,sxx,su,sxu=0.,0.,0.,0.,0.
   for j in range(n0,n1+1):
    dx=y[j]-y[i]
    dt=(y[min(j+1,n1)]-y[max(j-1,n0)])/2
    w=dt*math.exp(-.5*(dx/s)**2);v=u[r,j]
    sw+=w;sx+=w*dx;sxx+=w*dx*dx;su+=w*v;sxu+=w*dx*v
   if der: O[r,t]=(sxu-sx*su/sw)/(sxx-sx*sx/sw)
   else: O[r,t]=su/sw
 return O
def quant(v):
 w=v[np.isfinite(v)]
 return dict(total=len(v),finite=len(w),min=float(w.min()),max=float(w.max()),abs_q=[float(k) for k in np.quantile(np.abs(w),[.5,.9,.95,.99,.999])])
def cntr(v,df):
 # Straight/branched profile through nominal channel plane, includes central anomaly and both outer branches.
 sel=(np.abs(df.x.to_numpy()-10)<1e-7)&(df.y.to_numpy()>=110)&(df.y.to_numpy()<=138.5)&np.isfinite(v)
 if not np.any(sel):return None
 ix=np.flatnonzero(sel);ys=df.y.to_numpy()
 return dict(min_at_y=float(ys[ix[np.argmin(v[ix])]]),min=float(np.min(v[ix])),max_at_y=float(ys[ix[np.argmax(v[ix])]]),max=float(np.max(v[ix])))
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--support',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--hy-sigma',type=float,default=.4);p.add_argument('--g-sigma',type=float,default=.8);a=p.parse_args()
 scs=sorted(set(scales+(a.hy_sigma,a.g_sigma)));rpt={'widths_m':scs,'hy_sigma_m':a.hy_sigma,'g_sigma_m':a.g_sigma,'cases':{},'precision_checks':{},'profile_X10_channel_plane':{}}
 # Pipeline tests are not model validation: exact linear slope and no boundary leakage.
 y=np.arange(-2.5,2.51,.1);d=np.ones((1,len(y)));d[0,y>0]=2;u=np.where(y[None,:]<=0,5.+2*y[None,:],500.+3*y[None,:]);res=fit(y,u,d,np.array([15,35]),.8,True);np.testing.assert_allclose(res,[[2,3]],atol=1e-10)
 for case in STATES:
  import time
  planes_needed={f.parent.name for field in ('Gzy_per_m','HyMagnitude_1A_mA_m') for f in a.raw.glob('*/'+case+'_'+field+'.csv')}
  for it in range(180):
   if all((a.support/(case+'_'+plane+'.npz')).is_file() for plane in planes_needed):break
   time.sleep(2)
  else:raise RuntimeError('Missing FE support files for '+case)
  arrays=defaultdict(list);checks={};peaks={}
  for f in sorted(a.support.glob(case+'_*.npz')):
   plane=f.stem[len(case)+1:];t=np.load(f);xz,y,hy,hz,dom=[t[k] for k in ['xz','y','hy','hz','dom']];H=hy*NORM;L=np.full_like(hy,np.nan)
   yes=np.isfinite(hy)&np.isfinite(hz)&(hy>0)&(hz>0);L[yes]=np.log10(hz[yes]/hy[yes]);del hy,hz
   for n,field,der,sel_s,nm in [('Hy','HyMagnitude_1A_mA_m',False,a.hy_sigma,'Hy_YGaussMean_sigma'+fd(a.hy_sigma)+'m_1A_mA_m'),('G','Gzy_per_m',True,a.g_sigma,'Gzy_YLocalSlope_sigma'+fd(a.g_sigma)+'m_per_m')]:
    raw=a.raw/plane/(case+'_'+field+'.csv')
    if not raw.exists():continue
    df=pd.read_csv(raw,float_precision='round_trip');v=df.value.to_numpy();x=df[['x','z']].to_numpy();uk,ix,inv=np.unique(np.round(x,10),axis=0,return_inverse=True,return_index=True);np.testing.assert_allclose(xz,x[ix],atol=1e-9)
    uy,iy=np.unique(np.round(df.y.to_numpy(),8),return_inverse=True);target=np.searchsorted(y,uy-1e-7);np.testing.assert_allclose(y[target],uy,atol=1e-8)
    if not der:
     own=H[inv,target[iy]];dval=np.nanmax(np.abs(v-own));checks[plane]=float(dval);assert dval<1e-6
    arrays[n+':raw'].append(v)
    if plane in ('Channel_Plane','Hy_Above_Plane'):peaks[n+':raw']=cntr(v,df)
    for s in scs:
     mat=fit(y,L if der else H,dom,target,s,der)
     got=mat[inv,iy]
     # Preserve native undefined values in display, even when a neighboring stencil exists.
     got[~np.isfinite(v)]=np.nan
     key=n+':'+str(s);arrays[key].append(got)
     if plane in ('Channel_Plane','Hy_Above_Plane'):peaks[key]=cntr(got,df)
     if der and abs(sel_s-s)<1e-10:
      oo=a.out/plane;oo.mkdir(parents=True,exist_ok=True);fout=oo/(case+'_'+nm+'.csv')
      frame=df.copy();frame['value']=got;frame.to_csv(fout,index=False,float_format='%.17g')
   print(case,plane,flush=True)
  rpt['cases'][case]={k:quant(np.concatenate(v)) for k,v in arrays.items()};rpt['precision_checks'][case]=checks;rpt['profile_X10_channel_plane'][case]=peaks
 a.audit.write_text(json.dumps(rpt,indent=2,allow_nan=False),encoding='utf8')
if __name__=='__main__':main()
