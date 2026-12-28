import sys; from salto import *
geo,nH,nh=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); lam,dl=(.9,.05) if geo=='pilastro' else (1.4,.025)
R=np.load('rif/pilastro_24_pardiso_0_0.9_latiNone.npz' if geo=='pilastro' else 'rif/pannello_128_pardiso_0_1.4_latiNone.npz')
H=R['hist']; H0=percorri(geo,nH,lam,dl); print('rada t %.2f fatt %d'%(H0.time,H0.its))
S={'1':[lam],'2':[.6*lam,lam] if geo=='pilastro' else [.7,1.4],'3':[.45,.7,.9] if geo=='pilastro' else [.6,1.0,1.4]}
nr=24 if geo=='pilastro' else 128
for st in S:
  for storia,giri in ((False,1),(True,1),(True,2)):
    A=salto(geo,nh,H0.us,nH,S[st],giri,storia,verbose=len(sys.argv)>4)
    e=A.out[:,1]/np.interp(A.out[:,0],H[:,0],H[:,1])-1
    print(f'K={st} storia={storia} giri={giri} ok={A.ok} t={A.time:.2f} fatt={A.its} err%',np.round(e*100,2),{k:round(v,1) for k,v in A.t.items()},flush=True)
