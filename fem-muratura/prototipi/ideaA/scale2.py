from scale import *
def ric(L):
    A=L[0]
    for d in L[1:]: A=np.kron(A,np.ones([p//q for p,q in zip(d.shape,A.shape)]))+d
    return A
M={}
print('errore L1 su griglia rada: b | Rich p=1 | Rich p=2 | media (a+b)/2 | Rich p=2 solo media globale | Rich*coerenza^4 || stima |a-b| / errore vero di b (efficacia), scala fine e scala N=4')
for geo,a,b,r,Nb in casi:
    for n in (a,b,r):
        if (geo,n) not in M: M[geo,n]=camp(geo,n)
    for q in 'wd':
        La,Lb,Lr=(livelli(M[geo,n][q],geo,n,Nb) for n in (a,b,r)); A,B,R=map(ric,(La,Lb,Lr))
        T1,T2=1/(b/a-1),1/((b/a)**2-1); lim=(lambda x:np.clip(x,0,1 if q=='d' else None))
        e=lambda x: abs(lim(x)-R).sum()/R.sum()
        g=ric([Lb[0]+T2*(Lb[0]-La[0])]+Lb[1:])
        c=ric([y+T2*max(0,(x*y).sum()/np.sqrt((x*x).sum()*(y*y).sum()))**4*(y-x) for x,y in zip(La,Lb)])
        A4,B4,R4=(su(M[geo,n][q],geo,n,4) for n in (a,b,r))
        print(f'{geo:9s}{a}+{b}->{r} {q}: {e(B):.3f} | {e(B+T1*(B-A)):.3f} | {e(B+T2*(B-A)):.3f} | {e((A+B)/2):.3f} | {e(g):.3f} | {e(c):.3f} || {abs(A-B).sum()/abs(B-R).sum():.2f} {abs(A4-B4).sum()/abs(B4-R4).sum():.2f}')
