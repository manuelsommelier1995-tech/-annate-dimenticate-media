"""Prova di costo 3D: cinematico (UB) su voxel -> 6 tetraedri; criterio Rankine (coni PSD 3x3) + taglio giunti orizzontali.
Chiesa-scatola 12x24x10 m, muri spessi 1 m, aperture, timpano omesso; sisma trasversale x. """
import numpy as np,scipy.sparse as sp,clarabel,time,sys
def chiesa(h):
    n=(round(12/h),round(24/h),round(10/h));c=[(np.arange(k)+.5)*h for k in n];X,Y,Z=np.meshgrid(*c,indexing='ij')
    m=(X<1)|(X>11)|(Y<1)|(Y>23)
    for y0 in (5,10,15,20): m&=~((abs(Y-y0)<1)&(Z>4)&(Z<7))
    return m&~((Y<1)&(abs(X-6)<1)&(Z<3))
def costruisci(m,h,ft=60.,fc=2500.,c=80.,g=18.,SC=100.):
    I3=np.argwhere(m);N=np.array(m.shape)+1
    off=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]])
    ids=(I3[:,None]+off[None]);ids=ids[...,0]*N[1]*N[2]+ids[...,1]*N[2]+ids[...,2]
    tt=np.array([[0,1,2,6],[0,2,3,6],[0,3,7,6],[0,7,4,6],[0,4,5,6],[0,5,1,6]])
    T=ids[:,tt].reshape(-1,4);u,T=np.unique(T,return_inverse=True);T=T.reshape(-1,4)
    X=np.c_[u//(N[1]*N[2]),(u//N[2])%N[1],u%N[2]]*h
    P=np.ones((len(T),4,4));P[:,:,1:]=X[T];iv=np.linalg.inv(P);vol=abs(np.linalg.det(P))/6;B=iv[:,1:,:]  # grad[k]=B[:,:,k]
    nt=len(T);fr=X[:,2]>1e-9;mp=-np.ones(len(X),int);mp[fr]=np.arange(fr.sum());neq=3*fr.sum();nv=6*nt+1
    I=[];J=[];V=[];be=np.zeros(neq)
    def add(i,j,v): I.append(i);J.append(j);V.append(v)
    voi=np.array([[0,3,4],[3,1,5],[4,5,2]])  # xx,yy,zz,xy,xz,yz
    e=np.arange(nt)
    for k in range(4):
        r=mp[T[:,k]];ok=r>=0;rr=r[ok];w=vol[ok]
        for a in range(3):
            for b in range(3): add(3*rr+a,6*e[ok]+voi[a,b],w*B[ok,b,k]/h**2)
        add(3*rr,np.full(len(rr),nv-1),-w/4*g/SC/h**2);np.add.at(be,3*rr+2,-w/4*g/SC/h**2)
    m0=neq;bb=[be]
    tri=[(0,0,0),(1,3,2**.5),(2,1,1),(3,4,2**.5),(4,5,2**.5),(5,2,1)] # triangolo sup. per colonne
    for sg,R in((1.,ft),(-1.,fc)):
        for p,q,s in tri: add(m0+6*e+p,6*e+q,np.full(nt,sg*s))
        b=np.zeros(6*nt)
        for p in(0,2,5): b[p::6]=R/SC
        bb.append(b);m0+=6*nt
    add(m0+3*e,6*e+2,np.full(nt,.5));add(m0+3*e+1,6*e+4,-np.ones(nt));add(m0+3*e+2,6*e+5,-np.ones(nt))
    b=np.zeros(3*nt);b[::3]=c/SC;bb.append(b);m0+=3*nt
    A=sp.csc_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),shape=(m0,nv))
    con=[clarabel.ZeroConeT(neq)]+[clarabel.PSDTriangleConeT(3)]*(2*nt)+[clarabel.SecondOrderConeT(3)]*nt
    return A,np.concatenate(bb),con,nv,neq
for h in [float(a) for a in sys.argv[1:]]:
    m=chiesa(h);A,b,con,nv,neq=costruisci(m,h);q=np.zeros(nv);q[-1]=-1
    S=clarabel.DefaultSettings();S.verbose=False;S.max_threads=1;S.static_regularization_constant=1e-7;S.tol_gap_rel=S.tol_gap_abs=S.tol_feas=1e-4;S.time_limit=170.
    t=time.time();r=clarabel.DefaultSolver(sp.csc_matrix((nv,nv)),q,A,b,con,S).solve()
    print('h',h,'voxel',m.sum(),'gdl spost.',neq,'var tens.',nv,r.status,'it',r.iterations,'lam %.4f t %.1f s'%(r.x[-1],time.time()-t),flush=True)
