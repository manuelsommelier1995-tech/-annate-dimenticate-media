"""Tolleranza (due giri di tempi) e dispersione di percorso: stessa mesh, passi/tolleranze diversi."""
import sys; from campi import *; from scale import camp
import prova as p; from prova import *
ns=list(map(int,sys.argv[2].split(','))); Nb={'pannello':32,'pilastro':8,'arco':4}[geo]
Ref=camp(geo,nr); L={}
for giro in (1,2):
  for tol in (1e-5,1e-4,1e-3):
    for n in ns:
      a=An(geo,n,tol).run(l,dl); q=dict(n=n,d=a.storia_d[-1].astype(float),w=fess(geo,n,a.u,a.storia_d[-1]))
      L[n,tol,1]=(a.curva(x),q,min(a.time,L.get((n,tol,1),(0,0,9e9))[2]),a.its)
      if giro==2:
        v,q,t,i=L[n,tol,1]; print(f'{geo} n={n} tol={tol:g} t={t:.2f} its={i} {eV(v)} d {diff(geo,q,Ref,"d",Nb):.3f} w {diff(geo,q,Ref,"w",Nb):.3f}')
    if giro==2:
        A,B=L[ns[0],tol,1],L[ns[1],tol,1]; print(f'   Rich {ns[0]}+{ns[1]} t={A[2]+B[2]:.2f} {eV(rich(A[0],ns[0],B[0],ns[1]))}',flush=True)
print('dispersione di percorso (stessa mesh, tol 1e-5, passi diversi) su griglia',Nb)
for n in ns[:2]:
  v0,q0=L[n,1e-5,1][:2]
  for m in (.5,2,3) :
    try: a=An(geo,n).run(int(l/(m*dl)+1e-6)*m*dl,m*dl); a.lam<l-1e-9 and a.passo(l)
    except Exception as e: print(n,m,'KO',e); continue
    q=dict(n=n,d=a.storia_d[-1].astype(float),w=fess(geo,n,a.u,a.storia_d[-1]))
    c=[k for k,xx in enumerate(x) if min(abs(np.array(a.hist)[:,0]-xx))<1e-6]; v=a.curva(x)
    sc=abs(v0).max() if geo=='arco' else abs(v0)[c]
    print(f'  n={n} dl x{m} its={a.its} lam={a.lam:.3f} V max {(abs(v-v0)[c]/sc).max():.2%} fin {abs(v[-1]/v0[-1]-1):.2%}  d {diff(geo,q,q0,"d",Nb):.3f} w {diff(geo,q,q0,"w",Nb):.3f}',flush=True)
