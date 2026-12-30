from biblio import *
for caso,L in (('facciata',(('UB',.5),('UB',.25),('LB',.25),('UB',.125))),('sezione',(('LB',.5),('UB',.5),('LB',.25),('UB',.25),('UB',.125),('LB',.125)))):
    for k,h in L:
        z=fine(globals()[caso],h);f=Fela(z,h,k);l=f.solve(np.tile(MED,z.max()+1))[0];print(caso,k,h,f.nv,f.it,'%.1fs'%f.t,round(l,4),flush=True)
