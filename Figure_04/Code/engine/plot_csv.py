"""Four-column physical plotting nodes. A CSV is one quantity, one support, one state.
Line values are the original 1 m plot nodes, before shared display scaling and PCHIP.
Surface z is the evaluation altitude (nominal dam surface + 0.0001 m).
"""
from pathlib import Path
import numpy as np
import pandas as pd

NAMES = {
    **{f"H{c}_abs_mA_m":f"AbsH{c}_mA_per_m" for c in "xyz"},
    **{f"d_H{c}_abs_dY_mA_m2":f"dAbsH{c}_dY_mA_per_m2" for c in "xyz"},
    **{"log_"+old:"Log10"+new+"_unitless" for old,new in [("Tzx","Tzx"),("Tzy","Tzy"),("T_combined","Tc")]},
    **{"grad_log_"+old:"G"+new+"_per_m" for old,new in [("Tzx","zx"),("Tzy","zy"),("T_combined","c")]},
}
def location(folder,mode,support,state,key):
    geom={"single":"Straight","triple":"Trifurcated"}[mode]
    return Path(folder)/support/f"{geom}_256Hz_{support}_{state}_{NAMES[key]}.csv"
def read_group(folder,mode,support,state):
    base=None; frame=None
    for key in NAMES:
        path=location(folder,mode,support,state,key)
        with path.open(encoding='ascii') as f:
            if f.readline().rstrip()!="x,y,z,value":
                raise ValueError(f"Expected x,y,z,value: {path}")
            arr=np.loadtxt(f,delimiter=",",ndmin=2)
        if arr.shape[1]!=4 or not np.all(np.isfinite(arr[:,:3])):
            raise ValueError(f"Invalid XYZ or column count: {path}")
        if base is None:
            base=arr[:,:3].copy()
            frame=pd.DataFrame(base,columns=["X_m","Y_m","Z_m"])
        elif not np.array_equal(base,arr[:,:3]):
            raise ValueError(f"Coordinate mismatch: {path}")
        frame[key]=arr[:,3].copy()
    return frame
def data_files(folder,mode):
    for support in ["Surface"]+[f"L{i}" for i in range(1,6)]:
        for st in (["Leakage"] if support=="Surface" else ["NoLeak","Leakage"]):
            for k in NAMES:
                yield location(folder, mode, support, st, k)
