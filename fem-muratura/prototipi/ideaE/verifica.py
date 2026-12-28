import numpy as np, sys
from conci import *
from fem_muratura import Analisi
mat = Materiale(nu=0.)
# 1. banda = codice originale
a = Analisi(pannello(16)[0], mat, *pannello(16)[1:], solutore='pardiso').run(1.4,.05)
b = Modello(pannello(16), mat, 'banda').run(1.4,.05)
print('banda vs originale', abs(np.array(a.hist)[1:,1]/np.array(b.hist)[1:,1]-1).max())
# 2. tangente numerica
rng = np.random.default_rng(0)
for t,kw,gu in (('grad',dict(lun=60.,A=.1),''),('conci',{},'media'),('conci',{},'quad')):
    g = storta(16)
    if t=='conci': kw = dict(conci=conci_pan(Modello(g,mat,'banda').xgp), guida=gu)
    M = Modello(g, mat, t, **kw).run(1.,.05)
    sb = M.sb*1.01 if t=='grad' else np.zeros(0); u = M.u*1.03
    R,R2,r,d,F,K = M.valuta(u,sb,1.02); K=K()
    du, ds = rng.standard_normal(M.nu)*1e-3, rng.standard_normal(len(sb))*1e-3
    h=1e-4; f=lambda q: np.concatenate(M.valuta(u+q*du, sb+q*ds if len(sb) else sb,1.02)[:2])
    num=(f(h)-f(-h))/2/h
    if t=='conci':
        Kc=K.tocsr(); Kuu=Kc[:M.nu,:M.nu]-Kc[:M.nu,M.nu:]@Kc[M.nu:,:M.nu]; ex=-Kuu@du
    else: ex=-K@np.concatenate([du,ds])
    print(t,gu,'tangente err',np.linalg.norm(num-ex)/np.linalg.norm(num), 'its',M.its,'tagli',M.tagli)
