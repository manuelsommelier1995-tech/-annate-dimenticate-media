import numpy as np
from fela import *
print('1) schiacciamento per peso proprio, esatto lam=fc/(gamma H)=',2500/(18*4))
for n in (1,2,4):
    r=[Fela(rett(n,2*n) ,2/n,k,mode='peso').solve(TH0)[0] for k in('LB','UB')];print(n,r)
print('2) mensola snella B=1 H=10, sisma')
B,H=1.,10.;ft,fc=60.,2500.
# sezione plastica: N=gamma B H = fc*x - ft*(B-x)
N=18*B*H;x=(N+ft*B)/(fc+ft);M=fc*x*(B/2-x/2)+ft*(B-x)*(x/2);print('esatto trave',M/(18*B*H*H/2))
for n in (2,4,8,16):
    r=[]
    for k in('LB','UB'):
        f=Fela(rett(n,10*n),1/n,k);r+=[f.solve(TH0)[0],f.nv,f.it,round(f.t,2)]
    print(n,r,flush=True)
