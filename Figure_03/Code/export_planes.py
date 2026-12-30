"""Export legacy Figure 3 cut positions from V4's saved FE runs; reuse verified source plane rows.
python export_planes.py --models .../Models --latest .../Figure_03/Data --out NEW_EMPTY_PATH
The latest --latest directory is optional (identical channel-plane data can be re-evaluated).
No solve, model save, interpolation of one plane onto another, missing-value fill or field enhancement.
"""
import argparse,json,hashlib
from pathlib import Path
import numpy as np,pandas as pd
FIELDS=['Conductivity_S_m','Jmag_1A_mA_m2','HyMagnitude_1A_mA_m','Gzy_per_m']
CASES=['Intact','Single','Branched']
p=argparse.ArgumentParser();p.add_argument('--models',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--latest',type=Path);a=p.parse_args()
assert not a.out.exists();a.out.mkdir(parents=True)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for v in iter(lambda:f.read(8<<20),b''):h.update(v)
 return h.hexdigest()
X=np.arange(185)*.125;Y=np.r_[np.arange(60,110,.5),110+np.arange(1141)*.025,np.arange(139,180.01,.5)]
Z=np.r_[np.arange(0,2.5001,.05),np.arange(2.625,7.5001,.125)]
def cloud(x,y,z):
 x,y,z=np.broadcast_arrays(x,y,z);v=np.c_[x.ravel(),y.ravel(),z.ravel()]
 return v[v[:,2]<=np.minimum(7.5,np.minimum(v[:,0]/2,25.25-v[:,0]))+1e-9]
A=lambda x:2.25-2.10*x/25.25
sections={'Channel_Plane':cloud(X[:,None],Y[None,:],A(X)[:,None]),'Hy_Above_Plane':cloud(X[:,None],Y[None,:],A(X)[:,None]+.31),'X_13':cloud(13,Y[:,None],Z[None,:]),'Z_3p5':cloud(X[:,None],Y[None,:],3.5)}
for v in (70.,110.5,124.25,138.,170.,175.):sections['Y_'+('%g'%v).replace('.','p')]=cloud(X[:,None],v,Z[None,:])
rows=[['Channel_Plane','X_13','Y_70','Y_124p25','Y_175','Z_3p5'],['Channel_Plane','X_13','Y_70','Y_110p5','Y_124p25','Y_138','Y_170'],['Hy_Above_Plane','X_13','Y_70','Y_110p5','Y_124p25','Y_138','Y_170'],['Channel_Plane','X_13','Y_70','Y_110p5','Y_124p25','Y_138','Y_170']]
factors=[1.,1000/(4*4.2/np.pi),1000/(4*4.2/np.pi),1.]
def write(n,case,f,xyz,val):
 dest=a.out/n;dest.mkdir(exist_ok=True)
 df=pd.DataFrame(xyz,columns=['x','y','z']);df['value']=val;df.to_csv(dest/(case+'_'+f+'.csv'),index=False,float_format='%.15g')
axis=json.loads((Path(__file__).parent/'axis_geometry.json').read_text(encoding='utf8'))
# Historical grid of background current glyphs, same oblique plane as the current map.
lo=2.25/(.5+2.1/25.25);bgx=np.linspace(lo+.8,23-.8,20);bgy=np.linspace(62.5,177.5,36);xx,yy=np.meshgrid(bgx,bgy,indexing='ij');bg=np.c_[xx.ravel(),yy.ravel(),A(xx.ravel())]
def arrows(case):
 parts=[] if case=='Intact' else ([axis['single']] if case=='Single' else axis['branched'])
 path=np.vstack([np.linspace(b,e,max(2,int(np.linalg.norm(np.array(b)-e)/1.6)+1)) for b,e in parts]) if parts else np.empty((0,3))
 path=path[(path[:,0]>=lo)&(path[:,0]<=23)]
 return np.vstack([bg,path])
import mph
mph.option('session','client-server');cl=mph.start(cores=2,version='6.4')
info={'input_sha':{},'reuse':{},'arrows_bg':len(bg),'frequency':256,'tracer_mol_m3':300,'current_A_fundamental':4*4.2/np.pi}
try:
 for pat,idx,states,exp in [('Straight_Channel_256Hz.mph',[2,3],CASES[:2],'8bf2787682eb5bdbf55be1db65c0b4bb129ee5886f84fc6a259e325ba3b55931'),('Trifurcated_Seepage.mph',[1],CASES[2:],'751f7a9816779e549fefeb51da12e08117123ab795f23bd5864c0e6c4cd01a4c')]:
  f,=a.models.glob(pat);assert sha(f)==exp;model=cl.load(f);j=model.java
  def ev(expr,pts):
   batches=[]
   for k in range(0,len(pts),35000):
    node=j.result().numerical().create('tempExportFig3','Interp')
    try:
     node.set('data','dset1');node.set('expr',expr);node.set('ext',0.);node.setInterpolationCoordinates(pts[k:k+35000].T.tolist());batches.append(np.asarray(node.getReal(),dtype=float)[:,idx].copy())
    finally:j.result().numerical().remove('tempExportFig3')
   return np.concatenate(batches,axis=0)
  try:
   assert np.allclose(ev('freq',bg[:1]),256) and np.allclose(ev('slkx',bg[:1]),[.3,1] if len(idx)==2 else [1])
   for i,field in enumerate(FIELDS):
    for n in rows[i]:
     xyz=sections[n]
     if n=='Channel_Plane' and a.latest and (a.latest/n).is_dir():
      for c in states:
       src=a.latest/n/(c+'_'+field+'.csv');df=pd.read_csv(src,float_precision='round_trip');df=df.loc[df.x<=23.00000001]; assert np.allclose(df[['x','y','z']],xyz)
       # Retain original serialized precision and numbers; only crop extent.
       dest=a.out/n;dest.mkdir(exist_ok=True); target=dest/src.name
       with src.open('rb') as inp,target.open('wb') as out:
        out.write(next(inp))
        for ln in inp:
         if float(ln.split(b',',1)[0])<=23.00000001:out.write(ln)
       info['reuse'][src.name]=sha(src)
      continue
     if i<3:vv=ev(['ec.sigmaxx','mf.normJ','abs(mf.Hy)'][i],xyz)*factors[i]
     else:
      dy=np.array([0.,.025,0.]);ee='log10(abs(mf.Hz)/abs(mf.Hy))';vv=(ev(ee,xyz+dy)-ev(ee,xyz-dy))/.05
     for k,c in enumerate(states):write(n,c,field,xyz,vv[:,k])
    print(states,field,flush=True)
   for k,c in enumerate(states):
    pts=arrows(c)
    for dim in 'xyz':
     v=ev('real(mf.J'+dim+')',pts)[:,k]*factors[1]
     write('Current_Vectors',c,'J'+dim+'Real_1A_mA_m2',pts,v)
  finally:cl.remove(model)
  assert sha(f)==exp;info['input_sha'][f.name]=exp
finally:cl.clear()
(a.out.parent/'Export_checks.json').write_text(json.dumps(info,indent=2),encoding='utf8');print('EXPORT COMPLETE',flush=True)