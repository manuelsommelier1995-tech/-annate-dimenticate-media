import numpy as np
def griglia(L,H,h):
    nx,ny=round(L/h),round(H/h);x=(np.arange(nx)+.5)*h;y=(np.arange(ny)+.5)*h
    return np.meshgrid(x,y)
def facciata(h):
    """16 x 16 m: navata centrale alta, due laterali, portale, rosone, 2 porte. 6 zone di muratura"""
    X,Y=griglia(16,16,h);z=-np.ones(X.shape,int)
    top=np.where((X>4)&(X<12),16-0.5*abs(X-8),9-0.25*np.minimum(abs(X-4),abs(X-12)))
    m=Y<top
    z[m&(X<4)]=0;z[m&(X>12)]=1
    c=m&(X>=4)&(X<=12)
    z[c&(Y<6)&(X<8)]=2;z[c&(Y<6)&(X>=8)]=3;z[c&(Y>=6)&(Y<11)]=4;z[c&(Y>=11)]=5
    z[(abs(X-8)<1.5)&(Y<4)]=-1;z[(X-8)**2+(Y-9)**2<1.5**2]=-1
    z[(abs(X-2)<.5)&(Y<2.5)]=-1;z[(abs(X-14)<.5)&(Y<2.5)]=-1
    return z
def sezione(h):
    """sezione trasversale 14 x 11 m: due piedritti, arco ribassato con rinfianco, muro sopra: 4 zone"""
    X,Y=griglia(14,11,h);z=np.full(X.shape,3)
    z[(Y<6)&(X<7)]=0;z[(Y<6)&(X>=7)]=1
    z[(Y>=6)&(X>2)&(X<12)]=2
    z[(X>2)&(X<12)&(Y<6)]=-1;z[(X-7)**2/25+(Y-6)**2/9<1]=-1
    z[Y>10+0*X]=-1
    z[(Y>=6)&((X<2)|(X>12))]=3
    return z
MED=np.array([60.,2500.,80.]);SIG=np.sqrt(np.log(1+np.array([.5,.3,.5])**2))
def campioni(nz,N,seed,rho=.5):
    r=np.random.default_rng(seed);c=r.standard_normal((N,1,3));z=r.standard_normal((N,nz,3))
    return (MED*np.exp(SIG*(np.sqrt(rho)*c+np.sqrt(1-rho)*z))).reshape(N,-1)
