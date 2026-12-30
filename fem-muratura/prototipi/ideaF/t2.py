from fela import *;from casi import *
for g in (facciata,sezione):
  for h in (1,.5,.25):
    z=g(h);th=np.tile(MED,z.max()+1)
    if h==1: print(z[::-1])
    for k in('LB','UB'):
        if h==.25 and k=='LB': continue
        f=Fela(z,h,k);l,c=f.solve(th);print(g.__name__,h,k,f.nv,f.it,round(f.t,2),l,(c[0]+c[1]@th),c[0],(c[1]*th).reshape(-1,3).round(3).tolist() if h==.5 else '',flush=True)
