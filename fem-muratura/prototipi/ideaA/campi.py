"""Quanto convergono le fessure? d (danno) e w (deformazione di fessura, obiettiva rispetto alla mesh)
mediati a scala L/N; confronto anche fra gemelli sulla stessa mesh."""
import sys,pickle; from salti import *
def carica(geo,n,sol='pardiso',lati=None):
    lam={'pannello':'1.4','pilastro':'0.9','arco':'1'}[geo]
    z=np.load(f'rif/{geo}_{n}_{sol}_0_{lam}_lati{lati}.npz'); return z['u'],z['d'][-1]
def fess(geo,n,u,d):
    g,mat=crea(geo,n); m=g[0]; lam=GEO[geo][0]
    U=np.where(m.gdl>=0,u[np.maximum(m.gdl,0)],lam*g[2])
    eps=(m.B@U[m.edof][:,None,:,None])[...,0]; nv=eps.shape[-1]; s=eps.reshape(-1,nv)@mat.D
    if nv==3: s1=(s[:,0]+s[:,1])/2+np.hypot((s[:,0]-s[:,1])/2,s[:,2])
    else:
        T=np.empty((len(s),3,3)); i,j=mat.IV; T[:,i,j]=s; T[:,j,i]=s; s1=np.linalg.eigvalsh(T)[:,2]
    return d*np.maximum(s1,0).reshape(len(d),-1).mean(1)/mat.E
def campo(geo,n,**k): u,d=carica(geo,n,**k); return dict(n=n,d=d.astype(float),w=fess(geo,n,u,d))
def diff(geo,A,R,q,N): return errD(A[q],geo,A['n'],R[q],R['n'],N)
if __name__=='__main__':
    casi={'pannello':([32,64,96],128,('albero',None),(1,2,4,8,16,32)),'pilastro':([8,12,16,20],24,('albero',0.0),(1,2,4,8)),'arco':([8],16,('albero',None),(1,2,4,8))}
    for geo,(ns,nr,gem,sc) in casi.items():
        R=campo(geo,nr); print(geo,'scale',sc)
        for n in ns:
            if geo=='arco':
                s=pickle.load(open(f'rif_arco_{n}.pkl','rb'))['stati'][1.0]; A=dict(n=n,d=s[2].astype(float),w=fess(geo,n,s[0],s[2]))
            else: A=campo(geo,n)
            for q in 'dw': print(f'  {n} vs {nr} {q}:',' '.join(f'{diff(geo,A,R,q,N):.3f}' for N in sc))
        A=campo(geo,nr,sol=gem[0],lati=gem[1])
        for q in 'dw': print(f'  gemello {nr} {gem} {q}:',' '.join(f'{diff(geo,A,R,q,N):.3f}' for N in sc),flush=True)
