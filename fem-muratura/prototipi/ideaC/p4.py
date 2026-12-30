import sys,json; from esplicito import *
geo=sys.argv[1]; lam,_=dict(pilastro=(.9,.05),pannello=(1.4,.025),arco=(1.,.05))[geo]; nr=dict(pilastro=24,pannello=128,arco=16)[geo]
Z=np.load(f'rif/{geo}_{nr}_pardiso_0_{lam:g}_latiNone.npz'); R=Z['hist']; m={'pilastro':8,'pannello':32}.get(geo)
for a in sys.argv[2:]:
    w=a.split(':'); n=int(w[1])
    if w[0]=='N':            # Newton  N:n:N_passi:tol
        g=crea(geo,n); A=Analisi(g[0],(Materiale3D if geo=='pilastro' else Materiale)(),*g[1:],solutore='pardiso',tol=float(w[3]))
        A.run(lam,lam/int(w[2])); V=np.array(A.hist)[:,:2]; d=A.d
    else:
        A=implex(geo,n,lam,int(w[2]),int(w[3])); V=A.V; d=A.d
    N=int(w[2]); k=np.arange(1,N+1)*lam/N
    I=lambda h:np.interp(k,h[:,0],h[:,1]); e=I(V)/I(R)-1
    L=''
    if m:
        dr=danno_griglia(geo,nr,Z['d'][-1],m); L='L1danno %.3f'%(abs(danno_griglia(geo,n,d.reshape(-1,A.ng).max(1),m)-dr).sum()/dr.sum())
    np.savez(f'out_{geo}_{a.replace(":","_")}.npz',V=V,d=d,t=A.time,its=A.its)
    S=''
    try:
        h=np.load(f'rif/{geo}_{n}_pardiso_0_{lam:g}_latiNone.npz')['hist']; q=I(V)/I(h)-1; S='vs stessa mesh %.2f%%'%(abs(q).max()*100)
    except FileNotFoundError: pass
    print(f'{a:14s} gdl {A.m.ndof} t {A.time:.2f} fatt {A.its} errmax {abs(e).max()*100:.2f}% fin {e[-1]*100:+.2f}% {L} {S}',flush=True)
