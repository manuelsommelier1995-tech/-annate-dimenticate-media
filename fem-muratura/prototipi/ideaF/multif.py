"""biblioteca da mesh grossa .5 (n tagli) corretta con m analisi fini (h fine, UB e LB) su campioni casuali"""
from biblio import *
caso,modo,kind,h,m=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),int(sys.argv[5])
d=np.load(f'dati_{caso}_{modo}_0.5.npz');z=fine(globals()[caso],h)
if modo=='campo':
    z0=fine(globals()[caso],.5);iy,ix=np.nonzero(z0>=0);zz=-np.ones(z0.shape,int);zz[iy,ix]=np.arange(len(iy));k=round(.5/h);z=np.kron(zz,np.ones((k,k),int))
f=Fela(z,h,kind);v=[];t0=time.time()
for th in d['TE'][:m]:
    if time.time()-t0>150: break
    try: v.append(f.solve(th)[0])
    except RuntimeError: v.append(0.)
v=np.array(v);n=len(v);U=d['a'][None,50:70]+d['TE']@d['G'][50:70].T;u=U.min(1);R=v/u[:n]
print(caso,modo,kind,h,'n',n,'s/sol %.1f'%(f.t/f.ns),'rapporto fine/bib grossa: media %.3f cv %.3f | cv lam %.3f'%(R.mean(),R.std()/R.mean(),v.std()/v.mean()),flush=True)
np.save(f'mf_{caso}_{modo}_{kind}_{h}.npy',v)
