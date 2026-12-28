import sys; from salti import *
geo=sys.argv[1]
l,dl=GEO[geo]; x=griglia(geo)
nr,fr,N={'pannello':(128,'pannello_128_pardiso_0_1.4_latiNone',32),'pilastro':(24,'pilastro_24_pardiso_0_0.9_latiNone',8),'arco':(16,'arco_16_pardiso_0_1_latiNone',4)}[geo]
z=np.load(f'rif/{fr}.npz'); h=z['hist']; iv=[np.argmin(abs(h[:,0]-a)) for a in x]; VR=h[iv,1]; DR=z['d'][-1]; DM=z['d'][iv[len(iv)//2-1]]; xm=round(x[len(x)//2-1],6)
def eV(v): e=abs(v/VR-1); e=e[1:] if geo!='arco' else abs(v-VR)/abs(VR).max(); return f'V max {e.max():6.2%} fin {e[-1]:6.2%}'
def eD(d,n): return f'D(rada/fitta) {errD(d,geo,n,DR,nr,N):.3f}/{errD(d,geo,n,DR,nr,nr):.3f}'
C={}
def pieno(n):
    if n not in C:
        C[n]=An(geo,n).run(l,dl); c=C[n]
        print(f'PIENO n={n} t={c.time:.2f} its={c.its} {eV(c.curva(x))} {eD(c.storia_d[-1],n)}',flush=True)
    return C[n]
def rich(va,na,vb,nb,p=2): q=(nb/na)**p; return (q*vb-va)/(q-1)
if __name__=='__main__':
  coppie=[tuple(map(int,s.split('-'))) for s in sys.argv[2].split(',')]; Ks=list(map(int,sys.argv[3].split(','))); tols=list(map(float,sys.argv[4].split(',')))
  for a,b in coppie:
    ca=pieno(a)
    for K in Ks:
      for tol in tols:
        for g in (True,False):
          try: f=salti(ca,geo,b,K,tol,g)
          except Exception as e: print(f'  {a}->{b} K={K} tol={tol:g} guida={g}: KO {e}',flush=True); continue
          v=curva_corretta(ca,f,x)
          print(f'  {a}->{b} K={K} tol={tol:g} guida={g!s:5} t={f.tempo:.2f} (+rada {ca.time+f.tempo:.2f}) its={f.its} ko={f.salti_ko} {eV(v)} | Rich {eV(rich(ca.curva(x),a,v,b))} | {eD(f.storia_d[-1],b)}',flush=True)
  for a,b in coppie:
    if b<=(64 if geo=='pannello' else 16):
        cb=pieno(b); print(f'  Rich pieno {a}+{b} t={C[a].time+cb.time:.2f} {eV(rich(C[a].curva(x),a,cb.curva(x),b))}',flush=True)
