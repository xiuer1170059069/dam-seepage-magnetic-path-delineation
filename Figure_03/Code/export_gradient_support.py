"""Export true along-Y lines through existing section coordinates, using saved FE solutions only.
No solve, model save, resampling of old slices, phase assumptions or field replacement.
Inputs in ../Data are only used for requested section positions.
Example: python export_gradient_support.py --models ../../Models --raw ../Data --out NEW_DIRECTORY
"""
from pathlib import Path
import argparse,hashlib,json
import numpy as np,pandas as pd,mph
p=argparse.ArgumentParser();p.add_argument('--models',type=Path,required=True);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
out=args.out;out.mkdir(exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8<<20),b''): h.update(b)
 return h.hexdigest()
def getlines(name,f):
 frame=pd.read_csv(f,float_precision='round_trip')
 p=frame[['x','y','z']].to_numpy()
 yz=np.unique(np.round(p[:,[0,2]],10),axis=0)
 # Take x,z from the exact source, not the rounded keys used only for grouping.
 _, ix=np.unique(np.round(p[:,[0,2]],10),axis=0,return_index=True)
 xz=p[ix][:,[0,2]]
 if name.startswith('Y_'):y=np.unique(p[:,1])[0]+np.arange(-24,25)*.1
 else:y=np.unique(np.round(np.r_[np.arange(57.5,182.501,.125),np.unique(p[:,1])],8))
 return xz,y
files={}
for field in ['Gzy_per_m','HyMagnitude_1A_mA_m']:
 for f in args.raw.glob('*/Intact_'+field+'.csv'):files[f.parent.name]=f
planes=[(n,*getlines(n,f)) for n,f in sorted(files.items())]
print('planes',[(n,len(xz),len(y)) for n,xz,y in planes],flush=True)
mph.option('session','client-server');cl=mph.start(cores=2,version='6.4')
models=[('Straight_Channel_256Hz.mph',[2,3],['Intact','Single'],'8bf2787682eb5bdbf55be1db65c0b4bb129ee5886f84fc6a259e325ba3b55931'),('Trifurcated_Seepage.mph',[1],['Branched'],'751f7a9816779e549fefeb51da12e08117123ab795f23bd5864c0e6c4cd01a4c')]
meta={'dataset':'dset1','Hz':256,'expr':['abs(mf.Hy)','abs(mf.Hz)','dom'],'models':{}}
try:
 for pat,idx,states,expected in models:
  mp,=args.models.glob(pat);assert sha(mp)==expected
  mod=cl.load(mp);j=mod.java
  def ev(expr,pts):
   node=j.result().numerical().create('nGradAudit','Interp')
   try:
    node.set('data','dset1');node.set('expr',expr);node.set('ext',0.);node.setInterpolationCoordinates(pts.T.tolist())
    if isinstance(expr,str):return np.asarray(node.getReal())[:,idx]
    arr=np.asarray(node.getData())
    assert arr.ndim==3 and arr.shape[0]==len(expr) and arr.shape[-1]==len(pts),arr.shape
    return arr[:,idx,:].copy()
   finally:j.result().numerical().remove('nGradAudit')
  try:
   chk=np.array([[10.,124.25,1.5],[7.,128.,1.3]])
   assert np.allclose(ev('freq',chk),256) and np.allclose(ev('slkx',chk),[.3,1.] if len(idx)==2 else [1])
   expr=meta['expr'];test=ev(expr,chk)
   for q,s in enumerate(expr):np.testing.assert_allclose(test[q].T,ev(s,chk))
   print('native check',test.tolist(),flush=True)
   for name,xz,y in planes:
    m,n=len(xz),len(y);u=np.empty((3,len(idx),m,n),dtype=np.float64);nline=max(1,45000//n)
    for k in range(0,m,nline):
     v=xz[k:k+nline];pts=np.empty((len(v),n,3));pts[:,:,0]=v[:,0,None];pts[:,:,1]=y[None,:];pts[:,:,2]=v[:,1,None];u[:,:,k:k+len(v),:]=ev(expr,pts.reshape(-1,3)).reshape(3,len(idx),len(v),n)
    for k,state in enumerate(states):np.savez_compressed(out/(state+'_'+name+'.npz'),xz=xz,y=y,hy=u[0,k],hz=u[1,k],dom=u[2,k])
    print(pat,name,m*n,flush=True)
  finally:cl.remove(mod)
  assert sha(mp)==expected;meta['models'][mp.name]=expected
finally:cl.clear()
(out/'support_metadata.json').write_text(json.dumps(meta,indent=2),encoding='utf8')
print('DONE',flush=True)
