"""riferimento indipendente convesso: materiale elastico NON resistente a trazione (ft=0), minimo unico, senza passi di carico"""
import sys,numpy as np,scipy.sparse as sp,clarabel,time
from fem_muratura import pannello,Materiale
def nt(n,lam):
    m,f,ui,_=pannello(n); D=Materiale(nu=NU).D; ng=len(m.el)*4; lib=m.gdl>=0
    P=sp.csr_matrix((np.ones(lib.sum()),(np.flatnonzero(lib),m.gdl[lib])),(len(m.gdl),m.ndof))
    I=np.repeat(np.arange(3*ng),8); J=np.repeat(m.edof[:,None,None,:],4,1).repeat(3,2).ravel(); B=sp.csr_matrix((m.B.ravel(),(I,J)),(3*ng,len(m.gdl)))
    e0=B@(lam*ui)*1e3; Bl=B@P*1e3; W=sp.block_diag([D*w/1e6 for w in m.w.ravel()],format='csr')     # deformazioni in 1e-3
    G=sp.hstack([Bl,-sp.identity(3*ng)]).tocsr(); H=(G.T@W@G).tocsc(); q=np.r_[-f,np.zeros(3*ng)]+G.T@(W@e0)
    T=sp.block_diag([np.array([[-1,-1,0],[-1,1,0],[0,0,-1.]])]*ng,format='csr'); A=sp.hstack([sp.csr_matrix((3*ng,m.ndof)),T]).tocsc()
    s=clarabel.DefaultSettings(); s.verbose=False; s.max_threads=1; r=clarabel.DefaultSolver(sp.triu(H).tocsc()*1e-3,q*1e-3,A,np.zeros(3*ng),[clarabel.SecondOrderConeT(3)]*ng,s).solve()
    x=np.array(r.x); sig=W@(G@x+e0)*1e3; return float((B@ui)@sig),str(r.status)
NU=float(sys.argv[2])
for n in map(int,sys.argv[1].split(',')):
    t=time.time(); print(n,[(l,round(nt(n,l)[0]/1e3,1),nt(n,l)[1]) for l in (.4,1.4,3.,5.,8.,20.)],'t %.1f'%(time.time()-t),flush=True)
