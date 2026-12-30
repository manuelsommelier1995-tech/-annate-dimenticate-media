"""Riferimento noto: ribaltamento rigido non resistente a trazione, V = p L t (L/H) = 160 kN (limite superiore)."""
from pan import *
for t in ('conci','grad','banda'):
    for n in (16,32):
        g=pannello(n); b=Modello(g,mat,'banda')
        M=Modello(g,mat,'conci',conci=conci_pan(b.xgp)) if t=='conci' else (b if t=='banda' else Modello(g,mat,t,**KG))
        try: M.run(20,.1); e=''
        except RuntimeError as x: e=str(x)
        h=np.array(M.hist); print(t,n,e,'V kN a 1.4,3,5,10,20 mm:',[round(float(np.interp(x,h[:,0],h[:,1]))/1e3,1) for x in (1.4,3,5,10,20) if x<=M.lam+1e-6],f't its {M.its} sec {getattr(M,"sec",0)}',flush=True)
