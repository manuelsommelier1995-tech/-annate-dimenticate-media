import numpy as np
from biblio import *
rm=lambda x:np.sqrt(np.nanmean(np.square(x)))
for f in('facciata_zone_0.5','facciata_campo_0.5','sezione_zone_0.5','sezione_campo_0.5','sezione_zone_0.25','sezione_campo_0.25'):
    d=np.load(f'dati_{f}.npz');v,a,G,TE=d['v'],d['a'],d['G'],d['TE'];N=len(v);q=np.quantile(v,.05)
    med=np.tile(MED,int(d['nz']));z=fine(globals()[f.split('_')[0]],float(f.split('_')[2]))
    if 'campo' in f:
        z=np.where(z>=0,0,-1);   # materiale mediano uniforme: serve gradiente per pixel
        z0=fine(globals()[f.split('_')[0]],.5);iy,ix=np.nonzero(z0>=0);zz=-np.ones(z0.shape,int);zz[iy,ix]=np.arange(len(iy));k=round(.5/float(f.split('_')[2]));z=np.kron(zz,np.ones((k,k),int))
    l0,c=Fela(z,float(f.split('_')[2]),'UB').solve(med);t=c[0]+TE@c[1]
    U=a[None]+TE@G.T;r=np.random.default_rng(0);R={6:[[],[],[]],20:[[],[],[]]}
    for n in R:
        for _ in range(300):
            I=r.choice(N,n,replace=False);J=np.setdiff1d(np.arange(N),I);y=v[I]
            W=U[np.ix_(I,I)].copy();np.fill_diagonal(W,np.inf);loo=y/W.min(1);u=U[np.ix_(J,I)].min(1)
            R[n][0].append(np.quantile(np.outer(u,loo),.05)/q-1)
            R[n][1].append((y.mean()-1.645*y.std(ddof=1))/q-1)
            I2=I[1:];R[n][2].append(np.quantile(np.outer(t[J],y[1:]/t[I2]),.05)/q-1)
    print(f,'lam: min %.3f q5 %.3f med %.3f'%(v.min(),q,np.median(v)),' | '.join('n=%d LOO %.3f MCnorm %.3f Taylor+corr %.3f'%((n,)+tuple(rm(x) for x in R[n])) for n in R),flush=True)
print('trazione fragile: ft mediano x1, x0.2, x0.05 (lam LB,UB, mesh .5/.25)')
for g in(facciata,sezione):
    for h in ((.5,) if g is facciata else (.25,)):
        z=fine(g,h);L=Fela(z,h,'LB');V=Fela(z,h,'UB')
        for s in(1,.2,.05):
            o=[]
            for F in(L,V):
                try:o.append(round(F.solve(np.tile(MED*[s,1,1],z.max()+1))[0],3))
                except RuntimeError as e:o.append(str(e))
            print(g.__name__,s,o,flush=True)
