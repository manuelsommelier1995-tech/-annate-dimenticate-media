"""Posa casuale: corsi e giunti sfalsati a caso (multipli di 40 mm); conci di bordo da l/2 a 3l/2."""
from pan import *
def posa(xgp,seme,l=160.,L=1280.):
    q=np.random.default_rng(seme); tagli=lambda: (lambda c: c[(c>=l/2)&(c<=L-l/2)])(40*q.integers(0,round(l/40))+l*np.arange(0,round(L/l)+1))
    j=np.searchsorted(tagli(),xgp[:,1]); i=np.zeros(len(xgp),int)
    for k in range(j.max()+1): i[j==k]=np.searchsorted(tagli(),xgp[j==k,0])
    return np.unique(j*1000+i,return_inverse=True)[1]
def campione(n,seme,mesh='dritta',tipo='conci',var=0.,dl=.05):
    f=f'ris/posa_{tipo}_{n}_{seme}_{mesh}_{var}_{dl}.pkl'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    g=(pannello if mesh=='dritta' else storta)(n); b=Modello(g,mat,'banda')
    if tipo=='conci':
        c=posa(b.xgp,seme) if seme>=0 and var==0 else conci_pan(b.xgp); nc=c.max()+1
        M=Modello(g,mat,'conci',conci=c,ft_c=mat.ft*(1+var*np.random.default_rng(max(seme,0)).standard_normal(nc)))
    else:
        M=b if tipo=='banda' else Modello(g,mat,tipo,**KG)
        z=conci_pan(M.xgp); M.ft=(mat.ft*(1+var*np.random.default_rng(max(seme,0)).standard_normal(64)))[z]; M.r=M.ft.copy()
    M.run(1.4,dl); h=np.array(M.hist); x=np.arange(1,29)*.05
    o=dict(V=np.interp(x,h[:,0],h[:,1]),m={g:M.mappa(g) for g in (8,16)},t=M.time,its=M.its,gdl=M.n,tagli=M.tagli,sec=getattr(M,'sec',0))
    pickle.dump(o,open(f,'wb')); return o
def media(S): return dict(S[0],V=np.mean([s['V'] for s in S],0),m={g:tuple(np.mean([s['m'][g][k] for s in S],0) for k in (0,1)) for g in (8,16)},t=sum(s['t'] for s in S))
if __name__=='__main__':
    N=12
    # perturbazione 1% di ft per concio: quanto e' unica la soluzione?
    for t in ('conci','grad','banda'):
        S=[campione(32,s,tipo=t,var=.01) for s in range(5)]
        m0=campione(32,-1,tipo=t); print(t,'perturb 1%: danno L1',[f"{L1(s['m'][16][0],m0['m'][16][0]):.0%}" for s in S],'apertura',[f"{L1(s['m'][16][1],m0['m'][16][1]):.0%}" for s in S],'V fin',[f"{s['V'][-1]/m0['V'][-1]-1:+.1%}" for s in S],flush=True)
    A=[campione(32,s) for s in range(N)]
    V=np.array([s['V'][-1] for s in A])/1e3; print('pose: V fin',V.round(1),'media',V.mean().round(2),'cv',f'{V.std()/V.mean():.1%}')
    MA=media(A); print('posa singola vs media: danno',f"{np.mean([L1(s['m'][16][0],MA['m'][16][0]) for s in A]):.0%} apertura {np.mean([L1(s['m'][16][1],MA['m'][16][1]) for s in A]):.0%}, tempo tot {MA['t']:.0f}s",flush=True)
    B=[campione(64,s) for s in range(N)]
    print('stessa posa, 32 vs 64: danno',f"{np.mean([L1(a['m'][16][0],b['m'][16][0]) for a,b in zip(A,B)]):.0%} apertura {np.mean([L1(a['m'][16][1],b['m'][16][1]) for a,b in zip(A,B)]):.0%}")
    conf(MA,media(B),'media pose 32 vs 64')
    conf(media(A[:6]),media(A[6:]),'6 pose vs altre 6')
    C=[campione(32,s,'storta') for s in range(N)]; conf(media(C),media(B),'media pose 32 storta vs 64')
