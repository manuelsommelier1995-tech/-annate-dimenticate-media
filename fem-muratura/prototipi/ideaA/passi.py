"""FEM da solo con passi larghi/tolleranza lasca (controllo) e con curva guidata dalla mesh rada (rapporto)."""
import sys; from prova import *
import prova as p
b=list(map(int,sys.argv[2].split(','))); a=int(sys.argv[3]); fatt=list(map(int,sys.argv[4].split(','))); tols=[1e-5,1e-3]
ca=min((An(geo,a).run(l,dl) for _ in range(2)),key=lambda q:q.time); print(f'{geo} rada {a} t={ca.time:.2f} its={ca.its} {eV(ca.curva(x))}',flush=True)
for n in b:
  for m in fatt:
    for tol in tols:
      try:
        f=An(geo,n,tol)
        f.carico_iniziale_=0; lim=round(l/dl)//m*m*dl
        f.run(lim,m*dl)
        if lim<l-1e-9:
            t0=time.perf_counter(); assert f.passo(l); f.time+=time.perf_counter()-t0
      except Exception as e: print(f'  n={n} passo x{m} tol={tol:g} KO {e}',flush=True); continue
      hh=np.array(f.hist); hh=hh[hh[:,0]>0] if geo!='arco' else hh
      ks=np.array([k for k in range(len(hh)) if k==len(hh)-1 or hh[k+1,0]-hh[k,0]>1e-9]); hh=hh[ks]
      x0=np.r_[0,hh[:,0]] if geo!='arco' else hh[:,0]; y0=np.r_[0,hh[:,1]] if geo!='arco' else hh[:,1]
      sola=PchipInterpolator(x0,y0)(x); g=curva_corretta(ca,f,x)
      print(f'  n={n} passo x{m} tol={tol:g} t={f.time:.2f} its={f.its} tagli={f.tagli} | sola {eV(sola)} | rapporto {eV(g)} | Rich {eV(rich(ca.curva(x),a,g,n))} (t tot {ca.time+f.time:.2f}) | {eD(f.storia_d[-1],n)}',flush=True)
