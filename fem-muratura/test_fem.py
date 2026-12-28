"""Verifiche di base: python test_fem.py"""
import numpy as np
from fem_muratura import *

def test_tangente():
    mat = Materiale(); rng = np.random.default_rng(0)
    e = rng.normal(size=(400, 3)) * 3e-4; r0 = np.full(400, mat.ft) * rng.uniform(1, 3, 400)
    A = np.full(400, mat.ammorbidimento(10.))
    D = mat.risposta(e, r0, A)[3]; h = 1e-9
    num = np.stack([(mat.risposta(e + h*np.eye(3)[j], r0, A)[0]
                     - mat.risposta(e - h*np.eye(3)[j], r0, A)[0]) / (2*h) for j in range(3)], 2)
    assert np.median(abs(num-D).max((1, 2))) / mat.E < 1e-6
    assert np.quantile(abs(num-D).max((1, 2)), .97) / mat.E < 1e-4

def test_energia():
    """Trazione monoassiale: energia dissipata per area = Gf"""
    mat = Materiale(nu=0.); lch = 10.
    e = np.linspace(0, .2, 400001); E3 = np.zeros((len(e), 3)); E3[:, 0] = e
    s = mat.risposta(E3, np.full(len(e), mat.ft), np.full(len(e), mat.ammorbidimento(lch)))[0][:, 0]
    G = np.sum((s[1:]+s[:-1])/2*np.diff(e))*lch
    assert abs(G/mat.Gf - 1) < 1e-3, G

def test_solutori():
    for geo in (pannello(24), arco(48, 6)):
        m, f, ui, re = geo; mat = Materiale()
        Dt = np.broadcast_to(mat.D, (4*len(m.el), 3, 3)).copy()
        Dt *= np.random.default_rng(1).uniform(.1, 1, len(Dt))[:, None, None]
        x = []
        for s in (Completo(m, 'splu'), Albero(m, 16)):
            s.aggiorna(Dt); x.append(s.risolvi(f))
        assert np.abs(x[0]-x[1]).max() < 1e-9*np.abs(x[0]).max()

def test_lati():
    """Con tutti i lati aperti la soluzione torna identica; con lati grossi l'errore e' piccolo."""
    m, f, ui, re = pannello(32); mat = Materiale(ft=1e3, Gf=1e9)
    x = [Analisi(m, mat, f, ui, re, soglia_lati=s).run(.5, .5).hist[-1][1] for s in (None, 1., -1.)]
    print('   errore elastico sul taglio, lati grossi:', x[1]/x[0]-1)
    assert abs(x[1]/x[0]-1) < 5e-3 and abs(x[2]/x[0]-1) < 1e-7

def test_tangente3d():
    mat = Materiale3D(); rng = np.random.default_rng(0)
    e = rng.normal(size=(400, 6)) * 3e-4; r0 = np.full(400, mat.ft) * rng.uniform(1, 3, 400)
    A = np.full(400, mat.ammorbidimento(50.)); D = mat.risposta(e, r0, A)[3]; h = 1e-9
    num = np.stack([(mat.risposta(e + h*np.eye(6)[j], r0, A)[0]
                     - mat.risposta(e - h*np.eye(6)[j], r0, A)[0]) / (2*h) for j in range(6)], 2)
    assert np.quantile(abs(num-D).max((1, 2)), .97) / mat.E < 1e-4

def test_3d():
    """Solutori uguali; lati grossi: identici se tutti aperti, errore piccolo in elastico."""
    m, f, ui, re = pilastro(8); mat = Materiale3D()   # errore O(h): 1,8% a n=8, 0,9% a n=16
    Dt = np.broadcast_to(mat.D, (8*len(m.el), 6, 6)) * np.random.default_rng(1).uniform(.1, 1, 8*len(m.el))[:, None, None]
    x = []
    for s in (Completo(m, 'splu'), Albero(m)):
        s.aggiorna(Dt); x.append(s.risolvi(f))
    assert np.abs(x[0]-x[1]).max() < 1e-9*np.abs(x[0]).max()
    el = Materiale3D(ft=1e3, Gf=1e9)
    x = [Analisi(m, el, f, ui, re, soglia_lati=s).run(.5, .5).hist[-1][1] for s in (None, 1., -1.)]
    print('   errore elastico 3D, facce grosse:', x[1]/x[0]-1)
    assert abs(x[1]/x[0]-1) < 2.5e-2 and abs(x[2]/x[0]-1) < 1e-7

if __name__ == '__main__':
    for k, v in list(globals().items()):
        if k.startswith('test_'): v(); print('ok', k)
