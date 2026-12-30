import numpy as np, sys
from fessure import *
def zone(A):  # apertura cumulata per zona (intradosso/estradosso x settori di 30 gradi)
    z={}
    for x,w,L in A:
        th=np.degrees(np.arctan2(x[1],x[0])); r='i' if np.hypot(*x)<1625 else 'e'; k=(r,int(np.clip(round(th/30),0,6))*30); z[k]=z.get(k,0)+w
    return z
if __name__=='__main__':
    dist=float(sys.argv[1])
    for a in sys.argv[2:]:
        ns,nr,p=map(int,a.split(','))
        try:
            M=corri('arco',(ns,nr),1.0,p,dist=dist); C=M.curva(); A=M.aperture()
            print(a,'V',np.round(np.interp([0,.25,.5,.75,1],C[:,0],C[:,1])/1e3,3),M.st,'na',M.na,'t %.2f+%.2f'%M.t,'fess',len(A),'res',np.round(M.residuo(),2),'nonconv',sum(not h[2] for h in M.hist))
            print('   ',[(float(round(np.degrees(np.arctan2(x[1],x[0])),1)),float(round(w,3)),round(L)) for x,w,L in sorted(A,key=lambda x:x[0][0]) if w>.02]); print('    zone',{k:float(round(v,3)) for k,v in sorted(zone(A).items()) if v>.02},flush=True)
        except Exception as e: print(a,'ERR',repr(e)[:200],flush=True)
