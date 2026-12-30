"""Trapianto della storia: percorso completo su mesh rada, equilibrio sulla mesh fitta
solo in poche stazioni; la storia (max di sigma_1) sulla fitta e' ricostruita dal percorso rado corretto."""
import os
for v in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[v]='1'
import numpy as np, time
from scipy.interpolate import RegularGridInterpolator as RGI
from fem_muratura import *

def crea(geo,n):
    return pilastro(n) if geo=='pilastro' else pannello(n) if geo=='pannello' else arco(16*n,n)
def forma(geo,n): return (n+1,)*3 if geo=='pilastro' else (n+1,)*2 if geo=='pannello' else (16*n+1,n+1)

class Registra(Analisi):
    """FEM ordinario che conserva gli spostamenti di ogni passo."""
    def passo(self,lam,*a,**k):
        ok=super().passo(lam,*a,**k)
        if ok:
            if not hasattr(self,'us'): self.us=[]
            if self.lam==0: self.us=[]
            self.us.append((lam,self.pieno(self.u,lam)))
        return ok
    def pieno(self,u,lam):
        g=self.m.gdl; return np.where(g>=0,u[np.maximum(g,0)],lam*self.u_imp)

def prolunga(geo,nH,nh,U):
    s=forma(geo,nH); q=len(s); c=2 if q==2 else 3
    X=np.stack(np.meshgrid(*[np.linspace(0,1,k) for k in forma(geo,nh)],indexing='ij'),-1).reshape(-1,q)
    return RGI([np.linspace(0,1,k) for k in s],U.reshape(s+(c,)))(X).ravel()

class Fine(Registra):
    def riduci(self,U):
        g=self.m.gdl; u=np.zeros(self.m.ndof); u[g[g>=0]]=U[g>=0]; return u
    def s1(self,U):
        eps=(self.m.B@U[self.m.edof][:,None,:,None])[...,0].reshape(-1,self.nv)
        z=np.full(len(eps),self.mat.ft)
        return self.mat.risposta(eps,z,self.A,tangente=False)[1]   # max(ft, sigma1)
    def newton(self,u,lam,rold,tol=1e-5,maxit=30,verbose=False):
        """Newton con ricerca lineare sul residuo (accetta se cala, altrimenti dimezza fino a 1/8)."""
        self.r=rold; R,r,d,Dt,F=self.forze(u,lam); e=np.linalg.norm(R)/self.rif; tr=[e]
        for it in range(maxit):
            if e<tol: break
            self.its+=1; t=time.perf_counter(); self.sol.aggiorna(Dt); t1=time.perf_counter()
            du=self.sol.risolvi(R); self.t['fattorizza']+=t1-t; self.t['risolvi']+=time.perf_counter()-t1
            best=None
            for a in (1,.5,.25,.125):
                q=self.forze(u+a*du,lam); ea=np.linalg.norm(q[0])/self.rif
                if best is None or ea<best[0]: best=(ea,a,q)
                if ea<(1-.1*a)*e: break
            e,a,(R,r,d,Dt,F)=best; u=u+a*du; tr.append(e)
        if verbose: print('   ',' '.join('%.0e'%x for x in tr))
        return e<tol,u,r,d,float(F@self.reaz)

def salto(geo,nh,percorso,nH,stazioni,giri=1,storia=True,tol=1e-5,verbose=False):
    """percorso: lista (lam,Upieno) sulla rada. Restituisce taglio alle stazioni e danno."""
    t0=time.perf_counter(); g=crea(geo,nh)
    A=Fine(g[0],(Materiale3D if geo=='pilastro' else Materiale)(),*g[1:],solutore='pardiso')
    lj=np.array([p[0] for p in percorso]); PU=[prolunga(geo,nH,nh,p[1]) for p in percorso]
    A.t0=time.perf_counter()
    if verbose: print('  preparazione %.2f'%(A.t0-t0))
    c_prec=np.zeros_like(PU[0]); lp=0.; r=np.full(len(A.r),A.mat.ft); out=[]; ok_tutti=True; sol=[]
    for ls in stazioni:
        P=PU[int(np.argmin(abs(lj-ls)))]; c=c_prec*(ls/lp if lp else 1); r0=r
        for q in range(giri if storia else 1):
            rr=r0
            if storia:
                for l,U in zip(lj,PU):
                    if lp<l<ls-1e-9:
                        x=(l-lp)/(ls-lp); rr=np.maximum(rr,A.s1(U+(1-x)*c_prec+x*c))
            ok,u,rn,d,V=A.newton(A.riduci(P+c),ls,rr,tol,verbose=verbose)
            ok_tutti&=ok; c=A.pieno(u,ls)-P
        c_prec,lp,r=c,ls,rn; out.append((ls,V)); sol.append((ls,P+c))
    A.time=time.perf_counter()-t0; A.d=d; A.out=np.array(out); A.ok=ok_tutti; A.sol_st=sol; A.gdlt=g[0].ndof
    return A

def percorri(geo,n,lam,dl):
    g=crea(geo,n); return Registra(g[0],(Materiale3D if geo=='pilastro' else Materiale)(),*g[1:],solutore='pardiso').run(lam,dl)

def danno_griglia(geo,n,d,m):
    """media per cella su griglia m (m divisore o multiplo di n) del danno agli elementi"""
    f=tuple(k-1 for k in forma(geo,n)); D=d.reshape(f)
    q=np.lcm(n,m)
    for ax in range(D.ndim): D=np.repeat(D,q//n,ax)
    b=q//m; s=[]
    for k in D.shape: s+=[k//b,b]
    return D.reshape(s).mean(tuple(range(1,2*D.ndim,2)))
