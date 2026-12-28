"""IMPL-EX (Oliver 2008) + combinazione spazio/carico. Un passo = una fattorizzazione simmetrica definita positiva."""
from salto import *
class ResidSym(Completo):
    """Pardiso Cholesky (mtype 2), solo triangolo superiore."""
    def __init__(s,mesh):
        q=mesh.egdl.shape[1]; i=np.repeat(mesh.egdl,q,1).ravel(); j=np.tile(mesh.egdl,(1,q)).ravel()
        s.ok=(i>=0)&(j>=i); i,j=i[s.ok].astype(np.int64),j[s.ok]; n=s.n=mesh.ndof
        u,s.pos=np.unique(i*n+j,return_inverse=True); ri,s.ind=np.divmod(u,n)
        s.ptr=np.r_[0,np.cumsum(np.bincount(ri,minlength=n))]; s.B,s.w=mesh.B,mesh.w
        from pypardiso import PyPardisoSolver
        s.ps=PyPardisoSolver(mtype=2); s.analizzato=False; s.tipo='pardiso'
    def aggiorna(s,Dt,esatto=False):
        K=rigidezze(s.B,s.w,Dt); s.K=sp.csr_matrix((np.bincount(s.pos,K.reshape(-1)[s.ok],len(s.ind)),s.ind,s.ptr),(s.n,s.n))
        z=np.zeros((s.n,1))
        if not s.analizzato: s.ps.set_phase(11); s.ps._call_pardiso(s.K,z); s.analizzato=True
        s.ps.set_phase(22); s.ps._call_pardiso(s.K,z)

class ImplEx(Fine):
    def stato(s,u,lam,rt):
        """forze con danno congelato d(rt); restituisce anche sigma1 (per aggiornare r)."""
        t0=time.perf_counter(); m=s.m; U=s.pieno(u,lam)
        eps=(m.B@U[m.edof][:,None,:,None])[...,0].reshape(-1,s.nv)
        big=np.maximum(rt,s.mat.ft)
        sig,rn,d,Dt=s.risp(eps,big)
        fe=((sig.reshape(-1,s.ng,1,s.nv)@m.B)[:,:,0]*m.w[:,:,None]).sum(1)
        F=np.bincount(m.edof.ravel(),fe.ravel(),len(m.gdl)); lib=m.gdl>=0
        R=s.fext-np.bincount(m.gdl[lib],F[lib],m.ndof); s.t['materiale']+=time.perf_counter()-t0
        return R,rn,Dt,F
    def risp(s,eps,rt):
        """danno congelato a d(rt): dove sigma1>rt la legge base aggiornerebbe r; lo impedisce il riscalamento."""
        M=s.mat; ft=M.ft; A=s.A
        # trucco: ft->soglia infinita per punti in carico: si passa una legge con r=rt imposto
        old=np.maximum
        sg=eps@M.D
        d=1-ft/rt*np.exp(-A*(rt-ft)/ft)
        if s.nv==3:
            c,R0=.5*(sg[:,0]+sg[:,1]),.5*(sg[:,0]-sg[:,1]); R=np.hypot(R0,sg[:,2]); Rs=np.maximum(R,1e-12)
            va=np.stack([c-R,c+R],1); a=np.flatnonzero((va[:,1]>0)&(d>0)); s1=va[:,1]
            th=.5*np.arctan2(sg[a,2],R0[a]); C,S=np.cos(th),np.sin(th)
            va=va[a]; ve=np.stack([np.stack([-S,C],1),np.stack([C,S],1)],1).transpose(0,2,1)
            i=np.array([0,1,0]); j=np.array([0,1,1]); w=np.array([1.,1,2]); q=2
        else:
            i,j=M.IV; w=np.array([1.,1,1,2,2,2]); q=3
            sup=np.max([sg[:,0]+abs(sg[:,3])+abs(sg[:,5]),sg[:,1]+abs(sg[:,3])+abs(sg[:,4]),sg[:,2]+abs(sg[:,4])+abs(sg[:,5])],0)
            b=np.flatnonzero((sup>0)&((sup>s.r)|(d>0))); T=np.empty((len(b),3,3)); T[:,i,j]=sg[b]; T[:,j,i]=sg[b]
            va,ve=np.linalg.eigh(T); s1=np.zeros(len(sg)); s1[b]=va[:,2]
            k=(d[b]>0)&(va[:,2]>0); a,va,ve=b[k],va[k],ve[k]
        p=np.maximum(va,0); da=d[a]
        sig=sg.copy(); sig[a]-=da[:,None]*np.einsum('na,nka,nka->nk',p,ve[:,i],ve[:,j])
        Dt=np.broadcast_to(M.D,(len(sg),s.nv,s.nv)).copy(); P=np.zeros((len(a),s.nv,s.nv))
        for x in range(q):
            for y in range(x,q):
                z=(ve[:,i,x]*ve[:,j,y]+ve[:,i,y]*ve[:,j,x])/2; dv=va[:,y]-va[:,x]; g=(va[:,x]>0)*1.
                if x!=y: ok=dv>1e-9; g[ok]=(p[ok,y]-p[ok,x])/dv[ok]; g*=2
                P+=(g[:,None]*z)[:,:,None]*(z*w)[:,None,:]
        Dt[a]-=M.D@(da[:,None,None]*P)@M.D if False else (da[:,None,None]*P)@M.D
        return sig,np.maximum(s.r,s1),d,Dt
    def vai(s,lams,m=1,ext=True):
        """carico iniziale implicito (Newton), poi un passo = m risoluzioni lineari."""
        s.t0=time.perf_counter(); s.carico_iniziale(); s.its0=s.its
        s.sol=ResidSym(s.m)
        V=[(0.,s.hist[-1][1])]; up,lp,rp=None,None,None; s.res=[]
        for l in lams:
            dl=l-s.lam
            if up is None: rt=s.r; u=s.u
            else:
                h=dl/(s.lam-lp); rt=s.r+(h*(s.r-rp) if ext else 0); u=s.u+h*(s.u-up)
            for q in range(m):
                R,rn,Dt,F=s.stato(u,l,rt)
                t=time.perf_counter(); s.sol.aggiorna(Dt); s.its+=1; t1=time.perf_counter(); u=u+s.sol.risolvi(R)
                s.t['fattorizza']+=t1-t; s.t['risolvi']+=time.perf_counter()-t1
            R,rn,Dt,F=s.stato(u,l,rt); s.res.append(np.linalg.norm(R)/s.rif)
            up,lp,rp=s.u,s.lam,s.r; s.u,s.lam,s.r=u,l,rn; V.append((l,float(F@s.reaz)))
        s.time=time.perf_counter()-s.t0; s.V=np.array(V); s.d=1-s.mat.ft/s.r*np.exp(-s.A*(s.r-s.mat.ft)/s.mat.ft)
        return s
def implex(geo,n,lam,N,m=1,ext=True):
    g=crea(geo,n); return ImplEx(g[0],(Materiale3D if geo=='pilastro' else Materiale)(),*g[1:],solutore='pardiso').vai(lam*np.arange(1,N+1)/N,m,ext)
