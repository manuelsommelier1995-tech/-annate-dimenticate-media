import sys; from esplicito import *
geo,n=sys.argv[1],int(sys.argv[2]); lam,dl=dict(pilastro=(.9,.05),pannello=(1.4,.025),arco=(1.,.05))[geo]
R=np.load(f'rif/{geo}_{n}_pardiso_0_{lam:g}_latiNone.npz'); H=R['hist']
for a in sys.argv[3:]:
    N,m=map(int,a.split(':')); X=implex(geo,n,lam,N,m)
    e=X.V[1:,1]/np.interp(X.V[1:,0],H[:,0],H[:,1])-1
    print(a,'t %.2f fatt %d+%d'%(X.time,X.its0,X.its-X.its0),'max %.2f%% medio %+.2f%% fin %+.2f%%'%(abs(e).max()*100,e.mean()*100,e[-1]*100),'res %.0e'%max(X.res),{k:round(v,2) for k,v in X.t.items()},flush=True)
