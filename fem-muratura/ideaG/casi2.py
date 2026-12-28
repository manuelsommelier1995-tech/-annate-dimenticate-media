from spinta import *
from biblio import Fela, facciata, griglia, fine, campioni, MED
def parete(h):
    """parete 12 x 8 m, due piani, 3 porte e 3 finestre. 5 zone: 4 maschi/2 per lato, fascia, sommita'"""
    X, Y = griglia(12, 8, h); z = np.where(X < 6, 0, 1)
    z[(Y >= 2.5) & (Y < 5)] = 2; z[(Y >= 5) & (X < 6)] = 3; z[(Y >= 5) & (X >= 6)] = 4
    for c in (2.5, 6, 9.5):
        z[(abs(X - c) < .75) & ((Y < 2.5) | ((Y > 4.5) & (Y < 6.5)))] = -1
    return z
GEO = dict(facciata=facciata, parete=parete)
def resist(caso, N, seme):
    """ft lognormale per zona (mediana 60 kPa, cov 0,5, correlazione 0,5)"""
    nz = GEO[caso](.5).max() + 1
    return campioni(nz, N, seme).reshape(N, nz, 3)[:, :, 0]
def th(ft):                       # analisi limite: c proporzionale a ft, fc fissa
    return np.stack([ft, np.full_like(ft, MED[1]), ft * MED[2] / MED[0]], -1).reshape(*ft.shape[:-1], -1)
