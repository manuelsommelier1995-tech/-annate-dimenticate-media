"""Corpo elastico fattorizzato UNA volta + poche fessure coesive a geometria libera (Heaviside spostata su Q8),
condensate sulle sole aperture; il passo di carico e' deciso dagli eventi (resistenza raggiunta)."""
import os
for v in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ.setdefault(v,'1')
import numpy as np, scipy.sparse as sp, scipy.linalg as la, time
from scipy.sparse.linalg import splu
XI=np.array([[-1,-1],[1,-1],[1,1],[-1,1],[0,-1],[1,0],[0,1],[-1,0.]])
LATI=[(0,1),(1,2),(2,3),(3,0)]
def q8(x,y):
    N=[];Dx=[];Dy=[]
    for a,b in XI[:4]:
        N.append((1+a*x)*(1+b*y)*(a*x+b*y-1)/4); Dx.append(a*(1+b*y)*(2*a*x+b*y)/4); Dy.append(b*(1+a*x)*(2*b*y+a*x)/4)
    for a,b in XI[4:]:
        if a==0: N.append((1-x*x)*(1+b*y)/2); Dx.append(-x*(1+b*y)); Dy.append(b*(1-x*x)/2)
        else: N.append((1-y*y)*(1+a*x)/2); Dx.append(a*(1-y*y)/2); Dy.append(-y*(1+a*x))
    return np.array(N),np.array([Dx,Dy])
def q4(x,y):
    a,b=XI[:4].T; return (1+a*x)*(1+b*y)/4,np.array([a*(1+b*y)/4,b*(1+a*x)/4])
g3=np.sqrt(.6); G3=[(-g3,5/9),(0.,8/9),(g3,5/9)]
_a=(.445948490915965,.091576213509771); _w=(.111690794839005,.054975871827661)
TRI=[(p,q,w) for a,w in zip(_a,_w) for p,q in ((a,a),(1-2*a,a),(a,1-2*a))]
G2=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])/np.sqrt(3)
def bm(G):
    B=np.zeros((3,2*G.shape[1])); B[0,0::2]=G[0]; B[1,1::2]=G[1]; B[2,0::2]=G[1]; B[2,1::2]=G[0]; return B
class Struttura:
    """X(i,j) griglia dei vertici (ns+1,nr+1,2) data da mappa f(s,r); fissi: insieme dei lati a spostamento assegnato"""
    def __init__(s,caso,n,E=1500.,nu=.2):
        s.caso=caso
        if caso=='arco': ns,nr=n; f=lambda a,b:((1500+250*b)*np.cos(np.pi*(1-a)),(1500+250*b)*np.sin(np.pi*(1-a))); s.t=500.
        else: ns,nr=n; f=lambda a,b:(1280*a,1280*b); s.t=250.
        num=-np.ones((2*ns+1,2*nr+1),int); pts=[]
        for i in range(2*ns+1):
            for j in range(2*nr+1):
                if i%2 and j%2: continue
                num[i,j]=len(pts); pts.append(f(i/2/ns,j/2/nr))
        s.xy=np.array(pts); el=[]
        for i in range(0,2*ns,2):
            for j in range(0,2*nr,2): el.append([num[i,j],num[i+2,j],num[i+2,j+2],num[i,j+2],num[i+1,j],num[i+2,j+1],num[i+1,j+2],num[i,j+1]])
        s.el=np.array(el); ne=len(el); nn=len(pts)
        X=s.xy[s.el[0]]; 
        if np.linalg.det(q8(0,0)[1]@X)<0: s.el=s.el[:,[0,3,2,1,7,6,5,4]]
        if caso=='arco': fix=np.r_[num[0],num[-1]]; mob=num[-1]; car=num[:,-1]
        else: fix=num[:,0]; mob=num[:,-1]; car=None
        fix=fix[fix>=0]; mob=mob[mob>=0]; s.D=E/(1-nu**2)*np.array([[1,nu,0],[nu,1,0],[0,0,(1-nu)/2]])
        lib=np.ones(2*nn,bool); lib[2*fix]=lib[2*fix+1]=False
        if caso!='arco': lib[2*mob]=lib[2*mob+1]=False
        g=np.full(2*nn,-1); g[lib]=np.arange(lib.sum()); nd=lib.sum()
        if caso!='arco': g[2*mob+1]=nd; nd+=1
        s.g,s.nd=g,nd; s.ui=np.zeros(2*nn); s.ui[2*mob]=1.
        s.fs=np.zeros(nd)
        if caso!='arco': s.fs[-1]=-.5*1280*s.t
        else:
            c=num[:,-1]
            for k in range(0,2*ns,2):
                e=s.xy[c[[k,k+1,k+2]]]
                for x,w in G3:
                    N=np.array([x*(x-1)/2,1-x*x,x*(x+1)/2]); d=np.array([x-.5,-2*x,x+.5])@e
                    for q in range(3):
                        z=g[2*c[k+q]+1]
                        if z>=0: s.fs[z]-=.05*s.t*w*np.hypot(*d)*N[q]
        s.ed=np.stack([2*s.el,2*s.el+1],2).reshape(ne,16)
        Ke=np.zeros((ne,16,16))
        for x,w in G3:
            for y,v in G3:
                for e,(B,dt) in enumerate(s.Bq(range(ne),x,y)): Ke[e]+=B.T@s.D@B*dt*w*v*s.t
        I=np.repeat(s.ed,16,1).ravel(); J=np.tile(s.ed,(1,16)).ravel(); K=sp.csr_matrix((Ke.ravel(),(I,J)),(2*nn,2*nn))
        s.P=sp.csr_matrix((np.ones((g>=0).sum()),(np.flatnonzero(g>=0),g[g>=0])),(2*nn,nd)); s.K=K
        s.lu=splu((s.P.T@K@s.P).tocsc()); s.Kp=K@s.ui
        s.u0=np.array([s.P@s.lu.solve(s.fs), s.ui-s.P@s.lu.solve(s.P.T@s.Kp)]).T   # risposta a peso e a spostamento unitari
        s.Bg=np.zeros((ne,4,3,16))
        for k,(x,y) in enumerate(G2):
            for e,(B,dt) in enumerate(s.Bq(range(ne),x,y)): s.Bg[e,k]=s.D@B
        s.xg=np.stack([q8(x,y)[0]@s.xy[s.el] for x,y in G2],1)
        s.lato={}
        for e in range(ne):
            for k,(a,b) in enumerate(LATI): s.lato.setdefault(tuple(sorted((s.el[e,a],s.el[e,b]))),[]).append((e,k))
        F=set(fix.tolist())|(set(mob.tolist()) if caso!='arco' else set())
        s.vinc={k for k in s.lato if k[0] in F and k[1] in F and len(s.lato[k])==1}
        s.hel=np.sqrt([sum(dt for _,dt in [s.Bq([e],0,0)[0]])*4 for e in range(ne)])
    def Bq(s,es,x,y):
        _,d=q8(x,y); o=[]
        for e in es: J=d@s.xy[s.el[e]]; o.append((bm(np.linalg.solve(J,d)),np.linalg.det(J)))
        return o
def interp(p):  # estrapolazione bilineare dai 4 punti 2x2
    return q4(*(np.asarray(p)*np.sqrt(3)))[0]
def spezza(Q,p,n):
    out=[]
    for sg in (1,-1):
        P=[]
        for i in range(len(Q)):
            a,b=Q[i],Q[(i+1)%len(Q)]; da,db=sg*(a-p)@n,sg*(b-p)@n
            if da>=0: P.append(a)
            if da*db<0: P.append(a+(b-a)*da/(da-db))
        if len(P)>2: out.append(np.array(P))
    return out
class Modello:
    def __init__(s,S,ft=.10,Gf=.02,Kp=200.,amb=80.,dist=125.,verbose=False):
        s.S,s.ft,s.Gf,s.Kn=S,ft,Gf,Kp; s.amb=amb; s.v=verbose; s.dist=dist
        s.w0=ft/Kp; s.wf=Gf/ft-s.w0/2           # esponenziale, area = Gf
        s.fess=[]; s.segs={}; s.spec={}                     # elemento -> (fessura, p, q in parametrico)
        s.dof={}; s.Kua=np.zeros((2*len(S.xy),0)); s.Z=s.Kua.copy(); s.na=0
        s.a=np.zeros(0); s.kap=np.zeros(0); s.ce={}; s.carico=np.zeros(2); s.st=dict(newton=0,eventi=0,retro=0,nonconv=0)
        s.hist=[]; s.sig0=np.einsum('ekij,ejc->ekic',S.Bg,S.u0[S.ed]); s.ms=np.zeros((len(S.el),4,3,0)); s.W=0.
        s.ip=[]; s.cache=None
    # ---- geometria
    def fis(s,e,p): return q8(*p)[0]@s.S.xy[s.S.el[e]]
    def par_dir(s,e,p,d): J=q8(*p)[1]@s.S.xy[s.S.el[e]]; z=np.linalg.solve(J.T,d); return z/np.linalg.norm(z)
    def esci(s,p,z,kin=None):
        best=None
        for k,(ax,val) in enumerate(((1,-1),(0,1),(1,1),(0,-1))):
            if k==kin or abs(z[ax])<1e-12: continue
            t=(val-p[ax])/z[ax]
            if t>1e-9 and (best is None or t<best[0]): best=(t,k)
        if best is None: return None
        t,k=best; q=p+t*z; o=1-(1,0,1,0)[k]; o=0 if k in (0,2) else 1; q[o]=np.clip(q[o],-.9,.9); return q,k
    def vicino(s,e,k,q):
        S=s.S; a,b=LATI[k]; key=tuple(sorted((S.el[e,a],S.el[e,b])))
        for f,m in S.lato[key]:
            if f!=e:
                c,d=LATI[m]; o=0 if k in (0,2) else 1; t=(q[o]-XI[a][o])/(XI[b][o]-XI[a][o])
                if S.el[e,a]!=S.el[f,c]: t=1-t
                return f,m,XI[c]+t*(XI[d]-XI[c]),key
        return None,None,None,key
    def pt(s,k,x): a,b=LATI[k]; p=(XI[a]+XI[b])/2.; p[0 if k in (0,2) else 1]=x; return p
    # ---- campi
    def sig(s,a,c): return s.sig0@c+(s.ms@a if len(a) else 0)
    @staticmethod
    def s1(t):
        c=(t[...,0]+t[...,1])/2; R=np.hypot((t[...,0]-t[...,1])/2,t[...,2]); return c+R
    @staticmethod
    def dirf(t): th=.5*np.arctan2(2*t[2],t[0]-t[1]); return np.array([-np.sin(th),np.cos(th)])  # tangente alla fessura
    def assembla(s):
        """ricostruisce i gdl di fessura; ricalcola solo le colonne cambiate"""
        S=s.S; dof={}; s.cache=None
        for c,f in enumerate(s.fess):
            tip=set()
            for m in (0,1):
                if f['punta'][m] is not None: tip|=set(f['punta'][m]['key'])
            for e in f['el']:
                for i in range(4):
                    v=S.el[e,i]
                    if v not in tip: dof.setdefault((c,v),len(dof))
        s.specifiche(); n=2*len(dof); Kaa=np.zeros((n,n)); s.ip=[]; col=[{} for _ in dof]
        for e in s.spec:
            d=s.elem(e); g=[];L=[]
            for w,c in enumerate(d['cs']):
                for i in range(4):
                    j=dof.get((c,S.el[e,i]))
                    if j is not None: g+=[2*j,2*j+1]; L+=[8*w+2*i,8*w+2*i+1]; col[j][e]=(8*w+2*i,d['id'])
            if not g: continue
            g=np.array(g); L=np.array(L); Kaa[np.ix_(g,g)]+=d['Kaa'][np.ix_(L,L)]
            for N,c,w,x in d['ip']: s.ip.append((g,N[:,L],w,c,e,x))
        Kua=np.zeros((2*len(S.xy),n)); Z=np.zeros_like(Kua); ms=np.zeros((len(S.el),4,3,n)); a=np.zeros(n); rif=[]
        inv=s.firma if hasattr(s,'firma') else {}
        s.firma={}
        for k,j in dof.items():
            fm=tuple(sorted((e,x[1]) for e,x in col[j].items())); s.firma[k]=fm
            if k in s.dof:
                q=s.dof[k]; a[2*j:2*j+2]=s.a[2*q:2*q+2]
                if inv.get(k)==fm:
                    Kua[:,2*j:2*j+2]=s.Kua[:,2*q:2*q+2]; Z[:,2*j:2*j+2]=s.Z[:,2*q:2*q+2]; ms[...,2*j:2*j+2]=s.ms[...,2*q:2*q+2]; continue
            for e,(i,_) in col[j].items(): Kua[S.ed[e],2*j:2*j+2]+=s.elem(e)['Kua'][:,i:i+2]
            rif+=[2*j,2*j+1]
        if rif:
            Z[:,rif]=-(S.P@S.lu.solve(np.asarray(S.P.T@Kua[:,rif]))); ms[...,rif]=np.einsum('ekij,ejc->ekic',S.Bg,Z[S.ed][:,:,rif])
        s.st['retro']+=len(rif)
        s_old,C_old=s.dof,getattr(s,'C',None)
        s.Kua,s.Z,s.ms,s.dof,s.na=Kua,Z,ms,dof,n; 
        if n:
            A=np.zeros((n,n)); ol=[(2*j,2*s_old[k]) for k,j in dof.items() if k in s_old and 2*j not in set(rif)]
            if ol:
                I=np.array(ol); i1=np.stack([I[:,0],I[:,0]+1],1).ravel(); i2=np.stack([I[:,1],I[:,1]+1],1).ravel(); A[np.ix_(i1,i1)]=C_old[np.ix_(i2,i2)]
            if rif: B=np.asarray(sp.csr_matrix(Kua[:,rif]).T@Z); A[rif]=B; A[:,rif]=B.T
            s.C=A; A=A+Kaa
        else: A=np.zeros((0,0)); s.C=A
        s.A=(A+A.T)/2; s.q=Kua.T@S.u0
        s.scala=np.sqrt(np.diag(Kaa)+1e-9)
        # stato ai punti d'interfaccia
        old=getattr(s,'kd',{}); key=[(x[3],x[4],tuple(x[5])) for x in s.ip]; gr={}
        for k,v in old.items(): gr.setdefault(k[:2],[]).append((k[2],v))
        s.kap=np.array([old[k] if k in old else min(((x[0]-k[2][0])**2+(x[1]-k[2][1])**2,v) for x,v in gr[k[:2]])[1] if k[:2] in gr else 0. for k in key]); s.kd=dict(zip(key,s.kap)); s.key=key
        m=len(s.ip); s.wp=np.array([x[2] for x in s.ip]); W=max([len(x[0]) for x in s.ip],default=1); s.G=np.zeros((m,W),int); s.NN=np.zeros((m,2,W))
        for r,(g,N,w,*_) in enumerate(s.ip): s.G[r,:len(g)]=g; s.NN[r,:,:len(g)]=N
        s.J=sp.csr_matrix((s.NN.ravel(),(np.repeat(np.arange(2*m),W),np.repeat(s.G,2,0).ravel())),(2*m,n)); s.JT=s.J.T.tocsr()
        s.HI=(np.repeat(s.G,W,1)*n+np.tile(s.G,(1,W))).ravel(); s.a=a
    def specifiche(s):
        """per ogni elemento e fessura la funzione a gradino: retta propria (o costante) limitata a un lato della fessura su cui si innesta"""
        nrm=lambda g:np.array([-(g['q']-g['p'])[1],(g['q']-g['p'])[0]])
        sp_={e:{g['c']:[(g['p'],nrm(g)),[]] for g in G} for e,G in s.segs.items()}
        for e,G in s.segs.items():
            for g in G:
                for cap in ('jp','jq'):
                    c2=g[cap]
                    if c2 is None: continue
                    g2=next(x for x in G if x['c']==c2); far=g['q'] if cap=='jp' else g['p']; n2=nrm(g2); lato=(far-g2['p'])@n2>0
                    sp_[e][g['c']][1].append((g2['p'],n2,lato)); L2=s.fess[c2]['el']; i0=L2.index(e); nodi=set(s.S.el[e,:4].tolist())
                    for dr,pt in ((1,g2['q']),(-1,g2['p'])):
                        v=float((pt-g['p'])@nrm(g)>0)
                        for k in (1,2,3):
                            i=i0+dr*k
                            if i<0 or i>=len(L2) or not nodi&set(s.S.el[L2[i],:4].tolist()): break
                            e2=L2[i]; h=next(x for x in s.segs[e2] if x['c']==c2); sp_[e2].setdefault(g['c'],[v,[]])[1].append((h['p'],nrm(h),lato))
        s.spec=sp_
    @staticmethod
    def f(sp1,x):
        b,lim=sp1
        for p,n,l in lim:
            if ((x-p)@n>0)!=l: return 0.
        return b if isinstance(b,float) else float((x-b[0])@b[1]>0)
    def elem(s,e):
        G=s.segs[e]; spe=s.spec[e]; cs=sorted(spe)
        idn=(tuple((g['c'],*np.round(g['p'],9),*np.round(g['q'],9),g['jp'],g['jq']) for g in G),tuple((c,spe[c][0] if isinstance(spe[c][0],float) else -1.,len(spe[c][1]),tuple(l[2] for l in spe[c][1])) for c in cs))
        if e in s.ce and s.ce[e]['id']==idn: return s.ce[e]
        S=s.S; X=S.xy[S.el[e]]; nc=len(cs); Kua=np.zeros((16,8*nc)); Kaa=np.zeros((8*nc,8*nc)); Fi=np.array([[s.f(spe[c],XI[i]) for i in range(4)] for c in cs])
        pol=[XI[:4].copy()]
        for g in G: pol=[y for P in pol for y in spezza(P,g['p'],np.array([-(g['q']-g['p'])[1],(g['q']-g['p'])[0]]))]
        for P in pol:
            cen=P.mean(0); H=np.array([s.f(spe[c],cen) for c in cs])
            for i in range(1,len(P)-1):
                a,b,cc=P[0],P[i],P[i+1]; ar=abs((b-a)[0]*(cc-a)[1]-(b-a)[1]*(cc-a)[0])
                if ar<1e-14: continue
                for l1,l2,w in TRI:
                    x=a+l1*(b-a)+l2*(cc-a); d=q8(*x)[1]; Jc=d@X; iJ=np.linalg.inv(Jc); B=bm(iJ@d); dN=iJ@q4(*x)[1]; Ba=np.hstack([bm(dN*(H[k]-Fi[k])) for k in range(nc)])
                    f=w*ar*np.linalg.det(Jc)*S.t; Kua+=B.T@S.D@Ba*f; Kaa+=Ba.T@S.D@Ba*f
        ip=[]
        for g in G:
            p,q=g['p'],g['q']; L2=(q-p)@(q-p); nn=np.array([-(q-p)[1],(q-p)[0]])/np.sqrt(L2); tt=[0.,1.]
            for h in G:
                for cap,z in (('jp',h['p']),('jq',h['q'])):
                    if h[cap]==g['c']: tt.append(float(np.clip((z-p)@(q-p)/L2,0,1)))
            tt=sorted(tt)
            for t0,t1 in zip(tt[:-1],tt[1:]):
                if t1-t0<1e-6: continue
                for x,w in G3:
                    z=p+((t0+t1)/2+x*(t1-t0)/2)*(q-p); T=(q-p)*(t1-t0)/2@(q8(*z)[1]@X); l=np.hypot(*T); T=T/l; n=np.array([-T[1],T[0]]); N4=q4(*z)[0]; N=np.zeros((2,8*nc))
                    for k,c in enumerate(cs):
                        j=s.f(spe[c],z+1e-7*nn)-s.f(spe[c],z-1e-7*nn)
                        if j: N[0,8*k:8*k+8:2]=j*N4*n[0]; N[0,8*k+1:8*k+8:2]=j*N4*n[1]; N[1,8*k:8*k+8:2]=j*N4*T[0]; N[1,8*k+1:8*k+8:2]=j*N4*T[1]
                    ip.append((N,g['c'],w*l*S.t,q8(*z)[0]@X))
        s.ce[e]=dict(cs=cs,Kua=Kua,Kaa=Kaa,ip=ip,id=idn); return s.ce[e]
    def campo(s,e,x,a,c):
        """spostamento e tensione veri in un punto (anche in elementi tagliati)"""
        S=s.S; U=S.u0[S.ed[e]]@c+(s.Z[S.ed[e]]@a if s.na else 0); N,d=q8(*x); X=S.xy[S.el[e]]; iJ=np.linalg.inv(d@X); u=N@U.reshape(8,2); ep=bm(iJ@d)@U
        N4,d4=q4(*x); d4=iJ@d4
        for c_,z in s.spec.get(e,{}).items() if s.na else ():
            h=s.f(z,np.asarray(x))
            for i in range(4):
                j=s.dof.get((c_,S.el[e,i]))
                if j is not None: q=(h-s.f(z,XI[i]))*a[2*j:2*j+2]; u=u+N4[i]*q; ep=ep+np.array([d4[0,i]*q[0],d4[1,i]*q[1],d4[1,i]*q[0]+d4[0,i]*q[1]])
        return u,S.D@ep
    # ---- legge coesiva
    def legge(s,W,kap):
        wn,wt=W[0::2],W[1::2]; wp=np.maximum(wn,0); m=np.hypot(wp,wt); k=np.maximum(kap,m); K=s.Kn
        d=np.where(k>s.w0,1-s.w0/np.maximum(k,s.w0)*np.exp(-(np.maximum(k,s.w0)-s.w0)/s.wf),0.)
        ts=np.stack([K*((1-d)*wp+np.minimum(wn,0)),K*(1-d)*wt],1)
        T=np.zeros((len(wn),2,2)); T[:,0,0]=np.where(wn>0,K*(1-d),K); T[:,1,1]=K*(1-d)
        c=(m>kap)&(m>s.w0); dd=(1-d)*(1/np.maximum(k,1e-30)+1/s.wf); v=np.stack([wp,wt],1)
        T[c]-=K*(dd[c]/m[c])[:,None,None]*v[c][:,:,None]*v[c][:,None,:]
        return ts,T,k,d
    def phi(s,W,kap):
        """potenziale d'interfaccia (incrementale, kap fissato)"""
        wn,wt=W[0::2],W[1::2]; m=np.hypot(np.maximum(wn,0),wt); K,w0,wf=s.Kn,s.w0,s.wf
        inv=lambda k:np.where(k<=w0,.5*K*k*k,.5*K*w0*w0+s.ft*wf*(1-np.exp(-(np.maximum(k,w0)-w0)/wf)))
        dk=np.where(kap>w0,w0/np.maximum(kap,w0)*np.exp(-(np.maximum(kap,w0)-w0)/wf),1.)
        return .5*K*np.minimum(wn,0)**2+np.where(m<=kap,.5*K*dk*m*m,.5*K*dk*kap**2+inv(m)-inv(kap))
    def newton(s,c,a0,maxit=150):
        """minimizza l'energia; se il modello tangente non e' convesso usa una direzione di discesa"""
        a=a0.copy()
        if not s.na: return a,s.kap,True,True
        b=s.q@c; D=s.scala; P=lambda a:.5*a@(s.A@a)+b@a+s.wp@s.phi(s.J@a,s.kap)
        def F(a):
            ts,T,k,d=s.legge(s.J@a,s.kap); return s.A@a+b+s.JT@(ts*s.wp[:,None]).ravel(),T,k
        R,T,k=F(a); r0=np.linalg.norm(b/D)+1e-9; e=P(a); I=np.arange(s.na)
        for it in range(maxit):
            r=np.linalg.norm(R/D)
            if r<1e-7*r0: return a,k,True,s.definita(T)
            s.st['newton']+=1; H=s.H(T)/D[:,None]/D; H[I,I]+=1e-10; mu=0.
            while True:
                try: L=la.cho_factor(H+mu*np.eye(s.na) if mu else H,check_finite=False); break
                except la.LinAlgError: mu=max(4*mu,1e-3)
            if mu: s.st['shift']=s.st.get('shift',0)+1
            da=-la.cho_solve(L,R/D,check_finite=False)/D; sl=R@da; f=1.
            while f>1e-6:
                an=a+f*da; en=P(an)
                if en<=e+1e-4*f*sl+1e-13*abs(e): break
                f/=2
            else:
                an=a+da; en=P(an)
            a,e=an,en; R,T,k=F(a)
        return a,k,r<1e-5*r0,False
    def H(s,T):
        n=s.na; b=s.NN.transpose(0,2,1)@(T*s.wp[:,None,None])@s.NN; return s.A+np.bincount(s.HI,b.ravel(),n*n).reshape(n,n)
    def definita(s,T):
        H=s.H(T); D=s.scala
        try: la.cholesky(H/D[:,None]/D+1e-9*np.eye(len(H)),check_finite=False); return True
        except la.LinAlgError: return False
    # ---- candidati
    def candidati(s,a,c):
        """(valore/ft, tipo, dati) punte e nuove fessure"""
        S=s.S; sg=s.sig(a,c); out=[]; vic=set()
        nd=set()
        for e in s.segs: nd|=set(S.el[e,:4].tolist())
        for q,f in enumerate(s.fess):
            for m in (0,1):
                t=f['punta'][m]
                if t is None or t['e'] is None: continue
                if t['e'] in s.segs:
                    p_=s.piano(q,m,t['d'])
                    if p_ is None: continue
                    out.append((s.s1(s.campo(t['e'],(t['p']+p_[0])/2,a,c)[1])/s.ft,'punta',(q,m)))
                else: out.append((s.s1(sg[t['e']].mean(0))/s.ft,'punta',(q,m)))
        if not hasattr(s,'sup'):
            s.sup=[(e,k,x) for key,l in S.lato.items() if len(l)==1 and key not in S.vinc for e,k in l for x in (-.8,-.4,0.,.4,.8)]
            s.pp=[s.pt(k,x) for e,k,x in s.sup]
            s.Es=np.array([interp(p) for p in s.pp]); s.ec=np.array([e for e,k,x in s.sup])
            s.xs=np.array([s.fis(e,p) for (e,k,x),p in zip(s.sup,s.pp)]); s.xc=np.array([s.fis(e,(0,0)) for e in range(len(S.el))])
        if s.cache: tocca,ts=s.cache
        else:
          crk=np.zeros(len(S.el),bool); crk[list(s.segs)]=True
          X=np.array([x[5] for x in s.ip]) if s.ip else np.zeros((0,2))
          tocca=crk.copy(); ts=crk[s.ec]
          if len(X):
            far=lambda Y:np.hypot(*(Y[:,None]-X[None]).transpose(2,0,1)).min(1)<s.dist
            tocca|=far(s.xc); ts=ts|far(s.xs)
          s.cache=(tocca,ts)
        s.tocca=tocca
        v=s.s1(np.einsum('nk,nkj->nj',s.Es,sg[s.ec]))/s.ft; w=s.s1(sg.mean(1))/s.ft
        for i in np.flatnonzero((v>.9)&~ts): out.append((v[i],'sup',s.sup[i]))
        for e in np.flatnonzero((w>.9)&~tocca): out.append((w[e]*.999,'int',e))
        return out,sg
    def media(s,sg,x,d=None):
        S=s.S; r=S.xg-x; w=np.exp(-2*(r**2).sum(2)/s.amb**2); 
        if d is not None: w=w*((r@d)>0)
        lib=np.ones(len(S.el)); lib[list(s.segs)]=0; w=w*lib[:,None]
        if w.sum()<1e-8: return None
        return np.einsum('ek,ekj->j',w,sg)/w.sum()
    def avanza(s,q,m,sg):
        S=s.S; f=s.fess[q]; t=f['punta'][m]; e=t['e']; x=s.fis(e,t['p']); M=s.media(sg,x,t['d']); M=sg[e].mean(0) if M is None else M
        d=s.dirf(M); d=d if d@t['d']>0 else -d
        ang=d@t['d']
        if ang<.5: d=t['d']                       # niente svolte oltre 60 gradi
        r=s.piano(q,m,d)
        if r is None: t['e']=None; return
        pq,k,c2=r; s.taglia(q,e,t['p'],pq,m,c2)
        if c2 is None: s.punta(q,m,e,k,pq,d)
        else: f['punta'][m]=None; s.st['innesti']=s.st.get('innesti',0)+1
    def taglia(s,q,e,p,pq,m,c2=None):
        s.segs.setdefault(e,[]).append(dict(c=q,p=p,q=pq,jp=None,jq=c2) if m else dict(c=q,p=pq,q=p,jp=c2,jq=None)); L=s.fess[q]['el']; L.append(e) if m else L.insert(0,e)
    def piano(s,q,m,d):
        """prossimo tratto: (fine, lato, fessura su cui si innesta) oppure None se non ammesso"""
        t=s.fess[q]['punta'][m]; e=t['e']; z=s.par_dir(e,t['p'],d); r=s.esci(t['p'],z,t['k'])
        if r is None: return None
        G=s.segs.get(e,[])
        if any(g['c']==q for g in G) or len(G)>2: return None
        hit=None; pq,k=r; v=pq-t['p']
        for g in G:
            w=g['q']-g['p']; dt=v[0]*w[1]-v[1]*w[0]
            if abs(dt)<1e-12: continue
            y=g['p']-t['p']; al=(y[0]*w[1]-y[1]*w[0])/dt; be=(y[0]*v[1]-y[1]*v[0])/dt
            if -1e-9<=al<=1 and 0<=be<=1 and (hit is None or al<hit[0]): hit=(al,g)
        pieno=lambda g:g['jp'] is None and g['jq'] is None
        if hit is None: return (pq,k,None) if len(G)==0 or (len(G)==1 and pieno(G[0])) else None
        al,g=hit
        if al<.02 or not pieno(g) or any(g['c'] not in (h['jp'],h['jq']) for h in G if h is not g): return None
        return t['p']+al*v,None,g['c']
    def punta(s,q,m,e,k,pq,d):
        f2,k2,p2,key=s.vicino(e,k,pq)
        if f2 is None and key not in s.S.vinc: s.fess[q]['punta'][m]=None          # sbocca su una superficie libera
        else: s.fess[q]['punta'][m]=dict(e=f2,k=k2,p=p2,key=key,d=d)
    def nuova(s,tipo,dat,sg):
        S=s.S; q=len(s.fess)
        if tipo=='sup':
            e,k,x=dat; a,b=LATI[k]; p=s.pt(k,x)
            x=s.fis(e,p); M=interp(p)@sg[e]; d=s.dirf(M); z=s.par_dir(e,p,d); inn=-(XI[a]+XI[b])/2
            if z@inn<0: z,d=-z,-d
            r=s.esci(p,z,k)
            if r is None: return
            s.fess.append(dict(el=[],punta=[None,None],nata=s.carico.copy(),x=x)); s.taglia(q,e,p,r[0],1); s.punta(q,1,e,r[1],r[0],d)
        else:
            x=s.fis(dat,(0,0)); v=s.s1(sg); v=np.where(s.tocca[:,None],0,v)          # massimo locale (mean-shift): posizione indipendente dagli elementi
            for _ in range(30):
                r=((S.xg-x)**2).sum(2); m=np.where(r<(2*s.amb)**2,v,0); w=np.exp(40*(m/m.max()-1))*(m>0)*np.exp(-2*r/(2*s.amb)**2); x=np.einsum('ek,ekj->j',w,S.xg)/w.sum()
            e=int(np.argmin(np.hypot(*(s.xc-x).T))); 
            if e in s.segs: e=dat; x=s.fis(e,(0,0))
            p=np.zeros(2)
            for _ in range(5): p=p+np.linalg.solve((q8(*p)[1]@S.xy[S.el[e]]).T,x-s.fis(e,p))
            p=np.clip(p,-.9,.9); M=s.media(sg,s.fis(e,p)); d=s.dirf(M); z=s.par_dir(e,p,d); r1=s.esci(p,z); r0=s.esci(p,-z)
            s.fess.append(dict(el=[],punta=[None,None],nata=s.carico.copy(),x=s.fis(e,p))); s.taglia(q,e,r0[0],r1[0],1); s.punta(q,1,e,r1[1],r1[0],d); s.punta(q,0,e,r0[1],r0[0],-d)
            for m in (0,1):
                t=s.fess[q]['punta'][m]
                if t and t['e'] is not None and t['e'] not in s.segs: s.avanza(q,m,sg)
    def vicino_sup(s,e,k,v):
        S=s.S; a,b=LATI[k]; o=0 if k in (0,2) else 1; c=a if XI[a][o]==v else b; n=S.el[e,c]
        for (e2,k2) in s.sup:
            if (e2,k2)!=(e,k) and n in (S.el[e2,LATI[k2][0]],S.el[e2,LATI[k2][1]]): return e2,k2
        return None
    # ---- percorso
    def reaz(s,a,c):
        U=s.S.u0@c+(s.Z@a if s.na else 0); return s.S.ui@(s.S.K@U+(s.Kua@a if s.na else 0))
    def prova(s,c):
        a0=s.a
        if hasattr(s,'da') and len(s.da)==len(s.a): pass
        a,k,ok,pd=s.newton(c,a0)
        if not ok: return None
        cand,sg=s.candidati(a,c); v=max([x[0] for x in cand],default=0.); return a,k,cand,sg,v,pd
    def percorri(s,c0,c1,dmax,tol=2e-3,maxev=4000,grp=.005):
        c0,c1=np.array(c0,float),np.array(c1,float); L=1.; t=0.; h=dmax; n0=s.st['eventi']
        r=s.prova(c0)
        while t<1-1e-12:
            t1=min(1.,t+h); c=c0+t1*(c1-c0); r=s.prova(c)
            if r is None:
                h/=2; s.st['nonconv']+=1
                if h<dmax*1e-4: raise RuntimeError(f'non converge a {c}')
                continue
            if r[4]>1+tol:            # evento prima della fine del passo: cerca il carico esatto
                lo,hi,vh=t,t1,r[4]; 
                rl=s.prova(c0+t*(c1-c0)); vl=rl[4] if rl else 0
                if rl and vl>1-tol: r,t1=rl,t
                else:
                    for _ in range(25):
                        x=lo+(hi-lo)*np.clip((1-vl)/(vh-vl),.05,.95); r=s.prova(c0+x*(c1-c0)); v=r[4] if r else 9.
                        if abs(v-1)<tol: break
                        if v>1: hi,vh=x,v
                        else: lo,vl=x,v
                    t1=x
                s.commit(r,c0+t1*(c1-c0)); t=t1
                for _ in range(400):  # cascata di eventi a carico fermo, sempre il peggiore
                    s.attiva(r,grp); s.assembla(); s.st['eventi']+=1
                    r=s.prova(s.carico)
                    if r is None: raise RuntimeError(f'evento senza equilibrio a {s.carico}')
                    if r[4]<1-tol/2 or s.st['eventi']-n0>maxev: break
                s.commit(r,s.carico)
            else: s.commit(r,c); t=t1; h=min(dmax,2*h)
    def attiva(s,r,grp):
        cand=sorted(r[2],key=lambda x:-x[0]); v0=cand[0][0]; pos=[]
        for v,tipo,d in cand:
            if v<v0*(1-grp) : break
            x=s.fis(s.fess[d[0]]['punta'][d[1]]['e'],(0,0)) if tipo=='punta' else s.fis(d[0] if tipo=='sup' else d,(0,0))
            if any(np.hypot(*(x-y))<max(300,s.dist) for y in pos): continue
            if tipo=='punta': 
                s.avanza(*d,r[3])
            else: s.nuova(tipo,d,r[3])
            pos.append(x)
    def commit(s,r,c):
        R0=s.hist[-1] if s.hist else (np.zeros(2),0.,0.)
        s.a,s.kap=r[0],np.array(r[1]); s.kd=dict(zip(s.key,s.kap)) if s.na else {}
        s.carico=np.array(c); V=s.reaz(s.a,s.carico); s.hist.append((s.carico.copy(),V,r[5] if s.na else True))
        if s.v: print(c,round(V/1e3,3),'fess',len(s.fess),'na',s.na,'max',round(r[4],3),'conv',r[5],flush=True)
    def curva(s): return np.array([(h[0][1],h[1]) for h in s.hist if h[0][0]>=1-1e-12])
    def aperture(s):
        W=(s.J@s.a)[0::2]; return [(f['x'],max(W[i] for i,x in enumerate(s.ip) if x[3]==q),sum(x[2] for x in s.ip if x[3]==q)/s.S.t) for q,f in enumerate(s.fess)]
    def residuo(s):
        """trazione oltre ft rimasta nel corpo: (massimo/ft, volume % oltre 1.05 ft)"""
        sg=s.s1(s.sig(s.a,s.carico).mean(1))/s.ft; lib=np.ones(len(sg),bool); lib[list(s.segs)]=False; v=s.S.hel**2
        return sg[lib].max(),100*v[lib&(sg>1.05)].sum()/v.sum()
def corri(caso,n,lam,passi=20,**k):
    t0=time.perf_counter(); S=Struttura(caso,n); t1=time.perf_counter(); M=Modello(S,**k); M.percorri((0,0),(1,0),.25); M.percorri((1,0),(1,lam),1/passi); M.t=(t1-t0,time.perf_counter()-t1); return M
if __name__=='__main__':
    import sys
    M=corri(sys.argv[1],(int(sys.argv[2]),int(sys.argv[3])),float(sys.argv[4]),int(sys.argv[5]),verbose=len(sys.argv)>6)
    print(M.st,'gdl elastici',M.S.nd,'incognite',M.na,'tempo',M.t); C=M.curva(); print(C[::max(1,len(C)//12)]); print(C[-1])
    for x in M.aperture(): print(np.round(x[0],0),'w %.4f L %.0f'%x[1:])
    print('residuo',M.residuo(),'non convessi',sum(not h[2] for h in M.hist),'/',len(M.hist))
