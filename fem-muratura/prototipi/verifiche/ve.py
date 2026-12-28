import sys; sys.path.insert(0,'../ideaE')
from pan import *
if sys.argv[1]=='grad':
    R=corri('grad',96,.05); conf(corri('grad',32,.05),R,'grad 32 vs 96'); conf(corri('grad',64,.05),R,'grad 64 vs 96')
    conf(corri('grad',32,.0125),corri('grad',32,.05),'grad passo /4')
else:
    R=corri('banda',64,.05); conf(corri('banda',32,.05),R,'banda 32 vs 64'); conf(corri('banda',32,.0125),corri('banda',32,.05),'banda passo /4')
