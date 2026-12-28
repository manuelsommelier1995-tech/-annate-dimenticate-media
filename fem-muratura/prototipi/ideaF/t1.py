from fela import *
import fela,itertools
B,H,n=1.,10.,16
f=Fela(rett(n,10*n),1/n,'LB')
b=f.b0+f.H@TH0
for reg,tol,eq in ((1e-8,1e-5,True),(1e-7,1e-5,True),(1e-6,1e-5,True),(1e-8,1e-5,False),(1e-7,1e-5,False)):
    S=clarabel.DefaultSettings();S.verbose=False;S.max_threads=1
    S.tol_gap_rel=S.tol_gap_abs=S.tol_feas=tol;S.static_regularization_constant=reg;S.equilibrate_enable=eq
    t=time.time();r=clarabel.DefaultSolver(sp.csc_matrix((f.nv,f.nv)),f.q,f.M,b,f.cones,S).solve()
    print(reg,tol,eq,r.status,r.iterations,r.x[-1],r.r_prim,r.r_dual,round(time.time()-t,1),flush=True)
