"""Difetto noto: con nu>0 una fessura che si apre cancella la compressione parallela."""
from fem_muratura import *
# compressione verticale fissata (eps_y = -0.001), si apre una fessura in x (eps_x crescente), lch 10 mm
for nu in (.2,0.):
    m=Materiale(nu=nu); A=np.full(1,m.ammorbidimento(10.)); r=np.full(1,m.ft); o=[]
    for w in np.linspace(0,.1,2001):           # apertura circa w mm
        s,r,d,_=m.risposta(np.array([[w/10+.001*nu,-.001,0]]),r,A)
        if abs(w*200%5)<1e-6 or w in(0,): o.append((round(float(w),3),round(float(s[0,1]),2)))
    print('nu',nu,'(apertura mm, sigma_y):',o)
g=pannello(32)
for nu in (.2,0.):
    a=Analisi(g[0],Materiale(nu=nu),*g[1:],solutore='pardiso').run(5,.05); h=np.array(a.hist)
    print('pannello 32 nu',nu,[(l,round(h[np.argmin(abs(h[:,0]-l)),1]/1e3,1)) for l in (1.4,3,5)])
