import math
from datetime import date
import numpy_financial as npf
import pytest
from codigo.tir_modelos import (mudancas_sinal, tirs_reais, tir_unica,
    tir_bissecao, tirm, tir_datas, bissecao)
from codigo.vpl_investimentos import vpl

@pytest.mark.parametrize('fluxos',[
    [-120000, 50000, 55000, 60000], [-100000,45000,45000,45000],
    [-100,140,0], [-100,0,170], [-1000,1250], [-100000,45000,50000,55000]
])
def test_tir_comparacao_npf(fluxos):
    i = tir_unica(fluxos)
    assert math.isclose(i,npf.irr(fluxos),rel_tol=1e-9)
    assert abs(vpl(i,fluxos)) < 1e-7

@pytest.mark.parametrize('k', [0.0, .10, .12, .25, .60])
def test_multipla_equacao_quadratica(k):
    esperado = -100 + 230/(1+k) - 132/(1+k)**2
    assert vpl(k,[-100,230,-132]) == pytest.approx(esperado,abs=1e-9)

def test_duas_tirs():
    assert tirs_reais([-100,230,-132]) == pytest.approx([.10,.20],abs=1e-8)
    assert mudancas_sinal([-100,230,-132]) == 2
    with pytest.raises(ValueError,match='2 taxas'):
        tir_unica([-100,230,-132])

def test_sem_tir():
    assert tirs_reais([-100,100,-100]) == []
    assert tirs_reais([0,10,20]) == []
    assert mudancas_sinal([-100,100,-100])==2
    with pytest.raises(ValueError):
        tir_unica([-100,100,-100])

def test_bissecao_convergencia():
    x=tir_bissecao([-120000,50000,55000,60000],0,.5)
    assert x==pytest.approx(.17187073771127825,abs=1e-10)

def test_bissecao_sem_troca_de_sinal():
    with pytest.raises(ValueError):
        tir_bissecao([-100,230,-132],0,.3)

def test_mirr_confronto():
    for fluxos, f, r in [([-100000,45000,50000,55000],.10,.08),([-100,230,-132],.08,.12),([-100,70,70,70],.06,.09)]:
        assert tirm(fluxos,f,r) == pytest.approx(npf.mirr(fluxos,f,r),rel=1e-11)

def test_mirr_invalidas():
    for fluxos in [[-10,-20],[10,20]]:
        with pytest.raises(ValueError): tirm(fluxos,.1,.1)
    with pytest.raises(ValueError): tirm([-1,2],-1.0,.1)

def test_tir_datas_um_ano():
    f=[-1000,1100]
    d=[date(2025,1,1),date(2026,1,1)]
    assert tir_datas(f,d,0,.5) == pytest.approx(.1,abs=1e-10)

def test_tir_datas_ordem():
    with pytest.raises(ValueError):
        tir_datas([-100,110],[date(2026,1,1),date(2025,1,1)])

def test_descartes_zeros():
    assert mudancas_sinal([-100,0,200,0,-110]) ==2

def test_incrementalidade():
    A=[-100,140,0]; B=[-100,0,170]
    assert tir_unica([b-a for a,b in zip(A,B)]) == pytest.approx(170/140-1)
    for i in [.05,.10,.25]:
        assert vpl(i,B)-vpl(i,A)==pytest.approx(vpl(i,[b-a for a,b in zip(A,B)]))

def test_bissecao_taxa_invalida():
    with pytest.raises(ValueError): bissecao(lambda x: x-1,-1,2)
