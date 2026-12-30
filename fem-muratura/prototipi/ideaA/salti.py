"""SALTI: percorso completo su mesh rada, pochi stati di equilibrio su mesh media/fitta
raggiunti saltando col predittore u_f(k-1)+P[u_c(k)-u_c(k-1)], curva = V_c * rapporto interpolato."""
import os
for v in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[v]='1'
import time, numpy as np, scipy.sparse as sp
from scipy.interpolate import PchipInterpolator
from fem_muratura import *

GEO={'pannello':(1.4,.025),'pilastro':(.9,.05),'arco':(1.,.05)}
def crea(geo,n):
    g=pannello(n) if geo=='pannello' else pilastro(n) if geo=='pilastro' else arco(16*n,n)
    g[0].dim=dict(pannello=(n+1,n+1),pilastro=(n+1,)*3,arco=(16*n+1,n+1))[geo]
    return g,(Materiale3D if geo=='pilastro' else Materiale)()
def interp1(a,b):          # a+1 nodi -> b+1 nodi
    x=np.linspace(0,a,b+1); i=np.minimum(x.astype(int),a-1); w=x-i; r=np.arange(b+1)
    return sp.csr_matrix((np.r_[1-w,w],(np.r_[r,r],np.r_[i,i+1])),(b+1,a+1))
def prolunga(mc,mf):
    P=sp.identity(1)
    for a,b in zip(mc.dim,mf.dim): P=sp.kron(P,interp1(a-1,b-1))
    return sp.kron(P,sp.identity(len(mc.dim) if len(mc.dim)==3 else 2)).tocsr()

class An(Analisi):
    """registra gli stati convergiti"""
    def __init__(s,geo,n,tol=1e-5):
        g,mat=crea(geo,n); super().__init__(g[0],mat,*g[1:],solutore='pardiso',tol=tol)
        s.geo,s.n,s.stati=geo,n,{}
    def passo(s,lam,*a,**k):
        ok=super().passo(lam,*a,**k)
        if ok: s.stati[round(lam,6)]=(s.u.copy(),s.hist[-1][1],s.storia_d[-1])
        return ok
    def pieno(s,lam,u): return np.where(s.m.gdl>=0,u[np.maximum(s.m.gdl,0)],lam*s.u_imp)
    def curva(s,x):
        h=np.array(s.hist); return np.array([h[np.argmin(abs(h[:,0]-l)),1] for l in x])

def salti(c,geo,n,K,tol=1e-5,guida=True,lams=None):
    """c: analisi rada completa; K stati oltre a lam=0 e al primo passo (elastico)"""
    t0=time.perf_counter(); lmax,dl=GEO[geo]
    f=An(geo,n,tol); P=prolunga(c.m,f.m); lib=f.m.gdl>=0
    def giu(lam):
        U=P@c.pieno(lam,c.stati[round(lam,6)][0]); u=np.zeros(f.m.ndof); u[f.m.gdl[lib]]=U[lib]; return u
    gr=[l for l in (np.arange(round(lmax/dl)+1)*dl).round(6)]
    if lams is None: lams=[dl]+[gr[int(round(i))] for i in np.linspace(1,len(gr)-1,K+1)[1:]]
    f.t0=time.perf_counter()
    f.carico_iniziale(); f.salti_ko=0
    coda=[float(l) for l in lams][::-1]
    while coda:
        l=coda[-1]
        if guida and f.lam in c.stati or guida and f.lam==0:
            f.du=giu(l)-giu(f.lam); f.dl=l-f.lam
        if f.passo(l): coda.pop()
        else:
            f.tagli+=1; f.salti_ko+=1
            i=[g for g in gr if f.lam+1e-9<g<l-1e-9]
            if not i or f.tagli>40: raise RuntimeError(f'salto fallito {f.lam}->{l}')
            coda.append(float(i[len(i)//2]))
    f.tempo=time.perf_counter()-t0
    return f
def curva_corretta(c,f,x):
    h=np.array([a for a in f.hist if a[0]>0]); r=h[:,1]/c.curva(h[:,0])
    q=(PchipInterpolator(h[:,0],r)(np.clip(x,h[0,0],h[-1,0])) if len(h)>1 else np.full(len(x),r[0]))
    return c.curva(x)*q
def griglia(geo): l,d=GEO[geo]; return np.arange(1,round(l/d)+1)*d
def forma(geo,n): return dict(pannello=(n,n),pilastro=(n,)*3,arco=(16*n,n))[geo]
def su(d,geo,n,N):
    """media di volume (conservativa) da mesh n a griglia N"""
    a=np.asarray(d,float).reshape(forma(geo,n))
    for ax,(p,q) in enumerate(zip(forma(geo,n),forma(geo,N))):
        e=np.linspace(0,p,q+1); M=np.zeros((q,p))
        for i in range(q):
            for j in range(int(e[i]),min(p,int(np.ceil(e[i+1]-1e-9)))): M[i,j]=max(0,min(e[i+1],j+1)-max(e[i],j))
        M/=M.sum(1,keepdims=True); a=np.moveaxis(np.tensordot(M,a,(1,ax)),0,ax)
    return a
def errD(da,geo,na,dr,nr,N): 
    A,R=su(da,geo,na,N),su(dr,geo,nr,N); return abs(A-R).sum()/R.sum()
