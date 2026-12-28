"""verita' UB (stessa mesh) su campioni di prova NUOVI + confronto a pari numero di soluzioni"""
from biblio import *
caso=sys.argv[1];h=float(sys.argv[2]);NT=int(sys.argv[3]);T=time.time()
g=dict(facciata=facciata,sezione=sezione)[caso];z=fine(g,h);nz=z.max()+1;med=np.tile(MED,nz)
ub=Fela(z,h,'UB');TE=campioni(nz,NT,99);v=[];it=[]
for th in TE:
    try: v.append(ub.solve(th)[0])
    except RuntimeError as e: v.append(np.nan)
    it.append(ub.it)
v=np.array(v);ts=ub.t/len(v);print(caso,h,'var',ub.nv,'verita',len(v),'nan',np.isnan(v).sum(),'s/sol %.2f it %.0f'%(ts,np.mean(it)),'t',round(time.time()-T))
ok=~np.isnan(v)
np.savez(f'ver_{caso}_{h}.npz',TE=TE,v=v)
B=Bib();TH=campioni(nz,2000,1);new=med;pu=0
for n in range(1,21):
    B.cut.append(ub.solve(new)[1])
    if n in(1,3,5,10,20):
        u=B.sopra(TE);e=(u-v)[ok]/v[ok]
        print('tagli',n,'errore med %.3f max %.3f min %.4f | frattile5%% %.4f vero %.4f'%(e.mean(),e.max(),e.min(),np.quantile(u[ok],.05),np.quantile(v[ok],.05)),flush=True)
    # criterio senza limite inferiore: campione con piu' disaccordo fra tagli/distanza: qui il piu' lontano nel gradiente (max-min log)
    P=np.log(TH/med)/np.tile(SIG,nz); vis=[np.log(new/med)/np.tile(SIG,nz)] if n==1 else vis+[np.log(new/med)/np.tile(SIG,nz)]
    w=np.max([B.cut[k][1] for k in range(len(B.cut))],0)*med; w=w/w.max()
    D=np.min([(((P-p)*w)**2).sum(1) for p in vis],0); U=B.sopra(TH);D[U>np.quantile(U,.5)]=0
    new=TH[np.argmax(D)]
pickle.dump(B.cut,open(f'tagli_{caso}_{h}.pkl','wb'))
# concorrenti a pari soluzioni: MC diretto e superficie di risposta lineare/kriging (con campioni casuali)
r=np.random.default_rng(3);w0=np.nonzero(ok)[0];q0=np.quantile(v[ok],.05)
from scipy.stats import norm
Xn=np.log(TE/med)/np.tile(SIG,nz)
def krig(I,J,ell=6.):
    m=v[I].mean();K=lambda A,Bb:np.exp(-((A[:,None]-Bb[None])**2).sum(2)/2/ell**2)
    # tendenza lineare ridge + GP
    Z=np.hstack([np.ones((len(I),1)),Xn[I]]);Zj=np.hstack([np.ones((len(J),1)),Xn[J]]);R=np.eye(Z.shape[1])*.3;R[0,0]=1e-9
    be=np.linalg.solve(Z.T@Z+R,Z.T@v[I]);res=v[I]-Z@be
    return Zj@be+K(Xn[J],Xn[I])@np.linalg.solve(K(Xn[I],Xn[I])+1e-3*np.eye(len(I)),res)
for n in(5,10,20,40):
    a=[];b=[];c=[]
    for _ in range(200):
        I=r.choice(w0,n,replace=False);J=np.setdiff1d(w0,I);y=np.log(v[I]);a.append(np.exp(y.mean()-1.645*y.std(ddof=1))/q0-1)
        k=krig(I,J);b.append(np.abs(k/v[J]-1).mean());c.append(np.quantile(k,.05)/np.quantile(v[J],.05)-1)
    print('n',n,'MC diretto lognorm: err rms frattile %.3f | krig: err med %.3f, frattile rms %.3f'%(np.sqrt(np.mean(np.square(a))),np.mean(b),np.sqrt(np.mean(np.square(c)))))
