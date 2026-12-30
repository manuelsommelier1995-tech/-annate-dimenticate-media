import sys; from salto import *
geo,nH,nh,K,giri=sys.argv[1],*map(int,sys.argv[2:6]); tol=float(sys.argv[6]); lam,dl=dict(pilastro=(.9,.05),pannello=(1.4,.025),arco=(1.,.05))[geo]
R=np.load(dict(pilastro='rif/pilastro_24_pardiso_0_0.9_latiNone.npz',pannello='rif/pannello_128_pardiso_0_1.4_latiNone.npz',arco='rif/arco_16_pardiso_0_1_latiNone.npz')[geo])
nr=dict(pilastro=24,pannello=128,arco=16)[geo]; H=R['hist']; m=8 if geo=='pilastro' else 32
H0=percorri(geo,nH,lam,dl)
st={1:[lam],2:[.5*lam,lam] if geo!='pilastro' else [.55,.9]}.get(K,[round(lam*(k+1)/K/dl)*dl for k in range(K)])
A=salto(geo,nh,H0.us,nH,st,giri,True,tol,verbose=len(sys.argv)>7)
v=lambda h,x:np.interp(x,h[:,0],h[:,1])
e=A.out[:,1]/v(H,A.out[:,0])-1
# curva: percorso rado corretto col rapporto interpolato
h0=np.array(H0.hist); k=np.arange(1,round(lam/dl)+1)*dl
q=np.interp(k,np.r_[0,A.out[:,0]],np.r_[(A.out[0,1]/v(h0,A.out[0,0])),A.out[:,1]/v(h0,A.out[:,0])])
ec=abs(v(h0,k)*q/v(H,k)-1).max()
out=dict(sol=f'salto {nH}->{nh} K{K} g{giri} tol{tol:g}',ok=A.ok,t_rada=round(H0.time,2),t=round(H0.time+A.time,2),fatt=(H0.its,A.its),err_st=np.round(e*100,2).tolist(),err_curva=round(ec*100,2))
if geo!='arco':
    G=lambda n,d:danno_griglia(geo,n,d,m)
    dr=G(nr,R['d'][-1]); dA=G(nh,A.d.reshape(-1,A.ng).max(1)); d0=G(nH,H0.storia_d[-1])
    out['L1danno']=round(abs(dA-dr).sum()/dr.sum(),4); out['L1rada']=round(abs(d0-dr).sum()/dr.sum(),4)
    try:
        f=G(nh,np.load(f'rif/{geo}_{nh}_pardiso_0_{lam}_latiNone.npz')['d'][-1]); out['L1 FEM nh']=round(abs(f-dr).sum()/dr.sum(),4)
    except FileNotFoundError: pass
print(out,flush=True)
