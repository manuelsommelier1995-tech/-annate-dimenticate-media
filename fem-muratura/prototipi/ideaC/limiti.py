"""Analisi limite diretta (SOCP, Clarabel) con materiale non resistente a trazione, fc facoltativa.
Statico: tensioni lineari a tratti in equilibrio esatto -> limite inferiore.
Cinematico: spostamenti P2, vincolo sulle deformazioni ai vertici -> limite superiore."""
import os
for v in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','RAYON_NUM_THREADS'): os.environ[v]='1'
import numpy as np, scipy.sparse as sp, time, clarabel
r2=np.sqrt(2)
def griglia(X,Y,ns,nr):
    """X,Y (ns+1,nr+1): ogni quadrilatero in 4 triangoli con nodo centrale; antiorari."""
    N=np.arange((ns+1)*(nr+1)).reshape(ns+1,nr+1); xy=np.stack([X.ravel(),Y.ravel()],1)
    q=np.stack([N[:-1,:-1],N[1:,:-1],N[1:,1:],N[:-1,1:]],2).reshape(-1,4); c=len(xy)+np.arange(len(q))
    xy=np.vstack([xy,xy[q].mean(1)]); T=np.vstack([np.stack([q[:,i],q[:,(i+1)%4],c],1) for i in range(4)])
    a=xy[T]; s=np.cross(np.c_[a[:,1]-a[:,0],np.zeros(len(T))],np.c_[a[:,2]-a[:,0],np.zeros(len(T))])[:,2]; T[s<0]=T[s<0][:,[0,2,1]]
    return xy,T,N
def problema(geo,n):
    if geo=='pannello':
        g=np.linspace(0,1280.,n+1); X,Y=np.meshgrid(g,g,indexing='ij'); xy,T,N=griglia(X,Y,n,n)
        return xy,T,250.,N[:,0],N[:,-1],None,160e3
    ns,nr=16*n,n; th=np.linspace(np.pi,0,ns+1); r=np.linspace(1500.,1750.,nr+1); th,r=np.meshgrid(th,r,indexing='ij')
    xy,T,N=griglia(r*np.cos(th),r*np.sin(th),ns,nr); return xy,T,500.,N[0],N[-1],(N[:,-1],np.array([0,-.05])),None
def lati(T):
    d={}
    for t,(a,b,c) in enumerate(T):
        for i,j in ((0,1),(1,2),(2,0)):
            p,q=T[t][i],T[t][j]; d.setdefault((min(p,q),max(p,q)),[]).append((t,i,j) if p<q else (t,j,i))
    return d
def risolvi(P,q,A,b,K):
    s=clarabel.DefaultSettings(); s.verbose=False; s.max_threads=1 if hasattr(s,'max_threads') else None
    t=time.perf_counter(); x=clarabel.DefaultSolver(P,q,A.tocsc(),b,K,s).solve(); return x,time.perf_counter()-t
def psd(I,J,V,r0,c,seg,cost,n):
    pass
def tri_cono(idx,scala_xy,segno):
    """righe G,h: s = (tr, xx-yy, 2xy)*segno in SOC(3); idx (m,3) colonne xx,yy,xy; scala_xy: 1 se tensione, .5 se gamma"""
    m=len(idx); r=np.arange(m)*3; I=np.r_[r,r,r+1,r+1,r+2]; J=np.r_[idx[:,0],idx[:,1],idx[:,0],idx[:,1],idx[:,2]]
    V=-segno*np.r_[np.ones(2*m),np.ones(m),-np.ones(m),2*scala_xy*np.ones(m)]
    return I,J,V
def statico(geo,n,fc=None,c0=1e-3):
    t0=time.perf_counter(); xy,T,sp_,base,top,car,N=problema(geo,n); nt=len(T); nv=9*nt; S=lambda t,k:9*t+3*k
    B,TP=set(base.tolist()),set(top.tolist()); I=[];J=[];V=[];b=[]; q=np.zeros(nv); sN=np.zeros(nv); ext=set(car[0].tolist()) if car else set()
    L=lati(T); r=0
    def traz(t,k,nx,ny): c=S(t,k); return ((c,nx),(c+2,ny)),((c+1,ny),(c+2,nx))
    for (p,s),v in L.items():
        e=xy[s]-xy[p]; l=np.hypot(*e); nn=np.array([e[1],-e[0]])/l
        if len(v)==1:
            if p in B and s in B: continue
            t,i,j=v[0]; cen=xy[T[t]].mean(0)
            if nn@(cen-xy[p])>0: nn=-nn
            if p in TP and s in TP:       # risultante sulla testa/imposta mobile
                for k in (i,j):
                    for D,C in zip(traz(t,k,*nn),(q,sN)):
                        for c,x in D: C[c]+=x*l/2*sp_
                continue
            g=car[1] if car and p in ext and s in ext else np.zeros(2)
            for k in (i,j):
                for d,D in enumerate(traz(t,k,*nn)):
                    for c,x in D: I.append(r);J.append(c);V.append(x)
                    b.append(g[d]); r+=1
        else:
            (t,i,j),(u,h,k)=v
            for x1,x2 in ((i,h),(j,k)):
                for D,E in zip(traz(t,x1,*nn),traz(u,x2,*nn)):
                    for c,x in D: I.append(r);J.append(c);V.append(x)
                    for c,x in E: I.append(r);J.append(c);V.append(-x)
                    b.append(0.); r+=1
    # equilibrio interno: div sigma = 0
    X=xy[T]; e1=X[:,1]-X[:,0]; e2=X[:,2]-X[:,0]; A2=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; h=np.sqrt(abs(A2))
    gx=np.stack([X[:,1,1]-X[:,2,1],X[:,2,1]-X[:,0,1],X[:,0,1]-X[:,1,1]],1)/A2[:,None]*h[:,None]
    gy=np.stack([X[:,2,0]-X[:,1,0],X[:,0,0]-X[:,2,0],X[:,1,0]-X[:,0,0]],1)/A2[:,None]*h[:,None]
    a=np.arange(nt)
    I=[np.array(I)];J=[np.array(J)];V=[np.array(V)]
    for k in range(3):
        c=9*a+3*k; I+=[r+2*a,r+2*a,r+2*a+1,r+2*a+1]; J+=[c,c+2,c+1,c+2]; V+=[gx[:,k],gy[:,k],gy[:,k],gx[:,k]]
    b=np.r_[b,np.zeros(2*nt)]; r+=2*nt; Sg=1e3
    if N: I.append(np.full(nv,r));J.append(np.arange(nv));V.append(sN/Sg); b=np.r_[b,-N/Sg]; r+=1
    Aeq=sp.csr_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),(r,nv)); neq=r
    idx=np.arange(nv).reshape(-1,3); G=[sp.csr_matrix((lambda z:(z[2],(z[0],z[1])))(tri_cono(idx,1.,-1.)),(nv,nv))]; z=np.zeros(nv); z[::3]=2*c0; h_=[z]; K=[clarabel.ZeroConeT(neq)]+[clarabel.SecondOrderConeT(3)]*(nv//3)
    if fc:
        G.append(sp.csr_matrix((lambda z:(z[2],(z[0],z[1])))(tri_cono(idx,1.,1.)),(nv,nv))); z=np.zeros(nv); z[::3]=2*fc; h_.append(z); K+=[clarabel.SecondOrderConeT(3)]*(nv//3)
    x,ts=risolvi(sp.csc_matrix((nv,nv)),-q/Sg,sp.vstack([Aeq]+G),np.r_[b,np.concatenate(h_)],K)
    return -x.obj_val*Sg,-x.obj_val_dual*Sg,str(x.status),x.iterations,nv,time.perf_counter()-t0,ts
def cinematico(geo,n,fc=None):
    t0=time.perf_counter(); xy,T,sp_,base,top,car,N=problema(geo,n); nt=len(T); L=lati(T); nn=len(xy)
    lk=list(L); pos={k:nn+i for i,k in enumerate(lk)}; ng=nn+len(lk)
    con=np.array([[*t]+[pos[min(t[i],t[j]),max(t[i],t[j])] for i,j in ((0,1),(1,2),(2,0))] for t in T.tolist()])
    B,TP=set(base.tolist()),set(top.tolist()); inB=np.zeros(ng,bool); inT=inB.copy(); inB[base]=True; inT[top]=True
    for i,(p,s) in enumerate(lk):
        if len(L[p,s])==1: inB[nn+i]=p in B and s in B; inT[nn+i]=p in TP and s in TP
    lib=~(inB|inT); g=np.full((ng,2),-1); g[lib]=np.arange(2*lib.sum()).reshape(-1,2); nu=2*lib.sum(); cost=np.zeros(nu+1); u0=np.zeros((ng,2)); u0[inT,0]=1.
    Lc=1000.
    if N: g[inT,1]=nu; cost[nu]=N; nu+=1
    cost=cost[:nu]; c0=0.
    if car:
        E=set(car[0].tolist())
        for i,(p,s) in enumerate(lk):
            if len(L[p,s])==1 and p in E and s in E:
                l=np.linalg.norm(xy[p]-xy[s])*sp_
                for v,w in ((p,1/6),(s,1/6),(nn+i,2/3)):
                    if g[v,1]>=0: cost[g[v,1]]-=w*l*car[1][1]
    X=xy[T]; A2=np.cross(np.c_[X[:,1]-X[:,0],np.zeros(nt)],np.c_[X[:,2]-X[:,0],np.zeros(nt)])[:,2]
    gl=np.stack([np.stack([X[:,1,1]-X[:,2,1],X[:,2,1]-X[:,0,1],X[:,0,1]-X[:,1,1]],1),np.stack([X[:,2,0]-X[:,1,0],X[:,0,0]-X[:,2,0],X[:,1,0]-X[:,0,0]],1)],2)/A2[:,None,None]
    I=[];J=[];V=[];h=np.zeros(9*nt)
    for k in range(3):
        l=np.eye(3)[k]
        for m in range(6):
            if m<3: dN=(4*l[m]-1)*gl[:,m]
            else: i,j=((0,1),(1,2),(2,0))[m-3]; dN=4*(l[i]*gl[:,j]+l[j]*gl[:,i])
            dN=dN*Lc
            for d in range(2):
                col=g[con[:,m],d]; uu=u0[con[:,m],d]*(col<0)
                for riga,x in (((0,dN[:,0]),(2,dN[:,1]/2)) if d==0 else ((1,dN[:,1]),(2,dN[:,0]/2))):
                    R=9*np.arange(nt)+3*k+riga; o=col>=0; I.append(R[o]);J.append(col[o]);V.append(x[o]); np.add.at(h,R,x*uu)
    E=sp.csr_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),(9*nt,nu)); m=9*nt
    z=tri_cono(np.arange(m).reshape(-1,3),1.,1.); M=sp.csr_matrix((z[2],(z[0],z[1])),(m,m)); Sg=1e3
    if fc is None: A=M@E; b=-M@h; q=cost/Sg; K=[clarabel.SecondOrderConeT(3)]*(m//3)
    else:       # eps+em >=0, em>=0, dissipazione fc tr(em)
        A=sp.bmat([[M@E,M],[None,M]]); b=np.r_[-M@h,np.zeros(m)]
        w=np.repeat(A2/2*sp_/3/Lc,3)*fc; ce=np.zeros(m); ce[0::3]=w; ce[1::3]=w; q=np.r_[cost,ce]/Sg; K=[clarabel.SecondOrderConeT(3)]*(2*m//3)
    x,ts=risolvi(sp.csc_matrix((len(q),)*2),q,A,b,K)
    return x.obj_val*Sg,x.obj_val_dual*Sg,str(x.status),x.iterations,len(q),time.perf_counter()-t0,ts
if __name__=='__main__':
    import sys; geo=sys.argv[1]
    for n in map(int,sys.argv[3:]):
        fc=float(sys.argv[2]) or None
        a=statico(geo,n,fc); print(geo,n,'fc',fc,'INF %.3f kN (duale %.3f) %s it %d var %d t %.2f (solver %.2f)'%(a[0]/1e3,a[1]/1e3,*a[2:]),flush=True)
        a=cinematico(geo,n,fc); print(geo,n,'fc',fc,'SUP %.3f kN (duale %.3f) %s it %d var %d t %.2f (solver %.2f)'%(a[0]/1e3,a[1]/1e3,*a[2:]),flush=True)
