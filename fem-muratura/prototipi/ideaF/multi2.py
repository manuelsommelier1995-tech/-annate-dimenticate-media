import numpy as np
for m in('zone','campo'):
    d=np.load(f'dati_sezione_{m}_0.5.npz');f=np.load(f'dati_sezione_{m}_0.25.npz')
    n=min(len(f['v']),200);TE=f['TE'][:n];v=f['v'][:n];U=d['a'][None]+TE@d['G'].T;r=np.random.default_rng(0);q=np.quantile(v,.05);A=[];Bm=[];Er=[]
    for _ in range(300):
        J=np.setdiff1d(np.arange(n),I:=r.choice(n,6,replace=False));C=r.choice(np.arange(200,U.shape[1]),20,replace=False);u=U[:,C].min(1)
        R=v[I]/u[I];A.append(np.quantile(np.outer(u[J],R),.05)/q-1);y=np.log(v[I]);Bm.append(np.exp(y.mean()-1.645*y.std(ddof=1))/q-1);Er.append(np.abs(u[J]*np.median(R)/v[J]-1).mean())
    rm=lambda x:np.sqrt(np.mean(np.square(x)));print(m,'fine n',n,'errore rms frattile: 20 grosse+6 fini %.3f | 6 fini MC %.3f | err medio campione %.3f'%(rm(A),rm(Bm),np.mean(Er)))
