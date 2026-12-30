import numpy as np
from fessure import *
import sys
for n,p in (((32,2),20),((48,3),20),((64,4),20),((64,4),40),((96,6),20),((128,8),20)):
    try:
        M=corri('arco',n,1.0,p); C=M.curva(); A=sorted(M.aperture(),key=lambda x:-x[1])
        print(n,p,'V',np.round(np.interp([0,.25,.5,.75,1],C[:,0],C[:,1])/1e3,3),M.st,'na',M.na,'t %.2f+%.2f'%M.t,'fess',len(A),'res',np.round(M.residuo(),2),'nonconv',sum(not h[2] for h in M.hist))
        ang=[(round(np.degrees(np.arctan2(x[1],x[0]))),round(w,3),round(L)) for x,w,L in A if w>.02]; print('   ',sorted(ang),'somma w %.3f'%sum(a[1] for a in A),flush=True)
    except Exception as e: print(n,p,'ERR',repr(e)[:200],flush=True)
