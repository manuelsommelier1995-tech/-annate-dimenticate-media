import numpy as np,sys
MED=np.array([60.,2500.,80.]);SIG=np.sqrt(np.log(1+np.array([.5,.3,.5])**2))
for f in sys.argv[1:]:
    d=np.load(f);v,a,G,TE=d['v'],d['a'],d['G'],d['TE'];nz=int(d['nz']);N=len(v)
    U=a[None]+TE@G.T   # U[i,j]: taglio j sul campione i
    U=np.maximum(U,1e-3);X=np.log(TE/np.tile(MED,nz))/np.tile(SIG,nz);r=np.random.default_rng(0)
    D2=((X[:,None]-X[None])**2).mean(2) if nz<50 else (lambda S:S[:,None]+S[None]-2*X@X.T/X.shape[1])((X**2).mean(1))
    print(f,'N',N)
    for n in(4,6,10,20,40):
        R={k:[] for k in('MCq','MCln','bibgrezza','bibLOO','krig')};E={'bib':[],'krig':[]}
        for _ in range(300):
            I=r.choice(N,n,replace=False);J=np.setdiff1d(np.arange(N),I);vt=v[J];q=np.quantile(v,.05)
            y=np.log(np.maximum(v[I],1e-3))
            R['MCq'].append(np.quantile(v[I],.05)/q-1);R['MCln'].append(np.exp(y.mean()-1.645*y.std(ddof=1))/q-1)
            u=U[np.ix_(J,I)].min(1);W=U[np.ix_(I,I)].copy();np.fill_diagonal(W,np.inf);loo=v[I]/W.min(1)
            R['bibgrezza'].append(np.quantile(u,.05)/q-1)
            R['bibLOO'].append(np.quantile(np.outer(u,loo),.05)/q-1);E['bib'].append(np.abs(u*np.median(loo)/vt-1).mean())
            # kriging log con media costante+GP rbf + termine lineare
            K=lambda A,B:(np.exp(-D2[np.ix_(A,B)]/2)+ (X[A]@X[B].T)/X.shape[1])*1.
            m=y.mean();k=m+K(J,I)@np.linalg.solve(K(I,I)+3e-2*np.eye(n),y-m);k=np.exp(k)
            R['krig'].append(np.quantile(k,.05)/q-1);E['krig'].append(np.abs(k/vt-1).mean())
        rm=lambda x:np.sqrt(np.mean(np.square(x)))
        print(' n=%2d  frattile 5%% errore rms: '%n+' '.join('%s %.3f'%(k,rm(R[k])) for k in R)+' | errore medio per campione bib %.3f krig %.3f'%(np.mean(E['bib']),np.mean(E['krig'])))
