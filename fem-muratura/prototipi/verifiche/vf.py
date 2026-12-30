"""Verifica idea F: campioni nuovi (seme diverso) e riferimenti piu' forti: fit lognormale, superficie di risposta ridge."""
import sys; sys.path.insert(0,'../ideaF')
from biblio import *
rm=lambda x:np.sqrt(np.mean(np.square(x)))
def prova(nome,TE,v,U,t):
    N=len(v);q=np.quantile(v,.05);r=np.random.default_rng(5);lt=np.log(TE);lt=(lt-lt.mean(0))/lt.std(0)
    z3=np.stack([lt[:,k::3].mean(1) for k in range(3)],1)
    out={}
    for n in (6,20):
        R=[[] for _ in range(6)]
        for _ in range(300):
            I=r.choice(N,n,replace=False);J=np.setdiff1d(np.arange(N),I);y=v[I]
            W=U[np.ix_(I,I)].copy();np.fill_diagonal(W,np.inf);loo=y/W.min(1);u=U[np.ix_(J,I)].min(1)
            R[0].append(np.quantile(np.outer(u,loo),.05)/q-1)
            R[1].append(np.quantile(u,.05)/q-1)                       # biblioteca senza correzione
            R[2].append((y.mean()-1.645*y.std(ddof=1))/q-1)
            R[3].append(np.exp(np.log(y).mean()-1.645*np.log(y).std(ddof=1))/q-1)
            A=np.c_[np.ones(n),z3[I]];ly=np.log(y);P=np.diag([0,.3,.3,.3]);c=np.linalg.solve(A.T@A+P,A.T@ly)
            H=np.diag(A@np.linalg.solve(A.T@A+P,A.T));e=(ly-A@c)/(1-H)
            R[4].append(np.quantile(np.exp(np.add.outer(np.c_[np.ones(len(J)),z3[J]]@c,e)),.05)/q-1)
            I2=I[1:];R[5].append(np.quantile(np.outer(t[J],v[I2]/t[I2]),.05)/q-1)
        out[n]=[round(100*rm(x),1) for x in R]
    print(nome,'N',N,'q5 %.3f'%q,'| rms % [F, F senza corr., MC norm, MC logn, ridge su 3 medie, 1 mecc. mediano+corr]',out,flush=True)
if sys.argv[1]=='nuovi':
    g=dict(facciata=facciata,sezione=sezione)[sys.argv[2]];z=fine(g,.5);nz=z.max()+1;F=Fela(z,.5,'UB');TE=campioni(nz,300,int(sys.argv[3]));K=[];v=[];a=[];G=[]
    for i,th in enumerate(TE):
        try:l,c=F.solve(th)
        except RuntimeError:continue
        K.append(i);v.append(l);a.append(c[0]);G.append(c[1])
    TE=TE[K];c=F.solve(np.tile(MED,nz))[1];print(sys.argv[2],'s/analisi %.2f'%(F.t/F.ns),'falliti',300-len(v))
    prova(sys.argv[2]+' zone seme nuovo',TE,np.array(v),np.array(a)[None]+TE@np.array(G).T,c[0]+TE@c[1])
else:
    d=np.load('../ideaF/dati_%s.npz'%sys.argv[2]);TE=d['TE'];caso,_,h=sys.argv[2].split('_');h=float(h)
    z0=fine(globals()[caso],.5);iy,ix=np.nonzero(z0>=0);zz=-np.ones(z0.shape,int);zz[iy,ix]=np.arange(len(iy));k=round(.5/h)
    c=Fela(np.kron(zz,np.ones((k,k),int)),h,'UB').solve(np.tile(MED,int(d['nz'])))[1]
    prova(sys.argv[2],TE,d['v'],d['a'][None]+TE@d['G'].T,c[0]+TE@c[1])
