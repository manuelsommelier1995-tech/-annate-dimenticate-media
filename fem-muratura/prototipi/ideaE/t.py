from pan import *
R=corri('conci',128,.05); print('V',R['V'][-1]/1e3)
conf(R,R,'128')
for n in (8,16,32,64): conf(corri('conci',n,.05),R,f'conci {n} vs 128')
for n in (16,32,64): conf(corri('conci',n,.05,'storta'),R,f'conci {n} storta vs 128')
print((R['m'][8][1]*160).reshape(8,8)[::-1].round(2)); print((corri('conci',64,.05,'storta')['m'][8][1]*160).reshape(8,8)[::-1].round(2))
