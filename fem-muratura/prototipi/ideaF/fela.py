"""Analisi limite 2D (tensione piana, spessore unitario) direttamente su maschera di pixel.
Ogni pixel -> 4 triangoli. Unita' m, kPa. Resistenze (ft,fc,c) per zona entrano SOLO nel termine noto b.
kind='LB': tensioni lineari in equilibrio esatto -> limite inferiore del continuo
kind='UB': duale del CST cinematico            -> limite superiore del continuo"""
import numpy as np, scipy.sparse as sp, clarabel, time
MU=0.5
class Fela:
    def __init__(s,zone,h,kind,gamma=18.,mode='sisma',tol=1e-5):
        """zone[iy,ix] = -1 vuoto, altrimenti numero zona; iy=0 alla base (incastrata)"""
        s.kind=kind; s.nz=int(zone.max())+1; ny,nx=zone.shape
        vid={};X=[]
        def nid(k,x,y):
            if k not in vid: vid[k]=len(X); X.append((x*h,y*h))
            return vid[k]
        T=[];Z=[]
        for iy in range(ny):
            for ix in range(nx):
                if zone[iy,ix]<0: continue
                a=nid((2*ix,2*iy),ix,iy);b=nid((2*ix+2,2*iy),ix+1,iy);c=nid((2*ix+2,2*iy+2),ix+1,iy+1);d=nid((2*ix,2*iy+2),ix,iy+1)
                m=nid((2*ix+1,2*iy+1),ix+.5,iy+.5)
                T+=[(a,b,m),(b,c,m),(c,d,m),(d,a,m)];Z+=[zone[iy,ix]]*4
        X=np.array(X);T=np.array(T);Z=np.array(Z);nt=len(T);s.X,s.T,s.Z=X,T,Z
        P=X[T];x=P[:,:,0];y=P[:,:,1]
        A2=(x[:,1]-x[:,0])*(y[:,2]-y[:,0])-(x[:,2]-x[:,0])*(y[:,1]-y[:,0]);A=A2/2
        bx=np.stack([y[:,1]-y[:,2],y[:,2]-y[:,0],y[:,0]-y[:,1]],1)/A2[:,None]
        by=np.stack([x[:,2]-x[:,1],x[:,0]-x[:,2],x[:,1]-x[:,0]],1)/A2[:,None]
        live=np.array([gamma,0.]) if mode=='sisma' else np.array([0.,-gamma])
        dead=np.array([0.,-gamma]) if mode=='sisma' else np.zeros(2)
        I=[];J=[];V=[]
        def add(i,j,v): I.append(np.ravel(i));J.append(np.ravel(j));V.append(np.ravel(v))
        e=np.arange(nt)
        if kind=='UB':
            npnt=nt;nv=3*nt+1;zp=Z
            free=np.where(X[:,1]>1e-9)[0];mp=-np.ones(len(X),int);mp[free]=np.arange(len(free));neq=2*len(free)
            be=np.zeros(neq)
            for k in range(3):
                r=mp[T[:,k]];ok=r>=0;r=r[ok];ee=e[ok];a=A[ok]
                add(2*r,3*ee,a*bx[ok,k]);add(2*r,3*ee+2,a*by[ok,k])
                add(2*r+1,3*ee+1,a*by[ok,k]);add(2*r+1,3*ee+2,a*bx[ok,k])
                for q in (0,1):
                    add(2*r+q,np.full(len(r),nv-1),-a/3*live[q]);np.add.at(be,2*r+q,a/3*dead[q])
        else:
            npnt=3*nt;nv=9*nt+1;zp=np.repeat(Z,3);be=[]
            for k in range(3):
                j=9*e+3*k
                add(2*e,j,bx[:,k]*h);add(2*e,j+2,by[:,k]*h);add(2*e+1,j+1,by[:,k]*h);add(2*e+1,j+2,bx[:,k]*h)
            for q in (0,1): add(2*e+q,np.full(nt,nv-1),np.full(nt,live[q]*h))
            be=np.tile(-dead*h,nt);neq=2*nt
            ed={}
            for t in range(nt):
                for k in range(3):
                    i,j=T[t,k],T[t,(k+1)%3]; ed.setdefault((min(i,j),max(i,j)),[]).append((t,k,(k+1)%3))
            r=neq;ii=[];jj=[];vv=[]
            for (i,j),L in ed.items():
                if len(L)==1 and X[i,1]<1e-9 and X[j,1]<1e-9: continue
                d=X[j]-X[i];l=np.hypot(*d);n=(d[1]/l,-d[0]/l)
                for g,(t,a,b) in enumerate(L):
                    for q,node in enumerate((i,j)):
                        k=a if T[t,a]==node else b; col=9*t+3*k; sg=1-2*g; rr=r+2*q
                        ii+=[rr,rr,rr+1,rr+1];jj+=[col,col+2,col+1,col+2];vv+=[sg*n[0],sg*n[1],sg*n[1],sg*n[0]]
                r+=4
            add(ii,jj,vv);be=np.concatenate([be,np.zeros(r-neq)]);neq=r
        # criterio: s=b-Ax ; prima disuguaglianze (taglio giunti), poi due coni (trazione, compressione)
        p=np.arange(npnt);sx,sy,st=3*p,3*p+1,3*p+2;o=np.ones(npnt)
        r1=neq+p;add(r1,st,o);add(r1,sy,MU*o);r2=neq+npnt+p;add(r2,st,-o);add(r2,sy,MU*o)
        r3=neq+2*npnt
        for q,sg in ((0,1.),(1,-1.)):
            rr=r3+3*(p+q*npnt)
            add(rr,sx,sg*.5*o);add(rr,sy,sg*.5*o);add(rr+1,sx,-.5*o);add(rr+1,sy,.5*o);add(rr+2,st,-o)
        m=r3+6*npnt
        s.M=sp.csc_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),shape=(m,nv))
        SC=100.; D=np.ones(nv);D[-1]=1/SC; s.M=(s.M@sp.diags(D)).tocsc()
        s.b0=np.zeros(m);s.b0[:neq]=be/SC
        rows=np.concatenate([r1,r2,r3+3*p,r3+3*(p+npnt)])
        cols=np.concatenate([3*zp+2,3*zp+2,3*zp,3*zp+1])
        s.H=sp.csr_matrix((np.ones(len(rows))/SC,(rows,cols)),shape=(m,3*s.nz))
        s.cones=[clarabel.ZeroConeT(neq),clarabel.NonnegativeConeT(2*npnt)]+[clarabel.SecondOrderConeT(3)]*(2*npnt)
        s.q=np.zeros(nv);s.q[-1]=-1;s.nv=nv;s.m=m;s.neq=neq;s.npnt=npnt
        s.tol=tol;s.ns=0;s.t=0.
    def solve(s,theta):
        """theta: 3*nz (ft,fc,c per zona). Ritorna lam, taglio (g0,g): lam*(th)<=g0+g.th per ogni th (UB)"""
        S=clarabel.DefaultSettings();S.verbose=False;S.max_threads=1;S.static_regularization_constant=1e-7
        S.tol_gap_rel=S.tol_gap_abs=S.tol_feas=s.tol
        t=time.time();b=s.b0+s.H@theta
        r=clarabel.DefaultSolver(sp.csc_matrix((s.nv,s.nv)),s.q,s.M,b,s.cones,S).solve()
        s.t+=time.time()-t;s.ns+=1;s.status=str(r.status);s.it=r.iterations
        z=np.array(r.z);s.x=np.array(r.x);s.z=z
        if 'Solved' not in s.status: raise RuntimeError(s.status)
        return s.x[-1],(-0.+s.b0@z,s.H.T@z)
    def demand(s,theta,lam):
        """resistenza davvero richiesta per zona da un campo equilibrato che regge lam (min somma d/theta, d<=theta)"""
        n=3*s.nz
        A=sp.bmat([[s.M,-s.H],[sp.csr_matrix((n,s.nv)),sp.identity(n)],[sp.csr_matrix((1,s.nv)),None]],format='csc') if 0 else sp.vstack([
          sp.hstack([s.M,-s.H]),sp.hstack([sp.csr_matrix((n,s.nv)),sp.identity(n)]),
          sp.csr_matrix(([-1.],([0],[s.nv-1])),shape=(1,s.nv+n))]).tocsc()
        b=np.concatenate([s.b0,theta,[-lam]]);q=np.concatenate([np.zeros(s.nv),1/theta])
        S=clarabel.DefaultSettings();S.verbose=False;S.max_threads=1;S.static_regularization_constant=1e-7;S.tol_gap_rel=S.tol_gap_abs=1e-3;S.tol_feas=s.tol
        t=time.time()
        r=clarabel.DefaultSolver(sp.csc_matrix((s.nv+n,)*2),q,A,b,s.cones+[clarabel.NonnegativeConeT(n+1)],S).solve()
        s.t+=time.time()-t;s.ns+=1
        if 'Solved' not in str(r.status): return None
        return np.minimum(np.array(r.x)[s.nv:],theta)
def rett(nx,ny): return np.zeros((ny,nx),int)
TH0=np.array([60.,2500.,80.])
