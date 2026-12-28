import sys,numpy as np
from fessure import *
from salto import mio
def pr(t,caso,n,lam,p,**k):
    try: M=corri(caso,n,lam,p,**k)
    except Exception as e: print(t,n,p,k,'ERR',repr(e)[:120],flush=True); return
    C=M.curva(); x=np.linspace(0,lam,5)[1:]; print(t,n,p,k,'gdl',M.S.nd,'na',M.na,'it',M.st['newton'],'ev',M.st['eventi'],'t %.1f'%sum(M.t),'V',np.round(np.interp(x,C[:,0],C[:,1])/1e3,2),'res',np.round(M.residuo(),1),'nonconv',sum(not h[2] for h in M.hist))
    if caso=='pannello': print('   ',mio(M),flush=True)
    else:
        from t2 import zone
        A=M.aperture(); print('    max %.3f a %.1f'%max((w,np.degrees(np.arctan2(x[1],x[0]))) for x,w,L in A),{k:float(round(v,3)) for k,v in sorted(zone(A).items()) if v>.02},flush=True)
P=lambda *a,**k:pr('PAN','pannello',*a,**k)
A=lambda *a,**k:pr('ARC','arco',*a,**k)
exec(sys.argv[1])
