import numpy as np, sys
from fem_muratura import *
def misure(n,dl):
    g=pannello(n); m=g[0]; a=Analisi(m,Materiale(),*g[1:],solutore='pardiso').run(1.4,dl); h=np.array(a.hist)
    U=np.where(m.gdl>=0,a.u[np.maximum(m.gdl,0)],a.lam*a.u_imp); eps=(m.B@U[m.edof][:,None,:,None])[...,0]; s=eps@Materiale().D
    s1=(s[...,0]+s[...,1])/2+np.hypot((s[...,0]-s[...,1])/2,s[...,2]); d=a.d.reshape(s1.shape); e=(d*np.maximum(s1,0)/1500).mean(1).reshape(n,n); H=1280/n
    i=np.arange(n); c=abs((i+.5)*H-640)*2**.5<200; anti=e[i,i]
    y=(i+.5)*H<400
    return a,h,dict(diag_cum=anti[c].sum()*H*2**.5,diag_max=anti[c].max()*H*2**.5,base_cum=e[y,0].sum()*H,base_max=e[y,0].max()*H,n01=int((anti*H*2**.5>.01).sum()))
if __name__=='__main__':
    for x in sys.argv[1:]:
        n,dl=x.split(','); a,h,z=misure(int(n),float(dl)); print(x,a.m.ndof,'V',np.round(np.interp(np.arange(.2,1.41,.2),h[:,0],h[:,1])/1e3,2),'its',a.its,'tagli',a.tagli,'t %.1f'%a.time,{k:float(round(v,3)) for k,v in z.items()},flush=True)
