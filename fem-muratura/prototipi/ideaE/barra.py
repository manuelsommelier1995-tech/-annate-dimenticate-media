"""Barra 640 x 160 x 1 mm tirata: energia dissipata / area contro Gf=0,02 N/mm"""
from conci import *
def barra(nx, L=640., H=160.):
    ny=max(1,round(nx*H/L)); X,Y=np.meshgrid(np.linspace(0,L,nx+1),np.linspace(0,H,ny+1)); xy=np.stack([X.ravel(),Y.ravel()],1)
    k=np.arange(ny*(nx+1)).reshape(ny,nx+1)[:,:-1].ravel(); el=np.stack([k,k+1,k+nx+2,k+nx+1],1); nn=len(xy)
    lib=np.ones(2*nn,bool); s=np.flatnonzero(xy[:,0]==0); d=np.flatnonzero(xy[:,0]==L); lib[2*s]=lib[2*d]=False; lib[1]=False
    g=np.full(2*nn,-1); g[lib]=np.arange(lib.sum()); ui=np.zeros(2*nn); ui[2*d]=1
    f=np.zeros(lib.sum()); return Mesh(xy,el,1.,g),f,ui,ui.copy()
def prova(nx,tipo,mat,A=None,lun=40.,um=3.,l=160.,passi=150):
    g=barra(nx); m=Modello(g,mat,'banda')
    if tipo=='conci':
        c=conci_pan(m.xgp,l,640.); nc=c.max()+1; f=np.full(nc,mat.ft); k=nc//2; f[k]*=.98
        M=Modello(g,mat,'conci',conci=c,ft_c=f)
    else:
        M=Modello(g,mat,tipo,A=A,lun=lun)
        z=abs(M.xgp[:,0]-(320. if tipo=='grad' else 320+320/nx))<(20 if tipo=='grad' else 320/nx); M.ft=np.where(z,.98*mat.ft,mat.ft); M.r=M.ft.copy()
    M.rif=mat.ft*160
    M.run(um,um/passi); h=np.array(M.hist); W=((h[1:,1]+h[:-1,1])/2*np.diff(h[:,0])).sum()-h[-1,1]*h[-1,0]/2
    # energia residua di coda: sforzo*w_c ancora da dissipare (legge esponenziale: Gf*sig/ft)
    return W/160, h[:,1].max()/160, h[-1,1]/160, M
if __name__=='__main__':
    mat=Materiale(nu=0.)
    for t in ('conci',):
        for nx in (4,8,16,32):
            G,p,c,M=prova(nx,t,mat,um=1.5,passi=600); print(t,nx,f'Gf={G:.5f} picco={p:.4f} coda={c:.4f} its={M.its} tagli={M.tagli}')
    for A in (.06,.072,.085):
        G,p,c,M=prova(64,'grad',mat,A=A,um=1.,passi=400); print('grad A',A,f'Gf={G:.5f} picco={p:.4f} coda={c:.4f} its={M.its} tagli={M.tagli}')
