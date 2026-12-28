"""Controlli di correttezza: (1) barra tesa contro formula chiusa, (2) bilancio energetico, (3) carico limite senza trazione."""
import numpy as np, sys
from fessure import *
def ured(M,a,c): S=M.S; U=S.u0@c+(M.Z@a if M.na else 0); return (S.P.T@U)/np.asarray(S.P.sum(0)).ravel(),U
class MB(Modello):
    def __init__(s,*a,**k): super().__init__(*a,**k); s.wk=0.; s.old=None
    def commit(s,r,c):
        super().commit(r,c); u,U=ured(s,s.a,s.carico); V=s.hist[-1][1]; q=s.S.fs@u
        if s.old: s.wk+=(s.carico[0]+s.old[2])/2*(q-s.old[0])+(V+s.old[1])/2*(s.carico[1]-s.old[3])
        else: s.wk=.5*s.carico[0]*q+.5*V*s.carico[1]
        s.old=(q,V,s.carico[0],s.carico[1])
    def energie(s):
        u,U=ured(s,s.a,s.carico); Kaa=s.A-(s.C+s.C.T)/2; el=.5*U@(s.S.K@U)+U@(s.Kua@s.a)+.5*s.a@Kaa@s.a
        W=s.J@s.a; ts,T,k,d=s.legge(W,s.kap); rec=.5*(ts*W.reshape(-1,2)).sum(1)@s.wp
        k_=np.maximum(k,s.w0); D=np.where(k>s.w0,.5*s.ft*s.w0+s.ft*s.wf*(1-np.exp(-(k_-s.w0)/s.wf))-.5*s.Kn*(1-d)*k_**2,0)@s.wp
        return dict(lavoro=s.wk,elastica=el,interfaccia=rec,dissipata=D,scarto_su_dissipata=(s.wk-el-rec-D)/D)
def ce(caso,n,lam,p,**k): M=MB(Struttura(caso,n),**k); M.percorri((0,0),(1,0),.25); M.percorri((1,0),(1,lam),1/p); return M
if __name__=='__main__':
    if 'barra' in sys.argv:
        S=Struttura('pannello',(5,5),nu=0.); nn=len(S.xy)       # trazione verticale: testa v imposta, u libera
        base=np.flatnonzero(S.xy[:,1]<1e-9); top=np.flatnonzero(S.xy[:,1]>1280-1e-9); lib=np.ones(2*nn,bool); lib[2*base]=lib[2*base+1]=lib[2*top+1]=False
        g=np.full(2*nn,-1); g[lib]=np.arange(lib.sum()); S.g,S.nd=g,lib.sum(); S.P=sp.csr_matrix((np.ones(lib.sum()),(np.flatnonzero(lib),np.arange(lib.sum()))),(2*nn,lib.sum())); S.ui[:]=0; S.ui[2*top+1]=1; S.fs=np.zeros(S.nd)
        S.lu=splu((S.P.T@S.K@S.P).tocsc()); S.Kp=S.K@S.ui; S.u0=np.array([0*S.ui,S.ui-S.P@S.lu.solve(S.P.T@S.Kp)]).T
        M=MB(S,dist=3000.,verbose="v" in sys.argv); s_ft=.1*1280/1500; M.percorri((1,0),(1,1.2),1/24); C=M.curva()/np.array([1,1280*250.])
        # chiusa: delta = s*L/E + w0*(..)+ ; s=ft exp(-(w-w0)/wf)
        w=np.linspace(M.w0,3,20001); sg=.1*np.exp(-(w-M.w0)/M.wf); de=sg*1280/1500+w
        m=C[:,0]>s_ft*1.05; print('barra: fessure',[(np.round(x),round(w_,3),round(L)) for x,w_,L in M.aperture()],'scarto max tensione/ft %.2e'%(abs(np.interp(C[m,0],de,sg)-C[m,1]).max()/.1), M.energie())
    if 'energia' in sys.argv:
        for c,n in (('arco',(64,4)),('arco',(96,6)),('pannello',(12,12)),('pannello',(16,16)),('pannello',(24,24))):
            M=ce(c,n,1. if c=='arco' else 1.4,14); print(c,n,{k:float(np.round(v,3)) for k,v in M.energie().items()},flush=True)
    if 'limite' in sys.argv:
        for c,n,lam in (('pannello',(12,12),20.),('arco',(64,4),20.)):
            for ft,Gf in ((.02,.0008),(.005,.00005)):
                try: M=ce(c,n,lam,20,ft=ft,Gf=Gf,Kp=200.); C=M.curva(); print(c,ft,Gf,np.round(np.interp(np.array([.05,.1,.25,.5,1])*lam,C[:,0],C[:,1])/1e3,2),M.st,"na",M.na,"residuo",np.round(M.residuo(),2),flush=True)
                except Exception as e: print(c,ft,'ERR',repr(e)[:150],flush=True)
