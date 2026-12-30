"""N analisi limite UB su campioni casuali; salva lam e tagli. modo: zone | campo (resistenza diversa in ogni pixel, lungh. corr. 2 m)"""
from biblio import *
caso,modo,h,N=sys.argv[1],sys.argv[2],float(sys.argv[3]),int(sys.argv[4])
g=dict(facciata=facciata,sezione=sezione)[caso];z=fine(g,h)
if modo=='zone':
    nz=z.max()+1;TE=campioni(nz,N,99)
else:
    z0=fine(g,.5);iy,ix=np.nonzero(z0>=0);nz=len(iy);zz=-np.ones(z0.shape,int);zz[iy,ix]=np.arange(nz);k=round(.5/h);z=np.kron(zz,np.ones((k,k),int))
    P=np.c_[ix,iy]*.5;C=np.exp(-np.sqrt(((P[:,None]-P[None])**2).sum(2))/2.);Lc=np.linalg.cholesky(C+1e-9*np.eye(nz))
    r=np.random.default_rng(99);G=np.stack([Lc@r.standard_normal((nz,3)) for _ in range(N)])
    TE=(MED*np.exp(SIG*(np.sqrt(.5)*r.standard_normal((N,1,3))+np.sqrt(.5)*G))).reshape(N,-1)
ub=Fela(z,h,'UB');v=[];a=[];G=[];K=[];t0=time.time();it=0
for i,th in enumerate(TE):
    if time.time()-t0>160: break
    try: l,c=ub.solve(th)
    except RuntimeError: continue
    v.append(l);a.append(c[0]);G.append(c[1]);K.append(i);it+=ub.it
np.savez(f'dati_{caso}_{modo}_{h}.npz',TE=TE[K],v=v,a=a,G=np.array(G),nz=nz)
print(caso,modo,h,'param',3*nz,'var',ub.nv,'ok',len(v),'su',i+1,'s/sol %.2f it %.0f'%(ub.t/ub.ns,it/len(v)),'cov lam %.3f'%(np.std(v)/np.mean(v)),flush=True)
