import sys, pickle, os
from conci import *
mat=Materiale(nu=0.); KG=dict(A=.072,lun=40.)
def corri(tipo,n,dl,mesh='dritta',lm=1.4,**kw):
    os.makedirs('ris',exist_ok=True)
    f=f'ris/{tipo}_{n}_{dl}_{mesh}_{lm}{"".join(f"_{k}{v}" for k,v in kw.items())}.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    g=(pannello if mesh=='dritta' else storta)(n)
    if tipo=='conci': M=Modello(g,mat,'conci',conci=conci_pan(Modello(g,mat,'banda').xgp,**kw), lc=kw.get('l',160.))
    else: M=Modello(g,mat,tipo,**(KG if tipo=='grad' else {}))
    try: M.run(lm,dl)
    except RuntimeError as e: print(f,e); return None
    h=np.array(M.hist); x=np.arange(1,29)*.05; x=x[x<=lm+1e-9]
    o=dict(V=np.interp(x,h[:,0],h[:,1]),m={g:M.mappa(g) for g in (8,16)},t=M.time,its=M.its,gdl=M.n,tagli=M.tagli,sec=getattr(M,'sec',0),nome=f)
    pickle.dump(o,open(f,'wb')); return o
def conf(a,b,et=''):
    if a is None or b is None: print(et,'manca'); return
    print(f"{et:34s} V max {abs(a['V']/b['V']-1).max():6.2%} fin {a['V'][-1]/b['V'][-1]-1:+6.2%} | danno {L1(a['m'][16][0],b['m'][16][0]):4.0%} (8x8 {L1(a['m'][8][0],b['m'][8][0]):4.0%}) | apertura {L1(a['m'][16][1],b['m'][16][1]):4.0%} (8x8 {L1(a['m'][8][1],b['m'][8][1]):4.0%}) | t {a['t']:.1f}s its {a['its']} gdl {a['gdl']} tagli {a['tagli']} sec {a['sec']}",flush=True)
if __name__=='__main__':
    for t in sys.argv[1:]:
        R=corri(t,64,.05)
        if R is None: R=corri(t,32,.05); print('rif 32')
        print(t,'V fin',R['V'][-1]/1e3)
        conf(R,R,f'{t} rif')
        for n in (8,16,32): conf(corri(t,n,.05),R,f'{t} n={n} vs 64')
        for n in (32,64): conf(corri(t,n,.05,'storta'),R,f'{t} {n} storta vs 64')
        for d in (.1,.025,.0125): conf(corri(t,32,d),corri(t,32,.05),f'{t} 32 passo {d} vs .05')
