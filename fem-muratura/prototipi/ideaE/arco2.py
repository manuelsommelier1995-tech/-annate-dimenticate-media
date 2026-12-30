"""Secondo caso, senza ritarare: arco con imposta che si allarga. Conci: 160 mm nominali."""
from pan import *
def geo(nr,amp=0.):
    g=arco(ns=round(np.pi*1500/250*nr/4)*4, nr=nr); return g
def conci_arco(xgp,l=160.,nr=None):
    r=np.hypot(*xgp.T); th=np.arctan2(xgp[:,1],xgp[:,0]); a=nr or max(1,round(250/l)); b=round(np.pi*1625/l)
    i=np.minimum(((r-1500)/250*a).astype(int),a-1); j=np.clip((th/np.pi*b).astype(int),0,b-1); return np.unique(j*100+np.maximum(i,0),return_inverse=True)[1]
def corri2(tipo,nr,dl,lm=1.,cr=None):
    f=f'ris/arco_{tipo}_{nr}_{dl}_{lm}_{cr}.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    g=geo(nr); b=Modello(g,mat,'banda')
    M=Modello(g,mat,'conci',conci=conci_arco(b.xgp,nr=cr)) if tipo=='conci' else (b if tipo=='banda' else Modello(g,mat,tipo,**KG))
    try: M.run(lm,dl)
    except RuntimeError as e: print(f,e,M.its,M.lam); return None
    h=np.array(M.hist); x=np.arange(1,21)*lm/20; z=conci_arco(b.xgp,nr=2)
    m=M.mappa(0,cella=(z,z.max()+1)); m0=M.mappa(0,cella=(conci_arco(b.xgp,l=80,nr=3),conci_arco(b.xgp,l=80,nr=3).max()+1))
    o=dict(V=np.interp(x,h[:,0],h[:,1]),m={8:m,16:m0},t=M.time,its=M.its,gdl=M.n,tagli=M.tagli,sec=getattr(M,'sec',0)); pickle.dump(o,open(f,'wb')); return o
if __name__=='__main__':
    for t in ('banda','grad','conci'):
        R=corri2(t,16,.05); print(t,R and R['V'][[0,4,9,19]],flush=True)
        for nr in (4,8): conf(corri2(t,nr,.05),R,f'arco {t} {nr} vs 16')
        conf(R,R,'16')
        for d in (.025,.0125): conf(corri2(t,8,d),corri2(t,8,.05),f'arco {t} 8 passo {d} vs .05')
