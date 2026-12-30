from pan import *
for t in ('conci','grad'):
    R=corri(t,128,.05); print(t,R and R['V'][-1]/1e3); 
    for n in (16,24,32,40,48,64,128): conf(corri(t,n,.05),R,f'{t} {n} vs 128')
    conf(corri(t,64,.05,'storta'),R,f'{t} 64 storta vs 128')
