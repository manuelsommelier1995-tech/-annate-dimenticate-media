import numpy as np, sys
from fessure import *
from fessure import Modello
k=dict(eval('dict('+sys.argv[1]+')')); lam=np.arange(.2,1.41,.2)
for a in sys.argv[2:]:
    n,p=map(int,a.split(','))
    try:
        M=corri('pannello',(n,n),1.4,p,**k); C=M.curva(); A=sorted(M.aperture(),key=lambda x:-x[1])
        print(a,'gdl',M.S.nd,'V',np.round(np.interp(lam,C[:,0],C[:,1])/1e3,2),M.st,'na',M.na,'t %.2f+%.2f'%M.t,'fess',len(A),'res',np.round(M.residuo(),2),'nonconv',sum(not h[2] for h in M.hist),'/',len(M.hist))
        print('   ',[((round(x[0]),round(x[1])),float(round(w,3)),round(L)) for x,w,L in A if w>.01],flush=True)
    except Exception as e: print(a,'ERR',repr(e)[:200],flush=True)
